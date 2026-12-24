# QA Report: task-005-03 — Stage 07 Battle UI, Scene Integration & Lobby Update

- **Spec:** `spec-005` (`tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`)
- **Task:** `tooling/agent-harness/tasks/task-005-03-scene-battle-ui-and-lobby-integration.md`
- **Verdict:** **PASS**

## Scope & Minimality Check
- **Verified:** Only assigned files were modified for this task (`stage_07_hud.py`, `stage_07_renderer.py`, `stage_07_scene.py`, `src/scenes/stage_07_void_cave/__init__.py`, `lobby_pedestal.py`, `tests/test_stage_07_void_cave.py`); `tests/test_lobby.py` required no changes and passes cleanly.
- **Verified:** `assets/.gitkeep` is untouched (0 bytes, sole file in `assets/`).

## Acceptance Criteria Verification
- **AC-01–AC-03 (Stage 07 Replacement, Seal Award, Defeat & Shortcuts):** **Verified.** Legacy Fear & Hunger loop fully replaced by EarthBound solo RPG flow. Lobby pedestal `stage_07` updated to `"EarthBound Solo RPG"` with `is_ready = True` and `TOTAL_SEALS = 8`. Boss climax via `Prece` unlocks the Seal Altar, awarding `stage_07_cleared = True` without double-counting and returning to Lobby near pedestal. Defeat triggers strictly when rolling `displayed_hp` reaches `0`. Universal `ESC` (Lobby) and `R` (Restart) shortcuts execute in all modes.
- **AC-20–AC-22 (Battle UI Layout):** **Verified.** `BATTLE_HUD_TOP_Y = 252` preserves the upper 70% viewport 100% free of HUD/text/panels (verified via `TextRenderer` spy assertions) while rendering the Void Cave corridor perspective, centered enemy battle art (plus purely visual boss barrier aura), and protagonist back sprite in lower-middle foreground. Bottom 30% bar splits into left command menu (`Atacar`, data-driven `Prece`, `Mochila`, `Defender`, `Fugir`) and right status panel (protagonist name, animated Rolling HP odometer + bar with target marker, effective Courage, `[VERTIGEM]` badge, combat message area, and 6-slot backpack + selected item description) with clean non-overlapping vertical layout.
- **AC-23–AC-24 (Theme, Data-Driven Fallbacks & Headless Tests):** **Verified.** Portuguese *A Espada de Selamento* theme, JSON-driven content, procedural fallbacks via `Stage07MediaStore`, and deterministic headless tests passing.

## Independent Verification Commands
- **Verified (Targeted):**
  `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_void_cave tests.test_lobby -v`
  → `Ran 27 tests in 0.099s — OK`
- **Verified (Full Suite):**
  `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests`
  → `Ran 204 tests in 1.074s — OK`
- **Not Verified (Interactive Visuals/Feel):** Running `.\venv\Scripts\python.exe main.py` requires a live user display outside the headless sandbox. Recommended user check: enter Stage 7 from the Lobby pedestal, trigger combat to inspect the upper art viewport / protagonist back sprite / bottom HUD bar legibility, test Rolling HP pacing, read the Sala 4 inscription, and complete the boss battle with `Prece`.
