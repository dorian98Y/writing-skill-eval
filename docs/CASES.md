# What it has actually caught: four cases

English | [中文](CASES.zh-CN.md)

These four cases come from one acceptance run on a scientific-writing pipeline. The numbers are real audit results with identifiers removed. Cases 1 to 3 reproduce directly from this repository; case 4's rule is exercised by `bash run_demo.sh` with a minimal negative example.

Each case follows the same order: what happened, why the wrong conclusion looked right, how the harness split the problem, what was changed afterwards, and the rule that stayed.
These four cases are not isolated mistakes but four breakpoints on one chain: reading a single metric (case 1), attributing disagreement between metrics (case 2), substituting objective scores for subjective ones (case 3), and the independence of the panel itself (case 4). Miss any one and the conclusion downstream does not hold.


---

## Case 1: one metric passed, three of four failed

### The situation

A cross-family blind review finished with 22 manuscript matchups and 30 score records. Among the agreement metrics, Gwet's AC1 came in at 0.6081 against a 0.60 threshold, just over the line. The working conclusion became "the raters agree internally, so we can act on this round", and the win/loss result was about to go into the release notes.

### Why it looked right

AC1 is designed for the case where scores cluster heavily and Cohen's kappa misbehaves, so on a narrow scale with many ties it is the more robust statistic. Passing it does mean the scores are not random noise. But AC1 answers "how far above chance", not "do the two raters pick the same winner".

The same round reported raw agreement 0.6818 against 0.80, Spearman rho 0.3407 against 0.70, and minimum position consistency 0.4545 against 0.80. Two raters whose ranking correlation is 0.34 are barely ranking the same way at all.

### How the harness split it

STD-6.1 defines agreement as a conjunction: raw agreement, AC1, rank correlation and position consistency must all clear their thresholds, and any miss is a FAIL. The reason is that the four metrics fail in different ways. AC1 passing while rho collapses usually means both raters gravitate to the middle of the scale and then disagree sharply on the manuscripts that actually differ. That polite agreement is common in subjective review and is exactly what a single metric cannot see.

**Synthetic example (polite agreement).** The blind review uses a 7-dimension, 35-point scale, and both versions usually land mid-scale. Take three pairs: rater A gives 25, 26, 25 and rater B gives 26, 25, 26. Their scores sit in a narrow band, so Gwet's AC1, which measures agreement beyond chance, still clears `0.60`; yet on which version is better they disagree on all three. The real round had `gwet_ac1` `0.6081` with `spearman_rho` at `0.3407`, which is this exact pattern.

### What was done

The verdict changed from "consistent, shippable" to FAIL, and "reading AC1 alone" became a documented anti-pattern. The release notes carried no win/loss claim from that round, because a win/loss claim on a 0.34-rank panel is not meaningful.

### The rule that stayed

**Agreement is a conjunction, not a weighted average.** No single statistic passing constitutes a pass, and a report that omits one of the four is treated as untested.

### What it means in practice

- **How it reaches you**: you have several raters or several metrics, exactly one clears its threshold, and the round gets treated as consensus. It happens most when scores cluster in the middle.
- **The cost of getting it wrong**: a panel where nobody wants to give a low score reads as agreement, and you publish or reject on it. The conclusion will not replicate.
- **Check you can run now**: report all four numbers together (raw agreement, AC1, rank correlation, position consistency). If one is missing, the round cannot support a decision.

### Reproduce

```bash
python3 harness/build_verdict.py --artifacts-dir fixtures/case_replay_round9 --out /tmp/verdict_replay.json; echo "rc=$?"
python3 -c "import json; d=json.load(open('/tmp/verdict_replay.json'))['standards']['STD-6.1']; print(d['status'], {k:d['measured'][k] for k in ('raw_agreement','gwet_ac1','spearman_rho','min_pos_consistency')})"
```

Expected `rc=1`:

```text
FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)']
rc=1
FAIL {'raw_agreement': 0.6818, 'gwet_ac1': 0.6081, 'spearman_rho': 0.3407, 'min_pos_consistency': 0.4545}
```

---

## Case 2: "the raters are position-biased" was the wrong diagnosis

### The situation

In the same data there were 44 position inconsistencies: the same pair of manuscripts, presented A-then-B versus B-then-A, produced different winners. The first explanation offered was rater position bias, meaning they favour whichever version appears first, and the corresponding fix was to randomise presentation order or average two one-directional passes.

### Why it looked right

Position inconsistency is the textbook definition of position bias. Forty-four is also not a small number: it covers 43 percent of the 103 effective flip records. The fix is cheap, and it does reduce the count, so the problem would look solved.

### How the harness split it

