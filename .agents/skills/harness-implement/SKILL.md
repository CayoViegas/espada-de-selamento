---
name: harness-implement
description: Orchestrate implementation of an approved harness specification with independent Antigravity subagents.
---

Read `.agent-harness/AGENTS.md`, `.agent-harness/agents/implement-spec.md`, `.agent-harness/state/state-machine.md`, and `.agent-harness/skills/skill-assignment.md` from the project root.

Select the lowest fitting tier (**Lite** vs. **Standard/Full**, honoring user overrides) and spawn independent subagents (`define_subagent` / `invoke_subagent`) with compact self-contained briefs and minimal skills. Never write production code, perform QA, or perform final audit in the orchestrator role; stop with a handoff if spawning fails.
