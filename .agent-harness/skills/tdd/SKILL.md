# Skill: TDD

Follow **Red → Green → Refactor** for code changes: failing test first → minimal passing code (no unrelated edits) → refactor green; stop when ACs pass.

Headless `unittest` (Windows PowerShell 5.1):
- **Targeted** (intermediate tasks): `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.<module>`
- **Full suite** (final integration/audit): `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests`

If unable to run, prepare tests, report the command, and never claim they passed.
