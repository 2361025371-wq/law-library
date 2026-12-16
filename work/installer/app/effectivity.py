"""Source date/repeal evidence and the user's local-snapshot status policy.

Absence of contrary evidence defaults to 现行有效 by explicit user choice.
This is a catalog rule, not a claim that each document was verified online.
"""
from collections import defaultdict,Counter
from datetime import date,timedelta
import json
import re
import sqlite3
import unicodedata
from parsing import cn_number,compact

RULE_VERSION='snapshot-status-v1'
NOW="date('now','+8 hours')"
TABLE_SCHEMA='''
CREATE TABLE IF NOT EXISTS effectivity (
 version_id TEXT PRIMARY KEY REFERENCES versions(id),effective_from TEXT DEFAULT '',
 effective_until TEXT DEFAULT '',termination_status TEXT DEFAULT '已失效',
 superseded_on TEXT DEFAULT '',basis TEXT DEFAULT '',evidence TEXT DEFAULT '[]',
 date_note TEXT DEFAULT '',review_reason TEXT DEFAULT '',rule_version TEXT DEFAULT ''
);
'''
BASE_COLUMNS='id,family_id,title,compact_title,category,subtype,region,authority_candidate,version_date,date_basis,effective_evidence,body_sha256,warnings,primary_source,source_count,unit_count,article_count,latest_local,preview'
INDEX_SCHEMA='CREATE INDEX IF NOT EXISTS effectivity_status_dates ON effectivity(version_id,effective_from,effective_until,termination_status,superseded_on,review_reason);'
VERSION_INDEX_SCHEMA='CREATE INDEX IF NOT EXISTS version_status_lookup ON versions(id,status);'
STATUS_SQL=f"""CASE
 WHEN v.category='指导案例' THEN v.status
 WHEN e.version_id IS NULL THEN v.status
 WHEN v.status IN ('已废止','已失效','部分废止','部分失效','暂停适用') THEN v.status
 WHEN e.effective_until<>'' AND e.effective_until<={NOW} THEN e.termination_status
 WHEN e.superseded_on<>'' AND e.superseded_on<={NOW} THEN '已修改'
 WHEN e.effective_from<>'' AND e.effective_from>{NOW} THEN '尚未生效'
 WHEN e.review_reason<>'' THEN '效力待核验'
 WHEN v.status='有效' THEN '有效'
 WHEN v.status='已修改' THEN '已修改'
 WHEN v.status='尚未生效' AND e.effective_from='' THEN '尚未生效'
 ELSE '现行有效' END"""
VIEW_SCHEMA=f"""CREATE VIEW IF NOT EXISTS current_versions AS SELECT
 v.rowid AS rowid,{','.join('v.'+c for c in BASE_COLUMNS.split(','))},
 {STATUS_SQL} AS status,
 CASE WHEN e.version_id IS NULL THEN v.status_basis
 WHEN v.status IN ('已废止','已失效','部分废止','部分失效','暂停适用','有效','已修改') THEN v.status_basis||'；'||e.basis
 ELSE e.basis END AS status_basis,
 coalesce(e.effective_from,'') AS effective_from,coalesce(e.effective_until,'') AS effective_until,
 coalesce(e.superseded_on,'') AS superseded_on,coalesce(e.evidence,'[]') AS status_evidence,
 coalesce(e.date_note,'') AS effectivity_date_note,
 CASE WHEN e.version_id IS NULL THEN '' ELSE {NOW} END AS status_as_of,
 coalesce(e.rule_version,'') AS status_rule
 FROM versions v LEFT JOIN effectivity e ON e.version_id=v.id;
"""
SCHEMA=TABLE_SCHEMA+INDEX_SCHEMA+VERSION_INDEX_SCHEMA+VIEW_SCHEMA

N=r'[0-9零〇○一二两三四五六七八九十百千]+'
D=r'(?P<y>'+N+r')年(?P<m>'+N+r')月(?P<d>'+N+r')日'
DATE_RE=re.compile(D)
SELF_NOUNS=['实施细则','实施办法','暂行规定','条例','规定','办法','规则','决定','解释','决议','细则','通则','规程','意见','通知','公告','批复','答复','法']
STRIP_ARTICLE=re.compile(r'^第[零〇一二两三四五六七八九十百千万0-9]+条(?:之[零〇一二三四五六七八九十0-9]+)?')


def number(text):
    text=text.replace('○','〇')
    if not re.search(r'[十百千]',text):
        digits=dict(zip('零〇一二两三四五六七八九',[0,0,1,2,2,3,4,5,6,7,8,9]))
        text=''.join(str(digits[c]) if c in digits else c for c in text)
    return cn_number(text)


