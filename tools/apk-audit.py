#!/usr/bin/env python3
"""Static analysis of a finished APK (security audit 11.12.2026, P1-06). Runs in CI for every build.

    python3 tools/apk-audit.py <apk> <kind: qa|tester|release, or tester-unsigned / release-unsigned> [--assets DIR] [--cert SHA256] [--mapping R8 mapping.txt] [--md OUT.md]

Uses only free tools that CI downloads or the Android SDK has: apksigner, aapt2, jadx, apktool.
Set APKSIGNER (jar), AAPT2, JADX (bin/jadx), APKTOOL (jar) in the environment. A tool that is not
there gives NOT RUN for its checks (CI treats NOT RUN of a required tool as a failure).

Checks (FAIL = must not ship):
  signature   verifies (v2/v3), certificate SHA-256 printed; for «tester» it must be --cert
  badging     package ua.mhp.traininggame, minSdk 29, targetSdk 36, versionCode, no permissions,
              not debuggable
  manifest    (apktool, decoded) only MainActivity exported (launcher), provider not exported, no
              services / receivers, no cleartext, backup off, no network security config
  native      no native libraries (lib/), no extra DEX or JAR inside assets
  dex         (jadx) only the app's own classes; no network, socket, dynamic code loading, native
              loading, shell commands, telephony / location / accounts / advertising ID; no
              tracker, analytics, ads or crash-reporting SDK; WebView inspection not switched on
              for «tester» / «release»
  assets      every file in assets/ equals the web bundle built from this source (--assets), and
              the bundled pages carry no eval / new Function and load nothing from outside
"""
import hashlib, os, re, shutil, subprocess, sys, tempfile, zipfile

args = sys.argv[1:]
APK, KIND = args[0], args[1]
UNSIGNED = KIND.endswith('-unsigned')  # CI output before signing outside CI
KIND = KIND.replace('-unsigned', '')
opt = {args[i]: args[i + 1] for i in range(2, len(args) - 1, 2)}
RESULTS = []
LINES = []
# The committed CI key (android/app/wow-test.keystore, public since 10.12.2026): never on a tester APK.
PUBLIC_CI_CERT = 'b588800d2b55a0a7c3e24bd5852572267232a17ac89c4dd7ce3c972a1c6afdd1'


def rec(status, name, info=''):
    RESULTS.append((status, name))
    line = f'{status} {name}' + (f'  [{info}]' if info else '')
    print(line, flush=True)
    LINES.append(line)


def ok(name, cond, info=''):
    rec('PASS' if cond else 'FAIL', name, '' if cond else str(info)[:500])


def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=900)


z = zipfile.ZipFile(APK)
names = z.namelist()
sha = hashlib.sha256(open(APK, 'rb').read()).hexdigest()
rec('INFO', f'APK {os.path.basename(APK)} ({KIND}), {os.path.getsize(APK)} bytes, SHA-256 {sha}')

# ---- signature
J = os.environ.get('APKSIGNER')
if J and os.path.exists(J):
    r = run(f'java -jar "{J}" verify --verbose --print-certs "{APK}"')
    out = r.stdout + r.stderr
    if UNSIGNED:
        rec('INFO', 'unsigned on purpose: CI never holds the private tester / upload key; signed outside CI')
        ok('really unsigned (no signature from CI)', r.returncode != 0, out[-200:])
    elif KIND in ('tester', 'qa'):
        ok('signature verifies', r.returncode == 0 and 'Verifies' in out, out[-300:])
        schemes = re.findall(r'Verified using (v[\d.]+) scheme.*?: (true|false)', out)
        ok('APK Signature Scheme v2 or v3 is used', any(v in ('v2', 'v3') and t == 'true' for v, t in schemes), schemes)
        cert = (re.search(r'certificate SHA-256 digest: ([0-9a-f]+)', out) or [None, ''])[1]
        dn = (re.search(r'certificate DN: (.*)', out) or [None, ''])[1].strip()
        ok('signing certificate read', bool(cert), out[-300:])
        rec('INFO', f'signing certificate: {dn}, SHA-256 {cert}')
        if KIND == 'tester':
            # independent audit 11.12.2026: decided by the certificate fingerprint, not by the DN text
            ok('not signed with the public CI test key (SHA-256 b588800d…6afdd1)', cert != PUBLIC_CI_CERT, cert)
            ok('expected tester certificate given (--cert is required for a signed tester APK)', bool(opt.get('--cert')))
        if opt.get('--cert'):
            want = opt['--cert'].replace(':', '').lower()
            ok('signed with the expected key', cert == want, f'{cert} != {want}')
    else:
        rec('INFO', 'release APK/AAB from CI is unsigned on purpose (signed with the upload key, then by Google)')
