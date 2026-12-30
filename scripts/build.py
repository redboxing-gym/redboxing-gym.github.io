"""Build an isolated static artifact; never rewrite legacy source files."""
import hashlib
import json
import re
import shutil
import sys
from datetime import date
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as ET

import markdown
import yaml
from PIL import Image, ImageOps
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

if __package__:
    from .rss_feed import render_feed
    from .categories import CATEGORIES, CATEGORY_INTROS
    from .recommendations import recommend_related
else:
    from rss_feed import render_feed
    from categories import CATEGORIES, CATEGORY_INTROS
    from recommendations import recommend_related

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://redboxing-gym.github.io'
BRANCHES = {
    'hangsin': 'https://open.kakao.com/o/s6yotGwi',
    'euljiro': 'https://open.kakao.com/o/s1u2GCbi',
}
NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def set_category_label(article, filename):
    require('category' in article, f'{filename}: missing category')
    category = article['category']
    require(isinstance(category, str) and category in CATEGORIES,
            f'{filename}: invalid category')
    article['category_label'] = CATEGORIES[category]


def validate_article_times(article, filename):
    for key in ('published_time', 'updated_time'):
        if key in article:
            value = article[key]
            require(isinstance(value, str) and re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]', value),
                    f'{filename}: invalid {key} (expected HH:MM:SS KST)')


def article_lastmod(article):
    day = article.get('updated', article['published'])
    if 'updated_time' in article:
        return f"{day}T{article['updated_time']}+09:00"
    return day


def newest_first(items):
    return sorted(items, key=lambda a: (a['published'], a.get('published_time', '00:00:00'), a['url']), reverse=True)


def home_article_groups(catalog):
    """Bounded homepage selection; the complete catalog stays on the list page."""
    groups = []
    for category, label in CATEGORIES.items():
        items = newest_first(a for a in catalog
                             if a['category'] == category and not a.get('draft', False))[:4]
        if items:
            groups.append({'id': category, 'label': label, 'articles': items})
    return groups


PAGE_SIZE = 10


def listing_url(key, number):
    base = '/articles/' if key == 'all' else f'/articles/{key}/'
    if number == 1:
        return base + 'index.html' if key == 'all' else base
    return f'{base}page/{number}/'


def listing_pages(items, key):
    count = max(1, (len(items) + PAGE_SIZE - 1) // PAGE_SIZE)
    for number in range(1, count + 1):
        offset = (number - 1) * PAGE_SIZE
        first = max(1, min(number - 2, count - 4))
        yield {
            'number': number, 'count': count, 'total': len(items),
            'articles': items[offset:offset + PAGE_SIZE],
            'url': listing_url(key, number),
            'prev': listing_url(key, number - 1) if number > 1 else None,
            'next': listing_url(key, number + 1) if number < count else None,
            'links': [(i, listing_url(key, i)) for i in range(first, min(count + 1, first + 5))],
        }


def article_list_lastmod(catalog):
    """Date-based proxy for catalog changes; never use the build clock."""
    stamps = [article_lastmod(a) for a in catalog if not a.get('draft', False)]
    latest = max(stamps, default=None)
    # Avoid claiming an exact time when a same-day edit has only a date.
    if latest and latest[:10] in stamps:
        return latest[:10]
    return latest


class UniqueLoader(yaml.SafeLoader):
    pass


def unique_mapping(loader, node):
    result = {}
    for key, value in node.value:
        key = loader.construct_object(key)
        require(key not in result, f'Duplicate metadata key: {key}')
        result[key] = loader.construct_object(value)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)


YOUTUBE_TOKEN = re.compile(r'\[\[youtube:([A-Za-z0-9_-]{11})\]\]')


