"""The APK build (tools/build-web.mjs --dir): separate files served over HTTP like the app's
private origin. Every picture must load in the app and inside both games, the games must open
from their own pages, the entry page must stay small, and nothing may be base64-embedded."""
import functools, http.server, os, re, subprocess, sys, tempfile, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
ok = True
def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{str(info)[:300]}]'))
    ok = ok and bool(cond)

BROKEN = """(()=>{const bad=[];for(const i of document.images){if(i.complete&&i.naturalWidth===0&&i.getAttribute('src'))bad.push(i.getAttribute('src').slice(0,60))}return bad})()"""

def main(_path=None):
    out = tempfile.mkdtemp(prefix='wow-dir-')
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'build-web.mjs'), '--dir', out], check=True, capture_output=True)
    page = open(os.path.join(out, 'index.html'), encoding='utf-8').read()
    check('entry page is small (< 3 MB)', len(page.encode()) < 3_000_000, len(page.encode()))
    check('no base64 images in the entry page', 'data:image/' not in page)
    check('games are separate pages', '@src:games/chess/index.html' in page and '@src:games/durak/index.html' in page)
    for g in ('chess', 'durak'):
        gp = open(os.path.join(out, 'games', g, 'index.html'), encoding='utf-8').read()
        check(f'{g}: no base64 images inside the game page', 'data:image/' not in gp)
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=out)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{srv.server_address[1]}/index.html'
    prog = '{"nick":"Сова","level":1,"lang":"uk","xp":300,"visits":3,"_wowProgress":{"revision":3,"resetRevision":0}}'
    errs, missing = [], []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={'width': 390, 'height': 844})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('response', lambda r: missing.append(r.url) if r.status >= 400 else None)
        pg.add_init_script("window.__s=%r; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};" % prog)
        pg.goto(url); pg.wait_for_timeout(800)
        for tab in ['home', 'learn', 'practice', 'library', 'arcade']:
            pg.click(f'#nav [data-nav={tab}]'); pg.wait_for_timeout(500)
            bad = pg.evaluate(BROKEN)
            check(f'{tab}: every picture loads', not bad, bad)
        bg = pg.evaluate("getComputedStyle(document.querySelector('body')).backgroundImage + '|' + [...document.querySelectorAll('*')].map(e=>getComputedStyle(e).backgroundImage).filter(x=>x.includes('url(')).slice(0,3).join('|')")
        check('CSS pictures point to files, not data', 'data:' not in bg, bg[:200])
        for act, name in [('launchChess', 'chess'), ('launchDurak', 'durak')]:
            pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(300)
            pg.click(f'[data-act={act}]')
            pg.wait_for_function("(()=>{const f=document.querySelector('#stage iframe');try{return f.contentDocument.body.innerText.length>50}catch(e){return false}})()", timeout=30000)
            pg.wait_for_timeout(1500)
            fr = pg.frames[-1]
            bad = fr.evaluate(BROKEN)
            n = fr.evaluate("document.images.length")
            check(f'{name}: opens from its own page and all {n} pictures load', n > 5 and not bad, bad)
            pg.click('.chess-toolbar [data-nav=arcade]'); pg.wait_for_timeout(300)
        b.close()
    srv.shutdown()
    check('no failed requests', not missing, missing[:5])
    check('no page errors', not errs, errs[:3])
    print('ALL PASSED' if ok else 'SOME FAILED')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main(*sys.argv[1:])
