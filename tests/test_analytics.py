"""Run after build.py with RUN_ANALYTICS_BROWSER=1 for offline Chromium checks."""
import json
import os
import re
import unittest
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist'
EVENTS = set('contact_click phone_click kakao_click map_click social_click branch_click '
             'article_click category_click related_article_click article_scroll article_read_complete '
             'article_cta_click detail_click section_click rss_click article_list_click home_click'.split())


class ImportTests(unittest.TestCase):
    def test_container(self):
        data = json.loads((ROOT / 'docs/gtm-redboxing.json').read_bytes())
        self.assertEqual(data['exportFormatVersion'], 2)
        cv = data['containerVersion']
        self.assertEqual(cv['container']['publicId'], 'GTM-K9GNFZK6')
        tag, = cv['tag']
        trigger, = cv['trigger']
        self.assertEqual(tag['type'], 'gaawe')
        self.assertEqual(tag['firingTriggerId'], [trigger['triggerId']])
        self.assertEqual(trigger['type'], 'CUSTOM_EVENT')
        condition, = trigger['customEventFilter']
        self.assertEqual(condition['type'], 'MATCH_REGEX')
        self.assertEqual(condition['parameter'][0]['value'], '{{_event}}')
        pattern = condition['parameter'][1]['value']
        self.assertEqual(set(pattern[2:-2].split('|')), EVENTS)
        self.assertTrue(all(re.match(pattern, e) for e in EVENTS))
        self.assertFalse(any(re.match(pattern, e) for e in ['click', 'gtm.js', 'xphone_click', 'phone_click_x']))
        params = {p['key']: p for p in tag['parameter']}
        self.assertEqual(params['measurementIdOverride']['value'], 'G-TTYZSXEX6V')
        self.assertEqual(params['eventName']['value'], '{{Event}}')
        self.assertEqual(cv['builtInVariable'][0]['type'], 'EVENT')
        variables = {v['name']: v['parameter'][1]['value'] for v in cv['variable']}
        self.assertEqual(len(variables), len(cv['variable']))
        mapped = set()
        for row in params['eventSettingsTable']['list']:
            key, value = row['map']
            self.assertEqual((key['key'], value['key']), ('parameter', 'parameterValue'))
            self.assertEqual(variables[value['value'][2:-2]], key['value'])
            mapped.add(key['value'])
        self.assertEqual(mapped, set('branch page_type page_path button_location button_text '
                                    'destination_type destination_path article_slug article_title '
                                    'article_category target_category scroll_percent active_seconds detail_id'.split()))
        guide = (ROOT / 'docs/analytics.md').read_text('utf8')
        self.assertEqual(set(re.findall(r'^\|([a-z_]+)\|', guide, re.M)), EVENTS)
        for key in mapped:
            self.assertIn(key, guide)
        self.assertEqual(set(variables.values()) - mapped, {'rb_location', 'rb_referrer', 'rb_category'})


