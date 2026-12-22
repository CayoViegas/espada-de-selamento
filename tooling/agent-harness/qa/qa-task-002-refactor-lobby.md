# QA Review — `task-002`

## Metadata

- **Task**: `tooling/agent-harness/tasks/task-002-refactor-lobby.md`
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Reviewer Role**: `qa-reviewer` (independent review)
- **Reviewed At**: 2026-12-22
- **Verdict**: **`PASS`**

---

## Summary

Independent QA review confirms that `task-002` cleanly decomposes `lobby` from a 403-line multi-responsibility scene file into three cohesive, well-named modules (`lobby_pedestal.py`, `lobby_renderer.py`, `lobby_stage.py`) with a strictly acyclic import DAG, unmistakable phase ownership, 100% behavioral fidelity to the pre-refactor baseline (`HEAD:stages/lobby/lobby_stage.py`), and comprehensive headless regression coverage in `tests/test_lobby.py` (16/16 passing).

---

## Acceptance Criteria Verification

| # | Acceptance Criterion | Status | Evidence |
| --- | --- | --- | --- |
| 1 | TDD followed: `tests/test_lobby.py` covers lobby invariants and passes 100%. | **Pass** (Agent-Verified) | Inspected `tests/test_lobby.py` (413 lines, 16 focused tests across 6 test classes); executed independently headlessly (`Ran 16 tests in 0.083s — OK`). |
| 2 | `lobby_stage.py` (previously 403L) is cleanly decomposed into `src/entities/lobby/lobby_pedestal.py`, `src/scenes/lobby/lobby_renderer.py`, and `src/scenes/lobby/lobby_stage.py` with no circular imports (`entities` → `scenes/renderer` → `scenes/lobby_stage`). | **Pass** (Agent-Verified) | Line counts and AST import inspection confirm clean split (`lobby_pedestal.py` 105L, `lobby_renderer.py` 211L, `lobby_stage.py` 192L) and strict acyclic DAG: `lobby_pedestal` imports only `math`, `pygame`, `src.core.constants`; `lobby_renderer` imports `lobby_pedestal` and `src.shared.ui.text_renderer` (never `lobby_stage`); `lobby_stage` imports `lobby_pedestal` and `lobby_renderer`. All files carry explicit `lobby` phase ownership in both path and filename. |
| 3 | `LobbyStage` class signature and public contract in `src.scenes.lobby.lobby_stage` remain 100% compatible with `src/core/engine.py`. | **Pass** (Agent-Verified) | Verified against `src/core/engine.py` (lines 22, 54) and `src/core/base_stage.py`: `LobbyStage(BaseStage)` preserves `__init__(self, scene_manager, game_state, input_manager)`, `enter(previous_stage_id: str | None = None)`, `handle_event(event)`, `update(dt)`, and `draw(surface)`, as well as public attributes (`room_rect`, `player_x`, `player_y`, `facing`, `active_pedestal`, `pedestals`, `particles`, `spawn_timer`). |
| 4 | `tests/test_lobby.py` verifies smoke lifecycle, all 10 pedestals, room & pedestal collision clamping, ready vs. unready pedestal interaction, and `stage_03`/`stage_04`/`stage_06` secret warp contracts. | **Pass** (Agent-Verified) | Verified all required test cases in `tests/test_lobby.py`: `TestLobbySmokeLifecycle` (enter/events/multi-tick update/offscreen draw including cleared crest & ready/unready tooltips), `TestLobbyPedestalsCatalog` (all 10 pedestals, positions, ready/unready states, rect/proximity/pulse/draw), `TestLobbyMovementAndCollisions` (cardinal/diagonal speed normalization, all 4 room walls, all 4 pedestal collision directions), `TestLobbyPedestalInteractions` (`INTERACT`/`ATTACK` on ready pedestals, no switch on all 3 unready pedestals or empty space), `TestLobbyEntryAndSecretWarps` (normal re-entry, cleared bursts for `stage_05`/`stage_06`, and `stage_03`/`stage_04`/`stage_06` secret warps consuming `*_secret_warp` flags and placing hero at `(460, 222)` near `secret_03` or `(320, 230)` near `secret_01`), and `TestLobbyDecomposition` (isolated imports & acyclic DAG). |
| 5 | `.\venv\Scripts\python.exe -m unittest tests.test_lobby -v` passes 100% headlessly. | **Pass** (Agent-Verified) | Executed independently with dummy SDL drivers -> Exit code `0`, `Ran 16 tests in 0.083s`, `OK`. |

---

## Independent Verification Evidence

### Verified (Agent-Verified — Headless in Sandbox)

1. **Targeted Headless `unittest` Execution**:
   - Command:
     ```powershell
     $env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_lobby -v
     ```
   - Result: Exit code `0`, `Ran 16 tests in 0.083s`, `OK` (`pygame-ce 2.5.8`, `SDL 2.32.10`, `Python 3.14.4`).
   - Passing tests (16/16):
     - `TestLobbyDecomposition.test_entity_and_renderer_modules_import_and_execute_cleanly`
     - `TestLobbyDecomposition.test_lobby_module_imports_are_strictly_acyclic`
     - `TestLobbyEntryAndSecretWarps.test_cleared_stage_05_and_06_burst_celebratory_particles`
     - `TestLobbyEntryAndSecretWarps.test_normal_reentry_positions_near_exited_pedestals`
     - `TestLobbyEntryAndSecretWarps.test_stage_03_secret_warp_consumes_flag_and_positions_near_secret_03`
     - `TestLobbyEntryAndSecretWarps.test_stage_04_secret_warp_consumes_flag_and_positions_near_secret_01`
     - `TestLobbyEntryAndSecretWarps.test_stage_06_secret_warp_consumes_flag_and_positions_near_secret_03`
     - `TestLobbyMovementAndCollisions.test_cardinal_and_diagonal_movement_and_facing`
     - `TestLobbyMovementAndCollisions.test_pedestal_collision_clamping_from_all_directions`
     - `TestLobbyMovementAndCollisions.test_room_boundary_clamping_all_four_walls`
     - `TestLobbyPedestalInteractions.test_interact_and_attack_launch_ready_pedestals`
     - `TestLobbyPedestalInteractions.test_no_active_pedestal_ignores_interact`
     - `TestLobbyPedestalInteractions.test_unready_pedestals_do_not_trigger_transition`
     - `TestLobbyPedestalsCatalog.test_all_ten_pedestals_match_stage_ids_positions_and_ready_states`
     - `TestLobbyPedestalsCatalog.test_pedestal_rect_proximity_pulse_and_draw`
     - `TestLobbySmokeLifecycle.test_enter_events_update_and_draw_offscreen`

