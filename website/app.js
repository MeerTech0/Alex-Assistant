const DOWNLOAD_URL = 'https://github.com/MeerTech0/Alex-Assistant/releases/latest/download/AlexAI-Setup.exe';
const FALLBACK_HASH = '6e278043dec736dc1467402278ad0813dd9e378fed92c74f321d59845707b808';
const REPO_URL = 'https://github.com/MeerTech0/Alex-Assistant';
let currentRelease = null;
let toastTimer;

const icon = (name, className = '') => `<svg class="icon ${className}" aria-hidden="true"><use href="#i-${name}"></use></svg>`;
const waveIcon = () => '<span class="eyebrow-bars" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>';
const brandMark = () => '<span class="brand-mark" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>';

const sprite = `
<svg class="svg-sprite" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
  <symbol id="i-arrow" viewBox="0 0 24 24"><path d="M5 12h14M13 6l6 6-6 6"/></symbol>
  <symbol id="i-external" viewBox="0 0 24 24"><path d="M14 5h5v5M19 5l-8 8M18 13v5a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></symbol>
  <symbol id="i-download" viewBox="0 0 24 24"><path d="M12 3v12m-5-5 5 5 5-5M5 20h14"/></symbol>
  <symbol id="i-mic" viewBox="0 0 24 24"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3M9 21h6"/></symbol>
  <symbol id="i-keyboard" viewBox="0 0 24 24"><rect x="3" y="6" width="18" height="12" rx="2"/><path d="M7 10h.01M11 10h.01M15 10h.01M18 10h.01M7 14h10"/></symbol>
  <symbol id="i-monitor" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4"/></symbol>
  <symbol id="i-volume" viewBox="0 0 24 24"><path d="M5 10v4h4l5 4V6l-5 4H5zM17 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12"/></symbol>
  <symbol id="i-windows" viewBox="0 0 24 24"><path d="M3 5.5 10.5 4v7H3V5.5zM13.5 3.5 21 2v9h-7.5v-7.5zM3 13h7.5v7L3 18.5V13zM13.5 13H21v9l-7.5-1.5V13z"/></symbol>
  <symbol id="i-shield" viewBox="0 0 24 24"><path d="M12 3 4.5 6v5.5c0 4.7 3.1 7.9 7.5 9.5 4.4-1.6 7.5-4.8 7.5-9.5V6L12 3z"/><path d="m8.5 12 2.2 2.2 4.8-5"/></symbol>
  <symbol id="i-key" viewBox="0 0 24 24"><circle cx="8" cy="15" r="4"/><path d="m11 12 8-8M16 7l2 2M14 9l2 2"/></symbol>
  <symbol id="i-lock" viewBox="0 0 24 24"><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3"/></symbol>
  <symbol id="i-spark" viewBox="0 0 24 24"><path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16z"/></symbol>
  <symbol id="i-cpu" viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3M10 10h4v4h-4z"/></symbol>
  <symbol id="i-check" viewBox="0 0 24 24"><path d="m5 12 4.5 4.5L19 7"/></symbol>
  <symbol id="i-copy" viewBox="0 0 24 24"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/></symbol>
  <symbol id="i-menu" viewBox="0 0 24 24"><path d="M5 8h14M5 16h14"/></symbol>
  <symbol id="i-x" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></symbol>
  <symbol id="i-globe" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a15 15 0 0 1 0 18M12 3a15 15 0 0 0 0 18"/></symbol>
  <symbol id="i-power" viewBox="0 0 24 24"><path d="M12 3v9M6.2 6.2a8 8 0 1 0 11.6 0"/></symbol>
  <symbol id="i-clock" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></symbol>
  <symbol id="i-code" viewBox="0 0 24 24"><path d="m8 7-5 5 5 5M16 7l5 5-5 5M14 4l-4 16"/></symbol>
  <symbol id="i-file" viewBox="0 0 24 24"><path d="M6 3h8l4 4v14H6V3zM14 3v5h5M9 13h6M9 17h5"/></symbol>
  <symbol id="i-terminal" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="m7 9 3 3-3 3M13 15h4"/></symbol>
  <symbol id="i-layers" viewBox="0 0 24 24"><path d="m12 3 9 5-9 5-9-5 9-5zM3 12l9 5 9-5M3 16l9 5 9-5"/></symbol>
  <symbol id="i-search" viewBox="0 0 24 24"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></symbol>
  <symbol id="i-sliders" viewBox="0 0 24 24"><path d="M4 7h8M16 7h4M4 17h3M11 17h9"/><circle cx="14" cy="7" r="2"/><circle cx="9" cy="17" r="2"/></symbol>
  <symbol id="i-pause" viewBox="0 0 24 24"><path d="M9 7v10M15 7v10"/></symbol>
  <symbol id="i-refresh" viewBox="0 0 24 24"><path d="M20 7v5h-5M4 17v-5h5M6.1 8a7 7 0 0 1 11.4-1L20 12M4 12l2.5 5a7 7 0 0 0 11.4-1"/></symbol>
  <symbol id="i-info" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7h.01"/></symbol>
  <symbol id="i-eye" viewBox="0 0 24 24"><path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12z"/><circle cx="12" cy="12" r="2.5"/></symbol>
  <symbol id="i-trash" viewBox="0 0 24 24"><path d="M4 7h16M9 7V4h6v3M7 7l1 14h8l1-14M10 11v6M14 11v6"/></symbol>
  <symbol id="i-github" viewBox="0 0 24 24"><path d="M15 22v-3.9c.04-1-.35-1.75-.83-2.1 2.75-.3 5.64-1.35 5.64-6.1a4.8 4.8 0 0 0-1.27-3.33 4.45 4.45 0 0 0-.12-3.28s-1.04-.33-3.4 1.27a11.8 11.8 0 0 0-6.18 0C6.48 2.96 5.44 3.29 5.44 3.29a4.45 4.45 0 0 0-.12 3.28A4.8 4.8 0 0 0 4.05 9.9c0 4.74 2.88 5.8 5.63 6.1-.44.36-.8 1.02-.8 2.1V22M8.5 19c-3 .92-3-1.5-4.2-2"/></symbol>
</svg>`;

