"""One read API shared by the browser and MCP."""
import difflib
import json
import re
import time
from collections import Counter
from parsing import compact,parse_query,fts_expression,cn_number,ARTICLE
from storage import connect,DATA,CONFIG
from effectivity import STATUS_SQL

VERSION_COLUMNS='v.id AS version_id,v.family_id,v.title,v.category,v.subtype,v.region,v.authority_candidate,v.version_date,v.date_basis,v.status,v.status_basis,v.warnings,v.source_count,v.unit_count,v.article_count,v.latest_local,v.primary_source,v.effective_from,v.effective_until,v.superseded_on,v.status_evidence,v.effectivity_date_note,v.status_as_of,v.status_rule'
CATEGORY_ORDER="CASE v.category WHEN '宪法' THEN 0 WHEN '法律' THEN 1 WHEN '司法解释' THEN 2 WHEN '行政法规' THEN 3 WHEN '监察法规' THEN 4 WHEN '地方法规' THEN 5 WHEN '指导案例' THEN 6 ELSE 7 END"
CASE_NUMBER_ORDER="CASE WHEN v.category='指导案例' THEN CASE v.subtype WHEN '最高人民法院' THEN 0 ELSE 1 END ELSE 0 END,CASE WHEN v.category='指导案例' THEN CAST(replace(replace(replace(substr(v.title,1,instr(v.title,'号')-1),'指导性案例',''),'指导案例',''),'检例第','') AS INTEGER) ELSE 0 END"

def common_law_order():
    titles=list(dict.fromkeys(compact(title) for title in CONFIG.get('common_laws',[]) if title))
    if not titles:return '0+0',[]
    placeholders=','.join('?' for _ in titles)
    bucket="CASE WHEN v.category='法律' AND v.compact_title IN ("+placeholders+") THEN CASE WHEN v.status IN ('现行有效','有效') THEN 0 ELSE 1 END ELSE 2 END"
    rank="CASE WHEN v.category='法律' THEN CASE v.compact_title "+' '.join('WHEN ? THEN '+str(i) for i in range(len(titles)))+' ELSE '+str(len(titles))+' END ELSE '+str(len(titles))+' END'
    return bucket+','+rank,titles+titles


def bounded(value,low,high):
    if isinstance(value,bool): raise ValueError('分页参数必须为整数')
    try: value=int(value)
    except (ValueError,TypeError): raise ValueError('分页参数必须为整数')
    if not low<=value<=high: raise ValueError(f'分页参数范围为{low}至{high}')
    return value


def decode(row):
    out=dict(row)
    if 'source_path' in out: out['source_path']=out.get('source_rel','')
    for key in ('warnings','hierarchy','effective_evidence','status_evidence'):
        if key in out: out[key]=json.loads(out[key] or ('{}' if key=='hierarchy' else '[]'))
    return out


def snippet(content,terms,length=240):
    # Highlighting stays in the UI; return unchanged text near the first match.
    s=content or ''; start=0
    for t in terms:
        hit=compact(s).find(t)
        if hit>=0:
            # Offset in compact text may differ: locate literal terms when possible.
            raw=s.casefold().find(t)
            start=max(0,(raw if raw>=0 else 0)-60); break
    return ('…' if start else '')+s[start:start+length]+('…' if len(s)>start+length else '')


