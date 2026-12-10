"""Compatibility run (Android 10–15, 2–8 GB RAM; owner request 09.12.2026).

Prints the device facts (Android version, RAM, WebView version), then:
- WebView 80+ → the full checks: upgrade test, learner journey, smoke test (the same scripts as on
  Android 14), plus a memory reading of the app after the journey;
- WebView older than 80 (an emulator image without updates; real phones update WebView from Google
  Play) → the app must not show a blank screen: it must show the «update Android System WebView»
  message. The full journey is reported NOT RUN with the reason, never as passed.
Usage on the runner (emulator booted): python3 tests/android/compat.py app-previous.apk app-qa.apk
"""
import re, subprocess, sys, time

PKG = 'ua.mhp.traininggame'
PREV, APK = sys.argv[1], sys.argv[2]


def sh(cmd, check=False):
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if check and r.returncode:
        print(r.stdout, r.stderr)
        raise SystemExit(r.returncode)
    return r.stdout.strip()


def webview_major():
    out = sh('adb shell dumpsys webviewupdate')
    m = re.search(r'Current WebView package \(name, version\): \(([^,]+), ([0-9]+)\.', out)
    return (m.group(1), int(m.group(2))) if m else ('?', 0)


def page_text(EXPR='document.body.innerText'):
    """The page text over the WebView DevTools socket (the qa build allows debugging); '' if unreachable."""
    import json, urllib.request
    try:
        import websocket
    except ImportError:
        return ''
    pid = sh(f'adb shell pidof {PKG}').split()
    if not pid:
        return ''
    sh('adb forward --remove tcp:9222')
    sh(f'adb forward tcp:9222 localabstract:webview_devtools_remote_{pid[0]}')
    for _ in range(10):
        try:
            t = [x for x in json.load(urllib.request.urlopen('http://127.0.0.1:9222/json/list', timeout=5)) if x.get('type') == 'page'][0]
            ws = websocket.create_connection(t['webSocketDebuggerUrl'], timeout=10)
            ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {'expression': EXPR, 'returnByValue': True}}))
            r = json.loads(ws.recv()); ws.close()
            return r.get('result', {}).get('result', {}).get('value', '') or ''
        except Exception:
            time.sleep(1)
    return ''



# The emulator's launcher often answers too slowly and an «Application Not Responding» dialog takes
# the focus and the taps (run 48385219951). Stop the launcher instead; error dialogs stay visible, because when they are hidden Android kills an app that is only briefly slow on the emulator.
sh('adb shell settings put global hide_error_dialogs 0')  # hidden dialogs make Android kill a briefly slow app (run 48394955047)
sh('adb shell am force-stop com.android.launcher3')
release = sh('adb shell getprop ro.build.version.release')
sdk = sh('adb shell getprop ro.build.version.sdk')
mem_kb = int(re.search(r'MemTotal:\s+(\d+)', sh('adb shell cat /proc/meminfo')).group(1))
low_ram = sh('adb shell getprop ro.config.low_ram') or 'false'
wv_pkg, wv = webview_major()
print(f'INFO Android {release} (API {sdk}), RAM {mem_kb // 1024} MB, low_ram={low_ram}, WebView {wv_pkg} {wv}', flush=True)

if wv >= 80:
    rc = 0
    # Diagnosis before the checks: does the app start on this WebView?
    sh(f'adb install -r {APK}')
    sh(f'adb shell am start -W -n {PKG}/.MainActivity')
    time.sleep(10)
    print('INFO app state on this WebView: ' + str(page_text("JSON.stringify({ready: document.readyState, modern: window.__mhpModern, tooOld: !!window.__mhpTooOld, data: typeof window.MHP_DATA, screen: document.getElementById('app')?.dataset.screen, text: document.body.innerText.slice(0, 120)})"))[:400], flush=True)
    cmds = [f'python3 tests/android/journey.py {APK}', f'sh tests/android/smoke.sh {APK}']
    if wv >= 85:
        cmds.insert(0, f'python3 tests/android/upgrade.py {PREV} {APK}')
    else:
        # The previous tester build (versionCode 21) still used «||=», which needs WebView 85.
        print(f'NOT RUN upgrade from build 21: that build needs WebView 85+, this image has {wv}', flush=True)
    for cmd in cmds:
        print(f'---- {cmd}', flush=True)
        try:
            r = subprocess.run(cmd, shell=True, timeout=1500)
            rc = rc or r.returncode
        except subprocess.TimeoutExpired:
            print(f'BLOCKED {cmd}: no result in 25 minutes (the emulator stopped answering?)', flush=True)
            rc = rc or 3
    sh(f'adb shell am start -W -n {PKG}/.MainActivity')
    time.sleep(4)
    pss = re.search(r'TOTAL PSS:\s+(\d+)|TOTAL\s+(\d+)', sh(f'adb shell dumpsys meminfo {PKG}'))
    if pss:
        print(f'INFO app memory (PSS) after the journey: {int(pss.group(1) or pss.group(2)) // 1024} MB', flush=True)
    print('PASS compatibility: full checks ran' if rc == 0 else 'FAIL compatibility: see the checks above', flush=True)
    sys.exit(rc)

# Old WebView: the app must explain what to update instead of a blank screen.
sh(f'adb install -r {APK}', check=True)
sh(f'adb shell am start -W -n {PKG}/.MainActivity')
time.sleep(8)
alive = bool(sh(f'adb shell pidof {PKG}'))
import os
os.makedirs('emulator-shots', exist_ok=True)
sh(f'adb exec-out screencap -p > emulator-shots/compat-api{sdk}-old-webview.png')
text = page_text()
if not text:
    sh('adb shell uiautomator dump /sdcard/ui.xml')
    text = sh('adb shell cat /sdcard/ui.xml')
print('INFO page text: ' + text[:160].replace('\n', ' '), flush=True)
shown = 'Android System WebView' in text and ('Потрібно оновити' in text or 'Please update' in text)
print(('PASS' if alive else 'FAIL') + ' app starts and keeps running on WebView ' + str(wv), flush=True)
print(('PASS' if shown else 'FAIL') + ' outdated WebView: the app asks to update Android System WebView (no blank screen)', flush=True)
print(f'NOT RUN full learner journey: this emulator image has WebView {wv}; the app needs 80+ '
      '(phones with Google Play update WebView automatically)', flush=True)
sys.exit(0 if alive and shown else 1)
