# Task: task-005-01 — Stage 07 Data, Models, Content Loader & Media

- **Spec:** `spec-005` (`tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`)
- **Status:** Complete
- **Assigned Files:**
  - `data/stage_07_void_cave/rooms.json`
  - `data/stage_07_void_cave/enemies.json`
  - `data/stage_07_void_cave/items.json`
  - `data/stage_07_void_cave/dialogues.json`
  - `data/stage_07_void_cave/media_manifest.json`
  - `src/entities/stage_07_void_cave/stage_07_models.py`
  - `src/entities/stage_07_void_cave/__init__.py`
  - `src/systems/stage_07_void_cave/stage_07_content_loader.py`
  - `src/systems/stage_07_void_cave/stage_07_media.py`
  - `tests/test_stage_07_content_and_models.py`
- **Relevant ACs:** AC-08, AC-10a, AC-11, AC-13 (data), AC-14–AC-18 (models/data), AC-23, AC-24 (partial).
- **Target Verification:** `.\venv\Scripts\python.exe -m unittest tests.test_stage_07_content_and_models` (with headless SDL env).

## Requirements
- Replace Fear & Hunger data/models (body parts, hunger, sanity/torch, coin-flip, traps) with EarthBound Solo data/models:
  - **5 connected rooms** in `rooms.json` (Sala 1 Entrada/Suprimentos → Sala 2 Galeria dos Ecos [easy enemies] → Sala 3 Abismo Invertido [medium enemies + eccentric status hazard/enemy + passive Courage relic] → Sala 4 Antecâmara do Selo [hard enemy + interactive cave inscription linking `Prece` to final boss] → Sala 5 Câmara do Chefe/Altar do Selo).
  - **Enemies (`enemies.json`)**: 3 difficulty tiers (`easy`, `medium`, `hard`) + `boss` (`is_boss: true`). `easy` enemies have `auto_win_chance` high but `< 1.0` (e.g. `0.75`); `medium`/`hard`/`boss` have `0.0`. All enemies have low `drop_chance` (e.g. `0.15`–`0.25`) + `drop_pool`. Boss defines `prece_stages_required` and `prece_messages` for the emotional climax. No XP/level-up fields.
  - **Items (`items.json`)**: Categories covering emergency HP heals (`heal`), eccentric status cure (`status_cure`), burst damage (`burst_damage`), and passive Courage/Guts relics (`courage_relic`, with `courage_bonus`). Every item has a clear Portuguese `description`.
  - **Dialogues (`dialogues.json`)**: Cave inscription linking `Prece` to final boss, `Prece` narrative lines (normal battle & boss climax stages), and stage intro/victory flavor in Portuguese.
  - **Player & Backpack models (`stage_07_models.py`)**: `max_hp`, `target_hp`, `displayed_hp` (float for rolling odometer), `base_courage`, `effective_courage()` (base + sum of `courage_relic` bonuses in backpack), `backpack` with fixed `backpack_capacity = 6`, `status` (safe eccentric status e.g. `vertigem_vazio`, never stun/paralysis), `narrative_command_label = "Prece"`.
  - **Media (`stage_07_media.py` & `media_manifest.json`)**: Procedural fallbacks for large enemy art (upper battle viewport) and protagonist back sprite (lower-middle foreground) plus room/pickup sprites, without touching `assets/`.

## Implementation Delta
- **Data (`data/stage_07_void_cave/*.json`)**:
  - `rooms.json`: Replaced with 5 connected rooms (`sala_1_entrada` → `sala_2_galeria_ecos` → `sala_3_abismo_invertido` → `sala_4_antecamara_selo` → `sala_5_camara_chefe`), stage config (`backpack_capacity=6`, `player_max_hp=120`, `player_base_courage=12`, `rolling_hp_rate=12.0`), pickups, `vertigem_vazio` hazard in Sala 3, cave inscription linking `Prece` to final boss in Sala 4, and boss + 7th Seal Altar in Sala 5.
  - `enemies.json`: Replaced with 3 difficulty tiers (`easy`: `eco_errante` 0.80, `larva_sombria` 0.75; `medium`: `espectro_espelho`, `sentinela_fenda`; `hard`: `colosso_vazio`) + `boss` (`soberano_vazio` with `prece_stages_required=3`, `prece_messages`, `normal_attack_barrier_message`), low `drop_chance` + `drop_pool`, safe eccentric status only, no XP/level-up.
  - `items.json`: Replaced with 7 items across `heal`, `status_cure`, `burst_damage`, and `courage_relic` (`courage_bonus`), all with Portuguese descriptions.
  - `dialogues.json`: Replaced with Portuguese intro/victory/defeat lines, editable `prece` command label & normal/boss messages, and `inscricao_entrada` + `inscricao_prece_chefe`.
  - `media_manifest.json`: Added `battle_sprites` (`protagonist_back` + all enemies) alongside `sprites`, `tiles`, `sfx`, `music` (no files created under `assets/`).
- **Models & Loader (`src/entities/stage_07_void_cave/`, `src/systems/stage_07_void_cave/`)**:
  - `stage_07_models.py` & `__init__.py`: Replaced Fear & Hunger models with `ItemData`, `EnemyAttackData`, `EnemyTemplate`, `EnemyState`, `PlayerState` (`target_hp`, `displayed_hp` float, `base_courage`, `effective_courage()`, fixed 6-slot `backpack`, `status`, `narrative_command_label`), `MapPickup`, `CaveInscription`, `StatusHazard`, `RoomData`, `StageNarrativeData`, `MediaManifest`, `Stage07Catalog`.
  - `stage_07_content_loader.py`: Loads all 5 JSONs with validation rejecting XP/level fields, invalid `auto_win_chance`, unknown cross-references, and forbidden lockout statuses.
  - `stage_07_media.py`: Preserves safe `None`/`False` disk loading and adds cached procedural `pygame.Surface` fallbacks (`get_or_create_enemy_battle_art`, `get_or_create_protagonist_back_sprite`, `get_or_create_map_sprite`).
- **Tests (`tests/test_stage_07_content_and_models.py`)**: 7 deterministic headless tests covering all task ACs.

## Verification Evidence
- **Command:** `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_content_and_models`
- **Result:** `Ran 7 tests in 0.149s` — **OK** (Verified)
- **Not Verified:** Full test suite (`unittest discover -s tests`) and downstream combat/exploration/scene integration (deferred to `task-005-02` and `task-005-03`).
