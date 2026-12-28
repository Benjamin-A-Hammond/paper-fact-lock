# `paper-fact-lock` Miss Reflections Ledger (`Phase 2 -> Phase 1` Feedback)

Record every confirmed **false negative (漏检)** caught by the Phase 2 clean-room blind dual-model audit (`Step 6.3(ii)`) here. Keep entries **domain-agnostic and anonymized** (no private author paths or unpublished manuscript identifiers if this skill repository is shared publicly).

> **Governance Rule**: Do **not** auto-edit `SKILL.md` mid-run during a paper audit. Log the structured root cause below first, then present a concise 1–3 line generalizable `SKILL.md` / `scan_tex_numbers.py` patch proposal at the end of the conversation for explicit user confirmation.

---

## Entry Template

```markdown
### [YYYY-MM-DD] <Short Generic Title of Blind Spot>
- **Missed Defect Pattern**: <What factual/numerical/conclusion inconsistency slipped past `VERIFY_CLAIMS PASS`?>
- **Why Phase 1 Missed It**: <Which step (Step 1 inventory / Step 2 layer tracing / Step 3 `verify_claims.py` anchoring / Step 4 triage) had the gap, and why?>
- **Proposed Generalizable Skill Patch**: <1–3 lines of domain-agnostic guidance or scanner logic proposed to user; mark `[APPLIED YYYY-MM-DD]` once user approves merging into `SKILL.md`.>
```

---

## Logged Reflections

### [2026-12-08] Partial-Line Anchor Illusion & Cross-Regime Metric Reuse
- **Missed Defect Pattern**: A discussion sentence opening under a secondary regulatory speed regime cited a range (`up to A--B h`) for cumulative multi-segment scheduled duration that actually came from an earlier section's uncoordinated free-flow baseline under the primary speed regime, creating a direct part-vs-whole arithmetic inversion against the secondary regime's single-segment maximum (`C h > B h`) reported seven lines earlier.
- **Why Phase 1 Missed It**:
  1. *Partial-line anchor illusion*: `scan_tex_numbers.py` inventories quantitative lines, and `verify_claims.py` already anchored other numbers on that same long paragraph line, causing the line to be treated as "covered" without asserting every numeric token on it.
  2. *Familiar-number pass-through*: Because `A` and `B` were genuine values from Layer 3 under the primary baseline definition, they looked familiar during reading even though both the metric definition (free-flow baseline vs. scheduled cumulative total) and the active regime (primary vs. secondary) had shifted.
- **Proposed Generalizable Skill Patch**: Enforce token-complete verification on multi-number `.tex` lines in Step 3, and require metric-identity + cross-paragraph part-vs-whole consistency checks whenever baseline numbers are reused across regimes in Step 2 (`[APPLIED 2026-12-08]`).

### [2026-12-28] Metric-Column Transposition, Mixed-Generation Protocol Leakage, Helper Misattribution & Symbolic/Theorem-vs-Code Gaps
- **Missed Defect Pattern**: Phase 2 clean-room dual-model blind audit uncovered four recurrent classes of true false negatives even after a 1,488-assertion numeric verification script passed:
  1. *Metric-column transposition & missing-field substitution*: Filling a summary table column (`max_lb_over_uref`) with an adjacent field (`max_proved_dev`) when the batch's summary JSON omitted the exact column metric, instead of recomputing from Layer 1 raw JSONs.
  2. *Mixed-generation protocol & sibling-script bug asymmetry*: Verifying only the latest baseline wrapper or fixing a resource-accounting bug (`RUSAGE_SELF` parent-process accumulation) in one batch while missing legacy `source=sealed` records using an older post-clock verification protocol, calibration overwrites in a supplementary table, or the identical `RUSAGE_SELF` accumulation in a sibling pilot script.
  3. *Docstring / helper-name misattribution*: Trusting module docstrings (`"multi-start"`), sibling helper names (`centroid_free_tour`, `point_features`), or summarized warmup counts instead of tracing actual runtime call graphs and `assert` guards (`assert not net.zf`, single-start loop, 3 warmup builds).
  4. *Symbolic formulation, pseudocode state-transition & theoretical-vs-numerical slippage*: Passing numeric table checks while missing symbolic omissions in formulations/pseudocode (missing perspective region constraints, free summation index, missing `1/s_I` loss weight, raw vs. gated price variable, timeout branch in proof lock, `node.ver` advance) and conflating exact theoretical properties (exact dual concavity/supergradient, strict zero-tolerance LB, 100% leaf check) with finite-candidate certified numerical tables, tolerance-pruned bounds, and budgeted audits.
