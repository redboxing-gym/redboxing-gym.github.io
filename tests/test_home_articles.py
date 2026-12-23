"""Homepage sampling and the complete-list SEO contract."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build import ROOT, build, home_article_groups, load_articles
from categories import CATEGORIES
import test_categories
from validate import validate


class HomeSelectionTests(unittest.TestCase):
    def test_latest_four_in_definition_order_with_drafts_excluded(self):
        catalog = [dict(url=f'/articles/tech-{i}.html', category='boxing-technique',
                        published=f'2026-10-{i:02}', draft=False) for i in range(1, 8)]
        catalog += [dict(url='/articles/newest-draft.html', category='combat-history',
                         published='2026-11-01', draft=True),
                    dict(url='/articles/match.html', category='match-analysis',
                         published='2026-01-01', draft=False)]
        groups = home_article_groups(list(reversed(catalog)))
        self.assertEqual([g['id'] for g in groups], ['match-analysis', 'boxing-technique'])
        self.assertEqual([a['url'] for a in groups[1]['articles']],
                         [f'/articles/tech-{i}.html' for i in [7, 6, 5, 4]])
        self.assertEqual(len(groups[0]['articles']), 1)
        self.assertEqual(groups[0]['label'], CATEGORIES['match-analysis'])
        catalog.append(dict(url='/articles/history.html', category='combat-history',
                            published='2026-11-02'))
        self.assertEqual(home_article_groups(catalog)[-1]['id'], 'combat-history')
        self.assertEqual(home_article_groups([]), [])

    def test_ties_are_deterministic_and_modified_date_does_not_reorder(self):
        items = [dict(url=f'/articles/{slug}.html', category='boxing-beginners',
                      published='2026-10-10', updated=updated)
                 for slug, updated in [('a', '2026-11-06'), ('z', '2026-10-10')]]
        self.assertEqual(home_article_groups(items), home_article_groups(items[::-1]))
        self.assertEqual(home_article_groups(items)[0]['articles'][0]['url'], '/articles/z.html')

    def test_new_weight_group_is_omitted_when_empty_and_bounded_when_populated(self):
        draft = dict(url='/articles/weight-draft.html', category='weight-management',
                     published='2026-11-11', draft=True)
        self.assertEqual(home_article_groups([draft]), [])
        public = [dict(url=f'/articles/weight-{i}.html', category='weight-management',
                       published=f'2026-11-0{i}') for i in range(1, 7)]
        groups = home_article_groups([draft, *public])
        self.assertEqual([(g['id'], g['label']) for g in groups],
                         [('weight-management', '다이어트·체중 관리')])
        self.assertEqual([a['url'] for a in groups[0]['articles']],
                         [f'/articles/weight-{i}.html' for i in [6, 5, 4, 3]])


class HomeBuildTests(unittest.TestCase):
    # Share fixture setup without inheriting/rerunning the category test methods.
    setUp = test_categories.CategoryTests.setUp

    def test_guide_navigation_and_distinct_catalog_cta(self):
        out = build(self.root)
        home = (out / 'index.html').read_text(encoding='utf-8')
        menu = home.split('<ul class="sidebar-nav">', 1)[1].split('</ul>', 1)[0]
        links = re.findall(r'<a class="js-scroll-trigger" href="([^"]+)">([^<]+)</a>', menu)
        self.assertEqual(links[3:6], [('#facility', '시설'), ('/#articles', '복싱 가이드'),
                                     ('#price', '이용안내')])
        self.assertEqual(links[6:9], [('/branches/hangsin/', '행신점 둘러보기'),
                                      ('/branches/euljiro/', '을지로점 둘러보기'), ('#contact', '오시는 길')])
        for key, phone in [('hangsin', '031-972-8899'), ('euljiro', '02-2274-6474')]:
            card = home.split(f'id="{key}"', 1)[1].split('</article>', 1)[0]
            self.assertIn(f'class="btn branch-detail" href="/branches/{key}/"', card)
            self.assertLess(card.index(f'/branches/{key}/'), card.index('tel:' + phone))
        self.assertIn('href="/articles/index.html">전체 아티클 보기', home)
        for path in ['articles/index.html', 'articles/boxing-breathing-basics.html']:
            html = (out / path).read_text(encoding='utf-8')
            nav = html.split('<nav class="article-nav"', 1)[1].split('</nav>', 1)[0]
            self.assertIn('href="/#articles">복싱 가이드', nav)

    def test_only_article_section_changes_and_samples_are_bounded(self):
        out = build(self.root)
        home = (out / 'index.html').read_text(encoding='utf-8')
        source = (ROOT / 'index.html').read_text(encoding='utf-8')
        start, end = '        <!-- Articles-->', '        <!-- Branch / CTA-->'
        self.assertEqual(source.split(start)[0], home.split(start)[0])
        self.assertEqual(source.split(end)[1], home.split(end)[1])
        manifest, legacy, articles = load_articles(self.root)
        groups = home_article_groups(legacy + articles)
        self.assertEqual(home.count('data-home-panel'), len(groups))
        self.assertEqual(home.count('data-home-panel hidden'), len(groups) - 1)
        self.assertEqual(home.count('data-article-card'), sum(len(g['articles']) for g in groups))
        self.assertLessEqual(home.count('data-article-card'), 4 * len(CATEGORIES))
        self.assertIn('href="/articles/index.html">전체 아티클 보기', home)
        self.assertIn('/js/home-articles.js', home)
        self.assertNotIn('/articles/boxing-first-class.html', home)
        self.assertEqual([a['published'] for a in legacy],
                         ['2026-05-28', '2026-05-28', '2026-05-28', '2026-06-15', '2026-05-28'])
        for group in groups:
            panel = home.split(f'id="home-panel-{group["id"]}"', 1)[1].split('</div>\n            </div>', 1)[0]
            urls = re.findall(r'<a class="article-card" href="([^"]+)"', panel)
            self.assertEqual(urls, [a['url'] for a in group['articles']])
        # Unsampled articles still have a mandatory discoverable complete-list link.
        selected = {a['url'] for g in groups for a in g['articles']}
        unsampled = next(a for a in articles if not a['draft'] and a['url'] not in selected)
        listing = next(p for p in [out / 'articles/index.html', *out.glob('articles/page/*/index.html')]
                       if unsampled['url'] in p.read_text(encoding='utf-8'))
        listing.write_text(listing.read_text(encoding='utf-8').replace(
            f'href="{unsampled["url"]}"', 'href="/articles/index.html"'), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'missing listing link'):
            validate(self.root, out, manifest, articles)

    def test_missing_home_sample_is_rejected(self):
        out = build(self.root)
        manifest, legacy, articles = load_articles(self.root)
        sample = home_article_groups(legacy + articles)[0]['articles'][0]
        home = out / 'index.html'
        home.write_text(home.read_text(encoding='utf-8').replace(
            f'href="{sample["url"]}"', 'href="/articles/index.html"'), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'Homepage category selection mismatch'):
            validate(self.root, out, manifest, articles)


if __name__ == '__main__':
    unittest.main()
