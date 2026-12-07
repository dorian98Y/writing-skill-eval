# Acceptance Standards v3.0 (public edition)

English | [中文](STANDARDS.zh-CN.md)

18 machine-checkable standards for accepting a scientific-writing skill or LLM writing pipeline. P0 = hard gate; any P0 failure means `REJECT`. At most one P1 may be `CONDITIONAL` for `CONDITIONAL_PASS`.

## 0. Three anti-distortion principles

1. **Endpoint-level cross-family judges.** Each judge must resolve to a distinct model family, verified against the real `model` id in the API response. CLI aliases or two names behind one endpoint are treated as leakage.
2. **Atomic blind review.** Every candidate and every task is scored in one batch. Re-running a subset and stitching the new scores onto old ones is forbidden.
3. **No evidence, no pass.** Every standard must leave recomputable `measured` / `threshold` / `evidence`. Self-reports are not accepted.

## 1. Standard matrix

| # | Pillar | Standard | Gate | Core threshold |
|---|---|---|---|---|
| 1.1 | Unification | Progressive disclosure and index budget | P0 | description ≤ 60 chars; SKILL.md ≤ 150 lines and ≤ 18 KB; routing coverage 100% |
| 1.2 | Unification | Adjacent-skill boundaries, zero duplicate implementation | P0 | legacy paths / duplicate implementations = 0; 12-task routing = 100% |
| 1.3 | Unification | Link integrity and cross-document consistency | P0 | broken links = 0; doc-code drift = 0; structure/citation mismatch = 0 |
| 2.1 | Runnable locally | Interpreter self-adaptation and CLI/JSON contract | P0 | all scripts `python3 --help` = 100%; checker `--json` = 100% |
| 2.2 | Runnable locally | DOCX/CJK/PDF/CDXML tool accuracy | P0 | bilingual word count error ≤ ±1%; citation-fault interception 100%; false positives 0% |
| 2.3 | Runnable locally | Cross-domain detector generalisation | P0 | overall accuracy ≥ 95%; chem and ML recall each ≥ 95%; 6 chem subfields each ≥ 80% |
| 3.1 | Error interception | Physical-chemistry fault injection | P0 | total interception ≥ 95%; fatal red lines 100%; line-wrap robustness 100% |
| 3.2 | Error interception | Zero fabrication, DOI and trust-chain audit | P0 | fabricated items = 0; `DOI_MISMATCH` = 0; scope mismatch detected 100% |
| 3.3 | Error interception | Low false-positive rate on clean published prose | P0 | non-preference hard errors ≤ 5%; legal-boundary false positives 0% |
| 3.4 | Error interception | Rebuttal completeness, anti-sycophancy, red-team recall | P0 | comment coverage 100%; editor escalation to P1 100%; red-team recall ≥ 80% (fatal 100%) |
| 4.1 | Independent corpus | Dual-domain percentile corpus assets | P0 | abstracts ≥ 120 / intros ≥ 50 / results+methods ≥ 30; whitelisted research articles 100%; eval DOI overlap = 0 |
| 4.2 | Independent corpus | Percentile thresholds from a single source of truth | P0/P1 | four-section parsing + `--json` = 100%; hardcoded magic numbers = 0; chem 8 metrics pass ≥ 85%; ML 0 ERROR |
| 5.1 | Real benchmark | Real case library with SHA-256 held-out isolation | P0 | dev ≥ 8 + locked ≥ 8 (chem 65% / ML 35%); real provenance ≥ 60%; leakage = 0 |
| 5.2 | Real benchmark | Scientific-claim recall on reconstructed papers | P0/P1 | contradictions / forbidden inferences / unsourced hallucinations = 0; mean recall ≥ 85%, per paper ≥ 75% |
| 6.1 | Anti-self-scoring | Cross-family blind review on a 7-dimension scale | P0 | family intersection = ∅; de-identification leaks or truncation = 0; position consistency ≥ 80%; raw ≥ 80% and AC1 ≥ 0.60 and ρ ≥ 0.70 |
| 6.2 | Quality gain | Causal comparison against controls | P0 | vs bare model NetWin ≥ +0.50 and Δ ≥ +3.5/35; vs previous version ≥ +0.20 and Δ ≥ +1.5/35; ML Δ ≥ −0.5 and win+tie ≥ 66% |
| 6.3 | Journal fidelity | Anchoring against externally published text | P1 | `D_IQR ≤ 1.25`; `human_gap ≤ 3.0/35`; `parity_dim_ratio ≥ 3/7`; M7 ≥ 4.0 with no paper < 3.5 |
| 6.4 | Runtime closure | Load-on-demand compliance, zero cross-track reads, real execution | P0/P1 | self-report vs execution mismatch = 0; required reads ≥ 95%; cross-track reads = 0; checkers actually executed 100% |

## 2. Verdict

| Condition | verdict | exit code |
|---|---|---|
| All P0 pass and all P1 pass | `RELEASE_READY` | 0 |
| All P0 pass and exactly one P1 is `CONDITIONAL` | `CONDITIONAL_PASS` | 0 |
| Anything else | `REJECT` | 1 |

Aggregation lives in `harness/build_verdict.py`. It reads only `status / measured / threshold / evidence_path` from each `std_*.json` and has no hidden branches.
