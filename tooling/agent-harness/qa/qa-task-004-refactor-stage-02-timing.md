# QA Review — `task-004`

## Metadata

- **Task**: `tooling/agent-harness/tasks/task-004-refactor-stage-02-timing.md`
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Reviewer Role**: `qa-reviewer` (independent review)
- **Reviewed At**: 2026-12-22
- **Verdict**: **`PASS`**

---

## Summary

Independent QA review confirms that `task-004` cleanly decomposes `stage_02_timing` (previously monolithic `stage_02.py` 627L + `boss_dark_scythe.py` 453L + `duel_hud.py` 163L) into five cohesive, explicitly `stage_02_`-prefixed modules across entity, rendering, HUD, and scene layers, removes legacy `boss_dark_scythe.py` and `duel_hud.py`, maintains a strictly acyclic import DAG, preserves 100% behavioral fidelity against `HEAD:stages/stage_02_timing/*`, remains fully compatible with `src/core/engine.py`, and passes all 13 headless regression/smoke/architecture tests in `tests/test_stage_02_timing.py`.

---

## Acceptance Criteria Verification

| # | Acceptance Criterion | Status | Evidence |
| --- | --- | --- | --- |
| 1 | TDD followed: `tests/test_stage_02_timing.py` covers Stage 02 invariants and passes 100% after decomposition. | **Pass** (Agent-Verified) | Inspected `tests/test_stage_02_timing.py` (479 lines, 13 tests across 6 test classes covering module structure, smoke lifecycle, shortcuts, walk/cutscene, directional dodges/damage/game-over, parry/stagger/critical/victory/seal, and Boss/HUD unit tests). Executed independently headlessly: `Ran 13 tests in 0.109s — OK`. |
| 2 | `stage_02_scene.py` (627L) and `boss_dark_scythe.py` (453L) are cleanly decomposed with every file carrying the `stage_02_` prefix and following acyclic imports (`entities` → `scenes/*_renderer,hud` → `scenes/stage_02_scene`), and legacy `boss_dark_scythe.py` / `duel_hud.py` are removed. | **Pass** (Agent-Verified) | Verified filesystem and AST imports: all modules carry `stage_02_` prefix (`stage_02_boss.py`, `stage_02_boss_renderer.py`, `stage_02_hud.py`, `stage_02_renderer.py`, `stage_02_scene.py`); legacy `boss_dark_scythe.py` and `duel_hud.py` are absent with zero dangling imports anywhere in `main.py`, `src/`, or `tests/`; AST import inspection confirms strict acyclic layering with zero `src.scenes` or `pygame` imports in `stage_02_boss.py` and zero `stage_02_scene` imports in renderer/HUD modules. |
| 3 | `Stage02Timing` in `src.scenes.stage_02_timing.stage_02_scene` preserves 100% compatibility with `src/core/engine.py`. | **Pass** (Agent-Verified) | Verified against `src/core/engine.py` (lines 24, 56) and `src/core/base_stage.py`: `Stage02Timing` subclasses `BaseStage`, is importable from `src.scenes.stage_02_timing.stage_02_scene`, and preserves `__init__(self, scene_manager, game_state, input_manager)`, `enter(previous_stage_id: str | None = None)`, `handle_event(event)`, `update(dt)`, and `draw(surface)`. |
| 4 | `tests/test_stage_02_timing.py` verifies smoke lifecycle (`enter`, `handle_event`, multi-tick `update`, offscreen `draw`, `MENU` → `"lobby"`, `RESET`), `walk_x >= 360` (`STATE_WALK` → `STATE_CUTSCENE` → `STATE_DUEL`), directional dodges (`SWEEP`/`SLAM`/`HIGH_SLASH`) vs missed defense/HP 0 → `STATE_GAME_OVER`, and parry (`K_z`) → `boss.on_parried()` (-35 posture, `STATE_STAGGERED` at 0), staggered critical (`K_x`, -20 HP), boss defeat → `STATE_VICTORY`, and seal registration (`"stage_02"`). | **Pass** (Agent-Verified) | Inspected every test method in `tests/test_stage_02_timing.py`: all required behavioral scenarios are explicitly tested with deterministic assertions, including all boss states/telegraphs/dodges in offscreen `draw`, `MENU` fade-out to `"lobby"`, `RESET` in walk/duel/game-over, walk-to-cutscene-to-duel timing, subTests for `SWEEP+UP`/`SLAM+LEFT`/`HIGH_SLASH+DOWN`, invulnerability window and `STATE_GAME_OVER`, parry posture `-35` and stagger at `0`, chip `-4 HP` + critical `-20 HP` + lethal hit → `STATE_VICTORY`, and `game_state.collected_seals` / `stage_02_cleared`. |
| 5 | `.\venv\Scripts\python.exe -m unittest tests.test_stage_02_timing -v` passes 100% headlessly. | **Pass** (Agent-Verified) | Executed independently with dummy SDL drivers → Exit code `0`, `Ran 13 tests in 0.109s`, `OK`. |

