"""Move of testers to a new signing key (owner request 11.12.2026).

    python3 tests/android/newkey_check.py <old.apk (old test key)> <new.apk (new private key)>

Up to build 30 tester APKs were signed with the committed test key; it became public and Play
Protect started to block the APK. From build 31 tester APKs carry a new private key. Android does
not let an APK with another key install over the old one, so a tester moves like this:
export progress -> uninstall -> install the new APK -> import. This test walks that path:
  1. the old build is installed clean and played the way a learner plays it (intro, quiz, tf);
  2. the export file is what the app writes to disk (readProgress, the same text the wrapper
     saves through the file picker; the picker itself is covered by journey.py);
  3. installing the new APK over the old one must be refused (INSTALL_FAILED_UPDATE_INCOMPATIBLE)
     and the old build with its progress must stay as it was;
  4. after uninstall the new APK installs clean and starts on the intro;
  5. the export file is imported through the same event the wrapper sends after the picker,
     the learner confirms, and every stored field must come back; the screen shows the call
     sign, XP and the ✓ of the trainings; then a cold start and the same comparison.
Statuses: PASS / FAIL / BLOCKED (device stopped answering).
"""
import json, re, sys, time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import journey as J
import screens as SC
import upgrade_chain as U

OLD, NEW = sys.argv[1], sys.argv[2]
PKG = J.PKG
W = J.W
SC.LABEL = 'new key'
U.RESULTS = RESULTS = []
rec, sh, version, stored, flat, start, scr, look = U.rec, U.sh, U.version, U.stored, U.flat, U.start, U.scr, U.look

SKIP = ('visits',)


GAME_KEYS = ('wowMatchReservationsV1', 'wowPackedMatchesV1', 'wowGameAwardsV1')  # chess and durak, removed in build 32


def diff(a, b):
    return {k: (a[k], b.get(k)) for k in a if k not in SKIP and not k.startswith('_wowProgress') and k.split('.')[0] not in GAME_KEYS and b.get(k) != a[k]}


def main():
    sh(f'adb uninstall {PKG}')
    out = sh(f'adb install {OLD}')
    if not out:
        raise RuntimeError('adb did not answer the install')
    rec(f'old build installs clean ({OLD})', 'Success' in out, out[-200:])
    start()
    U.play_oldest()
    before = flat(stored())
    v_old = version()
    xp = before.get('xp')
    txt, menu = look(f'v{v_old} old key')
    rec(f'v{v_old}: progress earned by playing (XP {xp}, {menu})', bool(xp) and 'quiz:done' in menu and 'tf:done' in menu, (xp, menu))
    export_text = W.js('window.MHPAndroid.readProgress()') or ''
    rec('export file taken (what the app writes through the picker)', len(export_text) > 50, len(export_text))

    out = sh(f'adb install -r {NEW} 2>&1')
    rec('new key over the old one is refused by Android', 'INSTALL_FAILED_UPDATE_INCOMPATIBLE' in out, out[-200:])
    start()
    still = flat(stored())
    rec(f'after the refused install the old build v{version()} keeps its progress', version() == v_old and not diff(before, still), diff(before, still))

    sh(f'adb uninstall {PKG}')
    out = sh(f'adb install {NEW}')
    v_new = version()
    rec(f'new APK installs clean after uninstall (v{v_new})', 'Success' in out and v_new and v_new > v_old, out[-200:])
    start()
    time.sleep(1)
    rec('new APK starts on the intro (nothing left from the old one)', scr() == 'intro', scr())

    W.js('window.WOWHostEvents.dispatch("import", ' + json.dumps(export_text) + ')')
    time.sleep(1)
    SC.shot('import confirm')
    shown = W.js("document.querySelector('#importTitle') ? document.querySelector('.modal').innerText : ''") or ''
    rec('import asks for confirmation and names the call sign', 'Ланцюг' in shown, shown[:160])
    SC.c('[data-act="confirmImport"]', 1.5)
    start()
    after = flat(stored())
    rec(f'import brings back every stored field ({len(before)} fields)', not diff(before, after), diff(before, after))
    txt, menu = look(f'v{v_new} new key')
    plain = re.sub(r'[\s  ]', '', txt)
    rec('screen shows the call sign and XP after import', 'Ланцюг' in txt and str(xp) in plain, txt[:160])
    rec('trainings keep their ✓ after import', 'quiz:done' in menu and 'tf:done' in menu, menu)
    sh(f'adb shell am force-stop {PKG}')
    start()
    again = flat(stored())
    rec('cold start after import: the profile is the same', not diff(after, again), diff(after, again))


if __name__ == '__main__':
    blocked = None
    try:
        main()
    except Exception as e:
        if J.responsive(30) is None:
            blocked = repr(e)
            print(f'BLOCKED new key: the device stopped answering  [{blocked[:200]}]', flush=True)
        else:
            rec('new key check ran to the end', False, repr(e))
    fails = sum(1 for _, s in RESULTS if s == 'FAIL')
    print(f'SUMMARY NEW-KEY PASS={len(RESULTS) - fails} FAIL={fails} BLOCKED={1 if blocked else 0}', flush=True)
    sys.exit(1 if fails else 3 if blocked else 0)
