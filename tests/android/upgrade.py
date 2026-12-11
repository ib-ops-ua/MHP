"""Upgrade test on the emulator: an older build → a newer, different build, full learner state kept.

    python3 tests/android/upgrade.py <old.apk> <new.apk>

In CI the old APK is built from an earlier commit — by default the app-qa.apk testers already
have (versionCode 20, commit b66fe8f) — so the upgrade crosses real code changes (audit QA-015).
The old APK gets a rich learner state through its own bridge: XP, rank
sources (controls of two levels, exams), exam tries and best results, mistake review, awards,
game statistics, settings, call sign, language and level. The app is restarted so it adopts and
re-saves the state in its own format. The newer APK (the minified "qa" release code from the
current commit, a higher versionCode, same test key) is then installed over it. The whole stored profile is compared field by
field before and after; only the visit counter (one more start) may differ.

Statuses: PASS, FAIL (the app lost or changed data), BLOCKED (the emulator stopped answering),
NOT RUN (later checks that could not run). Exit 0 = all PASS, 1 = any FAIL, 3 = BLOCKED.
"""
import json, re, subprocess, sys, time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import journey as J  # reuse the DevTools client and helpers

PKG = J.PKG
VOLATILE = {'visits'}  # one more app start between the two snapshots

FIXTURE = {
    'nick': 'Оновлення', 'nickAuto': False, 'lang': 'uk', 'level': 2, 'xp': 4210, 'visits': 7,
    'controls': {**{f'1-{i}': True for i in range(8)}, **{f'2-{i}': True for i in range(4)}},
    'exams': {'1': {'passed': True, 'correct': 14, 'percent': 88}},
    'examTries': {'2': 1},
    'best': {'examLast1': {'passed': True, 'correct': 14, 'percent': 88}},
    'review': {'1': True},
    'games': {'quiz:1:0': True, 'tf:1:0': True, 'matching:1:3': True},
    'shownHelp': {'quiz': True, 'matching': True},
    'settings': {'sound': False, 'reduce': True, 'contrast': True, 'big': True, 'autoCross': False,
                 'timer': True, 'timerSeconds': 60},
    'last': {'screen': 'module', 'mod': 3},
    'wowGameAwardsV1': {'v': 1, 'chess': {'wins': 3, 'levels': 2, 'clean': True, 'streak': 2, 'best': 2},
                        'durak': {'wins': 5, 'levels': 1, 'clean': False, 'streak': 1, 'best': 3, 'trio': True}},
    '_wowProgress': {'revision': 3, 'resetRevision': 0},
}

# chess and durak were removed in build 32 with their statistics and awards (owner decision 11.12.2026)
GAME_KEYS = ('wowMatchReservationsV1', 'wowPackedMatchesV1', 'wowGameAwardsV1')
RESULTS = []
PLAN = ['install old', 'seed state', 'old app adopted the state', 'install new over old',
        'new build is a newer, non-debuggable build', 'state identical after upgrade', 'new app renders the state']


def rec(name, status, info=''):
    RESULTS.append((name, status))
    print(f'{status} {name}' + (f'  [{str(info)[:400]}]' if info and status != 'PASS' else ''), flush=True)


def sh(cmd, timeout=180):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout).stdout.strip()


def stored():
    raw = J.W.js('window.MHPAndroid.readProgress()')
    d = json.loads(raw or '{}')
    if isinstance(d.get('progress'), dict):  # protected envelope
        d = d['progress']
    return d


def flat(d, pre=''):
    out = {}
    for k, v in d.items():
        key = f'{pre}{k}'
        if isinstance(v, dict):
            out.update(flat(v, key + '.'))
        else:
            out[key] = v
    return out


def version():
    out = sh(f'adb shell dumpsys package {PKG}')
    code = re.search(r'versionCode=(\d+)', out)
    flags = re.search(r'pkgFlags=\[([^\]]*)\]', out)
    return (int(code.group(1)) if code else None), (flags.group(1) if flags else '')


