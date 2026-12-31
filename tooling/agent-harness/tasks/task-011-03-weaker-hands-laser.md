# Task 011-03: Mãos renascem mais fracas e laser

Spec: `spec-011` | Origem: verificação do usuário (AC-14) | ACs: 07, 09, 10, 12, 13, 15 | Status: Complete (QA PASS: qa/qa-task-011-03-weaker-hands-laser.md)

## Arquivos
- `src/{entities,systems,scenes}/secret_03_tower/`, `tests/test_secret_03_*.py`, `README.md`

## Escopo
- Resistência da mão a cada renascimento: 6, 3, 2, 1 (arredonda para cima), por mão; volta a 6 ao reiniciar.
- Com exatamente uma mão derrotada, a outra também pode usar o laser: mira segue, trava, dispara. Desenho e texto no README.
- A luta não pode ficar mais difícil por causa do laser.

## Evidência

- Alterados: `secret_03_boss.py`, `secret_03_boss_fight.py`, `secret_03_boss_renderer.py`, `secret_03_hud.py`, `tests/test_secret_03_boss.py`, `tests/test_secret_03_scene.py`, `README.md`.
- Decisões: `max_hp = ceil(max_hp / 2)` a cada renascimento (HUD com tantas células quanto a vida máxima); laser com exatamente uma mão viva, um golpe sim outro não; mira 1 s (LASER_AIM 120), travada 0,83 s (LASER_LOCK 100), raio 0,2 s, queda 0,25 s e descanso no chão; acerto recolhe a mão sem abertura; mira e disparo seguram os tiros da cabeça (a mira também espera o ar limpar); renascimento da outra mão antes do fim do raio cancela o laser.

### Verified
- Red: import das constantes novas falhou; com trava de 72 passos, fuga com reação de 60 passos falhou em 98 casos; testes de desenho/HUD falharam antes do código.
- `python -m unittest discover -s tests`: 452 testes, OK.
- Escape só correndo, a partir de qualquer posição (passo de 9 px e as duas paredes), mesmo travando no meio de um pulo, com 0,5 s de reação; no pior ponto a reação máxima é 62 passos (0,52 s).
- Bot de defesa sem dano (inclui uma mão só, com laser); estratégias cegas não vencem; bot vencedor vence por comandos.
- Bot, da entrada na arena à vitória (sementes 0-11): 30-117 s, 0-6 renascimentos, sem dano (antes: 18-182 s).
- Capturas offscreen 1280x720 (mira, travada, raio, descanso) conferidas.

### Not Verified
- Dificuldade, ritmo e legibilidade em movimento na janela (AC-14): `.\venv\Scripts\python.exe main.py`; derrotar uma mão e observar o laser da outra.
- Um laser iniciado enquanto a outra mão já está voltando pode ser cancelado no meio (comportamento aceito).

