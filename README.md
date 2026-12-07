# writing-skill-eval

English | [中文](README.zh-CN.md)

**This is an acceptance harness, not a writing skill.** It generates no prose. It answers one question: is a scientific-writing pipeline (a skill or an LLM workflow) good enough, and can its own scores be trusted?

18 machine-checkable standards, endpoint-level cross-family blind review, and a deterministic gate, aimed at three failure modes: same-model self-scoring, CLI aliases posing as distinct model families, and stitching scores across selectively re-run subsets.

## How it works

Each standard is checked by its own auditor, which writes one `std_*.json` containing `measured`, `threshold` and the evidence needed to recompute it. `build_verdict.py` only aggregates those files into a verdict and an exit code; it never re-scores anything, so a missing or malformed artifact fails the gate instead of passing silently.

Three checks guard the scoring itself: every blind-review judge must resolve to a distinct model endpoint, ties stay in the denominator, and a candidate skill is scanned for held-out identifiers before it can be reviewed.

**Pass criterion:** all P0 standards pass, and at most one P1 may be `CONDITIONAL`. Anything else is `REJECT` with exit code 1.

## 30-second check

```bash
bash run_demo.sh
```

```text
[1/6 ready] FINAL VERDICT: RELEASE_READY | p0_failed=[] | p1_failed=[] | p1_conditional=[] (rc=0)
[2/6 blocked] FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)'] (rc=1)
[3/6 replay] FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)'] (rc=1)
[4/6 family_ok] Family check: PASS | judges=3 distinct_families=3 (rc=0)
[5/6 family_alias] Family check: FAIL | judges=2 distinct_families=2 (rc=1)
  - J2: alias_spoof_detected=true
  - endpoint shared by ['J1', 'J2'] (gateway.example) - same backend, not a distinct family
[6/6 leak:planted] Leakage check: FAIL (hits=1, signatures=3) (rc=1)
[6/6 leak:clean] Leakage check: PASS (hits=0, signatures=3) (rc=0)
DEMO PASSED (6/6)
```

No network, no API key. Fixtures are synthetic, plus one anonymized replay of a real audit.

## What it has caught

| Case | Surface reading | Verdict |
|---|---|---|
| Only Gwet's AC1 `0.6081` (threshold `0.60`) | "Raters agree, ship it" | **FAIL**: `raw_agreement` `0.6818` (thr `0.80`), `spearman_rho` `0.3407` (thr `0.70`), `min_pos_consistency` `0.4545` (thr `0.80`) |
| `44` position inconsistencies | "Raters prefer slot A" | Opposite-winner flips only `1/103`; `43` are `WIN↔TIE` at the 1.5-point cut, so the defect is in tie handling, not ordering |
| Deterministic `A1 4.562 vs 2.825` | "New version is better across the board" | **FAIL**: blind review `2W/7L/23T`, `NetWin -0.1562` (thr `+0.20`), weighted `Δ -0.356/35` (thr `+1.5`), worst tasks `-3.000 / -1.750 / -1.500` |
| Two judges claiming distinct families | "Cross-family review holds" | **FAIL**: shared `endpoint_host` and `alias_spoof_detected=true`, i.e. one backend |

Full narratives (situation, why it looked right, what was changed, practical meaning) and copy-paste commands: [`docs/CASES.md`](docs/CASES.md) ([中文](docs/CASES.zh-CN.md)).

## Decision rule

| Condition | verdict | exit code |
|---|---|---|
| All P0 pass and all P1 pass | `RELEASE_READY` | `0` |
| All P0 pass and exactly one P1 is `CONDITIONAL` | `CONDITIONAL_PASS` | `0` |
| Anything else | `REJECT` | `1` |

The 18 standards and thresholds: [`standards/STANDARDS.md`](standards/STANDARDS.md) ([中文](standards/STANDARDS.zh-CN.md)).

## Layout

```text
standards/STANDARDS.md              English standards and thresholds
standards/STANDARDS.zh-CN.md        Chinese version
docs/CASES.md                       English case studies with reproduce commands
docs/CASES.zh-CN.md                 Chinese version
harness/build_verdict.py            gate: 19 std_*.json -> verdict + exit code
harness/check_family_collision.py   verify the judge panel is truly cross-family
harness/check_eval_leakage.py       scan a candidate skill for held-out identifiers
harness/sanitize_for_blind.py       de-identify manuscripts before blind review
fixtures/                           synthetic artifacts, anonymized replay, judge panels
integrations/hermes-skill.md        thin entry point (does not duplicate the implementation)
run_demo.sh                         6 two-way gate assertions
```

## Wiring it up

`build_verdict.py` consumes 19 `std_*.json` files in one directory. Minimal contract: `{"status": "PASS", "measured": {...}, "threshold": {...}}`. Special cases: `std_4_2_p1.json` needs `p0_runtime_check` and `p1_status`; `std_5_2.json` and `std_6_4.json` need `p0_status`, `p1_status`, `status`; `std_6_1.json` also needs `eval_run_id`, `generator`, `judge_panel`; `std_5_1.json` needs `measured.heldout_sha256_intact`.

```bash
python3 harness/build_verdict.py --artifacts-dir <artifacts> --out verdict.json
```

## Boundaries

- Only the standards, the gate, family verification, leakage scanning and de-identification are published. No prompts, reference text, corpora or model outputs.
- Multi-endpoint blind-review collection and the per-standard auditors are not included; bring your own. The harness guarantees deterministic aggregation and refuses unevidenced self-reports.
- Standard library only. MIT, see [`LICENSE`](LICENSE); scope and provenance in [`NOTICE.md`](NOTICE.md) ([中文](NOTICE.zh-CN.md)).
