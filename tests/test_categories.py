"""Category migration, output and automatic cross-category recommendations."""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build import ROOT, build, home_article_groups, load_articles, listing_pages, newest_first, validate_article_times
from categories import CATEGORIES


class CategoryTests(unittest.TestCase):
    def test_newest_first_ignores_edits_and_breaks_ties_by_url(self):
        items = [
            dict(url='/articles/a.html', published='2026-01-02', updated='2026-12-01'),
            dict(url='/articles/z.html', published='2026-01-01', updated='2026-12-02'),
            dict(url='/articles/b.html', published='2026-01-02', updated='2026-01-02'),
        ]
        expected = [items[2], items[0], items[1]]
        self.assertEqual(newest_first(items), expected)
        items[1]['updated'] = '2027-01-01'
        self.assertEqual(newest_first(items), expected)

    def test_pagination_boundaries_and_window(self):
        for size in [0, 1, 10, 11, 20, 21, 50, 51, 102]:
            items = list(range(size))
            pages = list(listing_pages(items, 'all'))
            self.assertEqual(len(pages), max(1, (size + 9) // 10))
            self.assertEqual([i for p in pages for i in p['articles']], items)
            for i, page in enumerate(pages):
                self.assertLessEqual(len(page['articles']), 10)
                self.assertEqual(len(page['links']), min(5, len(pages)))
                self.assertIn((i + 1, page['url']), page['links'])
                self.assertEqual(page['prev'], pages[i - 1]['url'] if i else None)
                self.assertEqual(page['next'], pages[i + 1]['url'] if i + 1 < len(pages) else None)

    def test_optional_kst_sort_time(self):
        base = dict(published='2026-01-02', url='/articles/z.html')
        early = dict(base, url='/articles/b.html', published_time='01:00:00')
        late = dict(base, url='/articles/a.html', published_time='23:59:59')
        older = dict(late, published='2026-01-01', url='/articles/y.html')
        for item in [base, early, late]:
            validate_article_times(item, item['url'])
        self.assertEqual(newest_first([base, older, early, late]), [late, early, base, older])
        for invalid in [None, 123, '', '9:30:00', '24:00:00', '12:60:00', '01:01:60', '13:00:00Z']:
            with self.assertRaisesRegex(ValueError, 'invalid published_time'):
                validate_article_times(dict(base, published_time=invalid), 'test.md')

    def test_eight_category_ids_labels_and_navigation_order(self):
        self.assertEqual(list(CATEGORIES.items()), [
            ('match-analysis', '경기 분석'), ('boxing-technique', '복싱 기술'),
            ('exercise-science', '운동과학'), ('boxing-beginners', '복싱 입문'),
            ('combat-culture', '격투기 문화'), ('workout-programs', '운동 실전 연구소'),
            ('weight-management', '다이어트·체중 관리'), ('combat-history', '격투기 역사'),
        ])

    def test_diet_mentions_do_not_override_the_articles_main_questions(self):
        _, legacy, articles = load_articles(self.root)
        actual = {a['url']: a['category'] for a in legacy + articles}
        for slug, category in {
            'hangsin-diet-workout': 'workout-programs',
            'euljiro-diet-workout': 'workout-programs',
            'boxing-diet-beginner': 'boxing-beginners',
            'boxing-calorie-burn': 'exercise-science',
            'boxing-strength-concurrent-training': 'exercise-science',
            'three-day-weekend-workout': 'workout-programs',
        }.items():
            with self.subTest(slug=slug):
                self.assertEqual(actual[f'/articles/{slug}.html'], category)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ['assets', 'css', 'js', 'articles', 'content', 'templates']:
            shutil.copytree(ROOT / name, self.root / name)
        for path in ROOT.glob('*.html'):
            shutil.copy2(path, self.root / path.name)
        for name in ['favicon.ico', 'robots.txt', 'sitemap.xml', 'sitemap-pages.xml']:
            shutil.copy2(ROOT / name, self.root / name)
        self.draft = self.root / 'content/articles/boxing-first-class.md'

    def test_markdown_category_required_and_validated_for_drafts_and_public(self):
        source = self.draft.read_text(encoding='utf-8')
        for draft in [True, False]:
            for value in [None, '', 'unknown', 'Boxing-Technique', [], {}, True, 42]:
                with self.subTest(draft=draft, value=value):
                    _, front, body = source.split('---', 2)
                    meta = yaml.safe_load(front)
                    meta['draft'] = draft
                    if value is None:
                        del meta['category']
                    else:
                        meta['category'] = value
                    self.draft.write_text('---\n' + yaml.safe_dump(meta, allow_unicode=True)
                                          + '---\n' + body, encoding='utf-8')
                    with self.assertRaisesRegex(ValueError, '(missing|invalid) category'):
                        load_articles(self.root)

    def test_legacy_category_required_and_validated(self):
        path = self.root / 'content/legacy-articles.json'
        source = path.read_text(encoding='utf-8')
        for value in [None, 'unknown', [], True]:
            with self.subTest(value=value):
                manifest = json.loads(source)
                if value is None:
                    del manifest['articles'][0]['category']
                else:
                    manifest['articles'][0]['category'] = value
                path.write_text(json.dumps(manifest), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, '(missing|invalid) category'):
                    load_articles(self.root)

    def test_every_category_is_accepted(self):
        source = self.draft.read_text(encoding='utf-8')
        for category, label in CATEGORIES.items():
            with self.subTest(category=category):
                self.draft.write_text(source.replace('category: "boxing-beginners"',
                                                      f'category: "{category}"'), encoding='utf-8')
                _, _, articles = load_articles(self.root)
                article = next(a for a in articles if a['slug'] == 'boxing-first-class')
                self.assertEqual(article['category_label'], label)

    def test_cards_filters_details_and_protected_output(self):
        out = build(self.root)
        manifest, legacy, articles = load_articles(self.root)
        public = [a for a in articles if not a['draft']]
        home = (out / 'index.html').read_text(encoding='utf-8')
        listing = (out / 'articles/index.html').read_text(encoding='utf-8')
        remaining = [p.read_text(encoding='utf-8') for p in out.glob('articles/page/*/index.html')]
        all_pages = listing + ''.join(remaining)
        self.assertEqual(all_pages.count('data-article-card'), len(legacy) + len(public))
        selected = sum(len(group['articles']) for group in home_article_groups(legacy + public))
        for html, count, eager in [(home, selected, 0), *((html, html.count('data-article-card'), 2) for html in [listing, *remaining])]:
            images = re.findall(r'<img src="(/assets/card-images/[^"]+)" width="(\d+)" height="(\d+)" loading="(\w+)"', html)
            self.assertEqual(len(images), count)
            for index, (src, width, height, loading) in enumerate(images):
                self.assertEqual(loading, 'eager' if index < eager else 'lazy')
                with Image.open(out / src.lstrip('/')) as image:
                    image.load()
                    self.assertEqual(image.format, 'WEBP')
                    self.assertEqual(image.size, (int(width), int(height)))
                    self.assertLessEqual(max(image.size), 864)
        self.assertEqual(home.count('class="article-category"'), selected)
        self.assertEqual(re.findall(r'<a[^>]+data-category="([^"]+)"', listing),
                         ['all', *CATEGORIES])
        self.assertNotIn('data-category-filter hidden', listing)
        self.assertIn('aria-current="page"', listing)
        self.assertNotRegex(listing, r'<div[^>]+data-article-card[^>]*\bhidden\b')
        self.assertNotIn('/articles/boxing-first-class.html', listing)
        self.assertFalse((out / 'articles/boxing-first-class.html').exists())
        for article in legacy + public:
            self.assertIn(f'href="{article["url"]}"', all_pages)
            self.assertIn(article['category_label'], all_pages)
        for article in public:
            html = (out / article['url'].lstrip('/')).read_text(encoding='utf-8')
            self.assertIn(f'src="{article["hero_image"]}"', html)
            self.assertIn(f'카테고리 · {article["category_label"]}', html)
            self.assertIn('href="/articles/index.html">전체 글 목록 보기', html)
            for tag in article['tags']:
                self.assertIn(f'<li>{tag}</li>', html)
        for path in manifest['protected']:
            self.assertEqual((self.root / path).read_bytes(), (out / path).read_bytes())
        self.assertEqual((ROOT / 'index.html').read_bytes(), (self.root / 'index.html').read_bytes())

    def test_specific_tags_cross_category_override_manual_related(self):
        source = self.draft.read_text(encoding='utf-8')
        _, front, body = source.split('---', 2)
        base = yaml.safe_load(front)
        fixtures = [
            ('boxing-first-class', ['균형점검', '리듬점검'], 'boxing-beginners',
             ['/articles/stress-relief-boxing.html']),
            ('category-test-strong', ['균형점검', '리듬점검'], 'exercise-science', []),
            ('category-test-weak', ['균형점검'], 'boxing-beginners', []),
        ]
        for slug, tags, category, related in fixtures:
            meta = dict(base, slug=slug, tags=tags, category=category, related=related, draft=False,
                        canonical=f'https://redboxing-gym.github.io/articles/{slug}.html')
            (self.draft.parent / f'{slug}.md').write_text(
                '---\n' + yaml.safe_dump(meta, allow_unicode=True) + '---\n' + body, encoding='utf-8')
        out = build(self.root)
        html = (out / 'articles/boxing-first-class.html').read_text(encoding='utf-8')
        panel = re.search(r'<div class="article-related-panel">(.*?)</div>', html, re.S)[1]
        links = re.findall(r'href="([^"]+)"', panel)
        self.assertEqual(links[:2], ['/articles/category-test-strong.html',
                                     '/articles/category-test-weak.html'])
        self.assertEqual(len(links), 4)
        self.assertEqual(links[-1], '/articles/index.html')


if __name__ == '__main__':
    unittest.main()
