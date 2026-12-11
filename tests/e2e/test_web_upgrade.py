"""Web upgrades with the learner's own progress (owner request 10.12.2026): an older published build →
the current one, in a real browser profile, nothing written into the storage by the test.

    python3 tests/e2e/test_web_upgrade.py <new single html> <new pwa dir> <old commit> [<old commit> ...]
    ENGINE=chromium|firefox|webkit   EMIT=1 prints screenshots into the log (WOWSHOT markers)

For every old commit:
  A) the single HTML file: the old file is opened, played (intro with a call sign, quiz and
     true/false of module 1 answered from MHP_DATA), then replaced at the same place by the new
     file and opened again; every stored field must be the same, the screen must show the same
     call sign, XP and ✓, and the new build must really be running (library search box);
  B) the web version (PWA, offline copy, service worker): the old version is installed from a local
     server, played, then the server switches to the new version; after the update the progress
     must be the same and the new version must be the one running.
The same play steps are used by tests/android/upgrade_chain.py on the emulators, so this run also
proves those steps work on each old build.
"""
import base64, functools, http.server, io, json, os, re, shutil, subprocess, sys, tempfile, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if len(sys.argv) >= 4:
    NEW_HTML, NEW_PWA, OLD = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3:]
else:
    # from run_all.sh (one argument, the new single file): the web version is built here and the
    # upgrade starts from build 27 (057e268), the last build testers had before this round
    NEW_HTML, OLD = os.path.abspath(sys.argv[1]), ['prev/v27' if os.path.isdir(os.path.join(ROOT, 'prev', 'v27')) else '057e268']
    NEW_PWA = tempfile.mkdtemp(prefix='newpwa-')
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'build-pwa.mjs'), NEW_PWA], cwd=ROOT, check=True, capture_output=True)
ENGINE = os.environ.get('ENGINE', 'chromium')
EMIT = os.environ.get('EMIT') == '1'
KEY = 'mhp_alpha_v01_visual_preview2_progress'
ok = True
SOLVER = open(os.path.join(ROOT, 'tests', 'android', 'upgrade_chain.py'), encoding='utf-8').read().split('SOLVER = r"""')[1].split('"""')[0]


def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + f'[{ENGINE}] ' + name + ('' if cond else f'  [{str(info)[:300]}]'), flush=True)
    ok = ok and bool(cond)


def shot(pg, name):
    path = f'/tmp/webup-shots/{ENGINE}-{name}.png'
    os.makedirs('/tmp/webup-shots', exist_ok=True)
    pg.screenshot(path=path)
    if EMIT:
        from PIL import Image
        im = Image.open(path).convert('RGB'); im.thumbnail((480, 1000)); buf = io.BytesIO(); im.save(buf, 'JPEG', quality=62)
        b64 = base64.b64encode(buf.getvalue()).decode()
        print(f'WOWSHOT-BEGIN web upgrade {ENGINE} | {name}', flush=True)
        for i in range(0, len(b64), 2000): print(b64[i:i + 2000])
        print('WOWSHOT-END', flush=True)


def resolve(commit):
    """A commit of this repository, or a folder with an old build's sources (prev/v26), or a build
    number that has such a folder (the snapshot repository has no history)."""
    for cand in (commit, os.path.join(ROOT, commit), os.path.join(ROOT, 'prev', commit), os.path.join(ROOT, 'prev', f'v{commit}')):
        if os.path.isdir(cand) and os.path.isdir(os.path.join(cand, 'web')):
            return os.path.abspath(cand)
    return None


def build_old(commit):
    src = resolve(commit)
    tag = re.sub(r'\W+', '-', commit).strip('-')
    out = f'/tmp/webup-old-{tag}'
    if src:
        if not os.path.exists(out + '.html'):
            subprocess.run(['node', 'tools/build-web.mjs', '--out', out + '.html'], cwd=src, check=True, capture_output=True)
            if os.path.exists(os.path.join(src, 'tools', 'build-pwa.mjs')):
                subprocess.run(['node', 'tools/build-pwa.mjs', out + '-pwa'], cwd=src, check=True, capture_output=True)
        return out + '.html', (out + '-pwa' if os.path.isdir(out + '-pwa') else None)
    if os.path.exists(out + '.html'):
        return out + '.html', (out + '-pwa' if os.path.isdir(out + '-pwa') else None)
    wt = tempfile.mkdtemp(prefix='wt-')
    subprocess.run(['git', '-C', ROOT, 'worktree', 'add', '-f', wt, commit], check=True, capture_output=True)
    try:
        r = subprocess.run(['node', 'tools/build-web.mjs', '--out', out + '.html'], cwd=wt, capture_output=True, text=True)
        if r.returncode:  # very old builds wrote to a fixed place
            subprocess.run(['node', 'tools/build-web.mjs'], cwd=wt, check=True, capture_output=True)
            cand = [os.path.join(wt, p) for p in ('dist/index.html', 'dist/wow.html', 'build/index.html') if os.path.exists(os.path.join(wt, p))]
            shutil.copy(cand[0], out + '.html')
        pwa = None
        if os.path.exists(os.path.join(wt, 'tools', 'build-pwa.mjs')):
            subprocess.run(['node', 'tools/build-pwa.mjs', out + '-pwa'], cwd=wt, check=True, capture_output=True)
            pwa = out + '-pwa'
    finally:
        subprocess.run(['git', '-C', ROOT, 'worktree', 'remove', '--force', wt], capture_output=True)
    return out + '.html', pwa


