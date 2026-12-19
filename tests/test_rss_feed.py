import copy
from email.utils import parsedate_to_datetime
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build import BASE, build, load_articles
from rss_feed import FEED_LIMIT, MAX_FEED_BYTES, render_feed, validate_feed
import test_content


def article(number=1, **overrides):
    data = dict(slug=f'post-{number:02}', published='2026-12-01', updated='2026-12-02',
                draft=False, title='복싱 & 운동 <가이드>', lead='도입 & 설명',
                hero_image='/assets/img/test.webp', hero_alt='복서 & 링',
                canonical=f'{BASE}/articles/post-{number:02}.html',
                category_label='복싱 · 초보자',
                body='<h2 id="step">본문</h2><p>전체 내용 &amp; 한글</p>')
    data.update(overrides)
    return data


class FeedUnitTests(unittest.TestCase):
    def test_latest_twenty_exclude_drafts_with_stable_tie_order(self):
        data = [article(n) for n in range(30)]
        data += [article(99, draft=True, published='2099-01-01')]
        data += [article(98, published='2026-11-30', updated='2099-01-01')]
        items = ET.fromstring(render_feed(data, BASE)).findall('channel/item')
        self.assertEqual(len(items), FEED_LIMIT)
        self.assertEqual([i.findtext('link') for i in items],
                         [f'{BASE}/articles/post-{n:02}.html' for n in range(29, 9, -1)])

    def test_optional_time_orders_items_without_changing_rss_dates(self):
        timed = article(1, published_time='19:18:00')
        items = ET.fromstring(render_feed([article(2), timed], BASE)).findall('channel/item')
        self.assertEqual(items[0].findtext('link'), timed['canonical'])
        self.assertEqual(items[0].findtext('pubDate'), items[1].findtext('pubDate'))

    def test_dates_guids_and_determinism_survive_content_update(self):
        data = [article()]
        first = render_feed(data, BASE)
        self.assertEqual(first, render_feed(list(reversed(data)), BASE))
        before = ET.fromstring(first).find('channel/item')
        self.assertEqual(before.findtext('title'), data[0]['title'])
        self.assertEqual(before.findtext('guid'), data[0]['canonical'])
        self.assertEqual(before.find('guid').get('isPermaLink'), 'true')
        self.assertEqual(parsedate_to_datetime(before.findtext('pubDate')).isoformat(),
                         '2026-12-01T00:00:00+09:00')
        changed = copy.deepcopy(data)
        changed[0].update(updated='2026-12-07', body='<p>수정한 본문</p>')
        after = ET.fromstring(render_feed(changed, BASE))
        for field in ['guid', 'pubDate']:
            self.assertEqual(before.findtext(field), after.findtext('channel/item/' + field))
        self.assertNotEqual(ET.fromstring(first).findtext('channel/lastBuildDate'),
                            after.findtext('channel/lastBuildDate'))

    def test_full_body_entities_relative_urls_and_video_fallback(self):
        body = ('<h2 id="step">설명</h2><p>첫 문단 &amp; 다음 문단</p>'
                '<p><a href="../articles/other.html?q=1&amp;x=2#step">다른 글</a>'
                '<a href="#step">목차</a><img src="../assets/img/comic.webp" alt="네 컷"></p>'
                '<pre><code>&lt;example&gt; &amp; content</code></pre>'
                '<div><iframe src="https://www.youtube-nocookie.com/embed/abcdefghijk" '
                'title="영상"></iframe></div><p>본문 마지막</p>')
        description = ET.fromstring(render_feed([article(body=body)], BASE)).findtext('channel/item/description')
        self.assertIn('본문 마지막', description)
        self.assertIn('도입 &amp; 설명', description)
        self.assertIn(BASE + '/assets/img/comic.webp', description)
        self.assertIn(BASE + '/assets/img/test.webp', description)
        self.assertIn(BASE + '/articles/other.html?q=1&amp;x=2#step', description)
        self.assertIn(BASE + '/articles/post-01.html#step', description)
        self.assertIn('&lt;example&gt; &amp; content', description)
        self.assertIn('https://www.youtube.com/watch?v=abcdefghijk', description)
        self.assertNotIn('<iframe', description)

    def test_empty_feed_and_size_limit(self):
        root = ET.fromstring(render_feed([], BASE))
        self.assertEqual(root.get('version'), '2.0')
        self.assertEqual(root.findall('channel/item'), [])
        self.assertIsNone(root.find('channel/lastBuildDate'))
        with self.assertRaisesRegex(ValueError, '10 MB'):
            render_feed([article(body='x' * MAX_FEED_BYTES)], BASE)


class FeedBuildTests(unittest.TestCase):
    setUp = test_content.ContentTests.setUp
    tearDown = test_content.ContentTests.tearDown

    def test_build_feed_discovery_and_tamper_detection(self):
        out = build(self.root)
        _, _, articles = load_articles(self.root)
        feed = out / 'rss.xml'
        items = ET.parse(feed).findall('channel/item')
        self.assertEqual(len(items), min(20, sum(not a['draft'] for a in articles)))
        self.assertNotIn('boxing-first-class.html', feed.read_text(encoding='utf-8'))
        for page in ['index.html', 'articles/index.html',
                     next(a['url'].lstrip('/') for a in articles if not a['draft'])]:
            html = (out / page).read_text(encoding='utf-8')
            self.assertIn('type="application/rss+xml"', html)
            self.assertIn('href="' + BASE + '/rss.xml"', html)
        for page in ['index.html', 'articles/index.html']:
            self.assertIn('href="/rss.xml"', (out / page).read_text(encoding='utf-8'))
        original = feed.read_bytes()
        feed.write_bytes(original.replace(b'<guid ', b'<wrong-guid ', 1)
                         .replace(b'</guid>', b'</wrong-guid>', 1))
        with self.assertRaisesRegex(ValueError, 'RSS feed content mismatch'):
            validate_feed(out, articles, BASE)
        feed.unlink()
        with self.assertRaisesRegex(ValueError, 'RSS feed missing'):
            validate_feed(out, articles, BASE)


if __name__ == '__main__':
    unittest.main()
