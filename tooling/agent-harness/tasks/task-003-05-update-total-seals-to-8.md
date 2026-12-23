# Task 003-05: Update Global Cosmic Seals Maximum (`TOTAL_SEALS`) from 7 to 8

## Status
Complete

## Spec Reference
- `tooling/agent-harness/specs/spec-003-stage-07-void-cave-demo.md` (AC-02 — Revision Record 2)

## Objective
Update the global Cosmic Seals maximum (`GameState.TOTAL_SEALS`) and any Lobby HUD / test assertions from `7` to `8` so that the Lobby HUD accurately reflects all 8 currently playable seal-granting stages (`stage_01` through `stage_07` + `secret_02`).

## Assigned Files
- Modify `src/states/game_state.py`
- Inspect (and modify only if hardcoded) `src/scenes/lobby/lobby_renderer.py`
- Inspect and update any tests asserting `TOTAL_SEALS == 7` or `"/7"` (e.g., `tests/test_core_engine.py`, `tests/test_lobby.py`, `tests/test_secret_02_shifter.py`, `tests/test_stage_07_void_cave.py`)

## Requirements
1. Set `GameState.TOTAL_SEALS = 8` in `src/states/game_state.py`.
2. Verify `src/scenes/lobby/lobby_renderer.py` renders the seal counter using `game_state.TOTAL_SEALS` (yielding `Selos Cósmicos: X / 8` or equivalent) and has no hardcoded `7`.
3. Update existing unit tests that assert `TOTAL_SEALS == 7` (or `"/7"`) to assert `8`, and ensure a test explicitly verifies that collecting all 8 seals (`stage_01`..`stage_07` + `secret_02`) reaches `8 / 8` and Lobby HUD displays `8`.
4. Run the FULL repository test suite under headless Pygame: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests -v` and ensure 100% pass.

## Acceptance Criteria
- `GameState.TOTAL_SEALS == 8`.
- Lobby HUD renders the maximum seal count as `8`.
- Full repository `unittest` suite passes with zero regressions.

## Implementation Summary
- Updated `GameState.TOTAL_SEALS` from `7` to `8` in `src/states/game_state.py` to reflect all 8 playable seal-granting stages (`stage_01`–`stage_07` + `secret_02`).
- Updated the fallback default in `src/scenes/lobby/lobby_renderer.py` (`getattr(game_state, "TOTAL_SEALS", 8)`) so no hardcoded `7` remains in the Lobby HUD renderer.
- Followed Red-Green-Refactor: updated existing assertions and added explicit 8-seal collection and Lobby HUD rendering (`★ SELOS: 0/8` -> `★ SELOS: 8/8`) tests, verified expected Red failures (5 failures), applied implementation changes, and verified full repository test suite pass.

## Changed Files
- `src/states/game_state.py`
- `src/scenes/lobby/lobby_renderer.py`
- `tests/test_core_engine.py`
- `tests/test_lobby.py`
- `tests/test_secret_02_shifter.py`

## Verification Output
Command:
```powershell
$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests -v
```
Result:
```text
Ran 211 tests in 1.151s

OK
```