def scr(pg):
    return pg.evaluate("document.getElementById('app')?.dataset.screen")


def click(pg, sel, ms=500):
    pg.evaluate(f"(()=>{{const b=document.querySelector({json.dumps(sel)});if(b){{b.scrollIntoView({{block:'center'}});b.click()}}}})()")
    pg.wait_for_timeout(ms)
    close(pg)


def close(pg):
    for _ in range(4):
        if not pg.evaluate("document.querySelector('#overlay')?.children.length"):
            return
        pg.evaluate("(document.querySelector('#overlay [data-act=cancelModal], #overlay [data-act=closeModal], #overlay [data-act=rankOk]')||[...document.querySelectorAll('#overlay button')].pop())?.click()")
        pg.wait_for_timeout(200)


def nav(pg, x):
    close(pg)
    for _ in range(5):
        if pg.evaluate(f"!!document.querySelector('#nav [data-nav={x}]')"):
            break
        pg.evaluate('window.MHPBack && window.MHPBack()'); pg.wait_for_timeout(250)
        pg.evaluate("document.querySelector('#overlay [data-act=confirmExit]')?.click()"); pg.wait_for_timeout(250)
    click(pg, f'#nav [data-nav={x}]')


def play(pg, tag):
    pg.evaluate(SOLVER)
    for _ in range(2):
        click(pg, '[data-act="introNext"]')
    pg.fill('#nick', 'Ланцюг')
    click(pg, '[data-act="introNext"]', 800)
    check(f'{tag}: intro finished', scr(pg) not in ('intro', None), scr(pg))
    for game, fn in (('quiz', '__answer'), ('tf', '__tf')):
        nav(pg, 'learn'); click(pg, '[data-module="0"]'); click(pg, '[data-nav="gameMenu"]'); click(pg, f'[data-game="{game}"]')
        pg.evaluate("[...document.querySelectorAll('#overlay button')].pop()?.click()"); pg.wait_for_timeout(300)
        n = 0
        while scr(pg) == 'play' and n < 25:
            if pg.evaluate("!!document.querySelector('[data-answer]:not([disabled]), [data-tf]:not([disabled])')"):
                r = pg.evaluate(f'window.{fn}("uk")')
                if r != 'ok':
                    check(f'{tag}: {game} answered', False, r); break
                pg.wait_for_timeout(250)
            pg.evaluate("document.querySelector('[data-act=questionNext], [data-act=tfNext], [data-act=completeGame]')?.click()")
            pg.wait_for_timeout(350); n += 1
        close(pg)
        check(f'{tag}: {game} played to the result', scr(pg) != 'play', scr(pg))


def stored(pg):
    raw = pg.evaluate(f'localStorage.getItem({json.dumps(KEY)})')
    d = json.loads(raw or '{}')
    return d['progress'] if isinstance(d.get('progress'), dict) else d


def flat(d, pre=''):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict) and v:
            out.update(flat(v, f'{pre}{k}.'))
        else:
            out[f'{pre}{k}'] = v
    return out


def look(pg, tag):
    nav(pg, 'home'); shot(pg, f'{tag}-home')
    txt = pg.inner_text('body')
    click(pg, '#rankBtn'); shot(pg, f'{tag}-progress')
    nav(pg, 'learn'); click(pg, '[data-module="0"]'); click(pg, '[data-nav="gameMenu"]'); shot(pg, f'{tag}-trainings')
    menu = pg.evaluate("[...document.querySelectorAll('[data-game]')].map(b=>b.dataset.game+':'+(b.innerText.includes('✓')?'done':'-')).join(' ')")
    nav(pg, 'home')
    return txt, menu


def compare(tag, before, after, txt, menu, xp):
    game = ('wowMatchReservationsV1', 'wowPackedMatchesV1', 'wowGameAwardsV1')  # chess and durak, removed in build 32
    changed = {k: (before[k], after.get(k)) for k in before if k != 'visits' and not k.startswith('_wowProgress') and k.split('.')[0] not in game and after.get(k) != before[k]}
    check(f'{tag}: every stored field kept ({len(before)} fields)', not changed, changed)
    plain = re.sub(r'[\s  ]', '', txt)
    check(f'{tag}: the screen shows the call sign and XP {xp}', 'Ланцюг' in txt and str(xp) in plain, txt[:160])
    check(f'{tag}: trainings done before the update keep their ✓', 'quiz:done' in menu and 'tf:done' in menu, menu)


