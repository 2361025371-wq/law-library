from storage import resolve_source
"""Retry explicitly failed sources after a parser compatibility fix.

Run after a full build, with the UI stopped. Existing successful text is kept.
"""
import json
import sys
from pathlib import Path
import sqlite3
from storage import DB,DATA,CONFIG,atomic_json
from parsing import extract_bytes,metadata,make_units,digest,compact,tokens


def repair(all_rtf=False):
    c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;fixed=[];remaining=[];rebuild_document_index=False
    try:
        rows=list(c.execute("SELECT * FROM sources WHERE extraction_status='提取失败'"+(" OR real_format='rtf'" if all_rtf else '')))
        flag=c.execute("SELECT value FROM metadata WHERE key='document_fts'").fetchone()
        if rows and flag and json.loads(flag[0]):
            rebuild_document_index=True;c.execute("UPDATE metadata SET value='false' WHERE key='document_fts'");c.commit()
        for row in rows:
            c.execute('SAVEPOINT repair')
            try:
                path=resolve_source(row['source_rel']);raw=path.read_bytes()
                if __import__('hashlib').sha256(raw).hexdigest()!=row['sha256']:raise ValueError('原文件改变，须重新导入')
                extracted=extract_bytes(raw);lines=extracted['lines'];meta=metadata(path,Path(CONFIG['source_root']),lines)
                body_hash=digest('\n'.join(x['text'] for x in lines));vid='v_'+digest(meta['family_id']+'\0'+meta['version_date']+'\0'+body_hash)[:28]
                warnings=extracted['warnings'];units=make_units(lines,vid)
                c.execute('INSERT OR IGNORE INTO families VALUES (?,?,?,?,?,?)',[meta[k] for k in ('family_id','title','compact_title','category','subtype','region')])
                if not c.execute('SELECT 1 FROM versions WHERE id=?',(vid,)).fetchone():
                    values={**meta,'id':vid,'status':'效力待核验','status_basis':'尚未核验官方效力元数据','body_sha256':body_hash,'warnings':json.dumps(warnings,ensure_ascii=False),'primary_source':row['source_rel'],'unit_count':len(units),'article_count':sum(u['kind']=='article' for u in units),'preview':'\n'.join(x['text'] for x in lines[:7])[:550]}
                    values['effective_evidence']=json.dumps(values['effective_evidence'],ensure_ascii=False)
                    cur=c.execute('INSERT INTO versions('+','.join(values)+') VALUES ('+','.join('?' for _ in values)+')',list(values.values()))
                    c.execute('INSERT INTO title_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(meta['title'])))
                    for u in units:
                        cur=c.execute('INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?)',(u['id'],vid,u['ordinal'],u['kind'],u['label'],u['article_number'],u['article_suffix'],json.dumps(u['hierarchy'],ensure_ascii=False),u['locator'],u['content'],compact(u['content'])))
                        c.execute('INSERT INTO unit_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(meta['title']+' '+u['content'])))
                c.execute("UPDATE sources SET version_id=?,real_format=?,extraction_status='已提取',error='',warnings=? WHERE id=?",(vid,extracted['format'],json.dumps(warnings,ensure_ascii=False),row['id']))
                old=row['version_id']
                if not c.execute('SELECT 1 FROM sources WHERE version_id=?',(old,)).fetchone():
                    for u in c.execute('SELECT rowid,content FROM units WHERE version_id=?',(old,)).fetchall():
                        old_title=c.execute('SELECT title FROM versions WHERE id=?',(old,)).fetchone()[0]
                        c.execute("INSERT INTO unit_fts(unit_fts,rowid,tokens) VALUES ('delete',?,?)",(u['rowid'],tokens(old_title+' '+u['content'],legacy=True)))
                    c.execute('DELETE FROM units WHERE version_id=?',(old,))
                    oldv=c.execute('SELECT rowid,title FROM versions WHERE id=?',(old,)).fetchone()
                    if oldv:
                        c.execute("INSERT INTO title_fts(title_fts,rowid,tokens) VALUES ('delete',?,?)",(oldv['rowid'],tokens(oldv['title'],legacy=True)))
                        c.execute('DELETE FROM versions WHERE id=?',(old,))
                atomic_json(DATA/'cache'/(row['sha256']+'-v1.json'),extracted)
                fixed.append(row['source_rel']);c.execute('RELEASE repair')
            except Exception as exc:
                c.execute('ROLLBACK TO repair');c.execute('RELEASE repair');remaining.append({'path':row['source_rel'],'error':str(exc)})
        c.execute('DELETE FROM families WHERE id NOT IN (SELECT family_id FROM versions)')
        c.execute('UPDATE versions SET source_count=(SELECT count(*) FROM sources s WHERE s.version_id=versions.id),latest_local=0')
        c.execute('UPDATE versions SET latest_local=1 WHERE version_date=(SELECT max(v.version_date) FROM versions v WHERE v.family_id=versions.family_id)')
        summary={r['key']:json.loads(r['value']) for r in c.execute('SELECT * FROM metadata')}
        summary.update(versions=c.execute('SELECT count(*) FROM versions').fetchone()[0],families=c.execute('SELECT count(*) FROM families').fetchone()[0],units=c.execute('SELECT count(*) FROM units').fetchone()[0],articles=c.execute("SELECT count(*) FROM units WHERE kind='article'").fetchone()[0],extraction_counts=dict(c.execute('SELECT extraction_status,count(*) FROM sources GROUP BY extraction_status')),formats=dict(c.execute('SELECT real_format,count(*) FROM sources GROUP BY real_format')))
        for k,v in summary.items():c.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',(k,json.dumps(v,ensure_ascii=False)))
        c.commit();atomic_json(DATA/'import_summary.json',summary)
        atomic_json(DATA/'repair_report.json',{'fixed':fixed,'remaining':remaining})
        print(json.dumps({'fixed':fixed,'remaining':remaining},ensure_ascii=False,indent=2))
    finally:c.close()
    if rebuild_document_index:
        from build_document_index import build
        build()


if __name__=='__main__':repair('--all-rtf' in sys.argv)
