"""Refresh exact named repeal links from bounded FTS candidates."""
import json
import sqlite3
from effectivity import extract_document,base_title,RULE_VERSION
from parsing import fts_expression
from storage import DB,DATA,atomic_json


def repair():
    c=sqlite3.connect(DB,timeout=60);c.row_factory=sqlite3.Row;changes=[]
    try:
        c.execute('BEGIN IMMEDIATE')
        expr=fts_expression(['同时废止','一并废止','予以废止'],match='any')
        ids=[r[0] for r in c.execute('SELECT DISTINCT u.version_id FROM unit_fts JOIN units u ON u.rowid=unit_fts.rowid WHERE unit_fts MATCH ?',(expr,))]
        versions={r['id']:dict(r) for r in c.execute('SELECT id,title,category,region,version_date,status_basis FROM versions')}
        lookup={}
        for v in versions.values():lookup.setdefault((v['category'],v['region'],base_title(v['title'])),[]).append(v)
        for vid in ids:
            source=versions[vid]
            units=[dict(r) for r in c.execute('SELECT id,content,locator FROM units WHERE version_id=? ORDER BY ordinal',(vid,))]
            record=extract_document(source,units)
            if not record['effective_from'] or record['review_reason']:continue
            for event in record['repeals']:
                for title in event['targets']:
                    for target in lookup.get((source['category'],source['region'],base_title(title)),[]):
                        when=record['effective_from']
                        if target['id']==vid or target['version_date']>when:continue
                        current=c.execute('SELECT * FROM effectivity WHERE version_id=?',(target['id'],)).fetchone()
                        if current is None or current['effective_until'] and current['effective_until']<=when:continue
                        evidence=json.loads(current['evidence'])
                        evidence.append({**event,'kind':'repealed_by','date':when,'source_title':source['title'],'target_title':title})
                        basis=current['basis']+'；原文明确终止日期 '+when+'（'+event['status']+'），依据《'+source['title']+'》'
                        changes.append({'version_id':target['id'],'title':target['title'],'date':when,'source_version_id':vid,
                                        'previous':{'effective_until':current['effective_until'],'termination_status':current['termination_status'],'basis':current['basis'],'evidence':current['evidence']}})
                        c.execute('UPDATE effectivity SET effective_until=?,termination_status=?,basis=?,evidence=?,rule_version=? WHERE version_id=?',
                                  (when,event['status'],basis,json.dumps(evidence,ensure_ascii=False),RULE_VERSION,target['id']))
        if changes:atomic_json(DATA/'repeal_link_repair_backup.json',changes)
        summary=json.loads(c.execute("SELECT value FROM metadata WHERE key='effectivity'").fetchone()[0])
        summary['statuses']={r[0]:r[1] for r in c.execute('SELECT status,count(*) FROM current_versions GROUP BY status')}
        summary['with_termination']=c.execute("SELECT count(*) FROM effectivity WHERE effective_until<>''").fetchone()[0]
        c.execute("UPDATE metadata SET value=? WHERE key='effectivity'",(json.dumps(summary,ensure_ascii=False),))
        c.commit();atomic_json(DATA/'effectivity_report.json',summary)
        report={'source_candidates':len(ids),'links_repaired':len(changes),'examples':[{k:v for k,v in r.items() if k!='previous'} for r in changes[:25]]}
        atomic_json(DATA/'repeal_link_repair_report.json',report)
        print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
    except BaseException:c.rollback();raise
    finally:c.close()


if __name__=='__main__':repair()
