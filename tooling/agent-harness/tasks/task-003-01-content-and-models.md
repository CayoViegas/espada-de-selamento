# Task 003-01: Data-Driven Content Catalog, Media Hooks & Models

## Status
Complete

## Spec Reference
- `tooling/agent-harness/specs/spec-003-stage-07-void-cave-demo.md` (AC-05, AC-07, AC-11, AC-13, AC-14, AC-20, AC-21, AC-23)

## Objective
Create the editable JSON data files for Stage 07 (*Caverna do Vazio*), the content loader, the optional media/audio loader with safe procedural/silent fallbacks, and the core entity/state data models for the player, enemies/body parts, items, rooms, traps, and dialogues.

## Assigned Files
- Create `data/stage_07_void_cave/rooms.json`
- Create `data/stage_07_void_cave/enemies.json`
- Create `data/stage_07_void_cave/items.json`
- Create `data/stage_07_void_cave/dialogues.json`
- Create `data/stage_07_void_cave/media_manifest.json`
- Create `src/entities/stage_07_void_cave/__init__.py`
- Create `src/entities/stage_07_void_cave/stage_07_models.py`
- Create `src/systems/stage_07_void_cave/__init__.py`
- Create `src/systems/stage_07_void_cave/stage_07_content_loader.py`
- Create `src/systems/stage_07_void_cave/stage_07_media.py`
- Create `tests/test_stage_07_content_and_models.py`

## Requirements
1. **Naming & Structure**:
   - Every Python file in `src/entities/stage_07_void_cave/` and `src/systems/stage_07_void_cave/` MUST start with `stage_07_`.
   - Do NOT add any files inside `assets/` (keep `assets/.gitkeep` untouched).
   - No circular imports or cross-stage imports.
