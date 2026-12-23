# Task 003-02: Surgical Combat, Functional Damage, Attrition & Coin Flip

## Status
Complete

## Spec Reference
- `tooling/agent-harness/specs/spec-003-stage-07-void-cave-demo.md` (AC-05, AC-06, AC-07, AC-08, AC-09, AC-10, AC-11, AC-12, AC-13, AC-14, AC-15, AC-16, AC-17, AC-22, AC-23)

## Objective
Implement the turn-based surgical combat engine, functional damage/affliction rules, coupled attrition system (Hunger + Void Darkness/Mind & Torch), and interactive Coin Flip + Lucky Coin mechanics with deterministic RNG injection for testing.

## Dependencies
- `task-003-01`

## Assigned Files
- Create `src/systems/stage_07_void_cave/stage_07_combat.py`
- Create `src/systems/stage_07_void_cave/stage_07_survival.py`
- Create `tests/test_stage_07_combat_and_survival.py`

## Requirements
1. **Zero XP (AC-05, AC-06)**:
   - Winning combat grants 0 XP, 0 level-ups, and no permanent stat boosts.
   - Combat log explicitly reinforces that victory brings no XP — only survival at the cost of resources.
2. **Surgical Combat (`stage_07_combat.py`) (AC-07..AC-10)**:
   - Player chooses actions:
     - **Golpear (Espada de Selamento)** -> targets a specific live `BodyPartState` (e.g., Braço Armado, Pernas, Tronco, Cabeça).
     - **Golpe Pesado (Duas Mãos)** -> higher damage, **blocked/unavailable if player's arm is crippled** (`right_arm_crippled`).
     - **Guardar (Guard)** -> halves incoming standard damage AND **completely blocks/negates telegraphed coin-flip and dismemberment attacks**.
     - **Item** -> use consumables in combat (`bandage` stops bleeding + heals 10, `purifying_herb` cures infection, `ration` restores hunger, `torch` lights torch).
     - **Fugir (Flee)** -> escape attempt whose success rate increases if enemy legs are destroyed and decreases if player legs are crippled.
   - **Body Part Consequences**:
     - Destroying an enemy's `weapon_arm` / `claws` immediately disables the attacks bound to that part.
     - Destroying an enemy's `legs` increases hit chance against `head` (exposing the head) and improves player flee odds.
     - Destroying `torso` or `head` defeats the enemy.
   - **Pre-Combat Trap Persistence**: If `enemy.legs_severed_pre_combat` is True, the enemy starts combat with its `legs` part already destroyed (`hp = 0`) and prior damage reflected.
   - **Telegraphed Attacks**: Enemies telegraph their heavy/coin-flip/mutilation attacks 1 turn in advance (`pending_telegraph`), displayed clearly in combat state/log.
3. **Coin Flip + Lucky Coin (AC-15..AC-17)**:
   - Reusable `CoinFlipChallenge` / resolution helper accepting injectable `random.Random` for deterministic tests.
   - Player chooses `"CARA"` or `"COROA"`, optionally spending 1 `lucky_coin` to toss **two coins** (succeeds if either matches).
   - If the player used **Guard** on a telegraphed coin-flip turn, the coin flip is skipped/negated completely.
4. **Functional Damage & Attrition (`stage_07_survival.py`) (AC-11..AC-14)**:
   - **Bleeding**: drains HP each combat turn and periodically during exploration until `bandage` is used.
   - **Void Infection/Corruption**: escalates over time/turns (`infection_stage`), draining HP/Mind until `purifying_herb` is used.
   - **Crippled Arm / Crippled Legs**: reduces attack damage / blocks heavy two-handed strike; reduces exploration speed multiplier (`get_move_speed_multiplier()`) and combat flee chance.
   - **Hunger (Escassez)**: drains over exploration time and combat turns; below critical threshold (`<= 25`), applies effective max HP cap / attack penalty until `ration` is eaten.
   - **Mind / Sanity & Torch (Pressão Ambiental)**: Void Cave darkness drains `mind` continuously when `torch_timer <= 0`; lighting a `torch` halts/greatly reduces drain while `torch_timer > 0`. Low `mind` (`<= 25`) applies accuracy/combat disadvantage and visual distortion intensity flag (`get_distortion_level()`).
   - All messages and status labels in Portuguese, themed to *A Espada de Selamento*.