@unittest.skipUnless(os.getenv('RUN_ANALYTICS_BROWSER') == '1', 'Opt-in offline Chromium')
class AnalyticsBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def visit(self, path, width=1440):
        ctx = self.browser.new_context(viewport={'width': width, 'height': 800}, has_touch=width < 600)
        self.addCleanup(ctx.close)
        blocked = []

        def route(r):
            url = urlsplit(r.request.url)
            if url.netloc != 'local.test':
                blocked.append(url.netloc)
                return r.abort()
            file = OUT / url.path.lstrip('/')
            if file.is_dir():
                file /= 'index.html'
            if file.is_file() and file.resolve().is_relative_to(OUT):
                return r.fulfill(path=file)
            return r.abort()

        ctx.route('**/*', route)
        page = ctx.new_page()
        page.clock.install()
        page.add_init_script("localStorage.setItem('rb-consent', '4-separate:yes:' + (Date.now()+86400000))")
        page.goto('https://local.test' + path, referer='https://blog.naver.com/secret?email=test')
        self.assertEqual(blocked.count('www.googletagmanager.com'), 1)
        page.evaluate("""window.addEventListener('click', e => {
            if (e.target.closest('a')) e.preventDefault();
        })""")
        return page

    def test_install(self):
        count = 0
        for file in OUT.rglob('*.html'):
            html = file.read_text('utf8')
            if file.relative_to(OUT).as_posix() == 'review/hangsin/index.html':
                for ref in ('/js/consent.js', '/js/analytics.js', 'googletagmanager.com'):
                    self.assertNotIn(ref, html)
                continue
            if file.name.startswith(('google23', 'navera7')):
                self.assertNotIn('GTM-', html)
                continue
            count += 1
            self.assertEqual(html.count('/js/consent.js'), 1, file)
            self.assertEqual(html.count('/js/analytics.js'), 1, file)
            self.assertNotIn('googletagmanager.com', html)
            self.assertEqual(html.count('id="rb-settings"'), 1, file)
            self.assertIn('href="/privacy/"', html)
            self.assertNotIn('gtag/js', html)
        self.assertGreater(count, 100)
        self.assertFalse((OUT / 'docs').exists())

    def click(self, page, selector, event, location, branch='common'):
        before = page.evaluate('dataLayer.length')
        page.locator(selector).first.evaluate('el => (el.querySelector("i,span") || el).click()')
        rows = page.evaluate('n => dataLayer.slice(n).filter(x => x.event?.endsWith("_click"))', before)
        self.assertEqual(len(rows), 1, selector)
        row = rows[0]
        self.assertIn(event, EVENTS)
        self.assertEqual((row['event'], row['button_location'], row['branch']), (event, location, branch))
        self.assertNotRegex(json.dumps(row), r'open\.kakao|031-|02-2274|secret|@|tel:|\?\w+=')
        return row

    def test_all_public_links(self):
        p = self.visit('/')
        for file in OUT.rglob('*.html'):
            if file.relative_to(OUT).as_posix() == 'review/hangsin/index.html':
                continue
            if file.name.startswith(('google23', 'navera7')):
                continue
            p.goto('https://local.test/' + file.relative_to(OUT).as_posix())
            self.assertTrue(p.evaluate('window.rbAnalyticsInstalled'), file)
            unknown = p.evaluate("""() => {
                window.addEventListener('click', e => e.preventDefault());
                const missing = [];
                for (const a of document.querySelectorAll('a[href]')) {
                    const n = dataLayer.length;
                    a.click();
                    const events = dataLayer.slice(n).filter(x => x.event?.endsWith('_click'));
                    if (events.length > 1) throw Error('duplicate click');
                    const u = new URL(a.href);
                    const tracked = ['local.test', 'open.kakao.com', 'www.instagram.com',
                                     'map.naver.com'].includes(u.hostname) || u.protocol === 'tel:';
                    if (location.pathname === '/privacy/index.html') {
                        if (events.length) throw Error('privacy request tracked as gym inquiry');
                        continue;
                    }
                    if (tracked && !u.pathname.startsWith('/privacy/') && !events.length && !a.matches('.menu-toggle,.scroll-to-top')
                        && u.hash !== '#page-top' && !u.pathname.startsWith('/assets/')) {
                        missing.push(a.className || u.protocol);
                    }
                    for (const row of events) {
                        if (/open.kakao|031-972|02-2274|tel:|@/.test(JSON.stringify(row))) {
                            throw Error('unexpected contact details');
                        }
                    }
                }
                return missing;
            }""")
            self.assertEqual(unknown, [], file)

    def test_contact_roles_survive_relabeling(self):
        p = self.visit('/')
        for selector, event, label, location in [
            ('[data-contact="trial"]', 'contact_click', '체험 문의', 'hero'),
            ('[data-contact="now"]', 'contact_click', '지금 문의하기', 'body'),
            ('#sidebar-wrapper a[href="#price"]', 'section_click', '이용안내', 'header'),
            ('#sidebar-wrapper a[href="#contact"]', 'section_click', '오시는 길', 'header'),
        ]:
            p.locator(selector).evaluate("a => a.textContent = 'secret@example.org'")
            row = self.click(p, selector, event, location)
            self.assertEqual(row['button_text'], label)
            self.assertEqual(row['destination_type'], event.removesuffix('_click'))

    def test_article_cta_channels(self):
        for slug in ['boxing-calorie-burn', 'hangsin-boxing-gym-guide']:
            p = self.visit('/articles/' + slug + '.html')
            self.click(p, 'header a[href$="#price"]', 'contact_click', 'header')
            self.click(p, 'header a[href$="#contact"]', 'section_click', 'header')
            for panel, location in [('.article-bottom-cta', 'article_cta'),
                                    ('.article-cta-panel', 'article_sidebar')]:
                for href, kind, branch in [
                    ('https://www.instagram.com/redboxing_ilsan/', 'social', 'hangsin'),
                    ('https://map.naver.com/p/entry/place/1615408718', 'map', 'euljiro'),
                    ('/branches/hangsin/', 'branch', 'hangsin'),
                    ('/#contact', 'section', 'common'),
                    ('tel:031-972-8899', 'phone', 'hangsin'),
                    ('https://open.kakao.com/o/s1u2GCbi', 'kakao', 'euljiro'),
                ]:
                    p.locator(panel).evaluate("""(el, href) => {
                        const a = document.createElement('a');
                        a.href = href;
                        el.prepend(a);
                    }""", href)
                    event = 'article_cta_click' if kind in ('phone', 'kakao') else kind + '_click'
                    row = self.click(p, panel + ' a', event, location, branch)
                    self.assertEqual(row['destination_type'], kind)

    def test_search_referrer_and_campaign(self):
        p = self.visit('/')
        p.goto('https://local.test/?utm_source=kakao&utm_medium=messenger&utm_content=group',
               referer='https://search.naver.com/search.naver?query=secret')
        self.assertEqual(p.evaluate('dataLayer[0].rb_referrer'), 'https://search.naver.com/')
        self.assertEqual(p.evaluate('dataLayer[0].rb_location'),
                         'https://local.test/?utm_source=kakao&utm_medium=messenger&utm_content=group')
        self.assertNotIn('secret', p.evaluate('JSON.stringify(dataLayer)'))

    def test_landing(self):
        p = self.visit('/?utm_source=blog&utm_medium=social&utm_campaign=hangsin_weekend'
                       '&utm_content=a010-1234-5678&email=secret%40example.org#price')
        self.assertIn('email=secret', p.url)
        self.assertEqual(p.evaluate('dataLayer[0].rb_location'),
                         'https://local.test/?utm_source=blog&utm_medium=social&utm_campaign=hangsin_weekend')
        self.assertEqual(p.evaluate('dataLayer[0].rb_referrer'), 'https://blog.naver.com/')
        self.click(p, '.masthead a', 'contact_click', 'hero')
        self.click(p, '[data-home-next]', 'category_click', 'home_articles')
        self.click(p, '[data-home-panel]:not([hidden]) a', 'article_click', 'home_articles')
        for i, branch in enumerate(['hangsin', 'euljiro']):
            for prefix, kind in [('tel:', 'phone'), ('https://open.', 'kakao'),
                                 ('https://map.', 'map'), ('https://www.instagram', 'social'),
                                 ('/branches/', 'branch')]:
                selector = '#price a[href^="' + prefix + '"]'
                p.locator(selector).nth(i).evaluate("a => a.id = 'probe'")
                row = self.click(p, '#probe', kind + '_click', 'price', branch)
                self.assertIsNone(row['article_slug'])
                p.locator('#probe').evaluate("a => a.removeAttribute('id')")
        self.click(p, '#contact a', 'map_click', 'directions', 'hangsin')
        self.click(p, 'footer a', 'social_click', 'footer', 'hangsin')
        self.click(p, '[data-modal-target]', 'detail_click', 'body')
        p.evaluate("() => { dataLayer.push = () => {throw Error('blocked')}; }")
        p.locator('.menu-toggle').evaluate('a => a.click()')
        self.assertTrue(p.locator('#sidebar-wrapper').evaluate("e => e.classList.contains('active')"))

    def test_pages(self):
        for branch in ['hangsin', 'euljiro']:
            p = self.visit('/branches/' + branch + '/')
            self.click(p, '.hero a', 'kakao_click', 'hero', branch)
            self.click(p, 'footer a', 'phone_click', 'footer', branch)
            self.click(p, '#visit a.more', 'map_click', 'directions', branch)
        p = self.visit('/articles/index.html')
        self.click(p, 'a[data-category]', 'category_click', 'body')
        self.click(p, '.article-pages a', 'article_list_click', 'pagination')
        self.click(p, '.article-card', 'article_click', 'body')
        for slug in ['boxing-calorie-burn', 'hangsin-boxing-gym-guide']:
            p = self.visit('/articles/' + slug + '.html', 390)
            row = self.click(p, '.article-related-panel a', 'related_article_click', 'related_articles')
            self.assertEqual(row['article_slug'], slug)
            self.click(p, '.article-bottom-cta .branch-link', 'branch_click', 'article_cta', 'hangsin')
            self.click(p, '.article-bottom-cta .btn-dark', 'article_cta_click', 'article_cta', 'euljiro')
            self.click(p, '.article-cta-panel a[href^="tel:031"]', 'article_cta_click', 'article_sidebar', 'hangsin')
            p.evaluate("""() => {
                const a = document.querySelector('.mobile-cta-bar a[href^="tel:02"]').cloneNode(true);
                a.textContent = 'secret@example.org';
                document.querySelector('.mobile-cta-bar').prepend(a);
            }""")
            self.click(p, '.mobile-cta-bar a', 'phone_click', 'floating', 'euljiro')

    def test_touch_navigation(self):
        p = self.visit('/?utm_source=kakao&utm_medium=messenger', 390)
        p.locator('.mobile-cta-bar a[href^="tel:02"]').tap(timeout=3000)
        self.assertEqual(p.evaluate("dataLayer.at(-1).branch"), 'euljiro')
        self.assertEqual(p.evaluate("dataLayer.at(-1).event"), 'phone_click')
        self.assertEqual(p.evaluate("dataLayer.filter(x=>x.event==='phone_click').length"), 1)
        self.assertNotIn('utm_', p.locator('.branch-detail').first.get_attribute('href'))
        p = self.visit('/articles/boxing-technique/', 390)
        row = self.click(p, 'a[data-category="match-analysis"]', 'category_click', 'body')
        self.assertEqual(row['page_type'], 'category')
        self.assertEqual(row['target_category'], 'match-analysis')
        self.assertEqual(row['article_category'], 'boxing-technique')

    def test_reading(self):
        p = self.visit('/articles/boxing-calorie-burn.html')
        p.evaluate("""() => {
            document.documentElement.style.scrollBehavior = 'auto';
            document.querySelector('.article-bottom-cta').scrollIntoView({block:'end'});
        }""")
        p.clock.run_for(2000)
        self.assertEqual(p.evaluate("dataLayer.filter(x=>x.event==='article_scroll').map(x=>x.scroll_percent)"),
                         [25, 50, 75, 90])
        done = "dataLayer.filter(x=>x.event==='article_read_complete').length"
        self.assertEqual(p.evaluate(done), 0)
        p.evaluate("Object.defineProperty(document,'hidden',{value:true,configurable:true})")
        p.clock.run_for(20000)
        p.clock.fast_forward(600000)
        self.assertEqual(p.evaluate(done), 0)
        p.evaluate("delete document.hidden")
        for _ in range(12):
            p.evaluate("window.dispatchEvent(new Event('keydown'))")
            p.clock.run_for(20000)
        self.assertEqual(p.evaluate(done), 1)
        self.assertEqual(p.evaluate("dataLayer.filter(x=>x.event==='article_scroll').length"), 4)
