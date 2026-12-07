#!/usr/bin/env python3
"""STD-5.1 leakage detector: verify a candidate skill contains ZERO held-out identifiers.

Signature lists are NOT shipped with real values. Point `--signatures` at your own
JSON (see fixtures/heldout_signatures.example.json for the shape) so that publishing
this harness cannot reveal your held-out set.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


def write_json(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


DEFAULT_SIGNATURES = Path(__file__).resolve().parent.parent / "fixtures" / "heldout_signatures.example.json"


def load_signatures(path: Path | None) -> list[tuple[str, str]]:
    if path is None or not Path(path).is_file():
        return []
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    return [(r["pattern"], r.get("label", "signature")) for r in rows]


def scan_skill_leakage(skill_dir: Path, signatures: list[tuple[str, str]]) -> list[dict[str, Any]]:
    hits = []
    exts = {".md", ".py", ".tex", ".json", ".jsonl", ".txt", ".html"}
    for p in sorted(skill_dir.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p.suffix not in exts:
            continue
        rel = str(p.relative_to(skill_dir))
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for pat, desc in signatures:
            m = re.search(pat, txt, re.I)
            if m:
                ln = txt.count("\n", 0, m.start()) + 1
                hits.append({"file": rel, "line": ln, "signature": desc, "match": m.group(0)})
    return hits


def main() -> int:
    ap = argparse.ArgumentParser(
        description="STD-5.1 leakage detector: scan a candidate skill directory for held-out identifiers."
    )
    ap.add_argument("skill_dir", help="Candidate skill directory to scan recursively")
    ap.add_argument("--signatures", default=str(DEFAULT_SIGNATURES),
                    help="JSON list of {pattern,label}; defaults to the bundled synthetic example")
    ap.add_argument("--out", default="", help="Optional output path for JSON leakage report")
    a = ap.parse_args()

    sigs = load_signatures(Path(a.signatures) if a.signatures else None)
    if not sigs:
        print(f"WARNING: no signatures loaded from {a.signatures}", file=sys.stderr)
        print("Leakage check: SKIPPED (0 signatures configured)")
        return 2

    hits = scan_skill_leakage(Path(a.skill_dir), sigs)
    res = {"skill_leakage_hits": len(hits), "signatures_used": len(sigs),
           "hits": hits, "status": "PASS" if len(hits) == 0 else "FAIL"}
    if a.out:
        write_json(Path(a.out), res)
    print(f"Leakage check: {res['status']} (hits={len(hits)}, signatures={len(sigs)})")
    return 0 if len(hits) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