## Acceptance Criteria
- Comprehensive headless unit tests in `tests/test_stage_07_combat_and_survival.py` verifying:
  - Zero XP after victory.
  - Severing weapon arm disables its attack; severing legs exposes head and boosts flee chance.
  - Telegraphed coin-flip attack is completely negated by Guard.
  - Lucky Coin tosses 2 coins and succeeds if either matches (tested deterministically with seeded RNG).
  - Crippled arm blocks heavy strike; crippled legs reduce movement speed & flee rate; bleeding and infection tick and are cured by specific items.
  - Hunger and Void darkness/Mind drain and respond to eating rations / lighting torches.
- `.\venv\Scripts\python.exe -m unittest tests.test_stage_07_combat_and_survival` passes.

## Implementation Summary
- Implemented `src/systems/stage_07_void_cave/stage_07_survival.py`:
  - Coupled attrition system (`SurvivalSystem.update_exploration`, `apply_combat_turn_attrition`) handling Hunger drain/starvation penalties (`effective_max_hp` cap and attack multiplier penalty at `hunger <= 25`), Void Cave darkness Mind drain, and `torch_timer` mitigation (`get_accuracy_penalty`, `get_distortion_level`).
  - Functional damage afflictions (`inflict_bleeding`, `inflict_infection`, `cripple_limb`) with periodic exploration and per-turn combat ticks, capability modifiers (`can_use_heavy_strike`, `get_move_speed_multiplier`, `get_attack_damage_multiplier`), and HUD condition descriptors (`get_active_conditions`) in Portuguese themed to *A Espada de Selamento*.
  - Survival item consumption (`use_item`) for `bandage`, `purifying_herb`, `ration`, and `torch`, plus reusable `CoinFlipChallenge` / `CoinFlipResult` / `resolve_coin_flip` supporting single tosses and `lucky_coin` double tosses with injectable `random.Random`.
- Implemented `src/systems/stage_07_void_cave/stage_07_combat.py`:
  - `CombatSession` enforcing Zero XP (`xp_gained = 0`, `player.xp` untouched, explicit Portuguese combat log warning).
  - Surgical body-part targeting (`player_strike`, `player_heavy_strike` blocked when `right_arm_crippled`), `player_guard` (halves standard damage and completely negates telegraphed coin-flip / mutilation attacks), `player_use_item`, and `player_flee` (scaled by enemy destroyed legs and player crippled legs).
  - Immediate body-part destruction consequences (disabling bound attacks and cancelling active telegraphs on weapon-arm loss; exposing `head` hit chance and boosting flee odds on leg loss; defeating enemy on `torso`/`head` destruction) and pre-combat trap state persistence (`enemy.legs_severed_pre_combat`).
  - 1-turn-ahead attack telegraphing (`pending_telegraph`) and interactive `awaiting_coin_flip` / `resolve_pending_coin_flip` flow.
- Created `tests/test_stage_07_combat_and_survival.py` with 17 deterministic headless unit tests covering all acceptance criteria.

## Changed Files
- Created `src/systems/stage_07_void_cave/stage_07_survival.py`
- Created `src/systems/stage_07_void_cave/stage_07_combat.py`
- Created `tests/test_stage_07_combat_and_survival.py`
- Updated `tooling/agent-harness/tasks/task-003-02-combat-and-survival.md`

## Verification Output
Command:
```powershell
$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_combat_and_survival -v
```
Result:
```text
Ran 17 tests in 0.020s

OK
```
