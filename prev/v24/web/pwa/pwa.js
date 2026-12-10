/* WOW web version (HTTPS): shows the offline download in percent and «Готово до роботи без інтернету».
   The service worker does the download (sw.js). Not part of the Android app. */
(() => {
  if (window.MHPAndroid || !('serviceWorker' in navigator) || !window.caches || location.protocol !== 'https:' && location.hostname !== 'localhost' && location.hostname !== '127.0.0.1') return;
  const VERSION = '@@VERSION@@', FILES = @@FILES@@, CACHE = 'wow-' + VERSION;
  const uk = () => (document.documentElement.lang || 'uk').startsWith('uk');
  let bar;
  function show(text, done) {
    if (!bar) {
      bar = document.createElement('div');
      bar.id = 'pwaStatus';
      bar.setAttribute('role', 'status');
      bar.style.cssText = 'position:fixed;left:50%;bottom:calc(env(safe-area-inset-bottom) + 74px);transform:translateX(-50%);z-index:9999;max-width:min(92vw,420px);padding:9px 14px;border-radius:10px;border:1px solid #5ed1a4;background:#0d2a22;color:#e8fff4;font:600 13px/1.3 system-ui,sans-serif;box-shadow:0 4px 18px #000a;text-align:center';
      document.body.append(bar);
    }
    bar.textContent = text;
    if (done) setTimeout(() => { bar?.remove(); bar = null; }, 4000);
  }
  const hadController = !!navigator.serviceWorker.controller;
  navigator.serviceWorker.addEventListener('message', e => {
    const m = e.data || {};
    if (!m.wow) return;
    if (m.wow === 'progress' && m.done < m.total) {
      const pct = Math.floor((m.done * 100) / m.total);
      show(hadController
        ? (uk() ? 'Завантаження нової версії: ' : 'Downloading the new version: ') + pct + '%'
        : (uk() ? 'Завантаження для роботи без інтернету: ' : 'Downloading for offline use: ') + pct + '%');
    } else if (m.wow === 'incomplete') {
      window.WOWOffline = { ready: !!navigator.serviceWorker.controller, failed: m.failed, version: m.version };
      show(uk() ? 'Завантаження перервано. Застосунок працює далі; решта завантажиться під час наступного відкриття з інтернетом.'
        : 'Download interrupted. The app keeps working; the rest downloads next time you are online.', true);
    } else if (m.wow === 'ready') {
      window.WOWOffline = { ready: true, version: m.version };
      // a new version never reloads the page under the learner (an exam reload counts as an attempt)
      show(hadController && m.version !== VERSION
        ? (uk() ? 'Нову версію завантажено — вона відкриється наступного разу' : 'A new version is ready — it opens next time')
        : (uk() ? 'Готово до роботи без інтернету' : 'Ready to work offline'), true);
    }
  });
  window.addEventListener('load', async () => {
    try {
      navigator.storage?.persist?.().catch(() => {});
      if (navigator.serviceWorker.controller) {
        // this page's version is already complete offline
        const n = (await (await caches.open(CACHE)).keys()).length;
        if (n >= FILES.length) window.WOWOffline = { ready: true, version: VERSION };
      }
      await navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' });
    } catch (e) { window.WOWOffline = { ready: false, error: String(e) }; }
  });
})();
