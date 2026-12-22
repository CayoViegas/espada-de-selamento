# Implementation Plan — `spec-002`

## Metadata

- **Plan ID**: `plan-002`
- **Target Spec**: `tooling/agent-harness/specs/spec-002-secret-02-seal-reward.md`
- **Spec Status**: `Complete`
- **Plan Status**: `Complete`
- **Owner**: `spec-implementer`

## Scope Summary

Deliver `spec-002` with minimal, TDD-verified changes:
1. Grant the `"secret_02"` seal idempotently via `game_state.collect_seal("secret_02")` when the player reaches the unlocked exit portal of *O Hipercubo Fraturado* (`has_key == True`), preserving `GameState.TOTAL_SEALS = 7` and `flags["secret_02_cleared"] = True`.
2. Update the `secret_02` victory banner in `src/scenes/secret_02_shifter/secret_02_renderer.py` to explicitly confirm the seal was earned while keeping `[ESC]` and `[R]` hints clear and well-fitted within `640×360`.
3. Update `tests/test_secret_02_shifter.py` (and verify lobby/full regression suite) so all tests pass 100% headlessly under `.\venv\Scripts\python.exe`.

## Research Assessment

No separate `spec-researcher` pass is required: all target modules (`src/systems/secret_02_shifter/secret_02_shifter_system.py`, `src/scenes/secret_02_shifter/secret_02_renderer.py`, `src/states/game_state.py`, `src/scenes/lobby/lobby_renderer.py`, `tests/test_secret_02_shifter.py`) are already modular and well-understood.

## Task Breakdown

- `task-011` (`tooling/agent-harness/tasks/task-011-secret-02-seal-reward.md`): Implement `"secret_02"` seal reward on unlocked exit portal, update victory banner text, and update/expand `tests/test_secret_02_shifter.py` (verifying seal grant, locked-portal non-grant, replay idempotency, `TOTAL_SEALS == 7`, and victory banner rendering).

## Spawn Log

| Step | Role | Agent File | Input Artifact | Expected Output Artifact | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | `task-coder` | `.agent-harness/agents/code-task.md` | `task-011-secret-02-seal-reward.md` | Updated code/tests + `task-011` (`QA`) | Complete |
| 2 | `qa-reviewer` | `.agent-harness/agents/review-task.md` | `task-011-secret-02-seal-reward.md` | `qa-task-011-secret-02-seal-reward.md` (`PASS`) | Complete |
| 3 | `spec-auditor` | `.agent-harness/agents/audit-spec.md` | `spec-002`, `plan-002`, `task-011`, `qa-task-011` | `audit-spec-002-secret-02-seal-reward.md` (`PASS`) | Complete |
