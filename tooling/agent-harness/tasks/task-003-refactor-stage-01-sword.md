# Task — `task-003`

## Metadata

- **Task ID**: `task-003`
- **Title**: Decompose `stage_01_sword` into cohesive entity, system, renderer, and scene modules (eliminating circular import) with regression tests
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Plan**: `tooling/agent-harness/plans/plan-001-modular-codebase-refactoring.md`
- **Research**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-003-refactor-stage-01-sword.md` (`PASS`)
- **Depends On**: `task-001`
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture`

## Scope (Allowed Files ONLY — Safe for Parallel Wave 2)

- `src/entities/stage_01_sword/__init__.py`
- `src/entities/stage_01_sword/stage_01_objects.py` (`SolidObstacle`, `BreakablePot`, `DarkProjectile`)
- `src/entities/stage_01_sword/stage_01_enemies.py` (`BaseEnemy`, `ChaserEnemy`, `SpitterEnemy`)
- `src/systems/stage_01_sword/__init__.py`
- `src/systems/stage_01_sword/stage_01_room_generator.py` (`RoomData`, `RoomGenerator`, moved from `src/scenes/stage_01_sword/room_generator.py`)
- `src/scenes/stage_01_sword/__init__.py`
- `src/scenes/stage_01_sword/stage_01_renderer.py` (arena, door, altar, hero, sword arc, HUD, victory/game-over overlays)
- `src/scenes/stage_01_sword/stage_01_scene.py` (`Stage01Sword` orchestration, room transitions, movement, combat)
- Remove old `src/scenes/stage_01_sword/room_generator.py` once moved to `src/systems/stage_01_sword/stage_01_room_generator.py`
- `tests/test_stage_01_sword.py`

Do NOT modify `main.py`, `src/core/*`, `src/states/*`, `src/shared/*`, or any other stage's files.

## Acceptance Criteria

1. Follow TDD: write `tests/test_stage_01_sword.py` covering Stage 01 invariants before/during refactoring and verify 100% pass after decomposition.
2. Eliminate the legacy circular import between `room_generator` and `stage_01` completely (top-level imports strictly follow DAG: `entities` → `systems/stage_01_room_generator` → `scenes/stage_01_renderer` → `scenes/stage_01_scene`).
3. `Stage01Sword` in `src.scenes.stage_01_sword.stage_01_scene` preserves 100% compatibility with `src/core/engine.py`.
4. `tests/test_stage_01_sword.py` verifies:
   - Smoke lifecycle (`enter`, `handle_event`, multi-tick `update`, offscreen `draw`, `MENU` → `"lobby"`, `RESET`);
   - `RoomGenerator.generate_dungeon()` generates 5 rooms (`rooms[4].is_final_room == True` and `is_door_open == True`; rooms 0..3 start locked with live enemies);
   - Sword attack breaks `BreakablePot`, destroys `DarkProjectile`, damages/knocks back `ChaserEnemy`/`SpitterEnemy` without double-hitting on the same swing;
   - Clearing all enemies unlocks `current_room.is_door_open`; touching `door_rect` advances rooms; touching the Room 5 altar sets `is_stage_cleared=True` and collects seal `"stage_01"`.
5. `.\venv\Scripts\python.exe -m unittest tests.test_stage_01_sword -v` passes 100% headlessly.


## Implementation Summary

