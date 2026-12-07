#!/usr/bin/env bash
# Two-way gate demo on synthetic and anonymized-replay artifacts. No network, no private data.
set -u
cd "$(dirname "$0")" || exit 1
PY=${PY:-python3}

fail=0
print_prefixed() {
  local prefix=$1 text=$2 rc=$3
  local first rest
  first=$(printf '%s\n' "$text" | head -n 1)
  rest=$(printf '%s\n' "$text" | tail -n +2)
  echo "$prefix $first (rc=$rc)"
  if [ -n "$rest" ]; then
    printf '%s\n' "$rest"
  fi
}

run() {
  local idx=$1 tag=$2 dir=$3 want_rc=$4 want_verdict=$5
  local out; out=$(mktemp)
  local log; log=$("$PY" harness/build_verdict.py --artifacts-dir "$dir" --out "$out" 2>&1)
  local rc=$?
  local got; got=$("$PY" -c "import json,sys;print(json.load(open(sys.argv[1]))['verdict'])" "$out")
  print_prefixed "[$idx/5 $tag]" "$log" "$rc"
  if [ "$rc" -ne "$want_rc" ] || [ "$got" != "$want_verdict" ]; then
    echo "FAIL: $tag expected rc=$want_rc/$want_verdict, got rc=$rc/$got"
    fail=1
  fi
  rm -f "$out"
}

expect_family() {
  local idx=$1 tag=$2 file=$3 want_rc=$4
  local log; log=$("$PY" harness/check_family_collision.py "$file" 2>&1)
  local rc=$?
  print_prefixed "[$idx/5 $tag]" "$log" "$rc"
  if [ "$rc" -ne "$want_rc" ]; then
    echo "FAIL: $tag expected rc=$want_rc, got rc=$rc"
    fail=1
  fi
}

run 1 ready   fixtures/artifacts_ready   0 RELEASE_READY
run 2 blocked fixtures/artifacts_blocked 1 REJECT
run 3 replay  fixtures/case_replay_round9 1 REJECT
expect_family 4 family_ok    fixtures/judges_ok.json    0
expect_family 5 family_alias fixtures/judges_alias.json 1

if [ "$fail" -ne 0 ]; then
  echo "DEMO FAILED"
  exit 1
fi
echo "DEMO PASSED (5/5)"
