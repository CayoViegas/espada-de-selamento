# Skill: Sandbox Awareness

## Definition

Operate within the capabilities of the Antigravity sandbox on Windows (PowerShell 5.1).

## Project Environment

- Python runtime: `.\venv\Scripts\python.exe` (with `pygame-ce` installed; standard library `unittest` available).
- Shell: Windows PowerShell 5.1 — avoid bash-only operators (`&&`, `||`) and POSIX utilities (`grep`, `head`, `rm -rf`). Use `;` and PowerShell cmdlets.
- Headless Pygame: Set `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'` before running automated tests or stage smoke checks inside the sandbox.
- Interactive GUI: Running `.\venv\Scripts\python.exe main.py` for visual/gameplay testing requires user execution outside the sandbox.

## Rules

- Do not assume internet access or package installation (`pip install`) inside the sandbox.
- Do not assume `pytest` or external test runners exist (use `.\venv\Scripts\python.exe -m unittest`).
- Do not assume interactive display output works inside the sandbox.
- Report environmental limitations honestly.
- Use the safest available alternative.
