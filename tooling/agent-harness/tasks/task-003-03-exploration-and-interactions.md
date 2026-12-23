# Task 003-03: Top-Down Exploration, Bear Trap, Non-Violent Bypass & Dialogue

## Status
Complete

## Spec Reference
- `tooling/agent-harness/specs/spec-003-stage-07-void-cave-demo.md` (AC-02, AC-04, AC-14, AC-15, AC-16, AC-18, AC-19, AC-20, AC-22, AC-23)

## Objective
Implement the Stage 07 top-down Void Cave exploration simulation, room transitions, pickups, Risk Altar coin-flip interaction, placeable Bear Trap (severing Pursuer legs before combat), non-violent bait distraction for the Void Beast, and branching dialogue engine for the intelligent Void Adept.

## Dependencies
- `task-003-01`

## Assigned Files
- Create `src/systems/stage_07_void_cave/stage_07_dialogue.py`
- Create `src/systems/stage_07_void_cave/stage_07_exploration.py`
- Create `tests/test_stage_07_exploration_and_interactions.py`

## Requirements
1. **Top-Down Exploration (`stage_07_exploration.py`)**:
   - Manages current room, player `(x, y)` + facing direction, wall/obstacle collisions, and door/exit transitions between the 4 rooms (`entry_rift` <-> `stalker_corridor` <-> `shadow_chamber` <-> `seal_sanctum`).
   - Applies player movement speed penalty when `legs_crippled` is active.
   - Handles collecting finite map pickups (`MapPickup`) into `PlayerSurvivalState.inventory`.
   - Handles interacting with the **Altar do 7º Selo** (`seal_altar`) in `seal_sanctum` -> emits victory event to claim the Cosmic Seal.
   - Handles interacting with the **Altar/Baú de Risco** (`risk_chest`) in `entry_rift` -> emits a Coin Flip request; winning grants bonus supplies, losing inflicts a Void trap penalty (e.g., bleeding or mind/HP loss).
2. **Interaction 1 — Placeable Bear Trap (AC-18)**:
   - Player can place a `bear_trap` on the floor in the current room (consuming 1 `bear_trap` from inventory).
   - Patrolling/pursuing enemies move on the map; `void_pursuer` actively pursues the player when within detection radius.
   - When an enemy steps on an armed `PlacedTrap`, the trap snaps shut:
     - Marks trap as triggered, emits visual/audio event notification (`"trap_triggered"`).
     - **Severs the enemy's legs before combat starts**: sets `enemy.legs_severed_pre_combat = True`, sets its `legs` body part `hp = 0`, deals initial torso/bleed damage, and drastically slows the enemy's map movement speed so the player can either slip past or enter combat with the pursuer's legs already severed.
3. **Interaction 2 — Situational Non-Violent Solutions (AC-19)**:
   - **Bait / Distraction**: Player can throw/drop `ration` (Carne Seca) as bait (`DroppedBait`) in the current room. If `void_hound` (or any `bait_vulnerable` enemy) is in range, it moves toward the bait and becomes distracted (`distracted_timer` / feeding state), clearing the path so the player can walk past without triggering combat.
   - **Branching Dialogue (`stage_07_dialogue.py`)**: Loads dialogue trees from `Stage07Catalog.dialogues`. Interacting with `void_adept` (or approaching its dialogue trigger) opens a branching dialogue where:
     - Deceptive or bargain choices (e.g., invoking the Dark Lord's pact or offering a Lucky Coin/Ration) pacify the enemy (`enemy.pacified = True`) and let the player pass safely without combat.
     - Provoking/wrong choices initiate combat.
     - Stepping back closes dialogue peacefully.
4. **Pacifist Completion Path (AC-04)**:
   - Verify via simulation that the player can traverse from `entry_rift` -> `stalker_corridor` (trapping or dodging pursuer) -> `shadow_chamber` (distracting beast + deceiving adept) -> `seal_sanctum` (claiming the 7th Seal) without winning a single combat.

## Acceptance Criteria
- Headless unit tests in `tests/test_stage_07_exploration_and_interactions.py` verifying:
  - Room navigation, collisions, and pickup collection.
  - Placing Bear Trap -> Pursuer steps on it -> legs severed pre-combat + speed reduced + persists on `EnemyState`.
  - Throwing `ration` bait lures `void_hound` away so player passes without combat.
  - Dialogue engine navigates `void_adept_encounter`, pacifies on deception/bargain, triggers combat on hostile choice.
  - Risk Altar coin-flip rewards on win and penalizes on loss.
  - Full pacifist path reaches `seal_altar` without combat victories.
- `.\venv\Scripts\python.exe -m unittest tests.test_stage_07_exploration_and_interactions` passes.

## Implementation Summary
- Created `src/systems/stage_07_void_cave/stage_07_dialogue.py` (`DialogueEngine`, `DialogueStepResult`) to load and navigate declarative `DialogueTree` definitions from `Stage07Catalog.dialogues`, validating/consuming required bargain items (`lucky_coin`, `ration`), pacifying intelligent enemies (`enemy.pacified = True`) on deception/bargain outcomes, triggering combat on hostile replies, and closing peacefully on retreat.
- Created `src/systems/stage_07_void_cave/stage_07_exploration.py` (`Stage07Exploration`, `ExplorationEvent`) implementing:
  - Per-run deep-copy cloning of `RoomData.pickups` and `RoomData.risk_interactables` so `Stage07Catalog` is never mutated across runs/resets.
  - Top-down movement, wall/bound collision resolution, `legs_crippled` speed penalty, and exit transitions across all 4 rooms (`entry_rift` <-> `stalker_corridor` <-> `shadow_chamber` <-> `seal_sanctum`).
  - Finite pickup collection, `seal_altar` victory event (`seal_claimed`), and `risk_chest` coin-flip request/resolution (`risk_coin_flip_requested`, `resolve_risk_interactable`).
  - Placeable Bear Trap (`place_bear_trap`): consumes `bear_trap`, triggers `"trap_triggered"` when a `trap_vulnerable` enemy steps on it, severs its `legs` part pre-combat (`legs_severed_pre_combat = True`, `legs.hp = 0`), applies initial torso trap damage, briefly stuns the enemy, and drastically slows its map speed.
  - Non-violent bait distraction (`drop_bait`): consumes `ration` (or any `is_bait` item), lures `bait_vulnerable` enemies (`void_hound`) away from the path (`enemy_distracted`, `distracted_pos`) so the player can pass without triggering combat.
  - Dialogue trigger for intelligent enemies (`void_adept`) and HUD prompt helper (`get_nearby_prompt`) in cohesive Portuguese for *A Espada de Selamento*.
- Created `tests/test_stage_07_exploration_and_interactions.py` with 11 headless unit tests covering all acceptance criteria, including catalog immutability and a full pacifist traversal from `entry_rift` to `seal_altar` with zero combats.

## Changed Files
- `src/systems/stage_07_void_cave/stage_07_dialogue.py` (created)
- `src/systems/stage_07_void_cave/stage_07_exploration.py` (created)
- `tests/test_stage_07_exploration_and_interactions.py` (created)
- `tooling/agent-harness/tasks/task-003-03-exploration-and-interactions.md` (updated status to `QA` and recorded verification)

## Verification
Command:
```powershell
$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_exploration_and_interactions -v
```
Result:
```text
Ran 11 tests in 0.024s

OK
```
