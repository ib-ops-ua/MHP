"""Screenshot tour on an Android device (emulator image or Redroid container), owner request 10.12.2026.

Every main screen of the app — intro, home, learning, trainings, practice, library, Instruction
reader, library search, encyclopedia, progress, games, settings — in Ukrainian and in English,
then portrait with a large system font and landscape. Each screenshot is printed into the job log
between WOWSHOT markers (JPEG, base64) so it can be read and reviewed from the log, together with
measurements taken on the device at the same moment:
  blank (almost one colour — nothing drawn), hscroll (the page is wider than the screen),
  clipped (button/heading text cut off), tiny (text under 10.5 px), cyr (Ukrainian text left in the
  English interface).
Statuses: PASS/FAIL per screen (FAIL only for app faults: blank screen, page error, sideways scroll),
INFO for the rest. Capture: WOW_SHOT_MODE=console (emulator console, host side), screencap (inside
Android), cdp (WebView only). If the chosen way fails, the next one is tried and the way used is logged.

    python3 tests/android/screens.py app-qa.apk "<label>"
"""
import base64, io, json, os, re, subprocess, sys, time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import journey as J  # DevTools client (W), adb helpers
from PIL import Image, ImageStat

PKG = J.PKG
APK = sys.argv[1]
LABEL = sys.argv[2] if len(sys.argv) > 2 else 'device'
MODE = os.environ.get('WOW_SHOT_MODE', 'cdp')
W = J.W
RES = {'PASS': 0, 'FAIL': 0, 'shots': 0, 'mode': {}}
ERRS = []

STATE = {
    'nick': 'Сова', 'nickAuto': False, 'lang': 'uk', 'level': 2, 'xp': 1340, 'visits': 6,
    'controls': {**{f'1-{i}': True for i in range(5)}},
    'exams': {'1': {'passed': True, 'correct': 14, 'percent': 88}},
    'games': {'quiz:1:0': True, 'tf:1:0': True},
    'settings': {'sound': False},
    '_wowProgress': {'revision': 3, 'resetRevision': 0},
}

METRICS = r"""(() => {
  const vw = innerWidth, out = {screen: document.getElementById('app')?.dataset.screen, hs: document.documentElement.scrollWidth > vw + 1, clip: [], tiny: 0, cyr: []};
  for (const el of document.querySelectorAll('#app *')) {
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    if (/^(BUTTON|A|H1|H2|H3|LABEL)$/.test(el.tagName) && el.scrollWidth > el.clientWidth + 2 && cs.overflow !== 'visible') out.clip.push((el.innerText||'').slice(0, 30));
    if ([...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && parseFloat(cs.fontSize) < 10.5) out.tiny++;
  }
  if (document.documentElement.lang === 'en') {
    const w = document.createTreeWalker(document.getElementById('app'), NodeFilter.SHOW_TEXT);
    while (w.nextNode()) { const n = w.currentNode, t = n.textContent.trim(), el = n.parentElement;
      if (!t || !/[А-Яа-яІіЇїЄєҐґ]/.test(t) || el.closest('[lang=uk], .law-text, .law-toc, .lang-menu, [data-lang]')) continue;
      if (!el.getClientRects().length) continue; out.cyr.push(t.slice(0, 40)); }
  }
  out.clip = [...new Set(out.clip)].slice(0, 5); out.cyr = [...new Set(out.cyr)].slice(0, 5);
  out.errors = (window.__errs || []).slice(0, 3);
  return out; })()"""


def sh(cmd, timeout=60):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, timeout=timeout).stdout
    except subprocess.TimeoutExpired:
        return b''


def grab():
    """PNG bytes of the screen, trying the configured way first, then the others."""
    order = {'console': ['console', 'screencap', 'cdp'], 'screencap': ['screencap', 'cdp'], 'cdp': ['cdp']}[MODE]
    for way in order:
        try:
            if way == 'console':
                path = f'/tmp/mhp-shot-{os.getpid()}.png'
                if os.path.exists(path):
                    os.remove(path)
                sh(f'adb emu screenrecord screenshot {path}', 60)
                if os.path.exists(path) and os.path.getsize(path) > 1000:
                    return way, open(path, 'rb').read()
            elif way == 'screencap':
                png = sh('adb exec-out screencap -p', 60)
                if png[:4] == b'\x89PNG':
                    return way, png
            else:
                # what the app's WebView draws, taken by its own renderer: no load on the emulator's
                # display pipeline (host-side captures preceded whole-emulator freezes, round 10.12.2026)
                r = W.call('Page.captureScreenshot', format='jpeg', quality=80)
                return way, base64.b64decode(r['data'])
        except Exception as e:
            J.info(f'capture by {way} failed', repr(e)[:120])
    return None, None


