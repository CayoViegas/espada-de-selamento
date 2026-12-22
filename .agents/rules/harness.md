---
trigger: always_on
---

# Spec-driven harness (A Espada de Selamento)

When the user invokes a `/harness-*` skill or requests a `harness` workflow in
natural language, read `.agent-harness/AGENTS.md` from the project root and
follow its role boundaries, workflow-agent map, state machine, and Antigravity
subagent delegation rules (`define_subagent` / `invoke_subagent`).

- Treat `harness ...` as a natural-language request, not a shell command.
- Write all harness runtime artifacts strictly under `tooling/agent-harness/`.
- Do not apply harness workflows to unrelated requests.
