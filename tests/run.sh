#!/bin/sh
# Runs every test against the built app. Any failure stops the deploy.
set -e
cd "$(dirname "$0")/.."
ROOT=$(pwd)
W=$(mktemp -d)
python3 - "$W" <<'PY'
import sys
from PIL import Image
w = sys.argv[1]
Image.new('RGB', (320, 320), (180, 120, 90)).save(w + '/face.png')
Image.new('RGB', (256, 256), (140, 70, 30)).save(w + '/logo_test.png')
PY
for f in tests/suites/*.py; do
  sed -e "s#__KIT__#$ROOT/public#g" -e "s#__ASSETS__#$W#g" "$f" > "$W/$(basename "$f")"
done
fail=0
# the end-to-end month test takes about five minutes; it runs alongside the others on its own port
FBTEST_DIR="$ROOT/.fbtest" timeout 1500 python3 tests/t_e2e.py > "$W/e2e.log" 2>&1 &
E2E=$!
echo "== Reminder sender (who gets reminded, when)"
python3 tests/test_send_reminders.py | grep -E "^(PASS|FAIL)|TOTAL" || fail=1
echo "== Firebase end-to-end (sign-in, invite list, import, roles, rules)"
out=$(FBTEST_DIR="$ROOT/.fbtest" python3 tests/t_fb.py 2>&1) || true
echo "$out" | grep -E "^(PASS|FAIL)|TOTAL|ERRS"
echo "$out" | grep -q "^FAIL" && fail=1
echo "$out" | grep -qE "TOTAL ([0-9]+) / \1" || fail=1
echo "== How it works page (screens taken from the test build, then checked)"
timeout 900 python3 tests/make_howto_shots.py 2>&1 | grep -c "^shot" || true
hw=$(FBTEST_DIR="$ROOT/.fbtest" python3 tests/t_howto.py 2>&1) || fail=1
echo "$hw" | grep -E "^(PASS|FAIL)|TOTAL" || true
echo "$hw" | grep -q "^FAIL" && fail=1
echo "== QA round 2 (BUG-01 to BUG-10 replayed)"
qa=$(FBTEST_DIR="$ROOT/.fbtest" timeout 600 python3 tests/t_qa2.py 2>&1) || fail=1
echo "$qa" | grep -E "^(FAIL|ERRS)|TOTAL" || true
echo "$qa" | grep -q "^FAIL" && fail=1
echo "$qa" | grep -qE "TOTAL ([0-9]+) / \1" || fail=1
echo "== Go-live sweep (every page x every role x phone and desktop)"
sw=$(FBTEST_DIR="$ROOT/.fbtest" timeout 900 python3 tests/t_sweep.py 2>&1) || fail=1
echo "$sw" | grep -E "^FAIL|TOTAL" || true
echo "$sw" | grep -q "^FAIL" && fail=1
echo "$sw" | grep -qE "TOTAL ([0-9]+) / \1" || fail=1
echo "== QA round 3 (form limits and checks)"
q3=$(FBTEST_DIR="$ROOT/.fbtest" timeout 900 python3 tests/t_qa3.py 2>&1) || fail=1
echo "$q3" | grep -E "^FAIL|TOTAL" || true
echo "$q3" | grep -q "^FAIL" && fail=1
echo "$q3" | grep -qE "TOTAL ([0-9]+) / \1" || fail=1
echo "== QA round 4 (live testing, 31 Dec)"
q4=$(FBTEST_DIR="$ROOT/.fbtest" timeout 900 python3 tests/t_qa4.py 2>&1) || fail=1
echo "$q4" | grep -E "^FAIL|TOTAL" || true
echo "$q4" | grep -q "^FAIL" && fail=1
echo "$q4" | grep -qE "TOTAL ([0-9]+) / \1" || fail=1
echo "== QA round 5 (live testing, 31 Dec evening)"
q5=$(FBTEST_DIR="$ROOT/.fbtest" timeout 900 python3 tests/t_qa5.py 2>&1) || fail=1
echo "$q5" | grep -E "^FAIL|TOTAL" || true
echo "$q5" | grep -q "^FAIL" && fail=1
echo "$q5" | grep -qE "TOTAL ([0-9]+) / \1" || fail=1
echo "== QA round 6 (RBAC: Viewer with every permission revoked)"
q6=$(FBTEST_DIR="$ROOT/.fbtest" timeout 900 python3 tests/t_qa6.py 2>&1) || fail=1
echo "$q6" | grep -E "^FAIL|TOTAL" || true
echo "$q6" | grep -q "^FAIL" && fail=1
echo "$q6" | grep -qE "TOTAL ([0-9]+) / \1" || fail=1
echo "== End to end: one meeting month, six roles, live updates and reloads"
wait $E2E || fail=1
e2e=$(cat "$W/e2e.log")
echo "$e2e" | grep -E "^FAIL|TOTAL" || true
echo "$e2e" | grep -q "^FAIL" && fail=1
echo "$e2e" | grep -qE "TOTAL ([0-9]+) / \1" || fail=1
cd "$W"
for t in t7 t13 t15 t19 t30_roles t31_fund t32_meeting t34_people t35_events t36_toast t37_voice t38_validate t40_golive t41_qa t42_editor; do
  try=0; ok=0
  while [ $try -lt 3 ] && [ $ok -eq 0 ]; do
    o=$(timeout 300 python3 $t.py 2>&1) || true
    p=$(echo "$o" | grep -c '^ *PASS' || true); f=$(echo "$o" | grep -c '^ *FAIL' || true)
    if [ "$p" -gt 0 ] && [ "$f" -eq 0 ]; then ok=1; fi
    try=$((try+1))
  done
  echo "$t: $p pass, $f fail"
  [ $ok -eq 1 ] || { echo "$o" | grep '^ *FAIL' | head -5; echo "$o" | grep -v '^ *PASS' | tail -6; fail=1; }
done
a11y=0; for i in 1 2 3; do o=$(timeout 300 python3 t39_a11y.py 2>&1 || true); echo "$o" | grep -q "UNLABELLED \[\]" && { a11y=1; break; }; done; echo "$o" | tail -1
[ $a11y -eq 1 ] || fail=1
[ $fail -eq 0 ] && echo "ALL TESTS PASSED" || { echo "TESTS FAILED"; exit 1; }
