document.documentElement.classList.add('js');

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

// Progressive reveal: content stays visible when JavaScript is unavailable.
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const revealItems = $$('.reveal');
if (!reducedMotion && 'IntersectionObserver' in window) {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.08, rootMargin: '0px 0px -30px' });
  revealItems.forEach((item) => observer.observe(item));
} else {
  revealItems.forEach((item) => item.classList.add('is-visible'));
}

const header = $('#site-header');
const updateHeader = () => header?.classList.toggle('scrolled', window.scrollY > 18);
updateHeader();
window.addEventListener('scroll', updateHeader, { passive: true });

const navToggle = $('#nav-toggle');
const navLinks = $('#nav-links');
navToggle?.addEventListener('click', () => {
  const open = navLinks.classList.toggle('open');
  navToggle.setAttribute('aria-expanded', String(open));
});
$$('#nav-links a').forEach((link) => link.addEventListener('click', () => {
  navLinks.classList.remove('open');
  navToggle?.setAttribute('aria-expanded', 'false');
}));

let toastTimer;
function toast(message) {
  const element = $('#toast');
  if (!element) return;
  element.textContent = message;
  element.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => element.classList.remove('show'), 2600);
}

async function copyText(text, message = 'Copied to clipboard') {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
    } else {
      const helper = document.createElement('textarea');
      helper.className = 'clipboard-fallback';
      helper.value = text;
      document.body.appendChild(helper);
      helper.select();
      const copied = document.execCommand('copy');
      helper.remove();
      if (!copied) throw new Error('Copy unavailable');
    }
    toast(message);
    return true;
  } catch {
    toast('Copy unavailable — select the text manually.');
    return false;
  }
}

$$('[data-copy]').forEach((button) => {
  button.addEventListener('click', () => {
    const command = button.dataset.copy;
    copyText(command, `Copied: ${command}`);
    const response = $('#terminal-response-text');
    if (response) response.textContent = `Copied “${command}” — paste it into Alex on Windows.`;
  });
});

// Accessible command category tabs.
const tabs = $$('.command-tabs [role="tab"]');
function selectTab(tab) {
  tabs.forEach((item) => {
    const selected = item === tab;
    item.setAttribute('aria-selected', String(selected));
    item.tabIndex = selected ? 0 : -1;
    const panel = $(`#panel-${item.dataset.tab}`);
    if (panel) panel.hidden = !selected;
  });
}
tabs.forEach((tab, index) => {
  tab.addEventListener('click', () => selectTab(tab));
  tab.addEventListener('keydown', (event) => {
    if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
    event.preventDefault();
    const direction = event.key === 'ArrowRight' ? 1 : -1;
    const next = tabs[(index + direction + tabs.length) % tabs.length];
    selectTab(next);
    next.focus();
  });
});

// Release manifest is deployed with the site; download links also work as HTML fallbacks.
let currentRelease = null;
fetch('/release.json', { cache: 'no-cache' })
  .then((response) => response.ok ? response.json() : null)
  .then((release) => {
    if (!release) return;
    currentRelease = release;
    if (release.url) $$('.js-download').forEach((link) => { link.href = release.url; });
    $$('[data-release]').forEach((element) => {
      const key = element.dataset.release;
      if (key === 'size' && release.sizeMB) element.textContent = `${release.sizeMB} MB`;
      else if (key === 'version' && release.version) element.textContent = `v${String(release.version).replace(/^v/, '')}`;
      else if (key === 'sha256' && release.sha256) element.textContent = release.sha256;
      else if (release[key]) element.textContent = release[key];
    });
  })
  .catch(() => { /* Static fallback values remain usable offline. */ });

$('#copy-hash')?.addEventListener('click', () => {
  const hash = currentRelease?.sha256 || '';
  if (!/^[a-f0-9]{64}$/i.test(hash)) {
    toast('SHA-256 is published alongside the GitHub release.');
    return;
  }
  copyText(hash, 'SHA-256 checksum copied');
});

// Faithful, explicitly labelled local simulation of the desktop command channel.
const demoForm = $('#demo-form');
const demoInput = $('#demo-input');
const demoLog = $('#demo-log');
const demoState = $('#demo-state');
const demoStatus = $('#demo-status');
const demoVoice = $('#demo-voice');
let demoExchanges = 1;
let demoBusy = false;