def iso_date(match):
    try:return date(*(number(match[k]) for k in ('y','m','d'))).isoformat()
    except (ValueError,TypeError):return ''


def base_title(title):
    return compact(re.sub(r'[（(](?:\d{4}年)?(?:修订|修正|修正文本|修订文本|废止|失效|已废止)[）)]','',title))


def self_name(title):
    title=base_title(title)
    title=re.sub(r'\((?:[一二三四五六七八九十0-9]+|试行|暂行)\)$','',title)
    if title.endswith('法典'):return '本法'
    for noun in SELF_NOUNS:
        if title.endswith(noun):return '本'+noun
    return ''


def quote_spans(text):
    # Amendment decisions quote other documents, sometimes over many lines.
    # Multiple opening quotes in a long quotation close at its final quote.
    return [(m.start(),m.end()) for m in re.finditer(r'“[^”]*”|"[^"\n]*"',text,re.S)]


def extract_document(version,units):
    """Only operative self-clauses; cited laws and quoted amendments stay separate."""
    own=self_name(version['title']);rows=[];position=0
    for unit in units:
        for line in unit['content'].splitlines():
            text=unicodedata.normalize('NFKC',re.sub(r'\s+','',line)).replace('○','〇')
            if not text:continue
            rows.append((position,text,unit));position+=len(text)+1
    all_text='\n'.join(x[1] for x in rows);spans=quote_spans(all_text)
    starts=[];ends=[];evidence=[];repeals=[];notes=[];relative=False
    def outside(pos):return not any(a<=pos<b for a,b in spans)
    def ev(kind,text,unit,**extra):
        return {'kind':kind,'text':text[:1800],'unit_id':unit['id'],'locator':unit.get('locator',''),'source_version_id':version['id'],**extra}
    own_pattern=re.escape(own).replace('本实施','本(?:实施)?').replace('本暂行','本(?:暂行)?')
    if '暂行' in version['title'] and own and '暂行' not in own:own_pattern='本(?:暂行)?'+re.escape(own[1:])
    start_pattern=re.compile(own_pattern+r'(?:自|从|于)'+D+r'(?:起)?(?:施行|实施|生效)') if own else None
    stop_pattern=re.compile(own_pattern+r'(?:自|从|于)'+D+r'(?:起)?(?:废止|失效|停止施行|停止执行)') if own else None
    relative_pattern=re.compile(own_pattern+r'自(?:公布|发布|颁布)之日起(?:施行|实施|生效)') if own else None
    first_article=next((i for i,(_,text,_) in enumerate(rows) if STRIP_ARTICLE.match(text)),len(rows))
    for i,(pos,text,unit) in enumerate(rows):
        for pattern,kind,dest in [(start_pattern,'commencement',starts),(stop_pattern,'self_termination',ends)]:
            if not pattern:continue
            for m in pattern.finditer(text):
                if not outside(pos+m.start()):continue
                value=iso_date(m)
                if value:
                    record=ev(kind,text,unit,date=value)
                    if kind=='self_termination':record['status']='已废止' if '废止' in m[0] else '已失效'
                    dest.append(record);evidence.append(record)
                else:notes.append('原文日期无法解析：'+m[0])
        if relative_pattern:
            for m in relative_pattern.finditer(text):
                if outside(pos+m.start()) and version.get('version_date'):
                    relative=True;record=ev('relative_commencement',text,unit,date=version['version_date'])
                    starts.append(record);evidence.append(record)
        if i<first_article:
            # Dedicated metadata fields are not clauses quoted in the body.
            m=re.match(r'^(?:【|\[)?(?:施行日期|实施日期|生效日期)(?:】|\])?[：:]?'+D,text)
            if m and iso_date(m):
                record=ev('commencement_field',text,unit,date=iso_date(m));starts.append(record);evidence.append(record)
            m=re.match(r'^(?:【|\[)?(?:施行日期|实施日期|生效日期)(?:】|\])?[：:]?(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})',text)
            if m:
                try:value=date(*map(int,m.groups())).isoformat()
                except ValueError:value=''
                if value:
                    record=ev('commencement_field',text,unit,date=value);starts.append(record);evidence.append(record)
        if own:
            m=re.search(own_pattern+r'(?:的)?有效期(?:截止|截至|至|到)'+D,text)
            if m and outside(pos+m.start()) and iso_date(m):
                value=(date.fromisoformat(iso_date(m))+timedelta(days=1)).isoformat()
                record=ev('expiry',text,unit,date=value,status='已失效');ends.append(record);evidence.append(record)
        for sentence in re.split(r'[。；;\n]',text):
            s=STRIP_ARTICLE.sub('',sentence).strip('，,')
            # "本规则自某日起施行，《旧规则》同时废止" is a single
            # sentence. Its date governs the adjacent named repeal targets.
            self_start=start_pattern.match(s) if start_pattern else None
            self_relative=relative_pattern.match(s) if relative_pattern else None
            prefix=self_start or self_relative
            if prefix and s[prefix.end():].startswith(('，',',')):
                s=s[prefix.end():].lstrip('，,')
            # Require an operative command starting with the named targets. A
            # reference to another law's repeal is not a repeal of this file.
            if s.startswith('《') and re.search(r'》(?:同时|一并|即行|予以)?(?:废止|失效)$',s):
                if any(x in s for x in ['条规定','第','不予','不得','拟','建议','部分','有关条款']):continue
                targets=re.findall(r'《([^》]+)》',s)
                remainder=re.sub(r'《[^》]+》','',s)
                if not re.fullmatch(r'[、，,和及与]*(?:同时|一并|即行|予以)?(?:废止|失效)',remainder):continue
                offset=text.find(sentence)
                if outside(pos+max(offset,0)):
                    repeals.append(ev('repeals',sentence,unit,targets=targets,status='已废止' if s.endswith('废止') else '已失效'))
            # Explicit repeal decisions often list numbered commands.
            if '废止' in version['title'] and version['title'].endswith('决定'):
                m=re.match(r'^(?:[一二三四五六七八九十百0-9]+[、.、]|\([一二三四五六七八九十0-9]+\))?废止《([^》]+)》$',s)
                if m and outside(pos+max(text.find(sentence),0)):
                    repeals.append(ev('repeals',sentence,unit,targets=[m[1]],status='已废止'))
    start_dates=sorted({r['date'] for r in starts});end_dates=sorted({r['date'] for r in ends})
    review=''
    if len(start_dates)>1:review='原文有多个不同的本文件施行日期，需要核对分条施行或历史题注'
    effective_from=start_dates[0] if len(start_dates)==1 else ''
    # Fixed duration belongs to the self commencement sentence, not licenses.
    if effective_from and own:
        for _,text,unit in rows:
            if not any(r['text']==text[:1800] for r in starts):continue
            m=re.search(r'有效期(?:为)?('+N+r')年',text)
            if m and '。' not in text[:m.start()].split('施行')[-1]:
                years=number(m[1]);start=date.fromisoformat(effective_from)
                if 1<=years<=100:
                    try:stop=start.replace(year=start.year+years)
                    except ValueError:stop=start.replace(year=start.year+years,day=28)
                    record=ev('expiry_duration',text,unit,date=stop.isoformat(),status='已失效');ends.append(record);evidence.append(record)
    ends.sort(key=lambda r:r['date'])
    date_note=''
    if relative:date_note='原文规定自公布/发布之日起施行，具体日期采用文件名日期线索'
    if effective_from and version.get('version_date') and effective_from<version['version_date']:
        date_note+='；施行日期早于版本日期，可能是沿用原始施行日期，不代表本次修正的施行日'
    if notes:review='；'.join(notes)
    if '冲突' in version.get('status_basis',''):review='原文件效力标注存在冲突'
    return {'version_id':version['id'],'effective_from':effective_from,'effective_until':ends[0]['date'] if ends else '',
            'termination_status':ends[0]['status'] if ends else '已失效','superseded_on':'',
            'date_note':date_note.strip('；'),'review_reason':review,'evidence':evidence,'repeals':repeals,
            'has_revision':bool(re.search(r'修订|修正',''.join(t for _,t,_ in rows[:min(first_article,60)]))),'rule_version':RULE_VERSION}


