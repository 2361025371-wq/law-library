"""Read-only corpus checks for relaxed article queries, HTTP and stdio MCP."""
from http.server import ThreadingHTTPServer
import json
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
import catalog
from app import Handler
from storage import BASE,DATA,atomic_json


def check():
    report={'checks':[]}
    reference=catalog.search_laws('民法典第55条',view='articles')
    assert reference['total']==1,reference['total']
    expected=[x['unit_id'] for x in reference['items']]
    queries=['民法典55条','民法典55','民法55','民法五十五','民法典五十五条','《民法典》５５','民法典 第 55 条','中华人民共和国民法典55']
    for query in queries:
        result=catalog.search_laws(query,view='articles')
        assert [x['unit_id'] for x in result['items']]==expected,query
        report['checks'].append({'query':query,'total':result['total'],'elapsed_ms':result['elapsed_ms'],'normalized_query':result['query_interpretation']['normalized_query']})
    unit=catalog.get_article(unit_id=expected[0],context=0)['unit']
    assert unit['article_number']==55 and unit['article_suffix']==0
    # Use words present in this exact source; this checks selection, not a legal assertion.
    body_term=unit['content'].partition('条')[2].strip()[:4]
    assert len(body_term)==4
    mixed=catalog.search_laws('民法55 '+body_term,view='articles')
    assert [x['unit_id'] for x in mixed['items']]==expected
    assert mixed['query_interpretation']['content_terms']==[body_term]
    criminal=catalog.search_laws('刑法133之一',view='articles')
    strict=catalog.search_laws('刑法第一百三十三条之一',view='articles')
    assert criminal['total']>0
    assert [x['unit_id'] for x in criminal['items']]==[x['unit_id'] for x in strict['items']]
    assert all(x['title']=='中华人民共和国刑法' for x in criminal['items'])
    ecology=catalog.search_laws('生态环境法典55',view='articles')
    assert ecology['total']>0 and all(x['title']=='中华人民共和国生态环境法典' for x in ecology['items'])
    company=catalog.search_laws('公司法55',view='articles')
    assert company['total']>1 and all(x['title'].startswith('中华人民共和国公司法') for x in company['items'])
    latest=catalog.search_laws('公司法55',view='articles',latest_local=True)
    assert latest['total']>=1 and all(x['latest_local'] for x in latest['items'])
    assert catalog.search_laws('民法55',category='司法解释')['total']==0
    assert catalog.search_laws('民法99999')['total']==0
    for query in ['民法典2024年','民法典55万元','民法典55%','民法典〔2024〕55号','55']:
        assert catalog.search_laws(query)['article_number'] is None,query
    ambiguous=catalog.search_laws('劳动55')
    assert ambiguous['total']==0 and ambiguous['query_interpretation']['needs_clarification']
    # Both transport paths must return the same actual source IDs.
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        query=urllib.parse.urlencode({'query':'民法55','view':'articles'})
        with opener.open(f'http://127.0.0.1:{server.server_port}/api/search?{query}',timeout=20) as response: result=json.load(response)
        assert [x['unit_id'] for x in result['items']]==expected
        with opener.open(f'http://127.0.0.1:{server.server_port}/api/health',timeout=5) as response: health=json.load(response)
        assert health['version']==__import__("settings").VERSION
        report['http']='passed'
    finally:server.shutdown();server.server_close();thread.join(timeout=5)
    requests=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}},
              {'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'search_laws','arguments':{'query':'民法55','view':'articles'}}}]
    proc=subprocess.run([sys.executable,'-X','utf8',str(BASE/'mcp_server.py')],input='\n'.join(json.dumps(x,ensure_ascii=False) for x in requests)+'\n',capture_output=True,text=True,encoding='utf-8',timeout=30,check=True)
    replies=[json.loads(line) for line in proc.stdout.splitlines()]
    assert replies[0]['result']['serverInfo']['version']==__import__("settings").VERSION
    assert not replies[1]['result']['isError']
    assert [x['unit_id'] for x in replies[1]['result']['structuredContent']['items']]==expected
    report.update(stdio_mcp='passed',civil_unit_id=expected[0],criminal_versions=strict['total'],company_versions=company['total'],ecology_versions=ecology['total'],mixed_keywords='passed',negative_cases='passed',version_filters='passed')
    atomic_json(DATA/'query_acceptance_report.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))


if __name__=='__main__':check()
