# Task — `task-006`

## Metadata

- **Task ID**: `task-006`
- **Title**: Decompose `stage_03_bomber` into cohesive entity, system, renderer, HUD, and scene modules with regression tests
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Plan**: `tooling/agent-harness/plans/plan-001-modular-codebase-refactoring.md`
- **Research**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-006-refactor-stage-03-bomber.md` (`PASS`)
- **Depends On**: `task-001`
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture`

## Scope (Allowed Files ONLY — Safe for Parallel Wave 3)

- `src/entities/stage_03_bomber/__init__.py`
- `src/entities/stage_03_bomber/stage_03_enemies.py` (`GridEnemy`, `PatrolBeetle`, `EchoStalker` — kept cohesive, moved from `enemies.py`)
- `src/entities/stage_03_bomber/stage_03_items.py` (`LightRune`, `ExplosionFlame`, `PowerUp`)
- `src/systems/stage_03_bomber/__init__.py`
- `src/systems/stage_03_bomber/stage_03_glade_maps.py` (`GladeExit`, `GladeConfig`, `get_forest_glades`, `build_glade_grid` — cohesive static map data kept intact)
- `src/systems/stage_03_bomber/stage_03_bomb_system.py` (rune planting, cross detonation, chain reactions, block destruction, power-up drops, secret tree opening, blast damage)
- `src/scenes/stage_03_bomber/__init__.py`
- `src/scenes/stage_03_bomber/stage_03_renderer.py` (pre-rendered canopy, trails, grid, blocks, runes, flames, power-ups, hero, 3rd seal)
- `src/scenes/stage_03_bomber/stage_03_hud.py` (route minimap, HUD/telemetry, victory, game over, glade fade)
- `src/scenes/stage_03_bomber/stage_03_scene.py` (`Stage03Bomber` lifecycle, glade persistence, discrete movement, enemy updates, altar)
- Remove old `src/scenes/stage_03_bomber/enemies.py` and `src/scenes/stage_03_bomber/glade_maps.py` once migrated
- `tests/test_stage_03_bomber.py`

Do NOT modify `main.py`, `src/core/*`, `src/states/*`, `src/shared/*`, or any other stage's files.

## Acceptance Criteria

1. Follow TDD: write `tests/test_stage_03_bomber.py` covering Stage 03 invariants before/during refactoring and verify 100% pass after decomposition.
2. `stage_03_scene.py` (1,557L) is cleanly decomposed across `entities/`, `systems/`, and `scenes/` with `stage_03_` prefixes and acyclic imports (`stage_03_glade_maps.py` and `stage_03_enemies.py` kept intact as single cohesive concerns).
3. `Stage03Bomber` in `src.scenes.stage_03_bomber.stage_03_scene` preserves 100% compatibility with `src/core/engine.py`.
4. `tests/test_stage_03_bomber.py` verifies:
   - Smoke lifecycle (`enter`, `handle_event`, multi-tick `update`, offscreen `draw`, `MENU` → `"lobby"`, `RESET`);
   - `get_forest_glades()` has all 5 glades and `build_glade_grid()` is deterministic per seed with open exits and `TILE_SECRET_TREE` in `hard_1` at `(12, 6)`;
   - Planting `LightRune` respects `max_runes`, becomes solid after hero exits tile, detonates in cross breaking destructible blocks, triggers chain reactions, and opens `TILE_SECRET_TREE` → `TILE_PATH`;
   - `PatrolBeetle` patrols walkable tiles; `EchoStalker` chases via LOS/BFS; clearing enemies unlocks `requires_clear=True` exits;
   - Interacting at altar collects seal `"stage_03"`; taking the opened secret exit in `hard_1` sets `stage_03_secret_warp=True` & `secret_03_discovered=True` and switches to `"lobby"`.
5. `.\venv\Scripts\python.exe -m unittest tests.test_stage_03_bomber -v` passes 100% headlessly.

## Implementation Summary

Followed Red-Green-Refactor TDD to decompose `stage_03_bomber` (previously a 1,557-line monolith in `stage_03_scene.py` alongside `enemies.py` and `glade_maps.py`) into cohesive, `stage_03_`-prefixed modules across `src/entities/`, `src/systems/`, and `src/scenes/` with a strict acyclic import DAG and zero lazy/nested imports:

- **Entities (`src/entities/stage_03_bomber/`)**:
  - `stage_03_enemies.py` (335 lines): moved intact from legacy `enemies.py` (`GridEnemy`, `PatrolBeetle`, `EchoStalker`).
  - `stage_03_items.py` (69 lines): extracted `LightRune`, `ExplosionFlame`, and `PowerUp`.
