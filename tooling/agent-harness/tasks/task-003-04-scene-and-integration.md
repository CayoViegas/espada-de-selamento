# Task 003-04: Stage 07 Scene, Renderer, HUD & Lobby/Engine Integration

## Status
Complete

## Spec Reference
- `tooling/agent-harness/specs/spec-003-stage-07-void-cave-demo.md` (AC-01, AC-02, AC-03, AC-04, AC-07, AC-09, AC-12, AC-13, AC-15, AC-16, AC-18, AC-19, AC-21, AC-22, AC-23)

## Objective
Assemble `Stage07VoidCave(BaseStage)`, its dark-fantasy cosmic Void Cave renderer and HUD (with procedural fallbacks honoring `media_manifest.json`), integrate Stage 07 into `Engine` and `LobbyStage`, update structural/lobby tests and `README.md`, and add end-to-end headless tests covering all acceptance criteria.

## Dependencies
- `task-003-02`
- `task-003-03`

## Assigned Files
- Create `src/scenes/stage_07_void_cave/__init__.py`
- Create `src/scenes/stage_07_void_cave/stage_07_scene.py`
- Create `src/scenes/stage_07_void_cave/stage_07_renderer.py`
- Create `src/scenes/stage_07_void_cave/stage_07_hud.py`
- Modify `src/core/engine.py`
- Modify `src/entities/lobby/lobby_pedestal.py`
- Modify `src/scenes/lobby/lobby_stage.py`
- Modify `tests/test_project_structure_and_imports.py`
- Modify `tests/test_lobby.py`
- Create `tests/test_stage_07_void_cave.py`
- Modify `README.md`

## Requirements
1. **Scene Orchestrator (`stage_07_scene.py`)**:
   - Subclasses `BaseStage` cleanly (`enter`, `exit`, `handle_event`, `update`, `draw`).
   - Manages clean modal sub-states:
     - `EXPLORE`: top-down movement, interact (`E`/`Enter`/`Space`), quick-action/inventory menu (`TAB`/`I` or `1..6` hotkeys: place Bear Trap, throw Bait, light Torch, use Bandage/Herb/Ration).
     - `COMBAT`: turn-based surgical combat UI (select Action -> select Body Part or Item, clearly showing telegraphed attacks and Guard option).
     - `COIN_FLIP`: interactive Cara ou Coroa overlay (choose Cara/Coroa, toggle Lucky Coin if owned, animated flip & clear outcome).
     - `DIALOGUE`: branching dialogue box with speaker name, text, and selectable options.
     - `VICTORY`: celebrates claiming the 7th Cosmic Seal (`game_state.collect_seal("stage_07")`), offers return to Lobby (`E`/`Enter`/`ESC`) or Replay (`R`).
     - `GAME_OVER`: clear defeat screen (death by HP=0 or fatal collapse) with `R` to restart Stage 07 and `ESC` to return to Lobby.
   - Universal shortcuts always work: `ESC` returns to Lobby, `R` resets Stage 07 cleanly.
2. **Renderer & HUD (`stage_07_renderer.py`, `stage_07_hud.py`)**:
   - Cohesive retro dark-fantasy cosmic aesthetic of *A Espada de Selamento* (`640x360` internal surface):
     - Void Cave stone floors/walls, purple/crimson corruption veins, torchlight darkness overlay expanding when Torch is lit, sanity distortion tint when Mind is low.
     - Player sprite with Espada de Selamento, visible Bear Traps (armed/snapped), Dropped Bait, pickups, Risk Altar, Cosmic Seal Altar, and distinct enemy visuals (showing severed legs visually on trapped pursuer!).
     - Combat view with enemy silhouette & selectable body-part hitboxes/cards showing HP/status (`Íntegro`, `Ferido`, `Decepado`), telegraphed warning banner, and action menu.
     - Compact, legible HUD in Portuguese: HP, Fome (Escassez), Mente & Tocha (Pressão Ambiental), active afflictions (Sangramento, Infecção, Braço/Pernas), Moedas da Sorte count, and quick-key hints.
   - Uses `Stage07Media` so custom sprites/portraits/SFX from `media_manifest.json` are rendered/played when present, with full procedural fallbacks when absent.
3. **Engine & Lobby Integration**:
   - `src/core/engine.py`: register `"stage_07": Stage07VoidCave`.
   - `src/entities/lobby/lobby_pedestal.py`: flip `stage_07` pedestal `is_ready = True`.
   - `src/scenes/lobby/lobby_stage.py`: handle `previous_stage_id == "stage_07"` (position player near `(180.0, 222.0)` + golden/cyan seal burst if `stage_07_cleared`).
   - `README.md`: add Stage 7 row to the playable stages table with its controls.
