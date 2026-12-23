# Implementation Plan: spec-004 — Otimização de Tokens da Agent Harness

## Spec Reference
- `tooling/agent-harness/specs/spec-004-harness-token-optimization.md`

## Baseline Measurement
- `.agent-harness/`: **20 files, 43,259 bytes, 1,136 lines** (target: `>= 35%` reduction → `<= 28,118` bytes).

## Task Graph
1. **task-004-01** (`Complete`): Deduplicate and compact `.agent-harness/` (`AGENTS.md`, `state/state-machine.md`, `skills/skill-assignment.md`, `agents/*.md`, `skills/*/SKILL.md`), introducing **Lite** vs. **Standard/Full** complexity tiers, minimal role loading, compact artifact rules, targeted vs. full test strategy, and subagent briefing/model guidance.
2. **task-004-02** (`Complete`, depends on `004-01`): Align `.agents/rules/harness.md`, `.agents/skills/harness-*/SKILL.md`, and `README HARNESS.md` with the optimized harness, verify zero broken references, and confirm full game test suite passes (`211/211`).

## Spawn Log
| Role | Agent File | Input Artifact | Expected Output Artifact | Status |
| :--- | :--- | :--- | :--- | :--- |
| `task-coder` | `.agent-harness/agents/code-task.md` | `task-004-01` | `task-004-01` (`QA`) | Complete |
| `qa-reviewer` | `.agent-harness/agents/review-task.md` | `task-004-01` | `qa-task-004-01` | Pass |
| `task-coder` | `.agent-harness/agents/code-task.md` | `task-004-02` | `task-004-02` (`QA`) | Complete (after 1 QA rework) |
| `qa-reviewer` | `.agent-harness/agents/review-task.md` | `task-004-02` | `qa-task-004-02` | Pass |
| `spec-auditor` | `.agent-harness/agents/audit-spec.md` | `spec-004` + plan + tasks + QAs | `audit-spec-004-harness-token-optimization.md` | Pass |
