# Task 008-02: Telas, mecânicas e soluções

Spec: `specs/spec-008-secret-01-sewers-platformer.md` (AC-10, AC-12–15) | Depende de: 008-01

## Status

Complete

## Rules
- Seguir `.agent-harness/AGENTS.md` e as skills `tdd`, `minimal-code`, `outcome-driven`, `sandbox-awareness`, `python-style`, `pygame-architecture`, `dependency-minimization`, `human-verification-loop`.
- Coordenadas lógicas 640x360. Sem dependências novas; nada em `assets/`. Sem commit.
- Usar a física de `src/systems/secret_01_sewers/secret_01_physics.py` sem mudar seu comportamento; se uma correção for indispensável, reportar antes de fazer mais do que o mínimo.

## Files
`src/entities/secret_01_sewers/`, `src/systems/secret_01_sewers/` (dados das telas em módulo próprio; regras em outro), `tests/test_secret_01_rooms.py`.

## Acceptance
- 10 telas de 32x18 tiles (20 px), como dados legíveis e fáceis de editar, com um ponto de início e uma saída; bordas e abismos definidos pela tela.
- Mecânicas: espinhos, água tóxica, cristal que recarrega o dash (volta a aparecer), plataforma que desmorona (restaurada na morte), esgoto que sobe.
- AC-10: perigo ou queda reinicia a mesma tela em menos de 1 s, restaurada (inclusive a fuga); contador de mortes; reinício manual da tela não conta.
- AC-12: a saída leva à próxima tela, que vira o ponto de reinício; a da tela 10 marca a fase como concluída.
- AC-13: 1–3 pulo, parede, dash, espinhos e água; 4–6 cristais; 7–9 plataformas que desmoronam combinadas; 10 fuga.
- AC-14: cada mecânica nova aparece primeiro onde errar é improvável ou barato.
- AC-15: para cada tela, um teste conclui com uma sequência de comandos, pela mesma API de simulação que a cena usará.
- A dificuldade deve exigir as mecânicas: nenhuma tela se resolve ignorando o que ela ensina (ex.: tela de cristal não se conclui sem cristal). Testar isso onde for viável.
- Saídas e perigos legíveis; nada exige salto às cegas.
- Documentar a API (estado da sessão, passo, eventos como morte/troca de tela/conclusão, o que desenhar) para a tarefa 008-03.

## Delta
- `src/entities/secret_01_sewers/secret_01_rooms.py` (novo): `ROOMS`, `Room`, `TILE/COLS/ROWS`; 10 telas em texto (legenda no docstring).
- `src/systems/secret_01_sewers/secret_01_session.py` (novo): `Session`, `Crystal`, `Crumble`; tempos e hitboxes dos perigos no topo. Física sem mudanças.
- `tests/test_secret_01_rooms.py` (novo): dados, soluções das 10 telas (também com gatilhos +/-4 px), cristal obrigatório em 4–6 e 8–10, mortes, mecânicas.
- API para a 008-03 (detalhe no docstring da sessão): `Session()`; `step(Commands) -> list[str]` uma vez por `DT`; eventos `dash`, `land`, `crystal`, `crumbled`, `died`, `respawned`, `room`, `completed`; `restart_room()` (R).
- Desenho: `room.name`, `room_index`, `walls`, `spikes` (rect, "^v<>"), `water`, `exits`, `crystals` (`rect`, `active`), `crumbles` (`rect`, `gone`, `shaking`), `sewage_y` (ou None), `player`, `dead`, `deaths`, `completed`.
- A cena deve passar `*_pressed` só ao primeiro passo após a tecla descer. Um dash apertado durante outro dash é ignorado (sem buffer).
- QA F1: nome da tela 7 corrigido para "Chão que cede" (estava com dupla codificação); novo teste rejeita nomes mal codificados ou sem glifo.

## Verification
- Verified: `-m unittest tests.test_secret_01_rooms` (15 OK); suíte completa: 306 testes, 1 falha esperada até a 008-03 (`test_stage_specific_modules_carry_subpackage_and_filename_prefix`).
- Verified (busca automática fora da suíte, heurística, 15 mil nós): nenhuma solução sem cristal (4–6, 8–10) nem sem plataformas (7, 9); 3 e 4 sem dash esgotam o espaço sem solução. Nas demais é evidência, não prova. A busca de 8 sem plataformas também não achou solução.
- Not Verified: dificuldade, justiça e leitura das telas na janela (AC-14, AC-21; usuário, depende da 008-03).
