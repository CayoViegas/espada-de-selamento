# Task 004-01: Deduplicate and Compact `.agent-harness/`

## Status
Complete

## Spec Reference
- `tooling/agent-harness/specs/spec-004-harness-token-optimization.md` (AC-01..AC-08, AC-10..AC-12)

## Objective
Eliminate cross-file duplication across `.agent-harness/`, reduce total `.agent-harness/` payload by at least 35% (baseline: 43,259 bytes / 1,136 lines → target `<= 28,118` bytes), and introduce **Lite** vs. **Standard/Full** execution tiers, minimal skill loading, compact artifact rules, targeted vs. full test execution policy, and subagent briefing/model guidelines — while preserving 100% of essential quality invariants.

## Assigned Files
- Modify `.agent-harness/AGENTS.md`
- Modify `.agent-harness/state/state-machine.md`
- Modify `.agent-harness/skills/skill-assignment.md`
- Modify `.agent-harness/agents/*.md` (`create-spec.md`, `review-spec.md`, `update-spec.md`, `research-spec.md`, `implement-spec.md`, `code-task.md`, `review-task.md`, `audit-spec.md`)
- Modify `.agent-harness/skills/*/SKILL.md` (all existing skill files under `.agent-harness/skills/`)

## Requirements
1. **Single Source of Truth (AC-01)**:
   - Centralize global rules once in `.agent-harness/AGENTS.md`: canonical paths (`.agent-harness` vs `tooling/agent-harness`), role boundaries & spawn-only delegation, boundary failure rule, workflow-agent map, complexity tiers (**Lite** vs **Standard/Full**), compact delta-oriented artifact rule, targeted-vs-full test rule, and subagent briefing/model guidance.
   - Strip repeated boilerplate (paths, artifact path rule, generic role boundaries, prose recaps) from `agents/*.md` and `skills/*/SKILL.md`, leaving only role/skill-specific inputs, workflow, output contract, and hard stops.
2. **Complexity Tiers (AC-04, AC-05, AC-06, AC-07, AC-08)**:
   - **Lite Tier** (for single-task specs, small fixes, or minor post-completion revisions — e.g. `<= 1` task, small file footprint, no research needed; user may override to Full):
     - Skip standalone `plan-*.md` (or keep inline in the single task).
     - Spawn **2 independent subagents total**: 1 `task-coder` + 1 independent combined **QA + Audit** pass (using `qa-reviewer` / `spec-auditor` role rules in one isolated verification context producing a combined QA/Audit report under `tooling/agent-harness/audits/` or `qa/`), followed by a concise completion record.
     - Strictly preserves "no agent verifies/approves its own direct output" and explicit `Draft -> Approved` approval.
   - **Standard/Full Tier** (for multi-task, cross-subsystem, or high-risk specs):
     - Full `plan`, parallel-safe tasks, independent per-task QA, independent final `spec-auditor`, and concise completion report.
3. **Minimal Loading & Subagent Efficiency (AC-03, AC-10, AC-11, AC-12)**:
   - Update `skill-assignment.md` and `implement-spec.md` so subagents do NOT blindly load all 9 skill files or re-read full specs/plans unnecessarily:
     - Orchestrator passes a self-contained, compact brief (relevant ACs, assigned files, key constraints, exact output path).
     - Load only role-specific skills + applicable context skills (`python-style`, `pygame-architecture` only when editing Python/Pygame code).
   - **Targeted vs. Full Tests (AC-11)**: Intermediate tasks run targeted unit tests for their module; full repository `unittest discover` runs at final integration and final independent verification/audit.
   - **Compact Artifacts (AC-10)**: Mandate concise, bulleted, delta/evidence-only task, QA, audit, and completion reports (no pasting full specs or repeating prior summaries).
   - **Model Guidance (AC-12)**: Document optional use of lighter models (`flash` / `flash_lite`) for mechanical/small routine checks while keeping strong models (`inherit` / default) for complex coding and critical audits.
4. **Preserve All Critical Rules & File Paths**:
   - Do NOT rename or delete the existing 8 `agents/*.md` files or existing `skills/*/SKILL.md` paths so all `/harness-*` entry points stay valid.
   - Preserve Windows PowerShell 5.1 / headless Pygame (`SDL_VIDEODRIVER='dummy'`, `SDL_AUDIODRIVER='dummy'`, `.\venv\Scripts\python.exe -m unittest`), `assets/.gitkeep` awareness, and repository map accuracy.
   - Measure before/after byte & line counts under `.agent-harness/` and record exact reduction percentage (`>= 35%`).

## Acceptance Criteria
- Total `.agent-harness/` bytes reduced by `>= 35%` (`<= 28,118` bytes from `43,259` baseline).
- All 8 agent files and all skill files remain at their canonical paths with zero broken internal references.
- **Lite** and **Standard/Full** tiers, no-self-approval invariant, explicit approval rule, minimal loading, compact artifacts, targeted-vs-full test rule, and model/briefing guidance are all clearly specified.
- Game tests remain untouched and passing.

## Implementation Summary
- Centralized global paths, role boundaries, spawn-only delegation, no-self-approval, explicit approval, **Lite** vs. **Standard/Full** tiers, minimal loading, compact delta-oriented artifacts, targeted-vs-full test policy, and briefing/model guidance in `.agent-harness/AGENTS.md`.
- Updated `.agent-harness/state/state-machine.md` and `.agent-harness/skills/skill-assignment.md` to support Lite combined independent QA+Audit, minimal role/context skill loading (never blindly loading all 9 skills), and concise precedence/lifecycle rules.
- Deduplicated all 8 `.agent-harness/agents/*.md` and 9 `.agent-harness/skills/*/SKILL.md` files while preserving all 20 canonical paths, Windows PowerShell 5.1, headless Pygame (`SDL_VIDEODRIVER='dummy'`, `SDL_AUDIODRIVER='dummy'`), `assets/.gitkeep`, and `src/` conventions.

## Changed Files
- `.agent-harness/AGENTS.md`
- `.agent-harness/state/state-machine.md`
- `.agent-harness/skills/skill-assignment.md`
- `.agent-harness/agents/{audit-spec,code-task,create-spec,implement-spec,research-spec,review-spec,review-task,update-spec}.md`
- `.agent-harness/skills/{dependency-minimization,human-verification-loop,minimal-code,outcome-driven,pygame-architecture,python-style,repo-awareness,sandbox-awareness,tdd}/SKILL.md`

## Metrics & Verification (Verified)
- **Before**: 20 files | 43,259 bytes | 1,136 lines (PowerShell `Measure-Object -Line`)
- **After**: 20 files | 22,009 bytes (**-49.12%**, target `<= 28,118` bytes / `>= 35%`) | 216 lines (**-80.99%**)
- **Reference Check (Verified)**: 29 absolute/repo-relative file refs + 8 relative agent refs checked under `.agent-harness/` — **0 broken**.
- **Scope Check (Verified)**: `git status --short` confirms only `.agent-harness/` (20 files) and this task artifact were modified; `.agents/`, `README HARNESS.md`, `src/`, `data/`, `tests/`, and `assets/.gitkeep` untouched.
- **Game Test Suite**: Not run in this doc-only intermediate task (per AC-11; full suite runs at final integration/audit).
