# writing-skill-eval

English | [中文](README.zh-CN.md)

**What it is.** A release gate for a scientific-writing pipeline, built on 18 machine-checkable standards and an endpoint-level cross-family blind review. It generates no prose. It answers one question: may this version ship, and can the numbers behind that decision be trusted? It is built this way because prompt-level iteration stops separating strong models: what separates them is whether the pipeline clears a fixed bar.

**What you get.** One verdict (`RELEASE_READY`, `CONDITIONAL_PASS` or `REJECT`), an exit code, and a `verdict.json` in which every standard carries the values it measured, the threshold it was compared against, and the artifact those numbers came from.

## The 18 standards

`P0` is a hard gate: one FAIL rejects. `P0/P1` is scored twice: the P0 half is a hard gate, the P1 half may be `CONDITIONAL`. `P1` alone is a release-quality gate that also blocks unless it is the single `CONDITIONAL`. Full definitions: [`standards/STANDARDS.md`](standards/STANDARDS.md).

| # | What the standard checks | Gate | Pass rule |
|---|---|---|---|
| 1.1 | **Unification, entry size.** The entry point must stay small enough to load on every task, and every route must be reachable from it. | P0 | description ≤ 60 chars; SKILL.md ≤ 150 lines and ≤ 18 KB; routing coverage 100% |
| 1.2 | **Unification, boundaries.** The skill must own its territory: no legacy paths, no duplicate implementation, and the routing tasks must all land in the right place. | P0 | legacy paths / duplicate implementations = 0; 12-task routing = 100% |
| 1.3 | **Unification, links and consistency.** Every reference resolves, and the documents describe the code that actually exists. | P0 | broken links = 0; doc-code drift = 0; structure/citation mismatch = 0 |
| 2.1 | **Runnable, CLI contract.** Every script runs under the default interpreter and exposes a stable `--help`; every checker can emit `--json`. | P0 | all scripts `python3 --help` = 100%; checker `--json` = 100% |
| 2.2 | **Runnable, document tooling.** DOCX, CJK, PDF and CDXML tools produce the right output: word counts within tolerance, citation faults caught, no false alarms. | P0 | bilingual word count error ≤ ±1%; citation-fault interception 100%; false positives 0% |
| 2.3 | **Runnable, generalisation.** The detector still works outside the domain it was tuned on, in both chemistry and ML, and in each chemistry subfield. | P0 | overall accuracy ≥ 95%; chem and ML recall each ≥ 95%; 6 chem subfields each ≥ 80% |
| 3.1 | **Error interception, physical chemistry.** Injected hard errors are caught, including fatal red lines and errors split across a line wrap. | P0 | total interception ≥ 95%; fatal red lines 100%; line-wrap robustness 100% |
| 3.2 | **Error interception, fabrication.** Nothing is invented, no DOI points at the wrong paper, and an out-of-scope citation is recognised as such. | P0 | fabricated items = 0; `DOI_MISMATCH` = 0; scope mismatch detected 100% |
| 3.3 | **Error interception, false positives.** On clean published prose the checker stays quiet, so authors do not learn to ignore it. | P0 | non-preference hard errors ≤ 5%; legal-boundary false positives 0% |
| 3.4 | **Error interception, rebuttals.** Every reviewer comment is covered, sycophancy does not pass, and the red team finds the planted flaws. | P0 | comment coverage 100%; editor escalation to P1 100%; red-team recall ≥ 80% (fatal 100%) |
| 4.1 | **Corpus, assets.** The percentile corpus is large enough and drawn from whitelisted research articles, with no overlap with the evaluation set. | P0 | abstracts ≥ 120 / intros ≥ 50 / results+methods ≥ 30; whitelisted research articles 100%; eval DOI overlap = 0 |
| 4.2 | **Corpus, single source.** Section parsing and `--json` work, thresholds come from one place with no hardcoded magic numbers, and the chemistry and ML calibration gates pass. | P0/P1 | four-section parsing + `--json` = 100%; hardcoded magic numbers = 0; chem 8 metrics pass ≥ 85%; ML 0 ERROR |
| 5.1 | **Benchmark, real cases.** The case library is real and isolated: enough dev and locked cases, a stated real-provenance share, and no leakage between them. | P0 | dev ≥ 8 + locked ≥ 8 (chem 65% / ML 35%); real provenance ≥ 60%; leakage = 0 |
| 5.2 | **Benchmark, claim recall.** On reconstructed papers the checker misses no contradiction, forbidden inference or unsourced hallucination, on average and per paper. | P0/P1 | contradictions / forbidden inferences / unsourced hallucinations = 0; mean recall ≥ 85%, per paper ≥ 75% |
| 6.1 | **Blind review, independence.** Judges are genuinely cross-family, manuscripts are de-identified, and agreement is checked four ways: raw, AC1, rank correlation and position consistency. | P0 | family intersection = ∅; de-identification leaks or truncation = 0; position consistency ≥ 80%; raw ≥ 80% and AC1 ≥ 0.60 and ρ ≥ 0.70 |
| 6.2 | **Blind review, gain.** The new version beats both a bare model and the previous version on net win and weighted delta, with ties counted. | P0 | vs bare model NetWin ≥ +0.50 and Δ ≥ +3.5/35; vs previous version ≥ +0.20 and Δ ≥ +1.5/35; ML Δ ≥ −0.5 and win+tie ≥ 66% |
| 6.3 | **Journal fidelity, external anchor.** Output sits close to published text on distribution and human gap, with the claims-match-evidence dimension above 4.0. | P1 | `D_IQR ≤ 1.25`; `human_gap ≤ 3.0/35`; `parity_dim_ratio ≥ 3/7`; M7 ≥ 4.0 with no paper < 3.5 |
| 6.4 | **Runtime closure.** What the skill claims to load and run matches what it actually loads and runs, with no cross-track reads. | P0/P1 | self-report vs execution mismatch = 0; required reads ≥ 95%; cross-track reads = 0; checkers actually executed 100% |

