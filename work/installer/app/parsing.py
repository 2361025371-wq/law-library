"""Format-aware, read-only extraction and conservative legal structure parsing."""
import hashlib
import io
import re
import unicodedata
import zipfile
from xml.etree import ElementTree as ET
from legacy_doc import extract_doc

W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
NUM = '零〇一二两三四五六七八九十百千万0-9'
ARTICLE = re.compile(r'^第\s*(['+NUM+r'\s]+)\s*条(?:\s*之\s*(['+NUM+r']+))?')
HEADING = re.compile(r'^第\s*['+NUM+r'\s]+\s*(分编|编|章|节)\s*.*$')
DATE = re.compile(r'(\d{4})年\s*(\d{1,2})月\s*(\d{1,2})日')
ALIASES = {'民法典':'中华人民共和国民法典','公司法':'中华人民共和国公司法','刑法':'中华人民共和国刑法','劳动合同法':'中华人民共和国劳动合同法','劳动法':'中华人民共和国劳动法','证券法':'中华人民共和国证券法','行政处罚法':'中华人民共和国行政处罚法','行政诉讼法':'中华人民共和国行政诉讼法','民事诉讼法':'中华人民共和国民事诉讼法','刑事诉讼法':'中华人民共和国刑事诉讼法','宪法':'中华人民共和国宪法','监察法':'中华人民共和国监察法'}


def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def compact(text):
    return re.sub(r'[\s\u200b\u200c\u200d\ufeff]+', '', unicodedata.normalize('NFKC', str(text))).casefold()


def clean(text):
    return re.sub(r'[\x00-\x08\x0e-\x1f]', '', text).replace('\u3000', ' ').replace('\xa0', ' ').strip()


def cn_number(text):
    text=re.sub(r'\s','',str(text))
    if text.isdigit(): return int(text)
    digits=dict(zip('零〇一二两三四五六七八九', [0,0,1,2,2,3,4,5,6,7,8,9]))
    value=part=n=0
    for c in text:
        if c in digits: n=digits[c]
        elif c in '十百千': part+=(n or 1)*{'十':10,'百':100,'千':1000}[c]; n=0
        elif c=='万': value+=(part+n)*10000; part=n=0
        else: return None
    return value+part+n if text else None


def token_set(text,legacy=False):
    # Tokens are only candidate selectors. Exact compact substring checks follow.
    out=set()
    normalized=re.sub(r'\s+','',unicodedata.normalize('NFKC',str(text))).casefold() if legacy else compact(text)
    for run in re.findall(r'[^\W_]+',normalized,flags=re.UNICODE):
        out.update(run)
        out.update(run[i:i+2] for i in range(len(run)-1))
    return out


def tokens(text,legacy=False):
    return ' '.join(sorted(token_set(text,legacy)))


def fts_expression(terms, match='all'):
    groups=[]
    for term in terms:
        ts=tokens(term).split()
        # Prefer pairs, keeping isolated characters for one-character runs.
        pairs=[t for t in ts if len(t)==2] or ts
        groups.append('('+' AND '.join('"'+t.replace('"','""')+'"' for t in pairs)+')')
    return (' AND ' if match=='all' else ' OR ').join(groups) if groups and all(g!='()' for g in groups) else ''


def real_format(data):
    if data.startswith(b'PK\x03\x04'): return 'docx'
    if data.startswith(bytes.fromhex('d0cf11e0a1b11ae1')): return 'doc'
    if data.startswith(b'{\\rtf'): return 'rtf'
    if data.lstrip(b'\xef\xbb\xbf \r\n').startswith(b'<?xml'): return 'word_xml'
    raise ValueError('未识别的实际文件格式')


def node_text(node):
    if node.tag in (W+'del',W+'moveFrom'): return ''
    if node.tag==W+'t': return node.text or ''
    if node.tag==W+'tab': return '\t'
    if node.tag in (W+'br',W+'cr'): return '\n'
    return ''.join(node_text(c) for c in node)


