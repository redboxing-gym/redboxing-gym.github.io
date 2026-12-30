"""Run after build with RUN_ANALYTICS_BROWSER=1. Never contact Google."""
import os
import unittest
from pathlib import Path
from urllib.parse import urlsplit

OUT = Path(__file__).resolve().parents[1] / 'dist'
BASE = 'https://local.test'
GTM = 'https://www.googletagmanager.com/gtm.js?id=GTM-K9GNFZK6'


class PolicyTests(unittest.TestCase):
    def test_public_notice(self):
        text = (OUT.parent / 'templates/privacy.html').read_text('utf8')
        for field in ['황창현', '황석근', '2026년 12월 24일', 'GitHub Pages', '불러오지 않습니다']:
            self.assertIn(field, text)
        for field in ['검토', '초안']:
            self.assertNotIn(field, text)

        current, heading, details = text.partition('<h3 id="collection">')
        self.assertTrue(heading)
        self.assertIn('Google Tag Manager와 Google Analytics 4를 불러오지 않습니다', current)
        self.assertIn('두 항목에 모두 동의하고 ‘선택 동의’를 누르기 전에는', current)
        self.assertIn('분석용 쿠키를 만들거나 방문 기록을 Google Analytics에 보내지 않습니다', current)
        for field in ['14개월', '동의한 경우']:
            self.assertNotIn(field, current)
        collection, heading, transfer = details.partition('<h3 id="transfer">')
        self.assertTrue(heading)
        self.assertIn('방문 분석과 국외 이전에 각각 동의한 경우에만', collection)
        self.assertIn('이벤트 데이터는 2개월, 사용자 데이터는 14개월', collection)
        self.assertNotIn('현재 방문 분석을 위한 국외 이전은 이루어지지 않습니다', text)

        for field in ['Google LLC 법무팀', '1600 Amphitheatre Parkway', '이전 가능 국가',
                      '동적으로 결정됩니다', 'Accenture Japan Ltd.(일본)', 'Google LLC에 전송', '암호화된 통신(HTTPS)',
                      '거부·철회', '홈페이지 이용에 불이익은 없습니다']:
            self.assertIn(field, transfer)

        script = (OUT.parent / 'js/consent.js').read_text('utf8')
        self.assertIn("const mode = 'OPT_IN';", script)
        self.assertIn("const transfer = 'separate';", script)

    def test_policy_and_admin_settings(self):
        root = OUT.parent
        for name in ['docs/privacy-future-draft.html', 'docs/privacy-operations.md']:
            text = (root / name).read_text('utf8')
            for field in ['황창현', '황석근', 'loveyou4781@gmail.com', '031-972-8899',
                          '2개월', '14개월', '180일', '2년', '14일', '집계 보고서']:
                self.assertIn(field, text, name)
            self.assertNotIn('시행일 미정', text)


