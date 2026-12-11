"""Screenshots of the in-app PDF reader (build 33) for a visual check.

    python3 tests/android/reader_shot.py <qa.apk>

The qa build (same code as the tester build, WebView inspectable) is installed, the learner opens the
library and taps «Відкрити PDF» on the Instruction; the reader is captured on page 1, after a
double-tap zoom and on page 2 (screencap inside Android). Shots go to $SHOT_DIR.
"""
import os, re, subprocess, sys, time

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import journey as J

PKG = J.PKG
SHOTS = os.environ.get('SHOT_DIR', 'shots')
APK = sys.argv[1]
RES = []


def ok(name, cond, info=''):
    RES.append('PASS' if cond else 'FAIL')
    print(('PASS ' if cond else 'FAIL ') + name + ('' if cond else f'  [{str(info)[:200]}]'), flush=True)


def cap(name):
    png = subprocess.run('adb exec-out screencap -p', shell=True, capture_output=True, timeout=60).stdout
    good = png[:4] == b'\x89PNG' and len(png) > 20000
    if good:
        os.makedirs(SHOTS, exist_ok=True)
        open(os.path.join(SHOTS, name + '.png'), 'wb').write(png)
    print(('INFO screenshot ' if good else 'NOT RUN screenshot (empty picture: emulator) ') + name, flush=True)


def ui():
    J.sh('adb shell uiautomator dump /sdcard/r.xml')
    return J.sh('adb shell cat /sdcard/r.xml')


def main():
    J.sh(f'adb uninstall {PKG}')
    J.sh(f'adb install {APK}', 300)
    J.sh(f'adb shell am start -W -n {PKG}/.MainActivity', 120)
    J.W.connect()
    time.sleep(2)
    J.W.js("(()=>{for(let i=0;i<2;i++)document.querySelector('[data-act=introNext]')?.click();const n=document.getElementById('nick');if(n){n.value='Читач';n.dispatchEvent(new Event('input',{bubbles:true}))}document.querySelector('[data-act=introNext]')?.click()})()")
    time.sleep(1.5)
    J.nav('library')
    time.sleep(1)
    J.W.js("document.querySelector('[data-act=lawPdf][data-file=\"164.uk\"]')?.click()")
    for _ in range(12):
        time.sleep(1)
        if re.search(r'\b1 / \d+', ui()):
            break
    ok('the reader is open on page 1', 'PdfViewerActivity' in J.top_activity() and bool(re.search(r'\b1 / \d+', ui())), J.top_activity())
    time.sleep(1.5)
    cap('reader-page1')
    size = re.search(r'(\d+)x(\d+)', J.sh('adb shell wm size'))
    w, h = (int(size.group(1)), int(size.group(2))) if size else (1080, 2400)
    J.sh(f'adb shell input tap {w // 2} {h // 3}; sleep 0.1; adb shell input tap {w // 2} {h // 3}')
    time.sleep(1.5)
    cap('reader-zoomed')
    J.sh(f'adb shell input tap {w // 2} {h // 3}; sleep 0.1; adb shell input tap {w // 2} {h // 3}')
    time.sleep(1)
    x = ui()
    m = re.search(r'content-desc="(?:Наступна сторінка|Next page)"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', x)
    if m:
        a, b, c, d = map(int, m.groups())
        J.sh(f'adb shell input tap {(a + c) // 2} {(b + d) // 2}')
        time.sleep(2)
    ok('page 2 after «›»', bool(re.search(r'\b2 / \d+', ui())))
    cap('reader-page2')
    J.back()
    time.sleep(1)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        ok('reader screenshots ran to the end', False, repr(e))
    print(f'SUMMARY READER PASS={RES.count("PASS")} FAIL={RES.count("FAIL")}', flush=True)
    sys.exit(1 if 'FAIL' in RES else 0)
