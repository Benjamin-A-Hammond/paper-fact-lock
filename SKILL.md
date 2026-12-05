---
name: paper-fact-lock
description: >-
  Audit, verify, and lock strict correspondence between scientific manuscript
  prose/tables/figures, multi-layer raw experimental outputs and source code,
  and data-backed claims without infinite revision loops. Use when checking a
  paper for factual or numerical errors, cross-checking tables/figures against
  experimental results, verifying whether conclusions are supported by data, or
  sealing a manuscript before submission. Explicitly excludes prose-style
  polishing and external bibliography verification.
---

# Paper Fact-Lock: Zero-Loop Data & Claim Verification

## Overview

Eliminates every factual, numerical, formula-vs-code, and unsupported-claim discrepancy in a scientific manuscript **in one convergent pass**, preventing the four failure modes of ad-hoc LLM proofreading:
1. **Sampling blind spots** (missing inline numbers or stopping at shallow `summary.json` files while raw archives or code branches differ);
2. **Patch-induced math bugs** (hand-calculating new percentages, ranges, or inequalities during `.tex` edits without script verification);
3. **Cross-session ping-pong** (blind sessions repeatedly flipping grey-zone interpretations back and forth);
4. **Prosecutor threshold creep** (downgrading the bar to nitpick acceptable phrasing once hard errors are gone).

> **Strict Scope Boundary**: Do **not** check prose style ("code-engineering language") or external reference metadata in this workflow. Handle prose polishing (`nature-polishing` / `humanizer`) and bibliography verification (`nature-ref-verifier`) separately so stylistic edits never contaminate factual verification.

## Bundled Tools & Templates

- [scan_tex_numbers.py](./scripts/scan_tex_numbers.py): Deterministically extracts every `tabular` block and every prose/caption line containing numbers, ranges, or inequalities (`\le`, `\ge`, `\approx`, `--`) into a JSON checklist.
- [verify_claims_template.py](./scripts/verify_claims_template.py): Bidirectional (`Data <-> TeX`) assertion harness with `ROUND_HALF_UP` formatting (`rhu`), LaTeX table-body parser (`extract_table_body`), positive text anchors (`has_tex`), and regression guards (`forbid_tex`).
- [stop_hook_and_rules_template.md](./references/stop_hook_and_rules_template.md): Drop-in templates for `<paper_dir>/AGENTS.md` (`Locked Decisions`) and workspace `.agents/hooks.json` (`Stop` hook gate).

---

## Five-Step Convergence Protocol

### Step 1: Deterministic Inventory (Zero Sampling Misses)
Before reading experimental files, run [scan_tex_numbers.py](./scripts/scan_tex_numbers.py) on all manuscript `.tex` files (main text + supplementary):
```bash
python <skill_dir>/scripts/scan_tex_numbers.py --tex manuscript.tex supplementary.tex --output <scratch>/claim_inventory.json
```
Also inspect figure-generation scripts or embedded figure labels so every plotted bar, marker count, axis annotation, and legend label is included in the inventory. *(For very long manuscripts >25 pages on first audit, you may fan out section-by-section claim extraction via `run-workflow`, feeding the merged list into Step 2.)*

### Step 2: Four-Layer Ground-Truth Tracing
Verify every inventoried table and inline claim by tracing all the way down to raw truth—never assume a summary script is bug-free:
- **Layer 1 — Aggregated Summaries** (`summary.json`, `.csv` rollups): Verify main/supplementary table cells and headline ranges.
- **Layer 2 — Per-Run Detailed Receipts** (`runs/*.json`, hyperparameter/buffer grids, `step_seconds` vs solver-only timers): Verify intermediate grid rejections, ablation deltas, and runtime breakdowns (separating optimization steps from test-harness serialization/audits).
- **Layer 3 — Raw Instance & Trajectory Archives** (`.json.gz`, `.npz`, `.parquet` routes/demands): Recompute summary statistics vulnerable to boundary bugs (e.g., edge-case zero-length segments, `[a, b)` vs `[a, b]` discrete intervals, even-sample medians, overlapping spatial node markers).
- **Layer 4 — Frozen Source Code** (`*.py` constants, interpolation branches, sub-budgets, tie-breaking, tolerances): Verify mathematical formulas, parameter tables, cumulative vs stage wall-clock cutoffs, and exact boundary conditions (`<` vs `<=`).

### Step 3: Build/Run Bidirectional `<paper_dir>/verify_claims.py`
Copy [verify_claims_template.py](./scripts/verify_claims_template.py) to `<paper_dir>/verify_claims.py` (read-only on all project data) and encode every verified fact **bidirectionally**:
1. **Data-side check**: `audit.close(...)` / `audit.ok(...)` computing the exact quantity from Layers 1–4 (use `rhu(val, d)` for standard half-up rounding and check for double-rounding artifacts);
2. **TeX-side check**:
   - Parse every quantitative table directly from `.tex` via `extract_table_body(tex, label)` and compare cell-by-cell;
   - Anchor inline numbers/inequalities with `audit.has_tex(...)` so future `.tex` edits that alter a verified number immediately fail;
   - Lock out fixed errors with `audit.forbid_tex(...)`.
3. Vectorize array checks so full `verify_claims.py` runs in `< 15 s` (provide `--fast` if full trajectory replay exceeds `15 s`).

### Step 4: Strict Three-Bucket Triage & `Locked Decisions` Filter
Check whether `<paper_dir>/AGENTS.md` or `locked_decisions.md` already exists. Classify every candidate finding into three buckets before touching any `.tex` file:
- **Bucket A — Objective Hard Errors (Must Fix)**: Failed `verify_claims.py` assertions, double-rounding errors, reversed inequalities, code-vs-equation mismatches, figure-vs-table label conflicts, or causal claims contradicted by an explicit counterexample in the data.
- **Bucket B — Unresolved Grey-Zone Scope / Confounding (Calibrate Once & Lock)**: Claims where multiple mechanisms co-vary (e.g., baseline confounded with unbounded waiting, partial candidate coverage under time cutoffs, regulatory abstractions). Add precise scope qualifiers **once** (or ask the user if two framings are genuinely strategic), then record the chosen framing in `Locked Decisions`.
- **Bucket C — Already-Locked Grey Zones & Lateral Rewording (Strictly Skip)**: Any framing already covered in `Locked Decisions`, exact `.xx5` rounding convention choices already consistent with a table, or stylistic phrasing preferences. **Never re-open Bucket C.**

*(If the user asked for an audit report first, write only Bucket A and unresolved Bucket B items to the report and stop for confirmation before editing.)*

### Step 5: Zero-Mental-Math Patching & Guardrail Sealing
When applying fixes to `.tex` or figures:
1. **Zero Mental Math Rule**: Never type a newly calculated number, percentage, range, or inequality into `.tex` by hand. Compute it in Python first, add both its data assertion and `has_tex` anchor to `verify_claims.py`, and run `verify_claims.py`.
2. **Sync Text, Tables, Captions, and Figures Together**: If a label or value changes in prose, update any affected figure script and regenerate the figure in the same step.
3. **Compile & Seal**: Run `verify_claims.py` until it prints `VERIFY_CLAIMS PASS` (`exit code 0`), compile the LaTeX PDFs cleanly (`0` errors / undefined refs), and install/update the two guardrails from [stop_hook_and_rules_template.md](./references/stop_hook_and_rules_template.md):
   - Concise `<paper_dir>/AGENTS.md` recording the `verify_claims.py` command and `Locked Decisions`;
   - Optional workspace `.agents/hooks.json` `Stop` hook so future turns touching `.tex` automatically run `verify_claims.py` before stopping.
