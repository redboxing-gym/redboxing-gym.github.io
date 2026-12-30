(() => {
    'use strict';
    const draft = document.querySelector('#review-draft');
    const status = document.querySelector('#review-status');
    const inputStatus = document.querySelector('#review-input-status');
    const intros = ['레드복싱 행신점에서 운동했어요.', '레드복싱 행신점에서 운동한 경험을 남겨요.'];
    let variation = 0;

    function generate(regenerate) {
        const topics = [...document.querySelectorAll('[data-topic]:checked')].map(input => input.dataset.topic);
        const points = [...document.querySelectorAll('[data-point]:checked')].map(input => input.dataset.point);
        const details = ['#review-good', '#review-bad'].map(id => document.querySelector(id).value.trim());
        if (!topics.length && !points.length && !details.some(Boolean)) {
            const message = '실제로 경험한 항목을 고르거나 기억에 남는 점을 적어 주세요.';
            (regenerate ? status : inputStatus).textContent = message;
            return;
        }
        if (draft.value.trim() && !window.confirm('현재 초안을 새 초안으로 바꿀까요?')) return;
        const sentences = [...new Set([...topics, ...points])];
        draft.value = [intros[variation % intros.length] + (sentences.length ? ' ' + sentences.join(' ') : ''),
            ...details.filter(Boolean)].join('\n\n');
        variation += 1;
        inputStatus.textContent = '';
        status.textContent = '초안을 만들었어요. 실제 경험에 맞게 수정해 주세요.';
        draft.focus();
    }

    document.querySelector('#review-generate').addEventListener('click', () => generate(false));
    document.querySelector('#review-regenerate').addEventListener('click', () => generate(true));
    document.querySelector('#review-copy').addEventListener('click', async () => {
        if (!draft.value.trim()) {
            status.textContent = '복사할 후기를 먼저 작성해 주세요.';
            draft.focus();
            return;
        }
        try {
            await navigator.clipboard.writeText(draft.value);
            status.textContent = '후기를 복사했어요. 플랫폼에서 붙여넣어 주세요.';
        } catch {
            draft.focus();
            draft.select();
            status.textContent = '자동 복사를 사용할 수 없어요. 선택된 내용을 복사해 주세요.';
        }
    });
})();
