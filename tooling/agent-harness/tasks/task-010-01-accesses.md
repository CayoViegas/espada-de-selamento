# Task 010-01: Acessos das fases secretas

Spec: `spec-010` | ACs: 01–06, 10, 11 | Status: Complete (QA PASS: qa/qa-task-010-01-accesses.md)

## Arquivos
- `src/states/game_state.py`, `src/scenes/lobby/lobby_stage.py`, `src/entities/lobby/lobby_pedestal.py`
- Fase 1: `src/scenes/stage_01_sword/`, `src/systems/stage_01_sword/`, `src/entities/stage_01_sword/`
- Fase 3: `src/scenes/stage_03_bomber/`, `src/systems/stage_03_bomber/`
- Testes afetados, `tests/test_secret_access.py` (novo), `README.md`

## Escopo
- Secret 1, 2 e 3 trancadas numa nova partida (`[Trancado]`), pelo mesmo mecanismo de flag `<id>_unlocked`.
- Fase 1: poço junto à parede sul da sala 1, acionado com `E` ou `Enter` ao lado dele (não ao passar); leva ao lobby ao lado do portal da Secret 1 e libera. Visível, sem atrapalhar o combate.
- Fase 3: árvores da passagem mais escuras que as demais; bomba abre; a passagem leva ao lado do portal da Secret 2 e libera. Não libera a Secret 3.
- Fase 6 inalterada.

## Evidência
- Código: flag `secret_02_unlocked` (saiu de `unlocked_stages`); `SecretWell` na sala 1 (não sólido; só `E`/`Enter`, pois `INTERACT` inclui `Espaço`, que é golpe); warps `stage_01_secret_warp` e `stage_03_secret_warp` (este agora para a Secret 2; `secret_03_discovered` removida); paleta escura das árvores; `README.md`.
- Testes: `tests/test_secret_access.py` (novo); ajustados `test_lobby.py`, `test_core_engine.py`, `test_stage_03_bomber.py`.
- **Verified:** Red antes da implementação (`unittest tests.test_secret_access`: 6 falhas, 16 erros); depois, suíte completa `unittest discover -s tests`: 402 testes, OK. Capturas offscreen do poço (sala 1) e das árvores (`hard_1`, fechada e aberta) conferidas.
- **Not Verified:** jogo na janela (AC-12): descoberta e aparência do poço, contraste das árvores.
- Observações: o `README.md` ainda cita a parede rachada como segundo acesso da Secret 1 (a 010-02 remove); o painel direito do HUD da fase 3 cobre parte da linha externa de árvores (já era assim).
