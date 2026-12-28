# Task 010-02: Item de vida máxima na fase 4

Spec: `spec-010` | ACs: 07–09, 10, 11 | Status: Complete (QA PASS: qa/qa-task-010-02-stage4-item.md)

## Arquivos
- Fase 4: `src/scenes/stage_04_castlevania/`, `src/systems/stage_04_castlevania/`, `src/entities/stage_04_castlevania/`
- `src/states/game_state.py` (flag do item), `src/scenes/lobby/lobby_stage.py` (remover a chegada pela fase 4)
- Testes afetados, `tests/test_stage_04_life_item.py` (novo), `README.md`

## Escopo
- A parede rachada quebra como hoje e revela um item no lugar da passagem; a fase 4 não libera nem leva a fase secreta.
- Coletar: vida máxima 6 → 8 só na fase 4, vida cheia, aviso em português, HUD atualizado.
- O bônus vale nas próximas entradas e reinícios até fechar o jogo; o item não reaparece.

## Evidência
- Fase 4: portal da alcova trocado pelo item (`life_item_rect`, `draw_life_item`, `update_secret_wall_and_item`); `player_max_hp` = 6 + 2 quando coletado; HUD alarga o painel e desloca estado e selo do pulo duplo.
- `game_state.py`: flag `stage_04_life_item_collected`; lobby sem a chegada secreta pela fase 4; README atualizado.
- Testes: `tests/test_stage_04_life_item.py` (11, vermelhos antes: 10 erros e 1 falha); ajustados `test_stage_04_castlevania.py` e `test_lobby.py`.
- **Verified:** `python -m unittest tests.test_stage_04_life_item tests.test_stage_04_castlevania tests.test_lobby` (54 OK); `python -m unittest discover -s tests` (413 OK); capturas offscreen do item na alcova, da coleta e do HUD com 8 pontos (com pulo duplo e `WALL-SLIDE`), sem sobreposição.
- **Not Verified:** verificação na janela (AC-12): quebrar a parede no topo do campanário, coletar, conferir HUD e aviso; `Shift+R` e sair/entrar, o item não reaparece e a vida segue 8.
