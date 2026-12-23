# Implementation Plan: spec-003 — Stage 07 Caverna do Vazio (Demo & Extensible Foundation)

## Spec Reference
- `tooling/agent-harness/specs/spec-003-stage-07-void-cave-demo.md`

## Strategy
Build Stage 07 (`stage_07_void_cave`) as a clean, data-driven vertical slice of **A Espada de Selamento** using existing repository conventions (`src/{entities,systems,scenes}/stage_07_void_cave/stage_07_*.py`), declarative JSON data under `data/stage_07_void_cave/` (preserving `assets/.gitkeep` untouched as required by `tests/test_project_structure_and_imports.py`), and headless-verifiable `unittest` coverage.

## Task Graph
1. **task-003-01** (`Complete`): Data-driven content JSONs (`data/stage_07_void_cave/`), media/audio fallback loader, and Stage 07 entity/state models (`src/entities/stage_07_void_cave/stage_07_models.py`, `src/systems/stage_07_void_cave/stage_07_content_loader.py`, `stage_07_media.py`).
2. **task-003-02** (`Complete`, depends on `003-01`, executed in parallel with `003-03`): Surgical turn-based combat engine, functional damage/afflictions, attrition pair (Hunger + Void Mind/Torch), and Coin Flip + Lucky Coin (`stage_07_combat.py`, `stage_07_survival.py`).
3. **task-003-03** (`Complete`, depends on `003-01`, executed in parallel with `003-02`): Top-down Void Cave exploration, placeable Bear Trap mutilating Pursuer legs pre-combat, non-violent bait distraction + branching dialogue bypass, risk shrine coin-flip, and Altar seal claim (`stage_07_exploration.py`, `stage_07_dialogue.py`).
4. **task-003-04** (`Complete`, depends on `003-02` & `003-03`): `Stage07VoidCave` scene, retro dark-fantasy cosmic renderer & HUD, Lobby/Engine integration, structural test registration, end-to-end tests, and `README.md` update.
5. **task-003-05** (`Complete`, revision delta): Update `GameState.TOTAL_SEALS` from `7` to `8` so the Lobby HUD displays `/8` Cosmic Seals (`stage_01`–`stage_07` + `secret_02`), and update affected tests.

## Spawn Log
| Role | Agent File | Input Artifact | Expected Output Artifact | Status |
| :--- | :--- | :--- | :--- | :--- |
| `task-coder` | `.agent-harness/agents/code-task.md` | `task-003-01` | `task-003-01` (`QA`) | Complete |
| `qa-reviewer` | `.agent-harness/agents/review-task.md` | `task-003-01` | `qa-task-003-01` | Pass |
| `task-coder` | `.agent-harness/agents/code-task.md` | `task-003-02` | `task-003-02` (`QA`) | Complete |
| `task-coder` | `.agent-harness/agents/code-task.md` | `task-003-03` | `task-003-03` (`QA`) | Complete |
| `qa-reviewer` | `.agent-harness/agents/review-task.md` | `task-003-02` | `qa-task-003-02` | Pass |
| `qa-reviewer` | `.agent-harness/agents/review-task.md` | `task-003-03` | `qa-task-003-03` | Pass |
| `task-coder` | `.agent-harness/agents/code-task.md` | `task-003-04` | `task-003-04` (`QA`) | Complete |
| `qa-reviewer` | `.agent-harness/agents/review-task.md` | `task-003-04` | `qa-task-003-04` | Pass |
| `spec-auditor` | `.agent-harness/agents/audit-spec.md` | `spec-003` + plan + tasks + QAs | `audit-spec-003-stage-07-void-cave-demo.md` | Pass (v1) |
| `task-coder` | `.agent-harness/agents/code-task.md` | `task-003-05` | `task-003-05` (`QA`) | Complete |
| `qa-reviewer` | `.agent-harness/agents/review-task.md` | `task-003-05` | `qa-task-003-05` | Pass |
| `spec-auditor` | `.agent-harness/agents/audit-spec.md` | `spec-003` + plan + tasks + QAs (v2) | `audit-spec-003-stage-07-void-cave-demo.md` | Pass (v2) |
