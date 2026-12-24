# Task: task-005-04 — Rebalance, Stepped Combat Cadence & Persona Overworld Strike

- **Spec:** `spec-005` Revision 2 (`tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`)
- **Status:** Complete
- **Assigned Files:**
  - `data/stage_07_void_cave/enemies.json`
  - `data/stage_07_void_cave/rooms.json`
  - `src/entities/stage_07_void_cave/stage_07_models.py`
  - `src/systems/stage_07_void_cave/stage_07_combat.py`
  - `src/systems/stage_07_void_cave/stage_07_exploration.py`
  - `tests/test_stage_07_content_and_models.py`
  - `tests/test_stage_07_combat_and_survival.py`
  - `tests/test_stage_07_exploration_and_interactions.py`
- **Relevant ACs:** AC-04, AC-05, AC-05a, AC-11a, AC-12, AC-22a (engine), AC-24 (systems).
- **Target Verification:** `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_content_and_models tests.test_stage_07_combat_and_survival tests.test_stage_07_exploration_and_interactions`

## Requirements
1. **Rebalance Enemies & Rolling HP (`enemies.json`, `rooms.json`) — AC-05, AC-11a**:
   - Reduce enemy HP and attack damage across `easy`, `medium`, `hard`, and `boss` so a solo player with 120 HP and a 6-slot backpack can traverse all 5 rooms fairly without oppressive bursts (e.g., easy ~22–28 HP / 8–10 dmg, medium ~42–50 HP / 14–16 dmg, hard ~68–76 HP / 20–22 dmg, boss ~95–110 HP / 22–25 dmg, player base attack ~16–18).
   - Lower `rolling_hp_rate` in `rooms.json` to ~`4.5`–`5.0` HP/s (so even a 25-dmg hit takes ~5+ seconds to roll down while the player has active menu control!).
2. **Stepped Combat Cadence, Enemy Rolling HP & Safe Player Drain (`stage_07_combat.py`, `stage_07_models.py`) — AC-04, AC-05, AC-05a, AC-20a, AC-22a**:
   - Track `enemy_displayed_hp` (float) rolling smoothly toward `enemy.hp` in `update(dt)` (e.g., ~35–45 HP/s) for the enemy head odometer.
   - Split turn execution into distinct timed beats (`phase` such as `"intro"`, `"player_turn"`, `"player_feedback"`, `"enemy_feedback"`, `"victory"`, `"defeat"`, `"fled"`) so player action and enemy counterattack NEVER overwrite each other in the same frame!
   - **CRITICAL (`AC-05`)**: Player `displayed_hp` ONLY rolls down during `"player_turn"` (when the player actually has menu control to heal or act) — NEVER drain player HP while locked in `"intro"`, `"player_feedback"`, or `"enemy_feedback"`!
   - Emit structured transient combat visual events (e.g., `CombatVisualEvent(target="enemy"|"player", text="-18", kind="damage"|"crit"|"heal"|"miss"|"guts"|"prece"|"status", ...)`) and hit-flash/shake timers so the renderer can display unmistakable feedback.
   - Keep `is_player_hp_rolling` and `is_player_in_mortal_danger` helper properties for the HUD danger alert (`AC-05a`).
3. **Fair Overworld Vision & Persona-Style Sword Strike (`stage_07_exploration.py`, `stage_07_models.py`) — AC-12**:
   - Enemies follow their patrol waypoints/facing and do **NOT** instantly snap-face the player from afar; they only alert/chase if the player enters their **frontal vision cone** within a fair detection radius, and turn smoothly/with a small reaction delay so the player can genuinely circle around to their sides or back!
   - Add an active **overworld sword strike** (`trigger_player_strike()` + short arc duration/cooldown + hitbox in front of player):
     - Strike hitting enemy from **side or back** (outside enemy's front cone) → `player_advantage`.
     - Strike hitting enemy from the **front** → `neutral`.
     - Enemy **touching player first** (without player strike hitting first) → `enemy_advantage`.
     - Easy enemies still roll probabilistic `< 100%` Auto-Win on strike/contact.


## Implementation Delta (2026-12-24)
- **Changed Files:**
  - `data/stage_07_void_cave/rooms.json`: lowered `rolling_hp_rate` from `12.0` to `4.5` HP/s (`AC-05`).
  - `data/stage_07_void_cave/enemies.json`: rebalanced solo HP & attack damage across `easy` (24–28 HP / 8–10 dmg), `medium` (44–50 HP / 14–16 dmg), `hard` (72 HP / 18–22 dmg), and `boss` (105 HP / 20–25 dmg) (`AC-11a`).
  - `src/entities/stage_07_void_cave/stage_07_models.py`: added `CombatVisualEvent`, enemy overworld AI fields (`vision_cone_cos`, `turn_rate`, `alert_timer`, `alerted`), and updated default `Stage07Catalog.rolling_hp_rate = 4.5`.
  - `src/systems/stage_07_void_cave/stage_07_combat.py`: implemented stepped combat phases (`intro`, `player_turn`, `player_feedback`, `enemy_feedback`, `victory`, `defeat`, `fled`), smooth `enemy_displayed_hp` rolling, safe player HP drain strictly gated to `phase == "player_turn"`, `CombatVisualEvent` emission & hit-flash/shake timers, `can_player_act`, `skip_feedback_phase()`, `is_player_hp_rolling`, `is_player_in_mortal_danger`, and `is_enemy_hp_rolling` (`AC-04`, `AC-05`, `AC-05a`, `AC-20a`, `AC-22a`).
  - `src/systems/stage_07_void_cave/stage_07_exploration.py`: added frontal vision cone detection with reaction delay & smooth turning (no instant snap-face), Persona-style `trigger_player_strike()` + `determine_strike_advantage()` (side/back → `player_advantage`, front → `neutral`, enemy body contact → `enemy_advantage`, preserving `< 100%` easy Auto-Win) (`AC-12`).
  - `tests/test_stage_07_content_and_models.py`, `tests/test_stage_07_combat_and_survival.py`, `tests/test_stage_07_exploration_and_interactions.py`: added/updated deterministic headless unit tests covering all new ACs.
- **Verification:**
  - **Verified:** `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_content_and_models tests.test_stage_07_combat_and_survival tests.test_stage_07_exploration_and_interactions` → `Ran 32 tests in 0.127s — OK`.
  - **Not Verified (out of scope for Task 4):** `tests/test_stage_07_void_cave.py` scene/HUD integration (deferred to `task-005-05`, which updates `stage_07_scene.py`, `stage_07_hud.py`, `stage_07_renderer.py`).
