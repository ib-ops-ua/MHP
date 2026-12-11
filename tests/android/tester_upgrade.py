"""A tester's next update with the same private key (build 33 over build 32), on a device.

    python3 tests/android/tester_upgrade.py <previous tester.apk> <new tester.apk>

Both APKs are the signed tester builds people install by hand. They have no WebView inspection, so
the check is made from outside: the new APK must install over the old one without uninstalling
(same key: Android keeps the app's data), the version must go up, the first-install time must stay
the same (an update, not a fresh install), and the new build must start and draw its screen. That the
data itself survives an update is proven field by field by upgrade_chain.py (qa builds, same rules).
On Google Play images Play Protect's «send for a security check?» is answered «Don't send».
"""
import re, subprocess, sys, time

sys.path.insert(0, __file__.rsplit('/', 1)[0])

PKG = 'ua.mhp.traininggame'
OLD, NEW = sys.argv[1], sys.argv[2]
RES = []


def sh(cmd, timeout=300):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except subprocess.TimeoutExpired:
        return ''


def ok(name, cond, info=''):
    RES.append('PASS' if cond else 'FAIL')
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{str(info)[:300]}]'), flush=True)


def facts():
    d = sh(f'adb shell dumpsys package {PKG}')
    vc = re.search(r'versionCode=(\d+)', d)
    fi = re.search(r'firstInstallTime=([0-9: -]+)', d)
    return (int(vc.group(1)) if vc else None), (fi.group(1).strip() if fi else None)


def install(apk, replace):
    play = 'com.android.vending' in sh('adb shell pm list packages com.android.vending')
    if play:
        import play_protect_check as PPC
        if replace:
            # the helper uninstalls first; an update must not: same dialog watching, no uninstall
            p = subprocess.Popen(f'adb install -r {apk}', shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            t0 = time.time()
            while p.poll() is None and time.time() - t0 < 180:
                time.sleep(3)
                x, nodes = PPC.screen()
                texts = ' | '.join(t for t, *_ in nodes if t)
                if PPC.SCAN.search(texts):
                    PPC.tap_text(nodes, r"don.?t send|не надсилати") or sh('adb shell input keyevent KEYCODE_BACK')
            if p.poll() is None:
                p.kill()
            return (p.stdout.read() if p.stdout else '') or ''
        _, installed, _ = PPC.try_install(apk, 'previous-tester')
        return 'Success' if installed else 'not installed'
    return sh(f'adb install {"-r " if replace else ""}{apk} 2>&1')


def main():
    sh(f'adb uninstall {PKG}')
    out = install(OLD, False)
    v1, t1 = facts()
    ok(f'previous tester build installs (v{v1})', 'Success' in out and v1, out[-200:])
    sh(f'adb shell am start -W -n {PKG}/.MainActivity', 120)
    time.sleep(5)
    out = install(NEW, True)
    v2, t2 = facts()
    ok(f'new tester build installs over it without uninstalling (v{v1} → v{v2})', 'Success' in out and v2 and v1 and v2 > v1, out[-200:])
    ok('it is an update, not a fresh install (first-install time kept)', t1 and t1 == t2, (t1, t2))
    sh(f'adb shell am force-stop {PKG}')
    sh(f'adb shell am start -W -n {PKG}/.MainActivity', 120)
    time.sleep(6)
    ok('the updated app is running', bool(sh(f'adb shell pidof {PKG}')))
    text = ''
    for _ in range(5):  # UI Automator can answer empty right after a cold start (new-key round 48776497286)
        sh('adb shell uiautomator dump /sdcard/u.xml', 60)
        text = ' '.join(re.findall(r'(?:text|content-desc)="([^"]+)"', sh('adb shell cat /sdcard/u.xml')))
        if any(w in text for w in ('Знайомство', 'How the game', 'МГП', 'Далі')):
            break
        time.sleep(3)
    ok('the updated app draws its screen', any(w in text for w in ('Знайомство', 'How the game', 'МГП', 'Далі')), text[:200])


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        ok('tester update check ran to the end', False, repr(e))
    f = RES.count('FAIL')
    print(f'SUMMARY TESTER-UPGRADE PASS={RES.count("PASS")} FAIL={f}', flush=True)
    sys.exit(1 if f else 0)
