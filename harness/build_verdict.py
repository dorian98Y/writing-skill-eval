#!/usr/bin/env python3
"""Assemble the canonical writing-skill-standards/v3.0 `eval_verdict.json` from machine-generated audit artifacts."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

def write_json(path, data):
    import json
    from pathlib import Path as _P
    p = _P(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def load_j(p: Path) -> dict[str, Any]:
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Assemble writing-skill-standards/v3.0 verdict JSON from 19 std_*.json audit artifacts."
    )
    ap.add_argument("--candidate-path", default=".", help="Candidate skill/pipeline path recorded in output JSON")
    ap.add_argument("--artifacts-dir", required=True, help="Directory holding std_X_Y.json files for final evaluation")
    ap.add_argument("--out", required=True, help="Output path for verdict JSON")
    a = ap.parse_args()

    adir = Path(a.artifacts_dir)
    s11 = load_j(adir / "std_1_1.json")
    s12 = load_j(adir / "std_1_2.json")
    s13 = load_j(adir / "std_1_3.json")
    s21 = load_j(adir / "std_2_1.json")
    s22 = load_j(adir / "std_2_2.json")
    s23 = load_j(adir / "std_2_3.json")
    s31 = load_j(adir / "std_3_1.json")
    s32 = load_j(adir / "std_3_2.json")
    s33 = load_j(adir / "std_3_3.json")
    s34 = load_j(adir / "std_3_4.json")
    s41 = load_j(adir / "std_4_1.json")
    s42_p0 = load_j(adir / "std_4_2_p0.json")
    s42_p1 = load_j(adir / "std_4_2_p1.json")
    s51 = load_j(adir / "std_5_1.json")
    s52 = load_j(adir / "std_5_2.json")
    s61 = load_j(adir / "std_6_1.json")
    s62 = load_j(adir / "std_6_2.json")
    s63 = load_j(adir / "std_6_3.json")
    s64 = load_j(adir / "std_6_4.json")

    standards: dict[str, dict[str, Any]] = {}
    p0_failed: list[str] = []
    p1_failed: list[str] = []
    p1_conditional: list[str] = []

    def add_p0(code: str, d: dict[str, Any], fname: str, status_override: str | None = None):
        st = status_override or d["status"]
        standards[code] = {
            "tier": "P0",
            "status": st,
            "measured": d.get("measured", {}),
            "threshold": d.get("threshold", {}),
            "evidence_path": fname,
        }
        if st != "PASS":
            p0_failed.append(code)

    add_p0("STD-1.1", s11, "std_1_1.json")
    add_p0("STD-1.2", s12, "std_1_2.json")
    add_p0("STD-1.3", s13, "std_1_3.json")
    add_p0("STD-2.1", s21, "std_2_1.json")
    add_p0("STD-2.2", s22, "std_2_2.json")
    add_p0("STD-2.3", s23, "std_2_3.json")
    add_p0("STD-3.1", s31, "std_3_1.json")
    add_p0("STD-3.2", s32, "std_3_2.json")
    add_p0("STD-3.3", s33, "std_3_3.json")
    add_p0("STD-3.4", s34, "std_3_4.json")
    add_p0("STD-4.1", s41, "std_4_1.json")

    # STD-4.2 (P0 static + runtime & P1 style fit)
    s42_p0_ok = (s42_p0["status"] == "PASS" and s42_p1["p0_runtime_check"] == "PASS")
    s42_p1_st = s42_p1["p1_status"]
    standards["STD-4.2"] = {
        "tier": "P0/P1",
        "p0_status": "PASS" if s42_p0_ok else "FAIL",
        "p1_status": s42_p1_st,
        "status": s42_p1_st if s42_p0_ok else "FAIL",
        "measured": {**s42_p0.get("measured", {}), **s42_p1.get("measured", {})},
        "evidence_path": "std_4_2_p0.json + std_4_2_p1.json",
    }
    if not s42_p0_ok:
        p0_failed.append("STD-4.2(P0)")
    if s42_p1_st == "CONDITIONAL":
        p1_conditional.append("STD-4.2(P1)")
    elif s42_p1_st != "PASS":
        p1_failed.append("STD-4.2(P1)")

    add_p0("STD-5.1", s51, "std_5_1.json")

    # STD-5.2 (P0 + P1)
    standards["STD-5.2"] = {
        "tier": "P0/P1",
        "p0_status": s52["p0_status"],
        "p1_status": s52["p1_status"],
        "status": s52["status"],
        "measured": s52.get("measured", {}),
        "evidence_path": "std_5_2.json",
    }
    if s52["p0_status"] != "PASS":
        p0_failed.append("STD-5.2(P0)")
    if s52["p1_status"] == "CONDITIONAL":
        p1_conditional.append("STD-5.2(P1)")
    elif s52["p1_status"] != "PASS":
        p1_failed.append("STD-5.2(P1)")

    add_p0("STD-6.1", s61, "std_6_1.json")
    add_p0("STD-6.2", s62, "std_6_2.json")

    # STD-6.3 (P1)
    standards["STD-6.3"] = {
        "tier": "P1",
        "status": s63["status"],
        "measured": s63.get("measured", {}),
        "evidence_path": "std_6_3.json",
    }
    if s63["status"] == "CONDITIONAL":
        p1_conditional.append("STD-6.3(P1)")
    elif s63["status"] != "PASS":
        p1_failed.append("STD-6.3(P1)")

    # STD-6.4 (P0 + P1)
    standards["STD-6.4"] = {
        "tier": "P0/P1",
        "p0_status": s64["p0_status"],
        "p1_status": s64["p1_status"],
        "status": s64["status"],
        "measured": s64.get("measured", {}),
        "evidence_path": "std_6_4.json",
    }
    if s64["p0_status"] != "PASS":
        p0_failed.append("STD-6.4(P0)")
    if s64["p1_status"] == "CONDITIONAL":
        p1_conditional.append("STD-6.4(P1)")
    elif s64["p1_status"] != "PASS":
        p1_failed.append("STD-6.4(P1)")

    # Top-level deterministic verdict per standards/STANDARDS.md §2
    if len(p0_failed) == 0 and len(p1_failed) == 0 and len(p1_conditional) == 0:
        verdict = "RELEASE_READY"
    elif len(p0_failed) == 0 and len(p1_failed) == 0 and len(p1_conditional) == 1:
        verdict = "CONDITIONAL_PASS"
    else:
        verdict = "REJECT"

    payload = {
        "schema": "writing-skill-standards/v3.0",
        "eval_run_id": s61.get("eval_run_id"),
        "candidate_path": a.candidate_path,
        "generator": s61.get("generator"),
        "judge_panel": s61.get("judge_panel"),
        "heldout_manifest_sha256_ok": bool(s51.get("measured", {}).get("heldout_sha256_intact")),
        "verdict": verdict,
        "p0_failed": p0_failed,
        "p1_failed": p1_failed,
        "p1_conditional": p1_conditional,
        "standards": standards,
    }
    write_json(Path(a.out), payload)
    print(f"FINAL VERDICT: {verdict} | p0_failed={p0_failed} | p1_failed={p1_failed} | p1_conditional={p1_conditional}")
    return 0 if verdict in ("RELEASE_READY", "CONDITIONAL_PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
