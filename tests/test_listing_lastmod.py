from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build import BASE, NS, article_lastmod, article_list_lastmod, build, load_articles, newest_first, validate_article_times
from validate import validate
import test_content


class ListingDateTests(unittest.TestCase):
    def test_optional_update_time_and_mixed_precision(self):
        item = dict(published='2026-10-01', published_time='15:12:33', updated='2026-10-02')
        self.assertEqual(article_lastmod(item), '2026-10-02')
        timed = dict(item, updated_time='08:12:04')
        later = dict(item, updated_time='23:59:59')
        self.assertEqual(article_lastmod(timed), '2026-10-02T08:12:04+09:00')
        self.assertEqual(article_list_lastmod([later, timed]), '2026-10-02T23:59:59+09:00')
        self.assertEqual(article_list_lastmod([later, item]), '2026-10-02')
        for invalid in [None, 123, '', '24:00:00', '12:60:00', '12:23:60', '9:00:00']:
            with self.assertRaisesRegex(ValueError, 'invalid updated_time'):
                validate_article_times(dict(item, updated_time=invalid), 'test.md')

    def test_published_updated_legacy_and_drafts(self):
        catalog = [{'published': '2026-10-01', 'updated': '2026-10-02'},
                   {'published': '2026-11-01'},
                   {'published': '2099-01-01', 'updated': '2099-02-01', 'draft': True}]
        self.assertEqual(article_list_lastmod(catalog), '2026-11-01')
        catalog[0]['updated'] = '2026-12-01'
        self.assertEqual(article_list_lastmod(catalog), '2026-12-01')
        self.assertIsNone(article_list_lastmod([]))


class ListingSitemapTests(unittest.TestCase):
    setUp = test_content.ContentTests.setUp
    tearDown = test_content.ContentTests.tearDown

    def test_both_sitemaps_use_public_dates_and_detect_missing_date(self):
        _, legacy, articles = load_articles(self.root)
        legacy_article = next(a for a in legacy if a['url'] == '/articles/hangsin-diet-workout.html')
        self.assertEqual(legacy_article['published'], '2026-05-28')
        self.assertGreaterEqual(legacy_article['updated'], legacy_article['published'])
        public = newest_first(a for a in articles if not a['draft'])[0]
        path = self.root / 'content/articles' / (public['slug'] + '.md')
        text = path.read_text(encoding='utf-8')
        text = ''.join(line for line in text.splitlines(keepends=True) if not line.startswith('updated_time:'))
        path.write_text(text.replace('updated: "' + public['updated'] + '"',
                                     'updated: "2098-12-01"'), encoding='utf-8')
        text = self.draft.read_text(encoding='utf-8')
        self.draft.write_text(text.replace('updated: "2026-10-10"', 'updated: "2099-12-01"'), encoding='utf-8')
        out = build(self.root)
        manifest, _, articles = load_articles(self.root)
        for name in ['sitemap.xml', 'sitemap-pages.xml']:
            tree = ET.parse(out / name)
            entry = next(n for n in tree.getroot()
                         if n.findtext(f'{{{NS}}}loc') == BASE + legacy_article['url'])
            self.assertEqual(entry.findtext(f'{{{NS}}}lastmod'), article_lastmod(legacy_article))
            listing = next(n for n in tree.getroot()
                           if n.findtext(f'{{{NS}}}loc') == BASE + '/articles/index.html')
            self.assertEqual(listing.findtext(f'{{{NS}}}lastmod'), '2098-12-01')
            original = (out / name).read_bytes()
            listing.remove(listing.find(f'{{{NS}}}lastmod'))
            tree.write(out / name, encoding='utf-8', xml_declaration=True)
            with self.assertRaisesRegex(ValueError, 'lastmod mismatch'):
                validate(self.root, out, manifest, articles)
            (out / name).write_bytes(original)


if __name__ == '__main__':
    unittest.main()
