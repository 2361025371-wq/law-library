"""Offline additive import: build cases with the existing importer, then merge a copy."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time
from uuid import uuid4
from storage import BASE,DATA,DB,RUNTIME,CONFIG,atomic_json
from parsing import compact,tokens,token_set
from case_support import SCHEMA,CATEGORY
from effectivity import VIEW_SCHEMA

def merge(incoming,target):
    """Insert new rows only; existing law IDs, text and index rows are untouched."""
    conn=sqlite3.connect(target);conn.row_factory=sqlite3.Row
    other=sqlite3.connect(incoming);other.row_factory=sqlite3.Row
    added=0
    try:
        conn.execute(SCHEMA)
        conn.execute('BEGIN')
        for row in other.execute('SELECT * FROM versions'):
            vid=row['id']
            if conn.execute('SELECT 1 FROM versions WHERE id=?',(vid,)).fetchone():continue
            family=other.execute('SELECT * FROM families WHERE id=?',(row['family_id'],)).fetchone()
            conn.execute('INSERT OR IGNORE INTO families VALUES (?,?,?,?,?,?)',tuple(family))
            keys=row.keys()
            cur=conn.execute('INSERT INTO versions('+','.join(keys)+') VALUES ('+','.join('?' for _ in keys)+')',tuple(row))
            rid=cur.lastrowid
            conn.execute('INSERT INTO title_fts(rowid,tokens) VALUES (?,?)',(rid,tokens(row['title'])))
            body=set()
            for unit in other.execute('SELECT * FROM units WHERE version_id=? ORDER BY ordinal',(vid,)):
                cur=conn.execute('INSERT INTO units('+','.join(unit.keys())+') VALUES ('+','.join('?' for _ in unit)+')',tuple(unit))
                conn.execute('INSERT INTO unit_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(row['title']+' '+unit['content'])))
                body.update(token_set(unit['content']))
            conn.execute('INSERT INTO document_fts(rowid,tokens) VALUES (?,?)',(rid,' '.join(sorted(body))))
            for source in other.execute('SELECT * FROM sources WHERE version_id=?',(vid,)):
                existing=conn.execute('SELECT sha256 FROM sources WHERE source_rel=?',(source['source_rel'],)).fetchone()
                if existing:raise ValueError('已收录原件发生变化，请使用完整索引更新：'+source['source_rel'])
                conn.execute('INSERT INTO sources VALUES ('+','.join('?' for _ in source)+')',tuple(source))
            case=other.execute('SELECT * FROM case_metadata WHERE version_id=?',(vid,)).fetchone()
            conn.execute('INSERT INTO case_metadata VALUES ('+','.join('?' for _ in case)+')',tuple(case))
            added+=1
        conn.execute('DROP VIEW IF EXISTS current_versions');conn.execute(VIEW_SCHEMA)
        if added:
            meta={'source_files':conn.execute('SELECT count(*) FROM sources').fetchone()[0],'versions':conn.execute('SELECT count(*) FROM versions').fetchone()[0],'families':conn.execute('SELECT count(*) FROM families').fetchone()[0],'units':conn.execute('SELECT count(*) FROM units').fetchone()[0],'articles':conn.execute("SELECT count(*) FROM units WHERE kind='article'").fetchone()[0],'source_bytes':conn.execute('SELECT sum(size) FROM sources').fetchone()[0],'data_version':'laws-cases-'+uuid4().hex[:16],'data_updated_at':datetime.now(timezone.utc).isoformat(),'indexed_at':datetime.now().strftime('%Y-%m-%d %H:%M:%S'),'guiding_cases':{'count':conn.execute("SELECT count(*) FROM versions WHERE category=?",(CATEGORY,)).fetchone()[0],'issuers':dict(conn.execute('SELECT issuer,count(*) FROM case_metadata GROUP BY issuer'))}}
            for key,value in meta.items():conn.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',(key,json.dumps(value,ensure_ascii=False)))
        conn.commit()
        return added
    except BaseException:conn.rollback();raise
    finally:conn.close();other.close()

def run(source,expected=0):
    source=Path(source).resolve()
    paths=sorted(p for p in source.rglob('*.docx') if not p.name.startswith('~$'))
    if not paths or expected and len(paths)!=expected:raise ValueError('案例数量不符合预期：'+str(len(paths)))
    destination=Path(CONFIG['source_root'])/CATEGORY
    destination.mkdir(parents=True,exist_ok=True)
    for path in paths:
        # Keep publisher directories; ignore the archive's outer wrapper.
        publisher=next((part for part in path.parts if part in ('最高人民法院指导性案例','最高人民检察院指导性案例')),None)
        if publisher is None:raise ValueError('无法确定案例发布机关：'+path.name)
        dest=destination/publisher/path.name;dest.parent.mkdir(exist_ok=True)
        if dest.exists() and hashlib.sha256(dest.read_bytes()).digest()!=hashlib.sha256(path.read_bytes()).digest():raise ValueError('目标已有不同原件：'+path.name)
        if not dest.exists():shutil.copy2(path,dest)
    notes=list(source.rglob('说明.txt'))
    if notes:shutil.copy2(notes[0],destination/'案例来源说明.txt')
    stage=RUNTIME/'case-import';stage.mkdir(parents=True,exist_ok=True)
    env={**os.environ,'LAW_DATA_DIR':str(stage),'LAW_SOURCE_ROOT':CONFIG['source_root']}
    subprocess.run([sys.executable,'-X','utf8',str(BASE/'ingest.py'),'--category',CATEGORY],env=env,check=True)
    incoming=stage/'laws.sqlite3'
    check=sqlite3.connect(incoming)
    try:
        count=check.execute('SELECT count(*) FROM versions').fetchone()[0]
        failures=check.execute("SELECT count(*) FROM sources WHERE extraction_status<>'已提取'").fetchone()[0]
        if failures or count!=len(paths):raise ValueError('案例提取未全部成功，未修改主数据库')
    finally:check.close()
    staged=DATA/'laws.cases.build.sqlite3'
    # Use the same operator lock as the existing full-index builder.
    with (DATA/'import.lock').open('a+b') as lock:
        if os.name=='nt':
            import msvcrt
            lock.seek(0);lock.write(b'0');lock.flush();lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        shutil.copy2(DB,staged)
        added=merge(incoming,staged)
        conn=sqlite3.connect(staged)
        try:
            assert conn.execute('PRAGMA foreign_key_check').fetchone() is None
            assert conn.execute('SELECT count(*) FROM case_metadata').fetchone()[0]==len(paths)
        finally:conn.close()
        if added:
            backup=DATA/'backups';backup.mkdir(exist_ok=True)
            shutil.copy2(DB,backup/('laws.before-cases-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.sqlite3'))
            for attempt in range(80):
                try:os.replace(staged,DB);break
                except PermissionError:
                    if attempt==79:raise
                    time.sleep(.25)
        else:staged.unlink()
    report={'case_files':len(paths),'case_versions':count,'added':added,'failures':failures,'finished_at':datetime.now(timezone.utc).isoformat()}
    atomic_json(DATA/'case_import_report.json',report)
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--source',required=True);parser.add_argument('--expected',type=int,default=0);args=parser.parse_args()
    print(json.dumps(run(args.source,args.expected),ensure_ascii=False,indent=2))
