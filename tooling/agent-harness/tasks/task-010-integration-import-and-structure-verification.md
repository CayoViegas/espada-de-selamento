# Task — `task-010`

## Metadata

- **Task ID**: `task-010`
- **Title**: Add cross-cutting structural/import verification tests and verify full regression suite
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Plan**: `tooling/agent-harness/plans/plan-001-modular-codebase-refactoring.md`
- **Research**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-010-integration-import-and-structure-verification.md` (`PASS`)
- **Depends On**: `task-002`, `task-003`, `task-004`, `task-005`, `task-006`, `task-007`, `task-008`, `task-009`
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture`

## Scope (Allowed Files)

- Create: `tests/test_project_structure_and_imports.py`
- Fix any minor stray import, missing `__init__.py`, or leftover unmigrated file discovered across `main.py`, `src/`, or `tests/` during full integration checks.

## Acceptance Criteria

1. `tests/test_project_structure_and_imports.py` verifies:
   - `assets/` directory exists at repo root without adding real media assets (AC 1 / Non-Goals);
   - Legacy root directories `core/`, `shared/`, `stages/` do NOT exist (AC 1);
   - All populated categories under `src/` (`core`, `states`, `shared`, `entities`, `systems`, `scenes`) exist and contain real Python modules (no artificial empty folders);
   - Every stage-specific module under `src/entities/`, `src/systems/`, `src/scenes/` carries unambiguous phase ownership in both its subpackage and filename prefix (AC 2);
   - Every `.py` module under `src/` and root `main.py` imports cleanly via `importlib.import_module` without circular import errors or runtime initialization failures (AC 6);
   - Full headless `Engine` bootstrap + switching across all 8 stages (`lobby`, `stage_01`..`stage_06`, `secret_02`) works cleanly end-to-end.
2. Does NOT add any rigid numeric line-count assertion or gate (AC 9).
3. Full test discovery `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` passes 100% with `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'`.


## Implementation Summary

- Created `tests/test_project_structure_and_imports.py` (7 `unittest` test cases across 4 test classes):
  - `TestRepositoryLayoutAndAssets`:
    - `test_assets_directory_exists_without_media_assets`: verifies `assets/` and `assets/.gitkeep` exist with zero media assets (`.png`, `.jpg`, `.jpeg`, `.bmp`, `.gif`, `.webp`, `.wav`, `.ogg`, `.mp3`, `.flac`, `.ttf`, `.otf`, `.woff`, `.woff2`) and no extra files beyond `.gitkeep`.
    - `test_legacy_root_directories_are_removed`: verifies root `core/`, `shared/`, and `stages/` do not exist.
    - `test_src_contains_all_six_populated_categories_without_empty_folders`: verifies exact 6 top-level categories under `src/` (`core`, `states`, `shared`, `entities`, `systems`, `scenes`), every directory under `src/` contains `__init__.py`, and every directory contains at least one real non-`__init__.py` Python module.
  - `TestStageOwnershipNaming`:
    - `test_stage_specific_modules_carry_subpackage_and_filename_prefix`: verifies every non-`__init__.py` module under `src/entities/`, `src/systems/`, and `src/scenes/` sits inside a recognized stage subpackage and carries its unambiguous filename prefix (`lobby_`, `stage_01_`, `stage_02_`, `stage_03_`, `stage_04_`, `stage_05_`, `stage_06_`, `secret_02_`), with no ungrouped loose modules.
  - `TestCleanImportsAndAcyclicGraph`:
    - `test_every_src_module_and_main_imports_cleanly`: discovers all 92 `.py` files (`main.py` + `src/**/*.py`, including 61 non-`__init__.py` production modules and 31 `__init__.py` markers) and imports every one cleanly via `importlib.import_module` with zero `PYTHONPATH` hacks.
    - `test_import_graph_is_acyclic_with_no_cross_stage_or_legacy_imports`: parses the AST of all 92 files and verifies zero legacy root imports (`core`, `shared`, `stages`), zero circular imports (DFS cycle check), and zero cross-stage imports.
  - `TestEngineEndToEndAllStages`:
    - `test_engine_bootstrap_and_full_cycle_across_all_eight_stages`: bootstraps headless `Engine`, verifies all 8 registered stages (`lobby`, `stage_01`..`stage_06`, `secret_02`) subclass `BaseStage`, exercises `switch_to`/`enter`, synthetic `handle_event`, `input_manager.process_events`, `update(1/60)`, `draw(internal_surface)`, and `_render_to_window()` across all 8 stages, and validates fade transition back to `lobby`.
- No rigid numeric line-count assertion or gate added (AC 9 preserved).
- Full cross-codebase audit found zero stray files, zero missing `__init__.py` files, zero legacy root imports, zero circular imports, and zero cross-stage imports across `main.py`, `src/`, and `tests/`.

## Changed Files