def search_laws(query='',scope='all',match='all',category='',subtype='',region='',status='',date_from='',date_to='',latest_local=False,version_id='',article_number=None,article_suffix=None,view='documents',limit=20,offset=0):
    if isinstance(query,str):
        query=re.sub(r'指导性?案例\s*(?:第\s*)?0*(\d+)\s*号',lambda m:'指导性案例'+str(int(m[1]))+'号',query)
        query=re.sub(r'检例\s*第\s*0*(\d+)\s*号',lambda m:'检例第'+str(int(m[1]))+'号',query)
    started=time.perf_counter(); limit=bounded(limit,1,100); offset=bounded(offset,0,10000000)
    if scope not in ('all','title','content') or match not in ('all','any') or view not in ('documents','articles'): raise ValueError('无效的检索范围、匹配规则或结果视图')
    if not isinstance(latest_local,bool): raise ValueError('latest_local须为布尔值')
    with connect() as conn:
        def resolve_title(name):
            return [r['title'] for r in conn.execute('SELECT DISTINCT title FROM families WHERE compact_title IN (?,?) ORDER BY title',(name,'中华人民共和国'+name))]
        plan=parse_query(query,resolve_title=resolve_title,allow_bare_number=bool(version_id) and scope!='content',locator_requested=article_number is not None,expand_aliases=scope!='content')
    parsed_number=plan['article_number'];parsed_suffix=plan['article_suffix'];expansions=plan['title_aliases']
    if article_number is not None:
        parsed_number=bounded(article_number,1,100000)
        if parsed_number!=plan['article_number']: parsed_suffix=0
    if article_suffix is not None: parsed_suffix=bounded(article_suffix,0,10000)
    plan.update(article_number=parsed_number,article_suffix=parsed_suffix)
    terms=([compact(plan['law_title'])] if plan['law_title'] else plan['title_terms'])+plan['content_terms']
    has_units=scope=='content' or view=='articles' or parsed_number is not None or bool(terms) and scope=='all'
    conditions=[]; params=[]
    for k,v in {'category':category,'subtype':subtype,'region':region,'status':status,'id':version_id}.items():
        if v:
            if not isinstance(v,str) or len(v)>300: raise ValueError('筛选条件过长或类型错误')
            conditions.append('v.'+k+'=?'); params.append(v)
    for k,date in (('>=',date_from),('<=',date_to)):
        if date:
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date): raise ValueError('日期格式须为YYYY-MM-DD')
            conditions.append('v.version_date'+k+'?'); params.append(date)
    if latest_local: conditions.append('v.latest_local=1')
    base_conditions=list(conditions);base_params=list(params)
    if parsed_number is not None:
        conditions+=['u.article_number=?','u.article_suffix=?']; params.extend([parsed_number,parsed_suffix or 0])
    # A resolved law is an exact family selector, independent of body keywords.
    # Historical versions remain subject to the caller's existing filters.
    effective_scope=scope;expr=''
    if plan['needs_clarification']: conditions.append('0')
    if parsed_number is not None:
        if plan['law_title']:
            title=compact(plan['law_title'])
            conditions.append('(v.compact_title=? OR v.family_id IN (SELECT id FROM families WHERE compact_title=?))');params.extend([title,title])
        for term in plan['title_terms']:
            conditions.append('instr(v.compact_title,?)>0');params.append(term)
        body_terms=plan['content_terms']
        if body_terms:
            conditions.append('('+(' AND ' if match=='all' else ' OR ').join('instr(u.compact_content,?)>0' for _ in body_terms)+')');params.extend(body_terms)
            expr=fts_expression(body_terms,match)
            if expr:
                conditions.append('u.rowid IN (SELECT rowid FROM unit_fts WHERE unit_fts MATCH ?)');params.append(expr)
    elif terms:
        checks=[]
        for term in terms:
            fields=['v.compact_title'] if effective_scope=='title' else ['u.compact_content'] if effective_scope=='content' else ['v.compact_title','u.compact_content']
            checks.append('('+' OR '.join('instr('+f+',?)>0' for f in fields)+')'); params.extend([term]*len(fields))
        conditions.append('('+(' AND ' if match=='all' else ' OR ').join(checks)+')')
        expr=fts_expression(terms,match)
        if expr:
            if effective_scope=='title': conditions.append('v.rowid IN (SELECT rowid FROM title_fts WHERE title_fts MATCH ?)')
            else: conditions.append('u.rowid IN (SELECT rowid FROM unit_fts WHERE unit_fts MATCH ?)')
            params.append(expr)
    where=' WHERE '+' AND '.join(conditions) if conditions else ''
    source=' FROM current_versions v'+(' JOIN units u ON u.version_id=v.id' if has_units else '')
    order_params=[]
    if terms:
        score='CASE WHEN v.compact_title=? THEN 0 WHEN instr(v.compact_title,?)>0 THEN 1 ELSE 2 END'
        order_params=[terms[0],terms[0]]
    else: score='0+0'
    popular,popular_params=common_law_order()
    order_params+=popular_params
    order=CATEGORY_ORDER+','+CASE_NUMBER_ORDER+','+score+','+popular+',v.title,v.version_date DESC,v.id'
    strategy='indexed_units'
    with connect() as conn:
        # Very common words can match a million units. For document results,
        # stop at the first exact hit in each version instead of grouping every
        # hit in the corpus. The FTS probe reads at most 30,001 small row IDs.
        flag=conn.execute("SELECT value FROM metadata WHERE key='document_fts'").fetchone()
        short=bool(view=='documents' and has_units and parsed_number is None and effective_scope!='title' and len(terms)==1 and re.fullmatch(r'[^\W_]{1,2}',terms[0],re.UNICODE) and flag and json.loads(flag[0]))
        broad=bool(not short and view=='documents' and has_units and terms and parsed_number is None and effective_scope!='title' and expr and conn.execute('SELECT 1 FROM unit_fts WHERE unit_fts MATCH ? LIMIT 1 OFFSET 30000',(expr,)).fetchone())
        if short or broad:
            strategy='version_short_word_index' if short else 'per_version_exists'
            unit_conditions=conditions[len(base_conditions):-1]
            unit_params=params[len(base_params):-1]
            checks=' AND '.join(unit_conditions) or '1'
            if short:
                selector='v.rowid IN (SELECT rowid FROM document_fts WHERE document_fts MATCH ?)';fast_params=[*base_params,expr]
                if effective_scope=='all': selector='('+selector+' OR v.rowid IN (SELECT rowid FROM title_fts WHERE title_fts MATCH ?))';fast_params.append(expr)
            else:
                selector='EXISTS (SELECT 1 FROM units u WHERE u.version_id=v.id AND '+checks+')';fast_params=base_params+unit_params
            fast_where=' WHERE '+' AND '.join([*base_conditions,selector])
            total=conn.execute('SELECT count(*) FROM current_versions v'+fast_where,fast_params).fetchone()[0]
            rows=conn.execute('SELECT '+VERSION_COLUMNS+' FROM current_versions v'+fast_where+' ORDER BY '+order+' LIMIT ? OFFSET ?',fast_params+order_params+[limit,offset]).fetchall()
            items=[]
            for row in rows:
                item=decode(row)
                unit=conn.execute('SELECT u.id,u.label,u.content,u.locator FROM units u JOIN versions v ON v.id=u.version_id WHERE u.version_id=? AND '+checks+' ORDER BY u.ordinal LIMIT 1',[item['version_id'],*unit_params]).fetchone()
                item['hit_count']=None
                item['snippet']=snippet(unit['content'],terms) if unit else ''
                if unit:item.update(unit_id=unit['id'],label=unit['label'],locator=unit['locator'])
                items.append(item)
        elif view=='documents':
            total=conn.execute('SELECT count(DISTINCT v.id)'+source+where,params).fetchone()[0]
            # Grouping, stable ordering and pagination happen in SQL. Only a page
            # of result rows and one preview per row crosses into Python.
            group=' GROUP BY v.id' if has_units else ''
            extra=',count(*) AS hit_count,min(u.ordinal) AS first_ordinal' if has_units else ',0 AS hit_count,NULL AS first_ordinal'
            rows=conn.execute('SELECT '+VERSION_COLUMNS+extra+source+where+group+' ORDER BY '+order+' LIMIT ? OFFSET ?',params+order_params+[limit,offset]).fetchall()
            items=[]
            for row in rows:
                item=decode(row)
                unit=conn.execute('SELECT id,label,content,locator FROM units WHERE version_id=? AND ordinal=?',(item['version_id'],item['first_ordinal'] or 1)).fetchone()
                item['snippet']=snippet(unit['content'],terms) if unit else '正文提取失败，请查看原件'
                if unit: item.update(unit_id=unit['id'],label=unit['label'],locator=unit['locator'])
                items.append(item)
        else:
            total=conn.execute('SELECT count(*)'+source+where,params).fetchone()[0]
            rows=conn.execute('SELECT '+VERSION_COLUMNS+',u.id AS unit_id,u.ordinal,u.label,u.locator,u.content'+source+where+' ORDER BY '+order+',u.ordinal LIMIT ? OFFSET ?',params+order_params+[limit,offset]).fetchall()
            items=[decode(r) for r in rows]
            for x in items: x['snippet']=snippet(x.pop('content'),terms)
    label=('第'+str(parsed_number)+'条'+('之'+str(parsed_suffix) if parsed_suffix else '')) if parsed_number is not None else ''
    interpretation={**plan,'article_label':label}
    interpretation['normalized_query']=' '.join(filter(None,[plan['law_title'] or ' '.join(plan['title_terms']),label,' '.join(plan['content_terms'])]))
    message=''
    if plan['needs_clarification']: message='这个简称可能对应多部法规，请选择具体法规后检索。'
    elif not total and parsed_number is not None: message='在当前版本及筛选条件下未找到对应条文，可检查条号、切换版本或清空筛选；未自动替换为其他法规条文。'
    return {'query':query,'total':total,'limit':limit,'offset':offset,'view':view,'items':items,'highlight_terms':terms,'title_aliases':expansions,'article_number':parsed_number,'article_suffix':parsed_suffix,'query_interpretation':interpretation,'message':message,'query_strategy':strategy,'applied_filters':{'scope':scope,'match':match,'category':category,'subtype':subtype,'region':region,'status':status,'date_from':date_from,'date_to':date_to,'latest_local':latest_local,'version_id':version_id},'elapsed_ms':round((time.perf_counter()-started)*1000,2),'note':'版本日期和本地较新不代表现行有效；法规分组尚未核验沿革'}