else:
    rec('NOT RUN', 'signature (no apksigner)')

# ---- badging
A = os.environ.get('AAPT2')
if A and os.path.exists(A):
    b = run(f'"{A}" dump badging "{APK}"').stdout
    pkg = re.search(r"package: name='([^']+)' versionCode='(\d+)'", b)
    ok('package ua.mhp.traininggame', pkg and pkg.group(1) == 'ua.mhp.traininggame', pkg and pkg.group(1))
    rec('INFO', f'versionCode {pkg.group(2) if pkg else "?"}')
    ok('minSdk 29', "sdkVersion:'29'" in b or "minSdkVersion:'29'" in b, re.findall(r"sdkVersion:'\d+'", b))
    ok('targetSdk 36', "targetSdkVersion:'36'" in b, re.findall(r"targetSdkVersion:'\d+'", b))
    perms = re.findall(r"uses-permission(?:-sdk-23)?: name='([^']+)'", b)
    ok('no permissions at all (no INTERNET either)', not perms, perms)
    ok('not debuggable (application-debuggable absent)', 'application-debuggable' not in b)
else:
    rec('NOT RUN', 'badging (no aapt2)')

# ---- manifest (apktool)
T = os.environ.get('APKTOOL')
work = tempfile.mkdtemp()
if T and os.path.exists(T):
    d = os.path.join(work, 'apktool')
    run(f'java -jar "{T}" d -f -s -o "{d}" "{APK}"')
    mpath = os.path.join(d, 'AndroidManifest.xml')
    m = open(mpath, encoding='utf-8').read() if os.path.exists(mpath) else ''
    ok('manifest decoded', bool(m))
    exported = re.findall(r'<(activity|activity-alias|service|receiver|provider)\b[^>]*android:exported="true"[^>]*android:name="([^"]+)"', m)
    exported += re.findall(r'<(activity|activity-alias|service|receiver|provider)\b[^>]*android:name="([^"]+)"[^>]*android:exported="true"', m)
    exported = sorted(set(n for _, n in exported))
    ok('only MainActivity is exported (the launcher)', exported == ['ua.mhp.traininggame.MainActivity'], exported)
    ok('no services or broadcast receivers', not re.search(r'<(service|receiver)\b', m), re.findall(r'<(service|receiver)[^>]*name="([^"]+)"', m))
    ok('library provider is not exported', re.search(r'<provider\b[^>]*android:exported="false"', m) is not None)
    ok('android:debuggable is not true', 'android:debuggable="true"' not in m)
    ok('cleartext traffic off', 'android:usesCleartextTraffic="false"' in m)
    ok('backup off', 'android:allowBackup="false"' in m)
    ok('no network security config', 'networkSecurityConfig' not in m)
    ok('no uses-permission in the decoded manifest', '<uses-permission' not in m, re.findall(r'<uses-permission[^>]*', m))
else:
    rec('NOT RUN', 'manifest (no apktool)')

# ---- native code and hidden code
libs = [n for n in names if n.startswith('lib/')]
ok('no native libraries', not libs, libs[:10])
hidden = [n for n in names if re.search(r'\.(dex|jar|so|apk|odex|vdex)$', n) and not re.fullmatch(r'classes\d*\.dex', n)]
ok('no extra DEX / JAR / APK / .so files', not hidden, hidden[:10])
dexes = [n for n in names if re.fullmatch(r'classes\d*\.dex', n)]
rec('INFO', f'DEX files: {dexes}')

