"""Offline SEO and local-link validation; no third-party availability dependency."""
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse
from xml.etree import ElementTree as ET

from build import BRANCHES, PAGE_SIZE, listing_url, BASE, NS, ROOT, article_lastmod, article_list_lastmod, home_article_groups, load_articles, require
from categories import CATEGORIES
from rss_feed import validate_feed


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.refs, self.ids, self.canonicals, self.meta = [], set(), [], {}
        self.branch_links = []
        self.in_branch = False
        self.cards = []
        self.paging = []
        self.feed_links = []
        self.h1 = 0
        self.title = ''
        self.in_title = False
        self.in_json = False
        self.buffer = ''
        self.schemas = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'div' and 'article-branch' in a.get('class', '').split():
            self.in_branch = True
        if tag == 'a' and self.in_branch:
            self.branch_links.append(a.get('href'))
        if tag == 'a' and a.get('rel') in ('prev', 'next'):
            self.paging.append((a['rel'], a.get('href')))
        if tag == 'a' and 'article-card' in a.get('class', '').split():
            self.cards.append(a.get('href'))
        if 'id' in a:
            self.ids.add(a['id'])
        if tag == 'h1':
            self.h1 += 1
        if tag == 'title':
            self.in_title = True
        if tag == 'meta':
            self.meta[a.get('name', a.get('property'))] = a.get('content')
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonicals.append(a.get('href'))
        if tag == 'link' and a.get('rel') == 'alternate' and a.get('type') == 'application/rss+xml':
            self.feed_links.append(a.get('href'))
        for key in ['href', 'src', 'data-modal-target', 'data-bs-target']:
            if key in a:
                self.refs.append(a[key])
        if tag == 'script' and a.get('type') == 'application/ld+json':
            self.in_json, self.buffer = True, ''

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        if self.in_json:
            self.buffer += data

    def handle_endtag(self, tag):
        if tag == 'div':
            self.in_branch = False
        if tag == 'title':
            self.in_title = False
        if tag == 'script' and self.in_json:
            self.schemas.append(json.loads(self.buffer))
            self.in_json = False


