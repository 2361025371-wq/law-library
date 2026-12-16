from storage import resolve_source
"""Acceptance checks against the completed corpus and an in-process HTTP server."""
from pathlib import Path
import hashlib
import json
import random
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
import catalog
from app import Handler
from parsing import extract_bytes,make_units
from storage import DATA,DB,RUNTIME,connect,atomic_json


def check():
    results={}
    integrity=sqlite3.connect(DB)
    try:
        integrity.execute("INSERT INTO unit_fts(unit_fts) VALUES ('integrity-check')")
        integrity.execute("INSERT INTO title_fts(title_fts) VALUES ('integrity-check')")
        if integrity.execute("SELECT 1 FROM sqlite_master WHERE name='document_fts'").fetchone():integrity.execute("INSERT INTO document_fts(document_fts) VALUES ('integrity-check')")
        results['fts_integrity']='passed'
    finally:integrity.close()
    meta=catalog.get_catalog()['metadata']
    assert meta['source_files']==31843+meta.get('guiding_cases',{}).get('count',0) and not meta['partial_import'],meta
    with connect() as c:
        # Offline full-corpus validation is deliberately outside request budgets.
        c.set_progress_handler(None,0)
        assert c.execute('PRAGMA quick_check').fetchone()[0]=='ok'
        assert c.execute('SELECT count(*) FROM sources').fetchone()[0]==meta['source_files']
        assert c.execute('SELECT count(*) FROM versions WHERE source_count=0').fetchone()[0]==0
        assert c.execute('SELECT count(*) FROM sources WHERE version_id NOT IN (SELECT id FROM versions)').fetchone()[0]==0
        assert c.execute('SELECT count(*) FROM units').fetchone()[0]==c.execute('SELECT count(*) FROM unit_fts').fetchone()[0]
        assert c.execute('SELECT count(*) FROM versions').fetchone()[0]==c.execute('SELECT count(*) FROM document_fts').fetchone()[0]
        assert c.execute("SELECT count(*) FROM versions WHERE status<>'效力待核验' AND (status_basis IS NULL OR status_basis='')").fetchone()[0]==0
        assert c.execute("SELECT count(*) FROM sources WHERE extraction_status='提取失败'").fetchone()[0]==0
        civil=c.execute("SELECT id,primary_source FROM versions WHERE title='中华人民共和国民法典' AND version_date='2020-05-28'").fetchone();assert civil is not None
        numbers=[r[0] for r in c.execute("SELECT article_number FROM units WHERE version_id=? AND kind='article' ORDER BY ordinal",(civil['id'],))]
        assert numbers==list(range(1,1261)),(len(numbers),numbers[-10:])
        a=catalog.get_article(version_id=civil['id'],article_number=1260);assert '2021年1月1日' in a['unit']['content']
        assert catalog.search_laws('民法典第1260条',view='articles')['total']==1
        criminal=catalog.search_laws('刑法第一百三十三条之一',view='articles');assert criminal['total']>0
        assert all(x['label'].endswith('条之一') for x in criminal['items'])
        company=c.execute("SELECT id FROM versions WHERE title='中华人民共和国公司法' AND version_date='2023-12-29'").fetchone();assert company is not None
        versions=catalog.list_versions(version_id=company['id']);assert versions['total']>=3
        previous=next(x for x in versions['items'] if x['version_date']=='2018-10-26')
        diff=catalog.compare_versions(previous['version_id'],company['id']);assert diff['total']>0
        results['legal_structure']={'civil_articles':1260,'civil_last_article':a['unit']['label'],'criminal_suffix_matches':criminal['total'],'company_versions':versions['total'],'company_comparison_changes':diff['total']}
        # Stratified real-format round trips use source bytes, independent of cache.
        checks=[]
        for fmt in ('docx','doc','rtf','word_xml'):
            rows=c.execute("SELECT s.*,v.body_sha256 FROM sources s JOIN versions v ON v.id=s.version_id WHERE real_format=? ORDER BY source_rel LIMIT 4",(fmt,)).fetchall()
            for row in rows:
                raw=resolve_source(row['source_rel']).read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256']
                x=extract_bytes(raw);units=make_units(x['lines'],row['version_id'])
                indexed=c.execute('SELECT content FROM units WHERE version_id=? ORDER BY ordinal',(row['version_id'],)).fetchall()
                assert [u['content'] for u in units]==[r[0] for r in indexed],row['source_rel']
                checks.append({'source':row['source_rel'],'format':fmt,'units':len(units)})
        results['source_roundtrips']=checks
    perf=[]
    for query,scope in [('股权','content'),('担保','content'),('仲裁','content'),('人民','content'),('公司法','title'),('股权 转让','content')]:
        r=catalog.search_laws(query,scope=scope,limit=20);assert r['total']>0
        perf.append({'query':query,'scope':scope,'total':r['total'],'elapsed_ms':r['elapsed_ms']})
    results['search_performance']=perf
    assert next(x for x in perf if x['query']=='人民')['total']>=31788
    assert next(x for x in perf if x['query']=='人民')['elapsed_ms']<5000,'高频词查询仍需优化'
    # Pagination must be deterministic and have no overlap.
    p1=catalog.search_laws('担保',limit=20);p2=catalog.search_laws('担保',limit=20,offset=20)
    assert not {x['version_id'] for x in p1['items']} & {x['version_id'] for x in p2['items']}
    results['pagination']='passed'
    messages=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'search_laws','arguments':{'query':'民法典第1260条','view':'articles','limit':5}}}]
    proc=subprocess.run([sys.executable,'-X','utf8','mcp_server.py'],input='\n'.join(json.dumps(x,ensure_ascii=False) for x in messages)+'\n',capture_output=True,text=True,encoding='utf-8',timeout=40)
    replies=[json.loads(x) for x in proc.stdout.splitlines()];assert proc.returncode==0 and len(replies)==3
    assert len(replies[1]['result']['tools'])==6 and replies[-1]['result']['structuredContent']['total']==1
    results['mcp_stdio']='handshake, six tools and real corpus search passed'
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    base=f'http://127.0.0.1:{server.server_port}';opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    http=[]
    try:
        for path in ('/','/app.js','/style.css','/api/health','/api/catalog','/api/search?query='+urllib.parse.quote('民法典第1260条')+'&view=articles','/api/law?version_id='+civil['id']+'&limit=5','/api/article?version_id='+civil['id']+'&article_number=1260','/api/mcp-config'):
            with opener.open(base+path,timeout=30) as r:assert r.status==200;r.read();http.append(path)
        bad=urllib.request.Request(base+'/api/health',headers={'Origin':'https://example.invalid'})
        try:opener.open(bad,timeout=5);raise AssertionError('Invalid Origin was accepted')
        except urllib.error.HTTPError as exc:assert exc.code==403
        bad=urllib.request.Request(base+'/api/reindex',data=b'')
        try:opener.open(bad,timeout=5);raise AssertionError('Unmarked POST was accepted')
        except urllib.error.HTTPError as exc:assert exc.code==403
        results['http']={'passed':http,'invalid_origin':'403','unmarked_post':'403'}
    finally:server.shutdown();server.server_close()
    import launcher
    # Isolate the launcher check from any user's existing service.
    import socket
    with socket.socket() as probe:
        probe.bind(('127.0.0.1',0));launcher.CONFIG['port']=probe.getsockname()[1]
    launcher.launch(open_browser=False)
    first_pid=(RUNTIME/'server.pid').read_text(encoding='ascii')
    launcher.launch(open_browser=False)
    assert (RUNTIME/'server.pid').read_text(encoding='ascii')==first_pid
    req=urllib.request.Request('http://127.0.0.1:'+str(launcher.CONFIG['port'])+'/api/shutdown',data=b'',headers={'X-Local-Request':'1'})
    with opener.open(req,timeout=5) as r:assert r.status==200
    results['launcher']='background startup, repeat-start reuse and graceful shutdown passed'
    results['metadata']=meta;results['verified_at']=time.strftime('%Y-%m-%d %H:%M:%S');results['browser_visual_check']='not completed: in-app browser webview could not attach in this environment'
    atomic_json(DATA/'acceptance_report.json',results)
    print(json.dumps(results,ensure_ascii=False,indent=2))


if __name__=='__main__':check()
