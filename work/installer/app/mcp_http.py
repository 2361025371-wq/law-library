"""Stateless Streamable HTTP using the existing MCP dispatcher.

JSON responses are allowed by MCP. GET/DELETE deliberately return 405: this
read-only service has no server-initiated notifications or persistent sessions.
"""
from http.server import ThreadingHTTPServer
import json
import logging
import signal
import sys
import threading
from app import Handler
from security import validate_public_url
from storage import CONFIG

HTTP_PROTOCOLS=('2025-03-26','2025-06-18','2025-11-25')
MAX_BODY=1_000_000

class MCPHandler(Handler):
    def protocol_ok(self):
        if self.headers.get('MCP-Protocol-Version','2025-03-26') not in HTTP_PROTOCOLS:
            self.send({'error':'Unsupported MCP-Protocol-Version'},400); return False
        return True

    def do_GET(self):
        if self.path.split('?',1)[0]!='/mcp': return super().do_GET()
        if not self.authorize() or not self.protocol_ok(): return
        self.send({'error':'SSE stream is not provided; use POST'},405,headers={'Allow':'POST'})

    def do_DELETE(self):
        if not self.authorize() or not self.protocol_ok(): return
        self.send({'error':'Stateless service; no session to delete'},405,headers={'Allow':'POST'})

    def do_POST(self):
        if self.path!='/mcp': return super().do_POST()
        if not self.authorize() or not self.protocol_ok(): return
        accept={p.split(';',1)[0].strip() for p in self.headers.get('Accept','').split(',')}
        if not {'application/json','text/event-stream'}<=accept:
            return self.send({'error':'Accept must include application/json and text/event-stream'},406)
        if self.headers.get_content_type()!='application/json': return self.send({'error':'Content-Type must be application/json'},415)
        if self.headers.get('Transfer-Encoding'): return self.send({'error':'Transfer-Encoding is not supported'},400)
        lengths=self.headers.get_all('Content-Length',[])
        if len(lengths)!=1: return self.send({'error':'One Content-Length required'},411)
        try: length=int(lengths[0])
        except ValueError: return self.send({'error':'Invalid Content-Length'},400)
        if length<0: return self.send({'error':'Invalid Content-Length'},400)
        if length>MAX_BODY: return self.send({'error':'Request too large'},413)
        try:
            raw=self.rfile.read(length)
            if len(raw)!=length: return self.send({'error':'Incomplete body'},400)
            message=json.loads(raw.decode('utf-8'))
        except (ValueError,UnicodeDecodeError,RecursionError):
            return self.send({'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}},400)
        except (TimeoutError,OSError): return self.send({'error':'Request timeout'},408)
        if not isinstance(message,dict) or message.get('jsonrpc')!='2.0':
            return self.send({'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid Request'}},400)
        # Client notifications/responses are acknowledged without a JSON body.
        if 'id' not in message:
            if not isinstance(message.get('method'),str): return self.send({'error':'Invalid notification'},400)
            return self.send(b'',202)
        if 'method' not in message and ('result' in message or 'error' in message): return self.send(b'',202)
        try:
            from mcp_server import handle
            response=handle(message)
            if response and message.get('method')=='initialize' and 'result' in response:
                offered=message.get('params',{}).get('protocolVersion')
                response['result']['protocolVersion']=offered if offered in HTTP_PROTOCOLS else HTTP_PROTOCOLS[-1]
            return self.send(response)
        except Exception:
            logging.exception('MCP request failed')
            self.send({'jsonrpc':'2.0','id':message.get('id'),'error':{'code':-32603,'message':'Internal error'}},500)

class BoundedHTTPServer(ThreadingHTTPServer):
    daemon_threads=True
    allow_reuse_address=True
    def __init__(self,address,handler=MCPHandler,remote_mode=True):
        self.remote_mode=remote_mode
        self.slots=threading.BoundedSemaphore(CONFIG['max_workers'])
        super().__init__(address,handler)

    def process_request(self,request,address):
        if not self.slots.acquire(False):
            try: request.sendall(b'HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\nRetry-After: 1\r\n\r\n')
            except OSError: pass
            self.shutdown_request(request)
            return
        try: super().process_request(request,address)
        except BaseException:
            self.slots.release(); raise

    def process_request_thread(self,request,address):
        try: super().process_request_thread(request,address)
        finally: self.slots.release()

def serve(require_auth=True):
    if require_auth:
        if not CONFIG['api_tokens'] or any(len(token)<32 or not token.isascii() or any(c.isspace() for c in token) for token in CONFIG['api_tokens']):
            raise ValueError('Set LAW_API_TOKEN (or LAW_API_TOKENS) to random ASCII tokens of at least 32 characters')
    if CONFIG['public_url']: validate_public_url(CONFIG['public_url'])
    if CONFIG['host'] not in ('127.0.0.1','localhost'):
        if not require_auth: raise ValueError('Network binding requires authentication')
        if not CONFIG['public_url'] and not CONFIG['allowed_hosts']:
            raise ValueError('Network binding requires LAW_PUBLIC_URL or LAW_ALLOWED_HOSTS')
    server=BoundedHTTPServer((CONFIG['host'],CONFIG['port']),remote_mode=require_auth)
    def stop(signum,frame): threading.Thread(target=server.shutdown,daemon=True).start()
    for sig in (signal.SIGINT,signal.SIGTERM): signal.signal(sig,stop)
    print(f'National laws {CONFIG["host"]}:{server.server_port} (MCP /mcp; auth={require_auth})',file=sys.stderr,flush=True)
    try: server.serve_forever(poll_interval=.25)
    finally: server.server_close()
