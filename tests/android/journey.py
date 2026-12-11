"""Learner journey on a real Android emulator (debug APK, WebView debugging is on in debug builds).

Drives the app's own WebView over the Chrome DevTools protocol and, for the things a desktop
browser cannot prove, uses real Android input (adb taps, swipes, text, hardware Back, rotation,
system font size, screen size). Prints PASS/FAIL/INFO lines and, between WOWSHOT markers, JPEG
screenshots as base64 so they can be read from the job log.
Usage (on the runner, emulator booted, app installed): python3 tests/android/journey.py
"""
import base64, io, json, os, re, subprocess, sys, time, urllib.request

import websocket  # websocket-client
from PIL import Image

PKG = 'ua.mhp.traininggame'
ok = True
PLAN = ['first start', 'intro by touch and keyboard', 'progress after the process is killed', 'reinstall over itself',
        'theory and Back', 'quiz', 'matching by finger', 'crossword with keyboard', 'large system font',
        'tablet screen', 'encyclopedia', 'backup file picker', 'Back leaves the app', 'health (logcat, memory)',
        'rotation and landscape']
DONE, CURRENT, COUNTS, NICK = [], [None], {'PASS': 0, 'FAIL': 0}, ['Tester']
APK = sys.argv[1] if len(sys.argv) > 1 else 'app-debug.apk'  # the build under test (CI: the minified qa build)


def section(name):
    if CURRENT[0]:
        DONE.append(CURRENT[0])
    CURRENT[0] = name
    print(f'---- {name}', flush=True)


def check(name, cond, info=''):
    global ok
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{str(info)[:300]}]'), flush=True)
    COUNTS['PASS' if cond else 'FAIL'] += 1
    ok = ok and bool(cond)


def not_run(name, why):
    """A check the device itself cannot take part in (not an app result): said in the log, not counted as a pass."""
    print(f'NOT RUN {name}  [{why}]', flush=True)
    COUNTS['NOT_RUN_CHECKS'] = COUNTS.get('NOT_RUN_CHECKS', 0) + 1


def summary(blocked=None):
    """PASS / FAIL (the app) / BLOCKED (the emulator stopped answering) / NOT RUN. A blocked run is not a pass."""
    if CURRENT[0] and not blocked:
        DONE.append(CURRENT[0])
    not_run = [n for n in PLAN if n not in DONE and n != blocked]
    if blocked:
        print(f'BLOCKED {blocked}', flush=True)
    for n in not_run:
        print(f'NOT RUN {n}', flush=True)
    print(f"SUMMARY PASS={COUNTS['PASS']} FAIL={COUNTS['FAIL']} BLOCKED={1 if blocked else 0} NOT_RUN={len(not_run)}", flush=True)
    if COUNTS['FAIL']:
        print('::error::Android journey: app checks failed', flush=True)
        return 1
    if blocked:
        print(f'::error::Android journey BLOCKED by the emulator at «{blocked}»; {len(not_run)} sections not run (not counted as passed)', flush=True)
        return 3
    return 0


def info(name, value):
    print(f'INFO {name}: {value}', flush=True)


def sh(cmd, timeout=60):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout).stdout.strip()


def emit(name, b64):
    print(f'WOWSHOT-BEGIN {name}', flush=True)
    for i in range(0, len(b64), 2000):
        print(b64[i:i + 2000])
    print('WOWSHOT-END', flush=True)


def native_shot(name):
    """Screenshot taken by the emulator on the host (emulator console), not by `screencap` inside
    Android: on the CI emulator every guest screencap run preceded a whole-system freeze
    (runs 47938605605 and 47940941609: the logcat stops right after a screencap process starts)."""
    if os.environ.get('WOW_SHOTS') != '1':
        # Off by default: on the CI emulator (software GPU) a screen capture of either kind
        # preceded the whole emulator freezing (runs 47938605605, 47940941609, 47945611775).
        return
    time.sleep(2)  # the emulator's software GPU paints ~1 s after the DOM changes
    path = f'/tmp/wowshot-{os.getpid()}.png'
    if os.path.exists(path):
        os.remove(path)
    out = sh(f'adb emu screenrecord screenshot {path}', timeout=60)
    if not os.path.exists(path):
        info(f'screenshot {name} skipped (emulator console)', out[-120:])
        return
    im = Image.open(path).convert('RGB')
    im.thumbnail((540, 1200))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=55)
    emit(name, base64.b64encode(buf.getvalue()).decode())


# Android 12 (API 31) prints «mResumedActivity» where Android 14–15 print «topResumedActivity»
# (compat run 48369896890): look for either.
def top_activity():
    return sh("adb shell dumpsys activity activities | grep -m1 -E 'topResumedActivity|mResumedActivity|ResumedActivity:'")


