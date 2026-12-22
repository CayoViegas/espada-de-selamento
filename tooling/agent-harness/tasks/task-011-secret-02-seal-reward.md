# Task — `task-011`

## Metadata

- **Task ID**: `task-011`
- **Title**: Grant `"secret_02"` seal on Hypercube exit portal completion, update victory banner, and update regression tests
- **Spec**: `tooling/agent-harness/specs/spec-002-secret-02-seal-reward.md`
- **Plan**: `tooling/agent-harness/plans/plan-002-secret-02-seal-reward.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-011-secret-02-seal-reward.md` (`PASS`)
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture`

## Scope (Allowed Files)

- `src/systems/secret_02_shifter/secret_02_shifter_system.py`
- `src/scenes/secret_02_shifter/secret_02_renderer.py`
- `tests/test_secret_02_shifter.py`
- `tooling/agent-harness/tasks/task-011-secret-02-seal-reward.md`

Do NOT modify `src/states/game_state.py` (`TOTAL_SEALS` must remain `7`), `src/scenes/lobby/*`, or any other stage's files.

## Acceptance Criteria

1. **TDD**: Update/add tests in `tests/test_secret_02_shifter.py` first (confirming Red failure on current code), then implement the minimal production changes and confirm Green pass.
2. **Automatic seal reward (AC 1)**: Reaching the Module F exit portal with `has_key == True` calls `stage.game_state.collect_seal("secret_02")`, setting `"secret_02"` in `game_state.collected_seals`, `game_state.flags["secret_02_cleared"] == True`, and incrementing `game_state.seals_collected` by 1.
3. **Locked portal safety (AC 2)**: Reaching the exit portal with `has_key == False` does NOT clear the stage and does NOT add `"secret_02"` to `game_state.collected_seals`.
4. **Idempotency (AC 3)**: Clearing `secret_02` multiple times (e.g., after reset or re-entry) keeps `game_state.seals_collected` incremented only once for `"secret_02"`.
5. **Lobby counter compatibility (AC 4)**: `GameState.TOTAL_SEALS` remains `7` and `game_state.seals_collected` reflects `"secret_02"` cleanly when rendered in Lobby HUD.
6. **Victory banner update (AC 5)**: The victory banner in `src/scenes/secret_02_shifter/secret_02_renderer.py` clearly informs the player in Portuguese that the seal was earned (fitting cleanly inside the `640×360` panel) while keeping `[ESC] Voltar ao Santuário  |  [R] Jogar Novamente`.
7. **Full regression suite green (AC 7)**: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` passes 100% (exit code 0).

## Implementation Summary

- **Changed Files**:
  - `src/systems/secret_02_shifter/secret_02_shifter_system.py`: Updated `_check_exit_portal` so reaching the unlocked exit portal (`has_key == True`) calls `stage.game_state.collect_seal("secret_02")`, idempotently adding `"secret_02"` to `game_state.collected_seals`, setting `game_state.flags["secret_02_cleared"] = True`, and incrementing `game_state.seals_collected` while leaving `GameState.TOTAL_SEALS == 7` untouched.
  - `src/scenes/secret_02_shifter/secret_02_renderer.py`: Updated the `is_level_cleared` victory banner in `draw_hud` (panel resized to `380×84`, centered within `640×360`) to add `"SELO DO HIPERCUBO CONQUISTADO!"` between `"PORTAL DO HIPERCUBO ALCANÇADO!"` and `"[ESC] Voltar ao Santuário  |  [R] Jogar Novamente"`.
  - `tests/test_secret_02_shifter.py`: Replaced the legacy non-seal assertion with `test_portal_stays_locked_without_key_then_grants_seal_on_clear`, added `test_clearing_secret_02_twice_is_idempotent`, and added `test_victory_banner_communicates_seal_and_fits_virtual_screen`.

## Verification Evidence

### Automated Headless Checks — **Verified**

1. **TDD Red (before production edits)**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_secret_02_shifter -v`
   - Result: Exit code `1` — `Ran 14 tests in 0.064s — FAILED (failures=3)`:
     - `test_portal_stays_locked_without_key_then_grants_seal_on_clear`: `AssertionError: 'secret_02' not found in set()`
     - `test_clearing_secret_02_twice_is_idempotent`: `AssertionError: 0 != 1`
     - `test_victory_banner_communicates_seal_and_fits_virtual_screen`: `AssertionError: False is not true : Expected seal reward message in victory banner`

2. **TDD Green (after production edits)**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_secret_02_shifter -v`
   - Result: Exit code `0` — `Ran 14 tests in 0.061s — OK`

3. **Full Regression Suite**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`
   - Result: Exit code `0` — `Ran 162 tests in 0.917s — OK`

### Interactive Visual / Gameplay Check — **Not Verified (User Verification Recommended)**

- Run `.\venv\Scripts\python.exe main.py`, enter *O Hipercubo Fraturado* (`secret_02`), collect the key in Module `[D]`, reach the exit portal in Module `[F]`, confirm the victory banner (`"SELO DO HIPERCUBO CONQUISTADO!"`) reads cleanly at `640×360`, press `ESC` to return to the Sanctuary, and confirm `★ SELOS: 1/7` increments.
