(() => {
    'use strict';
    const mode = 'OPT_IN';
    const optOutReviewed = false;
    // pending blocks analytics. Use separate or documented only after legal review.
    const transfer = 'separate';
    const separate = transfer === 'separate';
    const version = separate ? '4-separate' : '2-' + transfer;
    const key = 'rb-consent';
    const lifetime = 180 * 86400000;
    const disable = 'ga-disable-G-TTYZSXEX6V';
    const panel = document.querySelector('#rb-panel');
    const settings = document.querySelector('#rb-settings');
    const status = document.querySelector('#rb-status');
    const stopCookies = () => {
        for (const pair of document.cookie.split(';')) {
            const name = pair.trim().split('=')[0];
            if (!/^_ga(?:_[\w-]+)?$/.test(name)) continue;
            for (const domain of ['', '; Domain=' + location.hostname]) {
                document.cookie = name + '=; Max-Age=0; Path=/' + domain;
            }
        }
    };
    window[disable] = true;
    if (!panel || !settings || !status) return;
    const permission = document.querySelector('#rb-transfer');
    const allow = panel.querySelector('[data-choice=yes]');
    if (!permission || !allow) return;
    permission.parentElement.hidden = !separate;
    const approved = transfer === 'documented' || separate;
    // No consent prompt or preference storage while analytics is suspended.
    if (!approved) {
        try { stopCookies(); } catch { /* Cookies disabled. */ }
        panel.querySelector('p').textContent = '현재 방문 분석을 사용하지 않습니다.';
        status.textContent = '분석 꺼짐';
        allow.disabled = true;
        allow.hidden = true;
        panel.querySelector('[data-choice=no]').hidden = true;
        const close = panel.querySelector('#rb-close');
        close.hidden = false;
        settings.hidden = false;
        settings.addEventListener('click', () => {
            panel.hidden = false;
            settings.setAttribute('aria-expanded', 'true');
            close.focus({preventScroll: true});
        });
        close.addEventListener('click', () => {
            panel.hidden = true;
            settings.setAttribute('aria-expanded', 'false');
            settings.focus({preventScroll: true});
        });
        panel.addEventListener('keydown', e => { if (e.key === 'Escape') close.click(); });
        return;
    }
    let collection;
    let offerSelectAll = false;
    if (separate) {
        const label = permission.parentElement;
        panel.querySelector('p').textContent =
            '방문 통계와 서비스 개선을 위해 두 항목에 동의하면 Google Analytics를 사용합니다. 거부해도 이용에 제한이 없습니다.';
        label.replaceChildren(permission, ' [선택] 개인정보 국외 이전 동의');
        label.before(document.createElement('label'));
        const first = label.previousElementSibling;
        collection = document.createElement('input');
        collection.type = 'checkbox';
        collection.id = 'rb-collection';
        first.append(collection, ' [선택] 개인정보 수집·이용 동의');
        for (const [item, section] of [[first, 'collection'], [label, 'transfer']]) {
            const row = document.createElement('div');
            row.className = 'rb-consent-row';
            const link = document.createElement('a');
            link.href = '/privacy/#' + section;
            link.target = '_blank';
            link.rel = 'noopener';
            link.textContent = '상세';
            link.setAttribute('aria-label', item.textContent.trim() + ' 상세 (새 창)');
            item.before(row);
            row.append(item, link);
        }
        allow.textContent = '선택 동의';
    }
    const auto = mode === 'OPT_OUT' && optOutReviewed && transfer === 'documented';
    const valid = mode === 'OPT_IN' || auto;
    let running = false, timer, expires = 0;
    function show(open) {
        panel.hidden = !open;
        settings.setAttribute('aria-expanded', String(open));
        document.body.classList.toggle('rb-open', open);
    }
    function consent(command, analytics_storage) {
        function queue() { window.dataLayer.push(arguments); }
        queue('consent', command, {analytics_storage, ad_storage: 'denied',
            ad_user_data: 'denied', ad_personalization: 'denied'});
    }
    function start() {
        if (running) return;
        const {path, rbCategory} = document.querySelector('script[data-path]').dataset;
        const clean = new URL(path, location.origin);
        for (const [name, value] of new URLSearchParams(location.search)) {
            if (/^utm_(source|medium|campaign|content|id|term)$/.test(name)
                && /^[a-zA-Z][a-zA-Z0-9_-]{0,63}$/.test(value) && !/(?:\d[-_]*){7}/.test(value)) {
                clean.searchParams.set(name, value);
            }
        }
        window.dataLayer = window.dataLayer || [];
        window.dataLayer.push({rb_location: clean.href,
            rb_referrer: document.referrer && new URL(document.referrer).origin + '/',
            rb_category: rbCategory || undefined});
        consent('default', 'denied');
        consent('update', 'granted');
        running = true;
        window[disable] = false;
        window.dataLayer.push({'gtm.start': Date.now(), event: 'gtm.js'});
        const tag = document.createElement('script');
        tag.async = true;
        tag.src = 'https://www.googletagmanager.com/gtm.js?id=GTM-K9GNFZK6';
        document.head.append(tag);
        window.dispatchEvent(new Event('rb:allowed'));
    }
    function stop() {
        window[disable] = true;
        const loaded = running;
        running = false;
        try {
            if (loaded) consent('update', 'denied');
        } finally {
            try { stopCookies(); } catch { /* Browser blocks cookie access. */ }
            if (loaded) location.reload();
        }
    }
    function refresh() {
        clearTimeout(timer);
        expires = 0;
        let state = 'unset';
        try {
            const raw = localStorage.getItem(key);
            if (raw !== null) {
                const [revision, choice, until, ...rest] = raw.split(':');
                expires = Number(until);
                if (revision === version && !rest.length && ['yes', 'no'].includes(choice)
                    && Number.isSafeInteger(expires) && expires > Date.now() && expires <= Date.now() + lifetime) {
                    state = choice;
                    timer = setTimeout(refresh, Math.min(86400000, expires - Date.now()));
                } else {
                    state = 'expired';
                    localStorage.setItem(key, 'expired');
                }
            }
        } catch { state = 'blocked'; }
        if (!valid) state = 'blocked';
        const enabled = approved && (state === 'yes' || (auto && state === 'unset'));
        permission.checked = separate && enabled;
        if (separate) {
            collection.checked = enabled;
            offerSelectAll = !enabled;
            allow.textContent = offerSelectAll ? '모두 동의' : '선택 동의';
        }
        status.textContent = state === 'blocked' ? '저장 불가 · 분석 중지' :
            state === 'yes' ? '허용됨' : state === 'no' ? '거부됨' :
            enabled ? '분석 중 · 거부 가능' : '선택 전 · 분석 꺼짐';
        allow.disabled = !approved || state === 'blocked';
        panel.querySelector('[data-choice=no]').textContent = enabled ? '거부·철회' : '거부';
        show(approved && !['yes', 'no'].includes(state));
        if (enabled) start();
        else stop();
    }
    window.rbCanMeasure = () => running && !window[disable] && (!expires || Date.now() < expires);
    settings.hidden = false;
    settings.addEventListener('click', () => {
        show(true);
        panel.focus({preventScroll: true});
    });
    panel.addEventListener('keydown', e => {
        if (e.key === 'Escape') {
            show(false);
            settings.focus();
        }
    });
    if (separate) {
        for (const box of [collection, permission]) {
            box.addEventListener('change', () => {
                offerSelectAll = false;
                allow.textContent = '선택 동의';
                if (running && !box.checked) panel.querySelector('[data-choice=no]').click();
            });
        }
    }
    panel.addEventListener('click', e => {
        const choice = e.target.dataset.choice;
        if (!['yes', 'no'].includes(choice)) return;
        if (choice === 'yes' && (allow.disabled || !approved || !valid)) return;
        if (choice === 'yes' && separate && offerSelectAll) {
            collection.checked = true;
            permission.checked = true;
            offerSelectAll = false;
            allow.textContent = '선택 동의';
            status.textContent = '두 항목을 확인한 뒤 선택 동의를 눌러 주세요.';
            return;
        }
        if (choice === 'yes' && separate && (!collection.checked || !permission.checked)) {
            status.textContent = '두 항목에 모두 동의해야 분석이 시작됩니다.';
            (collection.checked ? permission : collection).focus();
            return;
        }
        try {
            const value = [version, choice, Date.now() + lifetime].join(':');
            localStorage.setItem(key, value);
            if (localStorage.getItem(key) !== value) throw Error();
        } catch {
            status.textContent = '저장 불가 · 분석 중지';
            try { localStorage.removeItem(key); } catch { /* unavailable */ }
            stop();
            if (choice === 'no') show(false);
            return;
        }
        refresh();
    });
    window.addEventListener('storage', e => { if (!e.key || e.key === key) refresh(); });
    window.addEventListener('pageshow', e => { if (e.persisted) refresh(); });
    document.addEventListener('visibilitychange', () => {
        if (document.hidden) return;
        // Preserve an unfinished selection when returning from a notice in a new tab.
        if (separate && !running && !panel.hidden) return;
        refresh();
    });
    refresh();
    if (!panel.hidden) document.body.classList.add('rb-welcome');
})();
