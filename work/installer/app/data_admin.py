"""Offline operator commands. None of these commands is exposed over HTTP/MCP."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import time
from uuid import uuid4
from storage import DB,DATA,atomic_json

REQUIRED={'families','versions','sources','units','metadata','unit_fts','title_fts','document_fts','effectivity','current_versions'}

def open_ro(path):
    conn=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    conn.row_factory=sqlite3.Row
    conn.execute('PRAGMA query_only=ON')
    return conn

def inspect(path=DB,full=False):
    conn=open_ro(path)
    try:
        found={r[0] for r in conn.execute('SELECT name FROM sqlite_master')}
        if not REQUIRED<=found: raise ValueError('缺少表、效力视图或检索索引：'+','.join(sorted(REQUIRED-found)))
        schema=conn.execute("SELECT value FROM metadata WHERE key='schema_version'").fetchone()
        if not schema or str(json.loads(schema[0]))!='1': raise ValueError('不兼容的数据结构版本')
        counts={table:conn.execute('SELECT count(*) FROM '+table).fetchone()[0] for table in ('sources','versions','units','effectivity')}
        if not counts['versions']: raise ValueError('数据库为空')
        if conn.execute('PRAGMA quick_check').fetchone()[0]!='ok': raise ValueError('数据库完整性检查失败')
        if conn.execute('PRAGMA foreign_key_check').fetchone() is not None: raise ValueError('存在失效的外键关联')
        # Reject traversal records in incoming datasets before publication.
        for row in conn.execute('SELECT source_rel FROM sources'):
            value=row[0].replace('\\','/');rel=Path(value)
            if rel.is_absolute() or rel.drive or ':' in value or '..' in rel.parts: raise ValueError('来源包含非法相对路径')
        result={'counts':counts,'quick_check':'ok','schema_version':'1','size_bytes':path.stat().st_size,'formats':dict(conn.execute('SELECT real_format,count(*) FROM sources GROUP BY real_format'))}
        if full:
            result['integrity_check']=conn.execute('PRAGMA integrity_check').fetchone()[0]
            if result['integrity_check']!='ok': raise ValueError('完整性检查失败')
            for table,target in (('unit_fts','units'),('title_fts','versions'),('document_fts','versions')):
                count=conn.execute('SELECT count(*) FROM '+table).fetchone()[0]
                expected=conn.execute('SELECT count(*) FROM '+target).fetchone()[0]
                if count!=expected: raise ValueError(table+'行数不匹配')
                result[table+'_rows']=count
        return result
    finally:conn.close()

def sha256(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(4*1024*1024),b''):digest.update(block)
    return digest.hexdigest()

def manifest():
    result=inspect(DB)
    conn=open_ro(DB)
    try: result['metadata']={r[0]:json.loads(r[1]) for r in conn.execute('SELECT key,value FROM metadata') if r[0]!='source_root'}
    finally:conn.close()
    result['sha256']=sha256(DB)
    result['generated_at']=datetime.now(timezone.utc).isoformat()
    atomic_json(DATA/'data-manifest.json',result)
    return result

def prepare_portable():
    """One-time migration on a COPY; leaves all law IDs, text and FTS untouched."""
    original_mtime=datetime.fromtimestamp(DB.stat().st_mtime,timezone.utc).isoformat()
    conn=sqlite3.connect(DB)
    try:
        conn.execute('UPDATE sources SET source_path=source_rel')
        conn.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',('source_root',json.dumps('sources')))
        for key,value in (('data_updated_at',original_mtime),('data_version','laws-'+uuid4().hex[:16])):
            conn.execute('INSERT OR IGNORE INTO metadata VALUES (?,?)',(key,json.dumps(value)))
        conn.commit()
    finally:conn.close()
    return manifest()

def install(incoming):
    incoming=Path(incoming).resolve()
    inspect(incoming,full=True)
    if incoming==DB.resolve(): raise ValueError('更新文件不能是当前服务数据库')
    DATA.mkdir(parents=True,exist_ok=True)
    staged=DATA/('laws.update-'+uuid4().hex+'.sqlite3')
    try:
        shutil.copyfile(incoming,staged)
        if sha256(staged)!=sha256(incoming): raise ValueError('复制校验失败')
        inspect(staged,full=True)
        for attempt in range(40):
            try:os.replace(staged,DB);break
            except PermissionError:
                if attempt==39:raise
                time.sleep(.25)
    finally:
        if staged.exists():staged.unlink()
    return manifest()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['inspect','prepare-portable','manifest','install'])
    parser.add_argument('incoming',nargs='?');parser.add_argument('--full',action='store_true')
    args=parser.parse_args()
    if args.command=='install' and not args.incoming:parser.error('install requires an incoming database path')
    result=inspect(DB,args.full) if args.command=='inspect' else prepare_portable() if args.command=='prepare-portable' else install(args.incoming) if args.command=='install' else manifest()
    print(json.dumps(result,ensure_ascii=False,indent=2))
