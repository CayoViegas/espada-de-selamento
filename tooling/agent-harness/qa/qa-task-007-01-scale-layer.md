# QA: Task 007-01 (camada de escala e texto)

Spec: `spec-007` | Verdict: **Pass** (findings não bloqueantes)

## Verified
- `python -m unittest discover -s tests` (drivers dummy): 228 testes OK; `tests.test_render_canvas`: 17 OK.
- `Canvas`/`gfx`/`layer`, passthrough em `Surface` comum, símbolos como geometria, API em docstring: Pass.
- Alpha (`set_alpha`, SRCALPHA, ambos, `BLEND_RGBA_ADD`), colorkey, blit com `area` fora da fonte, rects vazios/negativos/fora da tela: coerentes com pygame.
- Sem emendas em `rect` com coordenadas float/negativas adjacentes; sem furos em `arc` (larguras 2, 4, 6).
- `Rect` de texto igual entre `Canvas` e `Surface` para as strings literais e tamanhos usados em `src/` (string vazia: altura difere 1 px).
- Nenhum caractere não ASCII das strings de `src/` sem glifo ou símbolo.
- Simulação (sem alterar arquivos) de todo o desenho de `src/` convertido para `Canvas`: as 9 fases desenham sem erro, estado inicial após 90 updates, 1,0 a 5,4 ms por quadro (orçamento 10 ms).

## Findings (para 007-02 a 007-05)
1. `line` e `polygon` preenchido perdem 1 px físico na ponta final (coordenada inclusiva). Tiles adjacentes em `x..x+w-1` deixam emenda de 1 px (medido em x=19, 39, 59). Preferir `gfx.rect` para tiles/barras; conferir capturas.
2. `line` de largura par (2, 4) fica deslocada 1 px físico para cima/esquerda.
3. Coordenadas fracionárias: `rect`/`blit` arredondam, `polygon`/`line` truncam (x=10,4: 31 contra 30), possível fresta de 1 px entre formas com câmera float. Sugestão: arredondar em `gfx._point`.
4. `circle` com raio 0,5 desenha 2x2 px onde o pygame em 1x não desenha nada.
5. Delta da tarefa diz desvio de largura do texto "até ~5%": medido até +9% em textos longos (tamanho 10) e -17%/+25% em textos curtíssimos (1 px). O teste cobre uma só string.
6. Símbolos vizinhos quase se tocam (`←→`, `◆★`); legíveis.
7. `Canvas` não tem `set_colorkey`, `subsurface`, `blits` e não entra em `pygame.transform.*`; nenhum uso atual em camadas.
8. 007-05: o fade de `scene_manager` (Surface 640x360) é reampliado a cada quadro (~2 ms); converter para `gfx.layer`.

## Not Verified
- Telas convertidas de fato, overlays/estados avançados e desempenho final (007-02 a 007-05).
- Aparência na janela (usuário).
