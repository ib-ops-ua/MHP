"""Upgrade chain on a device with progress earned by playing (owner request 10.12.2026).

    python3 tests/android/upgrade_chain.py <oldest.apk> <next.apk> ... <newest.apk>

The oldest build is installed clean and played the way a learner plays it: the intro with a call
sign, a quiz of module 1 answered, the true/false training answered. Nothing is written into the
storage by the test. Then each newer build is installed over the previous one (as Google Play or
a tester does) and after every step:
  - the whole stored profile is compared field by field with the step before (only the visit
    counter may grow; fields a newer build adds are listed, fields that disappear or change FAIL);
  - the screen must show the same call sign and XP and the trainings already done (✓);
  - screenshots of home, progress and the training list go to the log (WOWSHOT markers).
At the end the app is force-stopped and started again (cold start of the newest build) and the
profile is compared once more. Statuses: PASS / FAIL / BLOCKED (device stopped answering) / NOT RUN.
"""
import json, re, subprocess, sys, time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import journey as J
import screens as SC  # capture helpers (screenshots into the log)

PKG = J.PKG
W = J.W
APKS = sys.argv[1:]
SC.LABEL = 'upgrade chain'
RESULTS = []
GAME_KEYS = ('wowMatchReservationsV1', 'wowPackedMatchesV1', 'wowGameAwardsV1')  # removed in build 32

SOLVER = r"""
window.__q = () => { const D = window.MHP_DATA, all = [];
  for (const m of D.modules) for (const L of m.levels) for (const k of ['quizzes', 'control', 'checkpoint']) all.push(...(L[k] || []));
  return all; };
window.__answer = (lang) => {
  const btns = [...document.querySelectorAll('[data-answer]:not([disabled])')];
  if (!btns.length) return 'no-buttons';
  const text = document.querySelector('#stage').innerText, idx = b => +b.dataset.answer;
  const label = b => (b.querySelector('span:last-child') || b).innerText.trim();
  const hits = window.__q().filter(q => q.q && text.includes(q.q[lang]) && btns.every(b => q.o[idx(b)] && label(b) === q.o[idx(b)][lang].trim()));
  const keys = new Set(hits.map(q => q.a)); if (keys.size !== 1) return 'ambiguous';
  btns.find(x => idx(x) === [...keys][0]).click(); return 'ok'; };
window.__tf = (lang) => { const D = window.MHP_DATA, text = document.querySelector('#stage .question')?.innerText.trim();
  for (const m of D.modules) for (const L of m.levels) for (const t of L.tf || []) if (t.q && (t.q[lang] || "").trim() === text) {
    document.querySelector(`[data-tf="${t.a}"]`).click(); return 'ok'; }
  return 'not-found'; };
"""


def rec(name, ok, info=''):
    st = 'PASS' if ok else 'FAIL'
    RESULTS.append((name, st))
    print(f'{st} {name}' + ('' if ok else f'  [{str(info)[:400]}]'), flush=True)


def sh(cmd, timeout=240):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout).stdout.strip()


def version():
    out = sh(f'adb shell dumpsys package {PKG}')
    m = re.search(r'versionCode=(\d+)', out)
    return int(m.group(1)) if m else None


def stored():
    d = json.loads(W.js('window.MHPAndroid.readProgress()') or '{}')
    return d['progress'] if isinstance(d.get('progress'), dict) else d


def flat(d, pre=''):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict) and v:
            out.update(flat(v, f'{pre}{k}.'))
        else:
            out[f'{pre}{k}'] = v
    return out


def start():
    sh(f'adb shell am start -W -n {PKG}/.MainActivity', 120)
    W.connect()
    time.sleep(1)


def scr():
    return W.js("document.getElementById('app').dataset.screen")


def play_oldest():
    """The learner's own progress in the oldest build: intro, quiz, true/false. Clicks through DevTools."""
    W.js(SOLVER)
    for _ in range(2):
        SC.c('[data-act="introNext"]', 0.8)
    W.js("(()=>{const i=document.getElementById('nick');i.value='Ланцюг';i.dispatchEvent(new Event('input',{bubbles:true}))})()")
    SC.c('[data-act="introNext"]', 1.2)
    rec('oldest build: intro finished by the learner', scr() not in ('intro', None), scr())
    for game, fn in (('quiz', '__answer'), ('tf', '__tf')):
        J.nav('learn')
        SC.c('[data-module="0"]'); SC.c('[data-nav="gameMenu"]'); SC.c(f'[data-game="{game}"]')
        W.js("[...document.querySelectorAll('#overlay button')].pop()?.click()")
        time.sleep(0.5)
        n = 0
        while scr() == 'play' and n < 25:
            if W.js("!!document.querySelector('[data-answer]:not([disabled]), [data-tf]:not([disabled])')"):
                r = W.js(f'window.{fn}("uk")')
                if r != 'ok':
                    rec(f'oldest build: {game} answered', False, r)
                    break
                time.sleep(0.4)
            W.js("(document.querySelector('[data-act=questionNext], [data-act=tfNext], [data-act=completeGame]'))?.click()")
            time.sleep(0.6)
            n += 1
        J.clear_overlay()
        rec(f'oldest build: {game} played to the result', scr() != 'play', scr())


