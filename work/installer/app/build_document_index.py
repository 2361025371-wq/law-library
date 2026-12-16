"""Version-level body-token index for exact short-word document searches."""
import json
import sqlite3
import time
from parsing import token_set
from storage import DB,DATA,atomic_json


def build():
    c=sqlite3.connect(DB);c.row_factory=sqlite3.Row;start=time.time()
    try:
        c.execute("INSERT OR REPLACE INTO metadata VALUES ('document_fts','false')")
        c.execute('DROP TABLE IF EXISTS document_fts')
        c.execute("CREATE VIRTUAL TABLE document_fts USING fts5(tokens,content='',detail='none',tokenize='unicode61 remove_diacritics 0')")
        c.commit();rows=c.execute('SELECT rowid,id FROM versions ORDER BY rowid').fetchall()
        for i,v in enumerate(rows,1):
            ts=set()
            for u in c.execute('SELECT content FROM units WHERE version_id=? ORDER BY ordinal',(v['id'],)):ts.update(token_set(u['content']))
            c.execute('INSERT INTO document_fts(rowid,tokens) VALUES (?,?)',(v['rowid'],' '.join(sorted(ts))))
            if i%1000==0:
                c.commit();print(json.dumps({'current':i,'total':len(rows),'elapsed':round(time.time()-start,1)}),flush=True)
        c.execute("INSERT INTO document_fts(document_fts) VALUES ('optimize')")
        c.execute("INSERT INTO document_fts(document_fts) VALUES ('integrity-check')")
        c.execute("INSERT OR REPLACE INTO metadata VALUES ('document_fts','true')");c.commit()
        summary={r['key']:json.loads(r['value']) for r in c.execute('SELECT * FROM metadata')};atomic_json(DATA/'import_summary.json',summary)
        print(json.dumps({'completed':len(rows),'elapsed_seconds':round(time.time()-start,2)}),flush=True)
    finally:c.close()


if __name__=='__main__':build()
