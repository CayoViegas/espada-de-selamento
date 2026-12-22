# QA Review — `task-003`

## Metadata

- **Task**: `tooling/agent-harness/tasks/task-003-refactor-stage-01-sword.md`
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Reviewer Role**: `qa-reviewer` (independent review)
- **Reviewed At**: 2026-12-22
- **Verdict**: **`PASS`**

---

## Summary

Independent QA review confirms that `task-003` cleanly decomposes `stage_01_sword` from an 888-line monolithic scene file (with a legacy circular/lazy import to `room_generator.py`) into five cohesive, explicitly phase-prefixed modules across `src/entities/stage_01_sword/`, `src/systems/stage_01_sword/`, and `src/scenes/stage_01_sword/`, removes legacy `src/scenes/stage_01_sword/room_generator.py`, enforces a strict top-level acyclic import DAG, preserves 100% observable behavior relative to `HEAD:stages/stage_01_sword/`, and provides comprehensive headless regression coverage in `tests/test_stage_01_sword.py` (15/15 passing).

---

## Acceptance Criteria Verification

| # | Acceptance Criterion | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Follow TDD: `tests/test_stage_01_sword.py` covers Stage 01 invariants and passes 100% after decomposition. | **Pass** (Agent-Verified) | Inspected `tests/test_stage_01_sword.py` (433 lines, 15 focused tests across 4 test classes covering characterization, combat, progression, and modular DAG/unit invariants); executed independently headlessly (`Ran 15 tests in 0.137s — OK`). |
| 2 | Eliminate the legacy circular import between `room_generator` and `stage_01` completely (top-level imports strictly follow DAG: `entities` → `systems/stage_01_room_generator` → `scenes/stage_01_renderer` → `scenes/stage_01_scene`). | **Pass** (Agent-Verified) | AST inspection across all 5 production modules confirms zero nested/lazy imports (legacy lazy import inside `Stage01Sword.__init__` removed) and a strictly acyclic top-level DAG. Legacy `src/scenes/stage_01_sword/room_generator.py` is confirmed absent. Fresh-process import check succeeded with exit code `0`. |
| 3 | `Stage01Sword` in `src.scenes.stage_01_sword.stage_01_scene` preserves 100% compatibility with `src/core/engine.py`. | **Pass** (Agent-Verified) | Verified against `src/core/engine.py` (lines 23, 55): `Stage01Sword(BaseStage)` preserves `__init__(self, scene_manager, game_state, input_manager)`, `enter(previous_stage_id: str | None = None)`, `handle_event(event)`, `update(dt)`, `draw(surface)`, and all public constants/state attributes (`rooms`, `current_room_index`, `current_room`, `solids`, `pots`, `enemies`, `projectiles`, `player_x`, `player_y`, `player_hp`, `facing`, `is_dead`, `is_stage_cleared`, `is_attacking`, `sword_hitbox`, `shake`, `particles`, `hitstop`). |
| 4 | `tests/test_stage_01_sword.py` verifies smoke lifecycle (`enter`, `handle_event`, multi-tick `update`, offscreen `draw`, `MENU` → `"lobby"`, `RESET`), 5-room dungeon structure, sword combat (pots, projectiles, chasers/spitters without double-hit on same swing), door unlock/advancement, and Room 5 altar seal collection. | **Pass** (Agent-Verified) | Verified all required scenarios in `tests/test_stage_01_sword.py`: `TestStage01LifecycleAndSmoke` (enter/events/multi-tick update/offscreen draw including all 4 slash directions, game over overlay, Room 5 altar & victory overlay, `MENU` → `"lobby"`, `RESET`), `TestStage01DungeonStructure` (5 rooms, Room 5 final & open, Rooms 0..3 locked with live enemies), `TestStage01SwordCombatAndMechanics` (pot breaking, `DarkProjectile` destruction, `ChaserEnemy`/`SpitterEnemy` damage & knockback with single-hit-per-swing guard, wall/pot movement blocking, player damage/invulnerability/death), `TestStage01ProgressionAndSealAltar` (locked door blocks transition, clearing enemies opens door & advances room, Room 5 altar sets `is_stage_cleared=True` and collects `"stage_01"` seal), and `TestStage01ModularArchitectureAndUnits` (standalone modules, legacy removal, AST DAG check). |
| 5 | `.\venv\Scripts\python.exe -m unittest tests.test_stage_01_sword -v` passes 100% headlessly. | **Pass** (Agent-Verified) | Executed independently with dummy SDL drivers → Exit code `0`, `Ran 15 tests in 0.137s`, `OK`. |

---

## Independent Verification Evidence

