# Task — `task-008`

## Metadata

- **Task ID**: `task-008`
- **Title**: Decompose `stage_05_pong` (stage + Shadow Dragon boss) into cohesive modules with regression tests
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Plan**: `tooling/agent-harness/plans/plan-001-modular-codebase-refactoring.md`
- **Research**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-008-refactor-stage-05-pong.md` (`PASS`)
- **Depends On**: `task-001`
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture`

## Scope (Allowed Files ONLY — Safe for Parallel Wave 3)

- `src/entities/stage_05_pong/__init__.py`
- `src/entities/stage_05_pong/stage_05_projectiles.py` (`DragonSpawn`, `ShadowBolt`, `PongOrb`, `VerticalAfterimage`, `FloatingCallout`)
- `src/entities/stage_05_pong/stage_05_boss.py` (`ShadowDragon` 3-phase AI, head tracking, attack emission)
- `src/systems/stage_05_pong/__init__.py`
- `src/systems/stage_05_pong/stage_05_rally_system.py` (orb/bolt rally physics, Super Smash/Counter-Smash, head critical, body goal, hero/city damage, 5th seal)
- `src/scenes/stage_05_pong/__init__.py`
- `src/scenes/stage_05_pong/stage_05_boss_renderer.py` (ShadowDragon wings/body/neck/head/telegraphs + `draw_boss_hud`)
- `src/scenes/stage_05_pong/stage_05_renderer.py` (sky/hills by phase, city silhouette/shield, rails, defender/afterimages/smash arc, 5th seal)
- `src/scenes/stage_05_pong/stage_05_hud.py` (Hero/City dual bars, legend, Phase II/III banner, victory/game over)
- `src/scenes/stage_05_pong/stage_05_scene.py` (`Stage05Pong` lifecycle, vertical control/dash/smash, orchestration)
- Remove old `src/scenes/stage_05_pong/boss_shadow_dragon.py` once migrated
- `tests/test_stage_05_pong.py`

Do NOT modify `main.py`, `src/core/*`, `src/states/*`, `src/shared/*`, or any other stage's files.

## Acceptance Criteria

1. Follow TDD: write `tests/test_stage_05_pong.py` covering Stage 05 invariants before/during refactoring and verify 100% pass after decomposition.
2. `stage_05_scene.py` (1,213L) and `boss_shadow_dragon.py` (710L) are decomposed cleanly across `entities/`, `systems/`, and `scenes/` with `stage_05_` prefixes and acyclic imports.
3. `Stage05Pong` in `src.scenes.stage_05_pong.stage_05_scene` preserves 100% compatibility with `src/core/engine.py`.
4. `tests/test_stage_05_pong.py` verifies:
   - Smoke lifecycle (`enter`, `handle_event`, multi-tick `update`, offscreen `draw`, `MENU` → `"lobby"`, `RESET`);
   - `PongOrb` rail bounces, normal paddle deflect (`is_reflected=True`), Super Smash (`is_super_smashed=True`), and Phase 2/3 curve;
   - `ShadowDragon` phase scaling (`40..28` Phase 1, `27..14` Phase 2, `13..1` Phase 3), normal orb deflection by head, Super Smashed head critical (-3 HP + stun), body goal (-1 HP);
   - `ShadowBolt` hurts hero on unsmashed hit, Counter-Smash reflects golden bolt, deflected bolt dissipates at city barrier without city damage, missed orb hurts city (`city_hp -= 1`);
   - Defeating dragon spawns 5th seal; collecting it registers `collect_seal("stage_05")` and unlocks `"stage_06"`.
5. `.\venv\Scripts\python.exe -m unittest tests.test_stage_05_pong -v` passes 100% headlessly.

## Implementation Summary

Followed Red-Green-Refactor TDD to characterize Stage 05 behavior against the baseline, add failing modular decomposition tests (RED), decompose `stage_05_scene.py` (1,213 lines) and `boss_shadow_dragon.py` (710 lines) into cohesive domain modules across `entities/`, `systems/`, and `scenes/` with `stage_05_` prefixes and strictly acyclic layer imports (GREEN), and refine test imports and layer-boundary assertions (REFACTOR).

### Changed Files & Line Counts

- **Created** `src/entities/stage_05_pong/__init__.py` (18 lines)
- **Created** `src/entities/stage_05_pong/stage_05_projectiles.py` (310 lines) — `DragonSpawn`, `VerticalAfterimage`, `FloatingCallout`, `ShadowBolt`, `PongOrb`
- **Created** `src/entities/stage_05_pong/stage_05_boss.py` (378 lines) — `ShadowDragon` 3-phase AI, head paddle tracking, phase thresholds (`40..28`, `27..14`, `13..1`), attack emission
- **Created** `src/systems/stage_05_pong/__init__.py` (22 lines)
- **Created** `src/systems/stage_05_pong/stage_05_rally_system.py` (350 lines) — projectile materialization, orb/bolt rally resolution, Super Smash & Counter-Smash, Head Critical (`-3 HP` + stun), Body Goal (`-1 HP`), Hero/City damage, Phase II/III announcement, 5th Cosmic Seal reward (`collect_seal("stage_05")`, unlock `"stage_06"`)
- **Updated** `src/scenes/stage_05_pong/__init__.py` (4 lines)
- **Created** `src/scenes/stage_05_pong/stage_05_boss_renderer.py` (214 lines) — `draw_shadow_dragon`, `draw_boss_hud`
- **Created** `src/scenes/stage_05_pong/stage_05_renderer.py` (253 lines) — `draw_background`, `draw_city_barrier`, `draw_arena_rails`, `draw_player`, `draw_fifth_seal`, `draw_stage_world`
- **Created** `src/scenes/stage_05_pong/stage_05_hud.py` (205 lines) — `draw_hud`, `draw_phase_banner`, `draw_victory_screen`, `draw_game_over`, `draw_stage_ui`
- **Refactored** `src/scenes/stage_05_pong/stage_05_scene.py` (350 lines; down from 1,213 lines) — `Stage05Pong` lifecycle, vertical movement/dash/smash controls, orchestration
- **Removed** `src/scenes/stage_05_pong/boss_shadow_dragon.py` (was 710 lines)
- **Created** `tests/test_stage_05_pong.py` (508 lines) — 24 headless smoke, gameplay regression, and acyclic-layer tests

### Verification

- **Verified (Headless Automated Tests — Sandbox)**:
  - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_05_pong -v`
  - Result: `Ran 24 tests in 0.127s — OK` (`pygame-ce 2.5.8`, `SDL 2.32.10`, `Python 3.14.4`).
  - Verified baseline characterization (18/18 OK), RED failure on missing decomposed modules (2 errors before creation), and final GREEN pass (24/24 OK) including acyclic import verification and legacy `boss_shadow_dragon.py` removal.
- **Not Verified / Requires Human Verification (Interactive GUI)**:
  - Run `.\venv\Scripts\python.exe main.py`, enter Stage 05 from the Lobby, test vertical movement (`UP`/`DOWN`/`W`/`S`), vertical dash (`Z`/`SHIFT`), Super Smash (`X`/`SPACE`) on Fire Orbs and Shadow Bolts, Phase II/III transitions, 5th Cosmic Seal catch, `R` reset, and `ESC` return to Lobby to confirm visual fidelity and 60 FPS feel.
