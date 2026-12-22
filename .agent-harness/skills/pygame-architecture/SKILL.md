# Skill: Pygame Architecture (A Espada de Selamento)

## Definition

Follow the Anthology Engine architecture and modular stage conventions of **A Espada de Selamento** (`pygame-ce`).

## Architecture Rules

- **Virtual Retro Surface**: Always render onto the `surface` passed to `draw(surface)` at the fixed internal resolution (`INTERNAL_WIDTH = 640`, `INTERNAL_HEIGHT = 360`). Never draw directly onto `Engine.window` or bypass letterboxing.
- **Stage Isolation & Phase Ownership**: Every stage must subclass `BaseStage` (`src/core/base_stage.py`) and implement `handle_event`, `update(dt)`, and `draw(surface)` (plus `enter`/`exit` when needed). Organize stage-specific code across `src/entities/<stage_slug>/`, `src/systems/<stage_slug>/`, and `src/scenes/<stage_slug>/` with explicit stage filename prefixes (e.g., `stage_03_enemies.py`, `lobby_pedestal.py`, `secret_02_module.py`). Stages must follow an acyclic DAG (`core`/`states`/`shared` → `entities` → `systems` → `scenes/*_renderer,hud` → `scenes/*_scene` → `core/engine` ← `main.py`) and must not import from sibling stages.
- **Engine Registration**: Register new stages in `src/core/engine.py` via `SceneManager.register_stage(...)`, wire portals/pedestals in `src/entities/lobby/lobby_pedestal.py` and `src/scenes/lobby/lobby_stage.py`, and track progression flags/seals in `src/states/game_state.py` only when required by the spec.
- **Shared Services**: Reuse `src/core/constants.py`, `src/core/input_manager.py`, `src/states/game_state.py`, `src/core/scene_manager.py`, `src/shared/fx/effects.py`, and `src/shared/ui/text_renderer.py` before inventing local replacements.
- **Frame-Independent Timing**: Drive movement, cooldowns, timers, and animations with `dt` (seconds, capped by `Engine.MAX_DELTA_TIME = 0.05`), not raw frame counts.
- **Universal Shortcuts**: Preserve universal in-stage controls (`ESC` to return to `lobby`, `R` to restart the current stage) unless the spec explicitly overrides them.
- **Testability**: Keep game rules, collision/combat math, and state transitions decoupled from `pygame.display` so unit tests can run headlessly with `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy`.
