# Skill: Human Verification Loop

- **Sandbox (headless)**: Run `unittest` + stage smoke (`enter`, `update(1/60)`, `draw(surface)`) with `SDL_VIDEODRIVER='dummy'` & `SDL_AUDIODRIVER='dummy'`.
- **User (interactive)**: Require `.\venv\Scripts\python.exe main.py` for visuals, animations, pacing, feel, hitboxes, and playtesting; include concise manual steps for visual/gameplay changes.
- Never claim unexecuted checks passed. Mark every check: **Verified** (sandbox command/result), **Not Verified**, or **User Verified**.
- For untested modules, add focused stdlib `unittest` + headless smoke checks under `tests/`.
