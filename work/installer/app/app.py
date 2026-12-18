from settings import cli,VERSION,PROJECT_URL,DATA_SNAPSHOT_DATE
CLI_ARGS=cli('streamable-http') if __name__=='__main__' else None
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs,quote
from pathlib import Path
import argparse
import hashlib
import json
import mimetypes
import os
import re
import sqlite3
import subprocess
import sys
import threading
from catalog import search_laws,get_law,get_article,list_versions,compare_versions,get_catalog,get_statuses,get_category_counts
from storage import BASE,DATA,RUNTIME,CONFIG,connect,atomic_json,resolve_source
from security import allowed_request,authenticate,RateLimiter
from client_config import local_config,remote_config

API={'search':search_laws,'law':get_law,'article':get_article,'versions':list_versions,'compare':compare_versions,'catalog':get_catalog,'statuses':get_statuses}
IMPORT_LOCK=threading.Lock()
LEGAL_DOCS={'readme':'README.md','notice':'NOTICE.md','terms':'TERMS_OF_USE.md','privacy':'PRIVACY.md','sources':'DATA_SOURCES.md','third_party':'THIRD_PARTY_LICENSES.md','security':'SECURITY.md'}


def mcp_config():
    return local_config(CONFIG['data_dir'],CONFIG['source_root'])


def project_info():
    meta={}
    try:
        manifest=DATA/'data-manifest.json'
        if manifest.is_file():
            payload=json.loads(manifest.read_text(encoding='utf-8'))
            meta=payload.get('metadata') if isinstance(payload.get('metadata'),dict) else {}
    except (OSError,ValueError):
        meta={}
    snapshot=str(meta.get('data_updated_at') or meta.get('indexed_at') or '')[:10] or DATA_SNAPSHOT_DATE
    anon=meta.get('anonymization') if isinstance(meta.get('anonymization'),dict) else {}
    return {
        'name':'法律法规库','version':VERSION,'official':False,
        'nature':'个人独立开发的非官方法律法规检索工具，主要用于法律学习、学术研究及法规查询。',
        'data_snapshot_date':snapshot,
        'data_version':meta.get('data_version') or '未知',
        'desensitized_scope':anon.get('scope') or '',
        'developer':{'display_name':'个人开发者（项目所有者）','github':'https://github.com/Chan-law'},
        'links':{'github':PROJECT_URL,'releases':PROJECT_URL+'/releases','issues':PROJECT_URL+'/issues'},
        'legal_docs':{
            'readme':{'title':'项目说明','url':'/api/legal?id=readme'},
            'notice':{'title':'数据来源及第三方权利声明','url':'/api/legal?id=notice'},
            'terms':{'title':'使用声明与使用条件','url':'/api/legal?id=terms'},
            'privacy':{'title':'数据处理与隐私说明','url':'/api/legal?id=privacy'},
            'sources':{'title':'法律数据来源记录','url':'/api/legal?id=sources'},
            'third_party':{'title':'第三方组件及许可证','url':'/api/legal?id=third_party'},
            'security':{'title':'安全与敏感信息反馈','url':'/api/legal?id=security'},
        },
        'feedback':{
            'general':'一般问题与法律文本纠错：GitHub Issues（请勿在公开 Issue 中填写个人敏感信息）',
            'sensitive':'涉及个人信息、隐私或其他敏感事项：请勿公开披露；非公开反馈渠道待项目所有者确认，详见 SECURITY.md。',
        },
    }


def home_html():
    """Render category counts before sending HTML, independent of /api/catalog."""
    html=(BASE/'web'/'index.html').read_text(encoding='utf-8')
    try:counts=get_category_counts()
    except (ValueError,sqlite3.Error):counts=None
    return re.sub(r'(<small data-category-count="([^"]+)">)[^<]*(</small>)',
                  lambda m:m[1]+(format(counts.get(m[2],0),',') if counts is not None else '—')+m[3],html)


