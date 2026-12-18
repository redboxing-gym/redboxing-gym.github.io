from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build import BASE, NS, article_list_lastmod, build, load_articles
from validate import validate
import test_content


class ListingDateTests(unittest.TestCase):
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
        public = next(a for a in articles if not a['draft'])
        path = self.root / 'content/articles' / (public['slug'] + '.md')
        text = path.read_text(encoding='utf-8')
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
            self.assertEqual(entry.findtext(f'{{{NS}}}lastmod'), legacy_article['updated'])
            listing = next(n for n in tree.getroot()
                           if n.findtext(f'{{{NS}}}loc') == BASE + '/articles/index.html')
            self.assertEqual(listing.findtext(f'{{{NS}}}lastmod'), '2098-12-01')
            original = (out / name).read_bytes()
            listing.remove(listing.find(f'{{{NS}}}lastmod'))
            tree.write(out / name, encoding='utf-8', xml_declaration=True)
            with self.assertRaisesRegex(ValueError, 'article listing lastmod mismatch'):
                validate(self.root, out, manifest, articles)
            (out / name).write_bytes(original)


if __name__ == '__main__':
    unittest.main()
