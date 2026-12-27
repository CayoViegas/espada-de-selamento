# Audit: spec-007 (renderização em 1280x720 e legibilidade)

**Verdict: PASS** (AC-01 a AC-15). Manter `QA` até AC-16 (usuário) e a decisão sobre F1. Não marcar `Complete` antes disso.

## Evidence (drivers dummy)
- `python -m unittest discover -s tests`: 266 OK.
- Comparação própria `HEAD` x árvore atual em `Surface` 1x, texto desligado, 9 telas (90 updates): 6 idênticas; diferenças só no lobby (AC-09), fase 1 (painel, AC-13) e fase 3 (faixa, AC-10).
- 9 telas pelo motor em 1280x720, inspecionadas (fora do repositório): sem `▯`. Desenho médio em 300 quadros: 0,8 a 4,5 ms.
- Buscas em `src/`: `pygame.draw`/`pygame.Surface` de desenho só em `shared/render` e `text_renderer.py`.
- Testes existentes: nenhuma linha removida (só acréscimos).

| AC | Resultado | Base |
|---|---|---|
| 01 | Pass | `Engine` usa `Canvas` 2x; `gfx`/`TextRenderer` rasterizam na resolução física |
| 02 | Pass | diff de lógica restrito a `stage_07_exploration.py` (AC-11 e F1) |
| 03 | Pass | conta de escala só em `shared/render` e `text_renderer.py` |
| 04 | Pass | comparação 1x acima; QA 007-02/03/04 |
| 05 | Pass | `test_resized_window_keeps_aspect_ratio_with_black_bars`; QA 007-05 |
| 06 | Pass | medição acima; o teste automatizado cobre só o estado inicial |
| 07 | Pass | `SYMBOL_SHAPES`; teste de glifos; capturas |
| 08 | Pass | `test_every_displayed_character_has_a_glyph_or_a_shape` (literais de `src/` e `data/*.json`) |
| 09 | Pass | caixa em y 320-358, abaixo da sala (y 45-315); teste em `test_lobby` |
| 10 | Pass | captura e teste da fase 3 |
| 11 | Pass | testes de contorno; diff não altera visão nem vantagem; estresse no QA 007-04/05 |
| 12 | Pass | teste em `test_secret_02_shifter`; captura |
| 13 | Pass, registro pendente | correções abaixo; `completion-007` ainda não existe |
| 14 | Pass | `pygame-architecture`, `README HARNESS.md`, `repo-awareness`; nenhuma instrução antiga restante |
| 15 | Pass | 266 OK |
| 16 | Not Verified | usuário |

## Lifecycle e independência
- Aprovação explícita e início registrados na spec; status atual `QA`.
- Plano, 5 tarefas `Complete`, 5 QAs separados; QA 007-05 registra FAIL, correção e re-review PASS.
- Sem autoaprovação aparente nos artefatos (a identidade dos agentes não é verificável por eles). Esta auditoria não editou implementação.
- Sem commit de agente, sem dependências novas, `assets/` intocado.

## Findings
- **F1 (médio, escopo): correção de patrulha/retorno presos (task 007-05) está fora da spec.** AC-11 cita só "inimigo em perseguição"; não é problema de leitura (AC-13); o Outcome pede jogabilidade igual e Non Goals veda mudar fases. A tarefa a incluiu sem revisão da spec. Efeito pequeno (QA 007-05: só `sala2_larva_1` muda de trajetória) e pode ser o próprio "parado na sala 2" visto no teste em tela (QA 007-04). Ação: o usuário aceita explicitamente (e registrar no AC-11/completion) ou a mudança é revertida.
- **F2 (baixo):** perto de um portal, a caixa do lobby substitui a barra de controles; a dica "ESC: Menu" some.
- **F3 (baixo, futuro):** `stage_07_media.py` reduz imagens de disco ao tamanho lógico e o `Canvas` as amplia 2x. Arte em 1280x720 perderia resolução nesses slots; rever quando chegar o primeiro asset.
- **F4 (baixo, residual):** textos da fase 6 sem acentos; leve folga entre letras ("PAR A"); faixa de checkpoint da fase 4 toca o minimapa; janelas diferentes de 1280x720 usam vizinho mais próximo; `line`/`polygon` podem deixar emenda de 1 px (QA 007-01, 1-3).
- **F5 (baixo, testes):** o teste de texto em painéis cobre só o estado inicial, sem contagem mínima por fase.
- **F6 (baixo, registro):** a spec não registra a data de `In Progress → QA`.

## Lista AC-13 para o completion record
1. Lobby: caixa de informação movida para baixo da sala (também AC-09).
2. Fase 1: painel do topo de 300 para 270 px (cobria a porta norte).
3. Fase 2: controles centrados na caixa; aviso de combate em y=90 (cobria o aviso de esquiva).
4. Secreta 2: título centrado na vertical (chave e aviso: AC-12).
5. Fase 3: letras do minimapa centradas, sem sombra sob tinta preta.
6. Fase 4: números do combo centrados, sem sombra sob tinta preta.
7. Fases 3 a 6: textos centrados na vertical em painéis, faixas e rodapés.
8. Geral: linha de base de trechos acentuados em textos com símbolos; texto com superamostragem para espaçamento mais regular.
9. Fase 7: descrições de item e mensagens (combate, mochila, barra) quebradas em linhas em vez de cortadas.
10. Fase 7: rótulos de saída acima da porta (ficavam sob o jogador).
11. Se aceito (F1): patrulha e retorno da fase 7 contornam obstáculos.

## Pendências do usuário
- AC-16: `.\venv\Scripts\python.exe main.py`, conferir cada fase (nitidez, composição, fluidez, jogabilidade), também com a janela redimensionada.
- Decidir F1.
