# Task 007-01: Camada de escala e texto

Spec: `specs/spec-007-hd-rendering-and-legibility.md`

## Status

Complete

## Rules
- Seguir `.agent-harness/AGENTS.md` e skills `tdd`, `minimal-code`, `python-style`, `pygame-architecture`, `sandbox-awareness`.
- A lógica continua em 640x360. Não mudar balanceamento nem controles. Sem dependências novas; nada em `assets/`. Sem commit.

## Files
`src/shared/render/` (novo), `src/shared/ui/text_renderer.py`, `tests/test_render_canvas.py` (novo).

## Acceptance
- `Canvas` cobre tudo que as fases usam hoje: `blit`, `fill`, `set_at`, `set_clip`, `get_size/width/height/rect` (lógicos), e camadas auxiliares com alpha (`gfx.layer`) desenhadas e compostas em resolução física, sem reamostragem.
- `gfx.*` tem a assinatura de `pygame.draw.*` e rasteriza na resolução física (coordenadas, raios e espessuras escalados; `width=0` continua preenchido).
- Texto é renderizado no tamanho físico; medidas retornadas continuam lógicas.
- `↑ → ↓ ▲ ▶ ► ▼ ◄ ◆ ★` são desenhados com geometria dentro do texto.
- Com `pygame.Surface` comum, o resultado é idêntico ao atual.
- Documentar a API no docstring do módulo (as próximas tarefas dependem dela).

## Delta
- Novos: `src/shared/render/{__init__,canvas,gfx}.py`, `tests/test_render_canvas.py` (17 testes).
- Alterado: `src/shared/ui/text_renderer.py` (`measure`, `SYMBOL_SHAPES`, texto físico no `Canvas`).
- API no docstring de `gfx.py`/`canvas.py`. Conversão: `pygame.draw.X` -> `gfx.X`; `pygame.Surface(size, flags)` -> `gfx.layer(destino, size, flags)`; `blit/fill/set_at/set_clip` inalterados.
- Para 02–04: camadas pré-renderizadas (`canopy_surface`, `minimap_base`, arte de `stage_07_media`) precisam receber o destino (`target=None`) e ser refeitas quando `gfx.scale_of` mudar.
- `←` também não existe na fonte; incluído nos símbolos.
- Fonte física escolhida para manter a largura em ~`escala x lógica` (desvio de até ~5%); o `Rect` retornado é o lógico.

## Verification
- Red: `ModuleNotFoundError: src.shared.render`.
- Verified: `python -m unittest discover -s tests` (drivers dummy) passa; imagem de amostra 2x inspecionada (símbolos, arco espesso, contornos).
- Not Verified: telas das fases com `Canvas` (007-02 a 007-05); visual na janela (usuário).
