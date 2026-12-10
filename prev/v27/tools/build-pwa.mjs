// Web version for phones and iPhone over HTTPS, with offline support (audit 08.12.2026).
//   node tools/build-pwa.mjs <folder>
// Builds the modular version (the same as inside the APK: separate image files, 2 MB entry page)
// and adds a web manifest, home-screen icons, a service worker and the offline-download script.
// The Android app is not affected: its build (build-web.mjs --dir) has none of these files.
import { createHash } from 'node:crypto';
import { copyFileSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';
import { buildDir } from './build-web.mjs';

const out = resolve(process.argv[2] || 'dist-web');
const ROOT = resolve(import.meta.dirname, '..');
buildDir(out);

// icons: the Play Store icon and its smaller copies kept in web/pwa (no image tools needed in CI)
copyFileSync(join(ROOT, 'docs/release/play-assets/icon-512.png'), join(out, 'icon-512.png'));
for (const f of ['icon-192.png', 'apple-touch-icon.png']) copyFileSync(join(ROOT, 'web/pwa', f), join(out, f));
writeFileSync(join(out, 'manifest.webmanifest'), JSON.stringify({
  name: 'МГП — навчальна гра', short_name: 'МГП', lang: 'uk', start_url: './', scope: './', display: 'standalone',
  orientation: 'any', background_color: '#071827', theme_color: '#071827',
  icons: [{ src: 'icon-192.png', sizes: '192x192', type: 'image/png' }, { src: 'icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any maskable' }],
}, null, 1));

// Game pages open as srcdoc frames. Some browsers (Chrome 131 in CI) do not let the service worker
// answer requests from such frames, so offline their pictures would be missing. In the web version
// the games carry their pictures inside the page (the parent page fetches and caches it); picture
// files that only the games used are then dropped from the download.
const MIME = { webp: 'image/webp', png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', svg: 'image/svg+xml', gif: 'image/gif' };
const GAME_IMG = /games\/(?:chess|durak)\/img\/[A-Za-z0-9._-]+/g;
const used = new Set(readFileSync(join(out, 'index.html'), 'utf8').match(GAME_IMG) || []);
for (const g of ['chess', 'durak']) {
  const f = join(out, 'games', g, 'index.html');
  const html = readFileSync(f, 'utf8').replace(GAME_IMG, m => `data:${MIME[m.split('.').pop().toLowerCase()]};base64,${readFileSync(join(out, m)).toString('base64')}`);
  writeFileSync(f, html);
  for (const img of readdirSync(join(out, 'games', g, 'img'))) {
    const rel = `games/${g}/img/${img}`;
    if (!used.has(rel)) rmSync(join(out, rel));
  }
}

const walk = d => readdirSync(d).flatMap(f => (statSync(join(d, f)).isDirectory() ? walk(join(d, f)) : [join(d, f)]));
const files = walk(out).map(f => relative(out, f).split('\\').join('/')).filter(f => f !== 'sw.js').sort();
const hash = createHash('sha256');
for (const f of files) hash.update(f).update(readFileSync(join(out, f)));
const version = hash.digest('hex').slice(0, 12);

// Library PDFs (tens of MB) are not part of the offline install: each is cached the first time it
// is opened and then stays available offline (sw.js, cache 'wow-docs', keyed by content hash).
const isDoc = f => /^law\/.+\.pdf$/.test(f) || /^law\/search\/.+\.json$/.test(f); // the search index (6 MB) too
const docs = Object.fromEntries(files.filter(isDoc).map(f => [f, createHash('sha256').update(readFileSync(join(out, f))).digest('hex').slice(0, 12)]));
const fill = s => s.replaceAll('@@VERSION@@', version).replace('@@FILES@@', JSON.stringify(files.filter(f => !isDoc(f)))).replace('@@DOCS@@', JSON.stringify(docs));
writeFileSync(join(out, 'sw.js'), fill(readFileSync(join(ROOT, 'web/pwa/sw.js'), 'utf8')));
const head = '<link rel="manifest" href="manifest.webmanifest"><link rel="apple-touch-icon" href="apple-touch-icon.png">'
  + '<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">'
  + '<meta name="apple-mobile-web-app-title" content="МГП"><meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">';
let page = readFileSync(join(out, 'index.html'), 'utf8');
if (!page.includes('</head>') || !page.includes('</body>')) throw new Error('index.html has no head/body');
page = page.replace('</head>', head + '</head>').replace('</body>', '<script>' + fill(readFileSync(join(ROOT, 'web/pwa/pwa.js'), 'utf8')) + '</script></body>');
writeFileSync(join(out, 'index.html'), page);
console.log(`${files.length + 1} files, version ${version}, in ${out}`);
