# Task — `task-001`

## Metadata

- **Task ID**: `task-001`
- **Title**: Scaffold `assets/` + `src/` taxonomy, migrate core/states/shared and stage entrypoints, remove legacy root packages, and add core/shared `unittest` suite
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Plan**: `tooling/agent-harness/plans/plan-001-modular-codebase-refactoring.md`
- **Research**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-001-foundation-src-assets-migration.md` (`PASS`)
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture` (note: `spec-001` overrides legacy root paths in `pygame-architecture`)

## Scope (Allowed Files)

- Create: `assets/.gitkeep`
- Create/Migrate under `src/`:
  - `src/__init__.py`
  - `src/core/` (`__init__.py`, `base_stage.py`, `constants.py`, `engine.py`, `input_manager.py`, `scene_manager.py`)
  - `src/states/` (`__init__.py`, `game_state.py`)
  - `src/shared/` (`__init__.py`, `fx/__init__.py`, `fx/effects.py`, `ui/__init__.py`, `ui/text_renderer.py`)
  - `src/entities/__init__.py`, `src/systems/__init__.py`, `src/scenes/__init__.py`
  - Initial stage migration into `src/scenes/<stage_slug>/` (with exact final entrypoint filenames so `src/core/engine.py` stays frozen during Waves 2–3):
    - `src/scenes/lobby/lobby_stage.py` (`LobbyStage`)
    - `src/scenes/stage_01_sword/stage_01_scene.py` (`Stage01Sword`) + `room_generator.py`
    - `src/scenes/stage_02_timing/stage_02_scene.py` (`Stage02Timing`) + `boss_dark_scythe.py`, `duel_hud.py`
    - `src/scenes/stage_03_bomber/stage_03_scene.py` (`Stage03Bomber`) + `enemies.py`, `glade_maps.py`
    - `src/scenes/stage_04_castlevania/stage_04_scene.py` (`Stage04Castlevania`) + `player_controller.py`, `enemies.py`, `boss_citadel.py`, `citadel_map.py`
    - `src/scenes/stage_05_pong/stage_05_scene.py` (`Stage05Pong`) + `boss_shadow_dragon.py`
    - `src/scenes/stage_06_tower_defense/stage_06_scene.py` (`Stage06TowerDefense`) + `defenses.py`, `enemies.py`
    - `src/scenes/secret_02_shifter/secret_02_scene.py` (`Secret02Shifter`)
    *(Each stage subpackage gets `__init__.py` and updated `src.*` imports; internal stage decomposition happens in Tasks 002–009, NOT here.)*
- Update: `main.py` (import `Engine` from `src.core.engine`)
- Remove legacy root directories after migration: `core/`, `shared/`, `stages/`
- Create tests: `tests/__init__.py`, `tests/helpers.py`, `tests/test_core_engine.py`, `tests/test_shared_utilities.py`

## Acceptance Criteria

1. `assets/.gitkeep` exists at repo root; no actual media/art/audio assets added.
2. `src/` is an importable Python package with `core/`, `states/`, `shared/`, `entities/`, `systems/`, `scenes/` and `main.py` runs/imports `src.core.engine.Engine` natively via `.\venv\Scripts\python.exe` without `PYTHONPATH` hacks.
3. Legacy root directories `core/`, `shared/`, and `stages/` are completely removed with zero stray/duplicate files.
4. `src/core/engine.py` registers all 8 stages (`lobby`, `stage_01`..`stage_06`, `secret_02`) pointing to their final `src.scenes.<stage_slug>.<stage_prefix>_{stage|scene}` modules.
5. `tests/helpers.py` provides reusable headless pygame initialization (`SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`) and offscreen surface / fake-input helpers for all downstream stage tests.
6. `tests/test_core_engine.py` and `tests/test_shared_utilities.py` thoroughly test `GameState`, `InputManager`, `SceneManager` (immediate + fade transitions), `Engine` (all 8 stages registered + headless smoke `enter`/`handle_event`/`update`/`draw` across all 8 stages), `ScreenShake`, `ParticleEmitter`, and `TextRenderer`, and pass 100% under `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`.
7. Zero behavioral regressions and zero rigid numeric line-count gates.

