#!/usr/bin/env python3
"""Deterministic TeX Quantitative Claim & Table Scanner.

Extracts every tabular block and every non-comment prose/caption line containing
numbers, ranges, percentages, or mathematical inequalities from one or more .tex
files, outputting a structured JSON inventory so zero quantitative claims are
missed during fact verification.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

CITE_REF_RE = re.compile(r"\\(?:cite|ref|eqref|label|includegraphics)\s*(?:\[[^\]]*\])?\{[^}]*\}")
NUM_OR_INEQ_RE = re.compile(
    r"(?:\b\d+(?:[.,]\d+)*\b|\\le\b|\\ge\b|\\approx\b|\\lesssim\b|\\gtrsim\b|--)"
)


def scan_tex_file(tex_path: Path) -> dict:
    lines = tex_path.read_text(encoding="utf-8", errors="replace").splitlines()
    tables: list[dict] = []
    inline_claims: list[dict] = []

    in_tabular = False
    cur_label = None
    cur_start = 0
    cur_rows = 0

    for lineno, raw in enumerate(lines, 1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("%"):
            continue

        lbl_m = re.search(r"\\label\{(tab:[^}]+)\}", stripped)
        if lbl_m:
            cur_label = lbl_m.group(1)

        if "\\begin{tabular" in stripped:
            in_tabular = True
            cur_start = lineno
            cur_rows = 0
            continue
        if "\\end{tabular" in stripped:
            tables.append(
                {
                    "label": cur_label or f"unlabeled_L{cur_start}",
                    "start_line": cur_start,
                    "end_line": lineno,
                    "body_lines": cur_rows,
                }
            )
            in_tabular = False
            cur_label = None
            continue

        if in_tabular:
            if not stripped.startswith(("\\toprule", "\\midrule", "\\bottomrule", "\\cmidrule")):
                cur_rows += 1
            continue

        # Skip pure preamble / structural layout commands
        if stripped.startswith(("\\documentclass", "\\usepackage", "\\setlength", "\\renewcommand")):
            continue

        cleaned = CITE_REF_RE.sub("", stripped)
        cleaned = re.sub(r"width=[0-9.]+\\(?:textwidth|columnwidth)", "", cleaned)
        matches = NUM_OR_INEQ_RE.findall(cleaned)
        if matches:
            inline_claims.append(
                {
                    "line": lineno,
                    "tokens": matches,
                    "excerpt": stripped[:240],
                }
            )

    return {
        "file": str(tex_path),
        "total_lines": len(lines),
        "table_count": len(tables),
        "inline_claim_lines": len(inline_claims),
        "tables": tables,
        "inline_claims": inline_claims,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan .tex files for all tables and quantitative claims.")
    parser.add_argument("--tex", nargs="+", type=Path, required=True, help="Paths to .tex files.")
    parser.add_argument("--output", type=Path, required=True, help="Output JSON inventory path.")
    args = parser.parse_args()

    results = [scan_tex_file(p.resolve()) for p in args.tex]
    summary = {
        "files_scanned": len(results),
        "total_tables": sum(r["table_count"] for r in results),
        "total_inline_claim_lines": sum(r["inline_claim_lines"] for r in results),
        "documents": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Scan complete: {summary['total_tables']} tables and "
        f"{summary['total_inline_claim_lines']} quantitative lines written to {args.output}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
