"""Remove confirmed duplicate TOC units while preserving operative article IDs."""
from datetime import datetime
import json
import sqlite3
import time
from parsing import contents_span,HEADING,tokens,token_set
from storage import DB,DATA,atomic_json


def repair():
    started=time.perf_counter();c=sqlite3.connect(DB,timeout=60);c.row_factory=sqlite3.Row
    backup=[];removed_total=0
    try:
        c.execute('PRAGMA journal_mode=DELETE');c.execute('BEGIN IMMEDIATE')
        versions=c.execute('SELECT id,title,unit_count,article_count FROM versions WHERE article_count>0 AND unit_count-article_count>=5').fetchall()
        for n,v in enumerate(versions,1):
            head=c.execute('SELECT kind FROM units WHERE version_id=? ORDER BY ordinal LIMIT 6',(v['id'],)).fetchall()
            if any(x['kind']=='article' for x in head) or sum(x['kind']=='heading' for x in head)<3:continue
            headers=c.execute('SELECT id,ordinal,kind,label FROM units WHERE version_id=? ORDER BY ordinal',(v['id'],)).fetchall()
            span=contents_span([{'text':r['label'] if r['kind'] in ('heading','article') else '正文'} for r in headers])
            if not span:continue
            deleted=headers[span[0]:span[1]]
            if not deleted or any(r['kind']!='heading' for r in deleted):continue
            ids={r['id'] for r in deleted}
            rows=[dict(r) for r in c.execute('SELECT rowid,* FROM units WHERE version_id=? ORDER BY ordinal',(v['id'],))]
            remaining=[r for r in rows if r['id'] not in ids]
            assert sum(r['kind']=='article' for r in remaining)==v['article_count']
            old_tokens=set();new_tokens=set()
            for r in rows:
                ts=token_set(r['content']);old_tokens.update(ts)
                if r['id'] not in ids:new_tokens.update(ts)
            backup.append({'version_id':v['id'],'title':v['title'],'removed_units':[r for r in rows if r['id'] in ids],
                           'previous_positions':[{'id':r['id'],'ordinal':r['ordinal'],'hierarchy':r['hierarchy']} for r in remaining]})
            for r in rows:
                if r['id'] not in ids:continue
                c.execute("INSERT INTO unit_fts(unit_fts,rowid,tokens) VALUES ('delete',?,?)",(r['rowid'],tokens(v['title']+' '+r['content'])))
                c.execute('DELETE FROM units WHERE id=?',(r['id'],))
            hierarchy={'编':'','分编':'','章':'','节':''}
            for ordinal,r in enumerate(remaining,1):
                h=HEADING.match(r['label']) if r['kind']=='heading' else None
                if h:
                    keys=list(hierarchy);index=keys.index(h[1])
                    for key in keys[index+1:]:hierarchy[key]=''
                    hierarchy[h[1]]=r['content']
                c.execute('UPDATE units SET ordinal=?,hierarchy=? WHERE id=?',(ordinal,json.dumps(hierarchy,ensure_ascii=False),r['id']))
            if old_tokens!=new_tokens:
                rid=c.execute('SELECT rowid FROM versions WHERE id=?',(v['id'],)).fetchone()[0]
                c.execute("INSERT INTO document_fts(document_fts,rowid,tokens) VALUES ('delete',?,?)",(rid,' '.join(sorted(old_tokens))))
                c.execute('INSERT INTO document_fts(rowid,tokens) VALUES (?,?)',(rid,' '.join(sorted(new_tokens))))
            c.execute('UPDATE versions SET unit_count=? WHERE id=?',(len(remaining),v['id']))
            removed_total+=len(deleted)
            if len(backup)%25==0:print(json.dumps({'checked':n,'repaired':len(backup),'removed_toc_units':removed_total}),flush=True)
        if removed_total:
            c.execute('UPDATE metadata SET value=? WHERE key=?',(json.dumps(c.execute('SELECT count(*) FROM units').fetchone()[0]),'units'))
            # Archive removed derived units and old positions before committing.
            backup_path=DATA/('toc_repair_backup_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.json')
            atomic_json(backup_path,backup)
        else:backup_path=None
        assert c.execute('SELECT count(*) FROM units').fetchone()[0]==c.execute('SELECT count(*) FROM unit_fts').fetchone()[0]
        missing=c.execute("SELECT count(*) FROM effectivity e,json_each(e.evidence) j LEFT JOIN units u ON u.id=json_extract(j.value,'$.unit_id') WHERE coalesce(json_extract(j.value,'$.unit_id'),'')<>'' AND u.id IS NULL").fetchone()[0]
        assert missing==0,'效力原文依据不可丢失'
        c.execute("INSERT INTO unit_fts(unit_fts) VALUES ('integrity-check')")
        c.execute("INSERT INTO document_fts(document_fts) VALUES ('integrity-check')")
        c.commit()
        summary={'versions_repaired':len(backup),'toc_units_removed':removed_total,'articles_removed':0,'remaining_article_ids_preserved':True,
                 'backup':str(backup_path) if backup_path else '', 'seconds':round(time.perf_counter()-started,2),
                 'examples':[{'version_id':r['version_id'],'title':r['title'],'removed':len(r['removed_units'])} for r in backup[:30]]}
        atomic_json(DATA/'toc_repair_report.json',summary)
        metadata={r['key']:json.loads(r['value']) for r in c.execute('SELECT * FROM metadata')};atomic_json(DATA/'import_summary.json',metadata)
        print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
        return summary
    except BaseException:c.rollback();raise
    finally:c.close()


if __name__=='__main__':repair()