def validate(root, out, manifest, articles):
    validate_feed(out, articles, BASE)
    # Static deployment has no reason to contain source or build tooling.
    for path in out.rglob('*'):
        relative = path.relative_to(out)
        require(not path.is_symlink(), f'Deployment symlink forbidden: {relative}')
        require(relative.parts[0] not in {'content', 'scripts', 'templates', 'tests', 'docs', '.github', '.git'},
                f'Build source leaked into output: {relative}')
        require(path.suffix.lower() not in {'.md', '.py', '.yml', '.yaml'},
                f'Source file leaked into output: {relative}')
    for path, digest in manifest['protected'].items():
        require((out / path).is_file() and hashlib.sha256((out / path).read_bytes()).hexdigest() == digest,
                f'Protected output changed: {path}')
    pages = {p.relative_to(out).as_posix(): Page(p.read_text(encoding='utf-8')) for p in out.rglob('*.html')}
    review_path = 'review/hangsin/index.html'
    review_locations = {'/review/hangsin', '/review/hangsin/', '/' + review_path}
    review = pages.get(review_path)
    require(review is not None and 'noindex' in (review.meta.get('robots') or '').split(','),
            'Review helper must be published with noindex')
    require(not review.feed_links and not review.canonicals,
            'Review helper must remain outside feed discovery and canonical pages')
    for path, page in pages.items():
        if path == review_path:
            continue
        for ref in page.refs:
            target = urlparse(urljoin(BASE + '/' + path, ref))
            require(target.netloc != urlparse(BASE).netloc or unquote(target.path) not in review_locations,
                    f'{path}: review helper must not be linked from public pages')
    for path in ['index.html', 'articles/index.html',
                 *[a['url'].lstrip('/') for a in articles if not a['draft']]]:
        require(pages[path].feed_links == [BASE + '/rss.xml'], f'{path}: RSS discovery missing or duplicated')
    for a in manifest['articles']:
        path = a['url'].lstrip('/')
        require((out / path).read_bytes() == (root / path).read_bytes(), f'Legacy output changed: {path}')
        page = pages[path]
        url = BASE + a['url']
        require(page.canonicals == [url], f'{path}: missing legacy canonical')
        require(len(page.schemas) == 1 and page.schemas[0].get('@type') == 'Article'
                and page.schemas[0].get('mainEntityOfPage', {}).get('@id') == url
                and page.schemas[0].get('datePublished') == a['published']
                and page.schemas[0].get('dateModified') == a['updated'], f'{path}: legacy schema mismatch')
    paths = {path: '/' + path.removesuffix('index.html') for path in pages
             if path.startswith('articles/') and path.endswith('/index.html') and path != 'articles/index.html'}
    paths['articles/index.html'] = '/articles/index.html'
    canonical_paths = {**paths, 'privacy/index.html': '/privacy/', 'index.html': '/'}
    branch_urls = set()
    for key, chat in BRANCHES.items():
        url = f'/branches/{key}/'
        path = url.lstrip('/') + 'index.html'
        canonical_paths[path] = url
        branch_urls.add(BASE + url)
        branch = pages[path]
        gym = next(g for g in pages['index.html'].schemas[0]['@graph'] if g.get('@id') == BASE + '/#' + key)
        require(gym['url'] == BASE + url and branch.canonicals == [gym['url']]
                and branch.schemas == [{'@context': 'https://schema.org', **gym}], f'{key}: gym schema mismatch')
        require(pages['index.html'].refs.count(url) >= 2, f'{key}: missing homepage links')
        phone = 'tel:' + gym['telephone'].replace('+82-', '0')
        require({phone, chat, gym['hasMap']}.issubset(branch.refs), f'{key}: missing branch contact')
    canonicals = set()
    # Validate draft body resources without writing or adding draft pages to public output.
    checks = list(pages.items()) + [(a['url'].lstrip('/'), Page(a['body'])) for a in articles if a['draft']]
    for path, page in checks:
        for ref in page.refs:
            parsed = urlparse(urljoin(BASE + '/' + path, ref))
            require(parsed.scheme in {'https', 'http', 'tel', 'mailto'}, f'{path}: unsafe link {ref}')
            if parsed.netloc != urlparse(BASE).netloc:
                continue
            target = unquote(parsed.path).lstrip('/') or 'index.html'
            if path not in pages and target == path and parsed.fragment:
                require(unquote(parsed.fragment) in page.ids, f'{path}: broken draft anchor {ref}')
                continue
            file = (out / target).resolve()
            require(file.is_relative_to(out.resolve()), f'{path}: link escapes output')
            if file.is_dir():
                target = target.rstrip('/') + '/index.html'
                file = out / target
            require(file.is_file(), f'{path}: broken resource {ref}')
            if parsed.fragment and target in pages:
                require(unquote(parsed.fragment) in pages[target].ids, f'{path}: broken anchor {ref}')
        if page.canonicals:
            require(len(page.canonicals) == 1, f'{path}: multiple canonicals')
            canonical = page.canonicals[0]
            require(canonical not in canonicals, f'{path}: duplicate canonical')
            canonicals.add(canonical)
            require(canonical == BASE + canonical_paths.get(path, '/' + path), f'{path}: canonical mismatch')
            require(page.title.strip() and page.meta.get('description'), f'{path}: missing SEO text')
            require(page.meta.get('og:url') == canonical, f'{path}: og:url mismatch')
            require(page.h1 == 1, f'{path}: expected one H1')
    for a in articles:
        path = a['url'].lstrip('/')
        if a['draft']:
            require(not (out / path).exists(), f'Draft HTML leaked: {path}')
            require(all(a['url'] not in p.refs and a['canonical'] not in p.refs for p in pages.values()),
                    f'Draft link leaked: {path}')
            continue
        page = pages[path]
        require(page.canonicals == [a['canonical']], f'{path}: missing canonical')
        for key in ['keywords', 'og:title', 'og:description', 'og:image', 'twitter:card', 'twitter:title', 'twitter:description', 'twitter:image']:
            require(page.meta.get(key), f'{path}: missing {key}')
        require(len(page.schemas) == 1 and page.schemas[0].get('@type') == 'Article', f'{path}: Article schema missing')
        schema = page.schemas[0]
        require(schema['datePublished'] == a['published'] and schema['dateModified'] == a['updated']
                and schema['mainEntityOfPage']['@id'] == a['canonical'], f'{path}: schema mismatch')
    # The landing page samples at most four latest articles per nonempty category.
    expected_home = {a['url'] for group in home_article_groups(manifest['articles'] + articles)
                     for a in group['articles']}
    actual_home = {ref for ref in pages['index.html'].refs
                   if ref.startswith('/articles/') and ref != '/articles/index.html'}
    require(actual_home == expected_home, 'Homepage category selection mismatch')
    require('/articles/index.html' in pages['index.html'].refs, 'Homepage catalog CTA missing')
    expected = {BASE + '/', *branch_urls, BASE + '/articles/index.html', *[BASE + a['url'] for a in manifest['articles']],
                *[a['canonical'] for a in articles if not a['draft']]}
    catalog = sorted([a for a in manifest['articles'] + articles if not a.get('draft')],
                     key=lambda a: (a['published'], a.get('published_time', '00:00:00'), a['url']), reverse=True)
    for item in catalog:
        page = pages[item['url'].lstrip('/')]
        require(page.branch_links == [link for key, chat in BRANCHES.items()
                                      for link in (f'/branches/{key}/', chat)],
                f"{item['url']}: missing or mismatched branch actions")
    dates = {BASE + a["url"]: article_lastmod(a) for a in catalog}
    titles, descriptions = set(), set()
    navigation = {listing_url(key, 1) for key in ['all', *CATEGORIES]}
    checked = set()
    for key in ['all', *CATEGORIES]:
        group = catalog if key == 'all' else [a for a in catalog if a['category'] == key]
        for offset in range(0, max(len(group), 1), PAGE_SIZE):
            number = offset // PAGE_SIZE + 1
            url = listing_url(key, number)
            path = url.lstrip('/') + ('index.html' if url.endswith('/') else '')
            checked.add(path)
            page = pages[path]
            items = group[offset:offset + PAGE_SIZE]
            links = []
            if offset:
                links.append(('prev', listing_url(key, number - 1)))
            if offset + PAGE_SIZE < len(group):
                links.append(('next', listing_url(key, number + 1)))
            require(page.paging == links, f'{path}: invalid pagination links')
            require(page.canonicals == [BASE + url], f'{path}: missing listing canonical')
            require(page.title not in titles and page.meta['description'] not in descriptions,
                    f'{path}: duplicate listing metadata')
            titles.add(page.title)
            descriptions.add(page.meta['description'])
            require(navigation.issubset(page.refs),
                    f'{path}: missing category navigation')
            require(page.cards == [a['url'] for a in items], f'{path}: missing listing link or incorrect order')
            if items or key == 'all':
                expected.add(BASE + url)
                dates[BASE + url] = article_list_lastmod(items)
            else:
                require(page.meta.get('robots') == 'noindex', f'{path}: empty category indexable')
    require(checked == set(paths), 'Unexpected listing page')
    feed = (out / 'rss.xml').read_text(encoding='utf-8')
    require('/review/hangsin' not in feed, 'Review helper must not appear in RSS')
    for name in ['sitemap.xml', 'sitemap-pages.xml']:
        entries = ET.parse(out / name).getroot().findall(f'{{{NS}}}url')
        urls = [n.find(f'{{{NS}}}loc').text for n in entries]
        require(len(urls) == len(set(urls)) and set(urls) == expected, f'{name}: sitemap URL mismatch')
        for url, entry in zip(urls, entries):
            if url in dates:
                require(entry.findtext(f'{{{NS}}}lastmod') == dates[url],
                        f'{name}: lastmod mismatch {url}')
    print(f'PASS: SEO, structured data, protected bytes, resources, anchors and sitemaps ({len(pages)} HTML files)')


if __name__ == '__main__':
    manifest, _, articles = load_articles(ROOT)
    validate(ROOT, ROOT / 'dist', manifest, articles)
