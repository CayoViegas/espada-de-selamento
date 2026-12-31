# Task 011-02: Visual e README do chefe

Spec: `spec-011` | ACs: 02–04, 06, 13 | Status: Complete (QA PASS: qa/qa-task-011-02-boss-visuals.md)

## Arquivos
- `src/scenes/secret_03_tower/`, `README.md`, testes de cena

## Escopo
- Desenhar os dois tipos de tiro, o aviso de disparo e o aviso de renascimento; textos em português; descrever a luta no `README.md`.

## Evidência

Alterados: `secret_03_boss_renderer.py`, `secret_03_hud.py`, `secret_03_renderer.py`, `secret_03_scene.py`, `README.md`, `tests/test_secret_03_scene.py`. Regras intocadas.

- Tiros: reto = dardo laranja com rastro; teleguiado = orbe magenta (pontos em órbita só enquanto persegue); corpo sobre o rect 12x12.
- Aviso: brilho na boca; reto = linha pontilhada, teleguiado = arcos e mira no jogador; em espera, só uma brasa.
- Mãos: entulho baixo e apagado; renascendo = contorno violeta que enche, "VOLTANDO!", barra do HUD em violeta; faixa ao voltar.
- "PROTEGIDA!" agora não sobe acima de y=200 (antes colidia com a faixa com a cabeça no alto).
- Fim de tiro: partículas (inclusive parede, chão e tempo esgotado).

Verified:
- Red (5 testes novos falhando) e depois `-m unittest tests.test_secret_03_scene`: 22 testes, OK.
- `-m unittest discover -s tests` (headless): 438 testes, OK.
- Capturas offscreen 1280x720 dos estados (tiros, dois avisos, mão destruída, renascendo, voltou, varredura com carga em espera, impacto) inspecionadas: sem sobreposição de textos nem ▯.

Not Verified:
- Janela real: animação, leitura em movimento, tremor e dificuldade (AC-14, usuário).
