---
trigger: always_on
---

# Spec-driven harness (A Espada de Selamento)

On `/harness-*` skills or natural-language `harness ...` requests, read `.agent-harness/AGENTS.md` from the project root and follow its minimal-loading rules, Lite vs. Standard/Full tiers, role boundaries, and Antigravity subagent delegation (`define_subagent` / `invoke_subagent`).

- Treat `harness ...` as natural language, not a shell command.
- Write runtime artifacts strictly under `tooling/agent-harness/`.
- Ignore for unrelated requests.

## Antigravity specifics
- **Subagents**: define each delegated role once (`define_subagent`, `EnableWriteTools: true`) and run it via `invoke_subagent` (`Workspace: "inherit"`); return QA findings with `send_message` or a new invocation. Wait reactively (no polling).
- **Models**: `inherit` for complex coding and critical audits; optional `flash`/`flash_lite` for small mechanical checks.
- **Sandbox**: no network access by default; commands outside the sandbox need explicit approval; no interactive display.
