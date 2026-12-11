"""The APK testers install, on a device (security audit 11.12.2026, P0-03, P1-07).

    python3 tests/android/tester_check.py <tester.apk> [<qa.apk for the control>]

The tester build has no WebView inspection, so it is checked from outside, the way any other app
on the phone could see it:
  - it installs clean; Android reports no DEBUGGABLE flag and no permissions for it;
  - «run-as» is refused (the app's files cannot be read over adb);
  - after start no DevTools socket (webview_devtools_remote_<pid>) is open for its process;
    control: the qa build opens one, so the check really sees sockets. This is decided only on
    images that are «user» builds of Android like real phones (Google Play images): on debug
    builds of Android (ro.debuggable=1: AOSP and Google APIs images, Redroid) WebView opens
    DevTools for EVERY app whatever the app says (new-key round 48745262981), so there the check
    is NOT RUN with the socket printed as INFO;
  - the first screen is drawn by the WebView (UI Automator sees the intro text), screenshot;
  - no crash or ANR of the app in the log;
  - Play Protect lines of the log are printed as INFO; the verdict is play_protect_check.py's.
Statuses: PASS / FAIL / NOT RUN / INFO.
"""
import base64, os, re, subprocess, sys, time

sys.path.insert(0, __file__.rsplit('/', 1)[0])

PKG = 'ua.mhp.traininggame'
APK = sys.argv[1]
QA = sys.argv[2] if len(sys.argv) > 2 else None
SHOTS = os.environ.get('SHOT_DIR', 'shots')
RES = []


def sh(cmd, timeout=180):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except subprocess.TimeoutExpired:
        return ''


def rec(st, name, info=''):
    RES.append(st)
    print(f'{st} {name}' + (f'  [{str(info)[:300]}]' if info else ''), flush=True)


def ok(name, cond, info=''):
    rec('PASS' if cond else 'FAIL', name, '' if cond else info)


def pid():
    return sh(f'adb shell pidof {PKG}').split(' ')[0]


def sockets(p):
    return [l for l in sh('adb shell cat /proc/net/unix').splitlines() if 'devtools_remote' in l and (not p or p in l)]


def start():
    sh(f'adb shell am force-stop {PKG}')
    sh(f'adb shell am start -W -n {PKG}/.MainActivity', 120)
    time.sleep(6)


