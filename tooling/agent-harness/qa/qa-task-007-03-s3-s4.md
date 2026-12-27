# QA: Task 007-03 (fases 3 e 4)

Spec: `spec-007` | Verdict: **Pass** (AC-03, AC-04, AC-10; sem findings bloqueantes)

## Verified
- `python -m unittest tests.test_stage_03_bomber tests.test_stage_04_castlevania tests.test_render_canvas` (drivers dummy): 63 testes OK.
- AC-03: busca em `src/**/stage_03_bomber` e `stage_04_castlevania` (inclui `systems/`): nenhum `pygame.draw`, `pygame.Surface(`, `font.render`, `pygame.transform` ou conta de escala; `scale_of` só para invalidar caches.
- AC-04: 57 telas renderizadas em `Surface` 1x, `HEAD` contra árvore atual, com texto desativado: pixel a pixel idênticas, exceto a largura da faixa da fase 3 (AC-10). Cobre as trocas de `line` por `rect` nas duas direções.
- `Canvas` escala 2: as 57 telas desenham sem erro; comparação reduzida com 1x e inspeção de amostras: mesma composição, camadas e transparências; só diferenças de borda.
- Caches: fundo de copas e minimapa reconstruídos em 2x e de volta a 1x; minimapa mostra a alcova secreta após `rebuild_minimap()`.
- AC-10: faixa de rota inteira em y 2..22, x 160..480, sem sobrepor painéis, `◄ ►` como geometria. As 14 mensagens de `feedback` da fase 3 medem no máximo 196 px (faixa: 320).
- Mudanças de texto (rótulos do combo, letras e `?` do minimapa): centralizadas e legíveis.

## Findings (não bloqueantes)
- `build_minimap_surface` perdeu a anotação de retorno; `minimap_base` segue anotado como `pygame.Surface`, mas pode ser `Canvas`.
- Adiado para 007-05 (já conhecido): textos `align="center"` do HUD colados no topo dos painéis.

## Not Verified
- Janela real, nitidez e jogabilidade (usuário, AC-16); desempenho (AC-06); suíte completa (há edição em paralelo nas fases 5 a 7).
- `src/shared/fx/effects.py` (tarefa 007-02) fora do escopo.

## Passos do usuário (após 007-05)
- `.\venv\Scripts\python.exe main.py`: conferir a faixa de rota na entrada da fase 3 e o minimapa, chefe e golpes da fase 4.