def new_running(pg):
    nav(pg, 'library')
    return pg.locator('#libSearch').count() == 1 and pg.evaluate("!!document.querySelector('[data-act=lawRead]')")


with sync_playwright() as p:
    b = getattr(p, ENGINE).launch()
    for commit in OLD:
        old_html, old_pwa = build_old(commit)
        # A) single HTML file replaced in place
        d = tempfile.mkdtemp(prefix='webup-')
        page_file = os.path.join(d, 'MHP.html')
        shutil.copy(old_html, page_file)
        ctx = b.new_context(viewport={'width': 412, 'height': 860})
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('file://' + page_file); pg.wait_for_timeout(1500)
        commit_tag = re.sub(r'\W+', '-', commit).strip('-')
        tag = f'{commit} file'
        play(pg, tag)
        before = flat(stored(pg)); xp = before.get('xp')
        txt, menu = look(pg, f'{commit_tag}-file-old')
        check(f'{tag}: progress earned by playing (XP {xp}, {menu})', bool(xp) and 'quiz:done' in menu, (xp, menu))
        shutil.copy(NEW_HTML, page_file)
        pg.reload(); pg.wait_for_timeout(2000)
        after = flat(stored(pg))
        txt, menu = look(pg, f'{commit_tag}-file-new')
        compare(f'{tag} → new file', before, after, txt, menu, xp)
        check(f'{tag} → new file: the new build is running (library search)', new_running(pg))
        check(f'{tag}: no page errors', not errs, errs[:3])
        ctx.close()
        # B) web version with the offline copy
        if not old_pwa:
            print(f'NOT RUN [{ENGINE}] {commit}: that build had no web version (PWA)', flush=True)
            continue
        site = tempfile.mkdtemp(prefix='site-')
        live = os.path.join(site, 'mhp')
        shutil.copytree(old_pwa, live, copy_function=shutil.copy)
        class Q(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
            def end_headers(self):
                self.send_header('Cache-Control', 'no-cache')
                super().end_headers()
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=site))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{srv.server_address[1]}/mhp/'
        ctx = b.new_context(viewport={'width': 412, 'height': 860})
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(url); pg.wait_for_timeout(1500)
        tag = f'{commit} web'
        try:
            pg.wait_for_function('window.WOWOffline && WOWOffline.ready', timeout=180000)
            v_old = pg.evaluate('WOWOffline.version')
        except Exception as e:
            v_old = None
            print(f'INFO [{ENGINE}] {tag}: offline copy not confirmed ({str(e)[:80]})', flush=True)
        play(pg, tag)
        before = flat(stored(pg)); xp = before.get('xp')
        look(pg, f'{commit_tag}-web-old')
        # the site switches to the new version
        # copied with fresh file times, as a deploy does (copytree keeps the build times, and a new
        # build made before the old one then looks «not modified» to the test server: 304)
        shutil.rmtree(live); shutil.copytree(NEW_PWA, live, copy_function=shutil.copy)
        # as a learner does: opens the site again, keeps using it, opens it once more later
        pg.reload(); pg.wait_for_timeout(2000)
        t0 = __import__('time').time()
        v_new = None
        try:
            # the new offline copy downloads in the background; the old one keeps working meanwhile
            # the new version is complete and active when the old copy has been removed
            pg.wait_for_function(f"caches.keys().then(k => !k.includes('wow-{v_old}') && k.some(x => x.startsWith('wow-') && x !== 'wow-docs'))", timeout=240000, polling=1000)
        except Exception as e:
            print(f'INFO [{ENGINE}] {tag}: new offline copy not seen ({str(e)[:80]})', flush=True)
        pg.wait_for_timeout(3000)
        pg.reload(); pg.wait_for_timeout(3000)
        try:
            pg.wait_for_function('window.WOWOffline && WOWOffline.ready', timeout=120000)
            v_new = pg.evaluate('WOWOffline.version')
        except Exception:
            v_new = pg.evaluate('window.WOWOffline && WOWOffline.version')
        print(f'INFO [{ENGINE}] {tag}: update took {__import__("time").time() - t0:.0f} s', flush=True)
        check(f'{tag}: the new version is running after the update ({v_old} → {v_new})', bool(v_new) and v_new != v_old and new_running(pg), (v_old, v_new))
        after = flat(stored(pg))
        txt, menu = look(pg, f'{commit_tag}-web-new')
        compare(f'{tag} → new version', before, after, txt, menu, xp)
        check(f'{tag}: no page errors', not errs, errs[:3])
        ctx.close(); srv.shutdown()
    b.close()
print('ALL PASSED' if ok else 'SOME FAILED'); sys.exit(0 if ok else 1)
