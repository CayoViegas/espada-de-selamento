---
name: harness-implement
description: Orchestrate implementation of an approved harness specification with independent Antigravity subagents.
---

Read `.agent-harness/AGENTS.md`, `.agent-harness/agents/implement-spec.md`,
`.agent-harness/state/state-machine.md`, and
`.agent-harness/skills/skill-assignment.md` from the project root.

Follow those instructions for the approved spec identified by the user. Spawn
independent roles (`spec-researcher`, `task-coder`, `qa-reviewer`,
`spec-auditor`) via Antigravity's `define_subagent` and `invoke_subagent`
tools. Never write production code, perform QA, or perform final audit inside
the orchestrator role; if subagent spawning fails or is unavailable, stop and
provide a handoff.
