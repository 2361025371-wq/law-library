import json
import sqlite3
import unittest
from contextlib import contextmanager
from unittest.mock import patch
import catalog
from effectivity import build_effectivity,extract_document,STATUS_SQL,NOW
from parsing import compact,tokens
from storage import SCHEMA


class EffectivityTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:');self.db.row_factory=sqlite3.Row;self.db.executescript(SCHEMA)
        @contextmanager
        def con():yield self.db
        self.patcher=patch.object(catalog,'connect',con);self.patcher.start()

    def tearDown(self):self.patcher.stop();self.db.close()

    def add(self,vid,title,text,version_date='2020-01-01',family=None,region='全国',category='法律',status='效力待核验'):
        family=family or vid
        self.db.execute('INSERT OR IGNORE INTO families VALUES (?,?,?,?,?,?)',(family,title,compact(title),category,'',region))
        cur=self.db.execute('INSERT INTO versions(id,family_id,title,compact_title,category,region,version_date,status,status_basis,warnings,effective_evidence,unit_count,article_count) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',(vid,family,title,compact(title),category,region,version_date,status,'原文件标注' if status!='效力待核验' else '原文件未标注','[]','[]',1,1))
        self.db.execute('INSERT INTO title_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(title)))
        cur=self.db.execute('INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?)',(vid+'u',vid,1,'article','第一条',1,0,'{}','原文段落 1',text,compact(text)))
        self.db.execute('INSERT INTO unit_fts(rowid,tokens) VALUES (?,?)',(cur.lastrowid,tokens(title+text)))

    def status(self,vid):return catalog.get_law(vid)['status']

    def test_snapshot_default_and_explicit_annotations(self):
        self.add('default','示例法','第一条 正文。')
        self.add('valid','明确有效法','第一条 正文。',status='有效')
        self.add('invalid','明确失效法','第一条 正文。',status='已失效')
        build_effectivity(self.db)
        self.assertEqual(self.status('default'),'现行有效')
        self.assertEqual(self.status('valid'),'有效')
        self.assertEqual(self.status('invalid'),'已失效')
        self.assertIn('库内规则',catalog.get_law('default')['status_basis'])

    def test_self_dates_and_dynamic_future_transition(self):
        self.add('future','将来法','第一条 本法自2099年1月1日起施行。')
        build_effectivity(self.db)
        self.assertEqual(self.status('future'),'尚未生效')
        sql=STATUS_SQL.replace(NOW,"'2100-01-01'")
        later=self.db.execute('SELECT '+sql+' FROM versions v LEFT JOIN effectivity e ON e.version_id=v.id WHERE v.id=?',('future',)).fetchone()[0]
        self.assertEqual(later,'现行有效')

    def test_cited_laws_and_quoted_amendments_are_not_self_dates(self):
        self.add('quote','示例条例','第一条 将原条文修改为：“本条例自2099年1月1日起施行。”\n第二条 正文。')
        self.add('decision','关于修改示例条例的决定','一、将条文修改为：“本条例自2099年1月1日起施行。”\n本决定自2020年1月1日起施行。')
        build_effectivity(self.db)
        self.assertEqual(self.status('quote'),'现行有效')
        self.assertEqual(catalog.get_law('quote')['effective_from'],'')
        self.assertEqual(catalog.get_law('decision')['effective_from'],'2020-01-01')

    def test_expiry_and_self_repeal(self):
        self.add('expiry','试行办法','第一条 本办法自2000年1月1日起施行，有效期为五年。')
        self.add('end','终止条例','第一条 本条例有效期至2000年12月31日。')
        self.add('repeal','终止法','第一条 本法自2000年1月1日起废止。')
        build_effectivity(self.db)
        self.assertEqual(self.status('expiry'),'已失效')
        self.assertEqual(catalog.get_law('expiry')['effective_until'],'2005-01-01')
        self.assertEqual(catalog.get_law('end')['effective_until'],'2001-01-01')
        self.assertEqual(self.status('repeal'),'已废止')

    def test_repeal_links_affect_targets_and_keep_the_repealing_law(self):
        self.add('old','旧法','第一条 正文。')
        self.add('new','新法','第一条 本法自2021年1月1日起施行。《旧法》同时废止。',version_date='2020-05-28')
        build_effectivity(self.db)
        self.assertEqual(self.status('old'),'已废止')
        self.assertEqual(self.status('new'),'现行有效')
        evidence=catalog.get_law('old')['status_evidence']
        self.assertEqual(evidence[0]['source_version_id'],'new')
        self.assertEqual(evidence[0]['unit_id'],'newu')

    def test_repeal_exact_title_region_and_partial_scope(self):
        self.add('a','示例条例','第一条 正文。',region='甲省',category='地方法规')
        self.add('b','示例条例','第一条 正文。',region='乙省',category='地方法规')
        self.add('similar','示例条例实施细则','第一条 正文。',region='甲省',category='地方法规')
        self.add('repealer','废止示例条例的决定','一、废止《示例条例》。本决定自2021年1月1日起施行。',region='甲省',category='地方法规')
        self.add('partial','另一条例','第一条 正文。')
        self.add('change','修改决定','本决定自2021年1月1日起施行。《另一条例》第三条同时废止。')
        build_effectivity(self.db)
        self.assertEqual(self.status('a'),'已废止')
        for vid in ['b','similar','partial','repealer']:self.assertEqual(self.status(vid),'现行有效')

    def test_future_repeal_does_not_end_old_law_early(self):
        self.add('old','旧法','第一条 正文。')
        self.add('new','新法','第一条 本法自2099年1月1日起施行。《旧法》同时废止。')
        build_effectivity(self.db)
        self.assertEqual(self.status('old'),'现行有效')
        self.assertEqual(self.status('new'),'尚未生效')

    def test_repeal_after_commencement_comma_is_linked(self):
        self.add('old','人民检察院民事诉讼监督规则（试行）','第一条 正文。')
        self.add('new','人民检察院民事诉讼监督规则','第一条 本规则自2021年8月1日起施行，《人民检察院民事诉讼监督规则（试行）》同时废止。',version_date='2021-06-26')
        build_effectivity(self.db)
        self.assertEqual(self.status('old'),'已废止')
        self.assertEqual(catalog.get_law('old')['effective_until'],'2021-08-01')
        self.assertEqual(self.status('new'),'现行有效')

    def test_future_revision_keeps_old_version_active_until_start(self):
        self.add('old','示例法','第一条 本法自2000年1月1日起施行。',version_date='1999-01-01',family='same')
        self.add('new','示例法','示例法\n（2020年1月1日修订）\n第一条 本法自2099年1月1日起施行。',family='same')
        build_effectivity(self.db)
        self.assertEqual(self.status('old'),'现行有效')
        self.assertEqual(self.status('new'),'尚未生效')
        self.assertEqual(catalog.get_law('old')['superseded_on'],'2099-01-01')

    def test_past_revision_marks_old_text_modified(self):
        self.add('old','示例法','第一条 本法自2000年1月1日起施行。',version_date='1999-01-01',family='same')
        self.add('new','示例法','示例法\n（2020年1月1日修正）\n第一条 本法自2000年1月1日起施行。',family='same')
        build_effectivity(self.db)
        self.assertEqual(self.status('old'),'已修改')
        self.assertEqual(self.status('new'),'现行有效')
        self.assertIn('原始施行日期',catalog.get_law('new')['effectivity_date_note'])

    def test_chinese_dates_relative_dates_and_fields(self):
        self.add('cn','中文日期条例','第一条 本条例自二〇二〇年五月一日起施行。')
        self.add('relative','示例决定','本决定自公布之日起施行。',version_date='2020-05-01')
        self.add('field','字段条例','施行日期：2099-05-01\n第一条 正文。')
        build_effectivity(self.db)
        self.assertEqual(catalog.get_law('cn')['effective_from'],'2020-05-01')
        self.assertEqual(catalog.get_law('relative')['effective_from'],'2020-05-01')
        self.assertIn('文件名日期线索',catalog.get_law('relative')['effectivity_date_note'])
        self.assertEqual(self.status('field'),'尚未生效')

    def test_code_and_numbered_judicial_interpretation_self_names(self):
        self.add('code','中华人民共和国民法典','第一千二百六十条 本法自2021年1月1日起施行。《旧法》同时废止。')
        self.add('old','旧法','第一条 正文。')
        self.add('interpretation','适用法律的解释（二）','第一条 本解释自2099年1月1日起施行。')
        self.add('temporary','暂行规定','第一条 本规定自2099年1月1日起施行。')
        build_effectivity(self.db)
        self.assertEqual(catalog.get_law('code')['effective_from'],'2021-01-01')
        self.assertEqual(self.status('old'),'已废止')
        self.assertEqual(self.status('interpretation'),'尚未生效')
        self.assertEqual(self.status('temporary'),'尚未生效')

    def test_source_conflicts_and_invalid_dates_are_not_silently_valid(self):
        self.add('invalid','示例法','第一条 本法自2020年2月30日起施行。')
        self.add('conflict','另一法','第一条 本法自2020年1月1日起施行。第二条 本法自2021年1月1日起施行。')
        build_effectivity(self.db)
        self.assertEqual(self.status('invalid'),'效力待核验')
        self.assertEqual(self.status('conflict'),'效力待核验')

    def test_status_filters_and_facets_share_the_current_status(self):
        self.add('active','示例法','第一条 正文。')
        self.add('future','将来法','第一条 本法自2099年1月1日起施行。')
        build_effectivity(self.db)
        r=catalog.search_laws(status='现行有效')
        self.assertEqual(r['total'],1);self.assertEqual(r['items'][0]['version_id'],'active')
        self.assertEqual({x['name']:x['count'] for x in catalog.get_catalog()['facets']['status']},{'现行有效':1,'尚未生效':1})
        self.assertEqual(catalog.get_statuses('active,future')['items'][0]['status'],'现行有效')
        with self.assertRaises(ValueError):catalog.get_statuses(','.join(str(i) for i in range(101)))


if __name__=='__main__':unittest.main(verbosity=2)
