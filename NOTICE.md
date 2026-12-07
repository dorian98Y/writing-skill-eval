# NOTICE

English | [中文](NOTICE.zh-CN.md)

`writing-skill-eval` is an independently built **acceptance harness**. It contains only the standards, the deterministic verdict gate, de-identification and leakage checks, and synthetic demo artifacts.

## Not included

- Prose, excerpts or paragraphs from any published paper (all `fixtures/` are synthetic or anonymized replays)
- Evaluation prompts, reference text, fact lists
- The private writing skill or its production corpus
- Third-party model outputs or blind-review caches

## Boundary

The **threshold definitions** of the 18 standards were consolidated from a private acceptance practice. The public edition keeps only the machine-checkable definitions and the aggregation implementation; no private data or data-inferring statistics are included.

## Dependencies

Python standard library only (`json`, `argparse`, `pathlib`, `re`). No network, no API key.

## Citation

If you reference this harness in a methods section, suggested wording:

> Accepted the writing pipeline against 18 machine-checkable standards and an endpoint-level cross-family blind-review protocol (empty family intersection, position swapping, Gwet's AC1 >= 0.60, Spearman rho >= 0.70); release was accepted only when every P0 standard passed.
