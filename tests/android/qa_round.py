"""One device of the independent test round (owner request 10.12.2026).

    python3 tests/android/qa_round.py "<label>"      (files from the build job in the current folder)

Steps, each with its own PASS/FAIL/BLOCKED/NOT RUN lines and a SUMMARY:
 1. device facts (Android, RAM, screen, WebView, image type);
 2. screens.py — screenshot tour with on-device measurements (WOWSHOT markers in the log);
 3. upgrade_chain.py — the builds testers were given, oldest first, played by the learner, then
    updated one by one to this build; every stored field compared, screenshots after each update;
 4. journey.py — the learner journey with real taps, keyboard, Back, rotation, games, file picker;
 5. smoke.sh — install, start, Back, rotation, logcat;
 6. AAB (only where QA_AAB=1): the Play bundle turned into APKs by bundletool for this exact device,
    as Google Play does, installed over the previous build; the app must start with the progress kept.
Builds older than 26 need WebView 85 («||=»); on older WebView images they are left out of the chain
and that is said in the log. WebView older than 80: only the «update Android System WebView» screen.
"""
import glob, json, os, re, subprocess, sys, time

LABEL = sys.argv[1] if len(sys.argv) > 1 else 'device'
PKG = 'ua.mhp.traininggame'
HERE = os.path.dirname(os.path.abspath(__file__))


def sh(cmd, timeout=120):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except subprocess.TimeoutExpired:
        return ''


def webview():
    out = sh('adb shell dumpsys webviewupdate')
    m = re.search(r'Current WebView package \(name, version\): \(([^,]+), ([0-9]+)\.', out)
    return (m.group(1), int(m.group(2))) if m else ('?', 0)


def code_of(apk):
    m = re.search(r'-v(\d+)\.apk$', apk)
    return int(m.group(1)) if m else 0


def emulator_state():
    """'ok', or why the emulator itself cannot go on (not the app): adb silent, Android's own System UI frozen."""
    try:
        if subprocess.run('adb shell echo ok', shell=True, capture_output=True, text=True, timeout=30).stdout.strip() != 'ok':
            return 'adb does not answer'
    except subprocess.TimeoutExpired:
        return 'adb does not answer (30 s)'
    focus = sh('adb shell dumpsys window | grep -m1 mCurrentFocus', 30)
    if 'Not Responding' in focus and 'systemui' in focus.lower():
        return 'Android System UI is not responding (emulator overload, not this app)'
    return 'ok'


STOPPED = []


def run(cmd, limit=1800):
    if STOPPED:
        print(f'NOT RUN {cmd}: the emulator had stopped ({STOPPED[0]})', flush=True)
        return 3
    st = emulator_state()
    if st != 'ok':
        # one recovery try: answer «Wait» on a system dialog, give the emulator a minute
        sh('adb shell input keyevent KEYCODE_DPAD_DOWN; adb shell input keyevent KEYCODE_ENTER', 30)
        time.sleep(60)
        st = emulator_state()
    if st != 'ok':
        STOPPED.append(st)
        print(f'BLOCKED emulator before «{cmd.split("/")[-1]}»: {st}', flush=True)
        return 3
    print(f'---- {cmd}', flush=True)
    # own process group: on a timeout the test driver itself is stopped too, not only the shell.
    # (QA round 10.12.2026: a hung screenshot tour kept driving the app during the next step and
    # seeded its own profile — the journey then saw a «lost» call sign.)
    p = subprocess.Popen(cmd, shell=True, start_new_session=True)
    try:
        return p.wait(timeout=limit)
    except subprocess.TimeoutExpired:
        import signal
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        p.wait()
        print(f'BLOCKED {cmd}: no result in {limit // 60} minutes (the device stopped answering?); the step was stopped', flush=True)
        return 3


