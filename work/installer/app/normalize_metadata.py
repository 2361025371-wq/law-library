from storage import resolve_source
"""Re-evaluate title metadata from cached text after parser refinements.

Use with the web service stopped. Text, original sources and opaque IDs stay put.
"""
import json
from pathlib import Path
import sqlite3
import time
from parsing import metadata,tokens,compact
from storage import DB,DATA,CONFIG,atomic_json


def normalize():
    started=time.time();c=sqlite3.connect(DB);c.row_factory=sqlite3.Row
    changed=[];reindexed=set();root=Path(CONFIG['source_root'])
    try:
        rows=c.execute('SELECT v.*,s.sha256,s.source_path,s.source_rel FROM versions v JOIN sources s ON s.source_rel=v.primary_source').fetchall()
        for row in rows:
            cache=DATA/'cache'/(row['sha256']+'-v1.json')
            if not cache.exists():continue
            raw=json.loads(cache.read_text(encoding='utf-8'));m=metadata(resolve_source(row['source_rel']),root,raw['lines'])
            if row['title']==m['title'] and row['family_id']==m['family_id']:continue
            c.execute('INSERT OR IGNORE INTO families VALUES (?,?,?,?,?,?)',[m[k] for k in ('family_id','title','compact_title','category','subtype','region')])
            oldtokens=tokens(row['title'],legacy=True);newtokens=tokens(m['title'])
            if oldtokens!=newtokens:
                rid=c.execute('SELECT rowid FROM versions WHERE id=?',(row['id'],)).fetchone()[0]
                c.execute("INSERT INTO title_fts(title_fts,rowid,tokens) VALUES ('delete',?,?)",(rid,oldtokens))
                c.execute('INSERT INTO title_fts(rowid,tokens) VALUES (?,?)',(rid,newtokens))
                for u in c.execute('SELECT rowid,content FROM units WHERE version_id=?',(row['id'],)).fetchall():
                    c.execute("INSERT INTO unit_fts(unit_fts,rowid,tokens) VALUES ('delete',?,?)",(u['rowid'],tokens(row['title']+' '+u['content'],legacy=True)))
                    c.execute('INSERT INTO unit_fts(rowid,tokens) VALUES (?,?)',(u['rowid'],tokens(m['title']+' '+u['content'])))
                reindexed.add(row['id'])
            c.execute('UPDATE versions SET title=?,compact_title=?,family_id=?,authority_candidate=? WHERE id=?',(m['title'],m['compact_title'],m['family_id'],m['authority_candidate'],row['id']))
            changed.append({'before':row['title'],'after':m['title'],'version_id':row['id']})
        hidden=list(c.execute('SELECT u.rowid,u.version_id,u.content,v.title FROM units u JOIN versions v ON v.id=u.version_id WHERE instr(u.compact_content,char(8203))>0 OR instr(u.compact_content,char(8204))>0 OR instr(u.compact_content,char(8205))>0 OR instr(u.compact_content,char(65279))>0'))
        for u in hidden:
            if u['version_id'] not in reindexed:
                c.execute("INSERT INTO unit_fts(unit_fts,rowid,tokens) VALUES ('delete',?,?)",(u['rowid'],tokens(u['title']+' '+u['content'],legacy=True)))
                c.execute('INSERT INTO unit_fts(rowid,tokens) VALUES (?,?)',(u['rowid'],tokens(u['title']+' '+u['content'])))
            c.execute('UPDATE units SET compact_content=? WHERE rowid=?',(compact(u['content']),u['rowid']))
        c.execute('DELETE FROM families WHERE id NOT IN (SELECT family_id FROM versions)')
        c.execute('UPDATE versions SET latest_local=0')
        c.execute('UPDATE versions SET latest_local=1 WHERE version_date=(SELECT max(v.version_date) FROM versions v WHERE v.family_id=versions.family_id)')
        total=c.execute('SELECT count(*) FROM families').fetchone()[0]
        c.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',('families',json.dumps(total)))
        c.commit();c.execute('PRAGMA optimize')
        summary={r['key']:json.loads(r['value']) for r in c.execute('SELECT * FROM metadata')};atomic_json(DATA/'import_summary.json',summary)
        report={'changed_count':len(changed),'normalized_search_units':len(hidden),'elapsed_seconds':round(time.time()-started,2),'examples':changed[:80]};atomic_json(DATA/'metadata_normalization.json',report)
        print(json.dumps(report,ensure_ascii=False,indent=2))
    finally:c.close()


if __name__=='__main__':normalize()
