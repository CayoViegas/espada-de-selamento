# QA: task-007-05 Ativação, testes transversais e docs

**Verdict: FAIL** (uma correção de teste; o comportamento verificado atende aos ACs). Task: `QA → In Progress`.

## Obrigatório
1. `tests/test_render_integration.py`, `test_hud_text_does_not_cross_panel_edges`: só testa o lobby, 9 vezes. `scene_manager.switch_to(stage_id)` sem `immediate=True` apenas inicia o fade, e `current_stage` continua `LobbyStage` em todas as iterações (confirmado em execução).
   - Correção: `switch_to(stage_id, immediate=True)`. Com isso, simulado fora do repositório, o teste passa.
   - Mesmo corrigido, a fase 7 tem 0 textos verificados (usa `gfx.rect`, não `draw_panel`) e só o estado inicial é coberto. Registrar como limite; recomendável um assert de que a cena atual é a pedida.

## Verified (drivers dummy)
| AC | Resultado | Evidência |
|---|---|---|
| 01 | Pass | `Canvas` 1280x720 no motor; loop real `Engine.run` executado |
| 05 | Pass | loop com 960x540, 1920x1017, 800x800, 320x180 e volta a 1280x720: proporção e barras corretas; 0x0 e extremos sem erro |
| 06 | Pass | média por fase com bot 1,1-5,1 ms; com rajadas de partículas 2,0-5,7 ms; combate da fase 7 (1800 quadros) 1,5 ms, p99 2,8, máx 5,2. Apresentação na janela: +1,0 a 7,5 ms |
| 08 | Pass | teste de glifos, com sonda de notdef |
| 11 | Pass | ver abaixo |
| 13 | Pass | 88 capturas pelo motor (inicial e estados forçados): nenhum texto fora da tela ou a menos de 2 px da borda de um `draw_panel`, medido pela tinta física; folhas de contato inspecionadas, sem `▯` nem corte |
| 14 | Pass | `pygame-architecture`, `README HARNESS.md`, `repo-awareness` |
| 15 | Pass | `unittest discover -s tests`: 266 OK |

- Cache de texto: limitado a 512; pico observado 350 entradas; falha de cache até 0,7 ms. Pico isolado de ~21 ms na fase 3 (quadro com muitos textos novos).
- Patrulha (60 s por sala, antigo x novo): só a larva presa da sala 2 mudou (1 → 11 trocas de ponto); os outros 4 patrulheiros seguem trajetória idêntica.
- Perseguição (1000 pares aleatórios por sala, salas 2-5): nenhum caso em que o antigo alcança e o novo não. Cone, alerta e vantagem intactos no diff. Pior passo observado 10,7 ms (amostra com alvos aleatórios, inclusive inalcançáveis).

## Observações (não bloqueiam)
- Janela diferente de 1280x720 usa `transform.scale` (vizinho mais próximo): legível em 960x540 e 800x800 nas capturas; serrilhado esperado. Avaliar no AC-16.
- `draw_text` devolve o retângulo lógico, que pode diferir da tinta física (teto de 4% na largura); testes que usam o retângulo lógico não veem isso. Nenhum estouro nas capturas.
- AC-06 no teste automatizado cobre só o estado inicial.
- `src/core/base_stage.py:34` ainda diz "virtual retro surface (640x360)".

## Not Verified
- AC-16: nitidez, composição, fluidez e jogabilidade na janela real (usuário).
- Estados forçados por atributos; não houve partida completa.

## Re-review (correção do teste e docstring)

**Verdict: PASS.** Substitui o FAIL acima. Task: `QA → Complete`.

| Item | Resultado | Evidência (drivers dummy) |
|---|---|---|
| Teste cobre cada fase | Pass | `immediate=True` + assert de `current_stage_id`; cena correta nas 9. Textos em painel/barra: lobby 2, s01 1, s02 1, s03 20, s04 9, s05 6, s06 8, s07 6, secret_02 2 |
| Teste pode falhar | Pass | cópia em scratchpad: texto encostado na borda, injetado fase a fase, falha nas 9 (só na fase alvo); `route_tag` da s03 em y=12 falha, em y=16 passa (`align="center"` centraliza em y; cabe no painel) |
| Docstring `base_stage.py` | Pass | diff altera só a docstring: coordenadas lógicas 640x360 |
| AC-15 | Pass | `unittest discover -s tests`: 266 OK |

Limites (não bloqueiam): só o estado inicial; textos fora de painéis/barras não são checados por este teste; não há contagem mínima por fase (uma fase que deixe de usar `draw_panel` passaria sem verificar nada). AC-16 segue Not Verified (usuário).
