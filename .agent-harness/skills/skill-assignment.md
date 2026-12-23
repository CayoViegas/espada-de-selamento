# Skill Assignment

Maps `.agent-harness/skills/<name>/SKILL.md` to roles. Global rules: `.agent-harness/AGENTS.md`.

## Loading Rules
- **Minimal Loading**: Load only role skills + applicable context skills (never blindly load all 9). Subagents load only skills listed in their brief.
- Skills never override the spec or sandbox limits.

## Default Role Skills
| Role | Skills |
| --- | --- |
| `spec-creator`, `spec-reviewer`, `spec-updater` | `outcome-driven` |
| `spec-implementer` | `outcome-driven`, `repo-awareness`, `sandbox-awareness` |
| `spec-researcher` | `repo-awareness`, `sandbox-awareness`, `dependency-minimization` |
| `task-coder` (code/tests) | `tdd`, `minimal-code`, `outcome-driven`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization` (+ `repo-awareness` if needed) |
| `task-coder` (docs/harness) | `minimal-code`, `outcome-driven`, `sandbox-awareness` |
| `qa-reviewer` | `outcome-driven`, `sandbox-awareness`, `human-verification-loop` (+ `repo-awareness` if needed) |
| `spec-auditor` | `outcome-driven`, `repo-awareness` |

## Context Skills (only when applicable)
- `python-style`: editing/reviewing `.py` files.
- `pygame-architecture`: editing/reviewing `main.py` or `src/`.

## Precedence (record any Spec/Sandbox vs. Skill conflict)
`Spec > State machine > Agent contract > Sandbox > Assigned skills > Repo conventions > Style`