def get_law(version_id,offset=0,limit=60,include_content=True,include_index=False):
    offset=bounded(offset,0,100000); limit=bounded(limit,1,300)
    if not isinstance(include_content,bool): raise ValueError('include_content须为布尔值')
    with connect() as conn:
        row=conn.execute('SELECT * FROM current_versions WHERE id=?',(version_id,)).fetchone()
        if row is None: raise ValueError('没有找到该法规版本')
        out=decode(row); out['version_id']=out.pop('id')
        out['sources']=[decode(r) for r in conn.execute('SELECT * FROM sources WHERE version_id=? ORDER BY source_rel',(version_id,))]
        out['outline']=[dict(r) for r in conn.execute("SELECT id AS unit_id,ordinal,label,hierarchy FROM units WHERE version_id=? AND kind='heading' ORDER BY ordinal",(version_id,))]
        out['article_index']=[dict(r) for r in conn.execute("SELECT id AS unit_id,ordinal,label,article_number,article_suffix FROM units WHERE version_id=? AND kind='article' ORDER BY ordinal",(version_id,))] if include_index else []
        out['units']=[decode(r) for r in conn.execute('SELECT * FROM units WHERE version_id=? ORDER BY ordinal LIMIT ? OFFSET ?',(version_id,limit,offset))] if include_content else []
        out['offset']=offset; out['limit']=limit; out['has_more']=include_content and offset+len(out['units'])<out['unit_count']
        if include_content and out['category']!='指导案例' and out['article_count']:
            from reader_support import has_contents_marker,reader_presentation
            first=conn.execute("SELECT min(ordinal) FROM units WHERE version_id=? AND kind='article'",(version_id,)).fetchone()[0]
            prefix=[dict(unit) for unit in conn.execute('SELECT content FROM units WHERE version_id=? AND ordinal<? ORDER BY ordinal',(version_id,first))]
            if has_contents_marker(prefix):
                units=[dict(unit) for unit in conn.execute('SELECT id,ordinal,kind,label,content FROM units WHERE version_id=? ORDER BY ordinal',(version_id,))]
                presentation=reader_presentation(units,out['outline'])
                if presentation:out['reader_info']=presentation
        # Paginated text and a compact outline are separate from article indexes.
        # The complete index is bounded by the source document, never by corpus.
    return out