def link_documents(versions,records):
    """Match exact full titles and jurisdiction; never fuzzy-match repeal targets."""
    by_title=defaultdict(list);families=defaultdict(list)
    for v in versions.values():
        by_title[(v['category'],v['region'],base_title(v['title']))].append(v)
        families[v['family_id']].append(v)
    for vid,record in records.items():
        source=versions[vid]
        for event in record['repeals']:
            if not record['effective_from']:continue
            for title in event['targets']:
                for target in by_title.get((source['category'],source['region'],base_title(title)),[]):
                    if target['id']==vid:continue
                    # A repeal before a later re-enactment does not terminate
                    # that later text. Publication dates remain source clues.
                    when=record['effective_from']
                    if target.get('version_date','')>when:continue
                    dest=records[target['id']]
                    evidence={**event,'kind':'repealed_by','date':when,'source_title':source['title'],'target_title':title}
                    dest['evidence'].append(evidence)
                    if not dest['effective_until'] or when<dest['effective_until']:
                        dest['effective_until']=when;dest['termination_status']=event['status']
    for versions_in_family in families.values():
        for old in versions_in_family:
            record=records[old['id']]
            newer=[v for v in versions_in_family if v.get('version_date') and v['version_date']>old.get('version_date','') and records[v['id']]['has_revision']]
            for new in sorted(newer,key=lambda v:v['version_date']):
                next_record=records[new['id']]
                if next_record['review_reason']:continue
                # A future replacement does not remove the currently operative
                # old version. For amended texts with an inherited start date,
                # the file's newer date is retained explicitly in the evidence.
                when=max(new['version_date'],next_record['effective_from'] or new['version_date'])
                if not record['superseded_on'] or when<record['superseded_on']:
                    record['superseded_on']=when
                    record['evidence'].append({'kind':'superseded_by','date':when,'source_version_id':new['id'],'source_title':new['title'],'text':'同一法规分组存在较新修订/修正文本；版本日期 '+new['version_date'],'unit_id':'','locator':'原文前部修订/修正题注及文件名日期'})
    for record in records.values():
        parts=['库内规则：未发现废止、失效等反向证据时，按下载库快照默认现行有效；不代表逐件联网核验']
        if record['effective_from']:parts.append('原文施行日期 '+record['effective_from'])
        if record['effective_until']:parts.append('终止日期 '+record['effective_until']+'（'+record['termination_status']+'）')
        if record['superseded_on']:parts.append('较新修订/修正版本自 '+record['superseded_on']+' 起按已修改显示')
        if record['date_note']:parts.append(record['date_note'])
        if record['review_reason']:parts.append(record['review_reason'])
        record['basis']='；'.join(parts)
    return records


