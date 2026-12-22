# Task — `task-002`

## Metadata

- **Task ID**: `task-002`
- **Title**: Decompose `lobby` stage into cohesive entity, renderer, and scene modules with regression tests
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Plan**: `tooling/agent-harness/plans/plan-001-modular-codebase-refactoring.md`
- **Research**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-002-refactor-lobby.md` (`PASS`)
- **Depends On**: `task-001`
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture`

## Scope (Allowed Files ONLY — Safe for Parallel Wave 2)

- `src/entities/lobby/__init__.py`
- `src/entities/lobby/lobby_pedestal.py` (`Pedestal`, `create_default_pedestals`)
- `src/scenes/lobby/__init__.py`
- `src/scenes/lobby/lobby_renderer.py` (room/walls, hero sprite, top seal bar, tooltip/HUD)
- `src/scenes/lobby/lobby_stage.py` (`LobbyStage` orchestration, `enter` with secret warps, movement/collisions/interactions)
- `tests/test_lobby.py`

Do NOT modify `main.py`, `src/core/*`, `src/states/*`, `src/shared/*`, or any other stage's files.

## Acceptance Criteria

1. Follow TDD: write `tests/test_lobby.py` covering lobby invariants before/during refactoring and ensure all tests pass before and after decomposition.
2. `lobby_stage.py` (previously 403L) is cleanly decomposed into `src/entities/lobby/lobby_pedestal.py`, `src/scenes/lobby/lobby_renderer.py`, and `src/scenes/lobby/lobby_stage.py` with no circular imports (`entities` → `scenes/renderer` → `scenes/lobby_stage`).
3. `LobbyStage` class signature and public contract in `src.scenes.lobby.lobby_stage` remain 100% compatible with `src/core/engine.py`.
4. `tests/test_lobby.py` verifies:
   - Smoke lifecycle (`enter`, `handle_event`, multi-tick `update`, offscreen `draw`);
   - All 10 pedestals created with exact ready/unready states and stage IDs;
   - Room boundary & pedestal collision clamping;
   - Interacting near a ready pedestal calls `scene_manager.switch_to(stage_id)`, while unready pedestals do not trigger transition;
   - Secret warp contracts in `enter("stage_03")`, `enter("stage_04")`, `enter("stage_06")` consume (`pop`) their `*_secret_warp` flags and position the hero next to `secret_03` `(460, 222)` or `secret_01` `(320, 230)`.
5. `.\venv\Scripts\python.exe -m unittest tests.test_lobby -v` passes 100% headlessly.

## Implementation Summary

Followed strict TDD (Red-Green-Refactor) to decompose `src/scenes/lobby/lobby_stage.py` (previously 403 lines) into cohesive domain modules with a strictly acyclic import DAG (`lobby_pedestal` → `lobby_renderer` → `lobby_stage`):

1. **Characterization baseline**: Added behavioral regression tests in `tests/test_lobby.py` covering smoke lifecycle, all 10 pedestals, movement/diagonal normalization, room & pedestal collision clamping, ready vs. unready interactions, re-entry positioning, celebratory bursts, and `stage_03`/`stage_04`/`stage_06` secret warps; verified 14/14 passing on the unrefactored code.
2. **Red phase**: Added `TestLobbyDecomposition` asserting the extracted `lobby_pedestal` and `lobby_renderer` modules and acyclic imports; verified failure (`ModuleNotFoundError` / `FileNotFoundError`) prior to refactoring.
3. **Green & Refactor**:
   - Extracted `Pedestal` and `create_default_pedestals()` to `src/entities/lobby/lobby_pedestal.py`.
   - Extracted room/walls, hero sprite, top seal bar, bottom controls bar, and pedestal tooltip rendering into pure rendering functions (`draw_room`, `draw_hero`, `draw_top_bar`, `draw_controls_bar`, `draw_pedestal_tooltip`, `draw_lobby`) in `src/scenes/lobby/lobby_renderer.py`.
   - Kept `LobbyStage` in `src/scenes/lobby/lobby_stage.py` focused on stage orchestration, `enter()` re-entry/secret warps, movement/collisions/interactions, and delegating rendering to `draw_lobby(...)` while preserving 100% compatibility with `src/core/engine.py`.

## Changed Files & Line Counts

| File | Action | Lines | Role |
|---|---|---:|---|
| `src/entities/lobby/__init__.py` | Created | 1 | Lobby entities package marker |
| `src/entities/lobby/lobby_pedestal.py` | Created | 105 | `Pedestal` entity & `create_default_pedestals()` catalog |
| `src/scenes/lobby/lobby_renderer.py` | Created | 211 | Sanctuary room, hero, seal bar, controls bar & tooltip rendering |
| `src/scenes/lobby/lobby_stage.py` | Modified | 192 | `LobbyStage` orchestration, secret warps, movement/collisions/interactions (down from 403L) |
| `tests/test_lobby.py` | Created | 413 | 16 headless regression, characterization & DAG tests |

*(Unchanged in scope: `src/scenes/lobby/__init__.py` remains 1 line.)*

## Verification

### Automated Headless Verification — **Verified**

- **Baseline (pre-refactor)**:
  - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_lobby -v`
  - Result: `Ran 14 tests in 0.077s — OK`
- **Red Phase (decomposition tests added pre-extraction)**:
  - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_lobby -v`
  - Result: `Ran 16 tests in 0.073s — FAILED (errors=2)` (`ModuleNotFoundError: No module named 'src.entities.lobby'`, `FileNotFoundError`)
- **Post-Refactor (Green)**:
  - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_lobby tests.test_core_engine -v`
  - Result: `Ran 28 tests in 0.173s — OK` (`pygame-ce 2.5.8`, `SDL 2.32.10`, `Python 3.14.4`)

### Interactive Visual / Gameplay Verification — **Not Verified** (Awaiting User Verification)

Sandbox uses `SDL_VIDEODRIVER=dummy`; interactive rendering and control feel require manual confirmation by running:

```powershell
.\venv\Scripts\python.exe main.py
```

Manual checks:
- Walk around the sanctuary with `WASD`/arrows and confirm wall and pedestal collision feel and directional hero eyes.
- Stand near ready pedestals (`stage_01`..`stage_06`, `secret_02`) and unready pedestals (`stage_07`, `secret_01`, `secret_03`) to verify tooltips, seals counter, and portal launching with `E`/`Space`.

