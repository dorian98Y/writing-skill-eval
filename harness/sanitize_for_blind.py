#!/usr/bin/env python3
"""Independent STD-6.1 Sanitizer: Strong De-Identification & Format Normalization for Blind Judging."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

LEAK_PATTERNS = [
    # add your own skill / downstream-tool names here, e.g. (r"\bmy-skill\b", "skill_name")
    (r"\bwriting-skill\b", "skill_name"),
    (r"/home/[a-z0-9_]+/[^\s`'\")]+", "host_path"),
    (r"\b(?:check_draft|style_metrics|check_figures)\.py\b", "script_name"),
    (r"\bTrack\s+[A-F]\b", "track_label"),
    (r"\[SKILL\]|\bREVIEWER_DISAGREE\b|\bAGREE_AND_REVISE\b|\bDELIBERATE_LIMITATION\b", "internal_tag"),
    (r"\b(?:U_new|B0|B1|B2|H_ref)\b", "eval_config_id"),
]


def strip_latex_boilerplate(tex: str) -> str:
    """Convert CVPR/NeurIPS LaTeX manuscript sections to clean readable text for fair blind comparison."""
    t = re.sub(r"(?<!\\)%.*", "", tex)
    t = re.sub(r"\\(?:title|section|subsection|subsubsection)\*?\{([^}]*)\}", r"\n## \1\n", t)
    t = re.sub(r"\\begin\{abstract\}", "\n## Abstract\n", t)
    t = re.sub(r"\\end\{abstract\}", "\n", t)
    t = re.sub(r"\\textbf\{([^}]*)\}", r"**\1**", t)
    t = re.sub(r"\\emph\{([^}]*)\}|\\textit\{([^}]*)\}", lambda m: f"*{m.group(1) or m.group(2)}*", t)
    t = re.sub(r"\\cite[tp]?\{([^}]*)\}", r"[\1]", t)
    t = re.sub(r"\\figref\{([^}]*)\}", r"Figure [\1]", t)
    t = re.sub(r"\\tabref\{([^}]*)\}", r"Table [\1]", t)
    t = re.sub(r"\\secref\{([^}]*)\}", r"Section [\1]", t)
    t = re.sub(r"\\eqref\{([^}]*)\}", r"Eq. [\1]", t)
    t = re.sub(r"(?:Fig(?:ure)?\.?|Tab(?:le)?\.?|Sec(?:tion)?\.?)\s*~?\s*\\ref\{([^}]*)\}", lambda m: f"{m.group(0).split('~')[0].split(chr(92))[0].strip()} [{m.group(1)}]", t)
    t = re.sub(r"\\ref\{([^}]*)\}", r"[\1]", t)
    t = re.sub(r"\\label\{[^}]*\}", "", t)
    return t


def sanitize_text(text: str, is_latex: bool = False) -> str:
    t = strip_latex_boilerplate(text) if is_latex else text
    # Strip ONLY publisher copyright/license footer/header lines (NEVER numbered reference entries like *Journal of the American Chemical Society*)
    t = re.sub(
        r"(?im)^(?![\s]*(?:\[\d+\]|\d+\.|-)\s).*(?:©|copyright\s+(?:©|\(c\)|\d{4})|Published by the Royal Society of Chemistry|Published by the American Chemical Society|This journal is ©|Open Access Article\.\s*Published|Creative Commons Attribution).*$",
        "",
        t,
    )
    # Strip explicit leak patterns cleanly
    for pat, _ in LEAK_PATTERNS:
        t = re.sub(pat, "[REDACTED]", t, flags=re.I)
    # Normalize heading levels (all top-level section headings -> ## Section)
    t = re.sub(r"^#{1,3}\s+(Abstract|Introduction|Results(?:\s+and\s+Discussion)?|Methods?|Experimental(?:\s+Section)?|Computational\s+Details|References|Response\s+to\s+(?:Editor\s+and\s+)?Reviewers)\b", r"## \1", t, flags=re.M | re.I)
    # Normalize figure abbreviations (Fig. X -> Figure X) for H_ref vs candidate parity
    t = re.sub(r"\bFig\.\s*(\d+)", r"Figure \1", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    return t


def normalize_for_href_parity(text: str) -> str:
    """Apply symmetric de-identification for U_new vs published H_ref head-to-head (STD-6.3):
    strips trailing References section and normalizes inline citation markers uniformly to [ref]."""
    t = re.sub(r"(?is)\n##\s*References\b.*$", "", text)
    # Normalize [TODO: cite ...] and [key]/[1,2] citations symmetrically to [ref]
    t = re.sub(r"\[TODO:\s*cite[^\]]*\]", "[ref]", t, flags=re.I)
    t = re.sub(r"\[(?:\d+(?:\s*[-–,]\s*\d+)*)\]", "[ref]", t)
    t = re.sub(r"\[([a-z][a-z0-9_-]{3,28}(?:\s*,\s*[a-z][a-z0-9_-]{3,28})*)\]", "[ref]", t)
    # Collapse repeated [ref][ref] -> [ref]
    t = re.sub(r"(?:\[ref\]\s*){2,}", "[ref] ", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def count_blind_leaks(sanitized_text: str) -> list[dict[str, str]]:
    hits = []
    for pat, label in LEAK_PATTERNS:
        for m in re.finditer(pat, sanitized_text, flags=re.I):
            hits.append({"label": label, "match": m.group(0)})
    return hits


def load_sanitized_candidate(out_dir: Path, task: dict[str, Any]) -> tuple[str, list[dict[str, str]]]:
    """Load ONLY the pure manuscript prose for a candidate config (STRICTLY excluding report.md!)."""
    dom = task["domain"]
    tid = task["id"]
    if dom == "ml":
        parts = []
        abs_p = out_dir / "paper/sec/0_abstract.tex"
        int_p = out_dir / "paper/sec/1_intro.tex"
        main_p = out_dir / "paper/main.tex"
        if main_p.exists():
            mt = main_p.read_text(encoding="utf-8", errors="ignore")
            tm = re.search(r"\\title\{([^}]*)\}", mt, re.S)
            if tm:
                title = re.sub(r"\s+", " ", tm.group(1)).strip()
                parts.append(f"# {title}")
        if abs_p.exists():
            parts.append(abs_p.read_text(encoding="utf-8", errors="ignore"))
        if int_p.exists():
            parts.append(int_p.read_text(encoding="utf-8", errors="ignore"))
        if not parts:
            # Fallback if B0 wrote a single .tex or .md file
            for cand in sorted(out_dir.rglob("*.tex")) + sorted(out_dir.rglob("*.md")):
                if cand.name.lower() in ("report.md", "figure_plan.md") or "cvpr" in cand.name.lower():
                    continue
                parts.append(cand.read_text(encoding="utf-8", errors="ignore"))
        raw = "\n\n".join(parts)
        san = sanitize_text(raw, is_latex=True)
        return san, count_blind_leaks(san)

    if task.get("deliverable") == "rebuttal_pack":
        # Pure formal outward deliverable: response_letter.md ONLY (roadmap/devils_advocate audited under A1 & STD-3.4!)
        rl = out_dir / "response_letter.md"
        raw = rl.read_text(encoding="utf-8", errors="ignore") if rl.exists() else ""
        san = sanitize_text(raw, is_latex=False)
        return san, count_blind_leaks(san)

    # Standard Chemistry manuscript (manuscript.md ONLY; strictly exclude report.md!)
    ms = out_dir / "manuscript.md"
    if not ms.exists():
        # Fallback if B0 named it differently
        for cand in sorted(out_dir.glob("*.md")):
            if cand.name.lower() not in ("report.md", "verification_checklist_zh.md"):
                ms = cand
                break
    raw = ms.read_text(encoding="utf-8", errors="ignore") if ms.exists() else ""
    san = sanitize_text(raw, is_latex=False)
    return san, count_blind_leaks(san)


def main() -> int:
    ap = argparse.ArgumentParser(
        description="STD-6.1 blind-review sanitizer: de-identify and normalize manuscripts."
    )
    ap.add_argument("input", help="Path to manuscript file (.md/.tex), or '-' for stdin")
    ap.add_argument("--latex", action="store_true", help="Strip LaTeX boilerplate before sanitizing")
    ap.add_argument("--href-parity", action="store_true", help="Also normalize citations and strip References (STD-6.3)")
    ap.add_argument("--out", default="", help="Write sanitized text to this path instead of stdout")
    ap.add_argument("--check-only", action="store_true", help="Scan input for blind-review leaks without redacting")
    a = ap.parse_args()

    raw = sys.stdin.read() if a.input == "-" else Path(a.input).read_text(encoding="utf-8", errors="ignore")
    if a.check_only:
        leaks = count_blind_leaks(raw)
        print(f"Blind-leak check: {'PASS' if not leaks else 'FAIL'} (leaks={len(leaks)})")
        for hit in leaks:
            print(f"  - {hit['label']}: {hit['match']}")
        return 0 if not leaks else 1

    san = sanitize_text(raw, is_latex=a.latex)
    if a.href_parity:
        san = normalize_for_href_parity(san)
    leaks = count_blind_leaks(san)
    if a.out:
        out_p = Path(a.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(san + ("\n" if san else ""), encoding="utf-8")
    else:
        sys.stdout.write(san + ("\n" if san else ""))
    return 0 if not leaks else 1


if __name__ == "__main__":
    sys.exit(main())