def xml_lines(root):
    body=next(root.iter(W+'body'),None)
    if body is None: raise ValueError('没有找到 Word 正文')
    rows=[]; ordinal=0
    def walk(n):
        nonlocal ordinal
        if n.tag in (W+'del',W+'moveFrom'): return
        if n.tag==W+'p':
            ordinal+=1
            for text in node_text(n).splitlines():
                if clean(text): rows.append({'text':clean(text),'locator':f'原文段落 {ordinal}'})
        else:
            for c in n: walk(c)
    walk(body)
    return rows


def extract_rtf(data):
    # RTF is parsed as a byte-preserving Latin-1 stream, then escaped bytes are
    # decoded together using the document's code page (including DBCS Chinese).
    src=data.decode('latin1'); m=re.search(r'\\ansicpg(\d+)',src)
    page=m.group(1) if m else '1252'
    if page=='0': page='936' if '\\fcharset134' in src else '1252'
    encoding='cp'+page
    control=re.compile(r'([a-zA-Z]+)(-?\d+)? ?')
    skip=False; uc=1; stack=[]; out=[]; buf=bytearray(); fallback=0; i=0
    destinations={'fonttbl','colortbl','stylesheet','info','pict','object','header','footer','filetbl','listtable','listoverridetable','revtbl','generator','fldinst','xmlnstbl','datastore','themedata','colorschememapping'}
    def flush():
        if buf:
            out.append(buf.decode(encoding,errors='replace')); buf.clear()
    while i<len(src):
        c=src[i]; i+=1
        if c=='{': flush(); stack.append((skip,uc))
        elif c=='}':
            flush()
            if stack: skip,uc=stack.pop()
        elif c=='\\':
            if i>=len(src): break
            c=src[i]
            if c in '{}\\':
                i+=1
                if fallback: fallback-=1
                elif not skip: buf.extend(c.encode('latin1'))
            elif c=="'" and i+2<len(src):
                try: b=int(src[i+1:i+3],16)
                except ValueError: b=32
                i+=3
                if fallback: fallback-=1
                elif not skip: buf.append(b)
            elif not c.isalpha():
                i+=1
                if c=='*': skip=True
                elif c=='~' and not skip: flush(); out.append(' ')
            else:
                m=control.match(src,i); word,num=m.group(1),m.group(2); i=m.end()
                if word in destinations or word in ('headerf','headerl','headerr','footerf','footerl','footerr'): skip=True
                elif word=='uc': uc=int(num or 1)
                elif word=='bin': i+=int(num or 0)
                elif word=='u' and not skip: flush(); out.append(chr(int(num or 0)%65536)); fallback=uc
                elif word in ('par','line','row') and not skip: flush(); out.append('\n')
                elif word in ('tab','cell') and not skip: flush(); out.append('\t')
        elif c not in '\r\n' and not skip:
            if fallback: fallback-=1
            else: buf.extend(c.encode('latin1'))
    flush()
    return ''.join(out)


def extract_bytes(data):
    fmt=real_format(data); warnings=[]
    if fmt=='docx':
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            root=ET.fromstring(z.read('word/document.xml'))
            if any(root.iter(W+'ins')) or any(root.iter(W+'del')): warnings.append('含修订痕迹：采用保留插入、排除删除的正文')
            if any(root.iter(W+'drawing')) or any(root.iter(W+'pict')): warnings.append('含图片或绘图，图片内文字未自动识别')
            if any(root.iter(W+'altChunk')): warnings.append('含嵌入式正文，需查看原件')
            if any(root.iter(W+'numPr')): warnings.append('含自动编号，第一版未还原自动编号，请核对原件')
            lines=xml_lines(root)
    elif fmt=='word_xml': lines=xml_lines(ET.fromstring(data))
    else:
        text=extract_doc(data) if fmt=='doc' else extract_rtf(data)
        lines=[{'text':clean(t),'locator':f'提取正文段落 {i}'} for i,t in enumerate(text.splitlines(),1) if clean(t)]
        warnings.append('旧版 Word 正文已提取，版式及自动编号未经逐份人工核验' if fmt=='doc' else 'RTF 正文已提取，版式未经逐份人工核验')
    if sum(len(x['text']) for x in lines)<15: raise ValueError('提取正文过少，需检查原件')
    if '\ufffd' in ''.join(x['text'] for x in lines): warnings.append('包含无法解码字符，需核对原件')
    return {'format':fmt,'lines':lines,'warnings':warnings}