---

## Independent Verification Evidence

### Verified (Agent-Verified — Headless in Sandbox)

1. **Targeted Headless `unittest` Execution**:
   - Command:
     ```powershell
     $env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_02_timing -v
     ```
   - Result: Exit code `0`, `Ran 13 tests in 0.109s`, `OK` (`pygame-ce 2.5.8`, `SDL 2.32.10`, `Python 3.14.4`).
   - Passing tests (13/13):
     - `TestBossDarkScytheAndHUDUnit.test_boss_fsm_combo_steps_and_no_consecutive_duplicate_attack`
     - `TestBossDarkScytheAndHUDUnit.test_duel_hud_feedback_timer_and_offscreen_draw`
     - `TestStage02DodgeDamageAndGameOver.test_correct_directional_dodges_evade_each_telegraphed_attack`
     - `TestStage02DodgeDamageAndGameOver.test_missed_defense_reduces_hp_and_zero_hp_triggers_game_over`
     - `TestStage02ModuleStructure.test_acyclic_layer_imports`
     - `TestStage02ModuleStructure.test_decomposed_modules_import_cleanly_and_expose_expected_symbols`
     - `TestStage02ModuleStructure.test_legacy_stage_02_files_are_removed`
     - `TestStage02ParryStaggerCriticalAndVictory.test_attacking_staggered_boss_deals_critical_and_defeat_allows_seal_collection`
     - `TestStage02ParryStaggerCriticalAndVictory.test_parry_drops_posture_by_35_and_staggers_at_zero`
     - `TestStage02SmokeAndShortcuts.test_menu_shortcut_switches_to_lobby`
     - `TestStage02SmokeAndShortcuts.test_reset_shortcut_behaviour_in_walk_duel_and_game_over`
     - `TestStage02SmokeAndShortcuts.test_smoke_lifecycle_across_all_states`
     - `TestStage02WalkAndCutscene.test_walk_right_past_360_transitions_to_cutscene_then_duel`

2. **Bytecode Compilation & `BaseStage` Contract Check**:
   - Command:
     ```powershell
     $env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -c "import py_compile; files = ['src/entities/stage_02_timing/__init__.py', 'src/entities/stage_02_timing/stage_02_boss.py', 'src/scenes/stage_02_timing/__init__.py', 'src/scenes/stage_02_timing/stage_02_boss_renderer.py', 'src/scenes/stage_02_timing/stage_02_hud.py', 'src/scenes/stage_02_timing/stage_02_renderer.py', 'src/scenes/stage_02_timing/stage_02_scene.py', 'tests/test_stage_02_timing.py']; [py_compile.compile(f, doraise=True) for f in files]; from src.core.base_stage import BaseStage; from src.scenes.stage_02_timing.stage_02_scene import Stage02Timing; assert issubclass(Stage02Timing, BaseStage); print('ALL_OK')"
     ```
   - Result: Exit code `0`, `ALL_OK`.

3. **AST Import DAG, Legacy Removal & Physical Line Counts**:
   - `src/entities/stage_02_timing/__init__.py` (1L): package docstring only.
   - `src/entities/stage_02_timing/stage_02_boss.py` (232L): imports `['random', 'src.core.constants', 'src.shared.fx.effects']`.
   - `src/scenes/stage_02_timing/__init__.py` (1L): package docstring only.
   - `src/scenes/stage_02_timing/stage_02_boss_renderer.py` (245L): imports `['math', 'pygame', 'src.core.constants', 'src.entities.stage_02_timing.stage_02_boss', 'src.shared.ui.text_renderer']`.
   - `src/scenes/stage_02_timing/stage_02_hud.py` (157L): imports `['pygame', 'src.core.constants', 'src.shared.ui.text_renderer']`.
   - `src/scenes/stage_02_timing/stage_02_renderer.py` (315L): imports `['math', 'pygame', 'src.core.constants', 'src.shared.ui.text_renderer']`.
   - `src/scenes/stage_02_timing/stage_02_scene.py` (458L): imports `['pygame', 'random', 'src.core.base_stage', 'src.core.constants', 'src.entities.stage_02_timing.stage_02_boss', 'src.scenes.stage_02_timing.stage_02_boss_renderer', 'src.scenes.stage_02_timing.stage_02_hud', 'src.scenes.stage_02_timing.stage_02_renderer', 'src.shared.fx.effects']`.
   - `tests/test_stage_02_timing.py` (479L): stdlib `unittest` + `pygame` + `tests.helpers`; zero external dependencies; zero rigid line-count gates.
   - Legacy file check: `src/scenes/stage_02_timing/boss_dark_scythe.py` and `src/scenes/stage_02_timing/duel_hud.py` confirmed removed; `Select-String` across `main.py`, `src/**/*.py`, and `tests/*.py` confirmed zero remaining imports of either legacy module.