2. **Isolated Module Import & Bytecode Compilation Check (`PYTHONPATH` cleared)**:
   - Commands:
     ```powershell
     $env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -c "import src.entities.lobby.lobby_pedestal; import src.scenes.lobby.lobby_renderer; import src.scenes.lobby.lobby_stage; print('CLEAN_IMPORTS_OK')"
     $env:PYTHONPATH=$null; .\venv\Scripts\python.exe -m compileall -q src/entities/lobby src/scenes/lobby tests/test_lobby.py
     ```
   - Result: Exit code `0`, `CLEAN_IMPORTS_OK`.

3. **AST Import DAG & Module Metrics Check**:
   - `src/entities/lobby/__init__.py` (1L): package docstring only.
   - `src/entities/lobby/lobby_pedestal.py` (105L): imports `['math', 'pygame', 'src.core.constants']`.
   - `src/scenes/lobby/__init__.py` (1L): package docstring only.
   - `src/scenes/lobby/lobby_renderer.py` (211L): imports `['pygame', 'src.core.constants', 'src.entities.lobby.lobby_pedestal', 'src.shared.ui.text_renderer']`.
   - `src/scenes/lobby/lobby_stage.py` (192L): imports `['math', 'pygame', 'random', 'src.core.base_stage', 'src.core.constants', 'src.entities.lobby.lobby_pedestal', 'src.scenes.lobby.lobby_renderer', 'src.shared.fx.effects']`.
   - `tests/test_lobby.py` (413L): stdlib `unittest` + `pygame` + `tests.helpers`; zero third-party dependencies; zero rigid line-count gates.

4. **Behavioral Preservation Audit (`HEAD:stages/lobby/lobby_stage.py` vs refactored modules)**:
   - Line-by-line comparison confirmed exact preservation of:
     - `Pedestal` constants (`PEDESTAL_RADIUS=20`, `INTERACTION_RADIUS=42`, `PULSE_SPEED=3.0`, `BASE_WIDTH=36`, `BASE_HEIGHT=24`), geometry, pulse wrap, proximity check, stone base, aura glow, and floating golden seal crest.
     - All 10 pedestals in `create_default_pedestals()` (IDs, Portuguese titles/genres, `(x, y)` coordinates, colors, and `is_ready` flags).
     - Rendering order and exact coordinates/colors/Portuguese UI strings in `lobby_renderer.py` (room floor & perimeter walls → particles → pedestals → hero with drop shadow/tunic/sword/directional eyes → top bar & seals counter → bottom controls bar → pedestal tooltip).
     - Movement speed, diagonal `INV_SQRT_2` normalization, axis-separated room and pedestal collision clamping, interaction triggers (`INTERACT`/`ATTACK`), ambient particle timer/burst, re-entry coordinates, celebratory bursts (`stage_05`, `stage_06`), and secret warp flag consumption (`stage_03_secret_warp`, `stage_04_secret_warp`, `stage_06_secret_warp`).

### Not Verified (Requires User Verification Outside Sandbox)

- Interactive visual rendering, 60 FPS pacing, letterboxing, and movement/interaction feel cannot be observed under `SDL_VIDEODRIVER=dummy`.
- **Recommended Manual Playtest Steps for User**:
  1. Run `.\venv\Scripts\python.exe main.py`.
  2. Walk around the sanctuary with `WASD`/Arrow keys and verify diagonal speed feel, directional hero eyes, room wall bounds, and pedestal collision clamping.
  3. Approach both ready pedestals (`stage_01`..`stage_06`, `secret_02`) and unready pedestals (`stage_07`, `secret_01`, `secret_03`) to verify tooltips, seals counter, and portal launching with `E`/`Space`.

---

## Findings & Notes

- **Blocking Findings**: None (`0`).
- **Non-Blocking Notes**:
  1. **Spec vs Skill Precedence**: `spec-001` dictates `src/entities/lobby/*` and `src/scenes/lobby/*` rather than legacy root `stages/lobby/*` referenced in `.agent-harness/skills/pygame-architecture/SKILL.md` and `.agent-harness/skills/repo-awareness/SKILL.md`. Implementation adheres strictly to `spec-001`.
  2. **Scope Isolation**: Only files within `task-002` allowed scope were inspected/created for `lobby`; full-repo `unittest discover` was intentionally deferred per Wave 2 parallel execution guidance.
  3. **Minimality & Style**: Clean Python 3.10+ type annotations, pure rendering functions decoupled from mutable `LobbyStage` state, no unnecessary abstractions or extra dependencies.

---

## Lifecycle Recommendation

`task-002` satisfies all acceptance criteria and passes independent QA review. Eligible to transition `QA -> Complete` per `.agent-harness/state/state-machine.md`.
