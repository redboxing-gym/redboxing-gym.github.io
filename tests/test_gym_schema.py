"""Check the two homepage gym entities against their public cards and map pins."""
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build import BASE, ROOT
from validate import Page


class GymSchemaTests(unittest.TestCase):
    def test_hangsin_hours_and_map(self):
        graph = Page((ROOT / 'index.html').read_text(encoding='utf-8')).schemas[0]['@graph']
        gym = next(g for g in graph if g['@id'] == BASE + '/#hangsin')
        self.assertEqual(gym['hasMap'], 'https://map.naver.com/p/entry/place/1794325237')
        self.assertEqual([(h['dayOfWeek'], h['opens'], h['closes'])
                          for h in gym['openingHoursSpecification']], [
            (['Monday', 'Tuesday', 'Wednesday', 'Thursday'], '11:00', '23:00'),
            (['Friday'], '11:00', '22:30'),
            (['Saturday', 'Sunday'], '11:00', '17:00'),
        ])

    def test_euljiro_weekday_break(self):
        graph = Page((ROOT / 'index.html').read_text(encoding='utf-8')).schemas[0]['@graph']
        gym = next(g for g in graph if g['@id'] == BASE + '/#euljiro')
        self.assertEqual(gym['hasMap'], 'https://map.naver.com/p/entry/place/1615408718')
        weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        self.assertEqual([(h['dayOfWeek'], h['opens'], h['closes'])
                          for h in gym['openingHoursSpecification']], [
            (weekdays, '11:00', '13:30'), (weekdays, '17:00', '22:00'),
        ])

    def test_gym_locations(self):
        html = (ROOT / 'index.html').read_text(encoding='utf-8')
        graph = Page(html).schemas[0]['@graph']
        gyms = [item for item in graph if item['@type'] == 'ExerciseGym']
        self.assertEqual(len(gyms), 2)
        locations = {
            'hangsin': ('경기도', '고양시 덕양구', '중앙로557번길 10 원빌딩 8층', '10518', 37.6232483, 126.8346629),
            'euljiro': ('서울특별시', '중구', '마른내로 18', '04552', 37.5646344, 126.9897226),
        }
        self.assertCountEqual([g['@id'] for g in gyms], [BASE + '/#' + key for key in locations])
        for gym in gyms:
            key = urlparse(gym['@id']).fragment
            with self.subTest(branch=key):
                region, locality, street, postal, lat, lng = locations[key]
                self.assertEqual(gym['url'], BASE + f'/branches/{key}/')
                self.assertEqual(gym['address'], {
                    '@type': 'PostalAddress', 'addressCountry': 'KR', 'addressRegion': region,
                    'addressLocality': locality, 'streetAddress': street, 'postalCode': postal,
                })
                self.assertEqual(gym['geo'], {
                    '@type': 'GeoCoordinates', 'latitude': lat, 'longitude': lng,
                })
                self.assertEqual(html.count(f'id="{key}"'), 1)
                card = html.split(f'id="{key}"', 1)[1].split('</article>', 1)[0]
                self.assertIn(f"<h3>{gym['name']}</h3>", card)
                phone = re.search(r'href="tel:([0-9-]+)"', card)[1]
                self.assertEqual(gym['telephone'], '+82-' + phone.removeprefix('0'))
                title = gym['name'] + ' 위치 지도'
                block = next(part for part in html.split('<article class="branch-map-card">')[1:]
                             if title in part.split('</article>', 1)[0])
                self.assertIn(street, block.split('</article>', 1)[0])
                src = next(ref for ref in Page(block.split('</article>', 1)[0]).refs
                           if ref.startswith('https://www.openstreetmap.org/'))
                query = parse_qs(urlparse(src).query)
                self.assertEqual(query['marker'], [f'{lat},{lng}'])
                west, south, east, north = map(float, query['bbox'][0].split(','))
                self.assertTrue(west < lng < east and south < lat < north)