- Created: `tests/test_project_structure_and_imports.py`
- Updated: `tooling/agent-harness/tasks/task-010-integration-import-and-structure-verification.md`

## Full Module Inventory Summary

- **Root entrypoint**: `main.py` (1 module)
- **Root assets placeholder**: `assets/.gitkeep` (no media assets)
- **`src/` production modules** (60 non-`__init__.py` modules + 31 `__init__.py` package markers = 91 files under `src/`, 92 total with `main.py`):
  - `src/core/` (5): `base_stage.py`, `constants.py`, `engine.py`, `input_manager.py`, `scene_manager.py`
  - `src/states/` (1): `game_state.py`
  - `src/shared/` (2): `fx/effects.py`, `ui/text_renderer.py`
  - `src/entities/` (17):
    - `lobby/`: `lobby_pedestal.py`
    - `secret_02_shifter/`: `secret_02_module.py`
    - `stage_01_sword/`: `stage_01_enemies.py`, `stage_01_objects.py`
    - `stage_02_timing/`: `stage_02_boss.py`
    - `stage_03_bomber/`: `stage_03_enemies.py`, `stage_03_items.py`
    - `stage_04_castlevania/`: `stage_04_boss.py`, `stage_04_enemies.py`, `stage_04_pickups.py`, `stage_04_player.py`
    - `stage_05_pong/`: `stage_05_boss.py`, `stage_05_projectiles.py`
    - `stage_06_tower_defense/`: `stage_06_drones.py`, `stage_06_drops.py`, `stage_06_enemies.py`, `stage_06_turrets.py`
  - `src/systems/` (10):
    - `secret_02_shifter/`: `secret_02_shifter_system.py`
    - `stage_01_sword/`: `stage_01_room_generator.py`
    - `stage_03_bomber/`: `stage_03_bomb_system.py`, `stage_03_glade_maps.py`
    - `stage_04_castlevania/`: `stage_04_citadel_map.py`, `stage_04_combat.py`, `stage_04_player_combo.py`
    - `stage_05_pong/`: `stage_05_rally_system.py`
    - `stage_06_tower_defense/`: `stage_06_combat.py`, `stage_06_wave_director.py`
  - `src/scenes/` (25):
    - `lobby/`: `lobby_renderer.py`, `lobby_stage.py`
    - `secret_02_shifter/`: `secret_02_renderer.py`, `secret_02_scene.py`
    - `stage_01_sword/`: `stage_01_renderer.py`, `stage_01_scene.py`
    - `stage_02_timing/`: `stage_02_boss_renderer.py`, `stage_02_hud.py`, `stage_02_renderer.py`, `stage_02_scene.py`
    - `stage_03_bomber/`: `stage_03_hud.py`, `stage_03_renderer.py`, `stage_03_scene.py`
    - `stage_04_castlevania/`: `stage_04_boss_renderer.py`, `stage_04_hud.py`, `stage_04_player_renderer.py`, `stage_04_renderer.py`, `stage_04_scene.py`
    - `stage_05_pong/`: `stage_05_boss_renderer.py`, `stage_05_hud.py`, `stage_05_renderer.py`, `stage_05_scene.py`
    - `stage_06_tower_defense/`: `stage_06_hud.py`, `stage_06_renderer.py`, `stage_06_scene.py`
- **Test suite under `tests/`** (11 test modules + `helpers.py` + `__init__.py` = 160 automated tests):
  - `test_core_engine.py` (12)
  - `test_lobby.py` (16)
  - `test_project_structure_and_imports.py` (7)
  - `test_secret_02_shifter.py` (12)
  - `test_shared_utilities.py` (3)
  - `test_stage_01_sword.py` (15)
  - `test_stage_02_timing.py` (13)
  - `test_stage_03_bomber.py` (20)
  - `test_stage_04_castlevania.py` (21)
  - `test_stage_05_pong.py` (24)
  - `test_stage_06_tower_defense.py` (17)

## Verification

### Automated Verification (Verified — Headless Sandbox)

1. New structural & import verification suite:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_project_structure_and_imports -v`
   - Result: `Ran 7 tests in 0.761s` — `OK` (exit code `0`)
2. Full regression test suite:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`
   - Result: `Ran 160 tests in 1.106s` — `OK` (exit code `0`)
3. Direct `main.py` `Engine` bootstrap (no `PYTHONPATH`):
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -c "import main; e = main.Engine(); print(sorted(e.scene_manager.stages.keys()))"`
   - Result: `['lobby', 'secret_02', 'stage_01', 'stage_02', 'stage_03', 'stage_04', 'stage_05', 'stage_06']` (exit code `0`)

### Manual Interactive Verification (Not Verified in Sandbox — User Action Required)

- Run `.\venv\Scripts\python.exe main.py` in a desktop session to confirm live window rendering, letterboxing, input feel, and interactive transitions across the lobby and playable stages (`stage_01`..`stage_06`, `secret_02`), plus `ESC` (return to lobby) and `R` (restart stage).