### Verified (Agent-Verified — Headless in Sandbox)

1. **Targeted Headless `unittest` Execution**:
   - Command:
     ```powershell
     $env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_01_sword -v
     ```
   - Result: Exit code `0`, `Ran 15 tests in 0.137s`, `OK` (`pygame-ce 2.5.8`, `SDL 2.32.10`, `Python 3.14.4`).
   - Passing tests (15/15):
     - `TestStage01DungeonStructure.test_generated_dungeon_has_five_progressive_rooms`
     - `TestStage01LifecycleAndSmoke.test_menu_key_requests_lobby_transition`
     - `TestStage01LifecycleAndSmoke.test_reset_key_restarts_dungeon_run`
     - `TestStage01LifecycleAndSmoke.test_smoke_lifecycle_enter_events_update_and_offscreen_draw`
     - `TestStage01ModularArchitectureAndUnits.test_entities_standalone_physics_and_drawing`
     - `TestStage01ModularArchitectureAndUnits.test_modular_packages_import_cleanly_and_legacy_room_generator_removed`
     - `TestStage01ModularArchitectureAndUnits.test_room_generator_system_standalone`
     - `TestStage01ModularArchitectureAndUnits.test_strict_dag_and_no_lazy_or_circular_imports`
     - `TestStage01ProgressionAndSealAltar.test_clearing_enemies_unlocks_door_and_touching_door_advances_room`
     - `TestStage01ProgressionAndSealAltar.test_touching_room_five_altar_clears_stage_and_collects_seal`
     - `TestStage01SwordCombatAndMechanics.test_player_movement_blocked_by_solid_wall_and_unbroken_pot`
     - `TestStage01SwordCombatAndMechanics.test_player_takes_damage_and_dies_at_zero_hp`
     - `TestStage01SwordCombatAndMechanics.test_sword_attack_breaks_pot_and_clears_obstacle`
     - `TestStage01SwordCombatAndMechanics.test_sword_attack_destroys_dark_projectile`
     - `TestStage01SwordCombatAndMechanics.test_sword_damages_and_knocks_back_enemies_without_double_hit_on_same_swing`

2. **Fresh-Process Acyclic DAG Import & Bytecode Compilation Check**:
   - Commands:
     ```powershell
     $env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -c "import src.entities.stage_01_sword.stage_01_objects as o; import src.entities.stage_01_sword.stage_01_enemies as e; import src.systems.stage_01_sword.stage_01_room_generator as g; import src.scenes.stage_01_sword.stage_01_renderer as r; import src.scenes.stage_01_sword.stage_01_scene as s; print('Fresh DAG import OK:', o.BreakablePot.WIDTH, e.ChaserEnemy.MAX_HP, len(g.RoomGenerator.generate_dungeon()), callable(r.draw_stage_01), s.Stage01Sword.__name__)"
     $env:PYTHONPATH=$null; .\venv\Scripts\python.exe -m compileall -q src/entities/stage_01_sword src/systems/stage_01_sword src/scenes/stage_01_sword tests/test_stage_01_sword.py
     ```
   - Result: Exit code `0`, `Fresh DAG import OK: 22 3 5 True Stage01Sword`.

3. **AST Import DAG, Naming, & File Metrics Verification**:
   - `src/entities/stage_01_sword/__init__.py` (1L): `top=[]`, `nested=[]`.
   - `src/entities/stage_01_sword/stage_01_objects.py` (100L): `top=['math', 'pygame', 'src.core.constants']`, `nested=[]`.
   - `src/entities/stage_01_sword/stage_01_enemies.py` (272L): `top=['math', 'pygame', 'src.core.constants', 'src.entities.stage_01_sword.stage_01_objects']`, `nested=[]`.
   - `src/systems/stage_01_sword/__init__.py` (1L): `top=[]`, `nested=[]`.
   - `src/systems/stage_01_sword/stage_01_room_generator.py` (174L): `top=['pygame', 'src.core.constants', 'src.entities.stage_01_sword.stage_01_objects', 'src.entities.stage_01_sword.stage_01_enemies']`, `nested=[]`.
   - `src/scenes/stage_01_sword/__init__.py` (1L): `top=[]`, `nested=[]`.
   - `src/scenes/stage_01_sword/stage_01_renderer.py` (272L): `top=['math', 'pygame', 'src.core.constants', 'src.shared.ui.text_renderer']`, `nested=[]`.
   - `src/scenes/stage_01_sword/stage_01_scene.py` (340L, down from 888L): `top=['math', 'pygame', 'src.core.constants', 'src.core.base_stage', 'src.shared.fx.effects', 'src.entities.stage_01_sword.stage_01_objects', 'src.entities.stage_01_sword.stage_01_enemies', 'src.systems.stage_01_sword.stage_01_room_generator', 'src.scenes.stage_01_sword.stage_01_renderer']`, `nested=[]`.
   - `tests/test_stage_01_sword.py` (433L): stdlib `unittest` + `pygame` + `tests.helpers`; zero third-party dependencies; zero rigid line-count gates.
   - Legacy file removal verified: `src/scenes/stage_01_sword/room_generator.py` does not exist anywhere under `src/`.
   - Phase ownership verified: all five production modules carry explicit `stage_01_` filename prefixes inside `stage_01_sword/` packages.

