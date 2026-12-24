# Task: task-005-03 — Stage 07 Battle UI, Scene Integration & Lobby Update

- **Spec:** `spec-005` (`tooling/agent-harness/specs/spec-005-stage-07-earthbound-rework.md`)
- **Status:** Complete
- **Depends On:** `task-005-02`
- **Assigned Files:**
  - `src/scenes/stage_07_void_cave/stage_07_renderer.py`
  - `src/scenes/stage_07_void_cave/stage_07_hud.py`
  - `src/scenes/stage_07_void_cave/stage_07_scene.py`
  - `src/scenes/stage_07_void_cave/__init__.py`
  - `src/entities/lobby/lobby_pedestal.py`
  - `tests/test_stage_07_void_cave.py`
  - `tests/test_lobby.py` (only if pedestal label assertion needs update)
- **Relevant ACs:** AC-01–AC-03, AC-20–AC-24.
- **Target Verification:** `.\venv\Scripts\python.exe -m unittest discover -s tests` (full suite, headless SDL).

## Requirements
- **Fear & Hunger-Inspired Battle Layout (`stage_07_renderer.py`, `stage_07_hud.py`)**:
  - **Upper viewport (~68–72% of screen height)**: 100% free of HUD, banners, text boxes, or menus. Renders atmospheric Void Cave corridor perspective, large prominent enemy art centered in upper-middle, and the **protagonist back sprite** in lower-middle foreground facing the enemy.
  - **Bottom UI bar (~28–32% of screen height)**: Split side-by-side into framed panels:
    - **Left panel**: vertical command menu (`Atacar`, `Prece`, `Mochila`, `Defender`, `Fugir` — or 4–5 clean options fitting neatly).
    - **Right panel**: protagonist name, **Rolling HP Counter** (animated odometer digits + HP bar), effective Courage & active eccentric status badge, and integrated combat message / backpack item list + item description area.
  - Expose layout rects/constants (e.g., `BATTLE_HUD_TOP_Y`) so tests can objectively assert no HUD elements draw above the bottom bar.
- **Exploration & Scene Flow (`stage_07_scene.py`)**:
  - 5-room top-down exploration with enemy facing indicators, inverted-control visual indicator when eccentric status is active, Auto-Win quick feedback banner, interactive cave inscription linking `Prece` to final boss, backpack menu showing item descriptions and full-bag swap/discard UI, boss battle climax via `Prece`, Cosmic Seal award (`stage_07_cleared = True`, no double-count), defeat/victory screens, and `ESC` (Lobby) / `R` (Restart) shortcuts.
- **Lobby Pedestal (`lobby_pedestal.py`)**: Update `stage_07` subtitle/description from Fear & Hunger to EarthBound-style Solo RPG while keeping `is_ready = True` and `TOTAL_SEALS = 8`.


## Implementation Delta
- `src/scenes/stage_07_void_cave/stage_07_hud.py`: Added `BATTLE_HUD_TOP_Y = 252` (70% upper viewport / 30% bottom bar) and `get_battle_layout(width, height)`. Implemented `draw_battle_hud` strictly at `y >= BATTLE_HUD_TOP_Y` with left vertical command menu (`Atacar`, data-driven `Prece`, `Mochila`, `Defender`, `Fugir`) and right status panel (protagonist name, animated flashing Rolling HP odometer + proportional bar, effective Courage, `[VERTIGEM]` badge, battle message log, and 6-slot backpack + selected item description). Added `draw_exploration_hud` (with `VERTIGEM: CONTROLES INVERTIDOS` badge and Auto-Win banner) and `draw_backpack_overlay` (selected item description + full-bag swap/decline UI).
- `src/scenes/stage_07_void_cave/stage_07_renderer.py`: Replaced legacy Fear & Hunger renderer with `draw_battle_scene` (HUD-free upper Void Cave corridor perspective, centered enemy battle art with boss barrier visual aura, protagonist back sprite in lower-middle foreground), `draw_exploration` (5-room top-down cave with enemy facing cones/chevrons, tier rings, hazards, inscriptions, pickups, Seal Altar, and `vertigem_vazio` border pulse), `draw_inscription_overlay`, `draw_victory_overlay`, and `draw_defeat_overlay`.
- `src/scenes/stage_07_void_cave/stage_07_scene.py` & `__init__.py`: Rewrote `Stage07VoidCave(BaseStage)` for EarthBound solo RPG flow (exploration, real-time rolling HP in `MODE_COMBAT`, Auto-Win banner, Sala 4 inscription reader, backpack & full-bag swap/decline for pickups and drops, `Prece` boss climax, Cosmic Seal award without double-counting, defeat only at `displayed_hp <= 0`, universal `ESC`/`R` shortcuts).
- `src/entities/lobby/lobby_pedestal.py`: Updated `stage_07` pedestal genre to `"EarthBound Solo RPG"` (`is_ready = True`, `TOTAL_SEALS = 8`).
- `tests/test_stage_07_void_cave.py`: Replaced legacy tests with 10 deterministic headless tests covering AC-01–AC-03 and AC-20–AC-24 (including spy assertions that zero battle text/panels draw above `BATTLE_HUD_TOP_Y`).

## Verification Evidence
- **Verified:**
  - `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest tests.test_stage_07_void_cave` → `Ran 10 tests in 0.089s — OK`
  - `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests` → `Ran 204 tests in 1.089s — OK`
- **Not Verified:** Interactive GUI execution (`main.py`) requires user desktop display outside headless sandbox.
