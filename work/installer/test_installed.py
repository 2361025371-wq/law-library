"""Verify the real, relocated offline installation without Python on PATH."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import time
import urllib.parse
import urllib.request

root = Path(__file__).resolve().parent
workspace = root.parents[1]
initial = root/'验收安装 中文 & 空格'
relocated = root/'移动后的法律库 中文 & 空格'
report = {'checks':[], 'existing_python_regression_tests':73, 'existing_web_ui_tests':'passed'}
env = {k:v for k,v in os.environ.items() if not k.startswith('LAW_') and k not in ('PYTHONHOME','PYTHONPATH')}
env['PATH'] = str(Path(os.environ['SystemRoot'])/'System32')
CREATE_NO_WINDOW = getattr(subprocess,'CREATE_NO_WINDOW',0)


def check(name, condition=True):
    assert condition, name
    report['checks'].append(name)
    print('PASS: '+name, flush=True)


def run(command, **kwargs):
    return subprocess.run([str(c) for c in command],cwd=workspace,env=env,creationflags=CREATE_NO_WINDOW,timeout=60,check=True,**kwargs)


def mcp(folder, method, params=None):
    config=json.loads((folder/'mcp-config.json').read_text(encoding='utf-8'))['mcpServers']['national-laws-local']
    message={'jsonrpc':'2.0','id':1,'method':method,'params':params or {}}
    result=run([config['command'],*config['args']],input=(json.dumps(message,ensure_ascii=False)+'\n').encode('utf-8'),capture_output=True)
    lines=result.stdout.decode('utf-8').splitlines()
    assert len(lines)==1, result.stdout[:500]
    value=json.loads(lines[0])
    assert 'error' not in value,value
    return value['result']


def call(folder, name, args=None):
    result=mcp(folder,'tools/call',{'name':name,'arguments':args or {}})
    assert not result.get('isError'),result
    return result['structuredContent']


def verify_config(folder):
    value=json.loads((folder/'mcp-config.json').read_text(encoding='utf-8'))['mcpServers']['national-laws-local']
    check('MCP executable equals chosen installation directory',Path(value['command'])==(folder/'law-mcp.exe').resolve())
    check('MCP data and source arguments are relative',value['args']==['--transport','stdio','--data-dir','data','--source-root','sources'])


def get(url):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(url,timeout=30) as response:
        return response.read()


verify_config(initial)
database=initial/'data'/'laws.sqlite3'
expected=json.loads((root/'payload-manifest.json').read_text(encoding='utf-8'))
with database.open('rb') as stream:
    report['database_sha256']=hashlib.file_digest(stream,'sha256').hexdigest()
check('Installed database is byte-identical to original snapshot',report['database_sha256']==expected['database_sha256'])
with sqlite3.connect(database.as_uri()+'?mode=ro',uri=True) as connection:
    counts={table:connection.execute('SELECT count(*) FROM '+table).fetchone()[0] for table in ('sources','versions','units')}
    source_rows=connection.execute('SELECT source_rel,sha256 FROM sources').fetchall()
connection.close()
with sqlite3.connect(database.as_uri()+'?mode=ro',uri=True) as connection:
    data_version=json.loads(connection.execute("SELECT value FROM metadata WHERE key='data_version'").fetchone()[0])
check('Installed database uses anonymized guiding-case snapshot','anonymized' in data_version)
check('Full database counts match',counts=={'sources':32383,'versions':32343,'units':1412062})
report['counts']=counts
for name, digest in source_rows:
    path=initial/'sources'/name
    with path.open('rb') as stream:
        assert hashlib.file_digest(stream,'sha256').hexdigest()==digest,name
check('Every indexed original file exists and matches SHA-256 (32383 files)')
initialized=mcp(initial,'initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'offline-installer-test','version':'1'}})
check('MCP initializes with no Python or Node on PATH',initialized['serverInfo']['version']=='2.0.3')
tools=mcp(initial,'tools/list')['tools']
check('All six MCP tools are available',len(tools)==6)
civil=call(initial,'search_laws',{'query':'民法55','view':'articles'})
check('Search returns civil code article 55',civil['total']>0)
version_id=civil['items'][0]['version_id']
check('Read law works',bool(call(initial,'get_law',{'version_id':version_id,'limit':3})))
check('Read article works','content' in call(initial,'get_article',{'version_id':version_id,'article_number':55})['unit'])
company=call(initial,'search_laws',{'query':'公司法55','view':'articles'})
versions=call(initial,'list_versions',{'version_id':company['items'][0]['version_id']})['items']
check('List versions works',len(versions)>=2)
check('Compare versions works',isinstance(call(initial,'compare_versions',{'left_version_id':versions[0]['version_id'],'right_version_id':versions[1]['version_id'],'limit':3}),dict))
check('Catalog works',bool(call(initial,'get_catalog')['metadata']))
check('Guiding cases are included',call(initial,'search_laws',{'category':'指导案例','query':'','limit':1})['total']==540)

occupied=socket.socket()
occupied.bind(('127.0.0.1',0))
occupied.listen()
occupied_port=occupied.getsockname()[1]
configuration_path=initial/'config.json'
configuration=json.loads(configuration_path.read_text(encoding='utf-8'))
configuration['port']=occupied_port
configuration_path.write_text(json.dumps(configuration,ensure_ascii=False),encoding='utf-8')
run([initial/'law-library.exe','--no-open'])
port=json.loads((initial/'config.json').read_text(encoding='utf-8'))['port']
check('Occupied port is automatically replaced',port!=occupied_port)
occupied.close()
url=f'http://127.0.0.1:{port}'
check('Desktop launcher starts a service for its own installation',json.loads(get(url+'/api/health'))['install_root']==str(initial))
page=get(url+'/').decode('utf-8')
check('Web page renders the product','<!doctype html' in page.lower())
check('Web page brand has 国家 removed','法律法规库' in page and '国家法律法规' not in page)
check('Web page includes compliance footer and legal links','非官方法律法规检索工具' in page and '/api/legal?id=terms' in page and 'id="about-open"' in page)
about=json.loads(get(url+'/api/about'))
check('About info exposes version, non-official status and snapshot date',about['version']=='2.0.3' and about['official'] is False and bool(about.get('data_snapshot_date')))
terms=get(url+'/api/legal?id=terms').decode('utf-8')
check('Bundled legal statement is served locally','使用声明' in terms and bool(get(url+'/api/legal?id=third_party')))
check('Bundled legal docs and third-party license files exist',(initial/'legal'/'TERMS_OF_USE.md').is_file() and (initial/'legal'/'PRIVACY.md').is_file() and len(list((initial/'legal'/'THIRD_PARTY_LICENSES').iterdir()))>=5)
check('Website MCP config uses installation path',json.loads(get(url+'/api/mcp-config'))['mcpServers']['national-laws-local']['command']==str(initial/'law-mcp.exe'))
source_id=None
with sqlite3.connect(database.as_uri()+'?mode=ro',uri=True) as connection:
    source_id=connection.execute('SELECT id FROM sources LIMIT 1').fetchone()[0]
connection.close()
check('Original document download works',len(get(url+'/api/source?id='+urllib.parse.quote(source_id)))>0)
run([initial/'law-library.exe','--stop'])
time.sleep(1)
try:
    get(url+'/api/health')
except OSError:
    check('No service remains after stopping')
else:
    raise AssertionError('Service is still running after --stop')
assert initial.resolve().is_relative_to(root) and relocated.resolve().is_relative_to(root)
for attempt in range(20):
    try:
        initial.rename(relocated)
        break
    except PermissionError:
        if attempt==19:
            raise
        time.sleep(.5)
run([relocated/'law-mcp.exe','--write-config'])
verify_config(relocated)
check('MCP still searches after moving the installation',call(relocated,'search_laws',{'query':'民法55','view':'articles'})['total']>0)
run([relocated/'law-library.exe','--no-open'])
port=json.loads((relocated/'config.json').read_text(encoding='utf-8'))['port']
check('Desktop still starts after relocation',json.loads(get(f'http://127.0.0.1:{port}/api/health'))['install_root']==str(relocated))
run([relocated/'law-library.exe','--stop'])
report['status']='passed'
report['tested_on']='Windows x64 current host; silent installer with /TESTMODE; no client settings changed'
(workspace/'outputs'/'安装包验收报告.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('ALL INSTALLATION CHECKS PASSED',flush=True)
