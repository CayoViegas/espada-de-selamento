---
trigger: always_on
---

# Spec-driven harness (A Espada de Selamento)

On `/harness-*` skills or natural-language `harness ...` requests, read `.agent-harness/AGENTS.md` from the project root and follow its minimal-loading rules, Lite vs. Standard/Full tiers, role boundaries, and Antigravity subagent delegation (`define_subagent` / `invoke_subagent`).

- Treat `harness ...` as natural language, not a shell command.
- Write runtime artifacts strictly under `tooling/agent-harness/`.
- Ignore for unrelated requests.