def main():
    play = 'com.android.vending' in sh('adb shell pm list packages com.android.vending')
    dbg_os = sh('adb shell getprop ro.debuggable') == '1'
    rec('INFO', f"Android build: {sh('adb shell getprop ro.build.type')}, ro.debuggable={sh('adb shell getprop ro.debuggable')}, Google Play {'yes' if play else 'no'}")
    if play:
        sh('adb shell settings put global verifier_verify_adb_installs 1')
        sh('adb shell settings put global package_verifier_enable 1')
    sh('adb logcat -c')
    if QA:
        if play:
            import play_protect_check as PPC
            PPC.try_install(QA, 'qa-control')
        else:
            sh(f'adb uninstall {PKG}')
            sh(f'adb install {QA}')
        start()
        p = pid()
        qa_sock = sockets(p)
        rec('INFO', f'control: the qa build opens a DevTools socket ({len(qa_sock)})')
        control = bool(qa_sock)
        ok('control: the socket check sees the qa build\'s DevTools socket', control, 'no socket seen for qa')
    if play:
        # Play Protect may ask «send this unknown app for a security check?» (not a block): the
        # helper answers «Don't send» (no upload without the owner's permission) and records any
        # real warning dialog (new-key round 48748957003, A14 Google Play)
        import play_protect_check as PPC
        warned, installed, verdicts = PPC.try_install(APK, 'tester-check')
        out = 'Success' if installed and not warned else f'warned={warned} verdicts={verdicts}'
        ok('tester APK installs clean, no Play Protect warning', installed and not warned and 'REJECT' not in verdicts, out)
    else:
        sh(f'adb uninstall {PKG}')
        out = sh(f'adb install {APK} 2>&1', 300)
        ok('tester APK installs clean', 'Success' in out, out[-300:])
    dump = sh(f'adb shell dumpsys package {PKG}')
    flags = ' '.join(re.findall(r'(?:pkgFlags|flags)=\[([^\]]*)\]', dump))
    ok('Android sees no DEBUGGABLE flag', 'DEBUGGABLE' not in flags, flags)
    perms = re.findall(r'android\.permission\.[A-Z_]+', dump.split('install permissions:')[1].split('User 0')[0]) if 'install permissions:' in dump else []
    ok('Android grants no permissions (no INTERNET)', not perms, perms)
    vc = re.search(r'versionCode=(\d+)', dump)
    rec('INFO', f'installed versionCode {vc.group(1) if vc else "?"}')
    ra = sh(f'adb shell run-as {PKG} id 2>&1')
    ok('run-as is refused (app files not readable over adb)', bool(ra) and ('not debuggable' in ra or 'is unknown' in ra) and 'uid=' not in ra, ra)
    # the PDF reader (build 33) must not be reachable by other apps: it is not exported
    deny = sh(f'adb shell am start -n {PKG}/.PdfViewerActivity --es doc order-164-2017 2>&1')
    ok('the PDF reader cannot be started from outside the app (not exported)', 'not exported' in deny or 'Permission Denial' in deny or 'SecurityException' in deny, deny[-200:])
    start()
    p = pid()
    ok('the app is running after start', bool(p), p)
    sock = sockets(p)
    if dbg_os:
        rec('INFO', f'DevTools sockets of the tester build on this debug build of Android: {len(sock)} (WebView opens them for every app when ro.debuggable=1)')
        rec('NOT RUN', 'no DevTools socket for the tester build: decided on Google Play images (user builds), not on a debug build of Android')
    else:
        ok('no WebView DevTools socket for the tester build (user build of Android, like a real phone)', not sock, sock)
    text = ''
    for _ in range(3):
        sh('adb shell uiautomator dump /sdcard/ui.xml', 60)
        x = sh('adb shell cat /sdcard/ui.xml')
        text = ' '.join(re.findall(r'(?:text|content-desc)="([^"]+)"', x))
        if 'Знайомство' in text or 'How the game' in text or 'МГП' in text:
            break
        time.sleep(3)
    ok('the first screen is drawn by the WebView (intro text seen by UI Automator)',
       'Знайомство' in text or 'How the game' in text or 'МГП' in text, text[:200])
    os.makedirs(SHOTS, exist_ok=True)
    png = subprocess.run('adb exec-out screencap -p', shell=True, capture_output=True, timeout=60).stdout
    if png[:4] == b'\x89PNG' and len(png) > 20000:
        open(os.path.join(SHOTS, 'tester-intro.png'), 'wb').write(png)
        rec('INFO', f'screenshot of the tester build: {len(png)} bytes')
    else:
        rec('NOT RUN', 'screenshot of the tester build (the emulator display gave an empty picture: emulator fault)')
    log = sh('adb logcat -d -v brief', 120)
    crash = [l for l in log.splitlines() if PKG in l and ('FATAL EXCEPTION' in l or 'ANR in' in l)]
    ok('no crash or ANR of the app in the log', not crash, crash[:3])
    if play:
        pv = [l for l in log.splitlines() if re.search(r'PackageVerif|Finsky.*[Vv]erif|PlayProtect|harmful', l)]
        rec('INFO', f'Play Protect lines in the log ({len(pv)}): ' + ' | '.join(l[-160:] for l in pv[:6]))
        # the verdict per install is decided by play_protect_check.py (this log also holds
        # unrelated lines such as «Play Protect is turned on … harmful apps»)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        rec('FAIL', 'tester check ran to the end', repr(e))
    f = RES.count('FAIL')
    print(f'SUMMARY TESTER PASS={RES.count("PASS")} FAIL={f} NOT_RUN={RES.count("NOT RUN")}', flush=True)
    sys.exit(1 if f else 0)