const navItems = [
  ['features', 'Features', '/features'],
  ['commands', 'Commands', '/#commands'],
  ['security', 'Security', '/security'],
  ['faq', 'FAQ', '/#faq'],
  ['download', 'Download', '/download'],
];

class AlexHeader extends HTMLElement {
  connectedCallback() {
    const page = document.body.dataset.page || '';
    const links = navItems.map(([id, label, href]) => `<a href="${href}" ${page === id ? 'aria-current="page"' : ''}>${label}</a>`).join('');
    this.innerHTML = `
      <header class="site-header" id="site-header">
        <nav class="nav-shell" aria-label="Primary navigation">
          <a class="brand" href="/" aria-label="Alex AI home">${brandMark()}<span>alex</span><small>/ AI</small></a>
          <div class="nav-links">${links}</div>
          <div class="nav-actions">
            <a class="nav-github" href="${REPO_URL}" target="_blank" rel="noopener noreferrer">GitHub</a>
            <a class="button button-primary nav-cta" data-download href="${DOWNLOAD_URL}">Download free</a>
          </div>
          <button class="nav-toggle" type="button" aria-label="Open navigation" aria-expanded="false" aria-controls="mobile-menu">${icon('menu')}</button>
        </nav>
      </header>
      <nav class="mobile-menu" id="mobile-menu" aria-label="Mobile navigation">${links}<a class="mobile-github" href="${REPO_URL}" target="_blank" rel="noopener noreferrer">View on GitHub ${icon('external')}</a></nav>`;

    const header = this.querySelector('.site-header');
    const toggle = this.querySelector('.nav-toggle');
    const menu = this.querySelector('.mobile-menu');
    const updateHeader = () => header.classList.toggle('is-scrolled', window.scrollY > 20);
    const closeMenu = (returnFocus = false) => {
      menu.classList.remove('is-open');
      toggle.setAttribute('aria-expanded', 'false');
      toggle.setAttribute('aria-label', 'Open navigation');
      toggle.innerHTML = icon('menu');
      document.body.classList.remove('menu-open');
      if (returnFocus) toggle.focus();
    };
    toggle.addEventListener('click', event => {
      event.stopPropagation();
      const open = toggle.getAttribute('aria-expanded') !== 'true';
      if (!open) return closeMenu();
      menu.classList.add('is-open');
      toggle.setAttribute('aria-expanded', 'true');
      toggle.setAttribute('aria-label', 'Close navigation');
      toggle.innerHTML = icon('x');
      document.body.classList.add('menu-open');
      menu.querySelector('a')?.focus();
    });
    menu.addEventListener('click', event => { if (event.target.closest('a')) closeMenu(); });
    document.addEventListener('keydown', event => { if (event.key === 'Escape' && menu.classList.contains('is-open')) closeMenu(true); });
    document.addEventListener('click', event => { if (menu.classList.contains('is-open') && !this.contains(event.target)) closeMenu(); });
    window.addEventListener('resize', () => { if (window.innerWidth > 900) closeMenu(); }, { passive: true });
    window.addEventListener('scroll', updateHeader, { passive: true });
    updateHeader();
  }
}

