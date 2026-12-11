# APK analysis, build 33

CI run: https://github.com/ib-ops-ua/MHP/actions/runs/48772872721

## app-qa.apk (qa)

```
INFO APK app-qa.apk (qa), 41252159 bytes, SHA-256 761bb5381e18f1fcb0bb02e154f89d5abaea60d2bea09696df20ef903581af8d
PASS signature verifies
PASS APK Signature Scheme v2 or v3 is used
PASS signing certificate read
INFO signing certificate: CN=WOW test builds (not for Google Play), O=ib-ops-ua, SHA-256 b588800d2b55a0a7c3e24bd5852572267232a17ac89c4dd7ce3c972a1c6afdd1
PASS package ua.mhp.traininggame
INFO versionCode 33
PASS minSdk 29
PASS targetSdk 36
PASS no permissions at all (no INTERNET either)
PASS not debuggable (application-debuggable absent)
PASS manifest decoded
PASS only MainActivity is exported (the launcher)
PASS no services or broadcast receivers
PASS library provider is not exported
PASS android:debuggable is not true
PASS cleartext traffic off
PASS backup off
PASS no network security config
PASS no uses-permission in the decoded manifest
PASS no native libraries
PASS no extra DEX / JAR / APK / .so files
INFO DEX files: ['classes.dex']
PASS R8 mapping: every class in the APK comes from the app's own source
INFO R8 mapping: 25 classes, all ua.mhp.traininggame.*
PASS DEX decompiled
INFO 22 classes in packages: ['a', 'ua.mhp.traininggame']
PASS only the app's own classes after de-obfuscation (no third-party libraries or SDKs)
PASS no network (java.net / sockets / HTTP clients)
PASS no dynamic code loading
PASS no native code loading
PASS no shell commands
PASS no telephony / SMS / calls
PASS no location / accounts / contacts
PASS no advertising ID / device identifiers
PASS no trackers / analytics / ads / crash reporting
PASS no reflection / hidden APIs
PASS no accessibility / overlays / device admin
PASS no package installs / other apps
PASS no crypto miners / obfuscated payloads
INFO WebView.setWebContentsDebuggingEnabled(['true'])
PASS JavaScript bridge: exactly one class exposes @JavascriptInterface methods (MainActivity$Bridge)
PASS bridge methods are exactly the audited ten
INFO 238 files in assets/
PASS every asset equals the web bundle built from this source
PASS same number of assets as the built bundle
PASS no eval / new Function in bundled pages
INFO 0 external addresses in src/href/fetch/url() of bundled pages (links to official documents shown as text; the app answers every outside request with 403 and has no INTERNET permission): []
PASS no external script, style, frame or fetch target
SUMMARY APK-AUDIT app-qa.apk PASS=40 FAIL=0 NOT_RUN=0
```

## MHP-v33-tester-UNSIGNED.apk (tester)

```
INFO APK MHP-v33-tester-UNSIGNED.apk (tester), 41248067 bytes, SHA-256 a2fbf96a62543544493d94f8b36b2c9010cfc84127d716d36d7808b7f6af3249
INFO unsigned on purpose: CI never holds the private tester / upload key; signed outside CI
PASS really unsigned (no signature from CI)
PASS package ua.mhp.traininggame
INFO versionCode 33
PASS minSdk 29
PASS targetSdk 36
PASS no permissions at all (no INTERNET either)
PASS not debuggable (application-debuggable absent)
PASS manifest decoded
PASS only MainActivity is exported (the launcher)
PASS no services or broadcast receivers
PASS library provider is not exported
PASS android:debuggable is not true
PASS cleartext traffic off
PASS backup off
PASS no network security config
PASS no uses-permission in the decoded manifest
PASS no native libraries
PASS no extra DEX / JAR / APK / .so files
INFO DEX files: ['classes.dex']
PASS R8 mapping: every class in the APK comes from the app's own source
INFO R8 mapping: 25 classes, all ua.mhp.traininggame.*
PASS DEX decompiled
INFO 22 classes in packages: ['a', 'ua.mhp.traininggame']
PASS only the app's own classes after de-obfuscation (no third-party libraries or SDKs)
PASS no network (java.net / sockets / HTTP clients)
PASS no dynamic code loading
PASS no native code loading
PASS no shell commands
PASS no telephony / SMS / calls
PASS no location / accounts / contacts
PASS no advertising ID / device identifiers
PASS no trackers / analytics / ads / crash reporting
PASS no reflection / hidden APIs
PASS no accessibility / overlays / device admin
PASS no package installs / other apps
PASS no crypto miners / obfuscated payloads
INFO WebView.setWebContentsDebuggingEnabled(['this.f'])
PASS WebView inspection is not switched on (setWebContentsDebuggingEnabled gets no «true»)
PASS JavaScript bridge: exactly one class exposes @JavascriptInterface methods (MainActivity$Bridge)
PASS bridge methods are exactly the audited ten
INFO 238 files in assets/
PASS every asset equals the web bundle built from this source
PASS same number of assets as the built bundle
PASS no eval / new Function in bundled pages
INFO 0 external addresses in src/href/fetch/url() of bundled pages (links to official documents shown as text; the app answers every outside request with 403 and has no INTERNET permission): []
PASS no external script, style, frame or fetch target
SUMMARY APK-AUDIT MHP-v33-tester-UNSIGNED.apk PASS=39 FAIL=0 NOT_RUN=0
```
