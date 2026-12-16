from contextlib import contextmanager
from pathlib import Path
import json
import sqlite3
import time
from settings import BASE, load
from effectivity import SCHEMA as EFFECTIVITY_SCHEMA

CONFIG=load()
DATA=Path(CONFIG['data_dir'])
DB=DATA/'laws.sqlite3'
RUNTIME=Path(CONFIG['runtime_dir'])

def resolve_source(source_rel):
    # Never trust the legacy source_path stored in an imported index.
    rel=Path(source_rel.replace('\\','/'))
    if rel.is_absolute() or rel.drive or '..' in rel.parts or ':' in str(rel): raise ValueError('无效的来源相对路径')
    root=Path(CONFIG['source_root']).resolve()
    path=(root/rel).resolve()
    if not path.is_relative_to(root): raise ValueError('来源超出配置目录')
    return path

SCHEMA='''
CREATE TABLE families(id TEXT PRIMARY KEY,title TEXT,compact_title TEXT,category TEXT,subtype TEXT,region TEXT);
CREATE TABLE versions(id TEXT PRIMARY KEY,family_id TEXT NOT NULL REFERENCES families(id),title TEXT,compact_title TEXT,category TEXT,subtype TEXT,region TEXT,authority_candidate TEXT,version_date TEXT,date_basis TEXT,effective_evidence TEXT,status TEXT,status_basis TEXT,body_sha256 TEXT,warnings TEXT,primary_source TEXT,source_count INTEGER DEFAULT 0,unit_count INTEGER DEFAULT 0,article_count INTEGER DEFAULT 0,latest_local INTEGER DEFAULT 0,preview TEXT);
CREATE TABLE sources(id TEXT PRIMARY KEY,version_id TEXT REFERENCES versions(id),source_rel TEXT UNIQUE,source_path TEXT,extension TEXT,real_format TEXT,size INTEGER,sha256 TEXT,extraction_status TEXT,error TEXT,warnings TEXT);
CREATE TABLE units(id TEXT PRIMARY KEY,version_id TEXT NOT NULL REFERENCES versions(id),ordinal INTEGER,kind TEXT,label TEXT,article_number INTEGER,article_suffix INTEGER,hierarchy TEXT,locator TEXT,content TEXT,compact_content TEXT);
CREATE INDEX source_version ON sources(version_id);
CREATE INDEX unit_version ON units(version_id,ordinal);
CREATE INDEX unit_article ON units(article_number,article_suffix,version_id);
CREATE INDEX version_family ON versions(family_id,version_date);
CREATE INDEX version_filters ON versions(category,region,subtype,status,version_date);
CREATE INDEX version_date ON versions(version_date DESC,id);
CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);
CREATE VIRTUAL TABLE unit_fts USING fts5(tokens,content='',detail='none',tokenize='unicode61 remove_diacritics 0');
CREATE VIRTUAL TABLE title_fts USING fts5(tokens,content='',detail='none',tokenize='unicode61 remove_diacritics 0');
CREATE VIRTUAL TABLE document_fts USING fts5(tokens,content='',detail='none',tokenize='unicode61 remove_diacritics 0');
'''
SCHEMA+=EFFECTIVITY_SCHEMA
from case_support import SCHEMA as CASE_SCHEMA
SCHEMA+=CASE_SCHEMA


@contextmanager
def connect():
    if not DB.exists(): raise ValueError('尚未建立索引，请运行“更新法律索引.cmd”')
    conn=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True,timeout=30)
    conn.row_factory=sqlite3.Row
    conn.execute('PRAGMA query_only=ON')
    deadline=time.monotonic()+CONFIG['query_timeout']
    conn.set_progress_handler(lambda: int(time.monotonic()>deadline),10000)
    try: yield conn
    finally: conn.close()


def atomic_json(path,value):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')
    tmp.replace(path)
