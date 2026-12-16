"""Read-only acceptance checks for imported guiding cases and original law IDs."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import catalog
import mcp_server
from parsing import extract_bytes
from storage import connect,resolve_source,DATA,atomic_json

def main():
    with connect() as conn:
        # This is an offline full-corpus scan, outside HTTP query budgets.
        conn.set_progress_handler(None,0)
        rows=[dict(r) for r in conn.execute('SELECT * FROM case_metadata')]
        assert len(rows)==540
        counts=Counter(r['issuer'] for r in rows)
        assert counts=={'最高人民法院':279,'最高人民检察院':261},counts
        for issuer,maximum in [('最高人民法院',279),('最高人民检察院',261)]:
            assert {r['case_number'] for r in rows if r['issuer']==issuer}==set(range(1,maximum+1))
        assert all(r['source_url'].startswith('http') for r in rows)
        assert conn.execute("SELECT count(*) FROM versions WHERE category<>'指导案例'").fetchone()[0]==31803
        assert conn.execute("SELECT count(*) FROM units u JOIN versions v ON v.id=u.version_id WHERE v.category<>'指导案例'").fetchone()[0]==1405130
        for row in rows:
            source=conn.execute('SELECT * FROM sources WHERE version_id=?',(row['version_id'],)).fetchone()
            raw=resolve_source(source['source_rel']).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==source['sha256']
            expected='\n'.join(x['text'] for x in extract_bytes(raw)['lines'])
            actual='\n'.join(r[0] for r in conn.execute('SELECT content FROM units WHERE version_id=? ORDER BY ordinal',(row['version_id'],)))
            assert actual==expected,source['source_rel']
            version=conn.execute('SELECT * FROM current_versions WHERE id=?',(row['version_id'],)).fetchone()
            assert version['status']=='指导状态待核验'
            assert version['article_count']==0
        assert conn.execute('PRAGMA foreign_key_check').fetchone() is None
    checks=[]
    for query,issuer,number in [('指导案例1号','最高人民法院',1),('指导性案例045号','最高人民法院',45),('指导性案例279号','最高人民法院',279),('检例第001号','最高人民检察院',1),('检例第261号','最高人民检察院',261)]:
        result=catalog.search_laws(query,category='指导案例')
        assert result['total']==1,(query,result['total'])
        item=result['items'][0]
        assert item['case_info']['issuer']==issuer and item['case_info']['case_number']==number
        law=catalog.get_law(item['version_id'],include_index=True)
        assert law['sources'] and law['outline']
        checks.append({'query':query,'total':result['total'],'outline_sections':len(law['outline'])})
    assert catalog.search_laws(category='指导案例')['total']==540
    assert catalog.search_laws(category='指导案例',subtype='最高人民法院')['total']==279
    assert catalog.search_laws(category='指导案例',subtype='最高人民检察院')['total']==261
    assert catalog.search_laws('民法55',view='articles')['total']==1
    result=mcp_server.handle({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'search_laws','arguments':{'query':'指导案例1号','category':'指导案例'}}})
    assert not result['result']['isError'] and result['result']['structuredContent']['total']==1
    report={'cases':540,'issuers':dict(counts),'source_urls':len(rows),'source_fingerprints':'all 540 passed','source_text_roundtrips':'all 540 passed','case_status':'独立标记，未套用法规效力规则','original_law_versions':31803,'original_law_units':1405130,'queries':checks,'mcp':'passed','foreign_keys':'passed'}
    atomic_json(DATA/'case_acceptance_report.json',report)
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