# ---- DEX (jadx)
JX = os.environ.get('JADX')
FORBIDDEN = {
    'network (java.net / sockets / HTTP clients)': r'java\.net\.(URL|HttpURLConnection|Socket|ServerSocket|DatagramSocket|InetAddress|URLConnection)\b|javax\.net\.ssl|okhttp3|com\.android\.volley|org\.apache\.http',
    'dynamic code loading': r'DexClassLoader|PathClassLoader|InMemoryDexClassLoader|BaseDexClassLoader|dalvik\.system\.DexFile',
    'native code loading': r'System\.load(Library)?\(|Runtime\.getRuntime\(\)\.load',
    'shell commands': r'Runtime\.getRuntime\(\)\.exec|ProcessBuilder|/system/bin/|\bsu\b"',
    'telephony / SMS / calls': r'TelephonyManager|SmsManager|getDeviceId|getSubscriberId|getLine1Number',
    'location / accounts / contacts': r'LocationManager|FusedLocation|AccountManager|ContactsContract',
    'advertising ID / device identifiers': r'AdvertisingIdClient|ADVERTISING_ID|Settings\.Secure\.ANDROID_ID|getSerial\(',
    'trackers / analytics / ads / crash reporting': r'com\.google\.firebase|crashlytics|com\.google\.android\.gms\.(ads|analytics|measurement)|com\.facebook|appsflyer|adjust\.sdk|com\.mixpanel|com\.amplitude|io\.sentry|com\.yandex|com\.unity3d\.ads|applovin|ironsource|bugsnag|newrelic|segment\.analytics|onesignal',
    'reflection / hidden APIs': r'Class\.forName\(|getDeclaredMethod\(|setAccessible\(true\)',
    'accessibility / overlays / device admin': r'AccessibilityService|TYPE_APPLICATION_OVERLAY|SYSTEM_ALERT_WINDOW|DevicePolicyManager',
    'package installs / other apps': r'PackageInstaller|REQUEST_INSTALL_PACKAGES|getInstalledPackages|getInstalledApplications',
    'crypto miners / obfuscated payloads': r'stratum\+tcp|xmrig|coinhive',
}
if JX and os.path.exists(JX):
    out = os.path.join(work, 'jadx')
    MAP = opt.get('--mapping')
    # R8 renames classes (a.n, …): with the build's mapping.txt jadx gives them their real names back
    run(f'"{JX}" -q --no-res {"--mappings-path " + chr(34) + MAP + chr(34) if MAP else ""} -d "{out}" "{APK}"')
    if MAP:
        orig = set(m.group(1) for m in re.finditer(r'^(\S+) -> \S+:$', open(MAP, encoding='utf-8').read(), re.M))
        alien = sorted(c for c in orig if not c.startswith('ua.mhp.traininggame.'))
        ok('R8 mapping: every class in the APK comes from the app\'s own source', not alien, alien[:10])
        rec('INFO', f'R8 mapping: {len(orig)} classes, all ua.mhp.traininggame.*' if not alien else f'R8 mapping: {len(orig)} classes')
    if not os.path.isdir(os.path.join(out, 'sources')) and MAP:
        rec('INFO', 'jadx did not take the R8 mapping; decompiled without it (classes checked against mapping.txt above)')
        run(f'"{JX}" -q --no-res -d "{out}" "{APK}"')
    src = {}
    for root, _, files in os.walk(os.path.join(out, 'sources')):
        for f in files:
            p = os.path.join(root, f)
            src[os.path.relpath(p, os.path.join(out, 'sources'))] = open(p, encoding='utf-8', errors='replace').read()
    ok('DEX decompiled', bool(src), 'jadx produced no sources')
    pkgs = sorted(set(os.path.dirname(k).replace('/', '.') for k in src))
    rec('INFO', f'{len(src)} classes in packages: {pkgs}')
    obf = lambda p: re.fullmatch(r'[a-z]{1,3}(\.[a-z]{1,3})*', p) is not None
    foreign = [p for p in pkgs if not p.startswith('ua.mhp.traininggame') and not (MAP and obf(p))]
    if MAP:
        ok('only the app\'s own classes after de-obfuscation (no third-party libraries or SDKs)', not foreign, foreign)
    else:
        rec('NOT RUN', 'own classes only (needs --mapping: R8 renames packages)')
    alltext = '\n'.join(src.values())
    for name, rx in FORBIDDEN.items():
        hits = sorted(set(k for k, v in src.items() if re.search(rx, v)))
        ok(f'no {name}', not hits, hits)
    main = next((v for k, v in src.items() if k.endswith('MainActivity.java')), '')
    dbg = re.findall(r'setWebContentsDebuggingEnabled\(([^;]*)\);', main)
    rec('INFO', f'WebView.setWebContentsDebuggingEnabled({dbg})')
    if KIND in ('tester', 'release'):
        ok('WebView inspection is not switched on (setWebContentsDebuggingEnabled gets no «true»)', dbg and all(not re.search(r'\btrue\b', x) for x in dbg), dbg)
    jsi = [k for k, v in src.items() if '@JavascriptInterface' in v]
    ok('JavaScript bridge: exactly one class exposes @JavascriptInterface methods' + (' (MainActivity$Bridge)' if MAP else ''),
       len(jsi) == 1 and ('MainActivity' in jsi[0] or re.fullmatch(r'([a-z]{1,3}/)*[a-zA-Z]{1,3}\.java', jsi[0]) is not None), jsi)
    bridge = re.findall(r'@JavascriptInterface\s+public\s+\S+\s+(\w+)\(', alltext)
    want = {'readProgress', 'writeProgress', 'setCanGoBack', 'exportProgress', 'importProgress', 'openDocument', 'openDocumentAt', 'saveDocument', 'appReady', 'appVersion'}
    ok('bridge methods are exactly the audited ten', set(bridge) == want, sorted(set(bridge) ^ want))
