# QA Report: Task 003-02 — Surgical Combat, Functional Damage, Attrition & Coin Flip

## Verdict
**PASS**

## Reviewed Artifacts
- Task: `tooling/agent-harness/tasks/task-003-02-combat-and-survival.md`
- Spec: `tooling/agent-harness/specs/spec-003-stage-07-void-cave-demo.md` (AC-05, AC-06, AC-07, AC-08, AC-09, AC-10, AC-11, AC-12, AC-13, AC-14, AC-15, AC-16, AC-17, AC-22, AC-23)
- Source files:
  - `src/systems/stage_07_void_cave/stage_07_survival.py`
  - `src/systems/stage_07_void_cave/stage_07_combat.py`
- Test file:
  - `tests/test_stage_07_combat_and_survival.py`

## Verification Evidence

### Agent-Verified (Headless Sandbox)
1. **Task Unit Tests (`tests.test_stage_07_combat_and_survival`)** — **Verified (PASS)**
   ```text
   $env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_combat_and_survival -v
   Ran 17 tests in 0.019s
   OK
   ```
2. **Project Import Graph & Regression Checks (`tests.test_project_structure_and_imports`)** — **Verified (Partial, expected)**
   - `test_every_src_module_and_main_imports_cleanly`: OK
   - `test_import_graph_is_acyclic_with_no_cross_stage_or_legacy_imports`: OK
   - `test_engine_bootstrap_and_full_cycle_across_all_eight_stages`: OK
   - `test_assets_directory_exists_without_media_assets`: OK
   - Note: `test_stage_specific_modules_carry_subpackage_and_filename_prefix` fails solely because `STAGE_OWNERSHIP_PREFIXES` in `tests/test_project_structure_and_imports.py` does not yet include `'stage_07_void_cave': 'stage_07_'`, which is explicitly scoped to `task-003-04-scene-and-integration.md`.
3. **Code & Minimality Inspection** — **Verified (PASS)**
   - Clean separation between pure survival/attrition/coin-flip rules (`stage_07_survival.py`) and turn-based combat orchestration (`stage_07_combat.py`), with zero external dependencies and deterministic RNG injection.
   - No unintended files modified; naming adheres to `src/systems/stage_07_void_cave/stage_07_*.py`.

### User-Verified / Not Verified
- **Not Verified (Interactive GUI)**: Not applicable to Task 003-02 (pure headless combat and survival logic; UI rendering, combat menus, and interactive playtesting belong to Task 003-04).

## Acceptance Criteria Check
- [x] **Zero XP (AC-05, AC-06)**: `CombatSession` keeps `xp_gained = 0`, never mutates `player.xp` or grants level-ups/permanent stat boosts, and logs explicit Portuguese warnings at encounter start and victory that combat only consumes resources.
- [x] **Surgical Body-Part Targeting & Pre-Combat Trap Persistence (AC-07, AC-08)**:
  - `player_strike` and `player_heavy_strike` target specific live `BodyPartState` entries; invalid or destroyed targets are rejected without consuming a turn.
  - Destroying `weapon_arm` / `claws` immediately disables bound attacks and interrupts any active telegraph tied to that limb.
  - Destroying `legs` exposes `head` (`+0.35` hit chance up to `0.95`) and boosts flee chance (`+0.30`).
  - Destroying `torso` or `head` defeats the enemy.
  - `enemy.legs_severed_pre_combat = True` starts combat with legs already destroyed (`hp = 0`) and prior trap torso damage applied.
- [x] **Telegraphed Attacks & Guard Negation (AC-09, AC-10, AC-17)**:
  - Coin-flip/mutilation attacks are announced 1 turn ahead via `pending_telegraph` (`AVISO: ...`).
  - `player_guard` halves incoming standard damage, prevents standard status afflictions, and completely negates telegraphed coin-flip/mutilation attacks without triggering a Coin Flip.
- [x] **Functional Damage & Item Cures (AC-11, AC-12)**:
  - Bleeding drains HP in exploration and combat turns until cured by `bandage` (`+10 HP`).
  - Void Infection (`Corrupção do Vazio`) escalates (`infection_stage` 1..5), draining HP and Mind until cured by `purifying_herb`.
  - `right_arm_crippled` blocks `player_heavy_strike` and reduces attack damage (`0.60x`); `legs_crippled` reduces exploration move speed (`0.55x`) and combat flee chance (`-0.30`).
  - `get_active_conditions` returns readable Portuguese `(label, practical_effect)` pairs for HUD display.
- [x] **Coupled Attrition Pair (AC-13, AC-14)**:
  - Hunger drains during exploration and combat; `hunger <= 25` applies starvation effective max HP cap (`75%`) and attack penalty (`0.80x`) until `ration` is consumed.
  - Void Cave darkness drains `mind` when `torch_timer <= 0`; lighting `torch` halts darkness Mind drain while burning; `mind <= 25` applies accuracy penalty (`-0.15`) and visual distortion intensity (`get_distortion_level()`).
- [x] **Coin Flip + Lucky Coin (AC-15, AC-16)**:
  - `CoinFlipChallenge` and `resolve_coin_flip` support deterministic `random.Random` injection, single tosses (`CARA`/`COROA`), and optional `lucky_coin` double-toss (wins if either roll matches and consumes 1 `lucky_coin`).
- [x] **Thematic Portuguese Cohesion (AC-23)**: All combat logs, condition descriptions, item messages, and coin-flip prompts are written in Portuguese cohesive with *A Espada de Selamento* (Espada de Selamento, Caverna do Vazio, Corrupção do Vazio, Tocha Rúnica, Atadura de Linho, Erva Purificadora, Moeda da Sorte).

## Non-Blocking Notes for Downstream Tasks
- `data/stage_07_void_cave/items.json` sets `"usable_in_combat": false` on `ration` and `torch`, whereas `use_item(..., in_combat=True)` allows all `category == "consumable"` items in combat per Task 003-02 requirements. When building the combat item menu in Task 003-04, filter combat-usable items by `item.category == "consumable"` (or update `usable_in_combat` in `items.json`) so `ration` and `torch` are surfaced consistently in the UI.

## Decision
Task 003-02 satisfies all acceptance criteria, repository conventions, and minimality standards. Status transitioned `QA -> Complete`.
