import copy
import json
import unittest
import catalog
from parsing import compact,contents_span,make_units
from reader_support import reader_presentation
import test_system as fixtures


def legacy_units():
    rows=[('preamble','正文','示例条例\n（2020年1月1日通过）\n目 录'),
          ('heading','第一章 总则','第一章 总则'),('heading','第二章 管辖','第二章 管辖'),
          ('heading','第三章 附则','第三章 附则'),('preamble','正文','总 则'),
          ('article','第一条','第一条 正文甲。\n管辖'),('article','第二条','第二条 正文乙。'),
          ('heading','第三章 附则','第三章 附则'),('article','第三条','第三条 正文丙。')]
    return [{'id':'legacy'+str(i),'ordinal':i,'kind':kind,'label':label,'content':text}
            for i,(kind,label,text) in enumerate(rows,1)]


class ReaderContentsTests(unittest.TestCase):
    def test_marked_contents_with_missing_word_numbering(self):
        texts=[line for unit in legacy_units() for line in unit['content'].splitlines()]
        lines=[{'text':text,'locator':str(i)} for i,text in enumerate(texts)]
        self.assertEqual(contents_span(lines),(2,6))
        units=make_units(lines,'v')
        self.assertEqual([u['label'] for u in units if u['kind']=='heading'],['第一章 总则','第二章 管辖','第三章 附则'])
        self.assertEqual([u['article_number'] for u in units if u['kind']=='article'],[1,2,3])
        self.assertEqual(next(u for u in units if u['article_number']==2)['hierarchy']['章'],'第二章 管辖')
        self.assertEqual(next(u for u in units if u['label']=='第一章 总则')['content'],'总 则')

    def test_legacy_display_preserves_original_units_and_real_targets(self):
        units=legacy_units();original=copy.deepcopy(units)
        outline=[{'unit_id':u['id'],'ordinal':u['ordinal'],'label':u['label']} for u in units if u['kind']=='heading']
        info=reader_presentation(units,outline)
        self.assertEqual([x['label'] for x in info['outline']],['第一章 总则','第二章 管辖','第三章 附则'])
        self.assertEqual(info['unit_overrides']['legacy6'],'第一条 正文甲。')
        self.assertNotIn('目录',compact(info['unit_overrides']['legacy1']))
        self.assertEqual(info['redirects']['legacy2'],'legacy5-reader-heading-1')
        self.assertEqual(info['redirects']['legacy5'],'legacy5-reader-heading-1')
        self.assertEqual(info['sections'][1]['placement'],'after')
        self.assertEqual(units,original)

    def test_unconfirmed_contents_or_intervening_prose_are_kept(self):
        units=legacy_units();units[5]['content']='第一条 正文甲。\n管辖权属于人民法院。'
        outline=[{'unit_id':u['id'],'ordinal':u['ordinal'],'label':u['label']} for u in units if u['kind']=='heading']
        self.assertEqual(reader_presentation(units,outline),{})
        lines=[{'text':line} for line in ['目录','第一章 总则','说明原有章节安排。','第二章 管辖','第一章 总则','第一条 正文。','第二章 管辖','第二条 正文。']]
        self.assertIsNone(contents_span(lines))

    def test_paged_api_reuses_layout_without_changing_source(self):
        fixture=fixtures.QueryTests();fixture.setUp()
        try:
            fixture.db.execute("DELETE FROM units WHERE version_id='v1'")
            units=legacy_units()
            for unit in units:
                number={'第一条':1,'第二条':2,'第三条':3}.get(unit['label'])
                fixture.db.execute('INSERT INTO units VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                    (unit['id'],'v1',unit['ordinal'],unit['kind'],unit['label'],number,0,'{}','原文',unit['content'],compact(unit['content'])))
            fixture.db.execute("UPDATE versions SET unit_count=9,article_count=3 WHERE id='v1'")
            first=catalog.get_law('v1',limit=1);last=catalog.get_law('v1',offset=8,limit=1)
            self.assertEqual(first['reader_info'],last['reader_info'])
            self.assertEqual(first['units'][0]['content'],units[0]['content'])
            self.assertEqual(last['units'][0]['content'],units[-1]['content'])
            self.assertNotIn('reader_info',catalog.get_law('v1',include_content=False))
        finally:fixture.tearDown()


if __name__=='__main__':unittest.main()