class AlexFooter extends HTMLElement {
  connectedCallback() {
    const compact = this.hasAttribute('compact');
    this.innerHTML = `
      <footer class="site-footer">
        ${compact ? '' : `<section class="footer-cta" id="start" aria-labelledby="footer-cta-title">
          <canvas class="sound-canvas" data-sound="footer" aria-hidden="true"></canvas>
          <div class="container"><div class="footer-cta-copy reveal">
            <span class="eyebrow on-dark">${waveIcon()} Get started</span>
            <h2 id="footer-cta-title">Your PC is ready.<br>Just <em>say the word.</em></h2>
            <p>Download Alex free for Windows 10 &amp; 11. Typed commands work right away; add your own Groq key whenever you want AI chat.</p>
            <div class="hero-actions">
              <a class="button button-primary" data-download href="${DOWNLOAD_URL}">${icon('download')} Download for Windows</a>
              <a class="button button-glass" href="/features">Explore features ${icon('arrow')}</a>
            </div>
          </div></div>
        </section>`}
        <div class="footer-body"><div class="container">
          <div class="footer-columns">
            <div class="footer-brand"><a class="brand" href="/">${brandMark()}<span>alex</span><small>/ AI</small></a><p>The calm, voice-enabled AI command center for your Windows PC—in Roman Urdu and English.</p></div>
            <div class="footer-col"><h3>Product</h3><a href="/features">Features</a><a href="/#commands">Command guide</a><a href="/security">Security</a><a href="/download">Download</a><a href="/#faq">FAQ</a></div>
            <div class="footer-col"><h3>Resources</h3><a href="${REPO_URL}" target="_blank" rel="noopener noreferrer">Source code</a><a href="${REPO_URL}/releases/tag/v1.0.0" target="_blank" rel="noopener noreferrer">Release notes</a><a href="/download#requirements">Requirements</a><a href="https://console.groq.com/keys" target="_blank" rel="noopener noreferrer">Get a Groq key</a></div>
            <div class="footer-col"><h3>Legal &amp; support</h3><a href="/privacy">Privacy</a><a href="/terms">Terms</a><a href="${REPO_URL}/blob/main/SECURITY.md" target="_blank" rel="noopener noreferrer">Security policy</a><a href="${REPO_URL}/issues" target="_blank" rel="noopener noreferrer">Report an issue</a></div>
          </div>
          <div class="footer-bottom"><span>© <span data-year>2026</span> Alex AI. Built for Windows.</span><div class="footer-legal"><a href="/privacy">Privacy</a><a href="/terms">Terms</a><a href="${REPO_URL}" target="_blank" rel="noopener noreferrer">GitHub</a></div></div>
        </div></div>
      </footer>`;
  }
}

document.body.insertAdjacentHTML('afterbegin', `${sprite}<a class="skip-link" href="#main-content">Skip to content</a>`);
if (!customElements.get('alex-header')) customElements.define('alex-header', AlexHeader);
if (!customElements.get('alex-footer')) customElements.define('alex-footer', AlexFooter);
if (!document.querySelector('#toast')) document.body.insertAdjacentHTML('beforeend', '<div class="toast" id="toast" role="status" aria-live="polite"></div>');

function showToast(message) {
  const toast = document.querySelector('#toast');
  if (!toast) return;
  toast.textContent = message;
  toast.classList.add('is-visible');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('is-visible'), 2400);
}

