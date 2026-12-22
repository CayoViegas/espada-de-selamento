# Implementation Plan — `spec-001`

## Metadata

- **Plan ID**: `plan-001`
- **Target Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Spec Status**: `Complete`
- **Plan Status**: `Complete`
- **Research Reference**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md` (`Complete`)
- **Owner**: `spec-implementer`

## Architecture & Taxonomy Decisions (from `research-001`)

- **Root layout**: `main.py`, `assets/.gitkeep`, `src/` (regular Python package via `src/__init__.py` so `.\venv\Scripts\python.exe main.py` and `unittest discover` resolve `src.*` natively without `PYTHONPATH`), and `tests/`.
- **6 populated categories under `src/`**: `core/`, `states/`, `shared/`, `entities/`, `systems/`, `scenes/`. Zero artificial empty folders.
- **Double phase ownership identification (AC 2)**: Every stage-specific file carries both its stage subpackage and filename prefix (`stage_03_enemies.py`, `stage_04_enemies.py`, `stage_06_enemies.py`, `lobby_pedestal.py`, `secret_02_module.py`, etc.).
- **Acyclic DAG**: `core/states/shared` → `entities` → `systems` → `scenes/*_renderer,hud` → `scenes/*_scene` → `core/engine` ← `main.py`.
- **Legacy removal**: `core/`, `shared/`, `stages/` at repo root are cleanly removed in Wave 1 after migration into `src/`.
- **Audit Justification for Cohesive Single-Responsibility Files Kept Intact (AC 4 / NB-04)**:
  - `main.py` (12L), `src/core/*` (34–113L), `src/states/game_state.py` (41L), `src/shared/*` (56–95L) — already compact and single-responsibility.
  - `stage_01_room_generator.py` (173L), `stage_02_hud.py` (163L) — single cohesive responsibility.
  - `stage_03_enemies.py` (335L) — cohesive 2-enemy grid hierarchy (`GridEnemy`, `PatrolBeetle`, `EchoStalker`).
  - `stage_03_glade_maps.py` (367L) & `stage_04_citadel_map.py` (390L) — indivisible static level/map data + deterministic builder.

## Recorded Spec vs Skill Conflict

- `.agent-harness/skills/pygame-architecture/SKILL.md` references legacy root paths (`core/`, `shared/`, `stages/`). Per `skill-assignment.md`, `spec-001` takes precedence and `.agent-harness/` is out of scope (`Non Goals #6`).

## Task Breakdown & Waves

### Wave 1 — Foundation (Sequential, blocks Waves 2–3)
- `task-001` (`tooling/agent-harness/tasks/task-001-foundation-src-assets-migration.md`): Create `assets/.gitkeep`, `src/` package taxonomy (`core/`, `states/`, `shared/`, `entities/__init__.py`, `systems/__init__.py`, `scenes/`), migrate all existing modules into `src/` with frozen stage scene entrypoints, update `main.py` and `src/core/engine.py`, remove legacy root `core/`, `shared/`, `stages/`, and create `tests/helpers.py`, `tests/test_core_engine.py`, and `tests/test_shared_utilities.py`.

### Wave 2 — Stage Decomposition Batch A (Parallelizable — disjoint file scopes)
- `task-002` (`tooling/agent-harness/tasks/task-002-refactor-lobby.md`): Decompose `lobby` (`lobby_pedestal`, `lobby_renderer`, `lobby_stage`) + `tests/test_lobby.py`.
- `task-003` (`tooling/agent-harness/tasks/task-003-refactor-stage-01-sword.md`): Decompose `stage_01_sword` (eliminate circular import; `stage_01_objects`, `stage_01_enemies`, `stage_01_room_generator`, `stage_01_renderer`, `stage_01_scene`) + `tests/test_stage_01_sword.py`.
- `task-004` (`tooling/agent-harness/tasks/task-004-refactor-stage-02-timing.md`): Decompose `stage_02_timing` (`stage_02_boss`, `stage_02_boss_renderer`, `stage_02_renderer`, `stage_02_hud`, `stage_02_scene`) + `tests/test_stage_02_timing.py`.
- `task-005` (`tooling/agent-harness/tasks/task-005-refactor-secret-02-shifter.md`): Decompose `secret_02_shifter` (`secret_02_module`, `secret_02_shifter_system`, `secret_02_renderer`, `secret_02_scene`) + `tests/test_secret_02_shifter.py`.

### Wave 3 — Stage Decomposition Batch B (Parallelizable — disjoint file scopes)
- `task-006` (`tooling/agent-harness/tasks/task-006-refactor-stage-03-bomber.md`): Decompose `stage_03_bomber` (`stage_03_items`, `stage_03_enemies`, `stage_03_glade_maps`, `stage_03_bomb_system`, `stage_03_renderer`, `stage_03_hud`, `stage_03_scene`) + `tests/test_stage_03_bomber.py`.
- `task-007` (`tooling/agent-harness/tasks/task-007-refactor-stage-04-castlevania.md`): Decompose `stage_04_castlevania` (`stage_04_player`, `stage_04_player_combo`, `stage_04_player_renderer`, `stage_04_enemies`, `stage_04_pickups`, `stage_04_boss`, `stage_04_boss_renderer`, `stage_04_citadel_map`, `stage_04_combat`, `stage_04_renderer`, `stage_04_hud`, `stage_04_scene`) + `tests/test_stage_04_castlevania.py`.
- `task-008` (`tooling/agent-harness/tasks/task-008-refactor-stage-05-pong.md`): Decompose `stage_05_pong` (`stage_05_projectiles`, `stage_05_boss`, `stage_05_boss_renderer`, `stage_05_rally_system`, `stage_05_renderer`, `stage_05_hud`, `stage_05_scene`) + `tests/test_stage_05_pong.py`.
- `task-009` (`tooling/agent-harness/tasks/task-009-refactor-stage-06-tower-defense.md`): Decompose `stage_06_tower_defense` (`stage_06_turrets`, `stage_06_drones`, `stage_06_enemies`, `stage_06_drops`, `stage_06_wave_director`, `stage_06_combat`, `stage_06_renderer`, `stage_06_hud`, `stage_06_scene`) + `tests/test_stage_06_tower_defense.py`.

### Wave 4 — Cross-Cutting Structural & Full Suite Verification (Sequential)
- `task-010` (`tooling/agent-harness/tasks/task-010-integration-import-and-structure-verification.md`): Add `tests/test_project_structure_and_imports.py` verifying clean acyclic imports of every module under `src/` and `main.py`, absence of legacy root directories, `assets/` readiness, zero rigid line-count gates, and full passing `unittest discover` run.

### Wave 5 — Independent Audit & Completion
- Spawn `spec-auditor` → `tooling/agent-harness/audits/audit-spec-001-modular-codebase-refactoring.md`
- Write completion report → `tooling/agent-harness/completion/completion-001-modular-codebase-refactoring.md`

## Spawn Log

| Step | Role | Agent File | Input Artifact | Expected Output Artifact | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | `spec-researcher` | `.agent-harness/agents/research-spec.md` | `research-001-codebase-architecture-audit.md` | `research-001-codebase-architecture-audit.md` (`Complete`) | Complete |
| 2 | `task-coder` | `.agent-harness/agents/code-task.md` | `task-001-foundation-src-assets-migration.md` | Migrated `src/` + `assets/` + core/shared tests (`QA`) | Complete |
| 3 | `qa-reviewer` | `.agent-harness/agents/review-task.md` | `task-001-foundation-src-assets-migration.md` | `qa-task-001-foundation-src-assets-migration.md` (`PASS`) | Complete |
| 4 | `task-coder` (x4 parallel) | `.agent-harness/agents/code-task.md` | `task-002`..`task-005` | Refactored `lobby`, `stage_01`, `stage_02`, `secret_02` + tests | Complete |
| 5 | `qa-reviewer` (x4 parallel) | `.agent-harness/agents/review-task.md` | `task-002`..`task-005` | `qa-task-002`..`qa-task-005` (`PASS` x4) | Complete |
| 6 | `task-coder` (x4 parallel) | `.agent-harness/agents/code-task.md` | `task-006`..`task-009` | Refactored `stage_03`..`stage_06` + tests | Complete |
| 7 | `qa-reviewer` (x4 parallel) | `.agent-harness/agents/review-task.md` | `task-006`..`task-009` | `qa-task-006`..`qa-task-009` (`PASS` x4) | Complete |
| 8 | `task-coder` | `.agent-harness/agents/code-task.md` | `task-010-integration-import-and-structure-verification.md` | `tests/test_project_structure_and_imports.py` + full suite green | Complete |
| 9 | `qa-reviewer` | `.agent-harness/agents/review-task.md` | `task-010-integration-import-and-structure-verification.md` | `qa-task-010-integration-import-and-structure-verification.md` (`PASS`) | Complete |
| 10 | `spec-auditor` | `.agent-harness/agents/audit-spec.md` | `spec-001`, `plan-001`, `research-001`, `task-001`..`task-010`, `qa-task-001`..`qa-task-010` | `audit-spec-001-modular-codebase-refactoring.md` (`PASS`) | Complete |
