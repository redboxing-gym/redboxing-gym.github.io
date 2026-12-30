(() => {
    'use strict';
    const draft = document.querySelector('#review-draft');
    const status = document.querySelector('#review-status');
    const inputStatus = document.querySelector('#review-input-status');
    const intros = ['레드복싱 행신점에서 운동했어요.', '레드복싱 행신점에서 운동한 경험을 남겨요.'];
    const weightLoss = document.querySelector('#review-weight-loss');
    const weightFields = document.querySelector('#review-weight-fields');
    const months = document.querySelector('#review-months');
    const kilos = document.querySelector('#review-kilos');
    let previous = '';
    const pick = options => options[Math.floor(Math.random() * options.length)];
    const sentence = value => pick(value.split('|'));

    weightLoss.addEventListener('change', () => {
        weightFields.hidden = !weightLoss.checked;
        if (!weightLoss.checked) return;
        const exampleMonths = 1 + Math.floor(Math.random() * 6);
        const rate = 8 + Math.floor(Math.random() * 5);
        document.querySelector('#review-weight-example').textContent =
            `입력 형식 예시 · ${exampleMonths}개월 만에 ${(exampleMonths * rate / 10).toFixed(1)}kg 감량`;
    });

    function weightSentence() {
        if (!weightLoss.checked) return '';
        const period = months.valueAsNumber;
        const amount = kilos.valueAsNumber;
        if (months.validity.valid && kilos.validity.valid && period > 0 && amount > 0) {
            return pick([
                `운동을 시작하고 ${period}개월 만에 ${amount}kg 감량했어요.`,
                `체중을 기록해 보니 ${period}개월 동안 ${amount}kg 줄었어요.`
            ]);
        }
        return pick(['운동하는 동안 체중이 줄었어요.', '운동을 이어가면서 감량을 경험했어요.']);
    }

    function generate(regenerate) {
        const topics = [...document.querySelectorAll('[data-topic]:checked')].map(input => input.dataset.topic);
        const points = [...document.querySelectorAll('[data-point]:checked')].map(input => input.dataset.point);
        const details = ['#review-good', '#review-bad'].map(id => document.querySelector(id).value.trim());
        if (!topics.length && !points.length && !details.some(Boolean) && !weightLoss.checked) {
            const message = '실제로 경험한 항목을 고르거나 기억에 남는 점을 적어 주세요.';
            (regenerate ? status : inputStatus).textContent = message;
            return;
        }
        if (draft.value.trim() && !window.confirm('현재 초안을 새 초안으로 바꿀까요?')) return;
        const compose = () => {
            const sentences = [...new Set([...topics.map(sentence), weightSentence(), ...points.map(sentence)])]
                .filter(Boolean);
            return [[pick(intros), ...sentences].join(' '), ...details.filter(Boolean)].join('\n\n');
        };
        let generated = compose();
        for (let attempt = 0; generated === previous && attempt < 5; attempt += 1) {
            generated = compose();
        }
        draft.value = generated;
        previous = generated;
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
