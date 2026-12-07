---
name: writing-skill-eval
description: "Use when validating a writing pipeline or its review scores."
---

# writing-skill-eval (thin entry point)

English | [中文](hermes-skill.zh-CN.md)

This file is an entry point, not the implementation. Repository: `writing-skill-eval`, default local path `~/projects/writing-skill-eval`.

## When to use

- Someone claims a new writing skill/LLM version is better than the old one and you must decide
- You are using an LLM as a peer reviewer and need to show it has no position bias or same-family self-scoring
- A writing pipeline is being released and needs an explicit pass/block criterion

## Three steps

```bash
cd ~/projects/writing-skill-eval
bash run_demo.sh                      # confirm the harness itself works: must print DEMO PASSED (6/6)
python3 harness/build_verdict.py --artifacts-dir <your std_*.json dir> --out verdict.json
```

The `std_*.json` files come from your own auditors. Minimal contract: `{"status","measured","threshold"}`.

## Verdict

```text
rc=0 + RELEASE_READY      all P0, all P1 pass          -> ship
rc=0 + CONDITIONAL_PASS   all P0, exactly one P1 CONDITIONAL -> ship with a note
rc=1 + REJECT             anything else                -> block
```

## Hard rules

1. Never accept self-reported numbers; only `measured` plus recomputable evidence.
2. Thresholds only go up. If you cannot explain a failure, write `BLOCKED` rather than a fake pass.
3. Blind-review judges must be truly cross-family (`check_family_collision.py`); one endpoint means one family.
4. Ties belong in the denominator. Reporting only mean scores dilutes a loss into "roughly equal".

## Boundary

No evaluation prompts, reference text, corpora or model outputs, and no multi-endpoint collection. To run a full blind review you supply the tasks and API access.