def get_article(version_id='',article_number=None,article_suffix=0,unit_id='',context=1):
    context=bounded(context,0,4)
    with connect() as conn:
        if unit_id: row=conn.execute('SELECT * FROM units WHERE id=?',(unit_id,)).fetchone()
        else:
            if not version_id or article_number is None: raise ValueError('须提供unit_id或version_id与article_number')
            row=conn.execute('SELECT * FROM units WHERE version_id=? AND article_number=? AND article_suffix=? ORDER BY ordinal LIMIT 1',(version_id,bounded(article_number,1,100000),bounded(article_suffix,0,10000))).fetchone()
        if row is None: raise ValueError('没有找到该条文')
        unit=decode(row); version=decode(conn.execute('SELECT '+VERSION_COLUMNS+' FROM current_versions v WHERE v.id=?',(unit['version_id'],)).fetchone())
        around=[decode(r) for r in conn.execute('SELECT * FROM units WHERE version_id=? AND ordinal BETWEEN ? AND ? ORDER BY ordinal',(unit['version_id'],unit['ordinal']-context,unit['ordinal']+context))]
        sources=[decode(r) for r in conn.execute('SELECT source_rel,source_path,sha256 FROM sources WHERE version_id=? ORDER BY source_rel',(unit['version_id'],))]
    citation=f"《{version['title']}》{unit['label']}（版本日期线索：{version['version_date'] or '不详'}；{version['status']}；{unit['locator']}）"
    return {'version':version,'unit':unit,'context':around,'sources':sources,'citation':citation,'citation_text':citation+'\n'+unit['content']+'\n来源：'+sources[0]['source_path']}


