#!/usr/bin/env bash
# Two-way gate demo on synthetic artifacts. No network, no private data.
set -u
cd "$(dirname "$0")" || exit 1
PY=${PY:-python3}

fail=0
run() {
  local tag=$1 dir=$2 want_rc=$3 want_verdict=$4
  local out; out=$(mktemp)
  local log; log=$("$PY" harness/build_verdict.py --artifacts-dir "$dir" --out "$out" 2>&1)
  local rc=$?
  echo "$log"
  local got; got=$("$PY" -c "import json,sys;print(json.load(open('$out'))['verdict'])")
  if [ "$rc" -ne "$want_rc" ] || [ "$got" != "$want_verdict" ]; then
    echo "FAIL: $tag expected rc=$want_rc/$want_verdict, got rc=$rc/$got"
    fail=1
  else
    echo "OK: $tag -> $got (rc=$rc)"
  fi
  rm -f "$out"
}

expect_family() {
  local tag=$1 file=$2 want_rc=$3
  local log; log=$("$PY" harness/check_family_collision.py "$file" 2>&1)
  local rc=$?
  echo "$log"
  if [ "$rc" -ne "$want_rc" ]; then
    echo "FAIL: $tag expected rc=$want_rc, got rc=$rc"
    fail=1
  else
    echo "OK: $tag -> rc=$rc"
  fi
}

echo "--- case 1: baseline vs failing run ---"
run ready   fixtures/artifacts_ready   0 RELEASE_READY
run blocked fixtures/artifacts_blocked 1 REJECT

echo "--- case 2: replayed real audit (one metric looked fine) ---"
run replay  fixtures/case_replay_round9 1 REJECT

echo "--- case 3: cross-family judge panel ---"
expect_family family_ok    fixtures/judges_ok.json    0
expect_family family_alias fixtures/judges_alias.json 1

if [ "$fail" -ne 0 ]; then
  echo "DEMO FAILED"
  exit 1
fi
echo "DEMO PASSED (5/5)"