def shot(name, settle=1.6):
    time.sleep(settle)
    try:
        m = W.js(METRICS) or {}
    except Exception as e:
        m = {'err': repr(e)[:120]}
    way, png = grab()
    RES['mode'][way] = RES['mode'].get(way, 0) + 1
    blank = None
    if png and way != 'cdp':
        # a blank device capture while the page itself has content = the emulator's display, not the app
        im0 = Image.open(io.BytesIO(png)).convert('RGB')
        if max(ImageStat.Stat(im0.crop((0, int(im0.height * .06), im0.width, int(im0.height * .92)))).stddev) < 4:
            try:
                r = W.call('Page.captureScreenshot', format='jpeg', quality=80)
                print(f'INFO {name}: the device capture is blank; the WebView itself has content — emulator display fault, the WebView picture is used', flush=True)
                way, png = 'cdp', base64.b64decode(r['data'])
            except Exception:
                pass
    if png:
        im = Image.open(io.BytesIO(png)).convert('RGB')
        # app area only: the status and navigation bars are always drawn by Android
        h = im.height
        bars = way != 'cdp'  # a device capture includes Android's status and navigation bars
        body = im.crop((0, int(h * 0.06), im.width, int(h * 0.92))) if bars else im
        blank = max(ImageStat.Stat(body).stddev) < 4
        im.thumbnail((480, 1000))
        buf = io.BytesIO()
        im.save(buf, 'JPEG', quality=62)
        J.emit(f'{LABEL} | {name}', base64.b64encode(buf.getvalue()).decode())
        if os.environ.get('SHOT_DIR'):  # also as files (CI uploads them; the round's report links them)
            os.makedirs(os.environ['SHOT_DIR'], exist_ok=True)
            open(os.path.join(os.environ['SHOT_DIR'], re.sub(r'[^\w.-]+', '_', name) + '.jpg'), 'wb').write(buf.getvalue())
        RES['shots'] += 1
    m['blank'] = blank
    m['way'] = way
    print(f'METRIC {name} {json.dumps(m, ensure_ascii=False)}', flush=True)
    bad = []
    if blank:
        bad.append('blank screen')
    if m.get('hs'):
        bad.append('sideways scroll')
    if m.get('errors'):
        bad.append(f"page errors {m['errors']}")
    status = 'FAIL' if bad else 'PASS'
    RES[status] += 1
    print(f'{status} screen {name}' + (f'  [{"; ".join(bad)}]' if bad else ''), flush=True)
    for k in ('clip', 'cyr'):
        if m.get(k):
            print(f'INFO {name}: {k} {m[k]}', flush=True)


def click(sel):
    return J.click(sel)


def overlay_close():
    J.clear_overlay()


def nav(x):
    J.nav(x)


def c(sel, wait=0.9):
    ok = W.js(f"(()=>{{const b=document.querySelector({json.dumps(sel)});if(!b)return false;b.scrollIntoView({{block:'center'}});b.click();return true}})()")
    time.sleep(wait)
    overlay_close()
    return ok


def restart():
    sh(f'adb shell am force-stop {PKG}')
    sh(f'adb shell am start -W -n {PKG}/.MainActivity', 90)
    W.connect()
    W.js("window.__errs=[];addEventListener('error',e=>{if(!/ResizeObserver loop/.test(e.message))__errs.push(String(e.message))});addEventListener('unhandledrejection',e=>__errs.push(String(e.reason)))")


SEEDS = [0]


def seed(lang):
    # every seed carries a newer revision: the app rightly ignores a write older than what it already
    # saved (rollback guard) — in run 48455024766 the English seed was ignored for that reason
    SEEDS[0] += 1
    st = dict(STATE, lang=lang, _wowProgress={'revision': 100000 * SEEDS[0], 'resetRevision': 0})  # far above the saves of one tour
    W.js(f'window.MHPAndroid.writeProgress({json.dumps(json.dumps(st, ensure_ascii=False))})')
    restart()


