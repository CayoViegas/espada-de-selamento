# QA Report: Task 003-04 — Stage 07 Scene, Renderer, HUD & Lobby/Engine Integration

## Verdict
**PASS**

## Reviewed Artifacts
- Task: `tooling/agent-harness/tasks/task-003-04-scene-and-integration.md`
- Spec: `tooling/agent-harness/specs/spec-003-stage-07-void-cave-demo.md`
- Implementation:
  - `src/scenes/stage_07_void_cave/__init__.py`
  - `src/scenes/stage_07_void_cave/stage_07_scene.py`
  - `src/scenes/stage_07_void_cave/stage_07_renderer.py`
  - `src/scenes/stage_07_void_cave/stage_07_hud.py`
  - `src/core/engine.py`
  - `src/entities/lobby/lobby_pedestal.py`
  - `src/scenes/lobby/lobby_stage.py`
  - `README.md`
- Tests:
  - `tests/test_stage_07_void_cave.py`
  - `tests/test_lobby.py`
  - `tests/test_project_structure_and_imports.py`
  - `tests/test_core_engine.py`

## Verification Summary (Agent-Verified vs. User-Verified)

### Agent-Verified (Headless Sandbox)
- **Full Repository Test Suite**:
  - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests -v`
  - Result: **`Ran 209 tests in 1.203s — OK`** (0 failures, 0 errors, 0 regressions).
- **Repository Hygiene & Architecture**:
  - `assets/` contains only `.gitkeep` (no media assets added).
  - All `stage_07_void_cave` modules carry the `stage_07_` filename prefix under `src/{entities,systems,scenes}/stage_07_void_cave/`.
  - Import graph is strictly acyclic with zero cross-stage or legacy root imports (`test_project_structure_and_imports.py`).
  - `Engine` registers `"stage_07": Stage07VoidCave` (`BaseStage` subclass) and cycles all 9 registered stages cleanly (`test_core_engine.py`, `test_project_structure_and_imports.py`).

### Not Verified / Pending User Verification (Interactive GUI)
- Interactive visual/gameplay playtest via `.\venv\Scripts\python.exe main.py` has **not** been executed (unavailable in headless sandbox).
- Recommended manual checks for the user:
  1. Walk to the **Stage 7: Caverna do Vazio** pedestal in the Lobby (`E`/`Espaço`), confirm entry, and verify return positioning + golden/cyan seal burst after clearing.
  2. Inspect visual readability on `640x360` scaled window: top/bottom HUD bars, torchlight vignette expansion (`3`), low-Mind purple sanity distortion, and `I`/`TAB` Mochila & Condições overlay.
  3. Test Bear Trap (`1`) on the Void Pursuer in Corridor 2, confirm visual leg-severing on map and persistence into surgical combat.
  4. Test Combat UI: target body-part cards, telegraphed warning banner, `Guardar` blocking coin-flip, `Itens` consumable submenu, and Cara ou Coroa + Moeda da Sorte (`L`) overlay.
  5. Test non-violent path: drop Bait (`2`) to distract Void Hound, pacify Void Adept via branching dialogue (`E`), claim the 7th Cosmic Seal at the Altar, and confirm `ESC` (Lobby) and `R` (Restart) work across all modes including Game Over.

## Acceptance Criteria Check

| Criterion | Status | Evidence |
| :--- | :--- | :--- |
| **AC-01** Lobby pedestal active, entry & return positioning | **Verified (Headless)** | `lobby_pedestal.py` sets `stage_07` `is_ready = True`; `engine.py` registers `"stage_07": Stage07VoidCave`; `lobby_stage.py` positions returning player at `(180.0, 222.0)` near `(180, 260)` pedestal with 36 golden/cyan seal burst particles when `stage_07_cleared`. Covered by `tests/test_lobby.py`. |
| **AC-02** Reachable Seal Altar & idempotent 7th Seal claim | **Verified (Headless)** | `stage_07_scene.py` handles `seal_claimed` via `game_state.collect_seal("stage_07")` and transitions to `MODE_VICTORY`. Idempotency without double-counting verified in `test_pacifist_non_violent_clear_claims_seal_without_double_counting`. |
| **AC-03** Game Over state & universal `ESC`/`R` shortcuts | **Verified (Headless)** | `handle_event()` processes `K_ESCAPE` -> Lobby and `K_r` -> `reset_stage()` unconditionally before mode dispatch; `MODE_GAME_OVER` triggers on HP=0 / fatal collapse with `R` / `ESC` prompts. Covered in `test_universal_shortcuts_esc_returns_to_lobby_and_r_resets_stage` and `test_game_over_state_triggers_on_zero_hp_and_supports_restart_or_lobby`. |
| **AC-04** Pacifist non-violent clear supported | **Verified (Headless)** | Full non-violent path (bait distraction + dialogue pacification + Seal Altar) completes with `enemies_defeated_in_combat == 0` and displays `"Caminho da Astúcia"` badge on `MODE_VICTORY`. |
| **AC-05 / AC-06** Zero XP & resource-cost framing | **Verified (Headless)** | `player.xp` remains `0`; HUD (`SEM XP`), combat header (`ZERO XP: Lutar consome recursos`), inventory (`XP: 0`), and post-combat message (`Nenhum XP foi ganho.`) reinforce combat avoidance. |
| **AC-07 .. AC-10** Surgical combat, body parts, telegraphs & Guard | **Verified (Headless)** | `stage_07_scene.py` and `stage_07_renderer.py` wire `strike`, `heavy_strike` (gated by `can_heavy_strike()`), `guard`, `item`, and `flee`, body-part cards with HP/status/hit%, silhouette with severed parts, and pulsing telegraphed warning banner. |
| **AC-11 / AC-12** Functional damage & readable HUD/consumables | **Verified (Headless)** | `stage_07_hud.py` shows active afflictions in bottom strip and detailed practical effects in `Mochila e Condições` (`I`/`TAB`). Hotkeys `3..6` and combat `item` submenu (filtered by `category == "consumable"`, resolving Task 003-02 QA note) treat specific conditions. |
| **AC-13 / AC-14** Attrition pair (Fome + Mente/Tocha) & finite supplies | **Verified (Headless)** | Top HUD renders HP/effective max HP, Fome %, Mente %, Tocha timer / `Escuridão!`, and supply counts; renderer draws torchlight darkness overlay and low-Mind sanity distortion. |
| **AC-15 .. AC-17** Coin Flip + Lucky Coin overlay | **Verified (Headless)** | `MODE_COIN_FLIP` supports Cara/Coroa selection (`LEFT`/`RIGHT`), Lucky Coin toggle (`L`/`TAB`/`SHIFT`) throwing 2 coins, and clear result rendering for both combat telegraphs and map Risk Interactable. |
| **AC-18 / AC-19** Bear Trap -> combat persistence & non-violent interactions | **Verified (Headless)** | Hotkey `1` places Bear Trap that severs pursuer legs on map (rendered visually with `"Sem Pernas"`) and persists into `CombatSession`. Hotkey `2` drops Bait (`"Distraído!"`) and `E` opens branching Dialogue (`"Pacificado"`). |
| **AC-21** Asset hooks with procedural fallbacks | **Verified (Headless)** | `Stage07MediaStore` hooks (`get_sprite`, `get_tile`, `get_portrait`, `play_sfx`) are wired across exploration, combat, dialogue, and audio cues with full procedural/no-op fallbacks when `assets/` is empty. |
| **AC-22** Automated headless test coverage | **Verified (Headless)** | `tests/test_stage_07_void_cave.py` exercises lifecycle, shortcuts, inventory, bear trap -> combat, pacifist clear, combat consumables, coin flip + lucky coin, low-Mind rendering, telegraphed combat flow, and game over. |
| **AC-23** Thematic cohesion with *A Espada de Selamento* | **Verified (Headless)** | Portuguese UI/text, Espada de Selamento sword rendering and terminology, Caverna do Vazio palette, 7º Selo Cósmico, Tocha Rúnica, and `README.md` Stage 7 entry are consistent with the anthology. |

## Non-Blocking Observations
1. `src/scenes/stage_07_void_cave/stage_07_hud.py` imports `COLOR_BLACK` and `COLOR_DARK_GRAY` without using them (minor unused imports).
2. Existing test method names `test_engine_registers_all_eight_stages_at_final_module_paths`, `test_headless_smoke_all_eight_stages` (`tests/test_core_engine.py`), and `test_engine_bootstrap_and_full_cycle_across_all_eight_stages` (`tests/test_project_structure_and_imports.py`) now test all 9 registered stages (`lobby`, `stage_01..07`, `secret_02`) — purely cosmetic naming.

## Conclusion
Task 003-04 satisfies all assigned requirements and acceptance criteria with clean modularity, zero regressions across all 209 headless tests, and complete wiring of Stage 07 into `Engine`, `LobbyStage`, `LobbyPedestal`, and `README.md`. Task status transitioned `QA -> Complete`.
