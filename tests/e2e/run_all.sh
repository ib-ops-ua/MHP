#!/bin/sh
# Builds the web bundle and runs every end-to-end check; exits non-zero if any check fails.
# Usage: sh tests/e2e/run_all.sh
set -e
cd "$(dirname "$0")/../.."
OUT="${TMPDIR:-/tmp}/wow-e2e.html"
LOG="${TMPDIR:-/tmp}/wow-e2e-test.log"
node tools/build-web.mjs --out "$OUT"
fail=0
for t in tests/e2e/test_*.py; do
  echo "== $t"
  if ! python3 "$t" "$OUT" > "$LOG" 2>&1; then
    fail=1
    grep -E "^FAIL|Error" "$LOG" | head -20 || true
  fi
  tail -1 "$LOG"
done
exit $fail
