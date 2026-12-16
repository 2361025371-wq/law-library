import io
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch
from contextlib import contextmanager
from contextlib import redirect_stdout

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from parsing import *
from storage import SCHEMA
import catalog
import mcp_server
from efficacy import explicit_status,property_status


def docx_bytes(texts):
    from xml.sax.saxutils import escape
    xml='<w:document xmlns:w="'+W[1:-1]+'"><w:body>'+''.join('<w:p><w:r><w:t>'+escape(s)+'</w:t></w:r></w:p>' for s in texts)+'</w:body></w:document>'
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z: z.writestr('word/document.xml',xml)
    return out.getvalue()


class ParsingTests(unittest.TestCase):
    def test_explicit_status_labels(self):
        self.assertEqual(explicit_status('法规.docx',[{'text':'效力状态：现行有效','locator':'原文段落 1'}])['status'],'有效')
        self.assertEqual(explicit_status('法规.docx',[{'text':'时效性：已废止','locator':'原文段落 1'}])['status'],'已废止')
        self.assertEqual(explicit_status('法规（失效）_20200101.docx',[])['status'],'已失效')
    def test_repeal_clause_is_not_self_status(self):
        lines=[{'text':'第一条 本法适用范围。'},{'text':'第二条 《其他法律》同时废止。'}]
        self.assertEqual(explicit_status('关于废止其他法规的决定_20200101.docx',lines)['status'],'效力待核验')
        self.assertEqual(explicit_status('法规.docx',[{'text':'引用的是现行有效条文。'}])['status'],'效力待核验')
        self.assertEqual(explicit_status('法规（失效）.docx',[{'text':'效力状态：有效'}])['status'],'效力待核验')
    def test_explicit_word_custom_property(self):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:z.writestr('docProps/custom.xml','<Properties><property name="效力状态"><value>有效</value></property><property name="lastModifiedBy"><value>废止</value></property></Properties>')
        props=property_status(out.getvalue());self.assertEqual(len(props),1)
        self.assertEqual(explicit_status('法规.docx',[],props)['status'],'有效')
    def test_thousand_and_suffix(self):
        self.assertEqual(cn_number('一千二百六十'),1260)
        terms,n,s,aliases=query_parts('民法典第1260条')
        self.assertEqual((n,s),(1260,0));self.assertEqual(terms,['中华人民共和国民法典'])
        self.assertEqual(query_parts('刑法第一百三十三条之一')[1:3],(133,1))
    def test_structure_and_toc(self):
        texts=['中华人民共和国民法典','（通过）','目录','第一编 总则','第一章 基本规定','第二编 物权','第一编 总则','第一章 基本规定','第一条 正文甲。','第二编 物权','第一分编 通则','第二条 正文乙。','第一百三十三条之一 特别条文。','第一千二百六十条 附则。']
        lines=extract_bytes(docx_bytes(texts))['lines'];units=make_units(lines,'v')
        self.assertEqual(sum(u['kind']=='article' for u in units),4)
        self.assertEqual(sum(u['label']=='第一章 基本规定' for u in units),1)
        first=next(u for u in units if u['article_number']==1)
        self.assertNotIn('物权',first['content'])
        suffix=next(u for u in units if u['article_suffix']==1)
        self.assertEqual(suffix['label'],'第一百三十三条之一')
        self.assertEqual(next(u for u in units if u['article_number']==2)['hierarchy']['分编'],'第一分编 通则')
    def test_format_detection_not_extension(self):
        self.assertEqual(real_format(docx_bytes(['第一条 正文。'])),'docx')
        flat=b'<?xml version="1.0"?><pkg:package xmlns:pkg="http://schemas.microsoft.com/office/2006/xmlPackage"/>'
        self.assertEqual(real_format(flat),'word_xml')
    def test_unmarked_word_contents_are_not_body_chapters(self):
        headings=['第一章 总则','第二章 管辖','第三章 回避']
        texts=['示例规则',*headings,headings[0],'第一条 正文甲。',headings[1],'第二条 正文乙。',headings[2],'第三条 正文丙。']
        lines=[{'text':t,'locator':str(i)} for i,t in enumerate(texts)]
        self.assertEqual(contents_span(lines),(1,4))
        units=make_units(lines,'v')
        self.assertEqual([u['label'] for u in units if u['kind']=='heading'],headings)
        self.assertEqual([u['article_number'] for u in units if u['kind']=='article'],[1,2,3])
        self.assertEqual(next(u['hierarchy']['章'] for u in units if u['article_number']==1),headings[0])
    def test_repeated_headings_with_prose_are_not_removed(self):
        texts=['第一章 总则','说明原有章节安排。','第二章 管辖','第三章 回避','第一章 总则','第一条 正文。','第二章 管辖','第二条 正文。','第三章 回避','第三条 正文。']
        lines=[{'text':t,'locator':str(i)} for i,t in enumerate(texts)]
        self.assertIsNone(contents_span(lines))
        self.assertIn('说明原有章节安排。','\n'.join(u['content'] for u in make_units(lines,'v')))
    def test_rtf_dbcs_unicode_and_skips(self):
        raw=b"{\\rtf1\\ansi\\ansicpg936{\\fonttbl{\\f0 hidden}}\\'d6\\'d0\\'ce\\'c4\\par \\u31532?\\u19968?\\u26465? text}"
        self.assertEqual(extract_rtf(raw),'中文\n第一条 text')
        self.assertNotIn('hidden',extract_rtf(raw))
        self.assertEqual(extract_rtf(b'{\\rtf1\\ansi\\ansicpg0\\u20013?}'),'中')
        self.assertEqual(extract_rtf(b'{\\rtf1\\headery720\\footery720{\\headerf hidden}{\\footerl hidden}body}'),'body')
    def test_stable_units(self):
        lines=extract_bytes(docx_bytes(['第一条 保留完整原文内容。','第二条 保留完整原文内容。']))['lines']
        self.assertEqual(make_units(lines,'v'),make_units(lines,'v'))
        changed=[dict(x) for x in lines];changed[0]['text']='第一条 修改。'
        self.assertNotEqual(make_units(lines,'v')[0]['id'],make_units(changed,'v')[0]['id'])
    def test_date_not_effective_status(self):
        p=Path('fixture_root/法律/中华人民共和国公司法_20181026.docx')
        m=metadata(p,Path('fixture_root'),[{'text':'中华人民共和国公司法'},{'text':'（2018年修正）'},{'text':'本法自2006年1月1日起施行。'}])
        self.assertEqual(m['version_date'],'2018-10-26');self.assertNotIn('effective_date',m)


class QueryTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');self.db.row_factory=sqlite3.Row;self.db.executescript(SCHEMA)
        self.db.execute('INSERT INTO families VALUES (?,?,?,?,?,?)',('law','中华人民共和国民法典','中华人民共和国民法典','法律','','全国'))
        for n,date in [(1,'2020-05-28'),(2,'2021-05-28')]:
            vid='v'+str(n)
            cur=self.db.execute("INSERT INTO versions(id,family_id,title,compact_title,category,subtype,region,version_date,date_basis,status,status_basis,warnings,source_count,unit_count,article_count,latest_local,primary_source,effective_evidence) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(vid,'law','中华人民共和国民法典','中华人民共和国民法典','法律','','全国',date,'线索','效力待核验','未核验','[]',1,2,2,n==2,'文件.docx','[]'))
            self.db.execute('INSERT INTO title_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens('中华人民共和国民法典')))
            for ordinal,number,body in [(1,1260,'第一千二百六十条 本法自2021年1月1日起施行。'),(2,133,'第一百三十三条之一 股权转让适用本条。'+('新增内容。' if n==2 else ''))]:
                uid=vid+'u'+str(ordinal);cur=self.db.execute('INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?)',(uid,vid,ordinal,'article','第一千二百六十条' if number==1260 else '第一百三十三条之一',number,0 if number==1260 else 1,'{}','原文段落 '+str(ordinal),body,compact(body)))
                self.db.execute('INSERT INTO unit_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens('中华人民共和国民法典'+body)))
            rid=self.db.execute('SELECT rowid FROM versions WHERE id=?',(vid,)).fetchone()[0]
            ts=set()
            for r in self.db.execute('SELECT content FROM units WHERE version_id=?',(vid,)):ts.update(token_set(r[0]))
            self.db.execute('INSERT INTO document_fts(rowid,tokens) VALUES (?,?)',(rid,' '.join(sorted(ts))))
            self.db.execute('INSERT INTO sources VALUES (?,?,?,?,?,?,?,?,?,?,?)',('s'+str(n),vid,'文件'+str(n)+'.docx','文件'+str(n)+'.docx','.docx','docx',123,'hash','已提取','','[]'))
        for k,v in {'source_files':2,'versions':2,'families':1,'units':4,'articles':4,'document_fts':True}.items():self.db.execute('INSERT INTO metadata VALUES (?,?)',(k,json.dumps(v)))
        @contextmanager
        def con():yield self.db
        self.patcher=patch.object(catalog,'connect',con);self.patcher.start()
    def tearDown(self):self.patcher.stop();self.db.close()
    def test_two_character_and_literal_validation(self):
        r=catalog.search_laws('股权',scope='content',view='articles');self.assertEqual(r['total'],2)
        self.assertEqual(catalog.search_laws('权转股',scope='content')['total'],0)
        self.assertEqual(catalog.search_laws('股权 施行',scope='content')['total'],0)
        self.assertEqual(catalog.search_laws('股权 施行',scope='content',match='any')['total'],2)
    def test_locators(self):
        self.assertEqual(catalog.search_laws('民法典第1260条',view='articles')['total'],2)
        self.assertEqual(catalog.search_laws('民法典第一百三十三条之一',view='articles')['total'],2)
        a=catalog.get_article(version_id='v1',article_number=1260)
        self.assertIn('2020-05-28',a['citation']);self.assertIn('效力待核验',a['citation'])
    def test_page_and_latest(self):
        a=catalog.search_laws('民法典',limit=1);b=catalog.search_laws('民法典',limit=1,offset=1)
        self.assertEqual(a['total'],2);self.assertNotEqual(a['items'][0]['version_id'],b['items'][0]['version_id'])
        self.assertEqual(catalog.search_laws('股权',latest_local=True)['items'][0]['version_id'],'v2')
        self.assertEqual(catalog.search_laws('股权',date_to='2020-12-31')['total'],1)
    def test_category_priority_before_title_relevance_and_pagination(self):
        order=['宪法','法律','司法解释','行政法规','监察法规','地方法规']
        for i,category in enumerate(reversed(order)):
            vid='priority'+str(i);title='生态环境法典' if category=='地方法规' else category+'相关生态环境法典文件'
            cur=self.db.execute('INSERT INTO versions(id,family_id,title,compact_title,category,version_date,status,warnings) VALUES (?,?,?,?,?,?,?,?)',(vid,vid,title,compact(title),category,'2026-01-01','效力待核验','[]'))
            self.db.execute('INSERT INTO title_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(title)))
            text='第一条 生态环境法典相关内容。';cur=self.db.execute('INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?)',(vid+'u',vid,1,'article','第一条',1,0,'{}','原文段落 1',text,compact(text)))
            self.db.execute('INSERT INTO unit_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(title+text)))
        a=catalog.search_laws('生态环境法典',scope='title',limit=3);b=catalog.search_laws('生态环境法典',scope='title',limit=3,offset=3)
        self.assertEqual([x['category'] for x in a['items']+b['items']],order)
        units=catalog.search_laws('生态环境法典',scope='content',view='articles')
        self.assertEqual([x['category'] for x in units['items']],order)
    def test_versions_and_comparison(self):
        self.assertEqual(catalog.list_versions(version_id='v1')['total'],2)
        diff=catalog.compare_versions('v1','v2');self.assertEqual(diff['total'],1);self.assertEqual(diff['changes'][0]['kind'],'changed')
    def test_common_laws_order_is_configurable_and_keeps_versions(self):
        for title in ('中华人民共和国刑法','中华人民共和国公司法','中华人民共和国保险法'):
            vid=title
            self.db.execute('INSERT INTO versions(id,family_id,title,compact_title,category,status,warnings,version_date) VALUES (?,?,?,?,?,?,?,?)',(vid,'law',title,title,'法律','现行有效','[]','2024-01-01'))
        self.db.execute("UPDATE versions SET status='现行有效' WHERE id='v2'")
        with patch.dict(catalog.CONFIG,{'common_laws':['中华人民共和国民法典','中华人民共和国刑法','中华人民共和国公司法']}):
            first=catalog.search_laws(category='法律',limit=2)
            self.assertEqual([x['title'] for x in first['items']],['中华人民共和国民法典','中华人民共和国刑法'])
            following=catalog.search_laws(category='法律',limit=2,offset=2)
            self.assertEqual([x['version_id'] for x in following['items']],['中华人民共和国公司法','v1'])
            self.assertEqual(first['total'],5)
        with patch.dict(catalog.CONFIG,{'common_laws':['中华人民共和国公司法','中华人民共和国民法典']}):
            self.assertEqual(catalog.search_laws(category='法律',limit=1)['items'][0]['title'],'中华人民共和国公司法')
    def test_mcp_contract(self):
        r=mcp_server.handle({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}})
        self.assertEqual(r['result']['serverInfo']['name'],'national-laws-local')
        self.assertEqual(len(mcp_server.handle({'jsonrpc':'2.0','id':2,'method':'tools/list'})['result']['tools']),6)
        r=mcp_server.handle({'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'search_laws','arguments':{'query':'股权','limit':10}}})
        self.assertFalse(r['result']['isError']);self.assertEqual(r['result']['structuredContent']['total'],2)
        bad=mcp_server.handle({'jsonrpc':'2.0','id':4,'method':'tools/call','params':{'name':'search_laws','arguments':{'query':'股权','latest_local':'false'}}})
        self.assertTrue(bad['result']['isError'])
    def test_read_pages(self):
        r=catalog.get_law('v1',limit=1);self.assertTrue(r['has_more']);self.assertEqual(r['article_index'],[])
        self.assertEqual(len(catalog.get_law('v1',include_index=True)['article_index']),2)


class IngestionTests(unittest.TestCase):
    def test_source_coverage_duplicates_and_failed_title(self):
        import ingest
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'source';folder=source/'法律';folder.mkdir(parents=True)
            data=root/'data';data.mkdir();cache=data/'cache';cache.mkdir()
            raw=docx_bytes(['示例法律','（2020年通过）','第一条 股权转让的原始规定内容。'])
            (folder/'示例法律_20200101.docx').write_bytes(raw)
            backup=folder/'备份';backup.mkdir();(backup/'示例法律_20200101.docx').write_bytes(raw)
            (folder/'示例法律_20210101.docx').write_bytes(raw)
            (folder/'失败法律_20200101.doc').write_bytes(b'not a valid Word file')
            with patch.object(ingest,'DATA',data),patch.object(ingest,'DB',data/'laws.sqlite3'),redirect_stdout(io.StringIO()):summary=ingest._build(source,cache,0)
            self.assertEqual(summary['source_files'],4);self.assertEqual(summary['versions'],3)
            self.assertEqual(summary['extraction_counts']['提取失败'],1)
            db=sqlite3.connect(data/'laws.sqlite3')
            try:
                self.assertEqual(db.execute('SELECT max(source_count) FROM versions').fetchone()[0],2)
                failed=db.execute("SELECT id FROM versions WHERE title='失败法律'").fetchone()[0]
                self.assertEqual(db.execute('SELECT kind FROM units WHERE version_id=?',(failed,)).fetchone()[0],'pending')
                self.assertEqual(db.execute("SELECT count(*) FROM unit_fts WHERE unit_fts MATCH '失败'").fetchone()[0],1)
                self.assertEqual(db.execute('PRAGMA quick_check').fetchone()[0],'ok')
            finally:db.close()


if __name__=='__main__':unittest.main(verbosity=2)
