# Task: task-005-06 — Automatic Boss Room Intro Dialogue & No Boss Back-Attack

- **Spec:** `spec-005` Revision 3 (`tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`)
- **Tier:** Lite
- **Status:** Complete
- **Assigned Files:**
  - `data/stage_07_void_cave/dialogues.json`
  - `src/systems/stage_07_void_cave/stage_07_content_loader.py` (only if loader needs to expose boss intro dialogue field)
  - `src/systems/stage_07_void_cave/stage_07_exploration.py`
  - `src/scenes/stage_07_void_cave/stage_07_scene.py`
  - `tests/test_stage_07_exploration_and_interactions.py`
  - `tests/test_stage_07_void_cave.py`
- **Relevant ACs:** AC-12, AC-12a, AC-23, AC-24.
- **Target Verification:** `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests`

## Requirements (`AC-12a`)
1. **Editable Boss Intro Dialogue (`data/stage_07_void_cave/dialogues.json`)**:
   - Add a `boss_intro_dialogue` (title + Portuguese lines) for the Final Boss (`Soberano do Vazio`) when entering Sala 5 (`sala_5_camara_chefe`). Keep it loaded cleanly via `stage_07_content_loader.py` (or existing dialogue catalog).
2. **Disable Boss Back/Flank Attacks & Auto-Trigger on Room 5 Entry (`stage_07_exploration.py`, `stage_07_scene.py`)**:
   - Never grant `player_advantage` against a boss (`is_boss == True`) via strike or contact (if a boss encounter ever triggers directly, force `neutral`).
   - As soon as the player enters `sala_5_camara_chefe` while the boss is alive (`boss.alive`), automatically trigger the boss intro dialogue overlay (using the existing `InscriptionReader` / dialogue modal so it matches the cave UI cleanly).
   - Immediately upon closing/finishing that boss intro dialogue, start the Final Boss battle with **`advantage = "neutral"`**.
   - Once the boss is defeated (`not boss.alive`), re-entering Sala 5 must NOT re-trigger the dialogue or battle, leaving the Seal Altar freely interactable.
3. **Tests (`tests/test_stage_07_exploration_and_interactions.py`, `tests/test_stage_07_void_cave.py`)**:
   - Verify entering Sala 5 with boss alive triggers the boss intro dialogue automatically and transitions directly into a `neutral` boss battle when dismissed.
   - Verify striking/flanking a boss from behind never yields `player_advantage`.
   - Verify re-entering Sala 5 after defeating the boss does NOT re-trigger dialogue/battle.
   - Run full `unittest discover -s tests` (headless SDL).

## Implementation Delta (`task-coder`)
- `data/stage_07_void_cave/dialogues.json`: Added editable `boss_intro_dialogue` (`title` + Portuguese `lines`) for `Soberano do Vazio`.
- `src/systems/stage_07_void_cave/stage_07_content_loader.py`: Loaded `boss_intro_dialogue` into `StageNarrativeData.inscriptions["boss_intro_dialogue"]` for `InscriptionReader` reuse without modifying unassigned model files.
- `src/systems/stage_07_void_cave/stage_07_exploration.py`: Forced `"neutral"` initiative for `is_boss` enemies in `determine_strike_advantage`, `determine_contact_advantage`, and `_resolve_enemy_encounter`; added `_check_boss_room_entry()` emitting `boss_intro_triggered` when entering a room with a living boss (and not when defeated).
- `src/scenes/stage_07_void_cave/stage_07_scene.py`: Enforced `"neutral"` for boss in `start_combat`; handled `boss_intro_triggered` by opening `boss_intro_dialogue` via `InscriptionReader` and immediately launching neutral boss combat in `_finish_inscription()` on close/finish.
- `tests/test_stage_07_exploration_and_interactions.py`: Added `test_boss_cannot_be_back_attacked_or_flanked_for_player_advantage` and `test_entering_boss_room_emits_boss_intro_only_while_boss_alive`.
- `tests/test_stage_07_void_cave.py`: Added `test_entering_boss_room_opens_intro_dialogue_and_starts_neutral_boss_battle`.

## Verification Evidence
- **Verified (Red → Green)**:
  - Red: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_exploration_and_interactions tests.test_stage_07_void_cave` → `FAILED (failures=3)` (all 3 new tests failed before implementation).
  - Green (full suite): `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests` → `Ran 211 tests in 1.210s — OK`.
- **Not Verified**: Interactive GUI playthrough (`.\venv\Scripts\python.exe main.py`) cannot run in headless sandbox.
