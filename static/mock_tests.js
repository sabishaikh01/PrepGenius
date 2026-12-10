(() => {
    const form = document.getElementById('mock-form');
    const status = document.getElementById('mock-save-status');
    const clock = document.querySelector('[data-mock-time]');
    const end = Date.now() + Number(clock.dataset.mockTime) * 1000;
    const saveURL = new URL(form.getAttribute('action'), document.baseURI);
    const resultURL = new URL(saveURL);
    const attempt = form.elements.namedItem('attempt').value;
    const token = form.elements.namedItem('token').value;
    resultURL.searchParams.set('attempt', attempt);

    const timer = window.setInterval(() => {
        const seconds = Math.max(0, Math.ceil((end - Date.now()) / 1000));
        clock.textContent = Math.floor(seconds / 60) + ':' + String(seconds % 60).padStart(2, '0');
        if (seconds === 0) {
            clearInterval(timer);
            window.location.replace(resultURL.href);
        }
    }, 250);

    let pending = Promise.resolve();
    let changes = 0;
    let saveFailed = false;
    status.textContent = 'Answers save automatically as you choose them.';
    form.addEventListener('change', event => {
        const radio = event.target;
        if (!radio.matches('input[type=radio]')) return;
        changes += 1;
        status.textContent = 'Saving answer…';
        const body = new URLSearchParams({
            action: 'save_choice', token, attempt, index: radio.dataset.index, choice: radio.value
        });
        pending = pending.then(async () => {
            try {
                const response = await fetch(saveURL, { method: 'POST', body });
                if (!response.ok) throw new Error();
                const result = await response.json();
                if (result.finished) window.location.replace(result.url);
            } catch {
                saveFailed = true;
            } finally {
                changes -= 1;
                if (changes === 0) {
                    status.textContent = saveFailed
                        ? 'An answer could not be saved. Use Save progress to retry.'
                        : 'Answers saved.';
                }
            }
        });
    });
})();
