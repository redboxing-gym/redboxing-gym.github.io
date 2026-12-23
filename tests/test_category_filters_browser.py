"""Opt-in Chromium checks against the actual generated static site.

RUN_BROWSER_TESTS=1 requires Playwright and Chromium. QA_OUTPUT_DIR optionally
keeps viewport screenshots outside the repository for human review.
"""
import functools
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build import ROOT, build, load_articles
from categories import CATEGORIES


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@unittest.skipUnless(os.environ.get('RUN_BROWSER_TESTS') == '1',
                     'Set RUN_BROWSER_TESTS=1 for Chromium category checks')
class CategoryFilterBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        for name in ['assets', 'css', 'js', 'articles', 'content', 'templates']:
            shutil.copytree(ROOT / name, cls.root / name)
        for name in ['index.html', 'favicon.ico', 'robots.txt', 'sitemap.xml', 'sitemap-pages.xml',
                     'google23bb310db4f0bb3a.html', 'navera7eccb22797895e11709710faa396cbf.html']:
            shutil.copy2(ROOT / name, cls.root / name)
        out = build(cls.root)
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0),
            functools.partial(QuietHandler, directory=str(out)))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)
        cls.url = f'http://127.0.0.1:{cls.server.server_port}'
        cls.bootstrap = urllib.request.urlopen(
            'https://cdn.jsdelivr.net/npm/bootstrap@5.2.3/dist/css/bootstrap.min.css', timeout=30).read()
        cls.playwright = sync_playwright().start()
        cls.addClassCleanup(cls.playwright.stop)
        cls.browser = cls.playwright.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def page(self, width=1440, javascript=True):
        context = self.browser.new_context(viewport={'width': width, 'height': 1000},
                                           java_script_enabled=javascript)
        self.addCleanup(context.close)
        context.route('https://www.googletagmanager.com/**', lambda route: route.abort())
        context.route('https://cdn.jsdelivr.net/npm/bootstrap@5.2.3/dist/css/bootstrap.min.css',
                      lambda route: route.fulfill(body=self.bootstrap, content_type='text/css'))
        return context.new_page()

    def screenshot(self, page, name):
        directory = os.environ.get('QA_OUTPUT_DIR')
        if directory:
            target = Path(directory)
            target.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(target / f'{name}.png'))

    def test_all_filters_keyboard_selection_and_navigation(self):
        page = self.page()
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(self.url + '/articles/index.html', wait_until='networkidle')
        start_url = page.url
        cards = page.locator('[data-article-card]')
        total = cards.count()
        self.assertGreater(total, 5)
        self.assertEqual(page.locator('[data-article-card]:visible').count(), total)
        buttons = page.locator('[data-category-filter] a')
        self.assertEqual(buttons.count(), len(CATEGORIES) + 1)
        _, legacy, articles = load_articles(self.root)
        for category in CATEGORIES:
            button = page.locator(f'a[data-category="{category}"]')
            button.click()
            self.assertEqual(page.url, self.url + f'/articles/{category}/')
            visible = page.locator('[data-article-card]:visible')
            self.assertEqual(visible.count(), page.locator(
                f'[data-article-card][data-category="{category}"]').count())
            self.assertTrue(all(value == category for value in visible.evaluate_all(
                '(cards) => cards.map(card => card.dataset.category)')))
            self.assertEqual(page.locator('a[aria-current="page"]').count(), 1)
            self.assertEqual(button.get_attribute('aria-current'), 'page')
            count = sum(a['category'] == category and not a.get('draft') for a in legacy + articles)
            self.assertEqual(visible.count(), min(count, 10))
            self.assertIn(str(count) + '개 글', page.get_by_role('status').inner_text())
            self.assertEqual(page.locator('.article-pages').count(), int(count > 10))
            self.assertEqual(page.locator('[data-category-empty]').is_visible(), visible.count() == 0)
        first = page.get_by_role('link', name='전체 보기', exact=True)
        first.focus()
        page.keyboard.press('Enter')
        page.wait_for_url(start_url)
        self.assertEqual(page.locator('[data-article-card]:visible').count(), total)
        first.focus()
        page.keyboard.press('Tab')
        self.assertEqual(page.locator(':focus').get_attribute('data-category'), 'match-analysis')
        page.keyboard.press('Enter')
        page.wait_for_url(self.url + '/articles/match-analysis/')
        page.go_back()
        self.assertEqual(page.url, start_url)
        self.assertEqual(errors, [])

    def test_pagination_navigation_without_javascript(self):
        _, legacy, articles = load_articles(self.root)
        ordered = sorted([a for a in legacy + articles if not a.get('draft')],
                         key=lambda a: (a['published'], a.get('published_time', '00:00:00'), a['url']),
                         reverse=True)
        for width in [360, 390, 1440]:
            page = self.page(width=width, javascript=False)
            page.goto(self.url + '/articles/index.html')
            seen = []
            number = 1
            while True:
                nav = page.locator('.article-pages')
                self.assertEqual(nav.locator('[aria-current]').inner_text(), str(number))
                self.assertEqual(nav.locator('a[aria-label]').count(), 4)
                self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
                seen.extend(page.locator('a.article-card').evaluate_all(
                    '(links) => links.map(link => link.getAttribute("href"))'))
                if not nav.locator('[rel=next]').count():
                    break
                nav.locator('[rel=next]').click()
                number += 1
                self.assertTrue(page.url.endswith(f'/articles/page/{number}/'))
            self.assertEqual(seen, [a['url'] for a in ordered])
            last = page.url
            nav.locator('[rel=prev]').click()
            page.reload()
            self.assertTrue(page.url.endswith(f'/articles/page/{number - 1}/'))
            page.go_back()
            self.assertEqual(page.url, last)
            page.locator('a[data-category="boxing-technique"]').click()
            nav.locator('[aria-label="2페이지"]').click()
            self.assertTrue(page.url.endswith('/articles/boxing-technique/page/2/'))
            nav.locator('[rel=prev]').click()
            self.assertTrue(page.url.endswith('/articles/boxing-technique/'))

    def test_without_javascript_all_links_and_cards_remain_visible(self):
        page = self.page(width=390, javascript=False)
        page.goto(self.url + '/articles/index.html', wait_until='networkidle')
        self.assertTrue(page.locator('[data-category-filter]').is_visible())
        cards = page.locator('[data-article-card]')
        self.assertEqual(page.locator('[data-article-card]:visible').count(), cards.count())
        self.assertEqual(cards.locator('a.article-card[href]').count(), cards.count())
        self.assertGreater(cards.count(), 5)
        self.screenshot(page, 'list-no-javascript-390')
        page.locator('a[data-category="boxing-beginners"]').click()
        page.reload()
        self.assertTrue(page.url.endswith('/articles/boxing-beginners/'))
        self.assertGreater(cards.count(), 0)
        cards.first.locator('a.article-card').click()
        self.assertTrue(page.url.endswith('.html'))

    def test_desktop_mobile_list_home_and_article_layout(self):
        measurements = []
        for width in [360, 390, 1440]:
            page = self.page(width=width)
            for path, name in [('/articles/index.html', 'list'),
                               ('/articles/boxing-breathing-basics.html', 'article'),
                               ('/#articles', 'home')]:
                with self.subTest(width=width, page=name):
                    page.goto(self.url + path, wait_until='networkidle')
                    values = page.evaluate('''() => ({
                        viewport: innerWidth, scroll: document.documentElement.scrollWidth,
                        brokenImages: [...document.images].filter(i => i.complete && !i.naturalWidth).length
                    })''')
                    self.assertLessEqual(values['scroll'], width)
                    self.assertEqual(values['brokenImages'], 0)
                    if name == 'list':
                        self.assertTrue(page.locator('[data-category-filter]').is_visible())
                        self.assertEqual(page.locator('[data-category-filter] a').count(), len(CATEGORIES) + 1)
                        page.get_by_role('link', name='운동과학', exact=True).click()
                    elif name == 'article':
                        self.assertTrue(page.locator('.article-taxonomy .article-category').is_visible())
                        self.assertGreater(page.locator('.article-tags li').count(), 0)
                    else:
                        self.assertEqual(page.locator('#articles .article-category').count(),
                                         page.locator('#articles .article-card').count())
                    measurements.append(dict(page=name, **values))
                    self.screenshot(page, f'{name}-{width}')
        print('CATEGORY_LAYOUT', json.dumps(measurements))

    def test_localized_kickers_and_every_current_tag_fit(self):
        _, legacy, articles = load_articles(self.root)
        expected_tags = {tag for a in articles if not a['draft'] for tag in a['tags']}
        seen_tags = set()
        changed_kickers = ['boxing-breathing-basics', 'boxing-heavy-bag-distance',
                           'hangsin-boxing-gym-guide', 'three-day-weekend-workout']
        # Derive coverage from source data so a future Korean tag never needs
        # adding to a frozen vocabulary or manually maintained sample list.
        public = [a for a in articles if not a['draft']]
        covered = {tag for a in public if a['slug'] in changed_kickers for tag in a['tags']}
        uncovered = expected_tags - covered
        remaining_tags = []
        while uncovered:
            article = max(public, key=lambda a: (len(set(a['tags']) & uncovered), a['slug']))
            remaining_tags.append(article['slug'])
            uncovered -= set(article['tags'])
        for width in [360, 390, 1440]:
            page = self.page(width=width)
            for slug in changed_kickers + (remaining_tags if width == 390 else []):
                with self.subTest(width=width, slug=slug):
                    article = next(a for a in articles if a['slug'] == slug)
                    page.goto(self.url + article['url'], wait_until='networkidle')
                    self.assertEqual(page.locator('.article-kicker').inner_text(), article['kicker'])
                    self.assertEqual(page.locator('.article-tags li').all_text_contents(), article['tags'])
                    seen_tags.update(article['tags'])
                    self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
                    self.assertTrue(page.locator('.article-kicker').evaluate(
                        '(k) => k.scrollWidth <= k.clientWidth'))
                    for tag in page.locator('.article-tags li').all():
                        bounds = tag.bounding_box()
                        self.assertGreaterEqual(bounds['x'], 0)
                        self.assertLessEqual(bounds['x'] + bounds['width'], width)
                    if slug in changed_kickers:
                        self.screenshot(page, f'localized-{slug}-{width}')
            page.goto(self.url + '/articles/index.html', wait_until='networkidle')
            labels = page.locator('.article-card-label').all_text_contents()
            self.assertEqual(len(labels), 10)
            self.assertTrue(all(not any(c.isascii() and c.isalpha() for c in label) for label in labels))
            self.assertEqual(page.locator('[data-category-filter] a').count(), len(CATEGORIES) + 1)
        self.assertEqual(seen_tags, expected_tags)

    def test_weight_category_empty_then_populated_in_existing_ui(self):
        # Exercise the empty state independently of the live article count.
        def fixture_catalog(root):
            manifest, legacy, articles = load_articles(root)
            for article in legacy + articles:
                if article['category'] == 'weight-management' and article.get('slug') != 'weight-category-fixture':
                    article['category'] = 'workout-programs'
                    article['category_label'] = CATEGORIES['workout-programs']
            return manifest, legacy, articles

        with patch('build.load_articles', fixture_catalog):
            build(self.root)
        self.addCleanup(build, self.root)
        for width in [360, 390, 1440]:
            page = self.page(width=width)
            page.goto(self.url + '/articles/index.html', wait_until='networkidle')
            button = page.get_by_role('link', name='다이어트·체중 관리', exact=True)
            button.click()
            self.assertEqual(page.locator('[data-article-card]:visible').count(), 0)
            self.assertTrue(page.locator('[data-category-empty]').is_visible())
            self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
            self.screenshot(page, f'weight-empty-{width}')

        # Only the disposable test fixture changes. No production article is
        # reclassified or published to populate an otherwise empty category.
        draft = self.root / 'content/articles/boxing-first-class.md'
        _, front, body = draft.read_text(encoding='utf-8').split('---', 2)
        meta = yaml.safe_load(front)
        meta.update(slug='weight-category-fixture', category='weight-management', draft=False,
                    title='체중 관리 검증용 원고', tags=['체중 관리'], keywords=['체중 관리'],
                    canonical='https://redboxing-gym.github.io/articles/weight-category-fixture.html')
        target = draft.with_name('weight-category-fixture.md')
        try:
            target.write_text('---\n' + yaml.safe_dump(meta, allow_unicode=True)
                              + '---\n' + body, encoding='utf-8')
            with patch('build.load_articles', fixture_catalog):
                build(self.root)
            for width in [360, 390, 1440]:
                with self.subTest(width=width):
                    page = self.page(width=width)
                    page.goto(self.url + '/articles/index.html', wait_until='networkidle')
                    page.get_by_role('link', name='다이어트·체중 관리', exact=True).click()
                    self.assertEqual(page.locator('[data-article-card]:visible').count(), 1)
                    self.assertFalse(page.locator('[data-category-empty]').is_visible())
                    self.assertEqual(page.locator('[data-article-card]:visible .article-category').inner_text(),
                                     '다이어트·체중 관리')
                    self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
                    self.screenshot(page, f'weight-list-{width}')
                    page.goto(self.url + '/#articles', wait_until='networkidle')
                    page.locator('[data-home-ready="true"]').wait_for()
                    page.get_by_role('tab', name='다이어트·체중 관리', exact=True).click()
                    self.assertEqual(page.locator('#articles .article-card:visible').count(), 1)
                    self.assertEqual(page.locator('#articles .article-card:visible').get_attribute('href'),
                                     '/articles/weight-category-fixture.html')
                    self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
                    self.screenshot(page, f'weight-home-{width}')
                    page.goto(self.url + '/articles/weight-category-fixture.html', wait_until='networkidle')
                    self.assertEqual(page.locator('.article-taxonomy .article-category').inner_text(),
                                     '카테고리 · 다이어트·체중 관리')
                    self.assertEqual(page.locator('.article-related-panel a').count(), 4)
                    self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
                    self.screenshot(page, f'weight-article-{width}')
        finally:
            target.unlink(missing_ok=True)


if __name__ == '__main__':
    unittest.main()
