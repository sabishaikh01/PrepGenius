// Also animate arrivals when the browser loads the next document without a transition.
function floatOnArrival(event) {
    if (event.viewTransition || !document.referrer) return;
    if (new URL(document.referrer).origin === location.origin) {
        document.body.classList.add('page-arrival');
    }
}
window.addEventListener('PageRevealEvent' in window ? 'pagereveal' : 'pageshow', floatOnArrival);
window.addEventListener('pagehide', () => document.body.classList.remove('page-arrival'));

const coach = document.querySelector('[data-coach]');
if (coach) {
    const mode = document.querySelector('#coach-mode');
    const log = document.querySelector('#coach-log');
    const greeting = log.firstElementChild;
    const form = document.querySelector('#coach-form');
    const input = document.querySelector('#coach-input');
    const send = document.querySelector('#coach-send');
    const clear = document.querySelector('#coach-clear');
    const status = document.querySelector('#coach-status');
    const openaiHelp = document.querySelector('#coach-openai-help');
    const starters = [...coach.querySelectorAll('[data-prompt]')];
    let history = [];

    function addMessage(label, message, isUser = false) {
        const bubble = document.createElement('p');
        const author = document.createElement('strong');
        const content = document.createElement('span');
        bubble.className = isUser ? 'coach-message coach-user' : 'coach-message';
        author.textContent = label;
        for (const part of message.split(/(https:\/\/[^\s]+)/g)) {
            if (part.startsWith('https://')) {
                const link = document.createElement('a');
                link.href = part;
                link.textContent = part;
                link.target = '_blank';
                link.rel = 'noopener noreferrer';
                content.append(link);
            } else {
                content.append(document.createTextNode(part));
            }
        }
        bubble.append(author, content);
        log.append(bubble);
        log.scrollTop = log.scrollHeight;
        return bubble;
    }

    function resetChat() {
        history = [];
        log.replaceChildren(greeting);
        input.value = '';
        status.textContent = '';
    }

    mode.value = 'local';
    mode.addEventListener('change', () => {
        resetChat();
        if (openaiHelp) openaiHelp.hidden = mode.value !== 'openai';
    });
    clear.addEventListener('click', () => {
        resetChat();
        input.focus();
    });
    starters.forEach(button => button.addEventListener('click', () => {
        input.value = button.dataset.prompt;
        form.requestSubmit();
    }));

    form.addEventListener('submit', async event => {
        event.preventDefault();
        const message = input.value.trim();
        if (send.disabled || !message) return;
        const controls = [send, mode, clear, ...starters];
        controls.forEach(control => { control.disabled = true; });
        input.readOnly = true;
        const pending = addMessage('You', message, true);
        input.value = '';
        status.textContent = 'Preparing your reply…';
        const messages = [...history, {role: 'user', content: message}];
        try {
            const response = await fetch(coach.dataset.endpoint, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({mode: mode.value, messages})
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'The coach could not reply.');
            addMessage(result.mode === 'openai' ? 'OpenAI' : 'Built-in coach', result.reply);
            history = [...messages, {role: 'assistant', content: result.reply.slice(0, 6000)}].slice(-8);
            status.textContent = result.notice || '';
        } catch (error) {
            pending.remove();
            input.value = message;
            status.textContent = 'Message unsent. ' + (error instanceof TypeError ? 'Check your connection and try again.' : error.message);
        } finally {
            controls.forEach(control => { control.disabled = false; });
            input.readOnly = false;
            input.focus();
        }
    });
}

const planner = document.querySelector('[data-planner]');
if (planner) {
    const localDate = new Date();
    localDate.setDate(localDate.getDate() - (localDate.getDay() + 6) % 7);
    const week = [localDate.getFullYear(), localDate.getMonth() + 1, localDate.getDate()].join('-');
    const key = 'prepgenius-week-' + planner.dataset.planner;
    const boxes = [...planner.querySelectorAll('input[type="checkbox"]')];
    const meter = planner.querySelector('progress');
    const count = planner.querySelector('output');

    try {
        const saved = JSON.parse(localStorage.getItem(key));
        if (saved?.week === week && Array.isArray(saved.tasks)) {
            boxes.forEach(box => { box.checked = saved.tasks.includes(box.value); });
        }
    } catch {
        planner.querySelector('[data-storage-note]').textContent = 'Browser storage is unavailable. Progress lasts until you leave this page.';
    }

    function updateProgress() {
        const tasks = boxes.filter(box => box.checked).map(box => box.value);
        meter.value = tasks.length;
        count.textContent = tasks.length + ' of ' + boxes.length + ' complete';
        return tasks;
    }

    planner.addEventListener('change', () => {
        const tasks = updateProgress();
        try {
            localStorage.setItem(key, JSON.stringify({week, tasks}));
        } catch {
            planner.querySelector('[data-storage-note]').textContent = 'Browser storage is unavailable. Progress lasts until you leave this page.';
        }
    });

    updateProgress();
}

const coursePicker = document.querySelector('#course-topic');
if (coursePicker) {
    coursePicker.addEventListener('change', () => coursePicker.form.requestSubmit());
    // Also filter pages rendered from the previous cached course template.
    const selectedTopic = new URLSearchParams(location.search).get('topic');
    if (selectedTopic) {
        document.querySelectorAll('article.card').forEach((card, index) => {
            const topic = card.dataset.courseTopic ?? coursePicker.options[index]?.value;
            card.hidden = topic !== selectedTopic;
        });
    }
}