def main(old_apk, new_apk):
    sh(f'adb uninstall {PKG}')
    out = sh(f'adb install {old_apk}')
    rec('install old', 'PASS' if 'Success' in out else 'FAIL', out[-200:])
    v_old, _ = version()
    sh(f'adb shell am start -W -n {PKG}/.MainActivity')
    J.W.connect()
    ok = J.W.js(f'window.MHPAndroid.writeProgress({json.dumps(json.dumps(FIXTURE, ensure_ascii=False))})')
    rec('seed state', 'PASS' if ok else 'FAIL', ok)
    sh(f'adb shell am force-stop {PKG}')
    sh(f'adb shell am start -W -n {PKG}/.MainActivity')
    J.W.connect()
    before = flat(stored())
    seeded = flat(FIXTURE)
    lost = {k: (v, before.get(k)) for k, v in seeded.items() if k not in VOLATILE and not k.startswith('_wow') and before.get(k) != v}
    rec('old app adopted the state', 'PASS' if not lost else 'FAIL', lost)
    out = sh(f'adb install -r {new_apk}')
    rec('install new over old', 'PASS' if 'Success' in out else 'FAIL', out[-300:])
    v_new, flags = version()
    print(f'INFO versionCode {v_old} -> {v_new}', flush=True)
    rec('new build is a newer, non-debuggable build',
        'PASS' if v_old and v_new and v_new > v_old and 'DEBUGGABLE' not in flags else 'FAIL', f'{v_old} -> {v_new}; {flags}')
    sh(f'adb shell am start -W -n {PKG}/.MainActivity')
    J.W.connect()
    after = flat(stored())
    diff = {k: (before.get(k), after.get(k)) for k in set(before) | set(after)
            if k.split('.')[0] not in VOLATILE and k.split('.')[0] not in GAME_KEYS and not k.startswith('_wowProgress') and before.get(k) != after.get(k)}
    print(f'INFO fields compared: {len(before)}', flush=True)
    rec('state identical after upgrade (except the removed games)', 'PASS' if not diff else 'FAIL', diff)
    left = [k for k in after if k.split('.')[0] in GAME_KEYS]
    rec('chess and durak statistics and awards are dropped (owner decision 11.12.2026)', 'PASS' if not left else 'FAIL', left)
    txt = J.W.js('document.body.innerText')
    plain = re.sub(r'[\s\u00a0\u202f]', '', txt)
    rec('new app renders the state', 'PASS' if 'Оновлення' in txt and '4210' in plain else 'FAIL', txt[:200])


def finish(blocked_at=None, err=None):
    done = {n for n, _ in RESULTS}
    not_run = [n for n in PLAN if n not in done and n != blocked_at]
    if blocked_at:
        print(f'BLOCKED {blocked_at}  [{err!r}]', flush=True)
    for n in not_run:
        print(f'NOT RUN {n}', flush=True)
    fails = sum(1 for _, s in RESULTS if s == 'FAIL')
    print(f'SUMMARY PASS={sum(1 for _, s in RESULTS if s == "PASS")} FAIL={fails} '
          f'BLOCKED={1 if blocked_at else 0} NOT_RUN={len(not_run)}', flush=True)
    if fails:
        print('::error::Upgrade test: the app lost or changed data', flush=True)
        sys.exit(1)
    if blocked_at:
        print('::error::Upgrade test BLOCKED by the emulator (not counted as passed)', flush=True)
        sys.exit(3)
    print('ALL PASSED', flush=True)


if __name__ == '__main__':
    try:
        main(sys.argv[1], sys.argv[2])
        finish()
    except Exception as e:
        stage = next((n for n in PLAN if n not in {r for r, _ in RESULTS}), 'unknown')
        if J.responsive(30) is None:
            finish(blocked_at=stage, err=e)
        else:
            rec(stage, 'FAIL', repr(e))
            finish()
