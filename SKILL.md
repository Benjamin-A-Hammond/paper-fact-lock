---
name: paper-fact-lock
description: >-
  Audit, verify, and lock strict correspondence between scientific manuscript
  prose/tables/figures, multi-layer raw experimental outputs and source code,
  and data-backed claims without infinite revision loops, followed by a bounded
  clean-room dual-model blind re-audit and miss-reflection loop. Use when
  checking a paper for factual or numerical errors, cross-checking
  tables/figures against experimental results, verifying whether conclusions are
  supported by data, or sealing a manuscript before submission. Explicitly
  excludes prose-style polishing and external bibliography verification.
---

# Paper Fact-Lock: Zero-Loop Data & Claim Verification

## Overview

Eliminates factual, numerical, formula-vs-code, and unsupported-claim discrepancies in a scientific manuscript through **deterministic bidirectional locking (Phase 1)** followed by **clean-room dual-model blind re-audit & root-cause reflection (Phase 2)**, preventing the four failure modes of ad-hoc LLM proofreading:
1. **Sampling & single-agent blind spots** (missing inline numbers, stopping at shallow `summary.json` files, or anchoring on one's own `verify_claims.py` assertions);
2. **Patch-induced math bugs** (hand-calculating new percentages, ranges, or inequalities during `.tex` edits without script verification);
3. **Cross-session ping-pong** (blind sessions repeatedly flipping grey-zone interpretations back and forth);
4. **Prosecutor threshold creep** (downgrading the bar to nitpick acceptable phrasing once hard errors are gone).

> **Strict Scope Boundary**: Do **not** check prose style ("code-engineering language") or external reference metadata in this workflow. Handle prose polishing (`nature-polishing` / `humanizer`) and bibliography verification (`nature-ref-verifier`) separately so stylistic edits never contaminate factual verification.

## Bundled Tools & Templates

- [scan_tex_numbers.py](./scripts/scan_tex_numbers.py): Deterministically extracts every `tabular` block and every prose/caption line containing numbers, ranges, or inequalities (`\le`, `\ge`, `\approx`, `--`) into a JSON checklist, and optionally audits `<paper_dir>` asset/package hygiene (`--check-dir`).
- [verify_claims_template.py](./scripts/verify_claims_template.py): Bidirectional (`Data <-> TeX`) assertion harness with `ROUND_HALF_UP` formatting (`rhu`), LaTeX table-body parser (`extract_table_body`), positive text anchors (`has_tex`), and regression guards (`forbid_tex`).
- [stop_hook_and_rules_template.md](./references/stop_hook_and_rules_template.md): Drop-in templates for `<paper_dir>/AGENTS.md` (`Locked Decisions`) and workspace `.agents/hooks.json` (`Stop` hook gate).
- [miss_reflections.md](./references/miss_reflections.md): Persistent root-cause ledger for Phase 1 false negatives uncovered during Phase 2 blind dual-model re-audits, paired with domain-agnostic skill patch proposals.

---

## Phase 1: Five-Step Fact-Lock Protocol

### Step 1: Deterministic Inventory (Zero Sampling Misses)
Before reading experimental files, run [scan_tex_numbers.py](./scripts/scan_tex_numbers.py) on all manuscript `.tex` files (main text + supplementary; pass `--check-dir .` on submission folders to inventory unreferenced figures and internal artifacts):
```bash
python <skill_dir>/scripts/scan_tex_numbers.py --tex manuscript.tex supplementary.tex --check-dir . --output <scratch>/claim_inventory.json
```
Also inspect figure-generation scripts or embedded figure labels so every plotted bar, marker count, axis annotation, and legend label is included in the inventory. *(For very long manuscripts >25 pages on first audit, you may fan out section-by-section claim extraction via `run-workflow`, feeding the merged list into Step 2.)*

### Step 2: Four-Layer Ground-Truth Tracing
Verify every inventoried table and inline claim by tracing all the way down to raw truth—never assume a summary script is bug-free:
- **Layer 1 — Aggregated Summaries** (`summary.json`, `.csv` rollups): Verify main/supplementary table cells and headline ranges. **Summary-field identity**: never substitute an adjacent JSON key (e.g., `max_proved_dev` for `max_lb_over_uref`) when a summary file omits a table column's exact metric—recompute directly from Layer 1/2 raw records.
- **Layer 2 — Per-Run Detailed Receipts & Runtime Provenance/Symmetry** (`runs/*.json`, hyperparameter/buffer grids, `step_seconds` vs solver-only timers, result `mtime`): Verify intermediate grid rejections, ablation deltas, and runtime breakdowns. **Mandatory runtime & sibling-batch checks**: (a) *Cross-row regime homogeneity & sibling-batch sweep*: inspect result-file `mtime` timestamps, disk-cache skip branches (`if out_file.exists()`), counter-monotonic scaling, and mixed legacy/calibration subsets (`source=sealed`, `calib`); whenever a protocol split or accounting bug (e.g., `RUSAGE_SELF` accumulation) is found in one batch, greedily sweep all sibling scripts and batches for the same issue; (b) *Symmetric baseline timer & milestone-cutoff accounting*: decompose **both** the proposed method and any runtime-compared baseline into `solver_seconds` vs. harness/table-rebuild/grid-loop overhead, and verify whether intermediate milestone snapshots (e.g., `100 s`) enforce the same strict wall-clock truncation (`t <= T_cut`) across every solver family.
- **Layer 3 — Raw Instance & Trajectory Archives** (`.json.gz`, `.npz`, `.parquet` routes/demands): Recompute summary statistics vulnerable to boundary bugs (e.g., edge-case zero-length segments, `[a, b)` vs `[a, b]` discrete intervals, even-sample medians, overlapping spatial node markers, and complete pairwise disjointness across all development and held-out sets).
- **Layer 4 — Frozen Source Code & Comparator Flag Matrix** (`*.py` constants, interpolation branches, sub-budgets, tie-breaking, tolerances): Verify mathematical formulas, parameter tables, cumulative vs stage wall-clock cutoffs, and exact boundary conditions (`<` vs `<=`). **Mandatory comparator, call-graph & edge-branch checks**: (a) *Comparator × Restriction Matrix & runtime call-graph*: cross-check every baseline/ablation branch (`variant == ...`) and named helper against its actual runtime call site and `assert` guards (never trust docstrings or sibling helper names) so benchmark prose never omits shared heuristic restrictions or misattributes calls; (b) *Pipeline-stage set cardinalities*: distinguish `raw -> compatible/feasible -> capped candidate -> evaluated -> selected` counts so prose labels match the exact stage; (c) *Metric identity & part-vs-whole regime consistency*: whenever a number from an earlier section is reused in a later regime or discussion paragraph, verify that both its metric definition (e.g., uncoordinated free-flow baseline vs. scheduled cumulative total) and active regime match the surrounding clause and obey cross-paragraph part-vs-whole bounds (e.g., single-segment max $\le$ multi-segment cumulative max); (d) *Symbolic contracts, edge branches & white-box spec precision*: audit every displayed optimization formulation, pseudocode state transition, and theoretical guarantee against its numerical implementation—explicitly checking failure/timeout/zero-step/empty-group branches (`getattr` defaults, dead code, rollback paths, pre-item vs hard caps), open vs. closed geometric containment, hybrid vs. relative tolerances, per-call vs. global budget scoping, 2D/3D helper branches, and byte/RNG serialization rules.

### Step 3: Build/Run Bidirectional `<paper_dir>/verify_claims.py`
Copy [verify_claims_template.py](./scripts/verify_claims_template.py) to `<paper_dir>/verify_claims.py` (read-only on all project data) and encode every verified fact **bidirectionally**:
1. **Data-side check**: `audit.close(...)` / `audit.ok(...)` computing the exact quantity from Layers 1–4 (use `rhu(val, d)` for standard half-up rounding and check for double-rounding artifacts);
2. **TeX-side check (Zero-Hardcoding & Prose-Decoupling Rule)**:
   - Parse every quantitative table directly from `.tex` via `extract_table_body(tex, label)` and compare cell-by-cell against Layer 1–4 computed values;
   - **Never hardcode literal expected numbers or brittle prose sentences** (e.g., do not hand-type `"1.71--2.16\\%"` or `"Four of the six fleets"` in `verify_claims.py`): always derive expected formatted tokens dynamically from Layer 1–4 variables using `rhu(...)`;
   - **Narrative summaries (Abstract / Introduction / Conclusion)**: do **not** require optional metrics or specific wording to appear in the Abstract (editorial tightening is not a factual error). Instead, extract every quantitative token/range actually present in the section via `audit.verify_present_numbers(...)` and assert that every present token belongs to the dynamically computed Layer 1–4 truth set—so prose rewrites never cause false failures while any numerical typo fails immediately;
   - For body inline quantitative claims, anchor only the minimal dynamically formatted numerical expression (and obey the **Token-completeness rule**: on multi-number `.tex` lines, verify *every* quantitative token on the line—never treat a line as covered after anchoring only one of its numbers);
   - **Significance-word binding**: every prose claim of statistical significance ("significant / 显著 / reliably faster") on any main or secondary subset must be backed by a live computed CI/test assertion in `verify_claims.py` on that exact subset so CI-crossing-zero subsets are never swept into a blanket significance statement;
   - Lock out previously fixed factual errors with `audit.forbid_tex(...)`.
3. Vectorize array checks so full `verify_claims.py` runs in `< 15 s` (provide `--fast` if full trajectory replay exceeds `15 s`).
4. **Anti-Anchoring Rule (Pre-Existing `verify_claims.py`)**: When auditing a directory that already has a passing `verify_claims.py`, treat `VERIFY_CLAIMS PASS` as necessary but **never sufficient**—focus the audit on what `verify_claims.py` failed to encode (unanchored tokens on partially anchored lines in `claim_inventory.json`, cross-regime metric reuse, comparator branch flags, stage-count labels, and runtime `mtime`/solver symmetry).

### Step 4: Strict Three-Bucket Triage & `Locked Decisions` Filter
Check whether `<paper_dir>/AGENTS.md` or `locked_decisions.md` already exists. Classify every candidate finding into three buckets before touching any `.tex` file:
- **Bucket A — Objective Hard Errors (Must Fix)**: Failed `verify_claims.py` assertions, double-rounding errors, reversed inequalities, part-vs-whole or cross-regime numerical contradictions, code-vs-equation mismatches, figure-vs-table label conflicts, or causal claims contradicted by an explicit counterexample in the data.
- **Bucket B — Unresolved Grey-Zone Scope / Confounding (Calibrate Once & Lock)**: Claims where multiple mechanisms co-vary (e.g., baseline confounded with unbounded waiting, partial candidate coverage under time cutoffs, regulatory abstractions). Add precise scope qualifiers **once** (or ask the user if two framings are genuinely strategic), then record the chosen framing in `Locked Decisions`.
- **Bucket C — Already-Locked Grey Zones & Lateral Rewording (Strictly Skip)**: Any framing already covered in `Locked Decisions`, exact `.xx5` rounding convention choices already consistent with a table, or stylistic phrasing preferences. **Never re-open Bucket C.**

*(Read-Only Exemption: If the user explicitly asked for an audit report without modifying files, write only Bucket A and unresolved Bucket B items to the report and stop here—do not run Step 5 or Phase 2's edit loop unless requested.)*

### Step 5: Zero-Mental-Math Patching & Guardrail Sealing
When applying fixes to `.tex` or figures:
1. **Zero Mental Math Rule**: Never type a newly calculated number, percentage, range, or inequality into `.tex` by hand. Compute it in Python first, add both its data assertion and `has_tex` anchor to `verify_claims.py`, and run `verify_claims.py`.
2. **Sync Text, Tables, Captions, and Figures Together**: If a label or value changes in prose, update any affected figure script and regenerate the figure in the same step.
3. **Compile & Seal**: Run full `verify_claims.py` until it prints `VERIFY_CLAIMS PASS` (`exit code 0`), compile the LaTeX PDFs cleanly (`0` errors / undefined refs), and install/update the two guardrails from [stop_hook_and_rules_template.md](./references/stop_hook_and_rules_template.md):
   - Concise `<paper_dir>/AGENTS.md` recording the `verify_claims.py` command and `Locked Decisions`;
   - Optional workspace `.agents/hooks.json` `Stop` hook so future turns touching `.tex` automatically run `verify_claims.py` before stopping;
   - On submission/Overleaf folders, review `directory_hygiene` from `scan_tex_numbers.py --check-dir` so unreferenced legacy figures and internal notes/scripts are excluded when packaging.

---

## Phase 2: Post-Lock Blind Dual-Model Audit & Reflection Loop

Once Phase 1 completes on the modified (or pre-sealed) manuscript, do **not** declare victory solely because `verify_claims.py` passed. Execute the bounded clean-room dual-model reflection loop below (`repair_round = 0`, hard cap `MAX_REPAIR_ROUNDS = 2`):

### Step 6.1: Pre-Audit `paper-fact-lock` Gate
Confirm that on the current manuscript version:
1. Full `<paper_dir>/verify_claims.py` (without `--fast`) passes with `0` discrepancies (`VERIFY_CLAIMS PASS`);
2. All `.tex` targets compile cleanly with `0` undefined references or LaTeX/BibTeX errors;
3. `<paper_dir>/AGENTS.md` reflects all currently settled `Locked Decisions`.

### Step 6.2: Clean-Room Blind Re-Audit by Two Independent High-Tier Models (`paper-fact-lock` Forbidden)
Select **two** available models with sufficient quota from the three families below—always prioritizing **two distinct model families**:
1. **Codex (`astra`, high reasoning)**: Invoke non-interactively in read-only mode:
   ```powershell
   codex exec -m gpt-6.2-astra -c model_reasoning_effort=high -s read-only -C <workspace_dir> --add-dir <scratch_dir> -o <scratch>/blind_codex_r<round>.md "Read and strictly follow <scratch>/blind_audit_prompt.md"
   ```
2. **Claude (`opus`)**: Invoke non-interactively in read-only print mode (`claude -p --model opus ...`, redirecting output to `<scratch>/blind_claude_r<round>.md`) so it never hangs on interactive TTY login/permission prompts.
3. **Gemini (`neon` or `carbon`, high)**: When running inside Antigravity on Gemini Neon/Carbon High, spawn a **fresh, zero-history subagent** via `invoke_subagent(TypeName="self", Model="inherit")` (or invoke external `gemini` CLI if outside Antigravity) to write `<scratch>/blind_gemini_r<round>.md`. **Never** perform this review inside the parent conversation context that just edited the manuscript.

- **Selection & Failover Rule**: Probe binary presence and fail over automatically to the third family if a chosen CLI exits non-zero due to missing auth, rate limit (429), or exhausted quota (e.g., if Codex and Gemini have quota while Claude is unavailable, run `Codex gpt-6.2-astra high` + fresh `Gemini Carbon/Neon high` subagent). If fewer than **2** distinct model families are available with quota, pause and ask the user before falling back to a single-model clean-room audit.
- **Mandatory Clean-Room Rules (Enforced on Both Reviewers in Parallel, Blind to Each Other)**:
  - **Strictly Forbidden**: Reading or invoking `paper-fact-lock` (`SKILL.md` or bundled scripts), **running or citing `<paper_dir>/verify_claims.py` PASS as evidence**, modifying any file (use `python -B` for any read-only checks), critiquing prose/writing style, or nitpicking external bibliography formatting.
  - **Required Scope**: Read `<paper_dir>/AGENTS.md` (`Locked Decisions`) so already-arbitrated Bucket C framings are respected, then independently audit **data and conclusion correctness & consistency** across all `.tex` files and embedded figures directly against raw experimental outputs (Layers 1–3) and source code (Layer 4), reporting concrete defects with file/line, raw ground-truth values, and severity.

### Step 6.3: Ground-Truth Arbitration & Miss Reflection
Merge and deduplicate all data/conclusion issues raised in Step 6.2, then verify every single item directly against Layers 1–4 and `<paper_dir>/AGENTS.md`:

- **(i) No Substantiated Issues (0 Real Leaks)**:
  If Step 6.2 raised zero issues, or every raised issue is disproved by raw data/code, already settled in `<paper_dir>/AGENTS.md` (`Bucket C`), or outside scope (writing style / bibliography format):
  1. Confirm that the manuscript's data and conclusion correctness & consistency pass final verification;
  2. **Terminate the workflow**;
  3. In the conversation response, **explicitly list every issue raised in Step 6.2 and explain why each was rejected** with concrete data/code/rule evidence (and append any `SKILL.md` patch proposals queued from an earlier round if `repair_round > 0`).

- **(ii) One or More Issues Confirmed True (`paper-fact-lock` False Negative / 漏检)**:
  If at least one raised item is verified as a genuine **Bucket A** hard discrepancy or an unresolved **Bucket B** unsupported/confounded conclusion:
  1. **Reflect on Why `paper-fact-lock` Missed It**: Identify the exact structural blind spot in Phase 1 (`Steps 1–5` and `verify_claims.py`) that allowed the error through (e.g., partial-line anchor coverage, cross-regime metric-definition mismatch, cross-paragraph part-vs-whole contradiction, uninspected figure artwork/caption, unchecked comparator branch flag, etc.).
  2. **Record Reflection Without Auto-Mutating `SKILL.md`**: Append a structured root-cause entry (`Date & Context`, `Confirmed Leak`, `Why Phase 1 Missed It`, `Candidate Domain-Agnostic Rule`) to [miss_reflections.md](./references/miss_reflections.md), and prepare a concise, domain-agnostic `SKILL.md` (or `scan_tex_numbers.py`) patch proposal to submit for **user confirmation** at the end of the session (do **not** silently edit `SKILL.md` mid-run; keep rejection rationales for any *unsubstantiated* items from the same round for the final summary).
  3. Proceed to **Step 6.4**.

### Step 6.4: Repair to `paper-fact-lock` PASS & Bounded Iteration (`MAX_REPAIR_ROUNDS = 2`)
1. Increment `repair_round += 1`.
2. Fix all confirmed issues from Step 6.3(ii) strictly following **Step 5** (`Zero-Mental-Math Patching`): first add bidirectional data + `has_tex` + `forbid_tex` assertions for every leaked item into `<paper_dir>/verify_claims.py`, update `.tex` (and regenerate affected figures if needed; if calibrating an unresolved Bucket B claim, lock the new boundary in `<paper_dir>/AGENTS.md`), recompile clean PDFs, and run full `<paper_dir>/verify_claims.py` until `VERIFY_CLAIMS PASS` (`exit code 0`).
3. **Loop Bound Check**:
   - **If `repair_round >= 2`** (this repair step has now been executed **2 times**): **STOP immediately**. Report in the conversation: (a) all confirmed leaks fixed across both rounds, (b) all rejected blind-audit claims and why they were overruled, (c) the miss-reflection entries logged to [miss_reflections.md](./references/miss_reflections.md), and (d) the proposed domain-agnostic patch to `SKILL.md` awaiting user approval.
   - **Otherwise (`repair_round < 2`)**: **Return to Step 6.1** and run a fresh clean-room blind dual-model re-audit on the newly updated manuscript.
