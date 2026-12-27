# Task 007-05: Ativação, testes transversais e docs

Spec: `specs/spec-007-hd-rendering-and-legibility.md`

## Status

Complete

## Rules
- Seguir `.agent-harness/AGENTS.md` e skills `tdd`, `minimal-code`, `python-style`, `pygame-architecture`, `sandbox-awareness`.
- A lógica continua em 640x360. Não mudar balanceamento nem controles. Sem dependências novas; nada em `assets/`. Sem commit.

## Files
`src/core/engine.py`, `src/core/scene_manager.py`, `src/core/constants.py`, `tests/`, `.agent-harness/skills/pygame-architecture/SKILL.md`, `.agent-harness/skills/repo-awareness/SKILL.md`, `README HARNESS.md`.

## Acceptance
- Motor desenha em 1280x720 via `Canvas`; redimensionar mantém proporção e barras pretas.
- Teste falha se texto exibido (código e `data/*.json`) usar caractere sem glifo e sem forma geométrica.
- Teste de desempenho: média de desenho por quadro de cada fase <= 10 ms sem janela.
- Renderizar cada tela em PNG (fora do repositório), inspecionar e corrigir problemas que impeçam ler ou entender; listar no resumo.
- Docs citam a nova regra de desenho (AC-14). Suíte completa passa.

## Findings carried from earlier tasks
- Também pode editar `src/scenes/**` para AC-13: vários textos usam `align="center"` com y de topo e encostam na borda superior dos painéis (barras de controles, rótulo de rota da fase 3, "COMBO DE ESPADA", "PULO DUPLO", título do chefe).
- O fade do `scene_manager` deve ser `gfx.layer`.
- Fase 7: descrição de item em combate cortada; rótulos de saída ficam sob o jogador no ponto de entrada.
- Fases 5 e 6: títulos de painel, rodapé e faixas tocam ou cruzam a borda superior.
- Também pode editar `src/shared/ui/text_renderer.py`: em frases com símbolos, trechos com acento alto (Ó, Ã) descem 2–3 px porque os trechos são alinhados pelo topo; em 2x há espaçamento irregular entre letras ("T RANCADO", "Sel ecionar", "PAR A").
- Fase 7 (também editável: `src/systems/stage_07_void_cave/stage_07_exploration.py` e testes): inimigos presos em patrulha e no retorno à patrulha (`sala2_larva_1` para em (428,240)); reutilizar o contorno de obstáculos da perseguição. Adicionar teste, incluindo que o contorno não altera a orientação/visão.

## Result
- Motor: `engine.py` usa `Canvas` (`RENDER_SCALE = 2`); fade do `scene_manager.py` via `gfx.layer`.
- AC-13: centralização vertical de textos em painéis (fases 3-6); `text_renderer.py` (linha de base de trechos acentuados, superamostragem 4x em Canvas com largura limitada a 1,04x da medida lógica, cache); fase 7: descrições/mensagens quebradas em linhas em vez de cortadas, rótulos de saída acima da porta.
- Fase 7: patrulha e retorno contornam obstáculos (`_next_waypoint`), sem mudar a orientação.
- Docs: `pygame-architecture`, `repo-awareness`, `README HARNESS.md`.
- Testes: `tests/test_render_integration.py` (novo), `test_render_canvas.py`, `test_stage_07_exploration_and_interactions.py`.

### Verified
- `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python -m unittest discover -s tests`: 266 OK.
- Desenho médio por fase (estado inicial, 100 quadros): 1,4-1,6 ms.
- 139 capturas pelo motor em PNG fora do repositório, todas inspecionadas antes e depois das correções.

### Not Verified
- Aparência em janela real, janela redimensionada e fluidez em jogo (AC-16). Estados das capturas foram forçados.
- Janelas diferentes de 1280x720 continuam usando `transform.scale` (vizinho mais próximo).
- Resíduos legíveis: leve folga em alguns pares da fonte padrão ("PAR A", "T R"); faixa de checkpoint da fase 4 sobrepõe a borda do minimapa; textos da fase 6 sem acentos.

### Correções após QA

- `test_hud_text_does_not_cross_panel_edges` usa `immediate=True`, confere `current_stage_id` e cobre as barras da fase 7 (y 0-44 e 316-360). Textos checados por tela: lobby 2, s01 1, s02 1, s03 20, s04 9, s05 6, s06 8, s07 6, secret 2.
- O teste falhou com posições antigas/erradas em s03 (controles), s04, s05, s06 e s07; fontes restauradas. Restaurar só `route_tag` da s03 (y 23 -> 16) não faz o teste falhar.
- Limite: cobre apenas o estado inicial de cada fase.
- Docstring de `src/core/base_stage.py` atualizado. Suíte: 266 OK.
