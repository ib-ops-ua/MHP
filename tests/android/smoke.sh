#!/bin/sh
# Emulator smoke test for the WOW APK: install, start, screenshots, Back behaviour,
# rotation without reload, no crash. Usage: sh tests/android/smoke.sh app-debug.apk
set -eu
APK="$1"
PKG=ua.mhp.traininggame
OUT=emulator-shots
mkdir -p "$OUT"
# Off unless WOW_SHOTS=1: captures preceded emulator freezes on the CI software GPU.
shot() { [ "${WOW_SHOTS:-}" = 1 ] && adb emu screenrecord screenshot "$(pwd)/$OUT/$1.png" >/dev/null 2>&1 || true; }
# The CI emulator (software GPU) sometimes goes offline on a rotation ("bad color buffer handle").
# That is the emulator failing, not the app: report it as an infrastructure warning and stop,
# instead of a failed app check. A real app crash is still caught from logcat below.
emu_down() { [ "$(adb get-state 2>/dev/null)" != "device" ]; }
infra() { echo "BLOCKED: emulator went offline during '$1' (not an app failure, not a pass)"; echo "::error::Smoke test BLOCKED by the emulator during '$1'"; exit 3; }
alive() { adb shell pidof "$PKG" >/dev/null 2>&1; }
front() { adb shell dumpsys activity activities | grep -m1 -E "topResumedActivity|mResumedActivity|ResumedActivity:" | grep -q "$PKG"; }

adb install -r "$APK"
adb logcat -c
adb shell am start -W -n "$PKG/.MainActivity"
sleep 8
shot 01-start
alive || { echo "app not running after start"; exit 1; }

# First intro screen: Back must leave the app (to the launcher), not get stuck.
# The CI emulator is slow (software GPU, 2 cores): give the page time to render and the closing
# animation time to finish before judging.
sleep 6
adb shell input keyevent 4
left=0
for i in 1 2 3 4 5 6 7 8 9 10; do
  sleep 1
  if ! front; then left=1; break; fi
done
shot 02-after-back-on-intro
if [ "$left" != 1 ]; then echo "Back on the first screen did not leave the app"; exit 1; fi

# Bring it back; rotate; the app must survive without a crash.
adb shell am start -W -n "$PKG/.MainActivity"
sleep 3
adb shell settings put system accelerometer_rotation 0
adb shell settings put system user_rotation 1
sleep 3
emu_down && infra rotation
shot 03-landscape
adb shell settings put system user_rotation 0
sleep 2
shot 04-portrait
emu_down && infra rotation
alive || { echo "app died after rotation"; exit 1; }

# Large screen (tablet-like) layout
adb shell wm size 1600x2560
adb shell wm density 320
sleep 3
shot 05-tablet
adb shell wm size reset
adb shell wm density reset

if adb logcat -d | grep -E "FATAL EXCEPTION|AndroidRuntime: .*$PKG" ; then
  echo "crash found in logcat"; exit 1
fi
echo "emulator smoke test passed"
