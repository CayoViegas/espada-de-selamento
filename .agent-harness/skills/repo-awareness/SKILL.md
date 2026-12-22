# Skill: Repo Awareness

## Definition

Understand the **A Espada de Selamento** repository before making changes.

## Project Map

- `main.py`: Root entry point launching `src.core.engine.Engine` (resolving `src.*` natively without `PYTHONPATH`).
- `assets/`: Dedicated directory prepared for future media/game assets (sprites, audio, fonts).
- `src/core/`: Engine loop (`engine.py`), constants (`constants.py`), input mapping (`input_manager.py`), scene FSM (`scene_manager.py`), and `BaseStage` interface (`base_stage.py`).
- `src/states/`: Persistent cross-stage progression state (`game_state.py`).
- `src/shared/`: Reusable FX (`src/shared/fx/effects.py`) and UI text helpers (`src/shared/ui/text_renderer.py`).
- `src/entities/<stage_slug>/`: Stage-specific entities, enemies, bosses, projectiles, and pickups prefixed by stage (`lobby_`, `stage_01_`..`stage_06_`, `secret_02_`).
- `src/systems/<stage_slug>/`: Stage-specific gameplay systems, combat, maps/generators, and wave directors prefixed by stage.
- `src/scenes/<stage_slug>/`: Stage `BaseStage` orchestrators (`*_stage.py` / `*_scene.py`), renderers (`*_renderer.py`), and HUDs (`*_hud.py`) prefixed by stage.
- `tests/`: Automated headless `unittest` suite mirrored by subsystem/stage (`helpers.py`, `test_core_engine.py`, `test_shared_utilities.py`, `test_lobby.py`, `test_stage_01_sword.py`..`test_stage_06_tower_defense.py`, `test_secret_02_shifter.py`, `test_project_structure_and_imports.py`).
- `README.md`: Controls, setup, and playable stages reference.
- `GAME_IDEA.txt` (local, gitignored): High-level vision and planned stages (consult when present; never commit it).

## Rules

- Prefer existing patterns over new patterns.
- Follow existing naming conventions (`src/{entities,systems,scenes}/<stage_slug>/<stage_prefix>_*.py`) and acyclic layer boundaries.
- Reuse `src/core/`, `src/states/`, `src/shared/`, and `pygame-ce` before adding new helpers or libraries.
- Read neighboring stage modules and `src/core/` modules before introducing new code.
- Match the style and language conventions of the surrounding code (UI/player text is in Portuguese; engine code and docstrings are primarily English/Portuguese as in existing files).