function wireTabs(buttons, activate) {
  buttons.forEach((button, index) => {
    button.addEventListener('click', () => activate(index, true));
    button.addEventListener('keydown', event => {
      let next = null;
      if (event.key === 'ArrowRight' || event.key === 'ArrowDown') next = (index + 1) % buttons.length;
      if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') next = (index - 1 + buttons.length) % buttons.length;
      if (event.key === 'Home') next = 0;
      if (event.key === 'End') next = buttons.length - 1;
      if (next === null) return;
      event.preventDefault();
      activate(next, true);
      buttons[next].focus();
    });
  });
}

const demoScenes = {
  voice: {
    context: 'Voice transcript', state: 'Listening locally', title: 'Handled as you speak',
    rows: [
      ['YOU', 'user', 'You', '00:04', 'Alex, YouTube kholo aur volume 35 kar do.'],
      ['AL', 'alex', 'Alex', '00:05', 'YouTube khol raha hoon. Master volume 35% par set kar diya.'],
      ['YOU', 'user', 'You', '00:11', 'Shukriya. Ab VS Code par wapas le chalo.'],
    ],
    actions: ['YouTube opened', 'Master volume set to 35%', 'VS Code ready to focus'],
    chips: ['Roman Urdu', 'Windows actions', 'No key needed'],
  },
  actions: {
    context: 'Command queue', state: 'Local-first routing', title: 'Three actions, one calm flow',
    rows: [
      ['YOU', 'user', 'You', '00:18', 'Spotify kholo, phir Chrome par wapas ao.'],
      ['AL', 'alex', 'Alex', '00:19', 'Spotify launch kar diya. Chrome ab foreground mein hai.'],
      ['AL', 'alex', 'Alex', '00:20', 'Koi AI request nahi bheji gayi—yeh local commands thay.'],
    ],
    actions: ['Known app resolved safely', 'Visible window focused', 'Zero AI credits used'],
    chips: ['App Paths', 'URI apps', 'Window switcher'],
  },
  ai: {
    context: 'AI conversation', state: 'Your Groq key', title: 'Context when you need it',
    rows: [
      ['YOU', 'user', 'You', '00:26', 'Kal ke client call ke liye 3 concise points likho.'],
      ['AL', 'alex', 'Alex', '00:28', '1. Project scope confirm karein. 2. Timeline agree karein. 3. Next steps assign karein.'],
      ['YOU', 'user', 'You', '00:31', 'Isay Roman Urdu mein aur short karo.'],
    ],
    actions: ['Recent context kept in memory', 'Direct HTTPS request to Groq', 'New chat clears the session'],
    chips: ['openai/gpt-oss-120b', 'Bounded history', 'BYOK'],
  },
};

function initCommandDemo() {
  const demo = document.querySelector('[data-command-demo]');
  if (!demo) return;
  const buttons = [...demo.querySelectorAll('[data-demo-tab]')];
  const panel = demo.querySelector('#demo-panel');
  const rows = demo.querySelector('#demo-transcript-rows');
  const title = demo.querySelector('#demo-summary-title');
  const actions = demo.querySelector('#demo-actions');
  const chips = demo.querySelector('#demo-chips');
  const context = demo.querySelector('#demo-context-label');
  const state = demo.querySelector('#demo-state-label');
  let active = 0;
  let autoplay;
  const activate = (index, userInitiated = false) => {
    active = index;
    const key = buttons[index].dataset.demoTab;
    const scene = demoScenes[key];
    buttons.forEach((button, i) => {
      button.setAttribute('aria-selected', String(i === index));
      button.tabIndex = i === index ? 0 : -1;
    });
    panel.setAttribute('aria-labelledby', buttons[index].id);
    context.textContent = scene.context;
    state.innerHTML = `<span class="dot"></span>${scene.state}`;
    title.textContent = scene.title;
    rows.innerHTML = scene.rows.map(([initials, type, name, time, text]) => `<div class="speech-row"><span class="avatar ${type}">${initials}</span><div><div class="speech-meta"><span>${name}</span><time>${time}</time></div><p>${text}</p></div></div>`).join('');
    actions.innerHTML = scene.actions.map(item => `<li>${item}</li>`).join('');
    chips.innerHTML = scene.chips.map(item => `<span class="chip">${item}</span>`).join('');
    if (userInitiated) { clearInterval(autoplay); autoplay = null; }
  };
  wireTabs(buttons, activate);
  demo.addEventListener('pointerenter', () => { clearInterval(autoplay); autoplay = null; });
  demo.addEventListener('focusin', () => { clearInterval(autoplay); autoplay = null; });
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
    autoplay = setInterval(() => activate((active + 1) % buttons.length), 7500);
  }
  const clock = demo.querySelector('[data-session-clock]');
  if (clock) {
    let seconds = 12;
    setInterval(() => { seconds += 1; clock.textContent = `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`; }, 1000);
  }
}

