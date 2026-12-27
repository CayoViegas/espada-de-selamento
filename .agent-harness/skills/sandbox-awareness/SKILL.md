# Skill: Sandbox Awareness

- **Runtime**: Windows PowerShell 5.1 with `.\venv\Scripts\python.exe` (`pygame-ce` + stdlib `unittest`).
- **Shell**: In PowerShell, never use bash-only chaining (`&&`, `||`) or POSIX tools (`grep`, `head`, `rm -rf`). Use `;` and PowerShell cmdlets.
- **Headless Pygame**: Always prefix automated tests/smoke checks with `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'`.
- **Limits**: No `pip install`, no `pytest`, no interactive GUI checks (`.\venv\Scripts\python.exe main.py` requires user execution). Platform sandbox limits are in the platform adapter.
- Report environment limitations honestly and use the safest local alternative.
