# Task 008-03: Cena, visual e integração

Spec: `specs/spec-008-secret-01-sewers-platformer.md` (AC-01–04, AC-11, AC-16–20) | Depende de: 008-02

## Status

Complete

## Delta
- Novos: `src/scenes/secret_01_sewers/` (`secret_01_scene.py`, `secret_01_renderer.py`, `secret_01_hud.py`), `tests/test_secret_01_scene.py`.
- Cena: arestas de tecla via `handle_event` (retidas até um passo consumi-las), teclas seguradas lidas de `input_manager.current_keys`; `InputManager` sem mudança. Tela final aceita `Enter`/`E`/`Z`/`Espaço` após 0,8 s.
- Integração: `engine.py` registra `secret_01`; `TOTAL_SEALS` 9 e flag `secret_01_cleared`; portal abre com `secret_01_unlocked` (verde; trancado mostra `[Trancado]`, via `Pedestal.locked_text`); retorno ao lobby ao lado do portal.
- Docs: `README.md`, `repo-awareness`.
- Testes ajustados de 8 para 9 selos/estágios: `test_core_engine`, `test_lobby`, `test_secret_02_shifter`, `test_render_integration`, `test_project_structure_and_imports`.
- Física, regras e telas sem mudança.

## Verification
- Red: `test_secret_01_scene` falhou por pacote inexistente antes da implementação.
- **Verified:** suíte completa headless, 323 testes OK em 3 execuções seguidas. Uma execução anterior falhou só em `test_average_draw_time_per_stage_is_within_10_ms` (`stage_06`, 15 ms; fase não tocada, medição sensível a carga).
- **Verified:** desenho médio sem janela, máximo 6,8 ms (tela 10 com esgoto); primeiro quadro de uma tela até 26 ms (monta o cache do cenário).
- **Verified:** capturas conferidas (telas 1, 6, 10, dash, morte, esgoto, tela final, lobby trancado/aberto) em `C:\Users\cayov\AppData\Local\Temp\claude\s\594826129434\scratchpad\shots-008`.
- **Not Verified:** janela real (`.\venv\Scripts\python.exe main.py`): sensação dos controles, animações, ritmo (AC-21). Passos: usar a parede rachada da fase 4, entrar no portal Secret 1, testar `Z`/`X`/`R`/`ESC` e concluir as 10 telas.

## Rules
- Seguir `.agent-harness/AGENTS.md` e as skills `tdd`, `minimal-code`, `outcome-driven`, `sandbox-awareness`, `python-style`, `pygame-architecture`, `dependency-minimization`, `human-verification-loop`.
- Coordenadas lógicas 640x360. Sem dependências novas; nada em `assets/`. Sem commit.
- Não mudar a física nem as regras/telas (008-01/02); se indispensável, reportar.

## Files
`src/scenes/secret_01_sewers/` (cena, renderer, hud), `src/core/engine.py`, `src/states/game_state.py`, lobby (`lobby_pedestal.py`, `lobby_stage.py`, renderer se preciso), `README.md`, testes novos/ajustados.

## Acceptance
- AC-01: portal trancado até `secret_01_unlocked` (marcado pela parede rachada da fase 4); depois abre. Trancado, não entra. Sem outro acesso.
- AC-02: `ESC` volta ao lobby; reentrar começa na tela 1 com contador zerado.
- AC-03: selo `secret_01` uma vez; `TOTAL_SEALS` 9; lobby mostra `/9` e marca de concluído; testes que fixam 8 atualizados sem afrouxar.
- AC-04: WASD/setas movem; `Z`/`Espaço` pulam; `X`/`Shift` (os dois) dão dash; `W`/`↑` só miram. Sem mudar o `InputManager` das outras fases.
- Passo fixo com acumulador; toque de tecla entre passos ou dentro do mesmo frame não se perde nem se repete.
- AC-11 `R` reinicia a tela.
- AC-16: escuro com luz em volta do jogador; perigos, plataformas, cristais, saídas e esgoto visíveis fora da luz.
- AC-17: aparência mostra se há dash; resposta visual em dash, pouso e morte.
- AC-18: tela final com total de mortes, até confirmar; então lobby.
- AC-19: textos em português, sem `▯`, desenhados em 1280x720 (usar `gfx`/`Canvas`); HUD não cobre o que é preciso ver; dica de controles na tela.
- AC-20: suíte completa passa; `README.md` descreve a fase, o acesso e os controles. Atualizar também `repo-awareness` se listar fases.
- Desenho médio <= 10 ms por quadro sem janela (padrão da spec-007).
- Entregar capturas PNG de telas representativas num diretório fora do repositório e conferi-las visualmente.
