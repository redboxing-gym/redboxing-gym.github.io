"""Check the generated QR page with RUN_ANALYTICS_BROWSER=1 after building."""
import os
import unittest
from pathlib import Path
from urllib.parse import urlsplit

OUT = Path(__file__).resolve().parents[1] / 'dist'
ORIGIN = 'https://local.test'


@unittest.skipUnless(os.getenv('RUN_ANALYTICS_BROWSER') == '1', 'Opt-in Chromium checks')
class ReviewHelperBrowserTests(unittest.TestCase):
    def test_mobile_review_workflow(self):
        import re
        from decimal import Decimal
        from playwright.sync_api import expect, sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            context = browser.new_context(viewport={'width': 320, 'height': 800})
            context.grant_permissions(['clipboard-read', 'clipboard-write'], origin=ORIGIN)
            external = []

            def serve(route):
                url = urlsplit(route.request.url)
                if url.netloc != 'local.test':
                    external.append(route.request.url)
                    return route.abort()
                file = OUT / url.path.lstrip('/')
                if file.is_dir():
                    file /= 'index.html'
                if file.is_file() and file.resolve().is_relative_to(OUT):
                    return route.fulfill(path=file)
                return route.abort()

            context.route('**/*', serve)
            page = context.new_page()
            page.goto(ORIGIN + '/review/hangsin/')
            self.assertTrue(page.evaluate('document.documentElement.scrollWidth === innerWidth'))
            page.get_by_role('button', name='초안 만들기').click()
            expect(page.locator('#review-input-status')).to_contain_text('실제로 경험한')
            page.get_by_text('복싱 입문', exact=True).click()
            page.get_by_text('미트 트레이닝', exact=True).click()
            page.get_by_text('수준에 맞춘 설명', exact=True).click()
            self.assertEqual(page.get_by_text('기구 대기', exact=True).count(), 0)
            page.get_by_label('체중 감량', exact=True).check()
            example_shape = re.compile(r'입력 형식 예시 · ([1-6])개월 만에 ([0-9]+\.[0-9])kg 감량')
            example = page.locator('#review-weight-example')
            expect(example).to_have_text(example_shape)
            example_months, example_kilos = example_shape.fullmatch(example.inner_text()).groups()
            rate = Decimal(example_kilos) / int(example_months)
            self.assertLessEqual(Decimal('0.8'), rate)
            self.assertLessEqual(rate, Decimal('1.2'))
            page.get_by_role('button', name='초안 만들기').click()
            self.assertNotRegex(page.locator('#review-draft').input_value(), r'\d+kg')
            page.get_by_label('실제 운동 기간 (개월)').fill('3')
            page.get_by_label('실제 감량 (kg)').fill('2.7')
            page.once('dialog', lambda dialog: dialog.accept())
            page.locator('#review-good').fill('스텝을 천천히 반복한 게 기억에 남아요.')
            page.locator('#review-bad').fill('저녁에는 샌드백이 붐볐어요.')

            page.get_by_role('button', name='초안 만들기').click()
            draft = page.locator('#review-draft')
            first = draft.input_value()
            for part in ('복싱', '미트', '제 수준', '3개월', '2.7kg',
                         '스텝을 천천히', '샌드백이 붐볐어요'):
                self.assertIn(part, first)
            self.assertNotIn('주말 특별반을 이용', first)
            page.once('dialog', lambda dialog: dialog.accept())
            page.get_by_role('button', name='다시 만들기').click()
            self.assertNotEqual(first, draft.input_value())
            draft.fill('직접 수정한 후기입니다.')
            page.get_by_role('button', name='후기 복사').click()
            expect(page.locator('#review-status')).to_contain_text('복사했어요')
            self.assertEqual(page.evaluate('navigator.clipboard.readText()'), '직접 수정한 후기입니다.')
            self.assertEqual(page.evaluate('localStorage.length + sessionStorage.length'), 0)
            self.assertFalse(context.cookies())
            self.assertFalse(external)

            links = page.locator('.review-platform')
            self.assertEqual(links.all_text_contents(), ['당근 후기 작성', 'Google 리뷰 작성'])
            self.assertIn('xfi82hdea4zf', links.first.get_attribute('href'))
            self.assertIn('0x357c9bad5b7af3f9:0x86ae82f77fef25a3', links.last.get_attribute('href'))
            page.set_viewport_size({'width': 390, 'height': 844})
            self.assertTrue(page.evaluate('document.documentElement.scrollWidth === innerWidth'))
            browser.close()