const roleScenes = {
  work: {
    kicker: 'Alex for work', title: 'Move between apps and answers without losing your train of thought.',
    bullets: ['Focus the right window without Alt-Tab hunting', 'Draft follow-ups and summaries with your Groq key', 'Open your daily tools with one short command'],
    command: '“VS Code kholo aur kal ke sprint ke 3 points likho.”', result: 'VS Code focused · 3 concise sprint points ready',
  },
  study: {
    kicker: 'Alex for study', title: 'Keep your hands on the work and your explanations one question away.',
    bullets: ['Ask for simpler explanations in Roman Urdu or English', 'Open notes, browser resources and folders quickly', 'Clear the conversation whenever a new topic starts'],
    command: '“Photosynthesis ko simple Roman Urdu mein explain karo.”', result: 'A clear explanation, with follow-up context in memory',
  },
  create: {
    kicker: 'Alex for creators', title: 'Stay in your creative flow while Alex handles the small detours.',
    bullets: ['Launch your editor and reference sites together', 'Set a comfortable system volume without opening mixer', 'Brainstorm hooks, captions and outlines on demand'],
    command: '“YouTube kholo, volume 25 karo aur 5 video hooks do.”', result: 'YouTube opened · Volume 25% · 5 hooks drafted',
  },
  focus: {
    kicker: 'Alex for focus', title: 'Fewer menus. Fewer context switches. More attention for the task.',
    bullets: ['Use typed local commands with no AI request', 'Switch only among visible, running app windows', 'Keep your conversation history bounded and temporary'],
    command: '“Explorer kholo aur Downloads folder open karo.”', result: 'Handled locally · No API key or AI credits used',
  },
  everyday: {
    kicker: 'Alex for every day', title: 'A familiar Roman Urdu assistant for the PC you already use.',
    bullets: ['Speak or type—whichever feels natural', 'Hear replies through your Windows SAPI voice', 'Ask before any lock, restart or shutdown action'],
    command: '“Alex, Chrome kholo aur weather kaisa hai batao.”', result: 'Chrome opened · AI answer ready with your Groq key',
  },
};

function initRoles() {
  const root = document.querySelector('[data-roles]');
  if (!root) return;
  const buttons = [...root.querySelectorAll('[data-role]')];
  const activate = index => {
    const key = buttons[index].dataset.role;
    const scene = roleScenes[key];
    buttons.forEach((button, i) => { button.setAttribute('aria-selected', String(i === index)); button.tabIndex = i === index ? 0 : -1; });
    root.querySelector('#role-kicker').textContent = scene.kicker;
    root.querySelector('#role-title').textContent = scene.title;
    root.querySelector('#role-bullets').innerHTML = scene.bullets.map(item => `<li>${icon('check')}<span>${item}</span></li>`).join('');
    root.querySelector('#role-command').textContent = scene.command;
    root.querySelector('#role-result').textContent = scene.result;
  };
  wireTabs(buttons, activate);
}

function initCompare() {
  const frame = document.querySelector('.compare-frame');
  const range = frame?.querySelector('.compare-range');
  if (!frame || !range) return;
  const update = () => {
    frame.style.setProperty('--split', `${range.value}%`);
    range.setAttribute('aria-valuetext', `${range.value}% manual routine, ${100 - Number(range.value)}% Alex view`);
  };
  range.addEventListener('input', update);
  update();
}

