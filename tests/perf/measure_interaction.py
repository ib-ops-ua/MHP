"""Tap reaction and frame rate, Lite vs Повний, in Chromium with the CPU slowed down 6× (a stand-in
for the Helio A22 of the Redmi A1; not a device measurement — final acceptance is on the phone).

Tap reaction: from the tap to the next painted frame (pointerdown → second requestAnimationFrame).
Frame rate: frames painted per second while a game animates (chess: Russia's move; durak: a bout).
Usage: python3 tests/perf/measure_interaction.py [runs]"""
import functools, http.server, json, os, statistics, subprocess, sys, tempfile, threading, time
from playwright.sync_api import sync_playwright

ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
RUNS = int(sys.argv[1]) if len(sys.argv) > 1 else 3

TAP = """() => new Promise(res => { const t0 = performance.now();
  requestAnimationFrame(() => requestAnimationFrame(() => res(performance.now() - t0))); })"""
FPS = """(ms) => new Promise(res => { let n = 0, worst = 0, last = performance.now(); const t0 = last;
  (function f(now) { n++; worst = Math.max(worst, now - last); last = now;
    if (now - t0 < ms) requestAnimationFrame(f); else res([n * 1000 / (now - t0), worst]); })(t0); })"""


def serve(out):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=out))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}/index.html'


def run(b, url, gfx):
    prog = {'nick': 'Сова', 'level': 1, 'lang': 'uk', 'xp': 300, 'visits': 3, 'controls': {'1-0': True},
            'settings': {'gfx': gfx}, '_wowProgress': {'revision': 3, 'resetRevision': 0}}
    ctx = b.new_context(viewport={'width': 360, 'height': 728}, device_scale_factor=2, has_touch=True)
    ctx.add_init_script("window.__s=%s; window.MHPAndroid={readProgress(){return window.__s}, writeProgress(x){window.__s=x;return true}, setCanGoBack(){}};"
                        % json.dumps(json.dumps(prog)))
    pg = ctx.new_page()
    cdp = ctx.new_cdp_session(pg)
    cdp.send('Emulation.setCPUThrottlingRate', {'rate': 6})
    pg.goto(url); pg.wait_for_function("document.getElementById('app')?.dataset.screen === 'home'", timeout=120000)
    pg.wait_for_timeout(1500)
    taps = []
    for tab in ['learn', 'practice', 'career', 'arcade', 'home'] * 2:
        pg.evaluate("window.__tap = null; document.addEventListener('pointerdown', () => { window.__tap = (" + TAP + ")(); }, {once: true, capture: true})")
        pg.click(f'#nav [data-nav={tab}]')
        taps.append(pg.evaluate('window.__tap'))
        pg.wait_for_timeout(250)
    r = {'tap_ms_median': statistics.median(taps), 'tap_ms_worst': max(taps)}
    # chess: Russia moves first, the piece slides across the board
    pg.click('#nav [data-nav=arcade]'); pg.wait_for_timeout(300); pg.click('[data-act=launchChess]')
    pg.wait_for_function("(()=>{const f=document.querySelector('#stage iframe');try{return f.contentDocument.body.innerText.length>50}catch(e){return false}})()", timeout=120000)
    fr = pg.frames[-1]
    fr.wait_for_function("typeof g === 'object'", timeout=60000)
    fps, worst = fr.evaluate(FPS, 2500)
    r.update(chess_fps=fps, chess_worst_frame_ms=worst)
    pg.click('.chess-toolbar [data-nav=arcade]'); pg.wait_for_timeout(300)
    # durak: the bots' first attack and the table animation
    pg.click('[data-act=launchDurak]')
    pg.wait_for_function("(()=>{const f=document.querySelector('#stage iframe');try{return f.contentDocument.body.innerText.length>50}catch(e){return false}})()", timeout=120000)
    fr = pg.frames[-1]
    fps, worst = fr.evaluate(FPS, 2500)
    r.update(durak_fps=fps, durak_worst_frame_ms=worst)
    ctx.close()
    return r


def main():
    out = tempfile.mkdtemp(prefix='wow-perf-')
    subprocess.run(['node', os.path.join(ROOT, 'tools', 'build-web.mjs'), '--dir', out], check=True, capture_output=True)
    srv, url = serve(out)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for gfx in ['lite', 'full']:
            runs = [run(b, url, gfx) for _ in range(RUNS)]
            med = {k: round(statistics.median(x[k] for x in runs), 1) for k in runs[0]}
            print(gfx, json.dumps(med), flush=True)
        b.close()
    srv.shutdown()


if __name__ == '__main__':
    main()