def metadata(path,root,lines):
    if path.relative_to(root).parts[0]=='指导案例':
        from case_support import describe
        return describe(path,root,lines)[0]
    parts=path.relative_to(root).parts; category=parts[0]
    subtype=parts[1] if category=='地方法规' and len(parts)>2 else ''
    region=parts[2] if category=='地方法规' and len(parts)>3 else '全国'
    stem=path.stem.replace('+',' ').strip(); m=re.search(r'_(\d{8})$',stem)
    date=(m[1][:4]+'-'+m[1][4:6]+'-'+m[1][6:]) if m else ''
    fallback=re.sub(r'_\d{8}$|_$','',stem).strip()
    head=[]
    for x in lines[:7]:
        t=re.sub(r'[\u200b\u200c\u200d\ufeff]','',clean(x['text']))
        if not head and re.fullmatch(r'附件\s*\d*[:：]?',t): continue
        if t.startswith(('（','(')) or DATE.search(t) or compact(t)=='目录' or ARTICLE.match(t) or HEADING.match(t) or len(t)>180: break
        if re.search(r'[。；;]',t) or re.search(r'第\s*\d+\s*号|[〔\[]\d{4}[〕\]].{0,10}号',t): break
        head.append(t)
        if len(head)>=4: break
    candidate=''.join(head).strip()
    comparable_fallback=compact(re.sub(r'[（(](?:\d{4}年)?(?:修订|修正|修正文本|修订文本|废止|失效|已废止)[）)]','',fallback))
    suitable=3<=len(candidate)<=240 and len(compact(candidate))>=len(comparable_fallback) and compact(candidate).startswith(comparable_fallback)
    title=candidate if suitable else fallback
    title=re.sub(r'\s+','',title).strip(' +')
    # Strip only explicit temporal title annotations, never substantive parentheses.
    base=re.sub(r'[（(](?:\d{4}年)?(?:修订|修正|修正文本|修订文本|废止|失效|已废止)[）)]','',title)
    family_key='\0'.join((category,subtype,region,compact(base)))
    authority=''
    front=''.join(x['text'] for x in lines[:15])
    am=re.search(r'(全国人民代表大会常务委员会|全国人民代表大会|国务院|国家监察委员会|最高人民法院(?:、最高人民检察院)?|最高人民检察院|[\u4e00-\u9fff]{2,25}人民代表大会常务委员会|[\u4e00-\u9fff]{2,25}人民代表大会)',front)
    if am: authority=am[1]
    effective=[x['text'] for x in lines[-40:] if re.search(r'自.{0,35}(施行|实施)|同时废止',x['text'])][-4:]
    return {'family_id':'law_'+digest(family_key)[:24],'title':title or fallback,'compact_title':compact(title or fallback),'category':category,'subtype':subtype,'region':region,'authority_candidate':authority,'version_date':date,'date_basis':'文件名日期线索，未核验为公布或施行日期' if date else '文件名未提供日期','effective_evidence':effective}


def heading_key(text):
    # Page numbers attached by tabs/dot leaders belong to a TOC, not a title.
    return compact(re.sub(r'(?:[.．·…]{2,}|\t)\s*\d+\s*$','',text))


def heading_title(text):
    return re.sub(r'^第\s*['+NUM+r'\s]+\s*(?:分编|编|章|节)\s*','',text,count=1)