## Why a gate, not more prompting

Writing skills are usually iterated by editing prompts, and with a strong model those edits always produce plausible prose. Plausible is not measurable: the next version looks better and nothing in the output says whether it is. A fixed standard changes the loop. Each iteration is judged against the same thresholds by auditors that leave `measured` and `threshold` behind, so two versions are comparable and a failure names the standard to fix. The stronger the model, the less prompt craft separates versions; what separates them is whether the pipeline clears the same bar every time. That is why this repository ships standards and a gate rather than a prompt library.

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

## What a defect looks like on the page

Four synthetic examples, one per case. They show the defect in prose; they are not excerpts from any manuscript.

**Synthetic example (polite agreement).** The blind review uses a 7-dimension, 35-point scale, and both versions usually land mid-scale. Take three pairs: rater A gives 25, 26, 25 and rater B gives 26, 25, 26. Their scores sit in a narrow band, so Gwet's AC1, which measures agreement beyond chance, still clears `0.60`; yet on which version is better they disagree on all three. The real round had `gwet_ac1` `0.6081` with `spearman_rho` at `0.3407`, which is this exact pattern.

**Synthetic example.** On the 35-point scale, the two drafts differ by roughly `1.5` points, and a missing solvent ratio in the methods paragraph accounts for about `0.5` of that. Order alone shifts the measured gap by a couple of tenths: with A first it reads `1.6` and A wins, with B first it reads `1.4` and the pair ties. The rater is not favouring a slot: the `1.5`-point win/tie line has no written rule for what counts as a real difference.

**Synthetic example (all green, lower score).** The old methods paragraph read "stirred at 80 °C for 2 h, cooled, yield 82%, characterization in Figure 2" and occasionally tripped a format check. To raise the script score, which moved A1 from `2.825` to `4.562`, the new version replaced it with "the product was synthesized under standard conditions and characterized; the reaction proceeded efficiently." Nothing trips the checker now, but reviewers deduct on M2 (no reproducible parameters) and M7 ("efficient" instead of measured data). The real blind review, `2W/7L/23T` with a worst task at `-3.000`, is this kind of regression.

**Synthetic example (one backend, two names).** A team routes its reviews through one API gateway and registers `J1` as `family-alpha` and `J2` as `family-beta`; on paper the panel is cross-family. But both resolve to the same `endpoint_host` (`gateway.example` in `fixtures/judges_alias.json`), and `J2` trips `alias_spoof_detected=true`. That is one reviewer scoring under two names: agreement between them is guaranteed, not evidence.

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
- Case excerpts marked **Synthetic example** are illustrative, not manuscript text.
- Multi-endpoint blind-review collection and the per-standard auditors are not included; bring your own. The gate guarantees deterministic aggregation and rejects missing or malformed artifacts, but whether a `measured` value is true is the auditor's responsibility.
- Standard library only. MIT, see [`LICENSE`](LICENSE); scope and provenance in [`NOTICE.md`](NOTICE.md) ([中文](NOTICE.zh-CN.md)).
