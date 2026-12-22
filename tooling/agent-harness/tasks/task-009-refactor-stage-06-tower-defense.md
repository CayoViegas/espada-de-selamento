# Task — `task-009`

## Metadata

- **Task ID**: `task-009`
- **Title**: Decompose `stage_06_tower_defense` (scene, defenses, enemies/waves) into cohesive modules with regression tests
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Plan**: `tooling/agent-harness/plans/plan-001-modular-codebase-refactoring.md`
- **Research**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-009-refactor-stage-06-tower-defense.md` (`PASS`)
- **Depends On**: `task-001`
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture`

## Scope (Allowed Files ONLY — Safe for Parallel Wave 3)

- `src/entities/stage_06_tower_defense/__init__.py`
- `src/entities/stage_06_tower_defense/stage_06_turrets.py` (`RunicSlot`, `TurretShot`, `FixedTurret`)
- `src/entities/stage_06_tower_defense/stage_06_drones.py` (`FlyingSword`)
- `src/entities/stage_06_tower_defense/stage_06_enemies.py` (`EnemyBolt`, `TowerEnemy`)
- `src/entities/stage_06_tower_defense/stage_06_drops.py` (`FragmentDrop`, `FloatingCallout`)
- `src/systems/stage_06_tower_defense/__init__.py`
- `src/systems/stage_06_tower_defense/stage_06_wave_director.py` (`SpawnEvent`, `WaveDirector`)
- `src/systems/stage_06_tower_defense/stage_06_combat.py` (shop/build/upgrade/repair for turrets & drones, wave/enemy/bolt/defense/drop updates, 6th seal & idle secret doors)
- `src/scenes/stage_06_tower_defense/__init__.py`
- `src/scenes/stage_06_tower_defense/stage_06_renderer.py` (background/mountains, central tower & animated doors, void portals, battlements/slots/prompts, hero/sword, 6th seal)
- `src/scenes/stage_06_tower_defense/stage_06_hud.py` (hero/fragment panel, tactical mini-radar, tower/wave bar, 2-line shop/controls bar, banners, game over)
- `src/scenes/stage_06_tower_defense/stage_06_scene.py` (`Stage06TowerDefense` lifecycle, hero movement/jump/attack, camera, orchestration)
- Remove old `src/scenes/stage_06_tower_defense/{defenses,enemies}.py` once migrated
- `tests/test_stage_06_tower_defense.py`

Do NOT modify `main.py`, `src/core/*`, `src/states/*`, `src/shared/*`, or any other stage's files.

## Acceptance Criteria

1. Follow TDD: write `tests/test_stage_06_tower_defense.py` covering Stage 06 invariants before/during refactoring and verify 100% pass after decomposition.
2. `stage_06_scene.py` (1,524L), `defenses.py` (452L), and `enemies.py` (518L) are decomposed cleanly across `entities/`, `systems/`, and `scenes/` with `stage_06_` prefixes and acyclic imports.
3. `Stage06TowerDefense` in `src.scenes.stage_06_tower_defense.stage_06_scene` preserves 100% compatibility with `src/core/engine.py`.
4. `tests/test_stage_06_tower_defense.py` verifies:
   - Smoke lifecycle (`enter`, `handle_event`, multi-tick `update`, offscreen `draw`, `MENU` → `"lobby"`, `RESET`);
   - `FixedTurret` build (15 fragments), upgrade Lv.1→2→3 (increasing max HP, damage, pierce=3 at Lv.3), repair, and destruction;
   - `FlyingSword` purchase up to 5 drones, global speed upgrade Lv.1→3, autonomous targeting/attack;
   - `WaveDirector` 5 waves, prep skip (`ENTER`), dual-portal spawns, all 6 enemy archetypes (Scout, Shield, flying Gargoyle, Sapper, Caster + slashable `EnemyBolt`, Siege Titan), `all_waves_cleared=True`;
   - `FragmentDrop` magnet/collection, `tower_hp == 0` sets `is_tower_destroyed=True`;
   - Post-victory: 6th seal calls `collect_seal("stage_06")` & unlocks `"stage_07"`; idling `SECRET_IDLE_THRESHOLD` (18s) opens `doors_open=True` allowing `stage_06_secret_warp=True` & `secret_03_unlocked=True`.
5. `.\venv\Scripts\python.exe -m unittest tests.test_stage_06_tower_defense -v` passes 100% headlessly.

## Implementation Summary

Followed Red-Green-Refactor TDD to decompose `stage_06_tower_defense` (`stage_06_scene.py` 1,524L, `defenses.py` 452L, `enemies.py` 518L) into cohesive, phase-prefixed modules across `src/entities/`, `src/systems/`, and `src/scenes/` with a strictly acyclic import graph (`DAG_VIOLATIONS: []`) while preserving 100% of observable gameplay, economy, enemy, wave, seal, and secret-door behavior:

1. **Characterization & Red Phase**: Authored `tests/test_stage_06_tower_defense.py` covering all Stage 06 acceptance invariants, verified 13/13 baseline behavioral tests passed on the untouched baseline, then added modular unit tests (`TestStage06ModularUnits`) and confirmed Red failures (`ModuleNotFoundError` x3) prior to creating the new modules.
2. **Entities (`src/entities/stage_06_tower_defense/`)**:
   - `stage_06_turrets.py`: extracted `TurretShot`, `FixedTurret`, and `RunicSlot`.
   - `stage_06_drones.py`: extracted autonomous `FlyingSword` drone.
   - `stage_06_enemies.py`: extracted `EnemyBolt` and `TowerEnemy` (all 6 archetypes).
   - `stage_06_drops.py`: extracted `FloatingCallout` and `FragmentDrop`.
3. **Systems (`src/systems/stage_06_tower_defense/`)**:
   - `stage_06_wave_director.py`: extracted `SpawnEvent` and `WaveDirector` (5 dual-portal waves + prep skip).
   - `stage_06_combat.py`: extracted slot interaction, turret/drone shop & upgrades, wave/enemy/bolt/defense/drop updates, hero/tower damage, 6th Cosmic Seal descent/collection, and post-victory idle secret tower doors logic.
4. **Scenes (`src/scenes/stage_06_tower_defense/`)**:
   - `stage_06_renderer.py`: extracted starry sky/parallax peaks, central tower & animated doors, void portals, battlement/slots/contextual prompts, hero/slash arc, and 6th Cosmic Seal rendering.
   - `stage_06_hud.py`: extracted hero/fragment/drone panel, tactical mini-radar, tower/wave vitality bar, 2-line controls/shop bar, wave/victory banners, and game over overlay.
   - `stage_06_scene.py`: slimmed `Stage06TowerDefense` to lifecycle, hero movement/jump/attack, camera follow, and orchestration; preserved `src/core/engine.py` compatibility.
   - Removed legacy `src/scenes/stage_06_tower_defense/defenses.py` and `src/scenes/stage_06_tower_defense/enemies.py`.

## Changed Files & Line Counts

| Action | File | Lines |
|---|---|---:|
| Added | `src/entities/stage_06_tower_defense/__init__.py` | 1 |
| Added | `src/entities/stage_06_tower_defense/stage_06_turrets.py` | 258 |
| Added | `src/entities/stage_06_tower_defense/stage_06_drones.py` | 151 |
| Added | `src/entities/stage_06_tower_defense/stage_06_enemies.py` | 313 |
| Added | `src/entities/stage_06_tower_defense/stage_06_drops.py` | 90 |
| Added | `src/systems/stage_06_tower_defense/__init__.py` | 1 |
| Added | `src/systems/stage_06_tower_defense/stage_06_wave_director.py` | 150 |
| Added | `src/systems/stage_06_tower_defense/stage_06_combat.py` | 433 |
| Added | `src/scenes/stage_06_tower_defense/stage_06_renderer.py` | 278 |
| Added | `src/scenes/stage_06_tower_defense/stage_06_hud.py` | 252 |
| Modified | `src/scenes/stage_06_tower_defense/stage_06_scene.py` (was 1,524L) | 406 |
| Removed | `src/scenes/stage_06_tower_defense/defenses.py` (was 452L) | — |
| Removed | `src/scenes/stage_06_tower_defense/enemies.py` (was 518L) | — |
| Added | `tests/test_stage_06_tower_defense.py` | 597 |
| Updated | `tooling/agent-harness/tasks/task-009-refactor-stage-06-tower-defense.md` | — |

## Verification

### Automated Headless Checks — **Verified**

1. **Targeted Stage 06 Regression & Unit Suite**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_06_tower_defense -v`
   - Result: **Ran 17 tests in 0.085s — OK (17/17 passed, exit code 0)** covering smoke lifecycle, `MENU`/`RESET`, `SceneManager` compatibility, hero movement/jump/camera, `FixedTurret` build/upgrade Lv.1→2→3/pierce=3/repair/destruction, `FlyingSword` cap=5/global speed Lv.1→3/autonomous attack, `WaveDirector` 5 waves/prep skip/dual portals/all 6 archetypes + slashable `EnemyBolt`, `FragmentDrop` magnet/collection, hero knockout/respawn, tower destruction Game Over, 6th Cosmic Seal collection + `"stage_07"` unlock, 18s post-victory idle secret doors + `"stage_06_secret_warp"`/`"secret_03_unlocked"`, and direct modular entity/system/renderer/HUD unit checks.
2. **Import & Acyclic DAG Verification**:
   - Command: Fresh headless Python import of all 9 Stage 06 modules + AST layer-violation check.
   - Result: `ALL_IMPORTS_OK: 9`, `DAG_VIOLATIONS: []` (exit code 0).

### Interactive Playtest — **Not Verified** (Sandbox Limitation)

Requires user execution outside the sandbox:
- Run `.\venv\Scripts\python.exe main.py`, enter Stage 6 from the Lobby, test turret build/upgrade (`[1]`/`[E]` on Runic Slots), flying sword purchase/speed upgrade (`[2]`/`[3]`), `[ENTER]` wave skip, enemy waves 1–5 + slicing Caster bolts (`[X]`/`[J]`), collecting the 6th Seal, and idling 18s post-victory to verify animated Tower Doors and Secret Stage 3 warp back to the Lobby.