def contents_span(lines):
    """Confirm a repeated heading-only TOC before the first operative article.

    Word TOC fields can omit the visible 目录 label during text extraction.
    Without that label require several distinct entries, no intervening prose,
    and exact heading counterparts in the actual body. Never remove articles.
    """
    toc=next((i for i,x in enumerate(lines[:250]) if compact(x['text'])=='目录'),None)
    first=next((i for i,x in enumerate(lines) if ARTICLE.match(x['text'])),None)
    if first is None:return None
    # Word automatic numbering is sometimes absent from body paragraphs, while
    # the marked contents retain full chapter labels. Require exact, ordered
    # counterparts for every entry before treating this as a contents block.
    if toc is not None and toc<first:
        entries=[];end=toc+1
        while end<first and HEADING.match(lines[end]['text']) and len(lines[end]['text'])<100:
            if entries and heading_key(lines[end]['text'])==heading_key(entries[0]):break
            entries.append(lines[end]['text']);end+=1
        if len(entries)>=2 and end<first:
            position=end;matched=True
            for entry in entries:
                key=heading_key(entry);bare=compact(heading_title(entry))
                hit=next((i for i in range(position,len(lines)) if heading_key(lines[i]['text'])==key or compact(lines[i]['text'])==bare),None)
                if hit is None:matched=False;break
                position=hit+1
            if matched and (heading_key(lines[end]['text'])==heading_key(entries[0]) or compact(lines[end]['text'])==compact(heading_title(entries[0]))):
                return toc,end
    hs=[i for i in range(first) if HEADING.match(lines[i]['text']) and len(lines[i]['text'])<100]
    if not hs:return None
    starts=[i for i in hs if heading_key(lines[i]['text'])==heading_key(lines[hs[0]]['text'])]
    if len(starts)<2:return None
    body_start=starts[-1];start=toc if toc is not None and toc<hs[0] else hs[0]
    entries=[i for i in hs if start<=i<body_start]
    keys={heading_key(lines[i]['text']) for i in entries}
    marked=toc is not None and toc<body_start
    if marked:
        if any(not HEADING.match(x['text']) and compact(x['text'])!='目录' and not compact(x['text']).isdigit() for x in lines[start:body_start]):return None
        return start,body_start
    if len(keys)<3:return None
    if any(not HEADING.match(x['text']) and compact(x['text'])!='目录' and not compact(x['text']).isdigit() for x in lines[start:body_start]):return None
    body_keys={heading_key(x['text']) for x in lines[body_start:] if HEADING.match(x['text'])}
    if not keys.issubset(body_keys):return None
    return start,body_start


def make_units(lines,version_id):
    omit=set()
    span=contents_span(lines)
    if span:omit=set(range(*span))
    restored={}
    if span:
        for i in omit:
            label=lines[i]['text']
            if HEADING.match(label):
                key=compact(heading_title(label))
                restored[key]=label if key not in restored else None
    result=[]; hierarchy={'编':'','分编':'','章':'','节':''}; current=None; seen={}
    def flush():
        nonlocal current
        if current:
            current['content']='\n'.join(current.pop('parts')); current['ordinal']=len(result)+1
            key=digest('\0'.join((version_id,current['kind'],current['label'],current['content'])))[:24]
            seen[key]=seen.get(key,0)+1; current['id']='u_'+key+'_'+str(seen[key])
            result.append(current); current=None
    for i,row in enumerate(lines):
        if i in omit: continue
        text=row['text']; a=ARTICLE.match(text)
        heading_text=restored.get(compact(text)) or text
        h=HEADING.match(heading_text) if len(heading_text)<100 else None
        # References such as 第十条规定... inside a prose line are not new units
        # unless they start the paragraph; this preserves source semantics.
        if h:
            flush(); level=h[1]
            keys=list(hierarchy); idx=keys.index(level)
            for k in keys[idx+1:]: hierarchy[k]=''
            hierarchy[level]=heading_text
            current={'kind':'heading','label':heading_text,'article_number':None,'article_suffix':0,'hierarchy':dict(hierarchy),'locator':row['locator'],'parts':[text]}; flush()
        elif a:
            flush(); number=cn_number(a[1]); suffix=cn_number(a[2]) or 0
            current={'kind':'article','label':re.sub(r'\s','',a[0]),'article_number':number,'article_suffix':suffix,'hierarchy':dict(hierarchy),'locator':row['locator'],'parts':[text]}
        else:
            if current and current['kind']=='preamble' and sum(map(len,current['parts']))>1800: flush()
            if current is None: current={'kind':'preamble','label':'正文','article_number':None,'article_suffix':0,'hierarchy':dict(hierarchy),'locator':row['locator'],'parts':[]}
            current['parts'].append(text)
    flush()
    return result


