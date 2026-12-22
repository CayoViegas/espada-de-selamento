# Skill: Repo Awareness

## Definition

Understand the **A Espada de Selamento** repository before making changes.

## Project Map

- `main.py`: Entry point launching `core.engine.Engine`.
- `core/`: Engine loop (`engine.py`), constants (`constants.py`), progression state (`game_state.py`), input mapping (`input_manager.py`), and scene FSM (`scene_manager.py`).
- `shared/`: Reusable FX (`shared/fx/effects.py`) and UI text helpers (`shared/ui/text_renderer.py`).
- `stages/`: `BaseStage` interface (`base_stage.py`), `lobby/`, and self-contained stage modules (`stage_01_sword` .. `stage_06_tower_defense`, `secret_02_shifter`, etc.).
- `tests/`: Automated `unittest` tests (create under `tests/` as specs introduce TDD coverage).
- `README.md`: Controls, setup, and playable stages reference.
- `GAME_IDEA.txt` (local, gitignored): High-level vision and planned stages (consult when present; never commit it).

## Rules

- Prefer existing patterns over new patterns.
- Follow existing naming conventions and stage module layout.
- Reuse `core/`, `shared/`, and `pygame-ce` before adding new helpers or libraries.
- Read neighboring stages and `core/` modules before introducing new code.
- Match the style and language conventions of the surrounding code (UI/player text is in Portuguese; engine code and docstrings are primarily English/Portuguese as in existing files).