def tour(lang, short=False):
    p = lang + '-'
    nav('home'); shot(p + 'home')
    nav('learn'); shot(p + 'learn')
    c('[data-module="0"]'); shot(p + 'module')
    c('[data-nav="theory"]'); shot(p + 'theory')
    if short:
        nav('library'); shot(p + 'library')
        c('[data-act=lawRead][data-doc="164"]', 2.5); shot(p + 'reader-contents')
        nav('arcade'); shot(p + 'games')
        return
    nav('learn'); c('[data-module="0"]'); c('[data-nav="gameMenu"]'); shot(p + 'trainings')
    for g in ['quiz', 'matching', 'crossword', 'words', 'tf']:
        nav('learn'); c('[data-module="0"]'); c('[data-nav="gameMenu"]'); c(f'[data-game="{g}"]'); shot(p + 'training-' + g)
    nav('practice'); shot(p + 'practice')
    c('[data-act="caseList"]'); shot(p + 'scenarios')
    c('#stage [data-case-start]'); shot(p + 'scenario')
    nav('library'); shot(p + 'library')
    W.js('scrollTo(0, 1200)'); shot(p + 'library-documents')
    W.js('scrollTo(0, 0)'); c('#stage [data-nav="glossary"]'); shot(p + 'encyclopedia')
    c('[data-ux-tab="2"]'); shot(p + 'encyclopedia-ukraine')
    nav('library'); c('[data-act=lawRead][data-doc="164"]', 2.5); shot(p + 'reader-contents')
    c('.law-ch[data-ch="2"]', 1.5); shot(p + 'reader-chapter')
    # library search: the box is filled by script (Cyrillic cannot be typed through adb)
    nav('library')
    for _ in range(4):  # the reader stays open under the tab: step back to the document list
        if W.js("!!document.getElementById('libSearch')"):
            break
        W.js('window.MHPBack && window.MHPBack()'); time.sleep(0.6)
    q = 'комбатант' if lang == 'uk' else 'combatant'
    W.js(f"(()=>{{const i=document.getElementById('libSearch');if(!i)return;i.value={json.dumps(q)};i.dispatchEvent(new Event('input',{{bubbles:true}}))}})()")
    for _ in range(40):
        time.sleep(0.5)
        if W.js("document.querySelectorAll('[data-act=libOpenPage]').length && !document.querySelector('#stage [aria-busy=true]')"):
            break
    shot(p + 'search-results')
    c('[data-act=libOpenPage]', 2); shot(p + 'search-page')
    W.js("(()=>{const i=document.getElementById('libSearch');if(i){i.value='';i.dispatchEvent(new Event('input',{bubbles:true}))}})()")
    nav('home'); c('#rankBtn'); shot(p + 'progress')
    nav('home'); c('[data-nav="trials"]'); shot(p + 'exams')
    nav('arcade'); shot(p + 'games')
    c('[data-act=launchChess]', 4); shot(p + 'chess', 2.5)
    nav('arcade'); c('[data-act=launchDurak]', 4); shot(p + 'durak', 2.5)
    nav('home'); c('[data-nav="settings"]'); shot(p + 'settings')


def main():
    J.info('device', f"{LABEL}: Android {sh('adb shell getprop ro.build.version.release').decode().strip()}, "
           f"{sh('adb shell wm size').decode().strip()}, {sh('adb shell wm density').decode().strip()}, capture {MODE}")
    sh('adb shell settings put global hide_error_dialogs 0')
    sh('adb shell am force-stop com.android.launcher3')
    sh('adb shell settings put system font_scale 1.0')
    sh('adb shell settings put system accelerometer_rotation 0')
    sh('adb shell settings put system user_rotation 0')
    sh(f'adb install -r {APK}', 300)
    sh(f'adb shell pm clear {PKG}')
    sh(f'adb shell am start -W -n {PKG}/.MainActivity', 90)
    W.connect()
    shot('first-start-intro', 2.5)
    for i in range(2):
        c('[data-act="introNext"]'); shot(f'intro-step-{i + 2}')
    seed('uk')
    tour('uk')
    seed('en')
    tour('en')
    # large system font (Settings → Display → Font size, largest common choice)
    sh('adb shell settings put system font_scale 1.3')
    seed('uk')
    tour('uk-font130', short=True)
    sh('adb shell settings put system font_scale 1.0')
    # landscape last: on some emulator GPU modes a rotation has killed the emulator
    sh('adb shell settings put system user_rotation 1')
    time.sleep(3)
    restart()
    if (W.js('innerWidth') or 0) <= (W.js('innerHeight') or 0):
        # some images ignore user_rotation outside an activity's own request (Nexus S, QA round 10.12.2026)
        print('NOT RUN landscape screenshots: the emulator did not turn the screen (portrait viewport)', flush=True)
    else:
        tour('uk-landscape', short=True)
    sh('adb shell settings put system user_rotation 0')


if __name__ == '__main__':
    rc = 0
    try:
        main()
    except Exception as e:
        print(f'BLOCKED screen tour stopped: {e!r}'[:400], flush=True)
        rc = 3
    print(f"SUMMARY SCREENS {LABEL}: PASS={RES['PASS']} FAIL={RES['FAIL']} shots={RES['shots']} capture={RES['mode']}", flush=True)
    sys.exit(1 if RES['FAIL'] else rc)
