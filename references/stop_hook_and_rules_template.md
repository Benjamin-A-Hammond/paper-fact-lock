# Guardrail Templates: Subdirectory `AGENTS.md` & `Stop` Hook

Use these two lightweight guardrails alongside `<paper_dir>/verify_claims.py` so that:
1. Any new session entering `<paper_dir>/` immediately sees locked grey-zone decisions (preventing cross-session ping-pong);
2. Any session editing `*.tex` is physically prevented from finishing with broken quantitative claims.

---

## 1. Subdirectory `<paper_dir>/AGENTS.md` Template (Keep $\le 35$ Lines)

```markdown
# `<paper_dir>` Fact-Lock & Convergence Rules

## 1. Mandatory Bidirectional Claim Gate (`verify_claims.py`)
- Whenever `manuscript.tex`, `supplementary.tex`, or figure scripts are modified, run:
  `<python_exe> verify_claims.py`
  and confirm `VERIFY_CLAIMS PASS` (0 failures) before finishing.
- **Zero Mental Math**: Never write hand-calculated percentages, intervals, or inequalities directly into `.tex`. Compute them from raw data inside `verify_claims.py` first, pass the assertion, then compile.

## 2. Locked Grey-Zone Decisions (Do Not Flip-Flop)
Unless the author explicitly overrides an item in chat, treat these calibrated framings as final:
1. **[Topic 1, e.g., Validation / Out-of-Sample Scope]**: [Exact locked boundary & qualifier]
2. **[Topic 2, e.g., Baseline Attribution Boundary]**: [Exact locked boundary & qualifier]
3. **[Topic 3, e.g., Operational / Regulatory Scope]**: [Exact locked boundary & qualifier]

## 3. Stop-Condition (Anti-Churn)
- Triage strictly to **Fatal / Major objective discrepancies**. Do not perform lateral prose rewrites unless explicitly requested.
```

---

## 2. Antigravity `Stop` Hook Template (`.agents/hooks.json` + Fingerprint Gate)

Place `.agents/hooks.json` at the workspace root:

```json
{
  "paper-claim-gate": {
    "enabled": true,
    "Stop": [
      {
        "type": "command",
        "command": "python hooks/stop_verify_paper.py",
        "timeout": 45
      }
    ]
  }
}
```

And `.agents/hooks/stop_verify_paper.py` (uses a SHA-256 stamp so turns that do not touch `.tex` finish in `< 5 ms`, and checks `continuationActive` to prevent infinite loops):

```python
#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json, subprocess, sys
from pathlib import Path

HOOK_DIR = Path(__file__).resolve().parent
REPO_ROOT = HOOK_DIR.parent.parent
PAPER_DIR = REPO_ROOT / "<paper_subdir>"
VERIFY_SCRIPT = PAPER_DIR / "verify_claims.py"
PYTHON_EXE = sys.executable  # or REPO_ROOT / ".venv/Scripts/python.exe"
STAMP_FILE = HOOK_DIR / ".last_verified_sha256"
WATCHED = [PAPER_DIR / "manuscript.tex", PAPER_DIR / "supplementary.tex", VERIFY_SCRIPT]


def fingerprint() -> str:
    h = hashlib.sha256()
    for p in WATCHED:
        if p.exists():
            h.update(p.name.encode("utf-8") + p.read_bytes())
    return h.hexdigest()


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:
        payload = {}
    if payload.get("terminationReason") != "NO_TOOL_CALL" or payload.get("continuationActive"):
        print(json.dumps({"decision": "allow"}))
        return 0
    if not VERIFY_SCRIPT.exists():
        print(json.dumps({"decision": "allow"}))
        return 0
    fp = fingerprint()
    if STAMP_FILE.exists() and STAMP_FILE.read_text(encoding="utf-8").strip() == fp:
        print(json.dumps({"decision": "allow"}))
        return 0
    # Run --fast (~1-2s) inside synchronous Stop hooks; run full verify_claims.py for final seal
    proc = subprocess.run([str(PYTHON_EXE), str(VERIFY_SCRIPT), "--fast"], cwd=str(PAPER_DIR), capture_output=True, text=True, timeout=20)
    if proc.returncode == 0:
        STAMP_FILE.write_text(fp, encoding="utf-8")
        print(json.dumps({"decision": "allow"}))
        return 0
    msg = (proc.stdout + "\n" + proc.stderr).strip()[-1500:]
    print(json.dumps({"decision": "continue", "reason": f"verify_claims.py failed:\n{msg}"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```
