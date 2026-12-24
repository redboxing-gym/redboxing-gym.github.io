function startRedBoxingAnalytics(grant) {
    if (!window.rbCanMeasure?.()) return;
    'use strict';
    // The build replaces this marker using only the public catalog.
    const pages = /* PUBLIC_PAGES */{};
    const path = document.querySelector('script[data-path][data-rb-category]')?.dataset.path;
    const page = pages[path];
    if (!page || window.rbAnalyticsInstalled) return;
    window.rbAnalyticsInstalled = true;

    // GTM version 1 variables use the most recent top-level value, even
    // across events. Explicit undefined clears optional fields without hits.
    const optional = ['button_location', 'button_text', 'destination_type', 'destination_path',
        'article_slug', 'article_title', 'article_category', 'target_category',
        'scroll_percent', 'active_seconds', 'detail_id'];
    const empty = Object.fromEntries(optional.map(key => [key, undefined]));
    function send(event, fields) {
        if (!window.rbCanMeasure()) return;
        try {
            window.dataLayer.push({...empty, event, branch: 'common', page_path: path, ...page, ...fields});
        } catch {
            // Analytics is optional. Never cancel, replay or wait for navigation.
        }
    }

    const locations = [
        ['.mobile-cta-bar', 'floating'], ['.article-related-panel', 'related_articles'],
        ['.article-bottom-cta', 'article_cta'], ['.article-cta-panel', 'article_sidebar'],
        ['.hero,.masthead,.article-hero', 'hero'], ['header,#sidebar-wrapper', 'header'],
        ['footer', 'footer'], ['#price', 'price'], ['#contact,#visit', 'directions'],
        ['[data-home-articles]', 'home_articles'], ['.article-pages', 'pagination']
    ];
    const channels = new Map([
        ['tel:031-972-8899', ['phone', 'hangsin', '전화 상담']],
        ['tel:02-2274-6474', ['phone', 'euljiro', '전화 상담']],
        ['https://open.kakao.com/o/s6yotGwi', ['kakao', 'hangsin', '카카오톡 문의']],
        ['https://open.kakao.com/o/s1u2GCbi', ['kakao', 'euljiro', '카카오톡 문의']],
        ['https://www.instagram.com/redboxing_ilsan/', ['social', 'hangsin', '인스타그램']],
        ['https://www.instagram.com/redboxing_euljiro/', ['social', 'euljiro', '인스타그램']]
    ]);
    const inquiries = new Map([
        ['trial', '체험 문의'], ['now', '지금 문의하기'], ['branch', '지점 문의']
    ]);
    const sections = new Map([
        ['#price', '이용안내'], ['#contact', '오시는 길'], ['#articles', '복싱 가이드'],
        ['#about', '소개'], ['#facility', '시설'], ['#program', '프로그램'],
        ['#training', '수업·시설'], ['#visit', '운영시간·위치'], ['#faq', 'FAQ']
    ]);

    function link(a) {
        if (URL.canParse && !URL.canParse(a.href)) return;
        const url = new URL(a.href);
        const {origin, pathname, hash} = url;
        const button_location = locations.find(([selector]) => a.closest(selector))?.[1] || 'body';
        function click(type, button_text, extra = {}, event = type + '_click') {
            send(event, {button_location, button_text, destination_type: type, ...extra});
        }
        const channel = channels.get(url.protocol === 'tel:' ? 'tel:' + pathname : origin + pathname);
        if (page.page_type === 'privacy') return;
        if (channel) {
            const [type, branch, label] = channel;
            const cta = page.page_type === 'article' && ['phone', 'kakao'].includes(type)
                && ['article_cta', 'article_sidebar'].includes(button_location);
            return click(type, label, {branch}, cta ? 'article_cta_click' : type + '_click');
        }
        if (origin === 'https://map.naver.com') {
            const place = pathname.match(/\/place\/(1794325237|1615408718)\/?$/);
            if (place) click('map', '네이버 지도', {branch: place[1] === '1794325237' ? 'hangsin' : 'euljiro'});
            return;
        }
        if (origin !== location.origin && origin !== 'https://redboxing-gym.github.io') return;
        if (pathname === '/rss.xml') return click('rss', 'RSS 구독', {destination_path: pathname});
        const dest = pathname === '/articles/' ? '/articles/index.html'
            : pages[pathname] ? pathname : pathname.replace(/index\.html$/, '');
        const target = pages[dest];
        if (!target || target.page_type === 'privacy') return;
        const info = {destination_path: dest};
        if (sections.has(hash)) {
            info.destination_path += hash;
            const inquiry = inquiries.get(a.dataset.contact);
            if (inquiry) return click('contact', inquiry, info);
            return click('section', sections.get(hash), info);
        }
        if (hash || a.matches('.menu-toggle')) return;
        if (target.page_type === 'branch') return click('branch', '지점 상세', {...info, branch: target.branch});
        if (target.page_type === 'article') {
            // Keep source identity when navigating between articles.
            if (page.page_type !== 'article') {
                const {article_title, article_slug, article_category} = target;
                Object.assign(info, {article_title, article_slug, article_category});
            }
            return button_location === 'related_articles'
                ? click('article', '관련 글', info, 'related_article_click')
                : click('article', '아티클 보기', info);
        }
        if (a.hasAttribute('data-category')) {
            return click('category', '카테고리 선택', {...info, target_category: target.article_category || 'all'});
        }
        if (target.page_type === 'landing') return click('home', '홈', info);
        click('article_list', button_location === 'pagination' ? '목록 페이지 이동' : '전체 글 보기', info);
    }

    // Bubble after the carousel's swipe suppression. Modals stop propagation,
    // so listen separately in capture for those controls only.
    document.addEventListener('click', e => {
        const a = e.target.closest('a[href]');
        if (a && !e.defaultPrevented) link(a);
    });
    const details = new Set(['beginner', 'diet', 'fitness', 'mitt', 'gymGallery',
        'stressGallery', 'privateGallery', 'freetimeGallery']);
    document.addEventListener('click', e => {
        const id = e.target.closest('[data-modal-target]')?.dataset.modalTarget.slice(1, -5);
        if (details.has(id)) send('detail_click', {button_location: 'body', detail_id: id,
            destination_type: 'modal', button_text: id.endsWith('Gallery') ? '시설 사진' : '프로그램 상세'});
    }, true);
    document.addEventListener('rb:category', e => {
        const key = e.detail;
        if (pages['/articles/' + key + '/']?.page_type === 'category') {
            send('category_click', {target_category: key, button_location: 'home_articles',
                destination_type: 'category', button_text: '카테고리 선택'});
        }
    });

    const body = document.querySelector('article.article-body');
    if (!body || page.page_type !== 'article') return;
    const range = document.createRange();
    range.selectNodeContents(body);
    const cta = body.querySelector('.article-bottom-cta');
    if (cta) range.setEndBefore(cta);
    const required = Math.max(15, Math.ceil(range.toString().replace(/\s/g, '').length / 20));
    const floating = document.querySelector('.mobile-cta-bar');
    const steps = [25, 50, 75, 90];
    // When consent starts mid-page, count only subsequent threshold crossings.
    let baseline = !!grant, reachedEnd = false;
    let last = performance.now(), interaction = last, active = 0, visible = false, complete = false;
    function measure() {
        if (complete) return;
        const now = performance.now();
        const previous = last;
        last = now;
        const rect = body.getBoundingClientRect();
        const bottom = cta ? cta.getBoundingClientRect().top - parseFloat(getComputedStyle(cta).marginTop) : rect.bottom;
        const bar = floating?.getBoundingClientRect();
        const edge = bar?.height ? Math.min(innerHeight, bar.top) : innerHeight;
        const height = bottom - rect.top;
        const wasVisible = visible;
        visible = !document.hidden && document.hasFocus() && height > 0 && bottom > 0 && rect.top < edge;
        if (!visible && !baseline) return;
        if (wasVisible && now - interaction <= 30000) active += Math.min(1250, now - previous);
        const percent = 100 * (edge - rect.top) / height;
        if (baseline) {
            while (steps.length && percent >= steps[0]) steps.shift();
            baseline = false;
            return;
        }
        while (steps.length && percent >= steps[0]) {
            const scroll_percent = steps.shift();
            send('article_scroll', {scroll_percent});
            if (scroll_percent === 90) reachedEnd = true;
        }
        if (!complete && reachedEnd && active >= required * 1000) {
            complete = true;
            send('article_read_complete', {active_seconds: Math.floor(active / 1000)});
            clearInterval(timer);
        }
    }
    const timer = setInterval(measure, 1000);
    for (const name of ['scroll', 'pointerdown', 'keydown', 'focus']) {
        window.addEventListener(name, () => {
            if (complete) return;
            measure();
            interaction = performance.now();
        }, {passive: true});
    }
    window.addEventListener('blur', () => { visible = false; });
    document.addEventListener('visibilitychange', () => { visible = false; });
    window.addEventListener('resize', measure);
    measure();
}
window.addEventListener('rb:allowed', startRedBoxingAnalytics);
startRedBoxingAnalytics();
