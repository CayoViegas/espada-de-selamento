# Skill: Pygame Architecture (A Espada de Selamento)

## Definition

Follow the Anthology Engine architecture and modular stage conventions of **A Espada de Selamento** (`pygame-ce`).

## Architecture Rules

- **Virtual Retro Surface**: Always render onto the `surface` passed to `draw(surface)` at the fixed internal resolution (`INTERNAL_WIDTH = 640`, `INTERNAL_HEIGHT = 360`). Never draw directly onto `Engine.window` or bypass letterboxing.
- **Stage Isolation**: Every stage must subclass `BaseStage` (`stages/base_stage.py`) and implement `handle_event`, `update(dt)`, and `draw(surface)` (plus `enter`/`exit` when needed). Stages must stay self-contained under `stages/<stage_folder>/` and must not import from sibling stages.
- **Engine Registration**: Register new stages in `core/engine.py` via `SceneManager.register_stage(...)`, wire portals in `stages/lobby/lobby_stage.py`, and track progression flags/seals in `core/game_state.py` only when required by the spec.
- **Shared Services**: Reuse `core/constants.py`, `core/input_manager.py`, `core/game_state.py`, `core/scene_manager.py`, `shared/fx/effects.py`, and `shared/ui/text_renderer.py` before inventing local replacements.
- **Frame-Independent Timing**: Drive movement, cooldowns, timers, and animations with `dt` (seconds, capped by `Engine.MAX_DELTA_TIME = 0.05`), not raw frame counts.
- **Universal Shortcuts**: Preserve universal in-stage controls (`ESC` to return to `lobby`, `R` to restart the current stage) unless the spec explicitly overrides them.
- **Testability**: Keep game rules, collision/combat math, and state transitions decoupled from `pygame.display` so unit tests can run headlessly with `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy`.