- **Systems (`src/systems/stage_03_bomber/`)**:
  - `stage_03_glade_maps.py` (367 lines): moved intact from legacy `glade_maps.py` (`GladeExit`, `GladeConfig`, `get_forest_glades`, `build_glade_grid`, grid/tile constants).
  - `stage_03_bomb_system.py` (202 lines): extracted rune planting, fuse updates, cross detonation, chain reactions, destructible block removal, power-up drops/incineration, mystical secret tree opening, and blast hazard resolution.
- **Scenes (`src/scenes/stage_03_bomber/`)**:
  - `stage_03_renderer.py` (438 lines): extracted pre-rendered GBA forest canopy backdrop, outer trails, glade grid, exit indicators, power-ups, runes, flames, hero sprite, and floating 3rd Cosmic Seal.
  - `stage_03_hud.py` (319 lines): extracted route minimap, HUD/telemetry panels, feedback banner, controls bar, victory/game-over overlays, and glade transition fade.
  - `stage_03_scene.py` (638 lines, down from 1,557): focused `Stage03Bomber` orchestrator preserving 100% compatibility with `src/core/engine.py`, glade state persistence, discrete movement, power-up application, enemy updates, and altar interaction.
  - Removed legacy `src/scenes/stage_03_bomber/enemies.py` and `src/scenes/stage_03_bomber/glade_maps.py`.
- **Tests (`tests/test_stage_03_bomber.py`, 650 lines)**:
  - 20 headless regression, characterization, and modular-DAG tests using `tests/helpers.py`.

## Changed Files & Physical Line Counts

| File | Action | Lines |
|---|---|---:|
| `src/entities/stage_03_bomber/__init__.py` | Created | 1 |
| `src/entities/stage_03_bomber/stage_03_enemies.py` | Created (moved from `enemies.py`) | 335 |
| `src/entities/stage_03_bomber/stage_03_items.py` | Created | 69 |
| `src/systems/stage_03_bomber/__init__.py` | Created | 1 |
| `src/systems/stage_03_bomber/stage_03_glade_maps.py` | Created (moved from `glade_maps.py`) | 367 |
| `src/systems/stage_03_bomber/stage_03_bomb_system.py` | Created | 202 |
| `src/scenes/stage_03_bomber/stage_03_renderer.py` | Created | 438 |
| `src/scenes/stage_03_bomber/stage_03_hud.py` | Created | 319 |
| `src/scenes/stage_03_bomber/stage_03_scene.py` | Refactored (1,557 → 638) | 638 |
| `src/scenes/stage_03_bomber/enemies.py` | Removed | — |
| `src/scenes/stage_03_bomber/glade_maps.py` | Removed | — |
| `tests/test_stage_03_bomber.py` | Created | 650 |
| `tooling/agent-harness/tasks/task-006-refactor-stage-03-bomber.md` | Updated | — |

## Verification

### Automated Headless Checks — **Verified**

1. **TDD Red (baseline before decomposition)**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_03_bomber -v`
   - Result: 14/14 behavioral characterization tests passed on baseline; 3/3 new modular-architecture tests failed (`ModuleNotFoundError` / missing module files).
2. **TDD Green & Refactor (post-decomposition)**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_03_bomber -v`
   - Result: `Ran 20 tests in 0.186s — OK` (exit code 0; 100% pass).
3. **Engine Integration Check**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -c "from src.scenes.stage_03_bomber.stage_03_scene import Stage03Bomber; from src.core.engine import Engine; e = Engine(); e.scene_manager.switch_to('stage_03', immediate=True); e.scene_manager.update(1/60); e.scene_manager.draw(e.internal_surface); print('Engine + Stage03Bomber OK:', type(e.scene_manager.current_stage).__name__)"`
   - Result: `Engine + Stage03Bomber OK: Stage03Bomber` (exit code 0).

### Interactive Playtest — **Not Verified** (sandbox limitation)

To visually verify animations, canopy backdrop, minimap, and game feel outside the sandbox, run `.\venv\Scripts\python.exe main.py`, enter Stage 3 from the Lobby, test rune planting (`SPACE`/`Z`/`X`), both Easy (`◄`) and Hard (`►`) routes, the mystical violet secret tree on the east border of `hard_1`, and collecting the 3rd Cosmic Seal at the Forest Altar.
