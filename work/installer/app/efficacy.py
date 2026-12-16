"""Read only explicit self-status annotations; never infer from repeal clauses."""
import io
import re
import zipfile
from xml.etree import ElementTree as ET

STATUS_VALUES={'现行有效':'有效','有效':'有效','已修改':'已修改','已修订':'已修改','已废止':'已废止','废止':'已废止','已失效':'已失效','失效':'已失效','尚未生效':'尚未生效','未生效':'尚未生效','部分废止':'部分废止','部分失效':'部分失效','暂停适用':'暂停适用'}
VALUE='|'.join(sorted(STATUS_VALUES,key=len,reverse=True))
LABEL=r'(?:效力状态|时效性|有效性|效力状况)'
FIELD=re.compile(LABEL+r'\s*[：:]\s*('+VALUE+r')(?=$|[\s，,。；;、）)】\]·|])')
TITLE=re.compile(r'[（(【\[]\s*('+VALUE+r')\s*[）)】\]]\s*$')


def property_status(data):
    """Read explicitly named custom properties, never author/modified metadata."""
    if not data.startswith(b'PK\x03\x04'):return []
    out=[]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if 'docProps/custom.xml' not in z.namelist():return []
        for p in ET.fromstring(z.read('docProps/custom.xml')):
            name=p.attrib.get('name','').strip();value=''.join(p.itertext()).strip()
            if re.fullmatch(LABEL,name) and value in STATUS_VALUES:out.append({'raw':value,'status':STATUS_VALUES[value],'where':'Word属性：'+name,'text':name+'：'+value})
    return out


def explicit_status(filename,lines,properties=()):
    candidates=list(properties)
    stem=re.sub(r'\.(?:docx|doc)$','',str(filename),flags=re.I)
    stem=re.sub(r'_\d{8}$|_$','',stem)
    m=TITLE.search(stem)
    if m:candidates.append({'raw':m[1],'status':STATUS_VALUES[m[1]],'where':'原文件名标注','text':stem})
    for row in lines[:60]:
        text=row['text'].strip()
        # Metadata belongs before the first numbered operative provision.
        if re.match(r'^第\s*[零〇一二两三四五六七八九十百千万\d]+\s*条',text):break
        m=FIELD.search(text)
        if m:candidates.append({'raw':m[1],'status':STATUS_VALUES[m[1]],'where':row.get('locator','正文前部'),'text':text[:500]})
    statuses={x['status'] for x in candidates}
    if len(statuses)!=1:return {'status':'效力待核验','status_basis':'原文件未明确标注本文件效力状态' if not candidates else '原文件的效力标注存在冲突，待核验','evidence':candidates}
    c=candidates[0]
    return {'status':c['status'],'status_basis':'原文件标注（'+c['where']+'）：'+c['text'],'evidence':candidates}
