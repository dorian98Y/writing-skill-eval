#!/usr/bin/env python3
"""Reject a blind-review judge panel that is not actually cross-family.

Checks, per STD-6.1: every judge must resolve to a distinct canonical model
family, and no judge may be an alias of another judge's endpoint. A panel that
passes this check is *eligible*; it still has to meet the agreement thresholds.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Verify STD-6.1 judge panel cross-family eligibility (canonical family + endpoint host)."
    )
    ap.add_argument("judges_json", help="JSON file containing a judge array or {judge_panel|judges: [...]}")
    ap.add_argument("--out", default="", help="Optional output path for JSON check report")
    a = ap.parse_args()

    judges = json.loads(Path(a.judges_json).read_text(encoding="utf-8"))
    if isinstance(judges, dict):
        judges = judges.get("judge_panel") or judges.get("judges") or []

    problems = []
    families = {}
    endpoints = {}
    for j in judges:
        jid = j.get("judge_id") or j.get("id") or "?"
        fam = j.get("resolved_canonical_family") or j.get("canonical_family")
        ep = j.get("endpoint_host") or j.get("endpoint") or ""
        if not fam:
            problems.append(f"{jid}: missing resolved_canonical_family (cannot prove cross-family)")
            continue
        if j.get("alias_spoof_detected") is True:
            problems.append(f"{jid}: alias_spoof_detected=true")
        families.setdefault(fam, []).append(jid)
        if ep:
            endpoints.setdefault(ep, []).append(jid)

    for fam, ids in families.items():
        if len(ids) > 1:
            problems.append(f"family collision: {fam} claimed by {ids}")
    for ep, ids in endpoints.items():
        if len(ids) > 1:
            problems.append(f"endpoint shared by {ids} ({ep}) - same backend, not a distinct family")

    distinct = len(families)
    if distinct < 2:
        problems.append(f"insufficient distinct families: {distinct} < 2")
    res = {
        "status": "PASS" if not problems and distinct >= 2 else "FAIL",
        "judges": len(judges),
        "distinct_families": distinct,
        "families": families,
        "problems": problems,
    }
    if a.out:
        out_p = Path(a.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Family check: {res['status']} | judges={res['judges']} distinct_families={distinct}")
    for p in problems:
        print(f"  - {p}")
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