const securityScenes = [
  { icon: 'key', title: 'You bring your own key.', copy: 'Alex never ships with a developer key and never asks you to send one to us. Enter your own Groq API key in the first-run Settings window.', code: 'Input → validation → local encryption' },
  { icon: 'shield', title: 'Groq verifies it directly.', copy: 'When you save a key, Alex makes a small validation request directly from your PC to Groq. Invalid or unauthorized keys are not stored as working credentials.', code: 'https://api.groq.com/openai/v1' },
  { icon: 'lock', title: 'Windows DPAPI encrypts it.', copy: 'The key is encrypted using Windows Data Protection API for your current Windows user and saved separately from your preferences. Plaintext never enters settings.json.', code: '%LOCALAPPDATA%\\AlexAI\\credentials.bin' },
  { icon: 'trash', title: 'You can remove it anytime.', copy: 'Choose Remove key in Settings to delete the encrypted credential. Uninstalling can also remove Alex’s local data folder, preferences and rotating technical logs.', code: 'Settings → Remove key' },
];

function initSecurityFlow() {
  const root = document.querySelector('[data-security-flow]');
  if (!root) return;
  const buttons = [...root.querySelectorAll('[data-security-step]')];
  const activate = index => {
    const scene = securityScenes[index];
    buttons.forEach((button, i) => { button.setAttribute('aria-selected', String(i === index)); button.tabIndex = i === index ? 0 : -1; });
    root.querySelector('#security-detail-icon').innerHTML = icon(scene.icon);
    root.querySelector('#security-detail-title').textContent = scene.title;
    root.querySelector('#security-detail-copy').textContent = scene.copy;
    root.querySelector('#security-detail-code').textContent = scene.code;
  };
  wireTabs(buttons, activate);
}

function initSoundFields() {
  const canvases = [...document.querySelectorAll('.sound-canvas')];
  if (!canvases.length) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const hash = n => { const value = Math.sin(n * 12.9898 + 78.233) * 43758.5453; return value - Math.floor(value); };
  const fields = canvases.map((canvas, fieldIndex) => ({ canvas, ctx: canvas.getContext('2d'), visible: false, w: 0, h: 0, mode: canvas.dataset.sound || 'hero', fieldIndex })).filter(field => field.ctx);
  const resize = field => {
    const rect = field.canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    field.w = Math.max(1, Math.round(rect.width)); field.h = Math.max(1, Math.round(rect.height));
    field.canvas.width = Math.round(field.w * dpr); field.canvas.height = Math.round(field.h * dpr);
    field.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  const draw = (field, time) => {
    const { ctx, w, h, mode, fieldIndex } = field;
    if (!w || !h) resize(field);
    ctx.clearRect(0, 0, w, h);
    ctx.lineCap = 'round';
    const stepX = w < 600 ? 12 : 13;
    const stepY = 18;
    const cols = Math.ceil(w / stepX);
    const rows = Math.ceil(h / stepY);
    for (let col = 0; col <= cols; col += 1) {
      const x = col * stepX + 2;
      const nx = x / w;
      const edge = Math.pow(Math.abs(nx - .5) * 2, 1.72);
      const columnNoise = hash(col * 3.17 + fieldIndex * 31);
      const band = Math.pow(.5 + .5 * Math.sin(col * .31 + Math.sin(col * .09) * 2.2), 2);
      const columnEnergy = .22 + .78 * Math.max(columnNoise, band);
      const breathe = reduced ? 1 : .78 + .22 * Math.sin(time * .0007 + col * .19 + fieldIndex);
      for (let row = 0; row <= rows; row += 1) {
        const y = row * stepY + 3;
        const ny = y / h;
        const r = hash(col * 91.7 + row * 17.3 + fieldIndex * 11);
        if ((edge < .15 && r > .07) || r > .18 + edge * .75) continue;
        const r2 = hash(col * 7.1 + row * 43.9);
        let vertical;
        if (mode === 'footer') vertical = Math.pow(Math.max(0, 1 - ny), .58) * Math.min(1, ny * 16 + .25);
        else vertical = Math.min(1, ny * 14) * Math.min(1, (1 - ny) * 16) * (.62 + .38 * Math.abs(ny - .5) * 2);
        const dash = r2 < .43 ? 2.2 : 3 + 19 * edge * columnEnergy * breathe * (.4 + r2 * .6);
        const alpha = (.016 + edge * columnEnergy * .64 * (.35 + r2 * .65)) * vertical;
        if (alpha < .018) continue;
        const warm = r2 > .982;
        ctx.strokeStyle = warm ? `rgba(255,238,190,${Math.min(.85, alpha * 1.35)})` : r2 > .66 ? `rgba(146,193,255,${alpha})` : `rgba(225,241,255,${alpha})`;
        ctx.lineWidth = warm ? 2.4 : 1.9;
        ctx.beginPath(); ctx.moveTo(x, y - dash / 2); ctx.lineTo(x, y + dash / 2); ctx.stroke();
      }
    }
  };
  let running = false;
  let last = 0;
  const frame = time => {
    if (!running) return;
    if (time - last > 55) { fields.forEach(field => { if (field.visible) draw(field, time); }); last = time; }
    requestAnimationFrame(frame);
  };
  const updateRunning = () => {
    const shouldRun = !reduced && !document.hidden && fields.some(field => field.visible);
    if (shouldRun && !running) { running = true; requestAnimationFrame(frame); }
    if (!shouldRun) running = false;
  };
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      const field = fields.find(item => item.canvas === entry.target);
      if (!field) return;
      field.visible = entry.isIntersecting;
      if (field.visible) { resize(field); draw(field, 0); }
    });
    updateRunning();
  }, { rootMargin: '100px' });
  fields.forEach(field => { resize(field); draw(field, 0); observer.observe(field.canvas); });
  const resizeObserver = new ResizeObserver(entries => entries.forEach(entry => {
    const field = fields.find(item => item.canvas === entry.target);
    if (field) { resize(field); draw(field, performance.now()); }
  }));
  fields.forEach(field => resizeObserver.observe(field.canvas));
  document.addEventListener('visibilitychange', updateRunning);
}

