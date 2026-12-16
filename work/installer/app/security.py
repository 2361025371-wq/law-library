"""Bounded, process-local rate limits and explicit host/origin allowlists."""
from collections import OrderedDict
import hashlib
import hmac
import threading
import time
from urllib.parse import urlsplit

class RateLimiter:
    def __init__(self, capacity=4096):
        self.buckets=OrderedDict(); self.capacity=capacity; self.lock=threading.Lock()

    def allow(self,key,limit,window):
        now=time.monotonic()
        with self.lock:
            start,count=self.buckets.pop(key,(now,0))
            if now-start>=window: start,count=now,0
            self.buckets[key]=(start,count+1)
            while len(self.buckets)>self.capacity: self.buckets.popitem(last=False)
            return count<limit,max(1,int(window-(now-start))+1)

def authenticate(header,tokens):
    if not header.startswith('Bearer '): return None
    token=header[7:]
    matched=False
    for candidate in tokens:
        matched=hmac.compare_digest(token.encode('utf-8'),candidate.encode('utf-8')) or matched
    return hashlib.sha256(token.encode('utf-8')).hexdigest() if matched else None

def validate_public_url(url):
    parsed=urlsplit(url)
    if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ('','/'):
        raise ValueError('LAW_PUBLIC_URL must be an http(s) origin without path or credentials')
    return parsed

def allowed_request(handler,config):
    local={f'127.0.0.1:{handler.server.server_port}',f'localhost:{handler.server.server_port}'}
    hosts=local|set(config['allowed_hosts'])
    origins={'http://'+host for host in local}|set(config['allowed_origins'])
    if config['public_url']:
        parsed=validate_public_url(config['public_url'])
        hosts.add(parsed.netloc)
        origins.add(config['public_url'].rstrip('/'))
    return handler.headers.get('Host','') in hosts and (not handler.headers.get('Origin') or handler.headers['Origin'] in origins)