def list_versions(family_id='',version_id='',limit=100,offset=0):
    limit=bounded(limit,1,100); offset=bounded(offset,0,100000)
    with connect() as conn:
        if version_id:
            r=conn.execute('SELECT family_id FROM current_versions WHERE id=?',(version_id,)).fetchone()
            if r is None: raise ValueError('版本不存在')
            family_id=r[0]
        if not family_id: raise ValueError('须提供family_id或version_id')
        total=conn.execute('SELECT count(*) FROM current_versions WHERE family_id=?',(family_id,)).fetchone()[0]
        items=[decode(r) for r in conn.execute('SELECT '+VERSION_COLUMNS+' FROM current_versions v WHERE family_id=? ORDER BY version_date DESC,id LIMIT ? OFFSET ?',(family_id,limit,offset))]
    return {'family_id':family_id,'total':total,'items':items,'offset':offset,'limit':limit,'note':'同名分组为导航线索，尚未核验沿革；本地较新版本不等于现行有效'}


def compare_versions(left_version_id,right_version_id,limit=40,offset=0):
    limit=bounded(limit,1,100); offset=bounded(offset,0,100000)
    if left_version_id==right_version_id: raise ValueError('请选择两个不同版本')
    with connect() as conn:
        versions=[conn.execute('SELECT '+VERSION_COLUMNS+' FROM current_versions v WHERE id=?',(v,)).fetchone() for v in (left_version_id,right_version_id)]
        if any(r is None for r in versions): raise ValueError('版本不存在')
        if versions[0]['family_id']!=versions[1]['family_id']: raise ValueError('请选择同一法规分组内的两个版本')
        maps=[]
        for v in (left_version_id,right_version_id):
            found={}; occurrences={}
            for row in conn.execute('SELECT * FROM units WHERE version_id=? ORDER BY ordinal',(v,)):
                u=decode(row)
                if u['kind']=='article': key=('article',u['article_number'],u['article_suffix'])
                else: key=(u['kind'],u['label'])
                occurrences[key]=occurrences.get(key,0)+1; found[(*key,occurrences[key])]=u
            maps.append(found)
    changes=[]
    for key in dict.fromkeys([*maps[0],*maps[1]]):
        a=maps[0].get(key); b=maps[1].get(key)
        if a and b and compact(a['content'])==compact(b['content']): continue
        changes.append({'kind':'changed' if a and b else 'added' if b else 'removed','label':(b or a)['label'],'left':a['content'] if a else '', 'right':b['content'] if b else '', 'left_unit_id':a['id'] if a else '', 'right_unit_id':b['id'] if b else ''})
    return {'left':decode(versions[0]),'right':decode(versions[1]),'total':len(changes),'offset':offset,'limit':limit,'changes':changes[offset:offset+limit],'note':'按原条号及结构标签对照；条号迁移可能显示为新增/删除，不据此自动认定法律含义或效力变化'}


