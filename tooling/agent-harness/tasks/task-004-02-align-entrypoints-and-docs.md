# Task 004-02: Align `.agents/` Entry Points & `README HARNESS.md`

## Status
Complete

## Spec Reference
- `tooling/agent-harness/specs/spec-004-harness-token-optimization.md` (AC-03, AC-09, AC-13, AC-14)

## Dependencies
- `task-004-01`

## Objective
Align `.agents/rules/harness.md`, all 9 `.agents/skills/harness-*/SKILL.md` entry points, and `README HARNESS.md` with the optimized `.agent-harness/` structure (minimal loading, Lite vs. Standard/Full tiers), verify zero broken file/section references across the harness, and verify the full game test suite passes with zero regressions.

## Assigned Files
- Modify `.agents/rules/harness.md`
- Modify `.agents/skills/harness-*/SKILL.md` (only where needed to remove redundant reads or align with Lite/Full tiers)
- Inspect and update `README HARNESS.md`

## Requirements
1. Ensure all 9 `/harness-*` skills remain present, concise, and point to valid `.agent-harness/` paths without instructing unnecessary full-corpus reads.
2. Update `README HARNESS.md` to accurately reflect the optimized harness (Lite vs. Standard/Full tiers, compact artifacts, targeted vs. full tests, and preserved independent verification).
3. Run an automated reference check confirming every `.agent-harness/...` path referenced in `.agents/`, `.agent-harness/`, and `README HARNESS.md` exists on disk.
4. Run the full game test suite (`$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests`) and confirm 211/211 pass with zero regressions.

## Acceptance Criteria
- All 9 `/harness-*` slash skills and `.agents/rules/harness.md` are valid, concise, and have zero broken references.
- `README HARNESS.md` matches the updated harness design.
- Full game `unittest` suite passes (`211/211`).

## Implementation Summary (Delta)
- Compacted `.agents/rules/harness.md` and aligned it with minimal loading and Lite vs. Standard/Full tiers.
- Compacted all 9 `.agents/skills/harness-*/SKILL.md` entry points to remove redundant full-corpus read instructions, load `state-machine.md` / assigned skills only as needed (context skills `python-style`/`pygame-architecture` only for `.py`/`src/`), and align `/harness-implement` with Lite vs. Standard/Full tiers + compact briefs.
- Updated `README HARNESS.md` with an explicit **Níveis de Execução e Otimização de Tokens** section (Lite vs. Standard/Full, 2-subagent Lite flow with combined QA + Audit, minimal loading, compact delta artifacts, targeted vs. full test strategy, preserved No-Self-Approval & explicit approval) and fixed `src/` path references.

## Changed Files
- `.agents/rules/harness.md`
- `.agents/skills/harness-audit/SKILL.md`
- `.agents/skills/harness-code-task/SKILL.md`
- `.agents/skills/harness-implement/SKILL.md`
- `.agents/skills/harness-research/SKILL.md`
- `.agents/skills/harness-review-task/SKILL.md`
- `.agents/skills/harness-spec-approve/SKILL.md`
- `.agents/skills/harness-spec-create/SKILL.md`
- `.agents/skills/harness-spec-review/SKILL.md`
- `.agents/skills/harness-spec-update/SKILL.md`
- `README HARNESS.md`
- `tooling/agent-harness/tasks/task-004-02-align-entrypoints-and-docs.md`

## Verification
- **Verified — Path & skill reference check**: Scanned 31 markdown files across `.agent-harness/`, `.agents/`, and `README HARNESS.md` via `.\venv\Scripts\python.exe -c ...` → `Unique paths checked: 28 (all .agent-harness/, .agents/, and src/ paths) | Broken: 0 | Skills: 9 | Missing in README: 0 | .agents bytes: 4746`.
- **QA Rework Fix**: Fixed `README HARNESS.md` (`src/stages/base_stage.py` → `src/core/base_stage.py`, `src/core/game_state.py` → `src/states/game_state.py`, and aligned Lite combined QA+Audit output reference to `audits/audit-spec-<id>-<slug>.md`).
- **Verified — Full game test suite**: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests` → `Ran 211 tests in 1.656s — OK`.
- **Not Verified**: Live interactive Antigravity slash-command invocation UI (documentation/markdown-only change).
