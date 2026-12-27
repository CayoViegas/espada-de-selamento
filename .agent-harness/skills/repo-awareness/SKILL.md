# Skill: Repo Awareness

## Map (**A Espada de Selamento**)
- `main.py`: Launches `src.core.engine.Engine`. `assets/`: Media dir (keep `assets/.gitkeep` untouched). `data/<stage_slug>/`: JSON content (Stage 07).
- `src/core/`: `engine.py`, `constants.py`, `input_manager.py`, `scene_manager.py`, `base_stage.py`.
- `src/states/`: Persistent progression (`game_state.py`). `src/shared/`: FX (`fx/effects.py`), UI text (`ui/text_renderer.py`), HD drawing (`render/canvas.py`, `render/gfx.py`).
- `src/{entities,systems,scenes}/<stage_slug>/`: Stage-prefixed (`lobby_`, `stage_01_`..`stage_07_`, `secret_01_`, `secret_02_`) modules, `*_stage.py`/`*_scene.py`, `*_renderer.py`, `*_hud.py`.
- `tests/`: Headless `unittest` suite (`helpers.py`, `test_core_engine.py`, `test_shared_utilities.py`, `test_lobby.py`, `test_stage_01_sword.py`..`test_stage_06_tower_defense.py`, `test_stage_07_*.py`, `test_secret_01_*.py`, `test_secret_02_shifter.py`, `test_render_canvas.py`, `test_render_integration.py`, `test_project_structure_and_imports.py`).
- `README.md`: Setup/controls/stages. `GAME_IDEA.txt`: gitignored local vision; never commit.

## Rules
- Reuse `src/core/`, `src/states/`, `src/shared/`, and `pygame-ce`; inspect neighboring modules first.
- Keep `src/{entities,systems,scenes}/<stage_slug>/<stage_prefix>_*.py` naming, acyclic DAG, and surrounding language conventions (player UI in Portuguese).