def front():
    return PKG in top_activity()


class CDP:
    def __init__(self):
        self.ws = None
        self.n = 0

    def connect(self, tries=20):
        last = ''
        for _ in range(tries):
            pid = sh(f'adb shell pidof {PKG}')
            if pid:
                sh(f'adb forward --remove tcp:9222')
                sh(f'adb forward tcp:9222 localabstract:webview_devtools_remote_{pid.split()[0]}')
                try:
                    targets = json.load(urllib.request.urlopen('http://127.0.0.1:9222/json/list', timeout=5))
                    pages = [t for t in targets if t.get('type') == 'page' and t.get('webSocketDebuggerUrl')]
                    if pages:
                        self.ws = websocket.create_connection(pages[0]['webSocketDebuggerUrl'], timeout=60,
                                                              suppress_origin=True)
                        self.n = 0
                        info('seconds until the app rendered', self.ready())
                        return True
                except Exception as e:  # WebView not ready yet
                    last = e
            time.sleep(1)
        raise RuntimeError(f'cannot reach the WebView over DevTools: {last}')

    def ready(self, limit=90):
        """The 14 MB page takes seconds to parse on the emulator: wait until the app has rendered."""
        t0 = time.time()
        while time.time() - t0 < limit:
            try:
                if self.js("document.readyState === 'complete' && !!document.getElementById('app')?.dataset.screen"):
                    time.sleep(1)
                    return round(time.time() - t0, 1)
            except Exception:
                pass
            time.sleep(1)
        raise RuntimeError('the app did not render within %d s' % limit)

    def call(self, method, **params):
        self.n += 1
        self.ws.send(json.dumps({'id': self.n, 'method': method, 'params': params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get('id') == self.n:
                if 'error' in m:
                    raise RuntimeError(m['error'])
                return m.get('result', {})

    def js(self, expr, wait=False):
        try:
            r = self.call('Runtime.evaluate', expression=expr, returnByValue=True, awaitPromise=wait)
        except (websocket.WebSocketTimeoutException, websocket.WebSocketConnectionClosedException) as e:
            # The 2-core CI emulator sometimes stalls for a minute; reconnect once before failing.
            info('DevTools link dropped, reconnecting once', repr(e))
            self.connect()
            r = self.call('Runtime.evaluate', expression=expr, returnByValue=True, awaitPromise=wait)
        if 'exceptionDetails' in r:
            d = r['exceptionDetails']
            raise RuntimeError((d.get('exception') or {}).get('description') or d.get('text'))
        return r.get('result', {}).get('value')

    def shot(self, name):
        # Native screencap, not DevTools Page.captureScreenshot: on the API 34 emulator the DevTools
        # capture dropped the connection (run 47884306229). Native also shows the system bars.
        try:
            native_shot(name)
        except Exception as e:
            info(f'screenshot {name} failed', e)


W = CDP()
OFF = {'x': 0.0, 'y': 0.0, 'dpr': 1.0}


def screen():
    return W.js("document.getElementById('app').dataset.screen")


def click(sel):
    return W.js(f"(()=>{{const b=document.querySelector({json.dumps(sel)});if(!b)return false;b.click();return true}})()")


def rect(sel):
    return W.js(f"(()=>{{const e=document.querySelector({json.dumps(sel)});if(!e)return null;e.scrollIntoView({{block:'center'}});"
                f"const r=e.getBoundingClientRect();return [r.left,r.top,r.width,r.height]}})()")


def to_px(x, y):
    return int(x * OFF['dpr'] + OFF['x']), int(y * OFF['dpr'] + OFF['y'])


def tap(sel):
    r = rect(sel)
    if not r:
        return False
    time.sleep(0.3)
    r = W.js(f"(()=>{{const r=document.querySelector({json.dumps(sel)}).getBoundingClientRect();return [r.left,r.top,r.width,r.height]}})()")
    x, y = to_px(r[0] + r[2] / 2, r[1] + r[3] / 2)
    sh(f'adb shell input tap {x} {y}')
    time.sleep(0.8)
    return True


def dismiss_anr():
    """A slow emulator may show «… isn't responding» (launcher or this app): answer «Wait»."""
    focus = sh("adb shell dumpsys window | grep -m1 mCurrentFocus")
    if 'Not Responding' in focus:
        info('dismissing an ANR dialog', focus)
        sh('adb shell input keyevent KEYCODE_DPAD_DOWN'); sh('adb shell input keyevent KEYCODE_ENTER')
        time.sleep(2)


def back():
    sh('adb shell input keyevent 4')
    time.sleep(1.2)


def clear_overlay():
    for _ in range(4):
        if not W.js("document.querySelector('#overlay').children.length"):
            return
        W.js("(document.querySelector('#overlay [data-act=cancelModal], #overlay [data-act=closeModal], #overlay [data-act=rankOk]')"
             " || [...document.querySelectorAll('#overlay button')].pop())?.click()")
        time.sleep(0.4)


def nav(x):
    for _ in range(4):
        if W.js(f"!!document.querySelector('#nav [data-nav={x}]')"):
            break
        W.js("window.MHPBack && window.MHPBack()")
        time.sleep(0.4)
        click('#overlay [data-act=confirmExit]')
        time.sleep(0.4)
    clear_overlay()
    click(f'#nav [data-nav={x}]')
    time.sleep(0.8)


def open_game(g):
    nav('practice')
    click('[data-nav=gameMenu]')
    time.sleep(0.6)
    click(f'[data-game={g}]')
    time.sleep(0.8)
    W.js("[...document.querySelectorAll('#overlay button')].pop()?.click()")
    time.sleep(0.5)


def no_hscroll():
    return W.js("document.documentElement.scrollWidth <= innerWidth + 1")


LOGCAT = None


def responsive(limit=120):
    """Waits until adb answers again (the emulator can stall after a rotation); returns seconds waited."""
    t0 = time.time()
    while time.time() - t0 < limit:
        try:
            if subprocess.run(['adb', 'shell', 'echo', 'ok'], capture_output=True, text=True, timeout=10).stdout.strip() == 'ok':
                return round(time.time() - t0)
        except subprocess.TimeoutExpired:
            pass
        time.sleep(3)
    return None


def main():
    global LOGCAT
    sh('adb logcat -c')
    LOGCAT = subprocess.Popen('adb logcat -v time > journey-logcat.txt', shell=True)
    info('device', f"Android {sh('adb shell getprop ro.build.version.release')}, {sh('adb shell wm size')}, {sh('adb shell wm density')}")
    info('WebView', sh("adb shell dumpsys package com.google.android.webview | grep -m1 versionName") or
         sh("adb shell dumpsys package com.android.webview | grep -m1 versionName"))
    # Test device hygiene: the emulator's slow launcher raises «Application Not Responding» dialogs
    # that steal focus and taps (run 48385219951) — stop the launcher (error dialogs stay on: hidden, they make Android kill a briefly slow app).
    sh('adb shell settings put global hide_error_dialogs 0')  # with hidden dialogs Android kills an app after a slow-emulator ANR (run 48394955047)
    sh('adb shell am force-stop com.android.launcher3')
    section('first start')
    # 1. fresh install, cold start
    sh(f'adb shell pm clear {PKG}')
    out = sh(f'adb shell am start -W -n {PKG}/.MainActivity')
    m = re.search(r'TotalTime: (\d+)', out)
    info('cold start (am start -W TotalTime, ms)', m.group(1) if m else out)
    W.connect()
    time.sleep(2)
    info('memory after the first start', ' '.join(sh(f"adb shell dumpsys meminfo {PKG} | grep -m1 'TOTAL PSS'").split()[:6]))
    check('fresh install opens the intro', screen() == 'intro', screen())
    W.shot('01-intro')
    # calibrate real taps: where does a native tap land in CSS pixels?
    # a transparent full-screen catcher, so the calibration tap cannot press anything in the app
    W.js("""(()=>{window.__pt=null;const d=document.createElement('div');d.style.cssText='position:fixed;top:0;right:0;bottom:0;left:0;z-index:99999';
      d.addEventListener('pointerdown',e=>{window.__pt=[e.clientX,e.clientY];setTimeout(()=>d.remove(),50)});document.body.append(d)})()""")
    sx, sy = 300, 300
    pt = None
    for attempt in range(4):
        # On Android 15 with 2 GB the first taps after start were lost (compat run 48369896890):
        # log the focused window, close system dialogs, and give a slow device time to deliver the tap.
        info('focused window', sh("adb shell dumpsys window | grep -m1 mCurrentFocus"))
        if attempt:
            dismiss_anr()
            sh('adb shell am broadcast -a android.intent.action.CLOSE_SYSTEM_DIALOGS')
            time.sleep(2)
            W.js("""(()=>{if(window.__pt)return;if(document.querySelector('#__cal'))return;const d=document.createElement('div');d.id='__cal';d.style.cssText='position:fixed;top:0;right:0;bottom:0;left:0;z-index:99999';
              d.addEventListener('pointerdown',e=>{window.__pt=[e.clientX,e.clientY];setTimeout(()=>d.remove(),50)});document.body.append(d)})()""")
        sh(f'adb shell input tap {sx} {sy}')
        for _ in range(10):
            pt = W.js('window.__pt')
            if pt:
                break
            time.sleep(0.5)
        if pt:
            break
    dpr = W.js('devicePixelRatio')
    OFF.update(dpr=dpr, x=sx - pt[0] * dpr, y=sy - pt[1] * dpr) if pt else None
    info('viewport (CSS px) / devicePixelRatio / WebView offset (px)',
         f"{W.js('[innerWidth, innerHeight]')} / {dpr} / {OFF['x']:.0f},{OFF['y']:.0f}")
    check('real taps reach the WebView', bool(pt), pt)
    section('intro by touch and keyboard')
    # 2. intro with real taps and the real keyboard
    for _ in range(2):
        tap('[data-act="introNext"]')
    tap('#nick')
    for _ in range(20):  # type once the on-screen keyboard is up, as a person would
        if 'mInputShown=true' in sh('adb shell dumpsys input_method | grep -m1 mInputShown'):
            break
        time.sleep(0.5)
    for attempt in range(3):
        sh("adb shell input keyevent KEYCODE_MOVE_END"); [sh('adb shell input keyevent KEYCODE_DEL') for _ in range(12)]
        for ch in 'Tester':  # one letter at a time: the emulator drops letters from a fast «input text»
            sh(f'adb shell input text {ch}')
            time.sleep(0.25)
        for _ in range(10):  # the slow CI emulator delivers the letters over several seconds
            if W.js("document.querySelector('#nick')?.value") == 'Tester':
                break
            time.sleep(0.5)
        got = W.js("document.querySelector('#nick')?.value")
        if got == 'Tester':
            break
        # `adb input text` loses letters while the emulator's keyboard is still binding to the field
        # (runs 47934921761, 47950387556: «Te»). Clear with real Delete keys and type again.
        info('keyboard: the emulator lost letters, typing again', got)
        sh('adb shell input keyevent 123 ' + ' '.join(['67'] * 12))  # MOVE_END, then DEL ×12
    W.shot('02-intro-nick-keyboard')
    check('real keyboard typed the call sign', W.js("document.querySelector('#nick')?.value") == 'Tester',
          W.js("document.querySelector('#nick')?.value"))
    sh('adb shell input keyevent 111')  # Escape closes the keyboard without Back
    for key in ('', '4'):  # the AOSP keyboard may ignore Escape; Back then only closes the keyboard
        if key:
            sh(f'adb shell input keyevent {key}')
        for _ in range(20):
            if 'mInputShown=true' not in sh('adb shell dumpsys input_method | grep -m1 mInputShown'):
                break
            time.sleep(0.5)
        else:
            continue
        break
    time.sleep(1.5)  # let the page settle at full height before measuring where «Далі» is
    for attempt in range(2):
        tap('[data-act="introNext"]')
        for _ in range(10):
            if screen() == 'home':
                break
            time.sleep(0.5)
        if screen() == 'home':
            break
        info('intro: the tap landed while the page was still moving, tapping again', screen())
    check('intro finished by real taps → home', screen() == 'home', screen())
    NICK[0] = (W.js("document.body.innerText").split('Привіт, ')[1].split('!')[0] if 'Привіт, ' in W.js("document.body.innerText") else 'Tester')
    W.shot('03-home')
    check('home: no sideways scrolling', no_hscroll())
    section('progress after the process is killed')
    # 3. progress survives the process being killed
    sh(f'adb shell am force-stop {PKG}')
    time.sleep(1)
    out = sh(f'adb shell am start -W -n {PKG}/.MainActivity')
    m = re.search(r'TotalTime: (\d+)', out)
    info('second start after force-stop (TotalTime, ms)', m.group(1) if m else out)
    W.connect()
    time.sleep(2)
    check('after force-stop and restart: home, call sign kept', screen() == 'home' and NICK[0] in W.js("document.body.innerText"),
          screen())
    section('reinstall over itself')
    # 3b. install the same APK over itself (what a tester does with a newer build signed by the
    # same key): Android must accept it and keep the progress
    out = sh(f'adb install -r {APK}', timeout=180)
    check('install over the installed build is accepted (same signing key)', 'Success' in out, out[-200:])
    sh(f'adb shell am start -W -n {PKG}/.MainActivity')
    W.connect()
    check('after installing over: progress and call sign kept', screen() == 'home' and NICK[0] in W.js("document.body.innerText"), screen())
    section('theory and Back')
    # 4. theory and the hardware Back button
    nav('learn')
    click('[data-module="0"]')
    time.sleep(0.6)
    click('[data-nav="theory"]')
    time.sleep(1)
    W.shot('04-theory')
    back()
    check('Back on theory returns inside the app', front() and screen() not in ('theory', 'intro'), screen())
    section('quiz')
    # 5. quiz: wrong answer by a real tap, docked «Далі», Back asks before leaving, rotation keeps the state
    open_game('quiz')
    wrong = W.js("""(()=>{const D=window.MHP_DATA,t=document.querySelector('#stage').innerText;
      for(const m of D.modules)for(const L of m.levels)for(const q of L.quizzes)if(t.includes(q.q.uk)){
        const b=[...document.querySelectorAll('[data-answer]')].find(b=>+b.dataset.answer!==q.a);
        b.id='wrongPick';return true}return false})()""")
    tap('#wrongPick') if wrong else None
    time.sleep(1)
    nb = W.js("(()=>{const b=document.querySelector('[data-act=questionNext]');if(!b)return null;const r=b.getBoundingClientRect();return [r.top,r.bottom,innerHeight]})()")
    check('quiz: a real tap answers; «Далі» is fully on screen', bool(nb) and nb[0] >= 0 and nb[1] <= nb[2] + 1, nb)
    W.shot('05-quiz-wrong')
    q_before = W.js("document.querySelector('.question')?.innerText")
    back()
    check('quiz: Back asks before leaving', W.js("!!document.querySelector('#overlay [data-act=confirmExit]')") and front())
    W.shot('06-quiz-back-dialog')
    clear_overlay()
    back()
    click('#overlay [data-act=confirmExit]')
    time.sleep(0.8)
    section('matching by finger')
    # 6. matching: one pair dragged with a real finger swipe, one pair by two real taps
    open_game('matching')
    before = W.js("document.querySelectorAll('.match-card.good').length")
    pair = W.js("document.querySelector('[data-matchleft]:not([disabled])')?.dataset.matchleft")
    a, b = rect(f'[data-matchleft="{pair}"]'), rect(f'[data-matchright="{pair}"]')
    if a and b:
        x1, y1 = to_px(a[0] + a[2] / 2, a[1] + a[3] / 2)
        x2, y2 = to_px(b[0] + b[2] / 2, b[1] + b[3] / 2)
        sh(f'adb shell input swipe {x1} {y1} {x2} {y2} 900')
        time.sleep(1)
    after_drag = W.js("document.querySelectorAll('.match-card.good').length")
    check('matching: a real finger drag joins a pair', after_drag >= before + 2, [before, after_drag])
    pair = W.js("document.querySelector('[data-matchleft]:not([disabled])')?.dataset.matchleft")
    tap(f'[data-matchleft="{pair}"]')
    tap(f'[data-matchright="{pair}"]')
    check('matching: two real taps join a pair', W.js("document.querySelectorAll('.match-card.good').length") >= after_drag + 2)
    W.shot('08-matching')
    section('crossword with keyboard')
    # 7. crossword: real tap on a cell opens the keyboard; the active clue stays visible
    open_game('crossword')
    h0 = W.js('innerHeight')
    tap('[data-cw]')
    time.sleep(1.5)
    h1 = W.js('innerHeight')
    focused = W.js("document.activeElement?.dataset?.cw != null")
    clue = W.js("(()=>{const r=document.querySelector('.clue.sel').getBoundingClientRect();return [r.top,r.bottom,innerHeight]})()")
    info('crossword: viewport height before/after the keyboard', f'{h0} → {h1}')
    check('crossword: a real tap focuses a cell', focused)
    check('crossword: the active clue is on screen with the keyboard open', clue[1] > 0 and clue[0] < clue[2], clue)
    W.shot('09-crossword-keyboard')
    sh('adb shell input keyevent 111')
    time.sleep(0.5)
    section('large system font')
    # 8. large system font (Settings → Display → Font size)
    sh('adb shell settings put system font_scale 1.3')
    time.sleep(3)
    nav('home')
    time.sleep(1)
    check('font size 130%: home without sideways scrolling', no_hscroll())
    W.shot('10-home-font130')
    click('#rankBtn')
    time.sleep(0.8)
    check('font size 130%: progress without sideways scrolling', no_hscroll())
    W.shot('11-progress-font130')
    sh('adb shell settings put system font_scale 1.0')
    time.sleep(2)
    section('tablet screen')
    # 10. tablet-sized screen
    sh('adb shell wm size 1600x2560')
    sh('adb shell wm density 320')
    for _ in range(30):  # size and density reach the WebView one after the other on the slow emulator
        time.sleep(1)
        if W.js('innerWidth') >= 790 and W.js('devicePixelRatio') == 2:
            break
    time.sleep(1)
    r = W.js("(()=>{const n=document.querySelector('#nav').getBoundingClientRect(),a=document.querySelector('#app').getBoundingClientRect();return [n.width,a.width,innerWidth,devicePixelRatio]})()")
    info('tablet viewport (CSS px) / devicePixelRatio', f'{r[2]} / {r[3]}')
    if r[2] < 790:  # the viewport width is the emulator's screen, not the app's choice
        # the emulator kept its own small panel (e.g. a 480×800 «Nexus S» will not take 1600×2560):
        # nothing was resized, so there is no tablet layout to judge (QA round 10.12.2026)
        not_run('tablet: full bottom bar and a wide column', f'the emulator did not apply a tablet-size screen ({r[2]} px, ratio {r[3]})')
    else:
        check('tablet: full bottom bar and a wide column', r[0] > 400 and r[1] >= min(700, r[2] - 2) and r[2] >= 790, r)
    W.shot('13-tablet-home')
    nav('learn')
    W.shot('14-tablet-learn')
    sh('adb shell wm size reset')
    sh('adb shell wm density reset')
    time.sleep(3)
    section('encyclopedia')
    # 11. the encyclopedia: its own tab since 11.12.2026 (chess and durak were removed)
    nav('glossary')
    time.sleep(0.8)
    n = W.js("document.querySelectorAll('#stage .ux-list .panel').length") or 0
    check('encyclopedia tab opens with entries', n > 0, n)
    W.js("document.querySelector('[data-ux-tab=\"2\"]')?.click()"); time.sleep(0.5)
    W.js("document.querySelector('[data-act=lawSet][data-set=glossary]')?.click()"); time.sleep(0.5)
    W.js("(()=>{const i=document.getElementById('glossSearch');i.value=document.documentElement.lang==='en'?'perfidy':'віроломств';i.dispatchEvent(new Event('input',{bubbles:true}))})()")
    time.sleep(0.8)
    hit = W.js("(document.querySelector('#stage .ux-list')||{}).innerText||''") or ''
    check('encyclopedia search finds perfidy in the MoD glossary', 'Віроломство' in hit or 'Perfidy' in hit, hit[:120])
    W.js("(()=>{const i=document.getElementById('glossSearch');i.value='';i.dispatchEvent(new Event('input',{bubbles:true}))})()")
    W.shot('15-encyclopedia')
    games = W.js("document.querySelectorAll('#nav [data-nav=arcade], iframe').length")
    check('no games tab and no game frames', games == 0, games)
    section('backup file picker')
    # 12. progress export opens the system file picker (no storage permission needed)
    nav('home')
    click('[data-nav=settings]') or click('#settingsBtn')
    time.sleep(0.8)
    click('[data-ux-tab="2"]')
    time.sleep(0.6)
    W.shot('17-settings-backup')
    clicked = click('[data-act=exportProgress]')
    time.sleep(3)
    top = top_activity()
    check('export opens the Android file picker', clicked and 'documentsui' in top.lower(), top)
    native_shot('18-system-file-picker')
    for _ in range(3):  # Android 15: the picker may still be opening when the first Back arrives
        back()
        time.sleep(1)
        if front():
            break
    check('Back from the file picker returns to the app', front(), top_activity())
    section('encyclopedia library (Instruction No. 164)')
    # 12b. «МГП в Україні»: the Instruction is read in the app; its PDF is saved through the file picker
    W.connect()
    nav('library')
    check('library tab lists the documents', (W.js("document.querySelectorAll('.law-doc').length") or 0) >= 20)
    click('[data-act=lawRead][data-doc="164"]')
    for _ in range(20):
        if W.js("document.querySelectorAll('.law-ch').length"):
            break
        time.sleep(0.5)
    check('Instruction No. 164 opens in the app', (W.js("document.querySelectorAll('.law-ch').length") or 0) >= 50)
    click('.law-ch[data-ch="2"]')
    for _ in range(10):
        if 'Анексія' in (W.js("document.getElementById('stage').innerText") or ''):
            break
        time.sleep(0.5)
    W.shot('17b-instruction-chapter')
    check('a chapter of the Instruction is readable', 'Анексія' in (W.js("document.getElementById('stage').innerText") or ''))
    back()
    check('Back from a chapter returns to the contents', W.js("!!document.querySelector('.law-toc')"))
    back()
    check('Back from the contents returns to the library', (W.js("document.querySelectorAll('.law-doc').length") or 0) >= 20)
    clicked = click('[data-act=lawSave][data-file="164.uk"]')
    time.sleep(3)
    top = top_activity()
    check('saving the Instruction PDF opens the Android file picker', clicked and 'documentsui' in top.lower(), top)
    for _ in range(3):  # Android 15: the picker may still be opening when the first Back arrives
        back()
        time.sleep(1)
        if front():
            break
    check('Back from the file picker returns to the app', front(), top_activity())
    W.connect()
    click('[data-act=lawPdf][data-file="164.uk"]')
    time.sleep(4)
    # the app's own PDF reader (11.12.2026): not another app, pages rendered by Android's PdfRenderer
    check('the PDF opens in the app\'s own reader', 'PdfViewerActivity' in top_activity(), top_activity())
    ui = lambda: ' '.join(re.findall(r'(?:text|content-desc)="([^"]+)"', sh('adb shell uiautomator dump /sdcard/pdf.xml >/dev/null && adb shell cat /sdcard/pdf.xml')))
    page = ''
    for _ in range(10):
        page = ui()
        if re.search(r'\b1 / \d+', page):
            break
        time.sleep(1)
    m = re.search(r'\b1 / (\d+)', page)
    check('the reader shows page 1 of the document', bool(m) and int(m.group(1)) > 5, page[:200])
    native_shot('17c-pdf-reader')
    nxt = [n for n in re.findall(r'content-desc="(Наступна сторінка|Next page)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', sh('adb shell uiautomator dump /sdcard/pdf.xml >/dev/null && adb shell cat /sdcard/pdf.xml'))]
    if nxt:
        _, a1, b1, c1, d1 = nxt[0]
        sh(f'adb shell input tap {(int(a1) + int(c1)) // 2} {(int(b1) + int(d1)) // 2}')
        time.sleep(2)
    check('the next page button turns to page 2', bool(re.search(r'\b2 / \d+', ui())), ui()[:200])
    check('no crash in the reader', 'FATAL EXCEPTION' not in sh('adb logcat -d -s AndroidRuntime:E | tail -20'))
    back()
    time.sleep(1.5)
    check('Back from the reader returns to the app', front() and 'MainActivity' in top_activity(), top_activity())
    section('library search (words, terms, numbers, inside the documents)')
    # 12c. Search typed on the real keyboard; full-text hits open the page text; Back returns to the results
    W.connect()
    nav('library')
    tap('#libSearch')
    time.sleep(1.5)
    for ch in 'combatant':  # one letter at a time, as for the call sign
        sh(f'adb shell input text {ch}')
    hits = 0
    for _ in range(40):  # the first search reads the 6 MB index from the APK
        hits = W.js("document.querySelectorAll('[data-act=libOpenPage]').length") or 0
        if hits and not W.js("!!document.querySelector('#stage [aria-busy=true]')"):
            break
        time.sleep(0.5)
    W.shot('17d-library-search')
    typed = W.js("document.getElementById('libSearch') && document.getElementById('libSearch').value") or ''
    check('search typed on the keyboard reaches the box', typed == 'combatant', typed)
    check('search finds the word inside the library documents', hits >= 1, hits)
    # hide the keyboard without Escape (Escape empties a search box); then the page hit
    W.js("document.activeElement && document.activeElement.blur()")
    time.sleep(1.5)
    tap('[data-act=libOpenPage]')
    for _ in range(20):
        if W.js("!!document.querySelector('.lib-page mark')"):
            break
        time.sleep(0.5)
    W.shot('17e-search-page')
    check('a search hit opens the page text with the word marked', W.js("!!document.querySelector('.lib-page mark')"))
    back()
    time.sleep(0.5)
    check('Back from the page returns to the search results', (W.js("document.querySelectorAll('[data-act=libOpenPage]').length") or 0) >= 1)
    # a Ukrainian term (adb cannot type Cyrillic, so the box is filled by script)
    for _ in range(3):
        if W.js("!!document.getElementById('libSearch')"):
            break
        back()
    W.js("(()=>{const i=document.getElementById('libSearch');if(!i)return;i.value='комбатант';i.dispatchEvent(new Event('input',{bubbles:true}))})()")
    for _ in range(20):
        if W.js("document.querySelectorAll('[data-act=libToEnc]').length"):
            break
        time.sleep(0.5)
    check('search points to the encyclopedia («комбатант», «Також в Енциклопедії»)', (W.js("document.querySelectorAll('[data-act=libToEnc]').length") or 0) >= 1)
    W.js("(()=>{const i=document.getElementById('libSearch');if(!i)return;i.value='';i.dispatchEvent(new Event('input',{bubbles:true}))})()")
    time.sleep(0.8)
    section('Back leaves the app')
    # 13. Back on the home screen leaves the app
    W.connect()
    nav('home')
    back()
    for _ in range(10):  # the closing animation is slow on the CI emulator
        if not front():
            break
        time.sleep(1)
    check('Back on the home screen leaves the app', not front(), top_activity())
    section('health (logcat, memory)')
    # 14. health
    sh(f'adb shell am start -W -n {PKG}/.MainActivity')
    time.sleep(2)
    mem = sh(f"adb shell dumpsys meminfo {PKG} | grep -m1 'TOTAL PSS'") or sh(f"adb shell dumpsys meminfo {PKG} | grep -m1 TOTAL")
    info('memory', ' '.join(mem.split()[:6]))
    log = sh('adb logcat -d', timeout=120)
    crashes = [l for l in log.splitlines() if 'FATAL EXCEPTION' in l or ('AndroidRuntime' in l and PKG in l)]
    js_err = [l for l in log.splitlines() if 'chromium' in l.lower() and ('Uncaught' in l or 'TypeError' in l or 'ReferenceError' in l)]
    check('no crashes in logcat', not crashes, crashes[:3])
    check('no uncaught JavaScript errors in logcat', not js_err, js_err[:3])
    anr = [l for l in log.splitlines() if 'ANR in' in l and PKG in l]
    check('no "app not responding"', not anr, anr[:2])
    rotation_checks()
    code = summary()
    print('ALL PASSED' if code == 0 else 'SOME FAILED', flush=True)
    sys.exit(code)


def rotation_checks():
    section('rotation and landscape')
    """Last, because on the 2-core CI emulator a rotation sometimes freezes the whole emulator
    (runs 47886762543 and 47893272334: the app finished drawing the rotated frame, then adb stopped
    answering). Everything else is already checked by then."""
    W.connect()
    nav('home')
    open_game('quiz')
    W.js("(()=>{const b=document.querySelector('[data-answer]');b&&b.click()})()")
    time.sleep(1)
    q_before = W.js("document.querySelector('.question')?.innerText")
    W.js('window.__alive = 1')  # a reload would wipe this marker
    sh('adb shell settings put system accelerometer_rotation 0')
    sh('adb shell settings put system user_rotation 1')
    time.sleep(4)
    info('rotation: seconds until the emulator answered adb again', responsive())
    info('app process after rotation', sh(f'adb shell pidof {PKG}') or 'not running')
    W.shot('07-quiz-landscape')
    check('rotation: no reload, same question, still answered',
          W.js('window.__alive') == 1 and W.js("document.querySelector('.question')?.innerText") == q_before
          and W.js("!!document.querySelector('[data-act=questionNext]')"))
    sh('adb shell settings put system user_rotation 0')
    time.sleep(2)
    back()
    click('#overlay [data-act=confirmExit]')
    time.sleep(0.8)
    nav('home')
    sh('adb shell settings put system user_rotation 1')
    time.sleep(3)
    r = W.js("(()=>{const n=document.querySelector('#nav').getBoundingClientRect();return [n.width,n.height,innerWidth,innerHeight]})()")
    if r[3] > 500:
        # a tablet turned sideways (Nexus 7: 961×517) keeps the bottom bar, as designed
        check('landscape tablet: bottom bar across the screen', r[1] < 120 and r[0] >= r[2] * 0.6, r)
    else:
        # 2 % tolerance: WebView before 108 has no dvh and its 100vh can be a few px short (WebView 83: 296 of 300)
        check('landscape phone: navigation is a side rail', r[0] < 130 and r[1] >= r[3] * 0.98 - 2, r)
    check('landscape phone: no sideways scrolling', no_hscroll())
    W.shot('12-landscape-home')
    sh('adb shell settings put system user_rotation 0')
    time.sleep(2)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        emulator_down = responsive(30) is None
        try:
            LOGCAT and LOGCAT.terminate()
            killed = [l for l in open('journey-logcat.txt', errors='replace').read().splitlines()
                      if 'Killing' in l and PKG in l and ('dying proc' in l or 'lowmemorykiller' in l or 'depends on provider' in l)]
        except Exception:
            killed = []
        if killed and not emulator_down:
            # Android killed the app because a system service it depends on (e.g. Google Play services
            # on the emulator) died — the environment, not the app (run 47934921761).
            print('INFO environment killed the app: ' + killed[-1][:250], flush=True)
            emulator_down = True
        if emulator_down:
            print(f'BLOCKED journey stopped by the emulator: {e!r}', flush=True)
        else:
            print(f'FAIL journey stopped: {e!r}', flush=True)
            COUNTS['FAIL'] += 1
        info('top activity', top_activity())
        info('app process', sh(f'adb shell pidof {PKG}') or 'not running')
        try:
            native_shot('99-where-it-stopped')
        except Exception:
            pass
        keys = ('lowmemorykiller', 'lmkd', PKG, 'AndroidRuntime', 'renderer gone', 'am_kill', 'am_proc_died',
                'ActivityManager: Kill', 'ActivityManager: Process', 'WebViewFactory', 'FATAL')
        try:
            LOGCAT and LOGCAT.terminate()
            lines = open('journey-logcat.txt', errors='replace').read().splitlines()
        except Exception:
            lines = []
        info('logcat lines captured', len(lines))
        for l in [l for l in lines if any(k in l for k in keys)][-60:]:
            print('LOGCAT ' + l[:300])
        for l in lines[-40:]:
            print('LOGCAT-TAIL ' + l[:300])
        sys.exit(summary(blocked=CURRENT[0] if emulator_down else None))
