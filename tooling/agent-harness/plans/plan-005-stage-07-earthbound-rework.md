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