2. **Editable JSON Data (`data/stage_07_void_cave/`)** — all player-facing strings in Portuguese, themed around *A Espada de Selamento* (Caverna do Vazio, Espada de Selamento, 7º Selo Cósmico):
   - `items.json`: finite survival & tactical items:
     - `ration` ("Carne Seca"): restores Hunger (`+40`) AND can be thrown/used as bait (`is_bait: true`) to distract beasts.
     - `torch` ("Tocha Rúnica"): lights/refills torch duration (`+45s`) to ward off Void darkness.
     - `bandage` ("Atadura de Linho"): stops Bleeding and restores small HP (`+10`).
     - `purifying_herb` ("Erva Purificadora"): cures Void Corruption/Infection (`infection`).
     - `lucky_coin` ("Moeda da Sorte"): spent on Coin Flips to toss 2 coins.
     - `bear_trap` ("Armadilha de Garra"): placeable on the map floor; severs Pursuer legs before combat.
   - `enemies.json`: at least 3 themed enemies, each with `xp_reward: 0`, distinct targetable `parts` (`legs`, `weapon_arm` / `claws`, `torso`, `head`), part HP, hit chance, disabled attacks when destroyed, and telegraphed coin-flip / mutilation attacks:
     - `void_pursuer` ("Perseguidor do Vazio"): patrolling/chasing stalker with heavy cleaver arm (telegraphed dismembering/coin-flip attack) and legs (vulnerable to Bear Trap).
     - `void_hound` ("Fera do Vazio"): prowling beast that can be distracted by bait (`ration`) on the map; has claws (bleeding) and jaws (telegraphed coin-flip bite).
     - `void_adept` ("Adepto do Vazio"): intelligent guardian blocking/patrolling near the inner chamber, resolvable via branching dialogue (`dialogue_id: "void_adept_encounter"`); has ritual staff arm (telegraphed void-corruption coin-flip).
   - `rooms.json`: 4 connected Void Cave rooms (`640x360` friendly tile/rect coordinates):
     - `entry_rift` ("Fenda de Entrada"): player spawn, starter pickups (Tocha Rúnica, Carne Seca, Atadura, Moeda da Sorte, Armadilha de Garra), and an optional Risk Altar/Chest (`risk_chest`) triggering a Coin Flip for extra supplies (Erva Purificadora + Moeda da Sorte) or a Void trap penalty.
     - `stalker_corridor` ("Corredor do Perseguidor"): contains `void_pursuer` patrolling a choke corridor ideal for placing the Bear Trap, plus a spare Bandage/Torch pickup.
     - `shadow_chamber` ("Câmara das Sombras"): contains `void_hound` (distractible with `ration` bait) and `void_adept` (bypassable via dialogue) guarding the eastern exit to the Seal.
     - `seal_sanctum` ("Altar do 7º Selo"): contains the Cosmic Seal Altar (`seal_altar`) to complete Stage 07.
   - `dialogues.json`: branching dialogue tree for `void_adept_encounter` with at least 3 choices (e.g., deceive about the Dark Lord's seal / offer a Lucky Coin or Ration bargain -> pacifies and opens passage peacefully; hostile/wrong reply -> triggers combat; retreat -> exits dialogue safely).
   - `media_manifest.json`: declarative dictionary mapping logical keys (`sprites`, `tiles`, `portraits`, `sfx`, `music`) to relative paths under `assets/stage_07/...` so future artists/sound designers can drop in files without touching code.
3. **Models (`stage_07_models.py`)**:
   - `BodyPartState` (id, name, max_hp, hp, hit_chance, role, disables_attack_ids, destroyed property).
   - `EnemyState` (instance_id, enemy_id, name, room_id, x, y, speed, parts, alive, pacified, distracted_pos, legs_severed_pre_combat, dialogue_id, bait_vulnerable, etc.).
   - `PlayerSurvivalState` (hp, max_hp=100, hunger=100, mind=100, torch_timer=0.0, bleeding=False, infected=False, infection_stage=0, right_arm_crippled=False, legs_crippled=False, inventory: dict[str, int], xp=0).
   - `PlacedTrap`, `DroppedBait`, `MapPickup`, `RiskInteractable`, `RoomData`, `Stage07Catalog`.
4. **Media Loader (`stage_07_media.py`)**:
   - Loads `media_manifest.json`; attempts to load images/sounds if the file exists on disk, otherwise returns `None` cleanly without raising exceptions (headless-safe).

## Acceptance Criteria
- `Stage07Catalog` loads all 5 JSON files cleanly and exposes typed structures.
- Modifying/injecting a custom JSON directory in tests changes room/enemy/item/dialogue data without touching Python logic (AC-20).
- Media loader gracefully falls back to `None` when asset files do not exist (AC-21).
- All enemies define `xp_reward == 0` and targetable body parts (AC-05, AC-07).
- `.\venv\Scripts\python.exe -m unittest tests.test_stage_07_content_and_models` passes under headless Pygame.

## Implementation Summary
- Created the 5 editable Portuguese JSON catalogs under `data/stage_07_void_cave/` (`items.json`, `enemies.json`, `rooms.json`, `dialogues.json`, `media_manifest.json`) aligned with *A Espada de Selamento* (Caverna do Vazio, Espada de Selamento, 7º Selo Cósmico).
- Implemented typed dataclasses in `src/entities/stage_07_void_cave/stage_07_models.py` for items, enemies, targetable body parts, attacks, player survival/functional-injury state, traps, bait, pickups, risk interactables, rooms, dialogues, media manifest, and `Stage07Catalog`.
- Implemented `load_stage_07_catalog(data_dir=...)` in `src/systems/stage_07_void_cave/stage_07_content_loader.py` with Zero XP enforcement and cross-reference validation.
- Implemented `Stage07MediaStore` in `src/systems/stage_07_void_cave/stage_07_media.py` with headless-safe `None`/`False` fallbacks when asset files are absent and direct loading when files exist.
- Added 9 headless unit tests in `tests/test_stage_07_content_and_models.py` using Red-Green-Refactor.

## Changed Files
- Created `data/stage_07_void_cave/items.json`
- Created `data/stage_07_void_cave/enemies.json`
- Created `data/stage_07_void_cave/rooms.json`
- Created `data/stage_07_void_cave/dialogues.json`
- Created `data/stage_07_void_cave/media_manifest.json`
- Created `src/entities/stage_07_void_cave/__init__.py`
- Created `src/entities/stage_07_void_cave/stage_07_models.py`
- Created `src/systems/stage_07_void_cave/__init__.py`
- Created `src/systems/stage_07_void_cave/stage_07_content_loader.py`
- Created `src/systems/stage_07_void_cave/stage_07_media.py`
- Created `tests/test_stage_07_content_and_models.py`
- Updated `tooling/agent-harness/tasks/task-003-01-content-and-models.md`

## Verification Output
```text
$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_content_and_models -v
Ran 9 tests in 0.111s
OK
```
