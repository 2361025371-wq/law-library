"""Read-only status acceptance against the actual corpus and both transports."""
from http.server import ThreadingHTTPServer
import json
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
from app import Handler
from storage import BASE,DATA,connect,atomic_json
import catalog


def check():
    with connect() as c:
        statuses={r[0]:r[1] for r in c.execute('SELECT status,count(*) FROM current_versions GROUP BY status')}
        count=c.execute("SELECT count(*) FROM versions WHERE category<>'指导案例'").fetchone()[0]
        assert sum(statuses.values())==c.execute('SELECT count(*) FROM versions').fetchone()[0] and count==31803
        assert c.execute('SELECT count(*) FROM effectivity').fetchone()[0]==count
        assert not any('原文推定' in s for s in statuses)
        civil=dict(c.execute("SELECT * FROM current_versions WHERE title='中华人民共和国民法典'").fetchone())
        assert civil['status']=='现行有效' and civil['effective_from']=='2021-01-01'
        old_titles=['婚姻法','继承法','民法通则','收养法','担保法','合同法','物权法','侵权责任法','民法总则']
        for short in old_titles:
            rows=c.execute('SELECT status,effective_until FROM current_versions WHERE compact_title=?',('中华人民共和国'+short,)).fetchall()
            assert rows and all(r['status']=='已废止' and r['effective_until']=='2021-01-01' for r in rows),short
        companies=[dict(r) for r in c.execute("SELECT version_date,status FROM current_versions WHERE compact_title='中华人民共和国公司法' ORDER BY version_date")]
        assert companies[-1]['status']=='现行有效' and all(r['status']=='已修改' for r in companies[:-1])
        assert c.execute("SELECT count(*) FROM current_versions WHERE status='尚未生效' AND effective_from<=date('now','+8 hours')").fetchone()[0]==0
        # All source references, including cross-document repeal clauses, exist.
        missing=c.execute("SELECT count(*) FROM effectivity e,json_each(e.evidence) j LEFT JOIN versions v ON v.id=json_extract(j.value,'$.source_version_id') WHERE v.id IS NULL").fetchone()[0]
        assert missing==0
        missing_units=c.execute("SELECT count(*) FROM effectivity e,json_each(e.evidence) j LEFT JOIN units u ON u.id=json_extract(j.value,'$.unit_id') WHERE coalesce(json_extract(j.value,'$.unit_id'),'')<>'' AND (u.id IS NULL OR u.version_id<>json_extract(j.value,'$.source_version_id'))").fetchone()[0]
        assert missing_units==0
    page=catalog.search_laws('民法55',view='articles')
    assert page['items'][0]['status']=='现行有效'
    bookmark=catalog.get_statuses(civil['id'])
    assert bookmark['items'][0]['status']=='现行有效'
    original=catalog.get_article(version_id=civil['id'],article_number=1260)
    assert '现行有效' in original['citation']
    assert original['version']['status_evidence']
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        for endpoint,params in [('search',{'query':'民法55'}),('statuses',{'version_ids':civil['id']})]:
            query=urllib.parse.urlencode(params)
            with opener.open(f'http://127.0.0.1:{server.server_port}/api/{endpoint}?{query}',timeout=20) as response:result=json.load(response)
            assert result['items'][0]['status']=='现行有效'
    finally:server.shutdown();server.server_close();thread.join(timeout=5)
    request={'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'search_laws','arguments':{'query':'民法55'}}}
    proc=subprocess.run([sys.executable,'-X','utf8',str(BASE/'mcp_server.py')],input=json.dumps(request)+'\n',capture_output=True,text=True,encoding='utf-8',check=True,timeout=30)
    result=json.loads(proc.stdout)['result'];assert not result['isError']
    assert result['structuredContent']['items'][0]['status']=='现行有效'
    report={'versions':count,'statuses':statuses,'civil_code':{'status':civil['status'],'effective_from':civil['effective_from']},'civil_repealed_laws':len(old_titles),'company_versions':companies,'evidence_integrity':'passed','http':'passed','stdio_mcp':'passed','bookmarks':'passed','as_of':civil['status_as_of']}
    atomic_json(DATA/'effectivity_acceptance_report.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':check()