function simulatedReply(raw) {
  const text = raw.trim();
  const lower = text.toLowerCase().replace(/\s+/g, ' ');
  if (lower === 'help' || lower === 'commands') return 'Try: open chrome · open youtube · volume 35 · lock pc · clear chat · ya koi sawal poochein.';
  if (lower === 'clear chat' || lower === 'new chat') return '__CLEAR__';
  if (/^(open|launch|start|kholo)\s+/.test(lower)) {
    const target = text.replace(/^(open|launch|start|kholo)\s+/i, '').trim();
    return `${target} khol diya. (Preview simulation)`;
  }
  const volume = lower.match(/^(?:set\s+)?volume(?:\s+to)?\s+(\d{1,3})\s*%?$/);
  if (volume) return `Volume ${Math.min(100, Number(volume[1]))}% set kar diya. (Preview simulation)`;
  if (['lock', 'lock pc', 'pc lock karo'].includes(lower)) return 'Desktop app mein ab Windows lock hota. Browser preview mein koi action run nahi hua.';
  if (lower.includes('shutdown') || lower.includes('restart') || lower.includes('band karo')) return 'Desktop app pehle confirmation maangega, phir 30-second timer ke saath action schedule karega.';
  if (lower === 'time' || lower.includes('time kya')) return `Abhi ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} hai.`;
  if (/urdu|python|plan|kaise|kya|mujhe|bana/.test(lower)) return 'Yeh interactive UI preview hai. Windows app mein aapki Groq key ke saath Alex is ka detailed jawab Roman Urdu mein dega.';
  return 'AI chat ke liye Windows app mein apni Groq key connect karein. Local commands try karein: open youtube ya volume 35.';
}

function addDemoMessage(sender, text) {
  const line = document.createElement('div');
  line.className = `demo-message ${sender === 'YOU' ? 'user-message' : 'alex-message'}`;
  const label = document.createElement('b');
  label.textContent = `[${sender}] `;
  line.append(label, document.createTextNode(text));
  demoLog.appendChild(line);
  demoLog.scrollTop = demoLog.scrollHeight;
}

function runDemoCommand(raw) {
  const text = raw.trim();
  if (!text || demoBusy || !demoLog) return;
  demoBusy = true;
  addDemoMessage('YOU', text);
  demoInput.value = '';
  const reply = simulatedReply(text);
  if (reply === '__CLEAR__') {
    demoLog.replaceChildren();
    addDemoMessage('ALEX', 'Naya preview conversation ready hai.');
    demoBusy = false;
    return;
  }
  demoState.textContent = 'THINKING';
  demoStatus.textContent = 'Simulating local command…';
  window.setTimeout(() => {
    addDemoMessage('ALEX', reply);
    demoExchanges += 1;
    $('#demo-exchanges').textContent = String(demoExchanges).padStart(2, '0');
    demoState.textContent = 'IDLE';
    demoStatus.textContent = 'Preview only — no PC action was performed';
    demoBusy = false;
    demoInput.focus({ preventScroll: true });
  }, reducedMotion ? 10 : 480);
}

demoForm?.addEventListener('submit', (event) => {
  event.preventDefault();
  runDemoCommand(demoInput.value);
});
$$('.js-demo-chip').forEach((button) => button.addEventListener('click', () => runDemoCommand(button.dataset.command)));
demoVoice?.addEventListener('click', () => {
  if (demoBusy) return;
  demoBusy = true;
  demoVoice.classList.add('listening');
  demoState.textContent = 'LISTENING';
  demoStatus.textContent = 'Simulating microphone input…';
  toast('Preview simulation — the Windows app uses your real microphone.');
  window.setTimeout(() => {
    demoVoice.classList.remove('listening');
    demoBusy = false;
    runDemoCommand('open youtube');
  }, reducedMotion ? 20 : 900);
});

const appClock = $('#app-clock');
if (appClock) {
  const tick = () => { appClock.textContent = new Date().toLocaleTimeString('en-GB', { hour12: false }); };
  tick();
  window.setInterval(tick, 1000);
}