// Supply the additional links when an already-running Flask process serves a cached course page.
if (coursePicker) {
    const cards = [...document.querySelectorAll('article.card')];
    if (cards.some(card => !card.querySelector('[data-alternative]'))) {
        fetch('/static/course_options.json').then(response => {
            if (!response.ok) throw new Error('Course list unavailable');
            return response.json();
        }).then(options => {
            cards.forEach((card, index) => {
                if (card.querySelector('[data-alternative]')) return;
                const topic = card.dataset.courseTopic ?? coursePicker.options[index]?.value;
                for (const course of options[topic] || []) {
                    const row = document.createElement('p');
                    row.dataset.alternative = '';
                    const link = document.createElement('a');
                    link.className = 'btn';
                    link.href = course.url;
                    link.textContent = course.title + ' ? ' + course.provider;
                    link.target = '_blank';
                    link.rel = 'noopener noreferrer';
                    row.append(link);
                    card.append(row);
                }
            });
        }).catch(() => {});
    }
}

// The fallback selector also covers the landing template cached by a running server.
const landingHero = document.querySelector('.ocean-hero') ??
    document.querySelector('form[action="/register"]')?.closest('.grid-2')?.previousElementSibling;
if (landingHero) {
    landingHero.classList.add('ocean-hero');
    const surface = document.createElement('canvas');
    surface.className = 'ocean-surface';
    surface.setAttribute('aria-hidden', 'true');
    landingHero.prepend(surface);
    const ctx = surface.getContext('2d');
    if (ctx) {
        const motion = matchMedia('(prefers-reduced-motion: reduce)');
        const layers = ['#117489', '#188a97', '#219ea1', '#45b9ae', '#77cfc1'];
        let frame = 0;
        let elapsed = 0;
        let last = 0;
        let visible = true;
        function draw() {
            const width = surface.clientWidth;
            const height = surface.clientHeight;
            const ratio = Math.min(window.devicePixelRatio || 1, 2);
            if (!width || !height) return;
            if (surface.width !== Math.round(width * ratio) || surface.height !== Math.round(height * ratio)) {
                surface.width = Math.round(width * ratio);
                surface.height = Math.round(height * ratio);
            }
            ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
            ctx.clearRect(0, 0, width, height);
            const t = elapsed / 6500;
            layers.forEach((color, layer) => {
                function crest(x) {
                    const u = x / width;
                    return height * (.56 + layer * .075 - .19 * u
                        + .14 * Math.sin(u * 6.6 + t + layer * .48)
                        + .09 * Math.sin(u * 10.3 - t * .65 + layer * .23));
                }
                ctx.beginPath();
                ctx.moveTo(-4, crest(-4));
                for (let x = 0; x <= width + 4; x += 4) ctx.lineTo(x, crest(x));
                ctx.lineTo(width + 4, height);
                ctx.lineTo(-4, height);
                ctx.closePath();
                ctx.fillStyle = color;
                ctx.fill();
                ctx.strokeStyle = 'rgba(205,255,243,.38)';
                ctx.lineWidth = 1;
                ctx.stroke();
            });
        }
        function tick(now) {
            if (last) elapsed += Math.min(now - last, 100);
            last = now;
            draw();
            frame = requestAnimationFrame(tick);
        }
        function refresh() {
            cancelAnimationFrame(frame);
            last = 0;
            draw();
            if (visible && !document.hidden && !motion.matches) frame = requestAnimationFrame(tick);
        }
        new ResizeObserver(refresh).observe(landingHero);
        new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; refresh(); }).observe(landingHero);
        motion.addEventListener('change', refresh);
        document.addEventListener('visibilitychange', refresh);
        refresh();
    }
}
const activeNavLink = Array.from(document.querySelectorAll('.navbar a[href]'))
    .find(link => link.pathname === location.pathname);
if (activeNavLink) {
    activeNavLink.setAttribute('aria-current', 'page');
    const underline = document.createElement('span');
    underline.className = 'nav-current-line';
    underline.setAttribute('aria-hidden', 'true');
    activeNavLink.append(underline);

    // Position the destination before the browser captures its transition frame.
    const strip = activeNavLink.parentElement;
    if (strip.scrollWidth > strip.clientWidth) {
        const left = activeNavLink.getBoundingClientRect().left - strip.getBoundingClientRect().left;
        if (left < 0) strip.scrollLeft += left;
        else if (left + activeNavLink.offsetWidth > strip.clientWidth) {
            strip.scrollLeft += left + activeNavLink.offsetWidth - strip.clientWidth;
        }
    }

    const previousURL = document.referrer && new URL(document.referrer);
    if (previousURL && previousURL.origin === location.origin &&
        !matchMedia('(prefers-reduced-motion: reduce)').matches) {
        const previousLink = Array.from(strip.querySelectorAll('a[href]'))
            .find(link => link.pathname === previousURL.pathname);
        if (previousLink && previousLink !== activeNavLink) {
            const from = previousLink.getBoundingClientRect();
            const to = activeNavLink.getBoundingClientRect();
            const distanceX = from.left - to.left;
            const distanceY = from.top - to.top;
            if (underline.offsetWidth > 0) {
                const startScale = Math.max(1, from.width - 20) / underline.offsetWidth;
                underline.animate([
                    { transform: 'translate(' + distanceX + 'px, ' + distanceY + 'px) scaleX(' + startScale + ')' },
                    { transform: 'none' }
                ], { duration: 620, easing: 'ease-out' });
            }
        }
    }
}