4. **Behavioral Preservation Audit (`HEAD:stages/stage_02_timing/*` vs Refactored Modules)**:
   - Line-by-line comparison confirmed exact preservation of:
     - `BossDarkScythe` constants (`MAX_HP=120`, `MAX_POSTURE=100`, `POSTURE_PARRY_DAMAGE=35`, `POSTURE_RECOVERY_RATE=5.0`, `STAGGER_DURATION=3.2`, dimensions, attack windup/active/recovery timings, combo interval/count), FSM transitions, posture recovery, parry stagger logic, particle bursts, and screen shake parameters. Public `get_attack_color()` replaces `_get_attack_color()` with identical color mappings.
     - `stage_02_boss_renderer.py` (`draw_boss`, `_draw_body`, `_draw_scythe`, `_draw_telegraph_warning`): identical geometry, alpha pulsing formulas, eye/star colors, scythe positions across all states/attacks, and Portuguese telegraph prompts.
     - `stage_02_hud.py` (`DuelHUD`): identical hearts, boss HP/posture bars, stagger banner, combat feedback timer, and bottom controls strip (unused color imports cleanly trimmed).
     - `stage_02_renderer.py`: identical twilight sky, moon, mountain silhouettes, carved pillars, stone ground, walk/duel hero sprite & dodge trajectory interpolation, walk HUD, cutscene banner, floating 2nd Cosmic Seal, victory modal, and game-over overlay.
     - `stage_02_scene.py` (`Stage02Timing`): identical draw layering order, universal `MENU`/`RESET` handling (including instant duel reset in `STATE_DUEL`/`STATE_GAME_OVER`), hitstop freeze, dodge/parry/attack resolution, critical/chip damage, victory transition, and `"stage_02"` seal collection.

### Not Verified (Requires User Verification Outside Sandbox)

- Live 60 FPS frame pacing, hitstop feel, visual clarity of telegraphs/animations, and full interactive playtesting cannot be verified under `SDL_VIDEODRIVER=dummy`.
- **Recommended Manual Playtest Steps for User**:
  1. Run `.\venv\Scripts\python.exe main.py` and enter Stage 02 (`Ruínas Sagradas`) from the Lobby pedestal.
  2. Walk right (`→`/`D`) past the ruins threshold (`x >= 360`) to verify the Dark Scythe cutscene transition into the duel.
  3. Test directional dodges (`↑` vs low sweep, `←` vs overhead slam, `↓` vs high slash), parry (`Z`) breaking posture into stagger, critical attack (`X`), `[R]` instant duel restart from duel/game-over, victory 2nd Cosmic Seal collection (`X`), and `[ESC]` return to Lobby.

---

## Findings & Notes

- **Blocking Findings**: None (`0`).
- **Non-Blocking Notes**:
  1. **Spec vs Skill Precedence**: `spec-001` mandates `src/entities/stage_02_timing/*` and `src/scenes/stage_02_timing/*` rather than legacy root `stages/stage_02_timing/*` referenced in `.agent-harness/skills/pygame-architecture/SKILL.md` and `.agent-harness/skills/repo-awareness/SKILL.md`. Implementation strictly follows `spec-001`.
  2. **Line-Count Reporting Minor Discrepancy (Informational)**: The `task-004` Implementation Summary table lists non-blank/lower line counts (`194`, `212`, `275`, `141`, `384`, `394`), whereas actual physical file line counts (including blank lines) are `232`, `245`, `315`, `157`, `458`, `479`. Because `spec-001` explicitly rejects rigid line-count ceilings and all modules are cleanly single-responsibility and cohesive, this is purely informational and non-blocking.
  3. **Parallel Wave 2 Isolation**: Targeted `unittest` execution was intentionally scoped exclusively to `tests.test_stage_02_timing` while sibling Wave 2 tasks execute in parallel.

---

## Lifecycle Recommendation

`task-004` satisfies all acceptance criteria and passes independent QA review. Eligible to transition `QA -> Complete` per `.agent-harness/state/state-machine.md`.
