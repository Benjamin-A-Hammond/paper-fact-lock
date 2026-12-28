#!/usr/bin/env python3
"""Deterministic TeX Quantitative Claim, Table & Directory Hygiene Scanner.

Extracts every tabular block and every non-comment prose/caption line containing
numbers, ranges, percentages, or mathematical inequalities from one or more .tex
files, outputting a structured JSON inventory so zero quantitative claims are
missed during fact verification. Optionally audits a submission folder (`--check-dir`)
to identify missing assets, unreferenced figure files, and non-submission artifacts.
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
INCLUDEGRAPHICS_RE = re.compile(r"\\includegraphics\s*(?:\[[^\]]*\])?\{([^}]+)\}")
BIB_RE = re.compile(r"\\(?:bibliography|addbibresource)\s*\{([^}]+)\}")
FIG_EXTS = (".pdf", ".png", ".eps", ".jpg", ".jpeg", ".svg", ".tif", ".tiff")
TEX_BUILD_EXTS = {
    ".tex", ".bib", ".bst", ".cls", ".sty", ".def", ".clo",
    ".aux", ".bbl", ".blg", ".log", ".out", ".toc", ".lof", ".lot",
    ".fls", ".fdb_latexmk", ".synctex.gz", ".pdf",
}


def strip_tex_comment(line: str) -> str:
    return re.sub(r"(?<!\\)%.*$", "", line)


def scan_tex_file(tex_path: Path) -> dict:
    lines = tex_path.read_text(encoding="utf-8", errors="replace").splitlines()
    tables: list[dict] = []
    inline_claims: list[dict] = []
    graphics: list[str] = []
    bibs: list[str] = []

    in_tabular = False
    cur_label = None
    cur_start = 0
    cur_rows = 0

    for lineno, raw in enumerate(lines, 1):
        stripped = strip_tex_comment(raw).strip()
        if not stripped:
            continue

        for gm in INCLUDEGRAPHICS_RE.findall(stripped):
            graphics.append(gm.strip())
        for bm in BIB_RE.findall(stripped):
            for item in bm.split(","):
                if item.strip():
                    bibs.append(item.strip())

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
        "referenced_graphics": graphics,
        "referenced_bibs": bibs,
        "tables": tables,
        "inline_claims": inline_claims,
    }


def audit_directory(check_dir: Path, tex_paths: list[Path], docs: list[dict]) -> dict:
    tex_names = {p.name for p in tex_paths if p.parent == check_dir}
    compiled_pdfs = {p.with_suffix(".pdf").name for p in tex_paths if p.parent == check_dir}

    ref_files: set[str] = set()
    missing_assets: list[str] = []

    for doc in docs:
        for g in doc["referenced_graphics"]:
            gp = check_dir / g
            if gp.suffix:
                if gp.is_file():
                    ref_files.add(str(gp.relative_to(check_dir)))
                else:
                    missing_assets.append(g)
            else:
                matched = [gp.with_suffix(ext) for ext in FIG_EXTS if gp.with_suffix(ext).is_file()]
                if matched:
                    ref_files.add(str(matched[0].relative_to(check_dir)))
                else:
                    missing_assets.append(g)
        for b in doc["referenced_bibs"]:
            bp = (check_dir / b) if Path(b).suffix else (check_dir / f"{b}.bib")
            if bp.is_file():
                ref_files.add(str(bp.relative_to(check_dir)))
            else:
                missing_assets.append(bp.name)

    unreferenced_figures: list[str] = []
    non_submission_entries: list[dict] = []

    for entry in sorted(check_dir.iterdir(), key=lambda x: x.name.lower()):
        if entry.is_dir():
            child_count = sum(1 for _ in entry.rglob("*"))
            non_submission_entries.append(
                {"name": entry.name, "kind": "directory", "children_count": child_count}
            )
            continue

        rel = entry.name
        ext = entry.suffix.lower()
        if rel in tex_names or rel in compiled_pdfs or rel in ref_files:
            continue
        if ext in FIG_EXTS and ext != ".pdf":
            unreferenced_figures.append(rel)
        elif ext == ".pdf" and rel not in compiled_pdfs:
            unreferenced_figures.append(rel)
        elif ext not in TEX_BUILD_EXTS:
            non_submission_entries.append(
                {"name": rel, "kind": "file", "size_bytes": entry.stat().st_size}
            )

    return {
        "directory": str(check_dir),
        "referenced_assets": sorted(ref_files),
        "missing_referenced_assets": sorted(set(missing_assets)),
        "unreferenced_figure_files": sorted(unreferenced_figures),
        "non_submission_entries": non_submission_entries,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan .tex files for all tables, quantitative claims, and package hygiene.")
    parser.add_argument("--tex", nargs="+", type=Path, required=True, help="Paths to .tex files.")
    parser.add_argument("--output", type=Path, required=True, help="Output JSON inventory path.")
    parser.add_argument("--check-dir", type=Path, default=None, help="Optional submission directory to audit for unused figures and internal files.")
    args = parser.parse_args()

    tex_resolved = [p.resolve() for p in args.tex]
    results = [scan_tex_file(p) for p in tex_resolved]
    summary: dict = {
        "files_scanned": len(results),
        "total_tables": sum(r["table_count"] for r in results),
        "total_inline_claim_lines": sum(r["inline_claim_lines"] for r in results),
        "documents": results,
    }
    if args.check_dir is not None:
        hygiene = audit_directory(args.check_dir.resolve(), tex_resolved, results)
        summary["directory_hygiene"] = hygiene

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    msg = (
        f"Scan complete: {summary['total_tables']} tables and "
        f"{summary['total_inline_claim_lines']} quantitative lines written to {args.output}"
    )
    if args.check_dir is not None:
        h = summary["directory_hygiene"]
        msg += (
            f" | Hygiene: {len(h['missing_referenced_assets'])} missing, "
            f"{len(h['unreferenced_figure_files'])} unreferenced figures, "
            f"{len(h['non_submission_entries'])} non-submission files/dirs"
        )
    print(msg)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
