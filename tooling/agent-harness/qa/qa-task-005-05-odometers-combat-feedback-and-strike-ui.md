# QA Report: task-005-05 — Mechanical Odometers, Combat Feedback FX & Overworld Strike UI

- **Task:** `tooling/agent-harness/tasks/task-005-05-odometers-combat-feedback-and-strike-ui.md`
- **Spec:** `spec-005` Revision 2 (`tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`)
- **Verdict:** **PASS**

## Scope & Hygiene Check
- **Assigned files verified:**
  - `src/scenes/stage_07_void_cave/stage_07_hud.py`
  - `src/scenes/stage_07_void_cave/stage_07_renderer.py`
  - `src/scenes/stage_07_void_cave/stage_07_scene.py`
  - `tests/test_stage_07_void_cave.py`
- **Other modified files in working tree:** Only prior `task-005-04` files (`data/stage_07_void_cave/*`, `stage_07_models.py`, `stage_07_combat.py`, `stage_07_exploration.py`, and their unit test modules).
- **`assets/.gitkeep`:** Untouched; no files added under `assets/`.

## Acceptance Criteria Verification
- **AC-04 / AC-05a / AC-22 (Player Rolling HP Odometer & Danger Alerts):** **Verified**
  - Reusable `draw_odometer(...)` in `stage_07_hud.py` renders 3 individual mechanical digit drums with smooth vertical carry/scroll interpolation and proper surface clipping.
  - Bottom-right `status_panel` renders the player HP odometer, proportional HP bar with target-HP marker, pulsing amber/red danger border/panel tint, and `"PERIGO! CURE-SE!"` / `"ROLANDO!"` alerts when draining.
- **AC-20 / AC-20a (Enemy Head Odometer & Upper Viewport Discipline):** **Verified**
  - `get_battle_layout` exposes compact `enemy_odometer_rect` (`74x20`) anchored directly above `enemy_art` (`top=6..26`), rendered via `draw_odometer` in `stage_07_renderer.py`.
  - Upper 70% (`y < 252`) remains free of menus, global banners, player status, or log boxes (confirmed by `TextRenderer.draw_text` / `draw_panel` spy assertions).
- **AC-22a (Stepped Combat Feedback FX & Controls):** **Verified**
  - Enemy and protagonist back sprites render hit flashes (`_apply_hit_flash`) and damped shake offsets (`enemy_shake_timer` / `player_shake_timer`), plus brief red impact border pulse on player hit.
  - `_draw_combat_visual_events` floats `CombatVisualEvent` callouts/damage numbers cleanly near affected sprites.
  - Bottom `status_panel` displays turn/phase badge (`SUA VEZ`, `AÇÃO...`, `ATAQUE INIMIGO!`, `INICIANDO...`) and dims the command menu while locked.
  - Confirm keys during locked beats call `combat.skip_feedback_phase()` without skipping `player_turn`.
- **AC-12 (Overworld Persona-Style Sword Strike & Vision Cones):** **Verified**
  - `SPACE`/`J`/`X`/`Z` in `MODE_EXPLORE` trigger `exploration.trigger_player_strike(self.player)` while `E`/`ENTER` remain bound to interactables.
  - `_draw_player_strike_arc` renders the crescent slash arc during `exploration.is_striking`; `_draw_enemy_map_entity` renders patrol, spotting (`?`), and alerted (`!`) vision cones.
  - Overworld bottom bar includes `[Espaço/J] Golpe`.
- **AC-24 (Automated Headless Tests):** **Verified**

## Verification Evidence
- **Verified (Sandbox / Headless SDL):**
  - `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_void_cave -v` → **PASS** (`12` tests, `0` failures).
  - `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests` → **PASS** (`208` tests, `0` failures).
- **Not Verified (Environment Limit):**
  - Interactive visual/gameplay verification (`.\venv\Scripts\python.exe main.py`) cannot run in headless sandbox.
- **User Verified (Suggested Manual Playtest):**
  - Run `.\venv\Scripts\python.exe main.py`, enter Stage 07, test `[Espaço/J]` sword strike from behind/flank vs front vs enemy touch, and verify odometer drum scrolling, pulsing `"PERIGO! CURE-SE!"` alert, enemy head odometer readability, hit flash/shake, and stepped turn pacing.
