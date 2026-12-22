# Task — `task-004`

## Metadata

- **Task ID**: `task-004`
- **Title**: Decompose `stage_02_timing` (stage + Dark Scythe boss) into cohesive entity, renderer, HUD, and scene modules with regression tests
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Plan**: `tooling/agent-harness/plans/plan-001-modular-codebase-refactoring.md`
- **Research**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-004-refactor-stage-02-timing.md` (`PASS`)
- **Depends On**: `task-001`
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture`

## Scope (Allowed Files ONLY — Safe for Parallel Wave 2)

- `src/entities/stage_02_timing/__init__.py`
- `src/entities/stage_02_timing/stage_02_boss.py` (`BossDarkScythe` AI/FSM, posture, attacks, stagger)
- `src/scenes/stage_02_timing/__init__.py`
- `src/scenes/stage_02_timing/stage_02_boss_renderer.py` (Dark Scythe body/eyes, scythe attack visuals, telegraph zones)
- `src/scenes/stage_02_timing/stage_02_renderer.py` (background/pillars, hero walk/duel sprite, walk HUD, 2nd seal, victory/game-over screens)
- `src/scenes/stage_02_timing/stage_02_hud.py` (`DuelHUD`, renamed cleanly from `duel_hud.py`)
- `src/scenes/stage_02_timing/stage_02_scene.py` (`Stage02Timing` FSM, dodges, parry, attack resolution)
- Remove old `src/scenes/stage_02_timing/boss_dark_scythe.py` and `src/scenes/stage_02_timing/duel_hud.py` once migrated
- `tests/test_stage_02_timing.py`

Do NOT modify `main.py`, `src/core/*`, `src/states/*`, `src/shared/*`, or any other stage's files.

## Acceptance Criteria

1. Follow TDD: write `tests/test_stage_02_timing.py` covering Stage 02 invariants before/during refactoring and verify 100% pass after decomposition.
2. `stage_02_scene.py` (627L) and `boss_dark_scythe.py` (453L) are cleanly decomposed with every file carrying the `stage_02_` prefix and following acyclic imports (`entities` → `scenes/*_renderer,hud` → `scenes/stage_02_scene`).
3. `Stage02Timing` in `src.scenes.stage_02_timing.stage_02_scene` preserves 100% compatibility with `src/core/engine.py`.
4. `tests/test_stage_02_timing.py` verifies:
   - Smoke lifecycle (`enter`, `handle_event`, multi-tick `update`, offscreen `draw`, `MENU` → `"lobby"`, `RESET`);
   - Walking right past `walk_x >= 360` transitions `STATE_WALK` → `STATE_CUTSCENE` → `STATE_DUEL`;
   - Correct directional dodges evade `SWEEP`/`SLAM`/`HIGH_SLASH` without HP loss, while missed defense reduces `player_hp` and HP 0 triggers `STATE_GAME_OVER`;
   - Parry (`K_z`) on active strike calls `boss.on_parried()`, drops posture by 35, triggers `STATE_STAGGERED` at 0 posture; attacking (`K_x`) staggered boss deals critical (-20 HP); defeating boss transitions to `STATE_VICTORY` and seal collection registers `"stage_02"`.
5. `.\venv\Scripts\python.exe -m unittest tests.test_stage_02_timing -v` passes 100% headlessly.

## Implementation Summary

Decomposed `stage_02_timing` (previously monolithic `stage_02_scene.py` 627L + `boss_dark_scythe.py` 453L + `duel_hud.py` 163L) using Red-Green-Refactor TDD into cohesive, stage-prefixed modules with strictly acyclic layer dependencies (`entities` -> `scenes/*_renderer,hud` -> `scenes/stage_02_scene`):

