# Task — `task-005`

## Metadata

- **Task ID**: `task-005`
- **Title**: Decompose `secret_02_shifter` into cohesive entity, system, renderer, and scene modules with regression tests
- **Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Plan**: `tooling/agent-harness/plans/plan-001-modular-codebase-refactoring.md`
- **Research**: `tooling/agent-harness/research/research-001-codebase-architecture-audit.md`
- **Status**: `Complete`
- **QA Reference**: `tooling/agent-harness/qa/qa-task-005-refactor-secret-02-shifter.md` (`PASS`)
- **Depends On**: `task-001`
- **Assigned Role**: `task-coder`
- **Assigned Skills**: `tdd`, `minimal-code`, `outcome-driven`, `repo-awareness`, `sandbox-awareness`, `human-verification-loop`, `dependency-minimization`, `python-style`, `pygame-architecture`

## Scope (Allowed Files ONLY — Safe for Parallel Wave 2)

- `src/entities/secret_02_shifter/__init__.py`
- `src/entities/secret_02_shifter/secret_02_module.py` (`ShifterModule`, `create_hypercube_modules`, `build_boundary_solids`)
- `src/systems/secret_02_shifter/__init__.py`
- `src/systems/secret_02_shifter/secret_02_shifter_system.py` (2x3 grid cursor/swap/anchoring rules + 2D platformer physics, coyote/jump buffer, key & portal logic)
- `src/scenes/secret_02_shifter/__init__.py`
- `src/scenes/secret_02_shifter/secret_02_renderer.py` (frame, modules, hero, shifter overlay, HUD, warnings, victory screen)
- `src/scenes/secret_02_shifter/secret_02_scene.py` (`Secret02Shifter` lifecycle, mode toggle, reset, orchestration)
- `tests/test_secret_02_shifter.py`

Do NOT modify `main.py`, `src/core/*`, `src/states/*`, `src/shared/*`, or any other stage's files.

## Acceptance Criteria

1. Follow TDD: write `tests/test_secret_02_shifter.py` covering Secret 02 invariants before/during refactoring and verify 100% pass after decomposition.
2. `secret_02_scene.py` (698L) is cleanly decomposed across `entities/`, `systems/`, and `scenes/` with `secret_02_` prefixes and acyclic imports.
3. `Secret02Shifter` in `src.scenes.secret_02_shifter.secret_02_scene` preserves 100% compatibility with `src/core/engine.py`.
4. `tests/test_secret_02_shifter.py` verifies:
   - Smoke lifecycle (`enter`, `handle_event`, multi-tick `update`, offscreen `draw`, `MENU` → `"lobby"`, `RESET`);
   - 6 modules in 2x3 grid + outer boundary solids prevent escaping the hypercube;
   - Toggling `SHIFT_MODE` switches between platforming and grid manipulation; anchoring rule blocks selecting/swapping the module occupied by the player and triggers warning; swapping two unoccupied modules swaps their grid slots;
   - Exit portal stays locked until key is collected (`has_key=True`); reaching portal with key sets `is_level_cleared=True` and `flags["secret_02_cleared"] = True` WITHOUT adding to `collected_seals`.
5. `.\venv\Scripts\python.exe -m unittest tests.test_secret_02_shifter -v` passes 100% headlessly.


## Implementation Summary

Followed TDD (Red → Green → Refactor) to decompose `src/scenes/secret_02_shifter/secret_02_scene.py` (previously 698 lines) into cohesive, acyclic modules prefixed with `secret_02_`, preserving 100% behavioral and `Engine` compatibility:

