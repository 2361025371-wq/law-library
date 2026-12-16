"""Real-corpus, CLI subprocess tests for both transports (stdlib only)."""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tempfile
import time
import catalog
from storage import BASE,DATA,DB,CONFIG,atomic_json

def main():
    before=(DB.stat().st_size,DB.stat().st_mtime_ns)
    civil=catalog.search_laws('民法55',view='articles')['items'][0]
    company=catalog.search_laws('公司法55',view='articles',limit=20)['items']
    versions=catalog.list_versions(version_id=company[0]['version_id'])['items']
    assert len(versions)>1
    cases=[('search_laws',{'query':'民法55','view':'articles'}),('get_law',{'version_id':civil['version_id'],'limit':5}),('get_article',{'version_id':civil['version_id'],'article_number':55}),('list_versions',{'version_id':company[0]['version_id']}),('compare_versions',{'left_version_id':versions[0]['version_id'],'right_version_id':versions[1]['version_id'],'limit':5}),('get_catalog',{})]
    messages=[{'jsonrpc':'2.0','id':0,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'acceptance','version':'1'}}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':1,'method':'tools/list'}]
    messages += [{'jsonrpc':'2.0','id':i+2,'method':'tools/call','params':{'name':name,'arguments':args}} for i,(name,args) in enumerate(cases)]
    env={**os.environ,'PYTHONUTF8':'1','LAW_DATA_DIR':str(DATA),'LAW_SOURCE_ROOT':CONFIG['source_root']}
    with tempfile.TemporaryDirectory() as working:
        result=subprocess.run([sys.executable,'-X','utf8',str(BASE/'mcp_server.py'),'--transport','stdio'],cwd=working,env=env,input='\n'.join(json.dumps(m,ensure_ascii=False) for m in messages)+'\n',capture_output=True,text=True,encoding='utf-8',timeout=120,check=True)
        lines=[json.loads(line) for line in result.stdout.splitlines()]
        assert len(lines)==8 and len(lines[1]['result']['tools'])==6
        for reply in lines[2:]:assert not reply['result']['isError'],reply
        token=secrets.token_urlsafe(48)
        env.update(LAW_API_TOKEN=token,LAW_API_TOKENS=token,LAW_HOST='127.0.0.1',LAW_PORT='0',LAW_PUBLIC_URL='')
        with tempfile.TemporaryFile() as log:
            process=subprocess.Popen([sys.executable,'-X','utf8',str(BASE/'mcp_server.py'),'--transport','streamable-http','--port','0'],cwd=working,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=log)
            try:
                port=None
                for _ in range(100):
                    log.seek(0);text=log.read().decode('utf-8',errors='replace')
                    match=re.search(r'National laws 127\.0\.0\.1:(\d+)',text)
                    if match:port=int(match[1]);break
                    if process.poll() is not None:raise RuntimeError('HTTP startup failed: '+text)
                    time.sleep(.1)
                assert port,'HTTP startup timeout'
                def http(message=None,path='/mcp',method='POST',auth=True):
                    headers={'Accept':'application/json, text/event-stream','Content-Type':'application/json','MCP-Protocol-Version':'2025-11-25'}
                    if auth:headers['Authorization']='Bearer '+token
                    conn=HTTPConnection('127.0.0.1',port,timeout=60)
                    conn.request(method,path,body=json.dumps(message).encode() if message else None,headers=headers)
                    response=conn.getresponse();status=response.status;raw=response.read();conn.close()
                    return status,json.loads(raw) if raw else None
                assert http(path='/readyz',method='GET',auth=False)[0]==200
                assert http(messages[0],auth=False)[0]==401
                replies=[]
                for message in messages:
                    status,value=http(message)
                    if 'id' not in message:assert status==202 and value is None;continue
                    assert status==200,(status,value)
                    replies.append(value)
                assert len(replies[1]['result']['tools'])==6
                for index,(name,args) in enumerate(cases):
                    a=lines[index+2]['result']['structuredContent'];b=replies[index+2]['result']['structuredContent']
                    assert not replies[index+2]['result']['isError']
                    a.pop('elapsed_ms',None);b.pop('elapsed_ms',None)
                    assert a==b,name+' differs across transports'
                assert http(path='/api/reindex',auth=True)[0]==403
                assert http(path='/api/shutdown',auth=True)[0]==403
            finally:
                process.terminate()
                try:process.wait(timeout=10)
                except subprocess.TimeoutExpired:process.kill();process.wait(timeout=5)
    after=(DB.stat().st_size,DB.stat().st_mtime_ns)
    assert before==after,'Query transports changed database size or mtime'
    report={'stdio':'passed','streamable_http':'passed','cwd_independent':True,'six_tool_results_equal':True,'authentication':'passed','remote_management_disabled':True,'database_size_mtime_unchanged':True,'tools':[name for name,_ in cases],'data_updated_at':catalog.get_catalog()['data_updated_at']}
    atomic_json(DATA/'transport_acceptance_report.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
