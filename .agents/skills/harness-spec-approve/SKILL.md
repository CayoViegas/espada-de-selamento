---
name: harness-spec-approve
description: Explicitly approve a reviewed Draft harness specification, transitioning its status from Draft to Approved.
---

Read `.agent-harness/AGENTS.md`, `.agent-harness/agents/create-spec.md`, and
`.agent-harness/state/state-machine.md` from the project root.

Verify that the target specification under `tooling/agent-harness/specs/` is
approval-ready (no missing required sections, unresolved material assumptions,
or incomplete required research). If ready, record the user's explicit approval
and update the spec status from `Draft` to `Approved`, then stop without
creating plans or writing code. If not ready, report the blocking items and
keep the spec in `Draft`.