- Followed TDD (Red → Green → Refactor):
  1. Created `tests/test_stage_01_sword.py` with 11 baseline behavioral characterization tests (passing on pre-refactor baseline) plus 4 modular architecture/DAG/standalone unit tests (failing cleanly in Red against baseline).
  2. Extracted Stage 01 arena objects (`SolidObstacle`, `BreakablePot`, `DarkProjectile`) into `src/entities/stage_01_sword/stage_01_objects.py`.
  3. Extracted Stage 01 enemy hierarchy (`BaseEnemy`, `ChaserEnemy`, `SpitterEnemy`) into `src/entities/stage_01_sword/stage_01_enemies.py`.
  4. Moved `RoomData` and `RoomGenerator` from `src/scenes/stage_01_sword/room_generator.py` to `src/systems/stage_01_sword/stage_01_room_generator.py`, importing directly from `src.entities.stage_01_sword.*` and removing the legacy `room_generator.py`.
  5. Extracted rendering logic (arena floor/solids, north door, Room 5 First Cosmic Seal altar, hero, directional sword slash arc, HUD, game over and victory overlays) into `src/scenes/stage_01_sword/stage_01_renderer.py`.
  6. Simplified `src/scenes/stage_01_sword/stage_01_scene.py` to focus on `Stage01Sword` orchestration, room transitions, movement, and combat, replacing the legacy lazy import inside `__init__` with clean top-level DAG imports.
  7. Removed the circular import permanently: strict acyclic DAG verified via AST (`entities` → `systems/stage_01_room_generator` → `scenes/stage_01_renderer` → `scenes/stage_01_scene`).
- **Spec vs Skill Conflict Note**: `spec-001` places production modules under `src/` (`src/entities/`, `src/systems/`, `src/scenes/`) rather than legacy root `stages/`, taking precedence over legacy root paths referenced in `.agent-harness/skills/pygame-architecture/SKILL.md`.

## Changed Files & Line Counts

| File | Action | Line Count |
|---|---|---:|
| `src/entities/stage_01_sword/__init__.py` | Created | 1 |
| `src/entities/stage_01_sword/stage_01_objects.py` | Created | 100 |
| `src/entities/stage_01_sword/stage_01_enemies.py` | Created | 272 |
| `src/systems/stage_01_sword/__init__.py` | Created | 1 |
| `src/systems/stage_01_sword/stage_01_room_generator.py` | Created (moved from `room_generator.py`) | 174 |
| `src/scenes/stage_01_sword/stage_01_renderer.py` | Created | 272 |
| `src/scenes/stage_01_sword/stage_01_scene.py` | Refactored (was 888 lines) | 340 |
| `src/scenes/stage_01_sword/room_generator.py` | Removed | — |
| `tests/test_stage_01_sword.py` | Created | 433 |

## Verification

### Automated Verification (Headless Sandbox — **Verified**)

1. **Red + Baseline Characterization** (before refactoring):
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_01_sword -v`
   - Result: 11/11 behavioral tests passed on baseline; 4/4 modular architecture tests failed/errored as expected (`ModuleNotFoundError: No module named 'src.entities.stage_01_sword'`, missing `stage_01_objects.py`).

2. **Green + Regression Suite** (after decomposition & refactor):
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_01_sword tests.test_core_engine -v`
   - Result: `Ran 27 tests in 0.213s — OK` (15/15 in `tests.test_stage_01_sword`, 12/12 in `tests.test_core_engine`, exit code `0`).

3. **Fresh-Process Acyclic DAG Import Check**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -c "import src.systems.stage_01_sword.stage_01_room_generator as g; import src.scenes.stage_01_sword.stage_01_renderer as r; import src.scenes.stage_01_sword.stage_01_scene as s; print('DAG imports OK:', len(g.RoomGenerator.generate_dungeon()), hasattr(r, 'draw_stage_01'), s.Stage01Sword.__name__)"`
   - Result: `DAG imports OK: 5 True Stage01Sword` (exit code `0`).

### Interactive Visual/Gameplay Verification — **Not Verified** (Requires Human Playtest)

- Interactive 60 FPS window rendering and control feel cannot be verified in the headless sandbox (`SDL_VIDEODRIVER=dummy`).
- Suggested manual check: run `.\venv\Scripts\python.exe main.py`, enter Stage 01 from the lobby pedestal, test WASD movement, `SPACE`/`J`/`X` sword slashes against pots, chasers, spitters, and projectiles, clear Rooms 1–4 through the unlocked northern doors, collect the First Cosmic Seal at Room 5's altar, and test `R` (reset) and `ESC` (return to lobby).
