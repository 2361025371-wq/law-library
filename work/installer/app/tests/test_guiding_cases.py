from contextlib import contextmanager,redirect_stdout
import io
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import test_system as fixtures
import catalog
import ingest
from case_support import describe,make_units,STATUS,reader_presentation,heading_at
from import_cases import merge
from parsing import tokens

class GuidingCaseTests(unittest.TestCase):
    def test_split_heading_and_inline_keyword_presentation(self):
        units=[{'id':'intro','ordinal':1,'kind':'preamble','label':'案例正文','content':'案例标题\n关键词行政诉讼 听证程序'}, {'id':'main','ordinal':2,'kind':'preamble','label':'相关法条','content':'《某法》第四十二条\n基\n本案\n情\n原告请求撤销行政处罚。\n相\n关法条\n法律引用原文。'}]
        original=[dict(x) for x in units]
        view=reader_presentation(units)
        self.assertEqual(units,original)
        self.assertEqual(view['inline_keyword_units'][0]['keyword_content'],'行政诉讼 听证程序')
        self.assertEqual(view['inline_keyword_units'][0]['remaining_content'],'案例标题')
        self.assertEqual([s['label'] for s in view['inline_sections']],['基本案情','相关法条'])
        self.assertEqual(heading_at(['基','本案','情','正文。'],0),('基本案情',3))
        self.assertIsNone(heading_at(['基','本案中有正文。','情'],0))
        self.assertEqual(view['inline_sections'][0]['anchor_id'],'main-section-基本案情-1')

    def test_case_number_order_and_pagination(self):
        fixture=fixtures.QueryTests();fixture.setUp()
        try:
            cases=[('最高人民法院',100),('最高人民法院',10),('最高人民检察院',20),('最高人民法院',2),('最高人民检察院',2),('最高人民法院',1)]
            for issuer,number in cases:
                title=('指导性案例' if issuer=='最高人民法院' else '检例第')+str(number)+'号：测试案'
                vid=issuer+str(number)
                cur=fixture.db.execute('INSERT INTO versions(id,family_id,title,compact_title,category,subtype,status,warnings) VALUES (?,?,?,?,?,?,?,?)',(vid,'law',title,title,'指导案例',issuer,STATUS,'[]'))
                fixture.db.execute('INSERT INTO title_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(title)))
            result=catalog.search_laws(category='指导案例',limit=3)
            self.assertEqual([x['version_id'] for x in result['items']],['最高人民法院1','最高人民法院2','最高人民法院10'])
            following=catalog.search_laws(category='指导案例',offset=3,limit=3)
            self.assertEqual([x['version_id'] for x in following['items']],['最高人民法院100','最高人民检察院2','最高人民检察院20'])
            selected=catalog.search_laws('指导性案例',scope='title',category='指导案例')
            self.assertEqual([x['version_id'] for x in selected['items']],['最高人民法院1','最高人民法院2','最高人民法院10','最高人民法院100'])
        finally:fixture.tearDown()

    def test_metadata_and_source_sections(self):
        root=Path('fixtures');path=root/'指导案例/最高人民法院指导性案例/指导性案例001号-示例案.docx'
        lines=[{'text':text,'locator':str(i)} for i,text in enumerate(['示例案','（最高人民法院审判委员会讨论通过2024年1月2日发布）','裁判要点','引用《某法》第一条；案例正文。','基本案情','案情原文。','来源：https://www.court.gov.cn/example.html'])]
        meta,extra=describe(path,root,lines)
        self.assertEqual(meta['category'],'指导案例');self.assertEqual(meta['version_date'],'2024-01-02')
        self.assertEqual(extra['case_number'],1);self.assertEqual(extra['issuer'],'最高人民法院')
        units=make_units(lines,'test-case')
        self.assertEqual('\n'.join(u['content'] for u in units),'\n'.join(x['text'] for x in lines))
        self.assertTrue(all(u['kind']!='article' for u in units))
        self.assertEqual([u['label'] for u in units if u['kind']=='heading'],['裁判要点','基本案情'])

    def test_full_build_additive_merge_and_idempotence(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);source=root/'sources';folder=source/'指导案例/最高人民检察院指导性案例';folder.mkdir(parents=True)
            (folder/'检例第001号-示例案.docx').write_bytes(fixtures.docx_bytes(['示例案','（检例第1号）','【关键词】','刑事诉讼','抗诉审查','【要旨】','案例引用某法施行和废止，不属于案例自身效力。','【基本案情】','第一条 这里是案件引用条文。','来源：https://www.spp.gov.cn/example.html']))
            data=root/'built';data.mkdir();cache=data/'cache';cache.mkdir()
            with patch.object(ingest,'DATA',data),patch.object(ingest,'DB',data/'laws.sqlite3'),redirect_stdout(io.StringIO()):ingest._build(source,cache,0)
            incoming=data/'laws.sqlite3';db=sqlite3.connect(incoming)
            self.assertEqual(db.execute('SELECT status FROM current_versions').fetchone()[0],STATUS)
            self.assertEqual(db.execute('SELECT count(*) FROM effectivity').fetchone()[0],0);db.close()
            fixture=fixtures.QueryTests();fixture.setUp();target=root/'combined.sqlite3'
            try:
                original=fixture.db.execute('SELECT * FROM units ORDER BY id').fetchall()
                fixture.db.commit();db=sqlite3.connect(target);fixture.db.backup(db);db.close()
            finally:fixture.tearDown()
            self.assertEqual(merge(incoming,target),1);self.assertEqual(merge(incoming,target),0)
            db=sqlite3.connect(target);db.row_factory=sqlite3.Row
            @contextmanager
            def connect():yield db
            try:
                self.assertEqual([tuple(r) for r in db.execute("SELECT * FROM units WHERE version_id IN ('v1','v2') ORDER BY id")],[tuple(r) for r in original])
                with patch.object(catalog,'connect',connect):
                    result=catalog.search_laws('检例第001号',category='指导案例',subtype='最高人民检察院')
                    self.assertEqual(result['total'],1)
                    self.assertEqual(result['items'][0]['case_info']['case_number'],1)
                    self.assertEqual(result['items'][0]['status'],STATUS)
                    self.assertEqual(result['items'][0]['law_source']['official_url'],'https://www.spp.gov.cn/example.html')
                    law=catalog.get_law(result['items'][0]['version_id'],offset=5,limit=1)
                    keyword_units=law['case_info']['keyword_units']
                    self.assertEqual([u['content'] for u in keyword_units],['【关键词】','刑事诉讼\n抗诉审查'])
                    self.assertFalse(any(u['id'] in {k['id'] for k in keyword_units} for u in law['units']))
            finally:db.close()

if __name__=='__main__':unittest.main()