def build_effectivity(conn,progress=None):
    """Analyze already extracted source text; do not touch files, IDs or FTS."""
    conn.row_factory=sqlite3.Row
    versions={r['id']:dict(r) for r in conn.execute("SELECT * FROM versions WHERE category<>'指导案例'")}
    records={};last=None;units=[]
    def flush():
        if last is not None:
            records[last]=extract_document(versions[last],units)
            if progress and len(records)%2000==0:progress(len(records),len(versions))
    for row in conn.execute('SELECT id,version_id,content,locator FROM units ORDER BY version_id,ordinal'):
        if row['version_id'] not in versions:continue
        if row['version_id']!=last:flush();last=row['version_id'];units=[]
        units.append(dict(row))
    flush()
    for vid in versions.keys()-records.keys():records[vid]=extract_document(versions[vid],[])
    link_documents(versions,records)
    conn.execute(TABLE_SCHEMA)
    conn.execute(INDEX_SCHEMA)
    conn.execute(VERSION_INDEX_SCHEMA)
    fields='version_id,effective_from,effective_until,termination_status,superseded_on,basis,evidence,date_note,review_reason,rule_version'.split(',')
    conn.executemany('INSERT OR REPLACE INTO effectivity ('+','.join(fields)+') VALUES ('+','.join('?' for _ in fields)+')',
        [[json.dumps(record[k],ensure_ascii=False) if k=='evidence' else record[k] for k in fields] for record in records.values()])
    conn.execute('DROP VIEW IF EXISTS current_versions');conn.execute(VIEW_SCHEMA)
    counts={r[0]:r[1] for r in conn.execute('SELECT status,count(*) FROM current_versions GROUP BY status')}
    summary={'rule_version':RULE_VERSION,'versions':len(records),'statuses':counts,'with_start_date':sum(bool(r['effective_from']) for r in records.values()),'with_termination':sum(bool(r['effective_until']) for r in records.values()),'with_successor':sum(bool(r['superseded_on']) for r in records.values()),'conflicts':sum(bool(r['review_reason']) for r in records.values()),'policy':'无反向证据时默认现行有效；日期按北京时间动态判断，保留原文证据及关联文件'}
    conn.execute('INSERT OR REPLACE INTO metadata VALUES (?,?)',('effectivity',json.dumps(summary,ensure_ascii=False)))
    return summary


def main():
    from storage import DB,DATA,atomic_json
    # All changes are one transaction. SQLite readers keep their existing view.
    # A failure rolls back the schema and evidence without replacing the corpus.
    conn=sqlite3.connect(DB,timeout=60)
    try:
        conn.execute('BEGIN IMMEDIATE')
        def progress(current,total):print(json.dumps({'analyzed':current,'total':total}),flush=True)
        summary=build_effectivity(conn,progress)
        conn.commit();atomic_json(DATA/'effectivity_report.json',summary)
        print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
    except BaseException:conn.rollback();raise
    finally:conn.close()


if __name__=='__main__':main()