## Implementation Notes

- Keep stage internal code unmodified in this task except for updating imports from legacy `core.*`, `shared.*`, `stages.*` to `src.*`!
- Update this task file's Status to `QA` and append an Implementation Summary & Verification Evidence section when ready.

## Implementation Summary

Implemented the `task-001` foundation migration following TDD (Red → Green → Refactor) without decomposing internal stage modules (deferred to Tasks 002–009):

1. **Future assets directory**: Created `assets/.gitkeep` with no media assets added.
2. **`src/` package hierarchy**: Created explicit Python packages `src/`, `src/core/`, `src/states/`, `src/shared/` (`fx/`, `ui/`), `src/entities/`, `src/systems/`, and `src/scenes/` (plus `__init__.py` in all 8 stage subpackages).
3. **Core, state, and shared migration**:
   - Migrated `core/{constants,engine,input_manager,scene_manager}.py` and `stages/base_stage.py` to `src/core/`.
   - Migrated `core/game_state.py` to `src/states/game_state.py`.
   - Migrated `shared/fx/effects.py` and `shared/ui/text_renderer.py` to `src/shared/`.
   - Updated `src/core/engine.py` and `main.py` to use `src.*` imports cleanly without `PYTHONPATH` or `sys.path` modifications, registering all 8 stages at their final scene entrypoint module paths (`lobby_stage.py`, `stage_01_scene.py`..`stage_06_scene.py`, `secret_02_scene.py`).
4. **Stage entrypoint migration (internals untouched)**: Moved all 8 stage packages under `src/scenes/<stage_slug>/` with only legacy import statements (`core.*`, `shared.*`, `stages.*`) updated to `src.*`.
5. **Legacy cleanup**: Removed legacy root directories `core/`, `shared/`, and `stages/` cleanly after verifying zero remaining legacy imports.
6. **Automated `unittest` foundation**: Created `tests/__init__.py`, `tests/helpers.py`, `tests/test_core_engine.py`, and `tests/test_shared_utilities.py` covering repository structure, `GameState`, `InputManager`, `SceneManager` (immediate + fade transitions + unknown-stage guard), `Engine` registration and headless smoke (`enter`, `handle_event`, 5x `update(1/60)`, `draw(640x360)`, `_render_to_window`) across all 8 stages, `ScreenShake`, `ParticleEmitter`, and `TextRenderer`.

### Changed Files

- **Created**:
  - `assets/.gitkeep`
  - `src/__init__.py`, `src/core/__init__.py`, `src/states/__init__.py`, `src/shared/__init__.py`, `src/shared/fx/__init__.py`, `src/shared/ui/__init__.py`, `src/entities/__init__.py`, `src/systems/__init__.py`, `src/scenes/__init__.py`
  - `src/core/{base_stage,constants,engine,input_manager,scene_manager}.py`
  - `src/states/game_state.py`
  - `src/shared/fx/effects.py`, `src/shared/ui/text_renderer.py`
  - `src/scenes/lobby/{__init__,lobby_stage}.py`
  - `src/scenes/stage_01_sword/{__init__,stage_01_scene,room_generator}.py`
  - `src/scenes/stage_02_timing/{__init__,stage_02_scene,boss_dark_scythe,duel_hud}.py`
  - `src/scenes/stage_03_bomber/{__init__,stage_03_scene,enemies,glade_maps}.py`
  - `src/scenes/stage_04_castlevania/{__init__,stage_04_scene,player_controller,enemies,boss_citadel,citadel_map}.py`
  - `src/scenes/stage_05_pong/{__init__,stage_05_scene,boss_shadow_dragon}.py`
  - `src/scenes/stage_06_tower_defense/{__init__,stage_06_scene,defenses,enemies}.py`
  - `src/scenes/secret_02_shifter/{__init__,secret_02_scene}.py`
  - `tests/__init__.py`, `tests/helpers.py`, `tests/test_core_engine.py`, `tests/test_shared_utilities.py`
