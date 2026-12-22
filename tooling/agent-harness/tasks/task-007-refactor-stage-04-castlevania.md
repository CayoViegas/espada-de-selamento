# Task — `task-007`

## Metadata

- **Task ID**: `task-007`
- **Title**: Decompose `stage_04_castlevania` (scene, player, enemies, boss) into cohesive modules with regression tests
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Plan**: `tooling/agent-harness/plans/plan-001-modular-codebase-refactoring.md`
- **Research**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-007-refactor-stage-04-castlevania.md` (`PASS`)
- **Depends On**: `task-001`
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture`

## Scope (Allowed Files ONLY — Safe for Parallel Wave 3)

- `src/entities/stage_04_castlevania/__init__.py`
- `src/entities/stage_04_castlevania/stage_04_player.py` (`Afterimage`, `CitadelPlayer` physics, collision, dash, wall-slide/jump, double jump)
- `src/entities/stage_04_castlevania/stage_04_pickups.py` (`CitadelProjectile`, `HeartPickup`, `DoubleJumpPickup`, `GothicCandle`, `TrainingDummy`, `FloatingPopup`)
- `src/entities/stage_04_castlevania/stage_04_enemies.py` (`BaseCitadelEnemy`, `SkeletonKnight`, `MedusaWisp`, `BoneTurret`)
- `src/entities/stage_04_castlevania/stage_04_boss.py` (`BossAfterimage`, `BossHazardWave`, `CitadelWarden` 2-phase AI/FSM)
- `src/systems/stage_04_castlevania/__init__.py`
- `src/systems/stage_04_castlevania/stage_04_citadel_map.py` (`Checkpoint`, `ZoneLabel`, `CitadelLevelData`, `build_citadel_level` — cohesive static map data kept intact)
- `src/systems/stage_04_castlevania/stage_04_player_combo.py` (3-hit Cut 1/2/3 & Air Slash state + hitboxes)
- `src/systems/stage_04_castlevania/stage_04_combat.py` (world/candle/projectile/boss combat, secret wall & portal, double-jump relic, 4th seal)
- `src/scenes/stage_04_castlevania/__init__.py`
- `src/scenes/stage_04_castlevania/stage_04_player_renderer.py` (afterimages, hero, cape, 4 sword arcs)
- `src/scenes/stage_04_castlevania/stage_04_boss_renderer.py` (CitadelWarden visuals, hazard waves, `draw_boss_hud`)
- `src/scenes/stage_04_castlevania/stage_04_renderer.py` (sky/parallax, culled tiles, checkpoints, secret portal, 4th seal)
- `src/scenes/stage_04_castlevania/stage_04_hud.py` (minimap build/draw, HP/combo panel, banners, victory/game over)
- `src/scenes/stage_04_castlevania/stage_04_scene.py` (`Stage04Castlevania` lifecycle, checkpoints/respawn, 2D camera, orchestration)
- Remove old `src/scenes/stage_04_castlevania/{player_controller,enemies,boss_citadel,citadel_map}.py` once migrated
- `tests/test_stage_04_castlevania.py`

Do NOT modify `main.py`, `src/core/*`, `src/states/*`, `src/shared/*`, or any other stage's files.

## Acceptance Criteria

1. Follow TDD: write `tests/test_stage_04_castlevania.py` covering Stage 04 invariants before/during refactoring and verify 100% pass after decomposition.
2. All 4 oversized files (`stage_04_scene.py` 1,331L, `player_controller.py` 720L, `enemies.py` 648L, `boss_citadel.py` 590L) are decomposed cleanly across `entities/`, `systems/`, and `scenes/` with `stage_04_` prefixes and acyclic imports (`stage_04_citadel_map.py` kept intact as single cohesive concern).
3. `Stage04Castlevania` in `src.scenes.stage_04_castlevania.stage_04_scene` preserves 100% compatibility with `src/core/engine.py`.
4. `tests/test_stage_04_castlevania.py` verifies:
   - Smoke lifecycle (`enter`, `handle_event`, multi-tick `update`, offscreen `draw`, `MENU` → `"lobby"`, `RESET`);
   - `build_citadel_level()` builds 112x36 grid, merged solids, 3 checkpoints, `secret_wall_rect`, `boss_trigger_rect`, and enemy/candle spawns;
   - `CitadelPlayer` jump, coyote time, wall-slide/wall-jump, dash, double-jump when unlocked, 3-hit combo (`CUT_1`→`CUT_2`→`CUT_3` with damages `1/1/2`) and `COMBO_AIR_SLASH`;
   - Breaking candles spawns `HeartPickup`/`DoubleJumpPickup`, slashing projectiles destroys them, activating checkpoint updates `respawn_pos` & heals HP;
   - `CitadelWarden` boss trigger locks `boss_gate_locked=True`, enters intro→combat→Phase 2 (`hp <= 18`), defeat drops 4th seal (`collect_seal("stage_04")`);
   - Secret wall breaks after 3 damage (`secret_wall_broken=True`) and secret portal sets `stage_04_secret_warp=True` & `secret_01_unlocked=True`.
5. `.\venv\Scripts\python.exe -m unittest tests.test_stage_04_castlevania -v` passes 100% headlessly.


## Implementation Summary