The harness separates two quantities that the raw count lumps together: true opposite-winner flips, where the same pair produces opposite winners when presented A-then-B versus B-then-A, and WIN↔TIE boundary flips, where one pass says win and the other says tie. Split that way, opposite flips came to 1 in 103, or 0.97 percent.

The remaining 43 are all WIN↔TIE, concentrated on the 1.5-point boundary. The raters were not favouring a slot; they were unstable about whether a half-point gap counts as a difference, and the same pair kept jumping across the line.

**Synthetic example.** On the 35-point scale, the two drafts differ by roughly `1.5` points, and a missing solvent ratio in the methods paragraph accounts for about `0.5` of that. Order alone shifts the measured gap by a couple of tenths: with A first it reads `1.6` and A wins, with B first it reads `1.4` and the pair ties. The rater is not favouring a slot: the `1.5`-point win/tie line has no written rule for what counts as a real difference.

### What was done

The fix moved from presentation order to score resolution: define what 1.5 means, require a checkable reason at the boundary, and report boundary flips separately from real preference. Candidate order was left alone because the data said it was not the cause.

### The rule that stayed

**Position bias and score resolution are two quantities and must be reported separately.** Reporting only the inconsistency count makes a granularity defect look like rater unfairness; reporting only opposite flips hides instability at the boundary.

### What it means in practice

- **How it reaches you**: the same pair changes verdict when you swap the order, so the first instinct is rater bias and the fix becomes randomising order or adding raters.
- **The cost of getting it wrong**: you fix the wrong layer. When order is not the cause, randomisation changes nothing except burning another review budget, and the resolution problem stays exactly where it was.
- **Check you can run now**: compute the opposite-flip share first. Below 5 percent, stop looking at order preference and look at tie handling and score granularity instead.

### Reproduce

```bash
python3 -c 'import json; m=json.load(open("fixtures/case_replay_round9/std_6_1.json"))["measured"]; assert m["opposite_winner_flips"]+m["win_tie_flips"]==m["position_inconsistent"]; print("opposite=%d/%d (%.2f%%), win_tie=%d, inconsistent=%d" % (m["opposite_winner_flips"], m["total_flips"], 100*m["opposite_winner_flips"]/m["total_flips"], m["win_tie_flips"], m["position_inconsistent"]))'; echo "rc=$?"
```

Expected `rc=0`: `opposite=1/103 (0.97%), win_tie=43, inconsistent=44`.

---

## Case 3: deterministic metrics won, blind review lost cleanly

### The situation

A new version of the writing pipeline produced manuscripts that scored clearly better on the check a script can verify: deterministic A1 mean 4.562 against 2.825 for the previous version. On that basis the team called the new version better across the board and prepared to make it the default.

### Why it looked right

The number is not subjective: it is computed item by item, and the gap is large, with A1 up 1.7 points. When the verifiable part improves, shipping feels obvious. The catch is that this check measures whether facts and formatting are right, not whether the manuscript reads like something that would survive review.

**Synthetic example (all green, lower score).** The old methods paragraph read "stirred at 80 °C for 2 h, cooled, yield 82%, characterization in Figure 2" and occasionally tripped a format check. To raise the script score, which moved A1 from `2.825` to `4.562`, the new version replaced it with "the product was synthesized under standard conditions and characterized; the reaction proceeded efficiently." Nothing trips the checker now, but reviewers deduct on M2 (no reproducible parameters) and M7 ("efficient" instead of measured data). The real blind review, `2W/7L/23T` with a worst task at `-3.000`, is this kind of regression.

### How the harness split it

STD-6.2 measures the blind review separately and gates on two quantities at once, net win rate and weighted delta, with ties kept in the denominator. The result was 2 wins, 7 losses, 23 ties, net win -0.1562 against a +0.20 threshold, weighted delta -0.356/35 against +1.5.

The 23 ties are the crux. Remove them from the denominator and the record reads 2 wins and 7 losses, but tie then counts as "did not lose", and the picture shifts from clearly worse to slightly worse. At 71.9 percent of 32 pairs, the ties say the new version did not collapse on a few bad manuscripts; it was systematically harder to judge as better.

Broken down, dimensions M2 and M7 were negative across the board. The three worst tasks were -3.000, -1.750 and -1.500, which localises the problem to specific sections instead of a vague claim about style.

### What was done

The default did not switch. The next round rewrote only those three tasks, focused on M2 (checkable description of methods and experiments) and M7 (claims matching evidence), rather than optimising deterministic metrics that were already near ceiling and would not move the blind review.

### The rule that stayed

**Deterministic metrics and subjective blind review cannot substitute for each other.** More correct facts do not make a better paper, and a higher blind score does not mean the hard errors are gone. Report both, and never let ties leave the denominator.

### What it means in practice