def look(tag):
    """Screens a learner checks after an update, with screenshots."""
    J.nav('home'); SC.shot(f'{tag} home')
    txt = W.js('document.body.innerText') or ''
    SC.c('#rankBtn'); SC.shot(f'{tag} progress')
    J.nav('learn'); SC.c('[data-module="0"]'); SC.c('[data-nav="gameMenu"]'); SC.shot(f'{tag} trainings')
    menu = W.js("[...document.querySelectorAll('[data-game]')].map(b=>b.dataset.game+':'+(b.innerText.includes('✓')?'done':'-')).join(' ')") or ''
    J.nav('home')
    return txt, menu


def main():
    sh(f'adb uninstall {PKG}')
    out = sh(f'adb install {APKS[0]}')
    if not out:
        raise RuntimeError('adb did not answer the install (device stopped answering)')
    rec(f'install the oldest build ({APKS[0]})', 'Success' in out, out[-200:])
    start()
    play_oldest()
    prev = flat(stored())
    v_prev = version()
    xp = prev.get('xp')
    txt, menu = look(f'v{v_prev}')
    rec(f'v{v_prev}: progress earned by playing (XP {xp}, trainings {menu})', bool(xp) and 'quiz:done' in menu and 'tf:done' in menu, (xp, menu))
    print(f'INFO v{v_prev}: {len(prev)} stored fields', flush=True)
    for apk in APKS[1:]:
        out = sh(f'adb install -r {apk}')
        if not out:
            raise RuntimeError('adb did not answer the install (device stopped answering)')
        v = version()
        rec(f'update v{v_prev} → v{v} installs over the old build ({apk})', 'Success' in out and v and v > v_prev, out[-200:])
        start()
        now = flat(stored())
        changed = {k: (prev[k], now.get(k)) for k in prev if k not in ('visits',) and not k.startswith('_wowProgress') and k.split('.')[0] not in GAME_KEYS and now.get(k) != prev[k]}
        gone = sorted(k for k in prev if k.split('.')[0] in GAME_KEYS and k not in now)
        if gone:
            print(f'INFO v{v}: chess/durak fields dropped with the games (owner decision 11.12.2026): {gone[:6]}', flush=True)
        left = [k for k in now if k.split('.')[0] in GAME_KEYS]
        if v and v >= 32:
            rec(f'v{v}: no chess/durak statistics or awards left in the profile', not left, left)
        added = sorted(k for k in now if k not in prev)
        if added:
            print(f'INFO v{v}: new fields added by the newer build: {added[:12]}', flush=True)
        rec(f'v{v_prev} → v{v}: every stored field kept ({len(prev)} fields)', not changed, changed)
        rec(f'v{v_prev} → v{v}: visits counted on ({prev.get("visits")} → {now.get("visits")})', (now.get('visits') or 0) >= (prev.get('visits') or 0))
        txt, menu = look(f'v{v}')
        plain = re.sub(r'[\s  ]', '', txt)
        rec(f'v{v}: the screen shows the call sign and XP', 'Ланцюг' in txt and str(xp) in plain, txt[:160])
        rec(f'v{v}: trainings done before the update keep their ✓', 'quiz:done' in menu and 'tf:done' in menu, menu)
        prev, v_prev = now, v
    # cold start of the newest build after everything
    sh(f'adb shell am force-stop {PKG}')
    start()
    again = flat(stored())
    changed = {k: (prev[k], again.get(k)) for k in prev if k not in ('visits',) and not k.startswith('_wowProgress') and k.split('.')[0] not in GAME_KEYS and again.get(k) != prev[k]}
    rec('newest build after a cold start: the profile is the same', not changed, changed)


if __name__ == '__main__':
    blocked = None
    try:
        main()
    except Exception as e:
        if J.responsive(30) is None:
            blocked = repr(e)
            print(f'BLOCKED upgrade chain: the device stopped answering  [{blocked[:200]}]', flush=True)
        else:
            rec('upgrade chain ran to the end', False, repr(e))
    fails = sum(1 for _, s in RESULTS if s == 'FAIL')
    print(f'SUMMARY UPGRADE-CHAIN PASS={len(RESULTS) - fails} FAIL={fails} BLOCKED={1 if blocked else 0}', flush=True)
    sys.exit(1 if fails else 3 if blocked else 0)
