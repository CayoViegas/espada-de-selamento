# Plan: spec-007 (Standard/Full)

## Design
- `src/shared/render/`: `Canvas` (envolve uma superfície física `640*s x 360*s` e expõe API em coordenadas lógicas) e módulo `gfx` com a mesma assinatura de `pygame.draw.*` mais `gfx.layer(...)` e texto.
- `gfx` e `TextRenderer` aceitam `Canvas` ou `pygame.Surface` comum (repasse sem escala). Assim cada fase é convertida sem quebrar as demais.
- Símbolos ausentes na fonte são desenhados como geometria dentro da renderização de texto, sem editar cada frase.
- O motor só passa a usar o `Canvas` 2x na última tarefa.

## Tasks
| Task | Escopo | ACs | Depende |
|---|---|---|---|
| 007-01 | Camada de escala e texto | 01–04, 07 | — |
| 007-02 | Lobby, fase 1, fase 2, secreta 2, FX | 03, 04, 09, 12 | 01 |
| 007-03 | Fases 3 e 4 | 03, 04, 10 | 01 |
| 007-04 | Fases 5, 6 e 7 | 03, 04, 11 | 01 |
| 007-05 | Ativar no motor, testes de glifo e desempenho, docs | 01, 05, 06, 08, 13–15 | 02–04 |

02, 03 e 04 rodam em paralelo (arquivos disjuntos). Cada tarefa tem QA independente; auditoria final ao fim.
