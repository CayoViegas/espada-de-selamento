# QA Report: task-005-02 — Stage 07 Combat, Rolling HP, Exploration & Backpack Systems

- **Spec:** `spec-005` (`tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`)
- **Task:** `tooling/agent-harness/tasks/task-005-02-combat-and-exploration-systems.md`
- **Verdict:** **PASS**

## Scope & Minimality Check
- **Verified:** Only assigned `task-005-02` files were modified (`src/systems/stage_07_void_cave/{__init__,stage_07_combat,stage_07_dialogue,stage_07_exploration,stage_07_survival}.py` and `tests/test_stage_07_{combat_and_survival,exploration_and_interactions}.py`), alongside prior `task-005-01` files and harness artifacts.
- **Verified:** `assets/.gitkeep` untouched; no files added to `assets/`.
- **Verified:** Obsolete Fear & Hunger survival/surgical combat/Coin-Flip/dialogue systems cleanly replaced with EarthBound solo systems.

## Acceptance Criteria Verification
- **AC-04–AC-07 (Rolling HP Counter):** **Verified** — `CombatSession.update(dt)` drains `displayed_hp` at solo-friendly `12.0` HP/s toward `target_hp`; defeat occurs only at `displayed_hp <= 0`; `apply_player_heal` and `_freeze_hp_roll_safely` immediately halt/reverse pending lethal damage on heal or victory.
- **AC-08–AC-10a (`Prece` & Cave Inscription):** **Verified** — `Prece` label is data-driven and always present in `get_command_labels()`; normal battles heal/log narrative feedback; Final Boss barrier clamps regular attacks and burst items at `1` HP until required `Prece` stages complete and seal the boss; `Stage07Exploration.interact` + `InscriptionReader` expose the Sala 4 cave inscription linking `Prece` to the Final Boss.
- **AC-11–AC-13 (5 Rooms, 3 Tiers + Boss, Contact Advantage, Auto-Win & Drops):** **Verified** — 5 connected rooms with visible patrolling/chasing enemies and no XP/level-up; `determine_contact_advantage` resolves `player_advantage` (free first turn), `enemy_advantage` (immediate enemy opener), and `neutral`; probabilistic `< 100%` Auto-Win triggers for `easy` enemies only; `roll_enemy_drop` applies low `drop_chance` drops into the backpack offer flow.
- **AC-14–AC-16 (6-Slot Backpack):** **Verified** — `use_backpack_item`, `describe_item`, `get_backpack_entries`, `offer_item`, `resolve_pending_item_swap`, `decline_pending_item`, and `discard_backpack_item` cover heals, status cure, burst damage, non-consumable passive Courage relics, descriptions, and full-bag swap/decline/discard without silent loss.
- **AC-17–AC-19 (Courage / *Guts* & Safe Eccentric Status):** **Verified** — `effective_courage` (base + passive relics) drives 1 HP willpower survival and `SMAAAASH!!` crits; `vertigem_vazio` inverts overworld movement and slightly lowers combat accuracy without ever locking turns or self-harming, rejects forbidden lockout statuses, and supports item cure and natural dissipation.
- **AC-24 (Deterministic Headless Tests):** **Verified** — All 30 tests use deterministic RNG stubs and explicit `dt` advancement.

## Verification Evidence
- **Command (PowerShell 5.1, headless SDL):**
  `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_combat_and_survival tests.test_stage_07_exploration_and_interactions tests.test_stage_07_content_and_models -v`
- **Result:** **Verified (PASS)** — `Ran 30 tests in 0.133s`, `OK`.
- **Not Verified:** Scene/HUD rendering (`task-005-03`), Lobby integration, full `unittest discover -s tests`, and interactive `.\venv\Scripts\python.exe main.py` playtesting (deferred to `task-005-03` QA, final Audit, and User Verification).