- **Modified**:
  - `main.py`
  - `tooling/agent-harness/tasks/task-001-foundation-src-assets-migration.md`
- **Removed**:
  - `core/`, `shared/`, `stages/`

## Verification Evidence

### Verified (Headless Automated Checks in Sandbox)

1. **TDD Red phase**: Executed `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` prior to migration → `Ran 15 tests in 0.131s — FAILED (failures=2, errors=13)` (missing `assets/`, legacy `core/` present, `ModuleNotFoundError: No module named 'src'`).
2. **Legacy import scan**: `Select-String -Path "main.py","src\**\*.py" -Pattern "^\s*(from|import)\s+(core|shared|stages)\b"` → 0 matches (exit code 0).
3. **Bytecode compilation**: `.\venv\Scripts\python.exe -m compileall -q main.py src tests` → exit code 0.
4. **Native `main.py` import & `Engine` boot without `PYTHONPATH`**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -c "import main; e = main.Engine(); print('STAGE:', e.scene_manager.current_stage_id, 'COUNT:', len(e.scene_manager.stages))"`
   - Output: `STAGE: lobby COUNT: 8` (exit code 0).
5. **Final `unittest` suite (Green)**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`
   - Output (exit code 0):

```text
test_engine_registers_all_eight_stages_at_final_module_paths (test_core_engine.TestEngineAndStageSmoke.test_engine_registers_all_eight_stages_at_final_module_paths) ... ok
test_headless_smoke_all_eight_stages (test_core_engine.TestEngineAndStageSmoke.test_headless_smoke_all_eight_stages) ... ok
test_defaults_and_idempotent_seal_collection (test_core_engine.TestGameState.test_defaults_and_idempotent_seal_collection) ... ok
test_reset_for_stage_restores_hp (test_core_engine.TestGameState.test_reset_for_stage_restores_hp) ... ok
test_get_axis_and_opposite_key_cancellation (test_core_engine.TestInputManager.test_get_axis_and_opposite_key_cancellation) ... ok
test_pressed_held_and_released_transitions (test_core_engine.TestInputManager.test_pressed_held_and_released_transitions) ... ok
test_assets_directory_exists_with_gitkeep_and_no_media (test_core_engine.TestRepositoryStructure.test_assets_directory_exists_with_gitkeep_and_no_media) ... ok
test_legacy_root_packages_are_removed (test_core_engine.TestRepositoryStructure.test_legacy_root_packages_are_removed) ... ok
test_main_entrypoint_imports_src_engine (test_core_engine.TestRepositoryStructure.test_main_entrypoint_imports_src_engine) ... ok
test_src_top_level_packages_import_cleanly (test_core_engine.TestRepositoryStructure.test_src_top_level_packages_import_cleanly) ... ok
test_fade_transition_lifecycle_and_unknown_stage_guard (test_core_engine.TestSceneManager.test_fade_transition_lifecycle_and_unknown_stage_guard) ... ok
test_immediate_switch_calls_exit_and_enter_and_updates_last_stage (test_core_engine.TestSceneManager.test_immediate_switch_calls_exit_and_enter_and_updates_last_stage) ... ok
test_burst_update_draw_and_expiration (test_shared_utilities.TestParticleEmitter.test_burst_update_draw_and_expiration) ... ok
test_trigger_bounds_and_expiration (test_shared_utilities.TestScreenShake.test_trigger_bounds_and_expiration) ... ok
test_font_cache_text_rendering_and_panel_drawing (test_shared_utilities.TestTextRenderer.test_font_cache_text_rendering_and_panel_drawing) ... ok

----------------------------------------------------------------------
Ran 15 tests in 0.179s

OK
pygame-ce 2.5.8 (SDL 2.32.10, Python 3.14.4)
```

### Not Verified (Requires Interactive Human Verification)

- Interactive window launch and visual/input playtest via `.\venv\Scripts\python.exe main.py` (entering the Lobby, navigating pedestals, launching stages, and confirming 60 FPS letterboxing and controls) cannot be observed interactively in the headless sandbox and remains pending user verification.

