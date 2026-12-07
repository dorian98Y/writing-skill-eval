# writing-skill-eval

English | [中文](README.zh-CN.md)

**What it is.** A release gate for a scientific-writing pipeline, built on 18 machine-checkable standards and an endpoint-level cross-family blind review. It generates no prose. It answers one question: may this version ship, and can the numbers behind that decision be trusted?

**What you get.** One verdict (`RELEASE_READY`, `CONDITIONAL_PASS` or `REJECT`), an exit code, and a `verdict.json` in which every standard carries the values it measured, the threshold it was compared against, and the artifact those numbers came from.

## How it works

```text
candidate pipeline
  └─ 18 auditors (yours) apply the standards
       └─ 19 std_*.json      status + measured + threshold + evidence
            └─ build_verdict.py     aggregates; never re-scores
                 └─ verdict.json + exit code
```

1. Each standard has its own auditor. The auditor measures the candidate and writes the numbers plus the threshold they must clear. STD-4.2 writes two files, P0 and P1, which is why 18 standards produce 19 artifacts.
2. `build_verdict.py` loads the 19 artifacts, applies the decision rule, and exits `0` or `1`. A missing or malformed artifact fails the gate instead of passing silently.
3. Three checks guard the review itself: every blind-review judge must resolve to a distinct model endpoint, ties stay in the denominator, and the candidate is scanned for held-out identifiers before review.
4. Exit `0` releases; exit `1` blocks.

**Pass criterion:** all P0 standards pass, and at most one P1 may be `CONDITIONAL`. Anything else is `REJECT`.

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

## What each metric is for

Every number below exists because a simpler number gives the wrong answer. The right-hand column is the failure the metric is there to catch.

| Metric | Question it answers | What it prevents |
|---|---|---|
| `raw_agreement` | Do two reviewers pick the same winner at all? | Reading one chance-corrected score as consensus |
| Gwet's AC1 | Do they agree beyond chance when scores cluster? | The kappa paradox on a narrow, tie-heavy scale |
| `spearman_rho` | Do they rank the same manuscripts the same way? | Polite middle scores that hide opposite rankings |
| `min_pos_consistency` | Does the verdict survive an A/B swap? | Position bias going unmeasured |
| `netwin`, ties in the denominator | Did the new version win more often than it lost? | Counting ties as wins, or dropping them |
| `weighted_delta` / 35 | Is the gain large enough to matter? | A positive sign with a trivial effect |
| deterministic A1 | Are facts and formatting correct? | Mistaking correctness for readability |
| `endpoint_host`, `alias_spoof_detected` | Are the judges actually independent? | One backend wearing two names |

## One case, end to end: "the new version is better"

**The claim.** Deterministic A1 rose from `2.825` to `4.562`, and every script-checkable item passed. On that basis the new version was about to become the default.

**The question the gate asks.** Did blind reviewers actually prefer it? The artifact below is the entire input to that standard's decision.

`fixtures/case_replay_round9/std_6_2.json`:

```json
{
  "status": "FAIL",
  "measured": {
    "comparison": "overall vs previous-version baseline",
    "pairs": 32,
    "win": 2,
    "loss": 7,
    "tie": 23,
    "tie_rate": 0.7188,
    "netwin": -0.1562,
    "weighted_delta": -0.356,
    "scale": 35,
    "deterministic_companion_a1": {
      "new": 4.562,
      "baseline": 2.825
    },
    "per_task_worst": {
      "task_A": -3.0,
      "task_B": -1.75,
      "task_C": -1.5
    }
  },
  "threshold": {
    "netwin": 0.2,
    "weighted_delta": 1.5
  }
}
```

**Run it:**

```bash
python3 harness/build_verdict.py --artifacts-dir fixtures/case_replay_round9 --out /tmp/verdict.json; echo "rc=$?"
```

```text
FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)']
rc=1
```

The `STD-6.2` entry inside `/tmp/verdict.json` (excerpt; the object mirrors the artifact above and adds `tier` and `evidence_path`):

```json
{
  "tier": "P0",
  "status": "FAIL",
  "evidence_path": "std_6_2.json"
}
```

**Reading it.** `2W/7L/23T` over 32 pairs gives `netwin = (2 - 7) / 32 = -0.1562`, below `+0.20`; the weighted gap is `-0.356/35`, below `+1.5`. The `23` ties stay in the denominator because a tie is not evidence of improvement: drop them and 2W/7L reads as a 22 percent win rate, hiding that 72 percent of pairs could not be separated at all. A1 answers only whether facts and formatting are right, never whether the paper is better; that is the blind review's job, and the blind review lost.

## A second case: "AC1 passed, so the raters agree"

From `fixtures/case_replay_round9/std_6_1.json` (measured/threshold excerpt; the file also carries `n_matchups`, `n_scores`, flip counts and the judge panel):

```json
{
  "status": "FAIL",
  "measured": {
    "raw_agreement": 0.6818,
    "gwet_ac1": 0.6081,
    "spearman_rho": 0.3407,
    "min_pos_consistency": 0.4545
  },
  "threshold": {
    "raw_agreement": 0.8,
    "gwet_ac1": 0.6,
    "spearman_rho": 0.7,
    "min_pos_consistency": 0.8
  }
}
```

AC1 `0.6081` clears `0.60`, but AC1 answers only "better than chance". `raw_agreement` `0.6818` misses `0.80`, `spearman_rho` `0.3407` misses `0.70`, and `min_pos_consistency` `0.4545` misses `0.80`: the reviewers agree above chance and still rank manuscripts differently. Four numbers, four different questions; one passing is not a pass.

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

`build_verdict.py` consumes 19 `std_*.json` files in one directory. Minimal contract: `{"status": "PASS", "measured": {...}, "threshold": {...}}`. Special cases: `std_4_2_p1.json` needs `p0_runtime_check` and `p1_status`; `std_5_2.json` and `std_6_4.json` need `p0_status`, `p1_status`, `status`; `std_6_1.json` carries `eval_run_id`, `generator` and `judge_panel` into the verdict when present; `std_5_1.json` needs `measured.heldout_sha256_intact`.

```bash
python3 harness/build_verdict.py --artifacts-dir <artifacts> --out verdict.json
```

## Boundaries

- Only the standards, the gate, family verification, leakage scanning and de-identification are published. No prompts, reference text, corpora or model outputs.
- Multi-endpoint blind-review collection and the per-standard auditors are not included; bring your own. The gate guarantees deterministic aggregation and rejects missing or malformed artifacts, but whether a `measured` value is true is the auditor's responsibility.
- Standard library only. MIT, see [`LICENSE`](LICENSE); scope and provenance in [`NOTICE.md`](NOTICE.md) ([中文](NOTICE.zh-CN.md)).