CONTEXT_ALIASES = {'民法':'中华人民共和国民法典'}
AMBIGUOUS_ALIASES = {
    '劳动':['中华人民共和国劳动法','中华人民共和国劳动合同法'],
    '行政法':['中华人民共和国行政处罚法','中华人民共和国行政诉讼法','中华人民共和国行政许可法','中华人民共和国行政强制法'],
}
QUERY_NUMBER = r'['+NUM+r']+'
QUERY_LOCATOR = re.compile(r'(?<!['+NUM+r'])(?:第\s*)?(?P<number>'+QUERY_NUMBER+r')(?:\s*(?P<article>条))?(?:\s*之\s*(?P<suffix>'+QUERY_NUMBER+r'))?')


def query_terms(text):
    terms=[compact(a or b).strip('《》“”') for a,b in re.findall(r'"([^"]+)"|([^\s，,；;]+)',text)]
    terms=list(dict.fromkeys(t for t in terms if t))
    if len(terms)>12: raise ValueError('一次最多12个关键词')
    return terms


def query_number(text,high):
    if re.search(r'[0-9]',text) and not text.isascii(): raise ValueError('条号请使用完整的阿拉伯数字或中文数字')
    if text and not re.search(r'[十百千万0-9]',text):
        text=''.join(str(dict(zip('零〇一二两三四五六七八九',[0,0,1,2,2,3,4,5,6,7,8,9]))[c]) for c in text)
    value=cn_number(text)
    if value is None or not 1<=value<=high: raise ValueError('条号或条号后缀超出支持范围')
    return value