def render_article_body(source, filename):
    # No arbitrary HTML in Markdown; only validated YouTube video identifiers.
    require(not re.search(r'<\s*/?\s*[A-Za-z!]', source), f'{filename}: raw HTML is not supported')
    require('[[youtube:' not in YOUTUBE_TOKEN.sub('', source),
            f'{filename}: invalid YouTube shortcode')
    # A shortcode must occupy its own Markdown line; inline tokens would remain unrendered.
    for line in source.splitlines():
        if '[[youtube:' in line:
            require(YOUTUBE_TOKEN.fullmatch(line.strip()) is not None,
                    f'{filename}: YouTube shortcode must be on its own line')
    html = markdown.markdown(source, extensions=['tables', 'fenced_code', 'toc'])
    def embed(match):
        video_id = match.group(1)
        return ('<div class="article-video"><iframe '
                'src="https://www.youtube-nocookie.com/embed/' + video_id + '" '
                'title="공식 경기 영상" loading="lazy" '
                'referrerpolicy="strict-origin-when-cross-origin" '
                'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
                'allowfullscreen></iframe></div>')
    # Replace a standalone shortcode paragraph with a valid block-level iframe.
    html = re.sub(r'<p>\s*(\[\[youtube:[A-Za-z0-9_-]{11}\]\])\s*</p>',
                  lambda m: embed(YOUTUBE_TOKEN.fullmatch(m.group(1))), html)
    return html


