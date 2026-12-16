"""Build a replaceable local index; source files are only ever read."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import time
from datetime import datetime,timezone
from uuid import uuid4
from storage import BASE,DATA,DB,CONFIG,SCHEMA,atomic_json
from parsing import compact,digest,extract_bytes,metadata,make_units,tokens,token_set
from efficacy import explicit_status,property_status
from effectivity import build_effectivity

CACHE_VERSION='v1'


def build(source=None,limit=0,category=''):
    source=Path(source or CONFIG['source_root']).resolve()
    if not source.is_dir(): raise ValueError('源目录不存在：'+str(source))
    DATA.mkdir(parents=True,exist_ok=True); cache=DATA/'cache'; cache.mkdir(exist_ok=True)
    lock=(DATA/'import.lock').open('a+b')
    try:
        if os.name=='nt':
            import msvcrt
            lock.seek(0); lock.write(b'0'); lock.flush(); lock.seek(0)
            try: msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
            except OSError: raise ValueError('已有导入进程正在运行')
        else:
            import fcntl
            try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError: raise ValueError('已有导入进程正在运行')
        return _build(source,cache,limit,category)
    finally: lock.close()


def _build(source,cache,limit,category=''):
    started=time.time()
    paths=[p for p in source.rglob('*') if p.is_file() and p.suffix.lower() in ('.doc','.docx') and not p.name.startswith('~$')]
    if category:paths=[p for p in paths if p.relative_to(source).parts[0]==category]
    paths.sort(key=lambda p:(not bool(re.search(r'_\d{8}$',p.stem)),-len(p.stem),p.relative_to(source).as_posix()))
    if limit: paths=paths[:limit]
    dbpath=DATA/'laws.build.sqlite3'
    if dbpath.exists(): dbpath.unlink()
    conn=sqlite3.connect(dbpath)
    conn.execute('PRAGMA journal_mode=OFF'); conn.execute('PRAGMA synchronous=OFF'); conn.execute('PRAGMA cache_size=-98304')
    conn.executescript(SCHEMA)
    overrides_path=BASE/'metadata_overrides.json'
    overrides=json.loads(overrides_path.read_text(encoding='utf-8')) if overrides_path.exists() else {}
    raw_versions={}; dates_by_hash=defaultdict(set);version_ids=set(); counts=Counter(); formats=Counter(); total_bytes=0
    def progress(current,name='',**more):
        atomic_json(DATA/'progress.json',{'running':True,'current':current,'total':len(paths),'name':name,'elapsed_seconds':round(time.time()-started,1),**more})
    progress(0)
    try:
        for i,path in enumerate(paths,1):
            rel=path.relative_to(source).as_posix(); data=path.read_bytes(); sha=hashlib.sha256(data).hexdigest(); total_bytes+=len(data)
            date_match=re.search(r'_(\d{8})$',path.stem);raw_date=date_match[1] if date_match else ''
            if raw_date:dates_by_hash[sha].add(raw_date)
            key_date=raw_date or (next(iter(dates_by_hash[sha])) if len(dates_by_hash[sha])==1 else '')
            raw_key=(sha,key_date)
            error=''; warnings=[]; fmt='unknown'; status='已提取'; version_id=None
            if raw_key in raw_versions:
                version_id,fmt,warnings,status,error=raw_versions[raw_key]
            else:
                conn.execute('SAVEPOINT document')
                try:
                    cp=cache/(sha+'-'+CACHE_VERSION+'.json')
                    if cp.exists(): extracted=json.loads(cp.read_text(encoding='utf-8'))
                    else:
                        extracted=extract_bytes(data); atomic_json(cp,extracted)
                    fmt=extracted['format']; warnings=list(extracted['warnings']); lines=extracted['lines']
                    if path.suffix.lower()!='.'+fmt and fmt not in ('word_xml','rtf'): warnings.append('扩展名与真实格式不同，已按真实格式读取')
                    meta=metadata(path,source,lines)
                    body_hash=digest('\n'.join(x['text'] for x in lines))
                    version_id='v_'+digest(meta['family_id']+'\0'+meta['version_date']+'\0'+body_hash)[:28]
                    if version_id not in version_ids:
                        is_case=meta['category']=='指导案例'
                        if is_case:
                            from case_support import make_units as case_units,describe,insert_metadata,STATUS,BASIS
                            units=case_units(lines,version_id)
                        else:units=make_units(lines,version_id)
                        article_count=sum(u['kind']=='article' for u in units)
                        if not article_count and not is_case: warnings.append('正文没有识别到原生条号，按原文段落阅读')
                        marked=explicit_status(path.name,lines,property_status(data) if fmt=='docx' else ())
                        status_value=marked['status'];status_basis=marked['status_basis']
                        if is_case:status_value,status_basis=STATUS,BASIS
                        override=overrides.get(version_id,overrides.get(rel,{}))
                        if override.get('status') and override.get('status_basis'):
                            status_value=override['status']; status_basis=override['status_basis']
                        conn.execute('INSERT OR IGNORE INTO families VALUES (?,?,?,?,?,?)',[meta[k] for k in ('family_id','title','compact_title','category','subtype','region')])
                        values={**meta,'id':version_id,'status':status_value,'status_basis':status_basis,'body_sha256':body_hash,'warnings':json.dumps(warnings,ensure_ascii=False),'primary_source':rel,'unit_count':len(units),'article_count':article_count,'preview':'\n'.join(x['text'] for x in lines[:7])[:550]}
                        values['effective_evidence']=json.dumps(values['effective_evidence'],ensure_ascii=False)
                        keys=list(values)
                        cur=conn.execute('INSERT INTO versions ('+','.join(keys)+') VALUES ('+','.join('?' for _ in keys)+')',[values[k] for k in keys])
                        version_rowid=cur.lastrowid
                        if is_case:insert_metadata(conn,version_id,describe(path,source,lines)[1])
                        conn.execute('INSERT INTO title_fts(rowid,tokens) VALUES (?,?)',(version_rowid,tokens(meta['title'])))
                        body_tokens=set()
                        for u in units:
                            body_tokens.update(token_set(u['content']))
                            cur=conn.execute('INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?)',(u['id'],version_id,u['ordinal'],u['kind'],u['label'],u['article_number'],u['article_suffix'],json.dumps(u['hierarchy'],ensure_ascii=False),u['locator'],u['content'],compact(u['content'])))
                            conn.execute('INSERT INTO unit_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(meta['title']+' '+u['content'])))
                        conn.execute('INSERT INTO document_fts(rowid,tokens) VALUES (?,?)',(version_rowid,' '.join(sorted(body_tokens))))
                        version_ids.add(version_id)
                    raw_versions[raw_key]=(version_id,fmt,warnings,status,error)
                    conn.execute('RELEASE document')
                except Exception as exc:
                    conn.execute('ROLLBACK TO document'); conn.execute('RELEASE document')
                    error=str(exc); status='提取失败'; counts['failed']+=1
                    # Failed files remain searchable by title with explicit quality.
                    meta=metadata(path,source,[]); version_id='v_failed_'+sha[:24]
                    if version_id not in version_ids:
                        conn.execute('INSERT OR IGNORE INTO families VALUES (?,?,?,?,?,?)',[meta[k] for k in ('family_id','title','compact_title','category','subtype','region')])
                        cur=conn.execute('INSERT INTO versions(id,family_id,title,compact_title,category,subtype,region,authority_candidate,version_date,date_basis,effective_evidence,status,status_basis,body_sha256,warnings,primary_source,preview) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(version_id,meta['family_id'],meta['title'],meta['compact_title'],meta['category'],meta['subtype'],meta['region'],'',meta['version_date'],meta['date_basis'],'[]','效力待核验','尚未核验官方效力元数据',sha,json.dumps(['正文提取失败：'+error],ensure_ascii=False),rel,'正文未成功提取，请查看原件及导入报告'))
                        conn.execute('INSERT INTO title_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(meta['title'])))
                        pending='正文未成功提取，请查看原件及导入报告。'
                        conn.execute('INSERT INTO document_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(pending)))
                        cur=conn.execute('INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?)',('u_failed_'+sha[:24],version_id,1,'pending','正文待处理',None,0,'{}','原始文件',pending,compact(pending)))
                        conn.execute('INSERT INTO unit_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(meta['title']+' '+pending)))
                        conn.execute('UPDATE versions SET unit_count=1 WHERE id=?',(version_id,))
                        version_ids.add(version_id)
                    raw_versions[raw_key]=(version_id,fmt,warnings,status,error)
            conn.execute('INSERT INTO sources VALUES (?,?,?,?,?,?,?,?,?,?,?)',('src_'+digest(rel+'\0'+sha)[:24],version_id,rel,rel,path.suffix.lower(),fmt,len(data),sha,status,error,json.dumps(warnings,ensure_ascii=False)))
            counts[status]+=1; formats[fmt]+=1
            if i%100==0 or i==len(paths):
                conn.commit(); progress(i,path.name)
                print(json.dumps({'current':i,'total':len(paths),'elapsed':round(time.time()-started),'failures':counts['提取失败']},ensure_ascii=False),flush=True)
        conn.execute('UPDATE versions SET source_count=(SELECT count(*) FROM sources s WHERE s.version_id=versions.id)')
        conn.execute('UPDATE versions SET latest_local=1 WHERE version_date=(SELECT max(v.version_date) FROM versions v WHERE v.family_id=versions.family_id)')
        effectivity_summary=build_effectivity(conn)
        conn.execute('INSERT INTO unit_fts(unit_fts) VALUES (\'optimize\')'); conn.execute('INSERT INTO title_fts(title_fts) VALUES (\'optimize\')');conn.execute("INSERT INTO document_fts(document_fts) VALUES ('optimize')")
        summary={'source_root':'sources','source_files':len(paths),'versions':conn.execute('SELECT count(*) FROM versions').fetchone()[0],'families':conn.execute('SELECT count(*) FROM families').fetchone()[0],'units':conn.execute('SELECT count(*) FROM units').fetchone()[0],'articles':conn.execute("SELECT count(*) FROM units WHERE kind='article'").fetchone()[0],'source_bytes':total_bytes,'formats':dict(formats),'extraction_counts':{k:v for k,v in counts.items() if k!='failed'},'indexed_at':time.strftime('%Y-%m-%d %H:%M:%S'),'elapsed_seconds':round(time.time()-started,2),'schema_version':'1','classification_note':'法规分组用于导航，不等于已核验沿革；本地较新不等于现行有效','partial_import':bool(limit),'document_fts':True}
        summary['effectivity']=effectivity_summary
        summary['data_updated_at']=datetime.now(timezone.utc).isoformat()
        summary['data_version']='laws-'+uuid4().hex[:16]
        for k,v in summary.items(): conn.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',(k,json.dumps(v,ensure_ascii=False)))
        conn.commit(); conn.execute('PRAGMA optimize'); conn.close()
        # Readers use short read-only connections. Windows may briefly hold the old
        # file, so retry replacement while continuing to serve the old database.
        for attempt in range(80):
            try: os.replace(dbpath,DB); break
            except PermissionError:
                if attempt==79: raise
                time.sleep(.25)
        explanation=source/'目录说明.txt'
        if explanation.exists(): (DATA/'source_directory_note.txt').write_bytes(explanation.read_bytes())
        atomic_json(DATA/'import_summary.json',summary)
        atomic_json(DATA/'progress.json',{'running':False,'current':len(paths),'total':len(paths),**summary})
        print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
        return summary
    except BaseException as exc:
        conn.close(); atomic_json(DATA/'progress.json',{'running':False,'error':str(exc),'elapsed_seconds':round(time.time()-started,1)})
        raise


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--source'); p.add_argument('--limit',type=int,default=0); p.add_argument('--category',default='');args=p.parse_args()
    build(args.source,args.limit,args.category)
