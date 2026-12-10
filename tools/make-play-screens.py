"""Store screenshots for Google Play from the current build (folder build served over HTTP, so the
library search works as in the app). Phone 1080×1920 (360×640 at 3×), 10" tablet 1600×2560
(800×1280 at 2×), Ukrainian and English, 8 screens each.

    python3 tools/make-play-screens.py <out dir>
"""
import functools, http.server, json, os, subprocess, sys, tempfile, threading
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else 'play-assets')
os.makedirs(OUT, exist_ok=True)
site = tempfile.mkdtemp(prefix='play-')
subprocess.run(['node', os.path.join(ROOT, 'tools', 'build-web.mjs'), '--dir', site], check=True, capture_output=True)


class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=site))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_address[1]}/index.html'
PROG = {'nick': 'Сова', 'nickAuto': False, 'level': 2, 'xp': 1340, 'visits': 9,
        'controls': {f'1-{i}': True for i in range(5)}, 'exams': {'1': {'passed': True, 'correct': 14, 'percent': 88}},
        'games': {'quiz:1:0': True, 'tf:1:0': True, 'matching:1:0': True}, 'settings': {'sound': False},
        '_wowProgress': {'revision': 3, 'resetRevision': 0}}


def go(pg, steps):
    for s in steps:
        if s.startswith('js:'):
            pg.evaluate(s[3:])
        elif s.startswith('wait:'):
            pg.wait_for_timeout(int(s[5:]))
        else:
            pg.evaluate(f"(()=>{{const b=document.querySelector({json.dumps(s)});if(b){{b.scrollIntoView({{block:'center'}});b.click()}}}})()")
            pg.wait_for_timeout(500)
        pg.evaluate("[...document.querySelectorAll('#overlay [data-act=cancelModal], #overlay [data-act=closeModal], #overlay [data-act=rankOk]')].forEach(b=>b.click())")
    pg.evaluate('scrollTo(0,0)')


def screens(lang):
    q = 'комбатант' if lang == 'uk' else 'combatant'
    search = f"js:(()=>{{const i=document.getElementById('libSearch');i.value={json.dumps(q)};i.dispatchEvent(new Event('input',{{bubbles:true}}))}})()"
    return [
        ('01-home', ['#nav [data-nav=home]']),
        ('02-learn', ['#nav [data-nav=learn]']),
        ('03-theory', ['#nav [data-nav=learn]', '[data-module="0"]', '[data-nav="theory"]']),
        ('04-quiz', ['#nav [data-nav=learn]', '[data-module="0"]', '[data-nav="gameMenu"]', '[data-game="quiz"]', 'js:[...document.querySelectorAll("#overlay button")].pop()?.click()']),
        ('05-library', ['#nav [data-nav=library]']),
        ('06-search', ['#nav [data-nav=library]', search, 'wait:3500']),
        ('07-progress', ['#nav [data-nav=home]', '#rankBtn']),
        ('08-chess', ['#nav [data-nav=arcade]', '[data-act=launchChess]', 'wait:2500']),
    ]


with sync_playwright() as p:
    b = p.chromium.launch()
    for dev, w, h, dpr in (('phone', 360, 640, 3), ('tablet10', 800, 1280, 2)):
        for lang in ('uk', 'en'):
            for name, steps in screens(lang):
                pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=dpr, has_touch=True)
                pg.add_init_script("window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};"
                                   % json.dumps(json.dumps(dict(PROG, lang=lang), ensure_ascii=False)))
                pg.goto(URL)
                pg.wait_for_timeout(900)
                go(pg, steps)
                pg.wait_for_timeout(700)
                path = os.path.join(OUT, f'{dev}-{lang}-{name}.png')
                pg.screenshot(path=path)
                pg.close()
                print(path)
    b.close()
srv.shutdown()