4. **Tests**:
   - Update `tests/test_project_structure_and_imports.py` (`STAGE_OWNERSHIP_PREFIXES` and `EXPECTED_STAGE_IDS` to include `stage_07_void_cave` / `stage_07`).
   - Update `tests/test_lobby.py` if needed for the active `stage_07` pedestal & return positioning.
   - Create `tests/test_stage_07_void_cave.py` covering end-to-end headless scene execution (rendering, inputs, combat, trap->combat persistence, coin flip with lucky coin, non-violent pacifist clear, seal collection without double-counting, game over & restart `R`, and return to lobby `ESC`).
   - Run the FULL repository test suite (`.\venv\Scripts\python.exe -m unittest discover -s tests`) and verify 100% pass with zero regressions.

## Acceptance Criteria
- Full repository test suite passes cleanly under headless Pygame (`$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'`).
- `Stage07VoidCave` integrates with Lobby, `GameState`, and `Engine` without breaking any existing stage.
- All 23 Acceptance Criteria of `spec-003` are demonstrably satisfied.

## Implementation Summary
- Created `Stage07VoidCave(BaseStage)` in `src/scenes/stage_07_void_cave/stage_07_scene.py` orchestrating modal states (`EXPLORE`, `COMBAT`, `COIN_FLIP`, `DIALOGUE`, `VICTORY`, `GAME_OVER`), universal shortcuts (`ESC` -> Lobby, `R` -> reset), quick hotkeys (`1..6`, `I`/`TAB`), flee grace period, combat item menu filtered by `category == "consumable"` (QA note from Task 003-02), and 7th Cosmic Seal collection via `game_state.collect_seal("stage_07")`.
- Created `src/scenes/stage_07_void_cave/stage_07_renderer.py` with retro dark-fantasy cosmic Void Cave visuals (`640x360`), `Stage07MediaStore` sprite/tile/portrait hooks with full procedural fallbacks, torchlight vignette, low-Mind sanity distortion, visible armed/snapped Bear Traps, Dropped Bait, Risk Interactable, Seal Altar, visually severed legs on trapped pursuers, surgical body-part combat UI with telegraphed warning banner, interactive Coin Flip overlay with Lucky Coin toggle, branching Dialogue overlay, Victory screen, and Game Over screen.
- Created `src/scenes/stage_07_void_cave/stage_07_hud.py` with compact Portuguese HUD (HP/effective max HP, Fome, Mente & Tocha Rúnica, Moedas da Sorte, active functional afflictions, nearby interact prompts, quick-key hints, and Mochila/Condições overlay).
- Integrated `"stage_07": Stage07VoidCave` in `src/core/engine.py`, activated the `stage_07` pedestal (`is_ready = True`) in `src/entities/lobby/lobby_pedestal.py`, added `previous_stage_id == "stage_07"` return positioning `(180.0, 222.0)` + golden/cyan seal burst particles in `src/scenes/lobby/lobby_stage.py`, and documented Stage 7 in `README.md`.
- Updated `tests/test_project_structure_and_imports.py`, `tests/test_lobby.py`, and `tests/test_core_engine.py` (to register `"stage_07"` in `TestEngineAndStageSmoke.EXPECTED_STAGES`), and added `tests/test_stage_07_void_cave.py` covering end-to-end headless scene execution across all Stage 07 flows.

## Changed Files
- Created `src/scenes/stage_07_void_cave/__init__.py`
- Created `src/scenes/stage_07_void_cave/stage_07_hud.py`
- Created `src/scenes/stage_07_void_cave/stage_07_renderer.py`
- Created `src/scenes/stage_07_void_cave/stage_07_scene.py`
- Created `tests/test_stage_07_void_cave.py`
- Modified `src/core/engine.py`
- Modified `src/entities/lobby/lobby_pedestal.py`
- Modified `src/scenes/lobby/lobby_stage.py`
- Modified `tests/test_project_structure_and_imports.py`
- Modified `tests/test_lobby.py`
- Modified `tests/test_core_engine.py`
- Modified `README.md`
- Modified `tooling/agent-harness/tasks/task-003-04-scene-and-integration.md`

## Verification
- Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests -v`
- Result: `Ran 209 tests in 1.258s — OK` (zero failures, zero errors, zero regressions; `assets/.gitkeep` untouched).
