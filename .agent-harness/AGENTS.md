# Agent Harness Bootstrap

Project: **A Espada de Selamento** (Python 3.10+ / `pygame-ce`)
Runtime: **Google Antigravity** (Windows PowerShell 5.1, local venv at `.\venv\Scripts\python.exe`)

Harness root: `.agent-harness`
Artifact root: `tooling/agent-harness`

Resolve both paths relative to the project root, not the current shell directory.
Use harness root for harness instructions.
Use artifact root for specs, plans, tasks, research, QA, audits, and completion reports.

Do not create root-level `specs/`, `tasks/`, `plans/`, `qa/`, `research/`, `audits/`, or `completion/`.

For workflows, load only the relevant agent definition from:

`.agent-harness/agents/`

Load the agent definition matching the requested workflow.

Available workflow agent definitions:

- `create-spec.md`
- `review-spec.md`
- `update-spec.md`
- `implement-spec.md`
- `research-spec.md`
- `code-task.md`
- `review-task.md`
- `audit-spec.md`

## Antigravity Entry Points

- Workspace rule: `.agents/rules/harness.md`
- Slash-invocable workflow skills: `.agents/skills/harness-*/SKILL.md`
  - `/harness-spec-create` → `create-spec.md`
  - `/harness-spec-review` → `review-spec.md`
  - `/harness-spec-update` → `update-spec.md`
  - `/harness-spec-approve` → `create-spec.md` (explicit approval only: `Draft → Approved`)
  - `/harness-research` → `research-spec.md`
  - `/harness-implement` → `implement-spec.md`
  - `/harness-code-task` → `code-task.md`
  - `/harness-review-task` → `review-task.md`
  - `/harness-audit` → `audit-spec.md`

Natural-language requests (`harness spec create ...`, `harness spec approve <id>`, `harness implement spec:<id>`, etc.) map to the same definitions below.

## Required Role Boundaries

Each harness workflow must run under exactly one active role.

When another predefined role is required, the active role must spawn an independent Antigravity subagent (`define_subagent` + `invoke_subagent`) or hand off to that role.

Do not perform another predefined role’s work without spawning or handing off.

The spec-implementer coordinates work. It does not write production code, perform task QA, or perform final audit.

## Workflow Agent Map

- Spec creation, revision, or explicit approval → `create-spec.md`
- Spec review → `review-spec.md`
- Spec update → `update-spec.md`
- Research → `research-spec.md`
- Implementation orchestration → `implement-spec.md`
- Task coding → `code-task.md`
- Task QA → `review-task.md`
- Spec audit → `audit-spec.md`

For each workflow, load the matching definition, the state machine (`.agent-harness/state/state-machine.md`), and the
skills assigned to that role in `.agent-harness/skills/skill-assignment.md`.
When delegating via Antigravity subagents, provide the subagent with its definition path, the relevant skill
and state instructions, and the input and expected output artifact paths.
On explicit approval of a reviewed draft, use `create-spec.md` to record the
approval and change the spec status to Approved; do not approve implicitly.

## Spawn-Only Delegation Rule

Required predefined agents must not be substituted by the active role.

In Antigravity, the `spec-implementer` spawns independent roles (`spec-researcher`, `task-coder`, `qa-reviewer`, `spec-auditor`) using `define_subagent` and `invoke_subagent` so each role executes in its own isolated conversation context.

If spawning is unavailable or fails in the active runtime, stop and report the required handoff.

Do not continue by saying the current session must take on the missing role.

## Boundary Failure Rule

If you are about to say “I need to do this myself because no separate agent is available,” stop.

Instead report:

- active role
- required role
- required agent file
- input artifact
- expected output artifact
- next user command or handoff needed

Wait for the user's next harness command.