def parse_query(query,resolve_title=None,allow_bare_number=False,locator_requested=False,expand_aliases=True):
    """Separate a law selector, one article locator and literal body keywords.

    Bare numbers require a resolved law (or an explicitly selected version).
    resolve_title returns exact catalog title candidates, never fuzzy guesses.
    This parser does not change source extraction or the stored article IDs.
    """
    if not isinstance(query,str) or len(query)>300: raise ValueError('关键词须为不超过300字的文本')
    text=re.sub(r'[\u200b\u200c\u200d\ufeff]','',unicodedata.normalize('NFKC',query)).strip()
    plan={'law_title':'','title_terms':[],'content_terms':[],'article_number':None,'article_suffix':None,
          'title_aliases':[],'candidates':[],'needs_clarification':False,'normalized_query':text,'kind':'keywords'}

    def law_prefix(prefix):
        # Prefer the entire name, then a leading token/name and remaining words.
        prefix=prefix.strip(); whole=compact(prefix).strip('《》“”"')
        choices=[(whole,'')]
        for alias in sorted({**ALIASES,**CONTEXT_ALIASES,**AMBIGUOUS_ALIASES},key=len,reverse=True):
            m=re.match(r'^\s*[《“"]?'+re.escape(alias)+r'[》”"]?(?=$|\s)',prefix)
            if m: choices.append((alias,prefix[m.end():]))
        pieces=list(re.finditer(r'\S+',prefix))
        for piece in reversed(pieces[:-1]):
            end=piece.end();choices.append((compact(prefix[:end]).strip('《》“”"'),prefix[end:]))
        for name,remaining in choices:
            if name in AMBIGUOUS_ALIASES: return '',remaining,name,AMBIGUOUS_ALIASES[name]
            title=ALIASES.get(name) or CONTEXT_ALIASES.get(name)
            candidates=[title] if title else (resolve_title(name) if resolve_title and name else [])
            if candidates:
                return (candidates[0] if len(candidates)==1 else ''),remaining,name,candidates
        return '',prefix,'',[]

    locator=None; selected=None
    for m in QUERY_LOCATOR.finditer(text):
        before=text[:m.start()];after=text[m.end():]
        title,remaining,name,candidates=law_prefix(before)
        explicit=bool(m['article'])
        # A bare year, amount, percentage, file number or range stays literal.
        bad_tail=bool(after and not re.match(r'^[\s，,；;。]',after) and not explicit)
        if not explicit and (bad_tail or not (candidates or allow_bare_number and not before.strip())): continue
        if not explicit and re.match(r'^\s*(?:年|月|日|号|元|万元|%|％|[-—~～至、/]|到)',after): continue
        if explicit and re.search(r'['+NUM+r']\s*[-—~～至、/]\s*$',before):
            raise ValueError('暂支持单个条号，请将条号范围拆开检索')
        if locator is not None: raise ValueError('暂支持单个条号，请将多个条号拆开检索')
        locator=m;selected=(title,remaining,name,candidates)
    if locator:
        title,remaining,name,candidates=selected
        tail=text[locator.end():]
        if re.match(r'^\s*(?:第\s*)?'+QUERY_NUMBER+r'\s*[款项]',tail):
            raise ValueError('目前可定位整条，款、项尚未建立独立索引；请先检索对应条号')
        plan.update(kind='article',article_number=query_number(locator['number'],100000),article_suffix=query_number(locator['suffix'],10000) if locator['suffix'] else 0)
        if candidates:
            plan.update(law_title=title,candidates=candidates if len(candidates)>1 else [],needs_clarification=len(candidates)>1)
            if title and name!=compact(title): plan['title_aliases']=[{'term':name,'title':title}]
        elif text[:locator.start()].strip() and re.search(r'(法|法典|条例|规定|办法|解释|规则|决定|决议)[》”"]?\s*$',text[:locator.start()]):
            plan['title_terms']=[compact(text[:locator.start()]).strip('《》“”"')];remaining=''
        plan['content_terms']=query_terms(remaining+' '+tail)
    elif locator_requested:
        title,remaining,name,candidates=law_prefix(text)
        if candidates:
            plan.update(kind='article',law_title=title,candidates=candidates if len(candidates)>1 else [],needs_clarification=len(candidates)>1,content_terms=query_terms(remaining))
            if title and name!=compact(title): plan['title_aliases']=[{'term':name,'title':title}]
        else: plan['content_terms']=query_terms(text)
    else:
        terms=query_terms(text)
        for i,term in enumerate(terms):
            if expand_aliases and term in ALIASES:
                terms[i]=compact(ALIASES[term]);plan['title_aliases'].append({'term':term,'title':ALIASES[term]})
        plan['content_terms']=terms
    plan['normalized_query']=' '.join(filter(None,[plan['law_title'] or ' '.join(plan['title_terms']),
        ('第'+str(plan['article_number'])+'条'+('之'+str(plan['article_suffix']) if plan['article_suffix'] else '')) if plan['article_number'] is not None else '',
        ' '.join(plan['content_terms'])]))
    return plan


def query_parts(query):
    # Compatibility for existing callers; search uses the structured plan.
    plan=parse_query(query)
    terms=([compact(plan['law_title'])] if plan['law_title'] else plan['title_terms'])+plan['content_terms']
    return terms,plan['article_number'],plan['article_suffix'],plan['title_aliases']
