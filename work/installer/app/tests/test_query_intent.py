"""Query intent regression checks with competing laws and historical versions."""
import json
import unittest
import test_system as fixtures
import catalog
import mcp_server
from parsing import compact,parse_query,tokens


class QueryIntentTests(unittest.TestCase):
    def setUp(self):
        fixtures.QueryTests.setUp(self)
        for vid in ('v1','v2'):
            self.add_unit(vid,55,0,'第五十五条 可撤销的测试条文，保留完整上下文。')
        self.add_law('criminal','中华人民共和国刑法',133,1,'第一百三十三条之一 测试内容。')
        self.add_law('comment','关于适用中华人民共和国民法典的解释',55,0,'第五十五条 可撤销的解释文件条文。')
        self.add_law('ecology','中华人民共和国生态环境法典',55,0,'第五十五条 测试环境条文。')

    tearDown=fixtures.QueryTests.tearDown

    def add_unit(self,vid,number,suffix,body):
        ordinal=self.db.execute('SELECT coalesce(max(ordinal),0)+1 FROM units WHERE version_id=?',(vid,)).fetchone()[0]
        title=self.db.execute('SELECT title FROM versions WHERE id=?',(vid,)).fetchone()[0]
        uid=f'{vid}-{number}-{suffix}'
        cur=self.db.execute('INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?)',(uid,vid,ordinal,'article',body.split()[0],number,suffix,'{}','原文段落 1',body,compact(body)))
        self.db.execute('INSERT INTO unit_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(title+body)))
        return uid

    def add_law(self,vid,title,number,suffix,body,family=None):
        family=family or vid
        self.db.execute('INSERT OR IGNORE INTO families VALUES (?,?,?,?,?,?)',(family,title,compact(title),'法律','','全国'))
        cur=self.db.execute("INSERT INTO versions(id,family_id,title,compact_title,category,region,version_date,status,warnings) VALUES (?,?,?,?,?,?,?,?,?)",(vid,family,title,compact(title),'法律','全国','2024-01-01','效力待核验','[]'))
        self.db.execute('INSERT INTO title_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(title)))
        return self.add_unit(vid,number,suffix,body)

    def test_equivalent_article_spellings(self):
        expected={'v1-55-0','v2-55-0'}
        for q in ['民法典第55条','民法典55条','民法典55','民法55','民法五十五','民法典五十五条','民法典第55','《民法典》５５','民法典 55','中华人民共和国民法典55','民法典 第 55 条','民法典五五条']:
            with self.subTest(query=q):
                r=catalog.search_laws(q,view='articles')
                self.assertEqual({x['unit_id'] for x in r['items']},expected)
                self.assertEqual(r['query_interpretation']['article_label'],'第55条')

    def test_suffix_and_explicit_parameters(self):
        for q in ['刑法133之一','刑法133条之一','刑法第一百三十三条之一','刑法 第133之一']:
            self.assertEqual(catalog.search_laws(q,view='articles')['items'][0]['version_id'],'criminal')
        self.assertEqual(catalog.search_laws('民法典',article_number=55)['total'],2)
        self.assertEqual(catalog.search_laws('民法典133之一',article_number=55)['total'],2)
        self.assertEqual(catalog.search_laws('民法典',article_number=133,article_suffix=1)['total'],2)

    def test_catalog_names_beyond_static_aliases(self):
        for q in ['生态环境法典55','中华人民共和国生态环境法典五十五条','《生态环境法典》55条 环境']:
            r=catalog.search_laws(q,view='articles')
            self.assertEqual(r['total'],1)
            self.assertEqual(r['items'][0]['version_id'],'ecology')

    def test_law_and_body_terms_are_independent(self):
        for scope in ['all','title','content']:
            for q in ['民法典55条 撤销','民法55 撤销','民法典55 撤销','民法典 撤销 第55条','民法典55条撤销']:
                r=catalog.search_laws(q,scope=scope,view='articles')
                self.assertEqual(r['total'],2)
                self.assertEqual(r['query_interpretation']['content_terms'],['撤销'])
        self.assertEqual(catalog.search_laws('民法典55条 撤销 不存在',match='all')['total'],0)
        self.assertEqual(catalog.search_laws('民法典55条 撤销 不存在',match='any')['total'],2)
        self.assertEqual(catalog.search_laws('民法典55条 不存在',match='any')['total'],0)

    def test_no_cross_law_fallback_and_version_filters(self):
        self.assertEqual(catalog.search_laws('民法55',version_id='criminal')['total'],0)
        self.assertEqual(catalog.search_laws('民法55',category='司法解释')['total'],0)
        self.assertEqual(catalog.search_laws('民法55',latest_local=True)['items'][0]['version_id'],'v2')
        self.assertEqual(catalog.search_laws('民法55',date_to='2020-12-31')['total'],1)
        r=catalog.search_laws('民法99999')
        self.assertEqual(r['total'],0);self.assertIn('未找到对应条文',r['message'])
        self.add_law('revised','中华人民共和国民法典（2024年修订）',55,0,'第五十五条 修订测试条文。',family='law')
        self.assertEqual(catalog.search_laws('民法55')['total'],3)

    def test_bare_number_requires_law_or_selected_version(self):
        self.assertIsNone(catalog.search_laws('55')['article_number'])
        for q in ['55','55条','第55条','五十五']:
            r=catalog.search_laws(q,version_id='v1',view='articles')
            self.assertEqual(r['total'],1);self.assertEqual(r['items'][0]['unit_id'],'v1-55-0')
        self.assertEqual(catalog.search_laws('55条',view='articles')['total'],4)

    def test_dates_amounts_and_file_numbers_stay_literal(self):
        for q in ['2024','民法典2024年','民法典55万元','民法典55%','民法典2024-01-01','民法典〔2024〕55号','民法典2024年第55号','55亿元']:
            with self.subTest(query=q):self.assertIsNone(catalog.search_laws(q)['article_number'])
        self.assertIsNone(parse_query('民法')['article_number'])
        self.assertEqual(parse_query('民法')['content_terms'],['民法'])
        self.assertEqual(parse_query('民法典',expand_aliases=False)['content_terms'],['民法典'])

    def test_within_document_numeric_keyword_is_not_a_jump(self):
        r=catalog.search_laws('2021',version_id='v1',scope='content',view='articles')
        self.assertIsNone(r['article_number'])
        self.assertEqual(r['total'],1)
        self.assertEqual(r['items'][0]['unit_id'],'v1u1')

    def test_ambiguity_is_reported_instead_of_guessed(self):
        for q in ['行政法55','劳动55条']:
            r=catalog.search_laws(q)
            self.assertEqual(r['total'],0)
            self.assertTrue(r['query_interpretation']['needs_clarification'])
            self.assertGreater(len(r['query_interpretation']['candidates']),1)
            self.assertIn('请选择',r['message'])

    def test_unsupported_complex_locators_are_explained(self):
        for q in ['民法典55条第二款','民法典55-60条','民法典第55条 第56条','民法典0条','民法典100001条']:
            with self.subTest(query=q),self.assertRaises(ValueError):catalog.search_laws(q)

    def test_mcp_uses_the_same_intent_and_exact_results(self):
        for q in ['民法55','民法典55条 撤销','生态环境法典55','行政法55']:
            expected=catalog.search_laws(q,view='articles')
            response=mcp_server.handle({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'search_laws','arguments':{'query':q,'view':'articles'}}})['result']
            self.assertFalse(response['isError'])
            result=response['structuredContent']
            self.assertEqual(result['query_interpretation'],expected['query_interpretation'])
            self.assertEqual([x['unit_id'] for x in result['items']],[x['unit_id'] for x in expected['items']])


if __name__=='__main__':unittest.main(verbosity=2)
