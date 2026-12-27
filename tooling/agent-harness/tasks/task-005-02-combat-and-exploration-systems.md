# Task: task-005-02 — Stage 07 Combat, Rolling HP, Exploration & Backpack Systems

- **Spec:** `spec-005` (`tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`)
- **Status:** Complete
- **Depends On:** `task-005-01`
- **Assigned Files:**
  - `src/systems/stage_07_void_cave/stage_07_combat.py`
  - `src/systems/stage_07_void_cave/stage_07_exploration.py`
  - `src/systems/stage_07_void_cave/stage_07_dialogue.py`
  - `src/systems/stage_07_void_cave/stage_07_survival.py` (remove or gut obsolete F&H survival module cleanly; update `__init__.py` exports)
  - `src/systems/stage_07_void_cave/__init__.py`
  - `tests/test_stage_07_combat_and_survival.py`
  - `tests/test_stage_07_exploration_and_interactions.py`
- **Relevant ACs:** AC-04–AC-19, AC-24 (systems).
- **Target Verification:** `.\venv\Scripts\python.exe -m unittest tests.test_stage_07_combat_and_survival tests.test_stage_07_exploration_and_interactions` (headless SDL).

## Requirements
- **Rolling HP Counter (`stage_07_combat.py`)**: Damage reduces `target_hp`, while `displayed_hp` rolls down continuously with `update(dt)` at a solo-friendly slower drain rate (configurable, e.g., ~10–14 HP/s). Healing or winning battle before `displayed_hp` hits `0` stops/reverses the roll immediately (player survives pending lethal damage). Defeat triggers ONLY when `displayed_hp <= 0`.
- **Exclusive Narrative Command `Prece`**: Always available in battle. In normal fights gives thematic narrative feedback + modest utility (e.g. small HP steady/heal or accuracy focus). In the Final Boss fight, regular attacks cannot finish/seal the boss (boss HP clamps at 1 / barrier holds) — using `Prece` advances emotional narrative stages until the sealing climax defeats the boss.
- **Courage (*Guts*) without Level Up**: Uses `effective_courage()` (`base_courage` + passive `courage_relic` items in backpack). On mortal blow (from `target_hp > 1` to `<= 0`), rolls willpower survival clamping `target_hp = 1` with heroic message. On player physical attack, rolls `SMAAAASH!!` critical hit with amplified damage and visual/text flag.
- **Safe Eccentric Status**: Cave status (`vertigem_vazio`) reduces combat accuracy slightly (never skips/locks player turn, never self-harm confusion) and inverts directional movement controls on the overworld map (`stage_07_exploration.py`). Curable via `status_cure` item or dissipation.
- **Overworld Enemies, Contact Advantage, Auto-Win & Drops (`stage_07_exploration.py`)**: Visible patrolling/chasing enemies across 5 rooms; contact direction determines `player_advantage` (back attack → player first turn), `enemy_advantage` (ambushed from behind → enemy first turn), or `neutral`. Contact with `easy` enemies rolls `auto_win_chance` (`< 1.0`) for instant Auto-Win without opening battle. Defeating any enemy rolls low `drop_chance` for item drop.
- **Small Backpack (`6` slots)**: Pickup, use, describe, and full-bag swap/discard/decline flow (both map pickups and enemy drops).
- Deterministic RNG injection and explicit `dt` advancement for all tests.


## Implementation Delta & Verification
- **Changed Files:**
  - `src/systems/stage_07_void_cave/stage_07_survival.py`: Replaced obsolete Fear & Hunger survival/attrition/Coin-Flip module with EarthBound solo backpack (`use_backpack_item`, `describe_item`, `get_backpack_entries`), Courage (`get_effective_courage`, `get_smash_crit_chance`, `get_guts_survive_chance`), safe eccentric status (`vertigem_vazio`, movement inversion, slight accuracy penalty, forbidden lockout guard), and `apply_player_heal` (stops downward HP roll immediately).
  - `src/systems/stage_07_void_cave/stage_07_combat.py`: Replaced surgical combat with EarthBound solo `CombatSession` featuring real-time Rolling HP (`update(dt)`, defeat only at `displayed_hp <= 0`, instant stop/reversal on heal/victory), `Prece` narrative command (normal combat heal/message + Final Boss barrier clamp at 1 HP & multi-stage `Prece` sealing climax), Courage (`SMAAAASH!!` crits + 1 HP willpower survival), safe `vertigem_vazio` with natural dissipation, contact advantage (`player_advantage`, `enemy_advantage`, `neutral`), `player_defend`, `player_flee` (blocked on boss), and `roll_enemy_drop`.
  - `src/systems/stage_07_void_cave/stage_07_exploration.py`: Reworked `Stage07Exploration` for 5 connected rooms, visible patrolling/chasing enemies, `determine_contact_advantage`, probabilistic `< 100%` Auto-Win for `easy` enemies only + low-chance drops, 6-slot backpack pickup/full-bag swap/decline/discard (`PendingItemOffer`), `vertigem_vazio` hazard & inverted controls with natural dissipation, interactive cave inscriptions (Sala 4 `inscricao_prece_chefe`), and boss-gated Seal Altar.
  - `src/systems/stage_07_void_cave/stage_07_dialogue.py`: Replaced F&H dialogue trees with `InscriptionReader` for cave inscriptions.
  - `src/systems/stage_07_void_cave/__init__.py`: Exported clean EarthBound solo system symbols.
  - `tests/test_stage_07_combat_and_survival.py` & `tests/test_stage_07_exploration_and_interactions.py`: Replaced with deterministic RNG / explicit `dt` headless tests covering AC-04–AC-19, AC-24.
- **Verification Command:**
  - `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_combat_and_survival tests.test_stage_07_exploration_and_interactions tests.test_stage_07_content_and_models` → **PASS** (`Ran 30 tests in 0.113s`, `OK`).
- **Verified:** Rolling HP drain/heal/victory stop/defeat-at-zero, `Prece` normal & Final Boss sealing climax, Courage 1 HP & `SMAAAASH!!`, `vertigem_vazio` accuracy/inversion/cure/dissipation, 5-room navigation, contact advantage, probabilistic `easy`-only Auto-Win & drops, 6-slot backpack swap/discard/decline, Sala 4 `Prece` inscription, boss-gated Seal Altar.
- **Not Verified:** Scene/HUD rendering, Lobby integration, and full `unittest discover -s tests` (deferred to `task-005-03` & QA/Audit).
