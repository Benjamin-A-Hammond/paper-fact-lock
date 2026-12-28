#!/usr/bin/env python3
"""Template for Per-Paper Bidirectional Claim Verification (`verify_claims.py`).

Copy this template into `<paper_dir>/verify_claims.py` and populate `verify_all()`
with project-specific Layer 1-4 data checks paired with `has_tex()` / `extract_table_body()`
anchors so BOTH raw experimental truth AND `.tex` literal text are locked simultaneously.
"""

from __future__ import annotations

import argparse
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re
import time

HERE = Path(__file__).resolve().parent
MANUSCRIPT = HERE / "manuscript.tex"


def rhu(val: float, ndigits: int = 2) -> str:
    """Standard arithmetic round-half-up formatting (avoids IEEE banker's rounding false alarms)."""
    q = Decimal("1") if ndigits == 0 else Decimal("1." + "0" * ndigits)
    return str(Decimal(f"{val:.12f}").quantize(q, rounding=ROUND_HALF_UP))


class ClaimAudit:
    def __init__(self) -> None:
        self.passed = 0
        self.failures: list[str] = []

    def ok(self, cond: bool, cid: str, detail: str) -> None:
        if cond:
            self.passed += 1
        else:
            self.failures.append(f"[FAIL] {cid}: {detail}")

    def close(self, cid: str, actual: float, expected: float, tol: float = 1e-6) -> None:
        self.ok(
            abs(actual - expected) <= tol,
            cid,
            f"actual={actual:.6g} != expected={expected:.6g} (tol={tol})",
        )

    def has_tex(self, cid: str, text: str, doc: str, snippet: str, regex: bool = False) -> None:
        """Bidirectional lock: assert that the verified number/phrase actually appears in TeX."""
        found = bool(re.search(snippet, text)) if regex else (snippet in text)
        self.ok(found, cid, f"missing expected TeX anchor in {doc}: {snippet!r}")

    def forbid_tex(self, cid: str, text: str, doc: str, pattern: str, regex: bool = False) -> None:
        """Regression lock: prevent previously fixed wrong numbers/claims from re-entering TeX."""
        found = bool(re.search(pattern, text)) if regex else (pattern in text)
        self.ok(not found, cid, f"forbidden regression pattern present in {doc}: {pattern!r}")

    def verify_present_numbers(
        self, cid: str, text: str, doc: str, valid_tokens: set[str]
    ) -> None:
        """Prose-decoupled numerical lock: verify every number/range actually present in `text`
        against dynamically computed Layer 1-4 `valid_tokens` (no hardcoded prose phrases)."""
        tokens = re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?(?:--\d+(?:,\d{3})*(?:\.\d+)?)?", text)
        unknown = [t for t in tokens if t not in valid_tokens]
        self.ok(
            not unknown,
            cid,
            f"unverified numerical token(s) in {doc}: {unknown} (valid={sorted(valid_tokens)})",
        )


def extract_table_body(tex: str, label: str) -> list[list[str]]:
    """Parse booktabs table body rows between \\midrule and \\bottomrule for `\\label{label}`."""
    lbl_pos = tex.find(f"\\label{{{label}}}")
    if lbl_pos < 0:
        raise ValueError(f"Missing table label {label}")
    tab_start = tex.find("\\begin{tabular", lbl_pos)
    tab_end = tex.find("\\end{tabular", tab_start)
    block = tex[tab_start:tab_end]
    mid = block.find("\\midrule")
    bot = block.find("\\bottomrule")
    body = block[mid + len("\\midrule") : bot]
    rows: list[list[str]] = []
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(("\\cmidrule", "\\midrule")):
            continue
        if "\\\\" in line:
            line = line[: line.rfind("\\\\")].strip()
        cells = [c.strip() for c in line.split("&")]
        if any(cells):
            rows.append(cells)
    return rows


def verify_all(fast: bool = False) -> ClaimAudit:
    audit = ClaimAudit()
    m_tex = MANUSCRIPT.read_text(encoding="utf-8")

    # TODO: Add Layer 1-4 assertions (summary JSON -> per-run JSON -> raw archives -> code constants)
    # Derive expected numerical tokens dynamically from raw data (never hardcode prose phrases):
    #   sav_range = f"{rhu(raw_min_sav, 2)}--{rhu(raw_max_sav, 2)}"
    #   audit.verify_present_numbers("ABSTRACT-NUMS", abstract, "manuscript.tex", {sav_range, ...})
    audit.ok(len(m_tex) > 0, "INIT-01", "empty manuscript.tex")
    return audit


def main() -> int:
    parser = argparse.ArgumentParser(description="Bidirectional manuscript claim verification.")
    parser.add_argument("--fast", action="store_true", help="Skip heavy raw-archive replay if applicable.")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional JSON report path.")
    args = parser.parse_args()

    t0 = time.monotonic()
    audit = verify_all(fast=args.fast)
    elapsed = time.monotonic() - t0

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps(
                {
                    "status": "PASS" if not audit.failures else "FAIL",
                    "passed_assertions": audit.passed,
                    "failed_assertions": len(audit.failures),
                    "elapsed_seconds": round(elapsed, 3),
                    "failures": audit.failures,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    if audit.failures:
        print(f"VERIFY_CLAIMS FAIL: {len(audit.failures)} failed, {audit.passed} passed ({elapsed:.2f}s)")
        for f in audit.failures:
            print(" ", f)
        return 1

    print(f"VERIFY_CLAIMS PASS: {audit.passed} assertions verified, 0 discrepancies ({elapsed:.2f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
