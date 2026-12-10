"""An engine older than Chrome/WebView 80 (Android 10–11 without updates) cannot load the app's
scripts; the page must say what to update instead of staying blank (09.12.2026). Also checks that
the app's own code and the games use no syntax newer than Chrome 80 («||=», «??=», «&&=»)."""
import glob, os, re, sys
from playwright.sync_api import sync_playwright

ok = True
def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{info}]')); ok = ok and bool(cond)

ROOT = os.path.join(os.path.dirname(__file__), '..', '..', 'web')
bad = []
for f in glob.glob(os.path.join(ROOT, 'src', '**', '*.js'), recursive=True) + glob.glob(os.path.join(ROOT, 'games', '*', 'index.html')):
    for i, line in enumerate(open(f, encoding='utf-8'), 1):
        code = re.sub(r'//.*$', '', line)
        if re.search(r'(\|\||\?\?|&&)=', code):
            bad.append(f'{os.path.relpath(f, ROOT)}:{i}')
check('no logical assignment (needs Chrome 85) in app code and games', not bad, bad[:5])

with sync_playwright() as p:
    b = p.chromium.launch()
    for lang, word in (('uk-UA', 'Потрібно оновити'), ('en-US', 'Please update')):
        ctx = b.new_context(locale=lang); pg = ctx.new_page()
        # An old engine cannot parse the probe script, so its flag never gets set.
        pg.add_init_script("Object.defineProperty(window, '__mhpModern', {configurable: false, get(){ return undefined; }, set(v){}});")
        pg.goto('file://' + os.path.abspath(sys.argv[1])); pg.wait_for_timeout(700)
        t = pg.inner_text('body')
        check(f'old engine ({lang}): the page asks to update Android System WebView', word in t and 'Android System WebView' in t, t[:120])
        ctx.close()
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + os.path.abspath(sys.argv[1])); pg.wait_for_timeout(700)
    t = pg.inner_text('body')
    check('current engine: the app starts normally, no update message', 'Android System WebView' not in t and not errs, (t[:80], errs[:2]))
    # Under the Android app's Content-Security-Policy (no eval) the app must still start: build 26's
    # first guard used new Function(), which this CSP blocks, and the emulator caught it.
    import http.server, threading, functools, re as _re
    csp = _re.search(r'CSP = "(.*?)";', ' '.join(open(os.path.join(ROOT, '..', 'android', 'app', 'src', 'main', 'java', 'ua', 'mhp', 'traininggame', 'AssetOrigin.java'), encoding='utf-8').read().replace('"\n            + "', '').split()))
    policy = csp.group(1) if csp else ''
    html = open(os.path.abspath(sys.argv[1]), 'rb').read()
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Security-Policy', policy); self.end_headers(); self.wfile.write(html)
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(f'http://127.0.0.1:{srv.server_address[1]}/index.html'); pg.wait_for_timeout(900)
    t = pg.inner_text('body')
    check("under the app's CSP (no eval) the app starts normally", bool(policy) and 'unsafe-eval' not in policy and 'Android System WebView' not in t and len(t) > 50, (policy[:60], t[:80], errs[:2]))
    srv.shutdown()
    b.close()
print('ALL PASSED' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