4. **Behavioral Preservation Audit (`HEAD:stages/stage_01_sword/stage_01.py` & `HEAD:stages/stage_01_sword/room_generator.py` vs refactored modules)**:
   - Line-by-line comparison confirmed exact preservation of:
     - Arena objects (`SolidObstacle`, `BreakablePot` 22x22, `DarkProjectile` radius 6 / speed 140.0 / damage 1) and drawing primitives/colors.
     - Enemy hierarchy (`BaseEnemy` knockback decay 12.0, flash duration 0.14, overlap resolution, axis-separated knockback collision; `ChaserEnemy` radius 12 / HP 3 / speed 68.0 / detection 400.0; `SpitterEnemy` radius 13 / HP 2 / speed 50.0 / detection 420.0 / kiting range 130.0–260.0 / interval 2.2 / charge 0.45).
     - All 5 `RoomGenerator` room layouts, perimeter walls, north door coordinates, pillar rects, pot coordinates, enemy spawns, and final-room flag.
     - `Stage01Sword` constants (`PLAYER_SPEED=145.0`, `PLAYER_SIZE=16`, `PLAYER_MAX_HP=6`, `PLAYER_INVULN_TIME=0.85`, `PLAYER_SWORD_COOLDOWN=0.10`, `PLAYER_SWORD_DURATION=0.20`, `PLAYER_SWORD_REACH=28`, `PLAYER_SWORD_WIDTH=34`, `KNOCKBACK_FORCE=260.0`, `HITSTOP_FRAMES=2`), update order, sword hitboxes, single-hit-per-swing set, axis-separated movement collision, room transition positioning, and Room 5 seal collection (`"stage_01"`).
     - Exact rendering order, colors, geometry, invulnerability blink, directional sword arc, HUD layout, and Portuguese strings in `stage_01_renderer.py`.

### Not Verified (Requires User Verification Outside Sandbox)

- Interactive visual rendering, 60 FPS pacing, letterboxing, sword hitstop feel, and end-to-end playtesting cannot be observed under `SDL_VIDEODRIVER=dummy`.
- **Recommended Manual Playtest Steps for User**:
  1. Run `.\venv\Scripts\python.exe main.py` and enter Stage 01 from the lobby pedestal.
  2. Test `WASD`/Arrow movement, collision with stone pillars/pots, and directional sword attacks (`SPACE`/`J`/`X`) against pots, `ChaserEnemy`, `SpitterEnemy`, and `DarkProjectile`.
  3. Clear Rooms 1–4, verify northern door unlock animation/particles and room transitions, touch the Room 5 First Cosmic Seal altar to verify the victory overlay, and confirm `R` (reset) and `ESC` (return to lobby).

---

## Findings & Notes

- **Blocking Findings**: None (`0`).
- **Non-Blocking Notes**:
  1. **Spec vs Skill Precedence**: `spec-001` places refactored modules under `src/entities/stage_01_sword/`, `src/systems/stage_01_sword/`, and `src/scenes/stage_01_sword/` rather than legacy root `stages/stage_01_sword/` referenced in `.agent-harness/skills/pygame-architecture/SKILL.md` and `.agent-harness/skills/repo-awareness/SKILL.md`. Implementation adheres strictly to `spec-001`.
  2. **Scope Isolation**: Only files within `task-003` allowed scope were created/modified/removed for `stage_01_sword`; targeted test execution (`tests.test_stage_01_sword`) was run per parallel Wave 2 guidance.
  3. **Minimality & Style**: Clean Python 3.10+ type hints, unused legacy imports cleaned up (`COLOR_DARK_GRAY`, `COLOR_ORANGE`, unused `SolidObstacle` in `stage_01_room_generator.py`), no unnecessary abstractions or extra dependencies.

---

## Lifecycle Recommendation

`task-003` satisfies all acceptance criteria and passes independent QA review. Eligible to transition `QA -> Complete` per `.agent-harness/state/state-machine.md`.