def get_category_counts():
    """Small covering-index query used for the very first HTML response."""
    with connect() as conn:
        return {r['category']:r['count'] for r in conn.execute('SELECT category,count(*) AS count FROM versions GROUP BY category')}


def get_catalog():
    with connect() as conn:
        meta={r['key']:json.loads(r['value']) for r in conn.execute('SELECT * FROM metadata')}
        # Static facets do not depend on the large evidence table. One small
        # grouped scan supplies the tree and all three static facet lists.
        tree=[dict(r) for r in conn.execute('SELECT category,subtype,region,count(*) AS count FROM versions GROUP BY category,subtype,region ORDER BY category,subtype,region')]
        facets={}
        for key in ('category','subtype','region'):
            counts=Counter()
            for row in tree:counts[row[key]]+=row['count']
            facets[key]=[{'name':name,'count':counts[name]} for name in sorted(counts,key=lambda x:(x is not None,x or ''))]
        # Read status/date fields from covering indexes, without loading each
        # version's preview or its long evidence/basis text. GROUP BY 1 refers
        # to the derived status, rather than the original v.status column.
        facets['status']=[dict(r) for r in conn.execute('SELECT '+STATUS_SQL+' AS name,count(*) AS count FROM versions v INDEXED BY version_status_lookup LEFT JOIN effectivity e INDEXED BY effectivity_status_dates ON e.version_id=v.id GROUP BY 1 ORDER BY 1')]
    return {'metadata':meta,'facets':facets,'tree':tree,'semantics':{'status':'按用户指定的下载库快照规则，未见废止、失效等反向证据时默认现行有效；另检查原文施行日期、本地修改/废止证据并保留依据，未逐件联网核验','region':'依原目录按省级归组，不代表法规适用于全省；具体适用范围请读原文','version_date':'文件名日期线索，不自动等同公布或施行日期','latest_local':'仅按本地版本日期比较，不代表现行有效'}}


def get_statuses(version_ids=''):
    """Refresh browser bookmarks without trusting their saved status snapshot."""
    if not isinstance(version_ids,str) or len(version_ids)>8000:raise ValueError('版本列表过长或类型错误')
    ids=list(dict.fromkeys(x for x in version_ids.split(',') if x))
    if len(ids)>100:raise ValueError('一次最多读取100个版本的效力')
    if not ids:return {'items':[]}
    with connect() as conn:
        items=[decode(r) for r in conn.execute('SELECT '+VERSION_COLUMNS+' FROM current_versions v WHERE v.id IN ('+','.join('?' for _ in ids)+')',ids)]
    return {'items':items}


