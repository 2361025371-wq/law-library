"""Guiding-case metadata and source-preserving section extraction."""
import re
from datetime import date
from parsing import compact,digest,DATE

CATEGORY='指导案例'
STATUS='指导状态待核验'
BASIS='按用户提供的两高指导性案例原件收录；未逐件核验是否仍应参照，不等同法律法规效力状态。'
SCHEMA='''CREATE TABLE IF NOT EXISTS case_metadata(
version_id TEXT PRIMARY KEY REFERENCES versions(id),issuer TEXT,case_number INTEGER,
case_label TEXT,source_url TEXT,published_at TEXT,published_basis TEXT,keywords TEXT,batch TEXT
);'''
HEADINGS={'关键词','裁判要点','基本案情','裁判结果','裁判理由','相关法条','相关法律规定','要旨','指导意义','诉讼过程','检察履职过程','检察机关履职情况','检察履职情况','履职过程','办案过程','典型意义','基本情况','案件办理过程','执行实施要点'}

def heading_at(lines,start):
    """Recognize only complete known heading words, including Word split runs."""
    joined='';best=None
    for end in range(start,min(len(lines),start+8)):
        joined+=re.sub(r'\s','',lines[end]).strip('【】[]：:')
        if joined in HEADINGS:best=(joined,end+1)
        if not any(label.startswith(joined) for label in HEADINGS):break
    return best

def reader_presentation(units):
    """Read-only display metadata. Original unit text and IDs stay unchanged."""
    sections=[];flat=[]
    for unit in units:
        lines=unit['content'].splitlines();counts={};i=0
        while i<len(lines):
            hit=heading_at(lines,i)
            if hit and unit['kind']!='heading':
                label,end=hit;counts[label]=counts.get(label,0)+1
                if label!='关键词':sections.append({'unit_id':unit['id'],'anchor_id':unit['id']+'-section-'+label+'-'+str(counts[label]),'ordinal':unit['ordinal'],'line':i,'label':label})
                i=end
            else:i+=1
        flat.extend((unit,index,line) for index,line in enumerate(lines))
    removed={};values={};active=False;flat_text=[x[2] for x in flat]
    for pos,(unit,index,text) in enumerate(flat):
        # Inline keywords occur in introductory text, before substantive sections.
        label=re.sub(r'\s','',text).strip('【】[]：:')
        if label in HEADINGS and label!='关键词':break
        if unit['kind']=='heading':
            if label=='关键词':break  # Already handled by existing keyword units.
            continue
        m=re.match(r'^\s*(?:【\s*)?关\s*键\s*词(?:\s*】)?\s*[：:]?\s*(.*?)\s*$',text)
        if not m:continue
        for tail,(part,line_no,line) in enumerate(flat[pos:]):
            if tail:
                if part['kind']=='heading' or heading_at(flat_text,pos+tail) or re.match(r'^(来源|批次)\s*[：:]',line):break
                if '。' in line:break
            removed.setdefault(part['id'],set()).add(line_no)
            value=m[1] if tail==0 else line.strip()
            if value:values.setdefault(part['id'],[]).append(value)
        active=True;break
    inline=[]
    if active:
        for unit in units:
            if unit['id'] not in removed:continue
            lines=unit['content'].splitlines()
            inline.append({**unit,'keyword_content':'\n'.join(values.get(unit['id'],[])), 'remaining_content':'\n'.join(line for index,line in enumerate(lines) if index not in removed[unit['id']])})
    return {'inline_sections':sections,'inline_keyword_units':inline}

def describe(path,root,lines):
    rel=path.relative_to(root)
    issuer='最高人民检察院' if '检例' in path.name or '最高人民检察院' in str(rel) else '最高人民法院'
    match=re.search(r'(?:指导性?案例|检例第)\s*0*(\d+)\s*号',path.stem)
    if not match:raise ValueError('案例文件缺少可识别的指导编号')
    number=int(match[1]);label=('检例第' if issuer=='最高人民检察院' else '指导性案例')+str(number)+'号'
    head=lines[0]['text'] if lines else path.stem.split('-',1)[-1]
    name=re.sub(r'^(?:指导性?案例|检例第)\s*0*\d+\s*号\s*[：:、\-]?\s*','',head).strip()
    if not name or name==label:name=path.stem.split('-',1)[-1]
    title=label+'：'+name
    published='';basis='原件未提供明确发布日期'
    for row in lines[:12]:
        if '发布' not in row['text']:continue
        m=DATE.search(row['text'])
        if m:
            try:published=date(*map(int,m.groups())).isoformat();basis=row['text'];break
            except ValueError:pass
    urls=[m[0].rstrip('。；）)') for row in lines if row['text'].startswith(('来源：','来源:')) for m in re.finditer(r'https?://[^\s<>]+',row['text'])]
    batch=next((row['text'].split('：',1)[-1] for row in lines if row['text'].startswith('批次：')),'')
    keywords=''
    for i,row in enumerate(lines[:-1]):
        if row['text'].strip('【】[]：: ')=='关键词':keywords=lines[i+1]['text'];break
    extra={'issuer':issuer,'case_number':number,'case_label':label,'source_url':urls[-1] if urls else '', 'published_at':published,'published_basis':basis,'keywords':keywords,'batch':batch}
    meta={'family_id':'case_'+digest(issuer+'\0'+str(number))[:24],'title':title,'compact_title':compact(title),'category':CATEGORY,'subtype':issuer,'region':'全国','authority_candidate':issuer,'version_date':published,'date_basis':basis,'effective_evidence':[]}
    return meta,extra

def make_units(lines,version_id):
    units=[];current=None
    def flush():
        nonlocal current
        if current:
            text='\n'.join(current.pop('parts'));ordinal=len(units)+1
            units.append({**current,'id':'cu_'+digest(version_id+'\0'+str(ordinal)+'\0'+text)[:25], 'version_id':version_id,'ordinal':ordinal,'content':text,'article_number':None,'article_suffix':0})
            current=None
    section=''
    for row in lines:
        label=row['text'].strip('【】[]：: ')
        heading=label in HEADINGS or bool(re.fullmatch(r'【[^【】\n]{2,22}】',row['text']))
        if heading:
            flush();section=label
            current={'kind':'heading','label':label,'hierarchy':{'章':section},'locator':row['locator'],'parts':[row['text']]};flush()
        else:
            if current and sum(map(len,current['parts']))>1800:flush()
            if current is None:current={'kind':'preamble','label':section or '案例正文','hierarchy':{'章':section},'locator':row['locator'],'parts':[]}
            current['parts'].append(row['text'])
    flush()
    return units

def insert_metadata(conn,vid,extra):
    keys=['version_id',*extra]
    conn.execute('INSERT OR REPLACE INTO case_metadata('+','.join(keys)+') VALUES ('+','.join('?' for _ in keys)+')',[vid,*extra.values()])
