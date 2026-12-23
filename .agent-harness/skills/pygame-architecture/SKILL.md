# Skill: Pygame Architecture (A Espada de Selamento)

- **Virtual Surface**: Draw only to `surface` in `draw(surface)` at `640x360` (`INTERNAL_WIDTH`/`INTERNAL_HEIGHT`); never draw to `Engine.window` or bypass letterboxing.
- **Stage Isolation & DAG**: Subclass `BaseStage` (`src/core/base_stage.py`: `handle_event`, `update(dt)`, `draw(surface)`, optional `enter`/`exit`). Keep stage files prefixed under `src/{entities,systems,scenes}/<stage_slug>/`, acyclic (`core`/`states`/`shared` → `entities` → `systems` → `scenes/*_renderer,hud` → `scenes/*_scene` → `core/engine` ← `main.py`), no cross-stage imports.
- **Registration & Services**: Register in `src/core/engine.py` (`SceneManager.register_stage`), wire portals in `src/entities/lobby/lobby_pedestal.py` & `src/scenes/lobby/lobby_stage.py`, update `src/states/game_state.py` only when spec requires. Reuse `src/core/` & `src/shared/` services.
- **Timing, Controls & Testability**: Use `dt` (capped `Engine.MAX_DELTA_TIME = 0.05`); keep `ESC` (lobby) and `R` (restart) unless spec overrides; decouple logic/math from `pygame.display` for headless dummy-driver tests.
