
## MHP-tester.apk (tester)

```
INFO APK MHP-tester.apk (tester), 41255031 bytes, SHA-256 1f3c7d73d45f4adbf1b56fca5495e79a05e85c8b7c8827ee811537da3818f4f4
PASS signature verifies
PASS APK Signature Scheme v2 or v3 is used
PASS signing certificate read
INFO signing certificate: CN=MHP tester builds, SHA-256 7fc4a897cda0502e3f82585039a42b4ee77873442e34b2928c40ad7ac3b6d7b5
PASS not signed with the public CI test key (SHA-256 b588800d…6afdd1)
PASS expected tester certificate given (--cert is required for a signed tester APK)
PASS signed with the expected key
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
PASS no eval / new Function in bundled pages
INFO 0 external addresses in src/href/fetch/url() of bundled pages (links to official documents shown as text; the app answers every outside request with 403 and has no INTERNET permission): []
PASS no external script, style, frame or fetch target
SUMMARY APK-AUDIT MHP-tester.apk PASS=42 FAIL=0 NOT_RUN=0
```
