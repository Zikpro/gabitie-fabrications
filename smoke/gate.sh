#!/usr/bin/env bash
# Product gate. Refuses to run without its tools. Prints GATE PASSED only on a full green run.
set -uo pipefail
BENCH=${BENCH:-/home/mkb_cma/harmonix-v15b}
SITE=${SITE:-gabitie.local}
APP=fabrication_works
LOG=$(mktemp)
RUFF=${RUFF:-/home/mkb_cma/my-bench/env/bin/ruff}
[ -x "$RUFF" ] || { echo "GATE FAILED: ruff missing at $RUFF"; exit 2; }
"$RUFF" check --select F,E9,B --ignore B017 "$BENCH/apps/$APP" || { echo "GATE FAILED: ruff"; exit 1; }
cd "$BENCH"
bench --site "$SITE" run-tests --app "$APP" </dev/null >"$LOG" 2>&1
code=$?
tail -25 "$LOG"
grep -q "Testing is disabled" "$LOG" && { echo "GATE FAILED: testing disabled on $SITE"; exit 1; }
grep -qE "^Ran [1-9][0-9]* test" "$LOG" || { echo "GATE FAILED: no tests ran"; exit 1; }
[ "$code" -eq 0 ] || { echo "GATE FAILED: tests, exit $code, log $LOG"; exit 1; }
# bench run-tests can exit 0 with failures: trust only the runner's own verdict line.
grep -qE "^FAILED \(" "$LOG" && { echo "GATE FAILED: test failures, log $LOG"; exit 1; }
grep -qE "^OK( |$)" "$LOG" || { echo "GATE FAILED: no OK verdict, log $LOG"; exit 1; }
echo "GATE PASSED"