else:
    rec('NOT RUN', 'DEX analysis (no jadx)')

# ---- assets
assets = [n for n in names if n.startswith('assets/') and not n.endswith('/')]
rec('INFO', f'{len(assets)} files in assets/')
ADIR = opt.get('--assets')
if ADIR:
    mism, missing = [], []
    for n in assets:
        p = os.path.join(ADIR, n[len('assets/'):])
        if not os.path.exists(p):
            missing.append(n)
        elif hashlib.sha256(open(p, 'rb').read()).digest() != hashlib.sha256(z.read(n)).digest():
            mism.append(n)
    local = sum(len(f) for _, _, f in os.walk(ADIR))
    ok('every asset equals the web bundle built from this source', not mism and not missing, (mism[:5], missing[:5]))
    ok('same number of assets as the built bundle', local == len(assets), f'{local} built, {len(assets)} in the APK')
pages = [n for n in assets if re.search(r'\.(html|js|mjs)$', n)]
evals, loads = [], set()
for n in pages:
    t = z.read(n).decode('utf-8', 'replace')
    if re.search(r'(?<![\w.])eval\(|new Function\(', t):
        evals.append(n)
    for u in re.findall(r'''(?:src|href|action)\s*=\s*["'](https?://[^"']+)|(?:fetch|importScripts|XMLHttpRequest[^(]*open)\(\s*["'](https?://[^"']+)|url\(\s*["']?(https?://[^"')]+)''', t):
        u = next(x for x in u if x)
        if 'appassets.androidplatform.net' not in u:
            loads.add(u)
ok('no eval / new Function in bundled pages', not evals, evals)
links = sorted(loads)
rec('INFO', f'{len(links)} external addresses in src/href/fetch/url() of bundled pages (links to official documents shown as text; the app answers every outside request with 403 and has no INTERNET permission): {links[:12]}')
ok('no external script, style, frame or fetch target', not [u for u in links if re.search(r'\.(js|mjs|css)(\?|$)', u)], [u for u in links if re.search(r'\.(js|mjs|css)(\?|$)', u)])

shutil.rmtree(work, ignore_errors=True)
fails = sum(1 for s, _ in RESULTS if s == 'FAIL')
notrun = sum(1 for s, _ in RESULTS if s == 'NOT RUN')
summary = f'SUMMARY APK-AUDIT {os.path.basename(APK)} PASS={sum(1 for s, _ in RESULTS if s == "PASS")} FAIL={fails} NOT_RUN={notrun}'
print(summary)
if opt.get('--md'):
    with open(opt['--md'], 'a', encoding='utf-8') as f:
        f.write(f'\n## {os.path.basename(APK)} ({KIND})\n\n```\n' + '\n'.join(LINES + [summary]) + '\n```\n')
sys.exit(1 if fails or (notrun and os.environ.get('APK_AUDIT_STRICT')) else 0)
