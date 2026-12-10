"""Web version over HTTPS with offline support (audit 08.12.2026): installable, downloads every file
with a percentage, says «Готово до роботи без інтернету», then works in airplane mode — all tabs,
a lesson, a quiz, both games, pictures — and keeps progress across reloads and a version update.
Served from a sub-folder (/wow/) like a GitHub Pages project site. The Android build has none of it."""
import functools, http.server, json, os, shutil, subprocess, sys, tempfile, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
ok = True
def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{info}]'), flush=True)
    ok = ok and bool(cond)

def build(dst):
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'build-pwa.mjs'), dst], check=True, capture_output=True)

def main(*_):
    site = tempfile.mkdtemp(prefix='wow-pwa-')
    app = os.path.join(site, 'wow')
    build(app)
    CUT = {'on': False}
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            # «the connection drops in the middle of an update»: the new index, sw.js and manifest
            # still arrive, every other file fails
            if CUT['on'] and not any(self.path.endswith(x) for x in ('/wow/', '/index.html', '/sw.js', '/manifest.webmanifest')):
                self.send_error(503); return
            super().do_GET()
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=site))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f'http://localhost:{srv.server_address[1]}/wow/'
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='allow')
        pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
        seen = []
        pg.expose_function('__seen', lambda t: seen.append(t))
        pg.add_init_script("new MutationObserver(()=>{const s=document.getElementById('pwaStatus');s&&window.__seen(s.textContent)}).observe(document,{subtree:true,childList:true,characterData:true})")
        pg.goto(url)
        man = pg.evaluate("fetch('manifest.webmanifest').then(r=>r.json())")
        check('installable: manifest with name, icons 192/512, standalone', man['display'] == 'standalone' and {i['sizes'] for i in man['icons']} == {'192x192', '512x512'})
        check('iPhone home-screen tags present', pg.evaluate("!!document.querySelector('link[rel=apple-touch-icon]') && !!document.querySelector('meta[name=apple-mobile-web-app-capable]')"))
        pg.wait_for_function('window.WOWOffline', timeout=120000)
        state = pg.evaluate('window.WOWOffline')
        check('every file downloaded for offline use', state.get('ready') is True, state)
        pct = [t for t in seen if '%' in t]
        check('download shows a percentage', any('%' in t for t in pct), seen[:3])
        check('«Готово до роботи без інтернету» shown', any('Готово до роботи без інтернету' in t for t in seen), seen[-2:])
        cached = pg.evaluate("caches.open('wow-'+WOWOffline.version).then(c=>c.keys()).then(k=>k.length)")
        total = pg.evaluate("(async()=>{const s=document.scripts;for(const x of s){const m=x.textContent.match(/FILES = (\\[.*?\\]), CACHE/);if(m)return JSON.parse(m[1]).length}return 0})()")
        check('cache holds every file of the build', total > 100 and cached >= total, f'{cached}/{total}')
        pg.wait_for_function("navigator.serviceWorker.controller !== null", timeout=30000)

        # airplane mode
        ctx.set_offline(True)
        pg.reload(); pg.wait_for_function("!!document.getElementById('app')?.dataset.screen", timeout=30000)
        check('opens offline', pg.evaluate("document.getElementById('app').dataset.screen") in ('intro', 'home'))
        # finish the intro offline, then walk the app offline
        for _ in range(8):
            if pg.evaluate("document.getElementById('app').dataset.screen") == 'home': break
            pg.evaluate("(()=>{const n=document.querySelector('#nick');if(n&&!n.value){n.value='Офлайн';n.dispatchEvent(new Event('input',{bubbles:true}))}const b=document.querySelector('[data-act=introNext],[data-act=introDone],[data-act=startApp]');b&&b.click()})()")
            pg.wait_for_timeout(300)
        check('intro finished offline', pg.evaluate("document.getElementById('app').dataset.screen") == 'home')
        broken = []
        for tab in ['home', 'learn', 'practice', 'library', 'arcade']:
            pg.click(f'#nav [data-nav={tab}]'); pg.wait_for_timeout(500)
            broken += pg.evaluate("[...document.images].filter(i=>i.getAttribute('src')&&i.complete&&i.naturalWidth===0).map(i=>i.src.slice(-40))")
        check('all five tabs offline, no missing pictures', not broken, broken[:5])
        pg.click('#nav [data-nav=learn]'); pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('[data-mod]')?.click() || document.querySelector('.ux-module-grid button')?.click()"); pg.wait_for_timeout(500)
        check('a module opens offline', pg.evaluate("document.getElementById('app').dataset.screen") not in ('learn', 'home'), pg.evaluate("document.getElementById('app').dataset.screen"))
        for game in ['launchChess', 'launchDurak']:
            pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(300); pg.click(f'[data-act={game}]')
            okg = True
            try:
                pg.wait_for_function("(()=>{const f=document.querySelector('#stage iframe');try{return f.contentDocument.body.innerText.length>50}catch(e){return false}})()", timeout=30000)
                pg.wait_for_timeout(800)
                fb = pg.frames[-1].evaluate("(()=>{const b=[...document.images].filter(i=>i.getAttribute('src')&&i.complete&&i.naturalWidth===0);return b.length?[b.length,!!navigator.serviceWorker?.controller,b[0].src.slice(-60),navigator.userAgent.match(/Chrome\\/[0-9]+/)?.[0]]:0})()")
            except Exception as e:
                okg, fb = False, str(e)[:80]
            check(f'{game[6:].lower()} plays offline with its pictures', okg and fb == 0, fb)
            ext = pg.frames[-1].evaluate("[...document.images].map(i=>i.getAttribute('src')||'').filter(s=>s&&!s.startsWith('data:')).length") if okg else -1
            # browsers that do not let the service worker answer srcdoc frames (Chrome 131) still work
            check(f'{game[6:].lower()} needs no picture files from its frame', ext == 0, ext)
            pg.click('.chess-toolbar [data-nav=arcade]'); pg.wait_for_timeout(300)
        pg.reload(); pg.wait_for_function("!!document.getElementById('app')?.dataset.screen", timeout=30000)
        check('progress kept after closing and reopening offline', pg.evaluate("document.getElementById('app').dataset.screen") == 'home')
        ctx.set_offline(False)

        # a new version: the offline copy is replaced, the learner's progress stays
        old = pg.evaluate('WOWOffline.version')
        for f in ('sw.js', 'index.html'):
            path = os.path.join(app, f)
            with open(path, encoding='utf-8') as fh: txt = fh.read()
            with open(path, 'w', encoding='utf-8') as fh: fh.write(txt.replace(old, 'test-v2'))
        # Audit 08.12.2026: the connection is lost while the new version downloads. The phone
        # must keep a complete working copy (the old one) until the new one is complete.
        CUT['on'] = True
        pg.reload(); pg.wait_for_timeout(4000); pg.reload(); pg.wait_for_timeout(3000)
        ctx.set_offline(True)
        pg.reload(); pg.wait_for_function("!!document.getElementById('app')?.dataset.screen", timeout=30000)
        broken = []
        for tab in ['home', 'learn', 'practice', 'library', 'arcade']:
            pg.click(f'#nav [data-nav={tab}]'); pg.wait_for_timeout(400)
            broken += pg.evaluate("[...document.images].filter(i=>i.getAttribute('src')&&i.complete&&i.naturalWidth===0).map(i=>i.src.slice(-30))")
        games_ok = True
        for game in ['launchChess', 'launchDurak']:
            pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(300); pg.click(f'[data-act={game}]')
            try:
                pg.wait_for_function("(()=>{const f=document.querySelector('#stage iframe');try{return f.contentDocument.body.innerText.length>50}catch(e){return false}})()", timeout=15000)
            except Exception:
                games_ok = False
            pg.click('.chess-toolbar [data-nav=arcade]'); pg.wait_for_timeout(300)
        check('update cut off midway: the app still works fully offline', not broken and games_ok, (broken[:3], games_ok))
        ctx.set_offline(False); CUT['on'] = False
        pg.reload(); pg.wait_for_timeout(3000)   # the new version installs in the background…
        pg.reload()                              # …and opens on the next start
        pg.wait_for_function("window.WOWOffline && WOWOffline.version === 'test-v2' && WOWOffline.ready", timeout=120000)
        pg.wait_for_timeout(1500)
        keys = pg.evaluate('caches.keys()')
        check('update: the new offline copy replaces the old one', 'wow-test-v2' in keys and ('wow-' + old) not in keys, keys)
        check('after an update the learner is still there', pg.evaluate("document.getElementById('app').dataset.screen") == 'home')
        check('no page errors', not errs, errs[:3])
        b.close()
    srv.shutdown()
    # The Android build is untouched
    adir = tempfile.mkdtemp(prefix='wow-apk-')
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'build-web.mjs'), '--dir', adir], check=True, capture_output=True)
    page = open(os.path.join(adir, 'index.html'), encoding='utf-8').read()
    check('Android build: no service worker, no manifest, no offline script', not os.path.exists(os.path.join(adir, 'sw.js')) and 'serviceWorker' not in page and 'manifest.webmanifest' not in page)
    print('ALL PASSED' if ok else 'SOME FAILED')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main(*sys.argv[1:])
