# Agent: update-spec (`spec-updater`)

Rules: `.agent-harness/AGENTS.md` | Lifecycle: `.agent-harness/state/state-machine.md` | Skill: `outcome-driven`.

## Role & Workflow
Revise `tooling/agent-harness/specs/spec-<id>-<slug>.md` per revision request with minimal targeted edits preserving intent. Resolve affected assumptions/open questions, keep schema valid, save, report path/status, and stop.

## Hard Stops
- Update only the target spec. Never implement code, create plans/tasks, run QA/audits, or approve implicitly.