- **Why Phase 1 Missed It**:
  1. Step 2 checked Layer 1–4 numerically for tables and reported metrics, but did not enforce a **sibling-batch / legacy-record homogeneity scan** across `source=sealed` vs. new runs and across sibling training scripts.
  2. Step 3 `verify_claims.py` anchored numeric tokens cleanly, but had no **symbolic/call-graph checklist** tying every listed mathematical constraint, pseudocode state variable, warmup/baseline helper call, and theoretical guarantee directly to its exact runtime branch in Layer 4.
- **Proposed Generalizable Skill Patch**: `[APPLIED 2026-12-28]`
  1. Add a **Summary-Field Identity & Sibling-Batch Audit** rule to Step 2: never substitute an adjacent JSON key when a table column's exact metric is absent (recompute from Layer 1 raw records); whenever a code bug or protocol change is found in one batch, greedily scan all sibling batches and `source=sealed`/calibration sub-records for the same protocol split or bug.
  2. Add a **Call-Graph & Symbolic-Contract Check** to Step 2 Layer 4: verify every named baseline/helper against its actual runtime call site and `assert` guards (never docstrings), and audit every displayed optimization formulation, pseudocode state transition, and theoretical guarantee against its numerical implementation (tolerances, timeouts, finite candidate sets, and exact vs. certified surrogates).

### [2026-12-28] Conditional Certification Boundaries, Solver Timestamp-Cutoff Asymmetry, Uncomputed Significance Claims & Generator/Serialization Spec Completeness
- **Missed Defect Pattern**: Round 2 clean-room dual-model blind audit confirmed 0 numerical table errors across 1,526 locked assertions, yet uncovered four deeper classes of true factual/specification leaks:
  1. *Unconditional certification & fallback-path blindness*: Treating a `getattr(obj, "n_fail", 0) == 0` guard as unconditional proof when the default oracle class omits the attribute and returns `U=+inf` silently without blocking branch exclusion; similarly missing early-exit (`n_steps == 0`), timeout rollback, unreachable dead-code branches (`_select` vs `run`), and pre-item vs hard wall-clock budget checks (`audit` loop check before launching a 30 s sub-solve).
  2. *Cross-solver snapshot cutoff asymmetry*: Claiming all solvers share strict `t <= T_cut` trajectory truncation for intermediate milestones (`100 s`), when a MIP baseline records `ObjBound` upon return of a `TimeLimit = T_cut - elapsed` leg whose actual wall clock slightly exceeds `T_cut` (`100.003–100.252 s`).
  3. *Uncomputed inline significance claims*: Describing a secondary small-sample paired mean difference as "similarly significant" without running the paired bootstrap CI on that exact subset (where the 95% CI actually crossed zero even though the scaled-up dataset's CI was strictly positive).
  4. *Boundary/edge-case math & reproducibility-spec precision*: Overstating open vs closed containment (`||v-c||=r` vertices on boundary vs strictly interior), pure relative vs hybrid `1e-6 * max(1, |z|)` tolerances, symmetric-graph vs general-directed-graph equivariance preconditions, 2D vs 3D branches of a shared geometry helper (`SAT` without `LP`), per-call vs global budget scoping (`max_solves` reset per local-search restart), `ConvexHull` extreme-vertex drop (`5–8` from 8 sampled points), and byte-level serialization delimiters (`b"|"`) in hash fingerprints.
- **Why Phase 1 Missed It**:
  1. Phase 1 & Round 1 `verify_claims.py` verified every displayed table cell and named CI, but did not enforce a **significance-adjective audit** requiring a computed CI assertion for every prose occurrence of "显著 / significant / reliably".
  2. Phase 1 Layer-4 reading focused on main happy paths (table build, normal search step, normal 3D/2D main branch) without systematically auditing **failure/timeout/empty-group/zero-step branches**, **cross-solver milestone timestamp semantics**, and **byte/RNG-level generator & hash serialization details** needed for independent white-box reproduction.
- **Proposed Generalizable Skill Patch**: `[APPLIED 2026-12-28]`
  1. Add a **Significance-Word & Edge-Branch Verification** rule to Step 2/Step 3: every prose occurrence of "significant / 显著" must be backed by a computed CI/test assertion in `verify_claims.py` on that exact subset; audit failure/timeout/zero-step/empty-group branches (`getattr` defaults, dead code, rollback paths) and cross-solver milestone cutoff semantics (`<= T` vs solver-leg return) before stating unconditional certification or uniform cutoff claims.
  2. Add a **White-Box Spec Precision Check** (for engineering/reproducibility specs) to Step 2 Layer 4: verify open-vs-closed geometric containment, hybrid vs relative tolerances, budget scoping (per-call vs global), 2D/3D conditional helper branches, and exact hash/RNG serialization rules directly against code.