class Handler(BaseHTTPRequestHandler):
    server_version='NationalLaws/'+VERSION
    sys_version=''
    limiter=RateLimiter()
    def setup(self):
        super().setup()
        self.connection.settimeout(15)
    def allowed(self):
        return allowed_request(self,CONFIG)
    def authorize(self):
        if not self.allowed(): self.send({'error':'Host 或 Origin 不允许'},403); return False
        # Ignore forwarded IP/Host headers. A proxy must preserve Host explicitly.
        ok,retry=self.limiter.allow('ip:'+self.client_address[0],max(300,CONFIG['rate_limit']*3),CONFIG['rate_window'])
        if not ok: self.send({'error':'请求过于频繁'},429,headers={'Retry-After':str(retry)}); return False
        if not getattr(self.server,'remote_mode',False): return True
        identity=authenticate(self.headers.get('Authorization',''),CONFIG['api_tokens'])
        if identity is None:
            self.send({'error':'需要有效的 Bearer Token'},401,headers={'WWW-Authenticate':'Bearer realm="national-laws"'}); return False
        ok,retry=self.limiter.allow('token:'+identity,CONFIG['rate_limit'],CONFIG['rate_window'])
        if not ok: self.send({'error':'请求过于频繁'},429,headers={'Retry-After':str(retry)}); return False
        return True
    def log_message(self,format,*args):
        # Avoid logging query strings (potential credentials) or user input.
        print(json.dumps({'event':'http','method':self.command,'status':str(args[1]) if len(args)>1 else ''}),file=sys.stderr,flush=True)
    def send(self,data,status=200,content_type='application/json; charset=utf-8',disposition=None,headers=None):
        if isinstance(data,(dict,list)): data=json.dumps(data,ensure_ascii=False).encode('utf-8')
        elif isinstance(data,str): data=data.encode('utf-8')
        self.send_response(status)
        for key,value in {'Content-Type':content_type,'Content-Length':str(len(data)),'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"}.items(): self.send_header(key,value)
        if disposition: self.send_header('Content-Disposition',disposition)
        for key,value in (headers or {}).items(): self.send_header(key,value)
        self.end_headers()
        try: self.wfile.write(data)
        except (BrokenPipeError,ConnectionResetError): pass
    def do_GET(self):
        if not self.allowed(): return self.send({'error':'Host 或 Origin 不允许'},403)
        url=urlparse(self.path); params={k:v[-1] for k,v in parse_qs(url.query).items()}
        try:
            if url.path in ('/healthz','/api/health'): return self.send({'app':'national-laws-local','version':VERSION,'status':'ok','install_root':str(BASE) if not getattr(self.server,'remote_mode',False) else None})
            if url.path=='/readyz':
                try:
                    with connect() as conn:
                        conn.execute('SELECT 1 FROM current_versions LIMIT 1').fetchone()
                        required={'unit_fts','title_fts','document_fts','effectivity'}
                        found={r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
                        if not required<=found: raise ValueError('Incomplete index')
                    return self.send({'status':'ready'})
                except Exception: return self.send({'status':'not_ready'},503)
            if url.path=='/api/server-info':
                return self.send({'remote':getattr(self.server,'remote_mode',False),'public_url':CONFIG['public_url'] or f'http://127.0.0.1:{self.server.server_port}','local_admin':not getattr(self.server,'remote_mode',False) and CONFIG['enable_local_admin']})
            if url.path.startswith('/api/') and not self.authorize(): return
            if url.path=='/api/about': return self.send(project_info())
            if url.path=='/api/legal':
                name=LEGAL_DOCS.get(params.get('id',''))
                if not name: return self.send({'error':'未知声明文档'},404)
                document=BASE/'legal'/name
                if not document.is_file(): return self.send({'error':'该声明文档未随本安装提供'},404)
                return self.send(document.read_text(encoding='utf-8'),content_type='text/plain; charset=utf-8')
            if url.path=='/api/mcp-config':
                if params.get('mode')=='remote': return self.send(remote_config((CONFIG['public_url'] or f'http://127.0.0.1:{self.server.server_port}').rstrip('/')+'/mcp'))
                if getattr(self.server,'remote_mode',False): return self.send({'error':'本地配置请在本地安装目录生成'},403)
                return self.send(mcp_config())
            if url.path=='/api/progress':
                if getattr(self.server,'remote_mode',False): return self.send({'error':'远程不提供管理信息'},403)
                p=DATA/'progress.json'; return self.send(json.loads(p.read_text(encoding='utf-8')) if p.exists() else {})
            if url.path=='/api/source':
                with connect() as conn:
                    row=conn.execute('SELECT * FROM sources WHERE id=?',(params.get('id',''),)).fetchone()
                    if row is None: raise ValueError('来源不存在')
                    source=resolve_source(row['source_rel'])
                    if not source.is_file(): raise ValueError('原件未部署或已不存在')
                    data=source.read_bytes()
                    if hashlib.sha256(data).hexdigest()!=row['sha256']: raise ValueError('原件已改变，请更新索引后再下载')
                return self.send(data,content_type=mimetypes.guess_type(source.name)[0] or 'application/octet-stream',disposition="attachment; filename*=UTF-8''"+quote(source.name))
            name=url.path.removeprefix('/api/')
            if name in API:
                for key in ('latest_local','include_content','include_index'):
                    if key in params:
                        if params[key] not in ('true','false'): raise ValueError(key+'须为true或false')
                        params[key]=params[key]=='true'
                return self.send(API[name](**params))
            static={'/':'index.html','/app.js':'app.js','/style.css':'style.css','/icon.svg':'icon.svg'}
            if url.path in static:
                p=BASE/'web'/static[url.path]; mime=mimetypes.guess_type(p.name)[0] or 'application/octet-stream'
                return self.send(home_html() if url.path=='/' else p.read_bytes(),content_type=mime+('; charset=utf-8' if p.suffix in ('.html','.js','.css','.svg') else ''))
            self.send({'error':'页面不存在'},404)
        except (ValueError,TypeError) as exc: self.send({'error':str(exc)},400)
        except Exception as exc:
            print(repr(exc),file=sys.stderr,flush=True); self.send({'error':'本地服务异常，请查看运行日志'},500)
    def do_POST(self):
        if getattr(self.server,'remote_mode',False) or not CONFIG['enable_local_admin']: return self.send({'error':'远程服务只读，管理接口已禁用'},403)
        if not self.allowed() or self.client_address[0] not in ('127.0.0.1','::1') or self.headers.get('X-Local-Request')!='1': return self.send({'error':'请求来源不允许'},403)
        if self.path=='/api/shutdown':
            if IMPORT_LOCK.locked(): return self.send({'error':'导入正在运行'},409)
            self.send({'stopped':True}); threading.Thread(target=self.server.shutdown,daemon=True).start(); return
        if self.path!='/api/reindex': return self.send({'error':'接口不存在'},404)
        if not IMPORT_LOCK.acquire(False): return self.send({'error':'导入正在运行'},409)
        def run():
            try:
                with (DATA/'build.log').open('w',encoding='utf-8') as log:
                    command=[str(BASE/('law-mcp.exe' if sys.platform=='win32' else 'law-mcp')),'--reindex'] if getattr(sys,'frozen',False) else [sys.executable,'-X','utf8',str(BASE/'ingest.py')]
                    subprocess.run(command,stdout=log,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),check=True)
            except Exception as exc:atomic_json(DATA/'progress.json',{'running':False,'error':'更新失败，请查看 data/build.log：'+str(exc)})
            finally: IMPORT_LOCK.release()
        threading.Thread(target=run,daemon=True).start(); self.send({'started':True},202)


if __name__=='__main__':
    from mcp_http import serve
    serve(require_auth=CONFIG['host'] not in ('127.0.0.1','localhost') or bool(CONFIG['api_tokens']))