- **`src/entities/secret_02_shifter/secret_02_module.py`** (165 lines): Extracted `ShifterModule` (data, lerp interpolation, world solid/key/portal geometry helpers), `create_hypercube_modules()` (modules A–F with original rects/flags), and `build_boundary_solids()` (top/left/right containment barriers). Imports only `pygame` and `src.core.constants`.
- **`src/systems/secret_02_shifter/secret_02_shifter_system.py`** (273 lines): Extracted 2x3 grid cursor/swap/player-anchoring rules (`find_player_module`, `update_module_targets`, `trigger_warning`, `update_shifter_mode`) and 2D platformer mechanics (`update_platformer_mode` with coyote time, jump buffering, axis-separated collision resolution, Hypercube Key pickup, bottom-fall reset, and exit portal progression). Imports only stdlib, `pygame`, `src.core.constants`, and `secret_02_module` (acyclic).
- **`src/scenes/secret_02_shifter/secret_02_renderer.py`** (382 lines): Extracted all rendering (`draw_module`, `draw_player`, `draw_hud`, `draw_secret_02_scene`) covering containment frame, boundary barriers, modules, spikes, key, locked/unlocked portal, player sprite/shadow, shifter overlay, HUD panels, warnings, and victory overlay.
- **`src/scenes/secret_02_shifter/secret_02_scene.py`** (173 lines, down from 698): Slimmed `Secret02Shifter(BaseStage)` down to lifecycle (`enter`, `handle_event`, `update`, `draw`), mode toggling (`SHIFT_MODE`), `MENU`/`RESET` handling, and delegation.
- **`tests/test_secret_02_shifter.py`** (452 lines): Added 12 headless characterization, regression, and modular unit tests covering smoke lifecycle, `MENU`/`RESET`, `SceneManager` integration, 2x3 grid + containment walls, platforming (grounding, jump, coyote time, jump buffer, bottom fall reset), `SHIFT_MODE` toggle + cursor bounds, anchoring restriction + warning expiry, unoccupied module swapping + lerp, locked/unlocked portal progression (`flags["secret_02_cleared"] = True` without incrementing `collected_seals`), and direct unit tests for the new entity/system/renderer modules.

*Spec vs Skill note*: Per `spec-001` AC 1–2, production code is organized under `src/entities/`, `src/systems/`, and `src/scenes/` (overriding legacy root `stages/` paths in `pygame-architecture/SKILL.md`).

## Changed Files & Line Counts

| File | Action | Lines |
|---|---|---:|
| `src/entities/secret_02_shifter/__init__.py` | Created | 1 |
| `src/entities/secret_02_shifter/secret_02_module.py` | Created | 165 |
| `src/systems/secret_02_shifter/__init__.py` | Created | 1 |
| `src/systems/secret_02_shifter/secret_02_shifter_system.py` | Created | 273 |
| `src/scenes/secret_02_shifter/secret_02_renderer.py` | Created | 382 |
| `src/scenes/secret_02_shifter/secret_02_scene.py` | Modified (698 → 173) | 173 |
| `tests/test_secret_02_shifter.py` | Created | 452 |
| `tooling/agent-harness/tasks/task-005-refactor-secret-02-shifter.md` | Updated (`Todo → In Progress → QA`) | — |

## Verification

### Automated Headless Checks — **Verified**

1. **TDD Red phase (baseline before creating new modules)**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_secret_02_shifter -v`
   - Result: 10/10 behavioral characterization tests passed against monolith; 2/2 modular unit tests failed with `ModuleNotFoundError: No module named 'src.entities.secret_02_shifter'`.
2. **TDD Green & Refactor verification (Secret 02 + Core Engine)**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_secret_02_shifter tests.test_core_engine -v`
   - Result: `Ran 24 tests in 0.276s — OK` (exit code `0`).
3. **Standalone Secret 02 suite + isolated acyclic import check**:
   - Command: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -c "import src.entities.secret_02_shifter.secret_02_module, src.systems.secret_02_shifter.secret_02_shifter_system, src.scenes.secret_02_shifter.secret_02_renderer, src.scenes.secret_02_shifter.secret_02_scene; print('IMPORTS_OK')" ; .\venv\Scripts\python.exe -m unittest tests.test_secret_02_shifter -v`
   - Result: `IMPORTS_OK`, `Ran 12 tests in 0.081s — OK` (exit code `0`).

### Interactive Visual / Gameplay Verification — **Not Verified** (Sandbox Limitation)

Interactive GUI rendering and real-time play feel require user execution outside the headless sandbox:
1. Run `.\venv\Scripts\python.exe main.py`.
2. Enter the `Secret 2` pedestal from the Lobby.
3. Verify platforming movement (`A`/`D`, `SPACE`), containment walls, `TAB`/`SHIFT` Shifter Mode overlay, anchoring warning when trying to select the occupied module, smooth swap interpolation of two unoccupied modules, collecting the key in Module `[D]`, unlocking and entering the portal in Module `[F]`, `[R]` reset, and `[ESC]` return to Lobby.
