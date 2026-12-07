# What it has actually caught (4 cases, identifiers removed)

English | [中文](CASES.zh-CN.md)

All four cases reproduce from the repository root; `bash run_demo.sh` covers the replay gate (cases 1–3) and the family check (case 4).

---

## Case 1 — "Gwet's AC1 cleared the bar, so the raters agree"

One blind-review round (22 matchups / 30 scores), STD-6.1 measured:

```text
raw_agreement        0.6818   thr >= 0.80   FAIL
gwet_ac1             0.6081   thr >= 0.60   PASS   <- the only metric that passed
spearman_rho         0.3407   thr >= 0.70   FAIL
min_pos_consistency  0.4545   thr >= 0.80   FAIL
```

**What the harness does:** STD-6.1 requires all four conditions simultaneously. Reading AC1 alone yields the opposite conclusion.

**Reproduce:**

```bash
python3 harness/build_verdict.py --artifacts-dir fixtures/case_replay_round9 --out /tmp/verdict_replay.json; echo "rc=$?"
python3 -c "import json; d=json.load(open('/tmp/verdict_replay.json'))['standards']['STD-6.1']; print(d['status'], {k:d['measured'][k] for k in ('raw_agreement','gwet_ac1','spearman_rho','min_pos_consistency')})"
```

**Expected** (`rc=1`):

```text
FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)']
rc=1
FAIL {'raw_agreement': 0.6818, 'gwet_ac1': 0.6081, 'spearman_rho': 0.3407, 'min_pos_consistency': 0.4545}
```

---

## Case 2 — "The raters are position-biased" was the wrong diagnosis

Same replay: of 44 position inconsistencies, **43 were `WIN↔TIE`** at the 1.5-point cut. True **opposite-winner flips: 1 in 103** (0.97%), and 3 of 4 complete families had zero.

```text
opposite_winner_flips   1 / 103   -> no meaningful position bias
win_tie_flips           43        -> the defect is tie handling / score resolution
position_inconsistent   44        -> 1 + 43 = 44
```

**What the harness does:** it separates position bias from boundary resolution so a protocol defect is not reported as model unfairness. The fix went into the scoring resolution, not the candidate order.

**Reproduce:**

```bash
python3 -c "import json; m=json.load(open('fixtures/case_replay_round9/std_6_1.json'))['measured']; assert m['opposite_winner_flips']+m['win_tie_flips']==m['position_inconsistent']; print(f\"opposite={m['opposite_winner_flips']}/{m['total_flips']} ({m['opposite_winner_flips']/m['total_flips']:.2%}), win_tie={m['win_tie_flips']}, inconsistent={m['position_inconsistent']}\"); echo \"rc=$?\""
```

**Expected** (`rc=0`):

```text
opposite=1/103 (0.97%), win_tie=43, inconsistent=44
rc=0
```

---

## Case 3 — Deterministic metrics won, blind review still lost

Same candidate against the previous-version baseline:

```text
deterministic A1 mean   new 4.562   vs   base 2.825      <- new wins
chem deterministic gate 1.00 (0 errors) vs 0.80 (2 errors)
blind review vs base    2W / 7L / 23T   (32 pairs)
NetWin                  -0.1562    thr >= +0.20   FAIL
weighted delta          -0.356/35  thr >= +1.5/35 FAIL
worst tasks             -3.000 / -1.750 / -1.500
```

Dimensions M2 and M7 were systematically negative.

**What the harness does:** STD-6.2 gates on both `NetWin` and weighted `Δ/35`, and forces ties into the denominator. Dropping the 23 ties would have turned a real loss into "roughly equal".

**Reproduce:**

```bash
python3 -c "import json; d=json.load(open('fixtures/case_replay_round9/std_6_2.json')); m=d['measured']; print(d['status'], f\"{m['win']}W/{m['loss']}L/{m['tie']}T\", f\"NetWin={m['netwin']:.4f}\", f\"delta={m['weighted_delta']:.3f}/{m['scale']}\", f\"A1={m['deterministic_companion_a1']['new']:.3f} vs {m['deterministic_companion_a1']['baseline']:.3f}\", [f'{v:.3f}' for v in m['per_task_worst'].values()])"
python3 harness/build_verdict.py --artifacts-dir fixtures/case_replay_round9 --out /tmp/verdict_replay.json; echo "rc=$?"
```

**Expected** (`rc=1`):

```text
FAIL 2W/7L/23T NetWin=-0.1562 delta=-0.356/35 A1=4.562 vs 2.825 ['-3.000', '-1.750', '-1.500']
FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)']
rc=1
```

---

## Case 4 — Two "different" families on one backend

The panel claims cross-family review, but two judges share an `endpoint_host` and one is flagged as an alias:

**What the harness does:** `check_family_collision.py` de-duplicates by both `resolved_canonical_family` and `endpoint_host`, and checks `alias_spoof_detected`. Family names can be self-reported; endpoints cannot.

**Reproduce:**

```bash
python3 harness/check_family_collision.py fixtures/judges_alias.json; echo "rc=$?"
python3 harness/check_family_collision.py fixtures/judges_ok.json; echo "rc=$?"
```

**Expected** (negative `rc=1`, positive `rc=0`):

```text
Family check: FAIL | judges=2 distinct_families=2
  - J2: alias_spoof_detected=true
  - endpoint shared by ['J1', 'J2'] (gateway.example) - same backend, not a distinct family
rc=1
Family check: PASS | judges=3 distinct_families=3
rc=0
```

---

## Boundary

The `measured` values above replay real audit numbers with identifiers removed. Manuscripts, prompts, corpora and model outputs are not in this repository. The replay validates the **gate logic**, not the original scoring.
