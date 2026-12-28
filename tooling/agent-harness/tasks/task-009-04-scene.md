# Task 009-04: Cena, visual, lobby, selo e README

Spec: `spec-009` | ACs: 01–03, 17–20 | Status: Complete (QA PASS: qa/qa-task-009-04-scene.md)

## Arquivos
- `src/scenes/secret_03_tower/` (cena, renderer, HUD, com prefixo `secret_03_`)
- `src/core/engine.py`, `src/states/game_state.py`, `src/scenes/lobby/lobby_stage.py`, `src/entities/lobby/lobby_pedestal.py` (mínimo necessário)
- `tests/test_secret_03_scene.py`, testes que fixam 9 selos, `README.md`
- `tests/test_project_structure_and_imports.py`: registrar `secret_03_tower` em `STAGE_OWNERSHIP_PREFIXES` e `secret_03` em `EXPECTED_STAGE_IDS` (falha conhecida até esta tarefa)

## Escopo
- Portal `secret_03` trancado até a flag `secret_03_unlocked` (marcada pela fase 6); segue o padrão do portal `secret_01`. A passagem da fase 3 não muda e não libera.
- Teclas: `WASD`/setas, `Z`/`Espaço` pulo, `X`/`J` golpe, `↓`+pulo desce, `ESC` lobby. Reentrar recomeça.
- Vitória concede o selo uma vez (`secret_03_cleared`), total 10, portal marcado.
- HUD com vida do jogador e do chefe; resposta visual a cada acerto; ataques anunciados legíveis.
- Textos em português, sem `▯`; formas geométricas originais; 1280x720.
- Sem comando de teste que abra o portal liberado.
- Teste dirige a cena por eventos/teclas até a vitória.

## Evidência
- Novos: `src/scenes/secret_03_tower/` (`__init__.py`, `secret_03_scene.py`, `secret_03_renderer.py`, `secret_03_boss_renderer.py`, `secret_03_hud.py`), `tests/test_secret_03_scene.py`.
- Alterados: `engine.py` (registro), `game_state.py` (total 10, `secret_03_cleared`), `lobby_stage.py`, `lobby_pedestal.py` (`[Trancado]`), `README.md`.
- Testes atualizados para 10 selos / `secret_03`: `test_core_engine.py` (inclui `EXPECTED_STAGES`), `test_lobby.py`, `test_secret_01_scene.py`, `test_secret_02_shifter.py`, `test_project_structure_and_imports.py`.
- Além das teclas do escopo, `R` volta ao ponto de controle (padrão do repositório).
- **Verified:** suíte completa headless (`unittest discover -s tests`): 381 testes, OK. A cena é levada à vitória só por eventos de tecla.
- **Verified:** capturas offscreen 1280x720 inspecionadas (subida, golpe, avisos, proteção, cabeça exposta, vitória).
- **Not Verified:** jogo na janela entrando pela fase 6: controles, ritmo, efeitos animados e dificuldade (AC-21, usuário).

Correções do QA (achados 1-4):
- Aviso "PROTEGIDA" fica 1 s na tela; cabeça fora de alcance após mergulho não é desenhada como aberta; `R` listado na dica de controles.
- `secret_03_session.py`: teclas seguradas durante `R`/morte não contam como novo aperto.
- **Verified:** testes novos falharam antes e passam; suíte completa headless: 385 testes, OK.
