#!/usr/bin/env bash
# Gate demo on synthetic and anonymized-replay artifacts. No network, no private data.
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
  print_prefixed "[$idx/6 $tag]" "$log" "$rc"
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
  print_prefixed "[$idx/6 $tag]" "$log" "$rc"
  if [ "$rc" -ne "$want_rc" ]; then
    echo "FAIL: $tag expected rc=$want_rc, got rc=$rc"
    fail=1
  fi
}

expect_leak() {
  local idx=$1
  local d; d=$(mktemp -d)
  printf 'doi 10.0000/example.heldout.001\n' > "$d/SKILL.md"
  local l1; l1=$("$PY" harness/check_eval_leakage.py "$d" 2>&1); local r1=$?
  printf '# clean manuscript\n' > "$d/SKILL.md"
  local l2; l2=$("$PY" harness/check_eval_leakage.py "$d" 2>&1); local r2=$?
  rm -f "$d/SKILL.md"; rmdir "$d" 2>/dev/null
  print_prefixed "[$idx/6 leak:planted]" "$l1" "$r1"
  print_prefixed "[$idx/6 leak:clean]" "$l2" "$r2"
  if [ "$r1" -ne 1 ] || [ "$r2" -ne 0 ]; then
    echo "FAIL: leak detector not two-way (planted rc=$r1, clean rc=$r2)"
    fail=1
  fi
}

run 1 ready   fixtures/artifacts_ready   0 RELEASE_READY
run 2 blocked fixtures/artifacts_blocked 1 REJECT
run 3 replay  fixtures/case_replay_round9 1 REJECT
expect_family 4 family_ok    fixtures/judges_ok.json    0
expect_family 5 family_alias fixtures/judges_alias.json 1
expect_leak 6

if [ "$fail" -ne 0 ]; then
  echo "DEMO FAILED"
  exit 1
fi
echo "DEMO PASSED (6/6)"
