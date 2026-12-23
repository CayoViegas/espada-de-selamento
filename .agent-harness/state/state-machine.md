# State Machine

Artifact lifecycles and transitions. Global rules: `.agent-harness/AGENTS.md`.

## Principles
1. Spec is source of truth; no unapproved scope expansion.
2. Track work via concise artifacts under `tooling/agent-harness/` (Spec, Plan, Research, Task, QA, Audit, Completion).
3. Completion requires objective verification and respects **No-Self-Approval**:
   - **Standard/Full**: Independent `qa-reviewer` writes task QA; independent `spec-auditor` writes audit.
   - **Lite**: One independent subagent runs combined **QA + Audit** in an isolated context and writes the audit/QA artifact.
   - `spec-implementer` never skips independent verification or marks work `Complete` from its own summary.

## Spec Lifecycle
- `Draft` → `Approved` (explicit user approval only) | `Cancelled` | `Draft`
- `Approved` → `In Progress` | `Blocked` | `Cancelled`
- `In Progress` → `QA` | `Blocked` | `Cancelled`
- `QA` → `Complete` | `In Progress` | `Blocked`
- `Blocked` → `In Progress` | `Cancelled` | (`Complete`, `Cancelled`: terminal)
- **Owners**: `Draft`/`Approved`: `spec-creator` | `In Progress`/`Blocked`: `spec-implementer` | `QA`: `qa-reviewer` | `Complete`: `spec-auditor`

## Task & Research Lifecycles
- **Task**: `Todo` → `In Progress` | `Cancelled`; `In Progress` → `QA` | `Blocked` | `Cancelled`; `QA` → `Complete` | `In Progress` | `Blocked`; `Blocked` → `In Progress` | `Cancelled`.
  - **Owners**: `Todo`/`Blocked`: `spec-implementer` | `In Progress`: `task-coder` | `QA`/`Complete`: `qa-reviewer` (or combined QA+Auditor in Lite).
- **Research**: `Requested` (`spec-implementer`) → `In Progress` / `Complete` (`spec-researcher`) → `Superseded` (`spec-implementer`).

## Completion, Failure, Blocking & Parallelism
- **Complete**: Task requires ACs met + tests pass + independent QA pass. Spec requires all tasks `Complete` + ACs met + QA & Audit pass.
- **Rejection**: QA rejection returns `QA → In Progress`; `task-coder` fixes on original task before fresh QA.
- **Blocked**: Any agent may mark `Blocked` with reason, next action, and owner; blocked work cannot complete.
- **Parallelism**: Allowed only for tasks with disjoint files, no shared dependencies, and no unresolved research.
- **Authority**: Spec = scope | `spec-implementer` = execution | `qa-reviewer` = correctness | `spec-auditor` = spec alignment.
