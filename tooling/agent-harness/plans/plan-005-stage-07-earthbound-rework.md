# Plan: spec-005 — Stage 07 EarthBound Solo Rework

- **Spec:** `tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`
- **Tier:** Standard/Full (multi-task, cross-subsystem rework)
- **Research:** None required (existing Stage 07 & Lobby architecture inspected).

## Task Breakdown (Sequential — shared Stage 07 data/model contracts)

1. **`task-005-01-data-models-and-content`** (`Todo`)
   - **Scope:** Rework `data/stage_07_void_cave/*.json` (5 connected rooms, `Prece` cave inscription clue, 3 enemy tiers `easy`/`medium`/`hard` + Final Boss, probabilistic auto-win `< 100%` for `easy`, low drop rates, 6-slot backpack items with descriptions including passive Courage relics, media manifest), `src/entities/stage_07_void_cave/stage_07_models.py`, `src/systems/stage_07_void_cave/stage_07_content_loader.py`, `src/systems/stage_07_void_cave/stage_07_media.py`, and `tests/test_stage_07_content_and_models.py`.
   - **ACs:** AC-08, AC-10a, AC-11, AC-13 (data), AC-14–AC-18 (models/data), AC-23, AC-24 (partial).
2. **`task-005-02-combat-and-exploration-systems`** (`Todo`, depends on `task-005-01`)
   - **Scope:** Rework `src/systems/stage_07_void_cave/stage_07_combat.py`, `stage_07_exploration.py`, `stage_07_dialogue.py`, clean up/remove obsolete Fear & Hunger `stage_07_survival.py` logic (keeping clean package exports), and update `tests/test_stage_07_combat_and_survival.py` + `tests/test_stage_07_exploration_and_interactions.py`.
   - **ACs:** AC-04–AC-19, AC-24 (systems).
3. **`task-005-03-scene-battle-ui-and-lobby-integration`** (`Todo`, depends on `task-005-02`)
   - **Scope:** Rework `src/scenes/stage_07_void_cave/stage_07_renderer.py`, `stage_07_hud.py`, `stage_07_scene.py`, update Lobby pedestal label in `src/entities/lobby/lobby_pedestal.py` (and `tests/test_lobby.py` if needed), update `tests/test_stage_07_void_cave.py`, and run full test suite.
   - **ACs:** AC-01–AC-03, AC-20–AC-24.

## Verification Strategy
- Per task: independent `qa-reviewer` runs targeted `unittest` modules + inspects diffs against assigned ACs.
- Final: independent `spec-auditor` runs full `unittest discover -s tests` (headless SDL) and verifies all ACs `AC-01`..`AC-24` and constraints (including `assets/.gitkeep` untouched).

## Revision 2 Task Breakdown (2026-12-24 Playtest Refinements)

4. **`task-005-04-rebalance-combat-cadence-and-persona-strike`** (`Todo`)
   - **Scope:** Rebalance `data/stage_07_void_cave/enemies.json` & `rooms.json` (solo-fair HP/damage + slower `rolling_hp_rate`), update `stage_07_models.py`, `stage_07_combat.py` (enemy rolling HP, pause player rolling HP while locked in non-interactive beats, stepped player/enemy feedback phases & combat visual events), `stage_07_exploration.py` (fair enemy patrol vision cone & turn delay, Persona-style overworld sword strike with side/back=player_advantage, front=neutral, enemy-touch-first=enemy_advantage), and update unit tests (`test_stage_07_content_and_models.py`, `test_stage_07_combat_and_survival.py`, `test_stage_07_exploration_and_interactions.py`).
   - **ACs:** AC-04, AC-05, AC-05a, AC-11a, AC-12, AC-22a (engine), AC-24 (systems).
5. **`task-005-05-odometers-combat-feedback-and-strike-ui`** (`Todo`, depends on `task-005-04`)
   - **Scope:** Update `stage_07_hud.py`, `stage_07_renderer.py`, `stage_07_scene.py`, and `tests/test_stage_07_void_cave.py`: mechanical rolling digit odometer for BOTH player HP (bottom panel with rolling danger alert) and enemy HP (compact box near enemy's head), hit flash/shake + floating damage/`SMAAAASH!!`/`ERROU!`/`1 HP!` popups, stepped combat pacing in scene, and overworld sword slash arc input/rendering.
   - **ACs:** AC-04, AC-05a, AC-20, AC-20a, AC-22, AC-22a (UI/FX), AC-24 (full suite).
