# Skill: Human Verification Loop

## Definition

Verification in a `pygame-ce` game splits into headless automated checks (sandbox) and interactive visual/gameplay checks (user).

## Rules

- Run headless `unittest` suites and stage `update`/`draw` smoke checks locally inside the sandbox using `SDL_VIDEODRIVER='dummy'` and `SDL_AUDIODRIVER='dummy'`.
- Require human verification (`.\venv\Scripts\python.exe main.py`) for visual layout, animations, frame pacing, control feel, hitboxes, and end-to-end playtesting.
- Never claim interactive gameplay or tests passed when they were not executed.
- Clearly distinguish in task and QA artifacts:
  - **Verified** (executed headless in sandbox with recorded command/output)
  - **Not Verified** (not yet run)
  - **User Verified** (confirmed by the user running `main.py` interactively)
- Provide concise manual playtest steps whenever visual or gameplay behavior changes.

## No Existing Test Suite

When a module does not yet have automated tests under `tests/`:

- Do not invent a heavy test framework; use Python's stdlib `unittest`.
- Add focused unit tests for the changed behavior and headless stage smoke tests (`enter`, `update(1/60)`, `draw(surface)`).
- Provide manual verification commands (`.\venv\Scripts\python.exe main.py` plus exact controls/scenarios to test).
- Clearly mark verification status for both automated and manual checks.
