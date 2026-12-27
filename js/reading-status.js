(() => {
    'use strict';
    const prefix = 'rb:article-read:';
    const articlePath = /^\/articles\/(?!index\.html$)[a-z0-9-]+\.html$/;

    function renderCards() {
        for (const card of document.querySelectorAll('a.article-card')) {
            const url = new URL(card.href);
            if (url.origin !== location.origin || !articlePath.test(url.pathname)) continue;
            const read = localStorage.getItem(prefix + url.pathname) === '1';
            let badge = card.querySelector('.article-reading-status');
            if (!badge) {
                badge = document.createElement('span');
                badge.className = 'article-reading-status';
                (card.querySelector('.article-card-body') || card).append(badge);
            }
            badge.textContent = read ? '읽음' : '읽지 않음';
            badge.classList.toggle('is-read', read);
        }
    }

    try {
        renderCards();
        window.addEventListener('pageshow', render);
        window.addEventListener('storage', event => {
            if (event.key === null || event.key.startsWith(prefix)) render();
        });
        const body = document.querySelector('article.article-body');
        if (!body || !articlePath.test(location.pathname)) return;
        const key = prefix + location.pathname;
        localStorage.setItem(key, '1');
        const button = document.createElement('button');
        button.type = 'button';
        button.className = 'article-reading-toggle';
        const update = () => {
            const read = localStorage.getItem(key) === '1';
            button.textContent = read ? '읽지 않음으로 표시' : '읽음으로 표시';
        };
        update();
        body.insertBefore(button, body.querySelector('.article-bottom-cta'));
        button.addEventListener('click', () => {
            try {
                if (localStorage.getItem(key) === '1') localStorage.removeItem(key);
                else localStorage.setItem(key, '1');
                update();
            } catch {
                button.textContent = '읽기 상태를 저장할 수 없습니다';
            }
        });
        window.addEventListener('pageshow', update);
        window.addEventListener('storage', event => {
            if (event.key === key || event.key === null) update();
        });
    } catch {
        // Reading status is optional when browser storage is unavailable.
    }

    function render() {
        try { renderCards(); } catch { /* Browser storage is unavailable. */ }
    }
})();