def load_articles(root):
    manifest = json.loads((root / 'content/legacy-articles.json').read_text(encoding='utf-8'))
    for path, digest in manifest['protected'].items():
        require((root / path).is_file(), f'Protected file missing: {path}')
        require(hashlib.sha256((root / path).read_bytes()).hexdigest() == digest,
                f'Protected file changed: {path}')
    legacy = manifest['articles']
    for article in legacy:
        require(re.fullmatch(r'/articles/[a-z0-9-]+\.html', article['url']), 'Invalid legacy URL')
        set_category_label(article, article['url'])
        validate_article_times(article, article['url'])
        # Read the immutable original date rather than inventing a legacy date.
        original = (root / article['url'].lstrip('/')).read_text(encoding='utf-8')
        dates = re.findall(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})"', original)
        require(len(dates) == 1, f"Legacy publication date missing or ambiguous: {article['url']}")
        date.fromisoformat(dates[0])
        article['published'] = dates[0]
        modified = re.findall(r'"dateModified"\s*:\s*"(\d{4}-\d{2}-\d{2})"', original)
        require(len(modified) == 1, f"Legacy modification date missing or ambiguous: {article['url']}")
        date.fromisoformat(modified[0])
        require(modified[0] >= dates[0], f"Legacy modification predates publication: {article['url']}")
        article['updated'] = modified[0]
    used = {a['url'] for a in legacy} | {'/articles/index.html'}
    articles = []
    for path in sorted((root / 'content/articles').glob('*.md')):
        source = path.read_text(encoding='utf-8')
        match = re.fullmatch(r'---\r?\n(.*?)\r?\n---\r?\n(.*)', source, re.S)
        require(match is not None, f'{path.name}: YAML front matter required')
        meta = yaml.load(match[1], Loader=UniqueLoader)
        require(isinstance(meta, dict), f'{path.name}: metadata must be a mapping')
        allowed = {'title', 'description', 'slug', 'published', 'published_time', 'updated', 'updated_time', 'keywords',
                   'canonical', 'kicker', 'lead', 'hero_image', 'hero_alt', 'tags', 'related', 'draft', 'category'}
        require(not set(meta) - allowed, f'{path.name}: unknown metadata fields')
        for key in allowed - {'related', 'tags', 'published_time', 'updated_time'}:
            require(key in meta, f'{path.name}: missing {key}')
        set_category_label(meta, path.name)
        validate_article_times(meta, path.name)
        require(type(meta['draft']) is bool, f'{path.name}: draft must be true or false')
        for key in ['title', 'description', 'slug', 'canonical', 'kicker', 'lead', 'hero_image', 'hero_alt']:
            require(isinstance(meta[key], str) and meta[key].strip(), f'{path.name}: invalid {key}')
        require(re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', meta['slug']), f'{path.name}: invalid slug')
        require(path.stem == meta['slug'], f'{path.name}: filename must match slug')
        meta['url'] = f"/articles/{meta['slug']}.html"
        require(meta['url'] not in used, f'{path.name}: duplicate or reserved URL')
        require(not (root / meta['url'].lstrip('/')).exists(), f'{path.name}: existing HTML URL is reserved')
        used.add(meta['url'])
        require(meta['canonical'] == BASE + meta['url'], f'{path.name}: canonical must match URL')
        for key in ['published', 'updated']:
            value = str(meta[key])
            require(re.fullmatch(r'\d{4}-\d{2}-\d{2}', value), f'{path.name}: invalid {key}')
            date.fromisoformat(value)
            meta[key] = value
        require(meta['updated'] >= meta['published'], f'{path.name}: updated precedes published')
        # Deprecated manual recommendations are accepted but never interpreted,
        # type/URL-validated, rendered or used in automatic ranking.
        meta.pop('related', None)
        for key in ['keywords', 'tags']:
            meta.setdefault(key, [])
            require(isinstance(meta[key], list) and all(isinstance(v, str) and v.strip() for v in meta[key]),
                    f'{path.name}: {key} must be a string list')
        require(meta['keywords'], f'{path.name}: keywords required')
        require(meta['hero_image'].startswith('/assets/img/') and '..' not in meta['hero_image'],
                f'{path.name}: invalid image path')
        require((root / meta['hero_image'].lstrip('/')).is_file(), f'{path.name}: image missing')
        # Raw HTML is outside the authoring contract; JSON-LD is generated by the template.
        require(not re.search(r'<\s*/?\s*[A-Za-z!]', match[2]), f'{path.name}: raw HTML is not supported')
        require(not re.search(r'^#\s', match[2], re.M), f'{path.name}: use H2 or lower')
        require(match[2].strip(), f'{path.name}: empty body')
        meta['body'] = render_article_body(match[2], path.name)
        articles.append(meta)
    return manifest, legacy, articles


def validate_templates(root):
    for path in sorted((root / 'templates').glob('*.html')):
        text = path.read_text(encoding='utf-8', errors='strict')
        # Templates contain labels, not prose questions; reject replacement runs
        # and question-mark words while allowing an ordinary final question mark.
        require('\ufffd' not in text and not re.search(r'\?{2,}|(?<!\S)\?(?=\s)', text),
                f'{path.name}: corrupted template text')




@lru_cache(maxsize=128)
def card_thumbnail(source):
    # Repeated builds in one process can reuse identical source bytes.
    with Image.open(BytesIO(source)) as image:
        ImageOps.exif_transpose(image, in_place=True)
        image.thumbnail((864, 864), Image.Resampling.LANCZOS)
        output = BytesIO()
        image.save(output, 'WEBP', quality=78, method=3)
        return output.getvalue(), image.size


def build_card_images(out, catalog):
    folder = out / 'assets/card-images'
    folder.mkdir()
    cards = {}
    for article in catalog:
        hero = article['hero_image']
        if hero in cards:
            continue
        data, (width, height) = card_thumbnail((out / hero.lstrip('/')).read_bytes())
        target = folder / (hashlib.sha256(data).hexdigest() + '.webp')
        target.write_bytes(data)
        cards[hero] = dict(src='/' + target.relative_to(out).as_posix(), width=width, height=height)
    return cards


def install_analytics(out, env, catalog, listings, legacy, protected):
    # Only published paths and editorial metadata may be used for internal links.
    pages = {'/': {'page_type': 'landing'}, '/privacy/': {'page_type': 'privacy'}}
    for key in BRANCHES:
        pages[f'/branches/{key}/'] = {'page_type': 'branch', 'branch': key}
    for url in listings:
        key = url.split('/')[2]
        pages[url] = ({'page_type': 'category', 'article_category': key}
                      if key in CATEGORIES else {'page_type': 'article_list'})
    for item in catalog:
        pages[item['url']] = dict(page_type='article', article_category=item['category'],
                                  article_slug=Path(item['url']).stem, article_title=item['title'][:100])

    script = out / 'js/analytics.js'
    source = script.read_text(encoding='utf-8')
    marker = '/* PUBLIC_PAGES */{}'
    require(source.count(marker) == 1, 'Missing public page catalog marker')
    script.write_text(source.replace(marker, json.dumps(pages, ensure_ascii=False)), encoding='utf-8')
    head = env.get_template('analytics-head.html')
    links = env.get_template('privacy-links.html').render()
    originals = {'/'} | {a['url'] for a in legacy}
    for file in out.rglob('*.html'):
        relative = file.relative_to(out).as_posix()
        if relative in protected:
            continue
        path = '/' + relative
        if file.name == 'index.html' and path != '/articles/index.html':
            path = path.removesuffix('index.html')
        require(path in pages, f'Unclassified analytics page: {path}')
        meta = pages[path]
        top = head.render(path=path, category=meta.get('article_category', ''))
        html = file.read_text(encoding='utf-8')
        if path not in originals:
            html = re.sub(r'<meta charset="utf-8"[^>]*>', lambda m: m[0] + '\n' + top, html, count=1)
            if '</footer>' not in html:
                html = html.replace('</body>', '<footer></footer></body>')
            html = html.replace('</footer>', links + '</footer>')
            file.write_text(html, encoding='utf-8')
        require(html.count(top) == html.count(links) == 1 and 'googletagmanager.com' not in html,
                f'{path}: missing or duplicate analytics installation')


def build(root=ROOT):
    validate_templates(root)
    manifest, legacy, articles = load_articles(root)
    public = newest_first(a for a in articles if not a['draft'])
    catalog = legacy + public
    out = root / 'dist'
    # Only this fixed, verified directory is disposable.
    require(not out.is_symlink() and out.resolve() == root.resolve() / 'dist', 'Unsafe output directory')
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    for folder in ['assets', 'css', 'js', 'articles']:
        shutil.copytree(root / folder, out / folder)
    for path in ['index.html', 'favicon.ico', 'robots.txt', 'sitemap.xml', 'sitemap-pages.xml',
                 'google23bb310db4f0bb3a.html', 'navera7eccb22797895e11709710faa396cbf.html']:
        shutil.copy2(root / path, out / path)
    env = Environment(loader=FileSystemLoader(root / 'templates'), undefined=StrictUndefined,
                      autoescape=select_autoescape(['html']))
    for a in public:
        related = recommend_related(a, catalog)
        schema = {'@context': 'https://schema.org', '@type': 'Article', 'headline': a['title'],
                  'description': a['description'], 'image': BASE + a['hero_image'],
                  'datePublished': a['published'], 'dateModified': a['updated'],
                  'author': {'@type': 'Organization', 'name': '레드복싱'},
                  'publisher': {'@type': 'Organization', 'name': '레드복싱'},
                  'mainEntityOfPage': {'@type': 'WebPage', '@id': a['canonical']}}
        html = env.get_template('article.html').render(a=a, related=related, schema=schema)
        (out / a['url'].lstrip('/')).write_text(html, encoding='utf-8')
    # Replace only the article section in output, leaving the landing source intact.
    home = (root / 'index.html').read_text(encoding='utf-8')
    start, end = '        <!-- Articles-->', '        <!-- Branch / CTA-->'
    require(home.count(start) == home.count(end) == 1, 'Homepage article markers missing or ambiguous')
    before, rest = home.split(start)
    _, after = rest.split(end)
    cards = build_card_images(out, catalog)
    section = env.get_template('home-articles.html').render(groups=home_article_groups(catalog), cards=cards)
    home = before + start + '\n' + section + '\n\n' + end + after
    (out / 'index.html').write_text(home, encoding='utf-8')
    # Reuse the homepage entity so both pages publish the same location and hours.
    from validate import Page, validate
    graph = Page(home).schemas[0]['@graph']
    for key, chat in BRANCHES.items():
        gym = next(item for item in graph if item.get('@id') == BASE + '/#' + key)
        branch = out / 'branches' / key
        branch.mkdir(parents=True)
        (branch / 'index.html').write_text(env.get_template(f'{key}.html').render(
            key=key, chat=chat, gym=gym, schema={'@context': 'https://schema.org', **gym}), encoding='utf-8')
    listings = {}
    ordered = newest_first(catalog)
    template = env.get_template('article-list.html')
    for key in ['all', *CATEGORIES]:
        items = ordered if key == 'all' else [a for a in ordered if a['category'] == key]
        for page in listing_pages(items, key):
            url = page['url']
            listings[url] = page['articles']
            target = out / url.lstrip('/')
            if url.endswith('/'):
                target.mkdir(parents=True)
                target /= 'index.html'
            target.write_text(template.render(
                page=page, articles=page['articles'], categories=CATEGORIES, cards=cards, current=key,
                canonical=BASE + url, intro=CATEGORY_INTROS.get(key, '')), encoding='utf-8')
    (out / 'privacy').mkdir()
    (out / 'privacy/index.html').write_text(env.get_template('privacy.html').render(), encoding='utf-8')
    install_analytics(out, env, catalog, listings, legacy, manifest['protected'])
    # The QR page is standalone: keep it outside analytics and the public catalog.
    review = out / 'review' / 'hangsin'
    review.mkdir(parents=True)
    (review / 'index.html').write_text(env.get_template('review-helper.html').render(), encoding='utf-8')
    (out / 'rss.xml').write_bytes(render_feed(articles, BASE))
    for name in ['sitemap.xml', 'sitemap-pages.xml']:
        tree = ET.parse(root / name)
        existing = {node.findtext(f'{{{NS}}}loc'): node for node in tree.getroot()}
        for a in legacy:
            existing[BASE + a['url']].find(f'{{{NS}}}lastmod').text = article_lastmod(a)
        for key in BRANCHES:
            location = ET.SubElement(tree.getroot(), f'{{{NS}}}url')
            ET.SubElement(location, f'{{{NS}}}loc').text = BASE + f'/branches/{key}/'
            ET.SubElement(location, f'{{{NS}}}lastmod').text = '2026-12-23'
        for url, items in listings.items():
            if not items and url != '/articles/index.html':
                continue
            entry = ET.SubElement(tree.getroot(), f'{{{NS}}}url')
            ET.SubElement(entry, f'{{{NS}}}loc').text = BASE + url
            listing_date = article_list_lastmod(items)
            if listing_date:
                ET.SubElement(entry, f'{{{NS}}}lastmod').text = listing_date
        for a in public:
            require(a['canonical'] not in existing, f'Duplicate sitemap URL: {a["canonical"]}')
            entry = ET.SubElement(tree.getroot(), f'{{{NS}}}url')
            ET.SubElement(entry, f'{{{NS}}}loc').text = a['canonical']
            ET.SubElement(entry, f'{{{NS}}}lastmod').text = article_lastmod(a)
        ET.register_namespace('', NS)
        tree.write(out / name, encoding='utf-8', xml_declaration=True)
    (out / '.nojekyll').touch()
    validate(root, out, manifest, articles)
    print(f'PASS: {len(legacy)} legacy, {len(public)} published, {len(articles)-len(public)} drafts excluded')
    return out


if __name__ == '__main__':
    try:
        build()
    except (ValueError, yaml.YAMLError) as exc:
        print(f'BUILD FAILED: {exc}', file=sys.stderr)
        sys.exit(1)
