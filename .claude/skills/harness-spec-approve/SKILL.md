---
name: harness-spec-approve
description: Explicitly approve a reviewed Draft harness specification, transitioning its status from Draft to Approved.
disable-model-invocation: true
---

Read `.agent-harness/AGENTS.md` and `.agent-harness/agents/create-spec.md` from the project root (plus `.agent-harness/state/state-machine.md` if needed).

Verify the target spec under `tooling/agent-harness/specs/` is approval-ready. If ready, record explicit user approval, transition `Draft → Approved`, and stop without planning or coding; otherwise report blockers and keep `Draft`.

User input: $ARGUMENTS