- Followed TDD (characterization tests verified against baseline -> Red modular architecture tests -> Green decomposition -> verified DAG & 100% test pass).
- Decomposed the 4 oversized Stage 04 modules (`stage_04_scene.py` 1,331L, `player_controller.py` 720L, `enemies.py` 648L, `boss_citadel.py` 590L) into cohesive, `stage_04_`-prefixed modules across `src/entities/stage_04_castlevania/`, `src/systems/stage_04_castlevania/`, and `src/scenes/stage_04_castlevania/`, keeping `stage_04_citadel_map.py` (390L) intact as a single cohesive static map definition.
- Removed legacy files (`player_controller.py`, `enemies.py`, `boss_citadel.py`, `citadel_map.py`) from `src/scenes/stage_04_castlevania/`.
- Preserved 100% compatibility of `Stage04Castlevania` in `src.scenes.stage_04_castlevania.stage_04_scene` with `src/core/engine.py` and verified all 15 Stage 04 modules form a strictly acyclic dependency graph (DAG).
- Recorded spec vs. skill note: followed `spec-001` `src/` package layout over legacy root paths referenced in `pygame-architecture/SKILL.md`.

## Changed Files & Line Counts

### Added / Updated
| File | Lines | Responsibility |
|---|---:|---|
| `src/entities/stage_04_castlevania/__init__.py` | 1 | Package marker |
| `src/entities/stage_04_castlevania/stage_04_player.py` | 492 | `Afterimage`, `CitadelPlayer` physics, collision, dash, wall-slide/jump, double jump |
| `src/entities/stage_04_castlevania/stage_04_pickups.py` | 390 | `CitadelProjectile`, `HeartPickup`, `DoubleJumpPickup`, `GothicCandle`, `TrainingDummy`, `FloatingPopup` |
| `src/entities/stage_04_castlevania/stage_04_enemies.py` | 360 | `BaseCitadelEnemy`, `SkeletonKnight`, `MedusaWisp`, `BoneTurret` |
| `src/entities/stage_04_castlevania/stage_04_boss.py` | 415 | `BossAfterimage`, `BossHazardWave`, `CitadelWarden` 2-phase AI/FSM |
| `src/systems/stage_04_castlevania/__init__.py` | 1 | Package marker |
| `src/systems/stage_04_castlevania/stage_04_citadel_map.py` | 390 | `Checkpoint`, `ZoneLabel`, `CitadelLevelData`, `build_citadel_level` (moved intact) |
| `src/systems/stage_04_castlevania/stage_04_player_combo.py` | 180 | 3-hit Cut 1/2/3 & Air Slash state machine + hitboxes |
| `src/systems/stage_04_castlevania/stage_04_combat.py` | 448 | World/candle/projectile/boss combat, spikes, secret wall & portal, double-jump relic, 4th seal |
| `src/scenes/stage_04_castlevania/__init__.py` | 1 | Package marker (unchanged) |
| `src/scenes/stage_04_castlevania/stage_04_player_renderer.py` | 137 | Afterimages, hero body/cape, 4 sword slash arcs |
| `src/scenes/stage_04_castlevania/stage_04_boss_renderer.py` | 188 | `CitadelWarden` visuals, hazard waves, `draw_boss_hud` |
| `src/scenes/stage_04_castlevania/stage_04_renderer.py` | 277 | Sky/parallax, culled tiles, checkpoints, secret portal, 4th seal, world composition |
| `src/scenes/stage_04_castlevania/stage_04_hud.py` | 251 | Minimap build/draw, HP/combo panel, banners, victory/game over overlays |
| `src/scenes/stage_04_castlevania/stage_04_scene.py` | 376 | `Stage04Castlevania` lifecycle, checkpoints/respawn, 2D camera, orchestration |
| `tests/test_stage_04_castlevania.py` | 695 | 21 headless characterization, regression, and modular architecture tests |

### Removed
- `src/scenes/stage_04_castlevania/player_controller.py`
- `src/scenes/stage_04_castlevania/enemies.py`
- `src/scenes/stage_04_castlevania/boss_citadel.py`
- `src/scenes/stage_04_castlevania/citadel_map.py`

## Verification

### Automated (Verified — Headless in Sandbox)
- **Command**: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_04_castlevania -v`
- **Result**: `Ran 21 tests in 0.241s — OK` (exit code 0, `pygame-ce 2.5.8`, `Python 3.14.4`).
- **Acyclic Import Check**: Verified all 15 modules under `src/{entities,systems,scenes}/stage_04_castlevania/` import cleanly with 0 cycles (`DAG OK: 15 Stage 04 modules verified acyclic.`).

### Interactive Gameplay / Visuals (Not Verified — Requires User Playtest)
- Run `.\venv\Scripts\python.exe main.py`, enter Stage 4 from the Lobby, and verify:
  - Controls (`Arrow Keys`, `Z` jump/wall-jump/double-jump, `X` 3-hit sword combo & air spin, `A` dash/dash-jump, `R` checkpoint respawn, `Shift+R` full reset, `ESC` lobby).
  - Visual parity of parallax moonlight, tile grid, afterimages, 4 sword slash arcs, mini-map, boss entrance/Phase 2/HUD, secret cracked wall & portal warp, and 4th Cosmic Seal victory overlay.
