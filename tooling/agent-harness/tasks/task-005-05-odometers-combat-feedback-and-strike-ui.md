# Task: task-005-05 — Mechanical Odometers, Combat Feedback FX & Overworld Strike UI

- **Spec:** `spec-005` Revision 2 (`tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`)
- **Status:** Complete
- **Depends On:** `task-005-04`
- **Assigned Files:**
  - `src/scenes/stage_07_void_cave/stage_07_hud.py`
  - `src/scenes/stage_07_void_cave/stage_07_renderer.py`
  - `src/scenes/stage_07_void_cave/stage_07_scene.py`
  - `tests/test_stage_07_void_cave.py`
- **Relevant ACs:** AC-04, AC-05a, AC-20, AC-20a, AC-22, AC-22a (UI/FX), AC-24 (full suite).
- **Target Verification:** `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests`

## Requirements
1. **Mechanical Rolling Digit Odometers (`stage_07_hud.py`, `stage_07_renderer.py`) — AC-04, AC-05a, AC-20, AC-20a, AC-22**:
   - Implement a reusable `draw_odometer(...)` widget rendering individual mechanical digit drums (3 digits, e.g. `120`) with smooth vertical scroll interpolation based on the fractional part of `displayed_hp` (classic EarthBound drum-roll effect!).
   - **Enemy HP Odometer (`AC-20a`)**: Render a compact framed odometer box positioned **near the enemy's head** (anchored to the upper area of `enemy_rect`, exposing `enemy_odometer_rect` in `get_battle_layout` so tests can verify it stays compact near the enemy's head without creating any top banner/log/menu).
   - **Player HP Odometer (`AC-04`, `AC-05a`, `AC-22`)**: Render the player's HP in the bottom-right panel using the same mechanical digit odometer + HP bar, with strong pulsing amber/red danger border/highlight and clear `"PERIGO! CURE-SE!"` / `"ROLANDO!"` indicator whenever `displayed_hp > target_hp` (especially when `target_hp == 0`).
2. **Clear Stepped Combat Feedback (`stage_07_renderer.py`, `stage_07_hud.py`, `stage_07_scene.py`) — AC-22a**:
   - Render hit flashes and brief shake offsets on the enemy art or protagonist back sprite when hit.
   - Render floating callouts/damage numbers (`-18`, `+45`, `SMAAAASH!!`, `ERROU!`, `1 HP!`, `PRECE!`) near the affected sprite (ephemeral combat VFX, fading upward cleanly).
   - Display a clear turn/phase badge inside the bottom panel (`SUA VEZ` vs `AÇÃO...` / `ATAQUE INIMIGO!`) and readable stepped battle messages so the player immediately sees what they did, then sees the enemy's attack, then gets full menu control while their odometer slowly rolls.
3. **Overworld Persona-Style Sword Strike (`stage_07_scene.py`, `stage_07_renderer.py`) — AC-12**:
   - Wire attack key (e.g., `SPACE` / `J` / `Z` — check `InputManager` conventions so attack & interact feel natural and don't break `E`/`ENTER` for pickups/inscriptions) to trigger `exploration.trigger_player_strike()`.
   - Render a crisp, visible sword-slash arc in front of the protagonist when striking, plus clear enemy vision-cone tinting (subtle patrol cone vs alert cone) so flanking/back-strikes feel tactile and readable.
4. **Tests (`tests/test_stage_07_void_cave.py`) — AC-24**:
   - Cover enemy head odometer rect bounds, player odometer rolling alert, stepped combat phases (player HP paused during locked enemy feedback, drains during `player_turn`), floating combat feedback events, overworld strike triggering `player_advantage` / `neutral` vs enemy touch `enemy_advantage`, and run the full `unittest discover -s tests` suite.


## Implementation Summary (Delta)
- **`src/scenes/stage_07_void_cave/stage_07_hud.py`**:
  - Added reusable `draw_odometer(...)` rendering 3 mechanical digit drums with smooth vertical carry/scroll interpolation from fractional `displayed_value`.
  - Exposed compact `enemy_odometer_rect` anchored near the enemy's head in `get_battle_layout(width, height)` while keeping the upper ~70% viewport free of menus/banners/logs/player status.
  - Upgraded bottom-right battle panel with mechanical player HP odometer + proportional HP bar, pulsing amber/red border & `"PERIGO! CURE-SE!"` / `"ROLANDO!"` rolling alerts, turn/phase badge (`SUA VEZ`, `AÇÃO...`, `ATAQUE INIMIGO!`, `INICIANDO...`), and dimmed command menu while locked.
  - Updated overworld bottom bar hint to include `[Espaço/J] Golpe`.
- **`src/scenes/stage_07_void_cave/stage_07_renderer.py`**:
  - Rendered compact enemy head HP odometer (`draw_odometer`), enemy/protagonist hit flashes & shake offsets, brief red impact border pulse on player hit, and floating upward `CombatVisualEvent` callouts (`-18`, `+45 HP`, `SMAAAASH!!`, `ERROU!`, `1 HP!`, `PRECE`).
  - Rendered overworld Persona-style sword-slash crescent arc during `exploration.is_striking` and patrol vs spotting (`?`) vs alerted (`!`) enemy vision cones.
- **`src/scenes/stage_07_void_cave/stage_07_scene.py`**:
  - Wired `SPACE`/`J`/`X`/`Z` in `MODE_EXPLORE` to `exploration.trigger_player_strike(self.player)` while preserving `E`/`ENTER` for pickups/inscriptions/altar.
  - Wired confirm keys during locked combat beats (`not combat.can_player_act`) to `combat.skip_feedback_phase()` without skipping `player_turn` menu control.
- **`tests/test_stage_07_void_cave.py`**:
  - Added/updated tests covering `enemy_odometer_rect` bounds & upper-viewport UI discipline, `draw_odometer` & player rolling mortal-danger alerts, stepped combat phases & confirm-key fast-forward, floating combat VFX, overworld Persona-style strike (`player_advantage` / `neutral` vs enemy touch `enemy_advantage`), and boss Prece climax.

## Verification Evidence
- **Verified:**
  - `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_void_cave` → **PASS** (12 tests, 0 failures).
  - `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests` → **PASS** (208 tests, 0 failures).
- **Not Verified:**
  - Interactive windowed visual playtest (`.\venv\Scripts\python.exe main.py`) cannot run in headless sandbox.
