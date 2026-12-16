import re
import unittest
from unittest.mock import patch
import test_system as fixtures
import app
import catalog


class CatalogBootstrapTests(unittest.TestCase):
    setUp=fixtures.QueryTests.setUp
    tearDown=fixtures.QueryTests.tearDown

    def test_first_html_contains_all_categories_and_actual_counts(self):
        # The first document must contain labels and counts before app.js or
        # the much richer catalog response has arrived.
        with patch.object(app,'get_catalog',side_effect=AssertionError('Full catalog must not block HTML')):
            html=app.home_html()
        self.assertEqual(re.findall(r'data-category="([^"]+)"',html),['宪法','法律','司法解释','行政法规','监察法规','地方法规','指导案例'])
        counts=dict(re.findall(r'data-category-count="([^"]+)">([^<]*)</small>',html))
        self.assertEqual(counts['法律'],'2')
        self.assertEqual(counts['宪法'],'0')
        self.assertIn('地方性法规',html)

    def test_category_counts_follow_index_updates_without_stale_cache(self):
        before=catalog.get_category_counts()
        self.db.execute("INSERT INTO versions(id,family_id,category,status) VALUES ('added','law','法律','已失效')")
        self.assertEqual(catalog.get_category_counts()['法律'],before['法律']+1)
        self.assertIn('data-category-count="法律">3</small>',app.home_html())
        result=catalog.get_catalog()
        expected=[dict(r) for r in self.db.execute('SELECT status AS name,count(*) AS count FROM current_versions GROUP BY status ORDER BY status')]
        self.assertEqual(result['facets']['status'],expected)
        self.assertEqual(next(x['count'] for x in result['facets']['category'] if x['name']=='法律'),3)

    def test_unavailable_index_does_not_remove_category_navigation(self):
        with patch.object(app,'get_category_counts',side_effect=ValueError('Index unavailable')):
            html=app.home_html()
        self.assertEqual(html.count('data-category-count='),7)
        self.assertEqual(html.count('>—</small>'),7)


if __name__=='__main__':unittest.main(verbosity=2)