def main():
    rel = sh('adb shell getprop ro.build.version.release')
    sdk = sh('adb shell getprop ro.build.version.sdk')
    mem = re.search(r'MemTotal:\s+(\d+)', sh('adb shell cat /proc/meminfo'))
    wv_pkg, wv = webview()
    flavor = sh('adb shell getprop ro.product.name') + ' / ' + sh('adb shell getprop ro.build.flavor')
    print(f'INFO {LABEL}: Android {rel} (API {sdk}), RAM {int(mem.group(1)) // 1024 if mem else "?"} MB, '
          f'screen {sh("adb shell wm size")} {sh("adb shell wm density")}, WebView {wv_pkg} {wv}, image {flavor}', flush=True)
    rc = 0
    if wv < 80:
        sh('adb install -r app-qa.apk', 300)
        sh(f'adb shell am start -W -n {PKG}/.MainActivity', 60)
        time.sleep(8)
        os.environ.setdefault('WOW_SHOT_MODE', 'screencap')
        rc = run(f'python3 {HERE}/compat.py app-previous.apk app-qa.apk', 600)
        print(f'NOT RUN screens, upgrade chain, journey on {LABEL}: WebView {wv} (the app needs 80+; phones with Google Play update it)', flush=True)
        return rc
    rc |= run(f'python3 {HERE}/screens.py app-qa.apk "{LABEL}"', 1800)
    chain = sorted(glob.glob('app-v*.apk'), key=code_of)
    if wv < 85:
        left = [a for a in chain if code_of(a) < 26]
        chain = [a for a in chain if code_of(a) >= 26]
        if left:
            print(f'NOT RUN upgrade from {", ".join(left)} on {LABEL}: those builds need WebView 85+, this image has {wv}', flush=True)
    if chain:
        rc |= run(f'python3 {HERE}/upgrade_chain.py {" ".join(chain)} app-qa.apk', 1800)
    rc |= run(f'python3 {HERE}/journey.py app-qa.apk', 1800)
    rc |= run(f'sh {HERE}/smoke.sh app-qa.apk', 900)
    if os.environ.get('QA_AAB') == '1' and os.path.exists('app-qa.aab') and os.path.exists('bundletool.jar'):
        rc |= aab_check(chain)
    sh(f'adb shell am start -W -n {PKG}/.MainActivity', 60)
    time.sleep(4)
    pss = re.search(r'TOTAL PSS:\s+(\d+)|TOTAL\s+(\d+)', sh(f'adb shell dumpsys meminfo {PKG}'))
    if pss:
        print(f'INFO app memory (PSS) on {LABEL}: {int(pss.group(1) or pss.group(2)) // 1024} MB', flush=True)
    return rc


def aab_check(chain):
    """The Play bundle, as Google Play would deliver it to this device, installed over the previous build."""
    sys.path.insert(0, HERE)
    import journey as J
    ok = True
    def rec(name, cond, info=''):
        nonlocal ok
        print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{str(info)[:300]}]'), flush=True)
        ok = ok and bool(cond)
    prev = chain[-1] if chain else 'app-previous.apk'
    sh(f'adb uninstall {PKG}')
    rec(f'AAB: previous build {prev} installed', 'Success' in sh(f'adb install {prev}', 300))
    sh(f'adb shell am start -W -n {PKG}/.MainActivity', 90)
    J.W.connect()
    J.W.js("window.MHPAndroid.writeProgress(JSON.stringify({nick:'Пакет',nickAuto:false,lang:'uk',level:1,xp:777,visits:3,_wowProgress:{revision:3,resetRevision:0}}))")
    sh(f'adb shell am force-stop {PKG}')
    sh(f'adb shell am start -W -n {PKG}/.MainActivity', 90)
    J.W.connect()
    before = J.W.js('window.MHPAndroid.readProgress()') or ''
    out = sh('java -jar bundletool.jar build-apks --bundle=app-qa.aab --output=play.apks --connected-device --overwrite '
             '--ks=android/app/wow-test.keystore --ks-key-alias=wowtest --ks-pass=pass:wowtest --key-pass=pass:wowtest 2>&1', 600)
    rec('AAB: bundletool made the APK set Google Play would serve to this device', os.path.exists('play.apks'), out[-300:])
    out = sh('java -jar bundletool.jar install-apks --apks=play.apks 2>&1', 600)
    code = re.search(r'versionCode=(\d+)', sh(f'adb shell dumpsys package {PKG}'))
    rec(f'AAB: installed over the previous build (versionCode now {code.group(1) if code else "?"})', 'error' not in out.lower(), out[-300:])
    sh(f'adb shell am start -W -n {PKG}/.MainActivity', 90)
    J.W.connect()
    after = J.W.js('window.MHPAndroid.readProgress()') or ''
    strip = lambda raw: {k: v for k, v in (json.loads(raw or '{}').get('progress') or json.loads(raw or '{}')).items() if k not in ('visits', '_wowProgress')}
    b, a = strip(before), strip(after)
    lost = {k: (b[k], a.get(k)) for k in b if a.get(k) != b[k]}
    # the newer build may add its own empty fields (controls: {}…): only what the learner had counts
    rec('AAB: the learner profile is the same after the update', not lost, lost)
    txt = J.W.js('document.body.innerText') or ''
    rec('AAB: the app from the bundle renders the learner (call sign, XP)', 'Пакет' in txt and '777' in re.sub(r'\s', '', txt), txt[:150])
    return 0 if ok else 1


if __name__ == '__main__':
    code = main()
    print(f'SUMMARY QA ROUND {LABEL}: ' + ('PASS' if code == 0 else 'BLOCKED' if code == 3 else 'FAIL'), flush=True)
    sys.exit(code)
