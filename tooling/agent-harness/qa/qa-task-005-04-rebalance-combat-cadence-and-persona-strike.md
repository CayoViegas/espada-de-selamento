# QA Report: task-005-04 — Rebalance, Stepped Combat Cadence & Persona Overworld Strike

- **Spec:** `spec-005` Revision 2 (`tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`)
- **Task:** `tooling/agent-harness/tasks/task-005-04-rebalance-combat-cadence-and-persona-strike.md`
- **Verdict:** **PASS**
- **Reviewed On:** 2026-12-24

## Scope & Minimality
- **Verified:** `git status --short` confirms only the 8 assigned code/data/test files were modified (`data/stage_07_void_cave/enemies.json`, `data/stage_07_void_cave/rooms.json`, `src/entities/stage_07_void_cave/stage_07_models.py`, `src/systems/stage_07_void_cave/stage_07_combat.py`, `src/systems/stage_07_void_cave/stage_07_exploration.py`, `tests/test_stage_07_content_and_models.py`, `tests/test_stage_07_combat_and_survival.py`, `tests/test_stage_07_exploration_and_interactions.py`), alongside harness docs.
- **Verified:** `assets/.gitkeep` is untouched; no files added under `assets/`.

## Acceptance Criteria Audit
- **AC-05 / AC-11a (Rebalance & Rolling HP Rate) — Verified:**
  - `rooms.json` and `Stage07Catalog` set `rolling_hp_rate` to `4.5` HP/s.
  - `enemies.json` rebalanced for solo 120 HP / 6-slot backpack: `easy` (24–28 HP / 8–10 dmg), `medium` (44–50 HP / 14–16 dmg), `hard` (72 HP / 18–22 dmg), `boss` (105 HP / 20–25 dmg).
- **AC-04 / AC-05 / AC-05a / AC-20a / AC-22a (Stepped Combat Engine) — Verified:**
  - `CombatSession` separates combat into timed phases (`intro`, `player_turn`, `player_feedback`, `enemy_feedback`, `victory`, `defeat`, `fled`) with `can_player_act` and `skip_feedback_phase()`.
  - Downward player `displayed_hp` drain is strictly gated to `phase == "player_turn"`, pausing during locked feedback/intro phases; upward heal roll remains responsive.
  - `enemy_displayed_hp` rolls smoothly toward `enemy.hp` at `40.0` HP/s; `CombatVisualEvent` popups, hit-flash/shake timers, `is_player_hp_rolling`, `is_player_in_mortal_danger`, and `is_enemy_hp_rolling` are exposed for HUD/renderer consumption.
- **AC-12 (Fair Overworld Vision & Persona Strike) — Verified:**
  - Enemies patrol waypoints and only alert/chase when the player enters their frontal vision cone (`vision_cone_cos = 0.35`) with a reaction delay (`0.35s`) and smooth turning (`_rotate_facing_toward`, no instant snap-face).
  - `trigger_player_strike()` + `determine_strike_advantage()` yields `player_advantage` on side/back hits, `neutral` on front hits, and `enemy_advantage` on enemy body contact without strike, while preserving `< 100%` probabilistic Auto-Win for `easy` enemies.

## Verification Evidence
- **Verified (Headless Sandbox):**
  - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_content_and_models tests.test_stage_07_combat_and_survival tests.test_stage_07_exploration_and_interactions -v`
  - Result: `Ran 32 tests in 0.121s — OK`.
- **Not Verified (Deferred to `task-005-05` & Final Integration):**
  - Scene/HUD/renderer integration (`tests/test_stage_07_void_cave.py`) and full `unittest discover -s tests`.
- **User Verified (Pending Interactive Playtest after `task-005-05`):**
  - Visual pacing, hit-feel, strike arc timing, and interactive balance via `.\venv\Scripts\python.exe main.py`.
