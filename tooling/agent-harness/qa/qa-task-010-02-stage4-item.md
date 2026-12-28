# QA: task-010-02 (item de vida máxima na fase 4)

Spec: `spec-010` | ACs: 07–11 | **Veredito: PASS** (1 achado menor, não bloqueante)

## Verified
- Suíte: `$env:PYTHONUTF8='1'; $env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests` -> 413 testes, OK.
- Simulação própria (scratchpad `qa01002\play.py`, `SceneManager` real + teclas; inimigos removidos; herói posicionado no deck do topo da torre):
  - AC-07: a parede bloqueia (parada em x=632) e quebra com golpes de `X`; o item fica no lugar da passagem.
  - AC-08: andando com a seta esquerda o item é coletado (também com pulos no caminho); HP 3 -> 8/8; aviso "VIDA MÁXIMA AUMENTADA PARA 8!".
  - AC-09: `R`, `Shift+R`, morte + `R`, vitória + `R`, `ESC` + reentrada mantêm 8; o item não reaparece e tocar o local não cura (HP 5 segue 5).
  - Parede quebrada sem coletar: após `R` o item segue disponível (parede aberta); após `Shift+R` a parede volta e o item segue disponível; HP 6.
  - Nenhuma flag `secret_*_unlocked` muda na fase 4; `GameState()` novo começa sem o item.
- Sem caminho da fase 4 para fase secreta: busca em `src/`, `tests/`, `README.md` não acha `stage_04_secret_warp` nem `secret_portal`; `secret_01_unlocked` só é ligado em `stage_01_scene.py:151`; o lobby chega da fase 4 sempre no portal dela.
- Máximo de HP: todos os usos na fase 4 (início, renascimento, checkpoint, coração com teto, HUD) usam `player_max_hp`; `GameState.player_max_hp` continua 6.
- HUD: capturas `s4_item.png`, `s4_collected.png`, `s4_hud_wallslide.png` sem sobreposição e sem glifos faltando. Painel vai até x=258; selo do pulo duplo 264–360; combo em x=444. Barra do chefe começa em y=58, abaixo do painel (y=56) (por coordenadas, sem captura).
- `README.md`: a descrição do item confere com o código; acessos das três fases secretas descritos (AC-11).
- AC-10: `tests/test_stage_04_life_item.py` cobre o item; `test_lobby.py` e `test_stage_04_castlevania.py` cobrem a remoção do caminho antigo.

## Achado menor
- `src/scenes/stage_04_castlevania/stage_04_scene.py:109`: o diff removeu o espaço em `self.respawn_pos:tuple[float, float]` (mudança sem relação com a tarefa, fora da PEP 8). Sugestão: restaurar `self.respawn_pos: tuple[float, float]`.

## Not Verified
- AC-12: conferência na janela pelo usuário (subir o campanário, quebrar, coletar, HUD e aviso, `Shift+R`, sair/entrar).
- Subida desde o início da fase até o deck (geometria não alterada pelo diff).
