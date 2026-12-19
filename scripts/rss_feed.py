"""Deterministic RSS 2.0 for the latest public Markdown articles."""
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from html import escape
from html.parser import HTMLParser
import re
from urllib.parse import urljoin
from xml.etree import ElementTree as ET

FEED_PATH = '/rss.xml'
FEED_LIMIT = 20
MAX_FEED_BYTES = 10_000_000
KST = timezone(timedelta(hours=9))
ATOM = 'http://www.w3.org/2005/Atom'


def feed_articles(articles):
    return sorted((a for a in articles if not a['draft']),
                  key=lambda a: (a['published'], a.get('published_time', '00:00:00'), a['canonical']), reverse=True)[:FEED_LIMIT]


def rss_date(value):
    # PR creation time only determines order. Keep the existing date-based RSS timestamp.
    return format_datetime(datetime.fromisoformat(value).replace(tzinfo=KST))


class AbsoluteHTML(HTMLParser):
    """Preserve rendered prose while resolving links in a feed-reader context."""
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base, self.parts = base, []

    def handle_starttag(self, tag, attrs):
        values = []
        for key, value in attrs:
            if value is not None and key in {'href', 'src'}:
                value = urljoin(self.base, value)
            values.append(key if value is None else f'{key}="{escape(value, quote=True)}"')
        self.parts.append('<' + tag + (' ' + ' '.join(values) if values else '') + '>')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        self.parts.append(f'</{tag}>')

    def handle_data(self, data):
        self.parts.append(escape(data, quote=False))


def feed_body(article, base):
    # Feed readers commonly strip iframes. Keep the official video available as a link.
    body = re.sub(r'<iframe\b[^>]*src="https://www.youtube-nocookie.com/embed/([A-Za-z0-9_-]{11})"[^>]*></iframe>',
                  lambda m: '<a href="https://www.youtube.com/watch?v=' + m[1] + '">공식 경기 영상 보기</a>',
                  article['body'])
    parser = AbsoluteHTML(article['canonical'])
    parser.feed('<p>' + escape(article['lead']) + '</p>\n'
                '<p><img src="' + escape(urljoin(base, article['hero_image']), quote=True)
                + '" alt="' + escape(article['hero_alt'], quote=True) + '"></p>\n' + body)
    parser.close()
    return ''.join(parser.parts)


def render_feed(articles, base):
    ET.register_namespace('atom', ATOM)
    root = ET.Element('rss', version='2.0')
    channel = ET.SubElement(root, 'channel')
    for tag, value in [('title', '레드복싱 최신 아티클'), ('link', base + '/'),
                       ('description', '레드복싱의 복싱·운동·건강 최신 아티클'), ('language', 'ko')]:
        ET.SubElement(channel, tag).text = value
    ET.SubElement(channel, f'{{{ATOM}}}link', href=base + FEED_PATH,
                  rel='self', type='application/rss+xml')
    selected = feed_articles(articles)
    if selected:
        ET.SubElement(channel, 'lastBuildDate').text = rss_date(max(a['updated'] for a in selected))
    for article in selected:
        item = ET.SubElement(channel, 'item')
        for tag, value in [('title', article['title']), ('link', article['canonical']),
                           ('description', feed_body(article, base)),
                           ('pubDate', rss_date(article['published']))]:
            ET.SubElement(item, tag).text = value
        ET.SubElement(item, 'guid', isPermaLink='true').text = article['canonical']
        ET.SubElement(item, 'category').text = article['category_label']
    data = ET.tostring(root, encoding='utf-8', xml_declaration=True)
    if len(data) >= MAX_FEED_BYTES:
        raise ValueError('RSS feed must be smaller than 10 MB')
    return data


def validate_feed(out, articles, base):
    path = out / FEED_PATH.lstrip('/')
    if not path.is_file():
        raise ValueError('RSS feed missing')
    # Check the complete payload, including full prose, stable IDs, dates and escaping.
    data = path.read_bytes()
    ET.fromstring(data)
    if data != render_feed(articles, base):
        raise ValueError('RSS feed content mismatch')
