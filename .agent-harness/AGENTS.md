# Agent Harness Bootstrap

Project: **A Espada de Selamento** (Python 3.10+ / `pygame-ce`) | Runtimes: **Claude Code** and **Google Antigravity** (Windows PowerShell 5.1, `.\venv\Scripts\python.exe`, headless SDL: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'`; Python always in UTF-8: `$env:PYTHONUTF8='1'`, and `encoding='utf-8'` when scripts open files).

## Canonical Paths (from project root)
- **Harness root**: `.agent-harness/` (instructions only).
- **Artifact root**: `tooling/agent-harness/` (`specs/`, `plans/`, `tasks/`, `research/`, `qa/`, `audits/`, `completion/`). Writing artifacts outside `tooling/agent-harness/` (or creating root-level artifact dirs) is a harness error.
- Keep `assets/.gitkeep` untouched; never add files to `assets/`.

## Platform Adapters
This folder is the shared core. Platform-specific mechanics live only in the adapter of the running tool:
- **Claude Code**: `CLAUDE.md`, `.claude/skills/`, `.claude/agents/`.
- **Antigravity**: `.agents/rules/harness.md`, `.agents/skills/`.

## Entry Points & Workflow Map
Slash skills `harness-*` & natural-language `harness ...`:
- `/harness-spec-create`, `/harness-spec-approve` (explicit `Draft → Approved` only) → `agents/create-spec.md`
- `/harness-spec-review` → `agents/review-spec.md` | `/harness-spec-update` → `agents/update-spec.md`
- `/harness-research` → `agents/research-spec.md` | `/harness-implement` → `agents/implement-spec.md`
- `/harness-code-task` → `agents/code-task.md` | `/harness-review-task` → `agents/review-task.md` | `/harness-audit` → `agents/audit-spec.md`

## Role Boundaries & Invariants
- **One active role** per workflow. Delegate other predefined roles via independent subagents (see the platform adapter) or handoff; never substitute locally.
- `spec-implementer` coordinates only (never writes production code, research findings, QA, or audit).
- **No-Self-Approval**: In every tier, no agent may verify or approve its own direct output.
- **Git Is Manual**: Agents never commit, push, merge, or open PRs. List the changed files, suggest a Conventional Commits message, and let the user run the commands.
- **Explicit Approval**: Specs start in `Draft` and move `Draft → Approved` only via explicit user approval.
- **Boundary Failure**: If spawning fails/is unavailable, stop and report: active role, required role, agent file, input artifact, expected output artifact, and next handoff/command.

## Execution Tiers (lowest fitting tier; user may override to Full)
- **Lite**: `<= 1` task, small footprint, low risk, no research (bug fix, small feature, minor revision). Skips standalone `plan-*.md`; spawns **2 independent subagents total**: `task-coder` + 1 independent combined **QA + Audit** pass (writing `audits/audit-spec-<id>-<slug>.md` or `qa/qa-task-<id>-<slug>.md`), then concise completion record.
- **Standard/Full**: Multi-task, cross-subsystem, architectural, or high-risk specs. Uses `plan-*.md`, optional `spec-researcher`, parallel-safe tasks, per-task `qa-reviewer`, final `spec-auditor`, and concise completion report.

## Minimal Loading, Briefings, Artifacts & Tests
- **Minimal Loading**: Load only the active agent file, `.agent-harness/state/state-machine.md` (when needed), and assigned skills per `.agent-harness/skills/skill-assignment.md`. Never blindly load all 9 skills or unrelated artifacts.
- **Briefings & Models**: Orchestrator passes compact, self-contained briefs (relevant ACs, assigned files, constraints, output path, minimal skills). Use default/strong models for complex coding and critical audits; optional lighter models for small mechanical/doc checks.
- **Compact Artifacts**: All artifacts use concise, bulleted, delta/evidence-only format (commands + pass/fail). Never paste full specs or repeat prior summaries.
- **Targeted vs. Full Tests**: Intermediate tasks run targeted modules (`.\venv\Scripts\python.exe -m unittest tests.<module>`); full `unittest discover -s tests` runs at final integration and final independent verification/audit.
