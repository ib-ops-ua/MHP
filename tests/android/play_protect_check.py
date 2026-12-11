"""Google Play Protect on a Google Play emulator image (security audit 11.12.2026, P1-07).

    python3 tests/android/play_protect_check.py <new tester.apk> <old v30.apk>

Google Play images are «user» builds of Android with real Play services. With adb installs
verified too (verifier_verify_adb_installs=1), Play Protect checks every install the way it checks
an APK opened from a browser or a file manager. Each APK is installed on a clean device while UI
Automator watches the screen:
  - a Play Protect dialog (blocked / harmful / unsafe / «install anyway») is recorded with its exact
    text and a screenshot, then closed WITHOUT installing (nothing is bypassed);
  - a «send the app for a security scan?» prompt is answered «Don't send»: the APK is not sent to
    Google without the owner's permission (recorded as INFO);
  - the verifier's verdict is read from the log («verification result id=N, result=ALLOW/REJECT»).
Result: the new tester build must install with no warning (FAIL otherwise). v30 is the reference: what the tester saw.
An emulator without a Google account is not a real phone; the real-phone check is in PLAY_PROTECT_REPORT.md.
"""
import os, re, subprocess, sys, time

PKG = 'ua.mhp.traininggame'
SHOTS = os.environ.get('SHOT_DIR', 'shots')
RES = []
WARN = re.compile(r'harmful|blocked|unsafe|install anyway|install without scanning|шкідлив|заблоковано|небезпечн|усе одно встановити', re.I)
SCAN = re.compile(r'send (the )?app for (a )?security scan|scan app|надіслати .* на перевірку', re.I)


def sh(cmd, timeout=120):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except subprocess.TimeoutExpired:
        return ''


def rec(st, name, info=''):
    RES.append(st)
    print(f'{st} {name}' + (f'  [{str(info)[:600]}]' if info else ''), flush=True)


def screen():
    sh('adb shell uiautomator dump /sdcard/pp.xml', 40)
    x = sh('adb shell cat /sdcard/pp.xml', 40)
    nodes = re.findall(r'<node [^>]*?text="([^"]*)"[^>]*?package="([^"]*)"[^>]*?bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
    return x, nodes


def tap_text(nodes, rx):
    for t, pkg, a, b, c, d in nodes:
        if t and re.search(rx, t, re.I):
            sh(f'adb shell input tap {(int(a) + int(c)) // 2} {(int(b) + int(d)) // 2}')
            return t
    return None


def try_install(apk, tag):
    sh(f'adb uninstall {PKG}')
    sh('adb logcat -c')
    p = subprocess.Popen(f'adb install {apk}', shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    warned, scan_prompt, t0 = None, None, time.time()
    while p.poll() is None and time.time() - t0 < 180:
        time.sleep(3)
        x, nodes = screen()
        texts = ' | '.join(t for t, *_ in nodes if t)
        if SCAN.search(texts) and not scan_prompt:
            scan_prompt = texts[:300]
            png = subprocess.run('adb exec-out screencap -p', shell=True, capture_output=True, timeout=60).stdout
            os.makedirs(SHOTS, exist_ok=True); open(os.path.join(SHOTS, f'play-protect-{tag}-scan-prompt.png'), 'wb').write(png)
            tap_text(nodes, r"don.?t send|не надсилати") or sh('adb shell input keyevent KEYCODE_BACK')
            continue
        if WARN.search(texts) and ('vending' in x or 'gms' in x or 'packageinstaller' in x) and not warned:
            warned = texts[:500]
            png = subprocess.run('adb exec-out screencap -p', shell=True, capture_output=True, timeout=60).stdout
            os.makedirs(SHOTS, exist_ok=True); open(os.path.join(SHOTS, f'play-protect-{tag}.png'), 'wb').write(png)
            # the category Google gives, if any: open «More details» and read it (never «Install anyway»)
            if tap_text(nodes, r'^(more details|details|докладніше|детальніше|більше)$'):
                time.sleep(2)
                _, more = screen()
                warned += ' || DETAILS: ' + ' | '.join(t for t, *_ in more if t)[:700]
                png = subprocess.run('adb exec-out screencap -p', shell=True, capture_output=True, timeout=60).stdout
                open(os.path.join(SHOTS, f'play-protect-{tag}-details.png'), 'wb').write(png)
                x, nodes = screen()
            # close without installing: «OK» / «Don't install» / Back — never «Install anyway»
            tap_text(nodes, r"^(ok|got it|don.?t install|не встановлювати|зрозуміло)$") or sh('adb shell input keyevent KEYCODE_BACK')
            time.sleep(2)
    if p.poll() is None:
        p.kill()
    out = (p.stdout.read() if p.stdout else '') or ''
    log = sh('adb logcat -d -s Finsky:* PackageManager:* 2>/dev/null', 60)
    verdicts = re.findall(r'verification result id=\d+, result=([A-Z]+)', log)
    installed = 'versionCode=' in sh(f'adb shell dumpsys package {PKG} | grep -m1 versionCode')
    rec('INFO', f'{tag}: adb said {out.strip()[-160:]!r}; installed {installed}; verifier verdicts {verdicts}; scan prompt {bool(scan_prompt)}')
    if scan_prompt:
        rec('INFO', f'{tag}: Play Protect asked to send the app for a scan (answered «Don\'t send»): {scan_prompt}')
    if warned:
        rec('INFO', f'{tag}: Play Protect dialog text: {warned}')
    return warned, installed, verdicts


def main():
    NEW, OLD = sys.argv[1], sys.argv[2]
    if 'com.android.vending' not in sh('adb shell pm list packages com.android.vending'):
        rec('NOT RUN', 'Play Protect check: this image has no Google Play')
        return
    rec('INFO', f"Android {sh('adb shell getprop ro.build.version.release')}, build {sh('adb shell getprop ro.build.type')}, Play Store {sh('adb shell dumpsys package com.android.vending | grep -m1 versionName').strip()}")
    sh('adb shell settings put global verifier_verify_adb_installs 1')
    sh('adb shell settings put global package_verifier_enable 1')
    sh('adb shell settings put global package_verifier_user_consent 1')
    time.sleep(20)  # let Play services settle after boot
    w31, i31, v31 = try_install(NEW, 'new-tester')
    rec('PASS' if (not w31 and i31 and 'REJECT' not in v31) else 'FAIL',
        'the new tester build (private key) installs with no Play Protect warning', w31 or v31)
    w30, i30, v30 = try_install(OLD, 'v30')
    rec('INFO', f'reference v30 (old public key, QA build): ' + (f'Play Protect WARNED: {w30}' if w30 else f'no dialog; installed {i30}; verdicts {v30}'))
    for extra in sys.argv[3:]:  # more builds to compare (e.g. the previous tester build)
        we, ie, ve = try_install(extra, os.path.basename(extra))
        rec('INFO', f'{os.path.basename(extra)}: ' + (f'Play Protect WARNED: {we}' if we else f'no dialog; installed {ie}; verdicts {ve}'))
    sh(f'adb uninstall {PKG}')


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        rec('FAIL', 'Play Protect check ran to the end', repr(e))
    f = RES.count('FAIL')
    print(f'SUMMARY PLAY-PROTECT PASS={RES.count("PASS")} FAIL={f} NOT_RUN={RES.count("NOT RUN")}', flush=True)
    sys.exit(1 if f else 0)