- **`src/entities/stage_02_timing/stage_02_boss.py`** (194L): Extracted pure `BossDarkScythe` AI/FSM (`STATE_IDLE`, `STATE_WINDUP`, `STATE_ACTIVE`, `STATE_RECOVERY`, `STATE_STAGGERED`, `STATE_DEFEATED`), posture damage/recovery, combo strike progression, and public `get_attack_color()` with zero `pygame` or `src.scenes` imports.
- **`src/scenes/stage_02_timing/stage_02_boss_renderer.py`** (212L): Extracted Dark Scythe rendering (`draw_boss`, `_draw_body`, `_draw_scythe`, `_draw_telegraph_warning`) for shadow, hooded body, glowing eyes/stagger stars, attack-specific scythe poses, and telegraphed danger zones.
- **`src/scenes/stage_02_timing/stage_02_renderer.py`** (275L): Extracted scene & hero rendering (`draw_background`, `draw_pillars`, `draw_ground`, `draw_walk_player`, `draw_duel_player`, `draw_walk_hud`, `draw_cutscene_banner`, `draw_cosmic_seal`, `draw_victory_screen`, `draw_game_over_screen`).
- **`src/scenes/stage_02_timing/stage_02_hud.py`** (141L): Renamed `DuelHUD` cleanly from `duel_hud.py` and trimmed unused constant imports.
- **`src/scenes/stage_02_timing/stage_02_scene.py`** (384L): Preserved `Stage02Timing` class, constants, FSM (`STATE_WALK`, `STATE_CUTSCENE`, `STATE_DUEL`, `STATE_VICTORY`, `STATE_GAME_OVER`), directional dodges, parry/posture/stagger/critical combat, seal collection, and `Engine` compatibility while delegating all rendering to `stage_02_renderer`, `stage_02_boss_renderer`, and `stage_02_hud`.
- Removed legacy `src/scenes/stage_02_timing/boss_dark_scythe.py` and `src/scenes/stage_02_timing/duel_hud.py`.
- **`tests/test_stage_02_timing.py`** (394L): Added 13 headless characterization, unit, architecture, and smoke tests using `tests/helpers.py`.

## Changed Files & Line Counts

| Action | File | Lines |
|---|---|---:|
| Created | `src/entities/stage_02_timing/__init__.py` | 1 |
| Created | `src/entities/stage_02_timing/stage_02_boss.py` | 194 |
| Preserved | `src/scenes/stage_02_timing/__init__.py` | 1 |
| Created | `src/scenes/stage_02_timing/stage_02_boss_renderer.py` | 212 |
| Created | `src/scenes/stage_02_timing/stage_02_renderer.py` | 275 |
| Created (renamed) | `src/scenes/stage_02_timing/stage_02_hud.py` | 141 |
| Modified | `src/scenes/stage_02_timing/stage_02_scene.py` | 384 |
| Removed | `src/scenes/stage_02_timing/boss_dark_scythe.py` | *(was 453)* |
| Removed | `src/scenes/stage_02_timing/duel_hud.py` | *(was 163)* |
| Created | `tests/test_stage_02_timing.py` | 394 |

## Verification

### Automated Headless Checks — **Verified**

1. **Baseline TDD Red run (before refactoring)**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_02_timing -v`
   - Result: 8/8 behavioral characterization tests passed against original `Stage02Timing`; 5/5 decomposition/module tests failed as expected (`ModuleNotFoundError` / legacy files still present).
2. **Post-refactor Stage 02 + Core Engine run**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_02_timing tests.test_core_engine -v`
   - Result: `Ran 25 tests in 0.202s — OK` (exit code 0, `pygame-ce 2.5.8`, `SDL 2.32.10`, `Python 3.14.4`).
3. **Standalone Stage 02 run**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_02_timing -v`
   - Result: `Ran 13 tests in 0.112s — OK` (exit code 0).

### Interactive Visual / Gameplay Verification — **Not Verified** (Sandbox Limitation)

Headless `SDL_VIDEODRIVER=dummy` verifies state transitions, combat math, and offscreen rendering without exceptions, but does not verify live 60 FPS frame pacing or visual presentation. Manual user verification:

1. Run `.\venv\Scripts\python.exe main.py`, enter Stage 02 (`Ruínas Sagradas`) from the Lobby pedestal.
2. Walk right (`→`/`D`) past the ruins entrance to trigger the Dark Scythe cutscene and duel.
3. Confirm directional dodges (`↑` vs low sweep, `←` vs overhead slam, `↓` vs high slash), parry (`Z`) depleting posture to stagger, critical sword attack (`X`), `[R]` instant duel restart, victory seal collection (`X`), and `[ESC]` return to Lobby.