- **How it reaches you**: everything a script can measure (facts, formatting, citations) improves, so the new version becomes the default by default.
- **The cost of getting it wrong**: you ship something more correct and harder to read. The dashboard is green while readers and reviewers get a worse manuscript, and that regression appears in no automatic metric.
- **Check you can run now**: every "better" claim must report deterministic metrics and blind net-win / weighted delta together, with the tie policy stated. When they conflict, blind review decides whether to ship and deterministic metrics only act as red lines.

### Reproduce

```bash
python3 -c "import json; d=json.load(open('fixtures/case_replay_round9/std_6_2.json')); m=d['measured']; print(d['status'], f\"{m['win']}W/{m['loss']}L/{m['tie']}T\", f\"NetWin={m['netwin']:.4f}\", f\"delta={m['weighted_delta']:.3f}/{m['scale']}\", f\"A1={m['deterministic_companion_a1']['new']:.3f} vs {m['deterministic_companion_a1']['baseline']:.3f}\", [f'{v:.3f}' for v in m['per_task_worst'].values()])"
python3 harness/build_verdict.py --artifacts-dir fixtures/case_replay_round9 --out /tmp/verdict_replay.json; echo "rc=$?"
```

Expected `rc=1`:

```text
FAIL 2W/7L/23T NetWin=-0.1562 delta=-0.356/35 A1=4.562 vs 2.825 ['-3.000', '-1.750', '-1.500']
FINAL VERDICT: REJECT | p0_failed=['STD-6.1', 'STD-6.2'] | p1_failed=[] | p1_conditional=['STD-6.3(P1)']
rc=1
```

---

## Case 4: five "distinct families", two on the same backend

### The situation

To keep the blind review from collapsing back into same-model self-scoring, the panel was built across families: five judges, five different model families, each with a recorded model name, transport and endpoint. On paper that was the strongest configuration available.

### Why it looked right

Every judge had a different `resolved_canonical_family`, different model names, and the call log showed five different CLI or API names. If different names mean different families, the cross-family requirement was satisfied.

**Synthetic example (one backend, two names).** A team routes its reviews through one API gateway and registers `J1` as `family-alpha` and `J2` as `family-beta`; on paper the panel is cross-family. But both resolve to the same `endpoint_host` (`gateway.example` in `fixtures/judges_alias.json`), and `J2` trips `alias_spoof_detected=true`. That is one reviewer scoring under two names: agreement between them is guaranteed, not evidence.

### How the harness split it

The harness does not trust the reported family name. It checks two things together: `resolved_canonical_family` and `endpoint_host`. Names can be filled in; endpoints cannot lie. Two judges shared one `endpoint_host`, and one of them carried `alias_spoof_detected=true`, meaning one backend had been given two names.

The same check exposed a second problem: one judge completed only 15 of 22 matchups. Counted as "five complete families", that shortfall disappears into an average. The 103 effective flip records were in fact consistent with the shortfall (15 + 4 × 22 = 103).

### What was done

The panel was downgraded from five families to four complete plus one partial, with the shortfall recorded instead of averaged away. A genuinely independent family was added before the atomic 22-matchup batch requirement was considered met again. The release names the family that covered only 15 matchups, rather than letting the shortfall disappear into an average.

### The rule that stayed

**Cross-family is an endpoint fact, not a naming fact.** De-duplicate on `endpoint_host` and check `alias_spoof_detected`; record per-family completion counts; never let a missing family hide inside a mean.

### What it means in practice

- **How it reaches you**: you use several models to avoid self-scoring, but their calls all route through one gateway, proxy or aggregator.
- **The cost of getting it wrong**: every agreement number is void. One backend agreeing with itself is inevitable, not evidence, and calling it "multi-model validation" is false independence.
- **Check you can run now**: run `check_family_collision.py` on the judge config before spending anything. A shared endpoint or `alias_spoof_detected` voids the round; adding more same-family judges does not repair it.

### Reproduce

The repository demonstrates the rule with a two-judge minimal example:

```bash
python3 harness/check_family_collision.py fixtures/judges_alias.json; echo "rc=$?"
python3 harness/check_family_collision.py fixtures/judges_ok.json; echo "rc=$?"
```

Negative `rc=1`, positive `rc=0`:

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

The `measured` values above replay real audit numbers with identifiers removed. Manuscripts, prompts, corpora and model outputs are not in this repository. The replay validates the **gate logic**: given these numbers, does the harness reach the right pass or block. It does not reproduce the original scoring, and it does not claim these numbers stand on their own without the source corpus.

Paragraphs marked **Synthetic example** are written from scratch to show what a defect looks like on the page. They are not excerpts from any candidate manuscript, contain no real data, and their numbers are illustrative only.
