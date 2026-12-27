# Task 007-02: Lobby, fases 1 e 2, secreta 2

Spec: `specs/spec-007-hd-rendering-and-legibility.md`

## Status

Complete

## Rules
- Seguir `.agent-harness/AGENTS.md` e skills `tdd`, `minimal-code`, `python-style`, `pygame-architecture`, `sandbox-awareness`.
- A lógica continua em 640x360. Não mudar balanceamento nem controles. Sem dependências novas; nada em `assets/`. Sem commit.

## Files
`src/**/lobby/`, `src/**/stage_01_sword/`, `src/**/stage_02_timing/`, `src/**/secret_02_shifter/`, `src/shared/fx/effects.py`, testes correspondentes.

## Acceptance
- Todo desenho passa por `gfx`/`Canvas`/`TextRenderer`: nenhum `pygame.draw.*`, `pygame.Surface(` de desenho ou `font.render` direto nos arquivos do escopo.
- A conta de escala não aparece nos arquivos das fases.
- Testes das fases continuam passando com `pygame.Surface` 640x360, e o desenho também funciona com `Canvas` escala 2.
- Rodar apenas os testes dos módulos do escopo (há tarefas em paralelo).
- AC-09: a caixa de informação do lobby não cobre o portal ativo, o jogador nem os demais portais (há portais em y=260–268).
- AC-12: o texto da chave na secreta 2 fica dentro da caixa, com margem.

## Delta
- Conversão para `gfx` (rect/circle/ellipse/arc/line/polygon/layer): lobby (renderer e pedestal), fase 1 (renderer, inimigos, objetos), fase 2 (renderer, chefe, HUD), secreta 2 (renderer), `shared/fx/effects.py`. Sem superfícies em cache no escopo.
- AC-09: caixa do lobby abaixo da sala (x 40-600, y 320-358), no lugar da barra de controles.
- AC-12: textos da chave e do aviso centrados nas caixas; título da secreta 2 centrado na vertical.
- AC-13: fase 1, painel do topo 300 -> 270 px (cobria a porta norte); fase 2, texto de controles centrado na caixa e aviso de combate movido para y=90 (cobria o aviso de esquiva).
- `gfx._point` não foi alterado.
- Testes novos em `test_lobby`, `test_stage_01_sword`, `test_stage_02_timing`, `test_secret_02_shifter`.

## Verified
- `.\venv\Scripts\python.exe -m unittest tests.test_lobby tests.test_stage_01_sword tests.test_stage_02_timing tests.test_secret_02_shifter tests.test_render_canvas` (drivers dummy): 88 testes OK (vermelho antes das correções).
- Capturas em `Canvas` escala 2 (fora do repositório): lobby, fase 1, fase 2, secreta 2 sem frestas nem `▯`.

## Not Verified
- Suíte completa (tarefas em paralelo), aparência na janela, desempenho.

## Observação (fora do escopo)
- `TextRenderer`: em texto composto com símbolos, um trecho com parênteses pode ficar ~3 px físicos fora da linha de base (visto em "★ SEGUNDO SELO CÓSMICO ★ (PRESSIONE...").