async function loadRelease() {
  try {
    const response = await fetch('/release.json', { cache: 'no-cache' });
    if (!response.ok) return;
    const release = await response.json();
    if (!release?.sha256 || !String(release.url).startsWith(`${REPO_URL}/releases/`)) return;
    currentRelease = release;
    document.querySelectorAll('[data-download]').forEach(link => { link.href = release.url; });
    const values = {
      version: `v${release.version}`,
      plainVersion: release.version,
      file: release.file,
      size: `${release.sizeMB} MB`,
      bytes: `${Number(release.sizeBytes).toLocaleString('en-US')} bytes`,
      sha256: release.sha256,
      platform: release.platform,
      installMode: release.installMode,
    };
    document.querySelectorAll('[data-release]').forEach(element => {
      const value = values[element.dataset.release];
      if (value !== undefined && value !== null) element.textContent = value;
    });
  } catch {
    // Hardcoded, verified v1.0.0 metadata remains usable if the manifest is unreachable.
  }
}

function initCopyButtons() {
  document.querySelectorAll('.copy-hash').forEach(button => {
    button.addEventListener('click', async () => {
      const hash = currentRelease?.sha256 || button.dataset.hash || FALLBACK_HASH;
      try {
        await navigator.clipboard.writeText(hash);
        const original = button.innerHTML;
        button.innerHTML = icon('check');
        button.setAttribute('aria-label', 'SHA-256 checksum copied');
        showToast('SHA-256 checksum copied');
        setTimeout(() => { button.innerHTML = original; button.setAttribute('aria-label', 'Copy SHA-256 checksum'); }, 1800);
      } catch {
        showToast('Clipboard unavailable—select the checksum to copy it.');
      }
    });
  });
}

function initReveals() {
  const elements = [...document.querySelectorAll('.reveal')];
  if (!elements.length || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const observer = new IntersectionObserver(entries => entries.forEach(entry => {
    if (entry.isIntersecting) { entry.target.classList.add('is-visible'); observer.unobserve(entry.target); }
  }), { threshold: .08, rootMargin: '0px 0px -30px' });
  elements.forEach(element => observer.observe(element));
}

function init() {
  document.querySelectorAll('[data-year]').forEach(node => { node.textContent = String(new Date().getFullYear()); });
  initSoundFields();
  initCommandDemo();
  initRoles();
  initCompare();
  initSecurityFlow();
  initCopyButtons();
  initReveals();
  loadRelease();
}

if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, { once: true });
else init();