@unittest.skipUnless(os.getenv('RUN_ANALYTICS_BROWSER') == '1', 'Opt-in consent checks')
class ConsentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def visit(self, width=390, init='', js=True, mode='OPT_IN', reviewed=False, transfer='separate'):
        ctx = self.browser.new_context(viewport={'width': width, 'height': 844},
                                       java_script_enabled=js)
        self.addCleanup(ctx.close)
        self.requests = []

        def route(r):
            url = urlsplit(r.request.url)
            if url.netloc != 'local.test':
                if 'googletagmanager' in url.netloc or 'google-analytics' in url.netloc:
                    self.requests.append(r.request.url)
                if r.request.url == GTM:
                    return r.fulfill(content_type='application/javascript', body="""
                        document.cookie = '_ga=mock; Path=/';
                        document.cookie = '_ga_TTYZSXEX6V=mock; Path=/';
                        fetch('https://www.google-analytics.com/g/collect').catch(()=>{});
                    """)
                return r.abort()
            file = OUT / url.path.lstrip('/')
            if file.is_dir():
                file /= 'index.html'
            if not file.is_file() or not file.resolve().is_relative_to(OUT):
                return r.abort()
            if file.name == 'consent.js':
                script = file.read_text('utf8').replace("'OPT_IN';", repr(mode) + ';', 1)
                script = script.replace("transfer = 'separate'", 'transfer = ' + repr(transfer))
                if reviewed:
                    script = script.replace('optOutReviewed = false', 'optOutReviewed = true')
                return r.fulfill(body=script, content_type='application/javascript')
            return r.fulfill(path=file)

        ctx.route('**/*', route)
        p = ctx.new_page()
        p.set_default_timeout(5000)
        if init:
            p.add_init_script(init)
        p.goto(BASE + '/')
        return p

    def test_reject_and_revisit(self):
        for width in (360, 390, 1440):
            p = self.visit(width)
            self.assertFalse(self.requests)
            self.assertFalse(p.context.cookies())
            box = p.locator('#rb-panel').bounding_box()
            self.assertLess(box['y'] + box['height'], p.locator('.mobile-cta-bar').bounding_box()['y'])
            p.locator('[data-choice=no]').focus()
            p.keyboard.press('Enter')
            p.reload()
            self.assertTrue(p.locator('#rb-panel').is_hidden())
            p.goto(BASE + '/privacy/')
            p.locator('#rb-settings').click()
            self.assertEqual(p.locator('#rb-status').inner_text(), '거부됨')
            self.assertFalse(self.requests)
            self.assertFalse(p.context.cookies())

    def test_grant_and_withdraw(self):
        p = self.visit()
        p.goto(BASE + '/articles/boxing-calorie-burn.html')
        p.evaluate("""() => {
            document.querySelector('.article-bottom-cta').scrollIntoView({behavior:'instant'});
            window.addEventListener('click', e => { if (e.target.closest('a')) e.preventDefault(); });
            document.querySelector('.mobile-cta-bar a[href^=tel]').click();
        }""")
        self.assertFalse(p.evaluate('!!window.dataLayer'))
        self.assertFalse(self.requests)
        p.locator('#rb-collection').check()
        p.locator('#rb-transfer').check()
        self.assertFalse(self.requests)
        p.locator('[data-choice=yes]').click()
        p.wait_for_function("document.cookie.includes('_ga=')")
        self.assertEqual(self.requests.count(GTM), 1)
        self.assertEqual(p.evaluate('dataLayer.slice(1,3).map(x=>[x[1],x[2].analytics_storage,x[2].ad_storage,x[2].ad_user_data,x[2].ad_personalization])'),
                         [['default', 'denied', 'denied', 'denied', 'denied'],
                          ['update', 'granted', 'denied', 'denied', 'denied']])
        self.assertFalse(p.evaluate("dataLayer.some(x=>x.event?.endsWith('_click') || x.event==='article_scroll')"))
        p.evaluate("document.querySelector('.mobile-cta-bar a[href^=tel]').click()")
        self.assertEqual(p.evaluate('dataLayer.at(-1).event'), 'phone_click')
        p.goto(BASE + '/branches/hangsin/')
        self.assertEqual(self.requests.count(GTM), 2)
        p.locator('#rb-settings').click()
        self.assertEqual(p.locator('#rb-status').inner_text(), '허용됨')
        with p.expect_navigation():
            p.locator('[data-choice=no]').click()
        self.assertEqual(self.requests.count(GTM), 2)
        before = list(self.requests)
        p.reload()
        p.goto(BASE + '/articles/index.html')
        self.assertFalse(p.context.cookies())
        self.assertFalse(p.evaluate('!!window.dataLayer'))
        self.assertEqual(before, self.requests)

    def test_disabled_storage_no_script_and_expiry(self):
        for init in ["Object.defineProperty(window,'localStorage',{get(){throw Error()}})",
                     "localStorage.setItem('rb-consent','4-separate:yes:100')",
                     "localStorage.setItem('rb-consent','0:yes:'+(Date.now()+100000))"]:
            p = self.visit(init=init)
            self.assertTrue(p.locator('#rb-panel').is_visible())
            self.assertFalse(self.requests)
        p = self.visit(js=False)
        self.assertTrue(p.locator('.rb-links a').is_visible())
        self.assertFalse(self.requests)

    def test_pending_block(self):
        p = self.visit(transfer='pending')
        p.locator('#rb-settings').click()
        self.assertTrue(p.locator('[data-choice=yes]').is_hidden())
        p.keyboard.press('Escape')
        self.assertTrue(p.locator('#rb-panel').is_hidden())
        self.assertFalse(p.evaluate('!!window.dataLayer || !!localStorage.getItem("rb-consent")'))
        self.assertFalse(self.requests)
        self.assertFalse(p.context.cookies())

    def test_transfer_gate(self):
        p = self.visit(transfer='pending', init="localStorage.setItem('rb-consent','2-documented:yes:'+(Date.now()+86400000))")
        p.locator('#rb-settings').click()
        self.assertTrue(p.locator('[data-choice=yes]').is_disabled())
        self.assertFalse(self.requests)
        p = self.visit(transfer='separate')
        collection = p.locator('#rb-collection')
        box = p.locator('#rb-transfer')
        allow = p.locator('[data-choice=yes]')
        self.assertEqual(p.locator('.rb-consent-row a').evaluate_all(
            'links => links.map(a => a.getAttribute("href"))'),
            ['/privacy/#collection', '/privacy/#transfer'])
        self.assertFalse(collection.is_checked())
        self.assertFalse(box.is_checked())
        self.assertEqual(allow.inner_text(), '모두 동의')
        allow.click()
        self.assertTrue(collection.is_checked())
        self.assertTrue(box.is_checked())
        self.assertEqual(allow.inner_text(), '선택 동의')
        self.assertFalse(self.requests)
        self.assertIsNone(p.evaluate("localStorage.getItem('rb-consent')"))
        self.assertFalse(p.evaluate('!!window.dataLayer'))
        p.reload()
        collection.check()
        collection.uncheck()
        self.assertEqual(allow.inner_text(), '선택 동의')
        for use, export in [(False, False), (True, False), (False, True)]:
            collection.set_checked(use)
            box.set_checked(export)
            allow.click()
            self.assertFalse(self.requests)
            self.assertFalse(p.evaluate('!!window.dataLayer'))
            self.assertFalse(p.context.cookies())
        collection.check()
        self.assertFalse(self.requests)
        allow.click()
        p.wait_for_function("document.cookie.includes('_ga=')")
        p.reload()
        self.assertEqual(self.requests.count(GTM), 2)
        p.locator('#rb-settings').click()
        with p.expect_navigation():
            box.uncheck()
        self.assertFalse(p.context.cookies())

    def test_opt_out_requires_review(self):
        for mode in ('OPT_OUT', 'invalid'):
            self.visit(mode=mode)
            self.assertFalse(self.requests)
        p = self.visit(mode='OPT_OUT', reviewed=True, transfer='documented')
        self.assertEqual(self.requests.count(GTM), 1)
        with p.expect_navigation():
            p.locator('[data-choice=no]').click()
        p.reload()
        self.assertEqual(self.requests.count(GTM), 1)
        self.assertFalse(p.context.cookies())
