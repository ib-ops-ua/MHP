// WOW web version: service worker.
// A version becomes active only after ALL its files are in its cache. While a new version is
// downloading (with progress sent to the page), the old one keeps serving its complete copy; the
// old copy is deleted only after the new one is complete (audit 08.12.2026). If the connection
// drops midway, installation fails, the old version stays, and the next start resumes the download
// (files already fetched are kept). Learner progress lives in localStorage and is never touched.
const VERSION = '@@VERSION@@';
const FILES = @@FILES@@;
const CACHE = 'wow-' + VERSION;
// Library PDFs: not installed up front; cached when first opened, kept across versions while unchanged.
const DOCS = @@DOCS@@;
const DOC_CACHE = 'wow-docs';

async function tell(msg) {
  for (const c of await self.clients.matchAll({ includeUncontrolled: true, type: 'window' })) c.postMessage(msg);
}

self.addEventListener('install', e => {
  e.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    const have = new Set((await cache.keys()).map(r => new URL(r.url).pathname));
    const base = new URL('./', self.location.href);
    const urls = FILES.map(f => new URL(f, base));
    let done = urls.filter(u => have.has(u.pathname)).length;
    const queue = urls.filter(u => !have.has(u.pathname));
    tell({ wow: 'progress', version: VERSION, done, total: urls.length });
    let failed = 0;
    async function worker() {
      while (queue.length) {
        const u = queue.shift();
        try {
          const res = await fetch(u, { cache: 'reload' });
          if (!res.ok) throw new Error(res.status);
          await cache.put(u, res);
        } catch (err) { failed++; }
        done++;
        tell({ wow: 'progress', version: VERSION, done, total: urls.length });
      }
    }
    await Promise.all([worker(), worker(), worker(), worker()]);
    if (failed) {
      tell({ wow: 'incomplete', version: VERSION, failed });
      throw new Error(failed + ' files missing'); // stay not installed; the old version keeps working
    }
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', e => {
  e.waitUntil((async () => {
    const keys = await caches.keys();
    await Promise.all(keys.filter(k => k.startsWith('wow-') && k !== CACHE && k !== DOC_CACHE).map(k => caches.delete(k)));
    const dc = await caches.open(DOC_CACHE), base = new URL('./', self.location.href);
    const keep = new Set(Object.entries(DOCS).map(([f, h]) => new URL(f + '?v=' + h, base).href));
    for (const r of await dc.keys()) if (!keep.has(r.url)) await dc.delete(r);
    await self.clients.claim();
    tell({ wow: 'ready', version: VERSION });
  })());
});

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET' || new URL(req.url).origin !== location.origin) return;
  const base = new URL('./', self.location.href), rel = new URL(req.url).pathname.slice(base.pathname.length);
  if (DOCS[rel]) {
    e.respondWith((async () => {
      const dc = await caches.open(DOC_CACHE), key = new URL(rel + '?v=' + DOCS[rel], base).href;
      const hit = await dc.match(key);
      if (hit) return hit;
      const res = await fetch(req.url, { cache: 'reload' });
      if (res.ok) await dc.put(key, res.clone());
      return res;
    })());
    return;
  }
  e.respondWith((async () => {
    const c = await caches.open(CACHE);
    const hit = (await c.match(req, { ignoreSearch: true })) || (req.mode === 'navigate' ? await c.match('./index.html') : null);
    return hit || fetch(req);
  })());
});