def _with_provenance(function):
    """Add fields without changing existing IDs, queries, or index tables."""
    from functools import wraps
    @wraps(function)
    def wrapped(*args,**kwargs):
        result=function(*args,**kwargs)
        case_ids=set()
        def find_cases(value):
            if isinstance(value,list):
                for item in value:find_cases(item)
            elif isinstance(value,dict):
                if value.get('category')=='指导案例' and value.get('version_id'):case_ids.add(value['version_id'])
                for item in value.values():find_cases(item)
        find_cases(result)
        case_details={}
        with connect() as conn:
            meta={r['key']:json.loads(r['value']) for r in conn.execute('SELECT key,value FROM metadata')}
            if case_ids and conn.execute("SELECT 1 FROM sqlite_master WHERE name='case_metadata'").fetchone():
                for row in conn.execute('SELECT * FROM case_metadata WHERE version_id IN ('+','.join('?' for _ in case_ids)+')',list(case_ids)):
                    case_details[row['version_id']]=dict(row)
                    if function.__name__=='get_law':
                        # Header keywords must remain available on every body page.
                        # Keep original unit IDs so existing search/bookmark links work.
                        from case_support import reader_presentation
                        units=[dict(unit) for unit in conn.execute("SELECT id,ordinal,kind,label,content FROM units WHERE version_id=? ORDER BY ordinal",(row['version_id'],))]
                        case_details[row['version_id']]['keyword_units']=[unit for unit in units if unit['label']=='关键词']
                        case_details[row['version_id']].update(reader_presentation(units))
        updated=meta.get('data_updated_at',meta.get('indexed_at'))
        data_version=meta.get('data_version') or ('index-'+str(updated) if updated else 'unknown')
        snapshot_date=str(updated)[:10] if updated else '未知'
        anon=meta.get('anonymization') if isinstance(meta.get('anonymization'),dict) else {}
        desensitized_scope=str(anon.get('scope') or '')
        legal_notice=('本工具为个人独立开发的非官方法律法规检索工具，内容仅供法律学习、研究与法规查询参考，不构成正式法律意见；'
                      '法律适用请以有权机关正式公布的现行有效文本为准；经脱敏处理的指导案例并非未经修改的官方原文。'
                      '接入第三方人工智能客户端时，查询内容与检索结果可能被传输至该第三方服务，请勿输入依法应当保密或未经授权披露的信息。')
        def enrich(value):
            if isinstance(value,list):
                for item in value: enrich(item)
            elif isinstance(value,dict):
                # Old indexes may carry machine-specific provenance. Only relative
                # source identifiers are public; no caller can submit a file path.
                if 'source_root' in value: value['source_root']='sources'
                if 'source_path' in value: value['source_path']=value.get('source_rel','')
                for item in list(value.values()): enrich(item)
                if 'version_id' in value and 'title' in value:
                    value['law_source']={'collection':'法规数据本地快照','source_rel':value.get('primary_source'),'official_url':None,'verification':'本地来源文件，未逐件联网核验'}
                    value['efficacy_status']=value.get('status')
                    value['version_info']={'version_id':value['version_id'],'version_date':value.get('version_date'),'date_basis':value.get('date_basis')}
                    value['data_version']=data_version
                    value['data_updated_at']=updated
                    value['data_snapshot_date']=snapshot_date
                    is_case=value.get('category')=='指导案例'
                    desensitized=bool(is_case and desensitized_scope=='指导案例')
                    value['desensitized']=desensitized
                    value['compliance_info']={
                        'issuing_authority':value.get('authority_candidate') or '未知或暂缺',
                        'publication_date':value.get('version_date') or '未知或暂缺',
                        'publication_date_basis':value.get('date_basis') or '版本日期为文件名线索，不等同公布日期',
                        'effective_date':value.get('effective_from') or '未知或暂缺',
                        'status':value.get('status') or '未知',
                        'status_note':'效力状态依据本地快照规则，未逐件联网核验；具体以有权机关正式公布的现行有效文本为准',
                        'source_rel':value.get('primary_source') or '未知',
                        'data_snapshot_date':snapshot_date,
                        'desensitized':desensitized,
                        'desensitization_note':('已经脱敏处理，文本并非未经修改的官方原文，不保证完全消除个人信息识别风险' if desensitized else '正文未作脱敏处理'),
                    }
                    if value.get('category')=='指导案例':
                        from urllib.parse import urlsplit
                        details=case_details.get(value['version_id'],{})
                        value['case_info']=details
                        url=details.get('source_url','');host=urlsplit(url).hostname or ''
                        official=any(host==domain or host.endswith('.'+domain) for domain in ('court.gov.cn','spp.gov.cn'))
                        value['law_source']={'collection':'两高指导性案例','source_rel':value.get('primary_source'),'source_url':url or None,'official_url':url if official else None,'verification':'来源链接取自用户提供原件，未联网逐件核验'}
        enrich(result)
        result['data_version']=data_version
        result['data_updated_at']=updated
        result['data_snapshot_date']=snapshot_date
        result['schema_version']=meta.get('schema_version','1')
        result['legal_notice']=legal_notice
        return result
    return wrapped

for _name in ('search_laws','get_law','get_article','list_versions','compare_versions','get_catalog','get_statuses'):
    globals()[_name]=_with_provenance(globals()[_name])


