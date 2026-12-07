#!/usr/bin/env python3
"""Independent STD-5.1 Leakage Detector: verify candidate skill contains ZERO Held-Out identifiers."""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

def write_json(path, data):
    import json
    from pathlib import Path as _P
    p = _P(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# Held-Out unique identifiers (DOIs, compounds, dataset names, exact benchmark signatures)
HELDOUT_SIGNATURES = [
    # H_C1 (10.1021/jacsau.5c00830)
    (r"10\.1021/jacsau\.5c00830", "H_C1 DOI"),
    (r"\bL·1g\b|\bL·1k\b|\bL·1j\b|\bepi-1g\b", "H_C1 chiral cation code"),
    (r"benzhydrylamide", "H_C1 substrate"),
    # H_C2 (10.1039/d4ee01841a)
    (r"10\.1039/d4ee01841a", "H_C2 DOI"),
    (r"\[N4444\]\[TFSI\]|tetrabutylammonium\s+bistriflimide", "H_C2 additive"),
    (r"HIM-SIMS", "H_C2 unique characterization"),
    # H_C3 (10.1039/d5ee01250c)
    (r"10\.1039/d5ee01250c", "H_C3 DOI"),
    (r"\bLiPO2F2\b|\bHPO2F2\b", "H_C3 fluorophosphate salt"),
    (r"\bHYSCORE\b|soulbrain\s+MI\s+PuriEL", "H_C3 EPR/electrolyte signature"),
    # H_C4 (CO2RR unseen rebuttal)
    (r"\bCu-Sn-SAA\b", "H_C4 catalyst code"),
    (r"109\.6%", "H_C4 exact FE sum"),
    # H_C5 (10.1039/d5sc03817k)
    (r"10\.1039/d5sc03817k", "H_C5 DOI"),
    (r"Ir\(mpiq\)2acac|\bB3PyMPM\b|\bDPPyA\b", "H_C5 OLED stack compounds"),
    # H_M1..H_M3 (unseen ML award papers)
    (r"Generative\s+Image\s+Dynamics", "H_M1 hidden paper title"),
    (r"\bScaleAR\b|Visual\s+Autoregressive\s+Modeling", "H_M2 hidden paper title"),
    (r"PRISM\s+Alignment\s+Dataset", "H_M3 hidden paper title"),
]


def scan_skill_leakage(skill_dir: Path) -> list[dict[str, Any]]:
    hits = []
    exts = {".md", ".py", ".tex", ".json", ".jsonl", ".txt", ".html"}
    for p in sorted(skill_dir.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts or p.suffix not in exts:
            continue
        rel = str(p.relative_to(skill_dir))
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for pat, desc in HELDOUT_SIGNATURES:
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
    ap.add_argument("--out", default="", help="Optional output path for JSON leakage report")
    a = ap.parse_args()
    hits = scan_skill_leakage(Path(a.skill_dir))
    res = {"skill_leakage_hits": len(hits), "hits": hits, "status": "PASS" if len(hits) == 0 else "FAIL"}
    if a.out:
        write_json(Path(a.out), res)
    print(f"Leakage check: {res['status']} (hits={len(hits)})")
    return 0 if len(hits) == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
