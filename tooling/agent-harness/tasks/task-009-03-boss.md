# Task 009-03: Chefe e arena

Spec: `spec-009` | ACs: 10, 12–16 | Status: Complete (QA PASS: qa/qa-task-009-03-boss.md)

## Arquivos
- `src/entities/secret_03_tower/secret_03_boss.py`
- `src/systems/secret_03_tower/` (`secret_03_boss_fight.py`; integração na sessão)
- `tests/test_secret_03_boss.py`

## Escopo
- Na arena a câmera para; chefe gigante original com duas mãos e uma cabeça, cada parte com vida própria.
- Mãos atacam, anunciando antes, e apanham quando ao alcance. Mão vencida para de atacar.
- Cabeça: com qualquer mão viva não recebe dano (o golpe sinaliza que está protegida). Sem mãos, recebe dano só quando abaixada, e abaixa com mais frequência. Vencê-la derrota o chefe.
- Vida zerada recomeça na entrada do chefe, com o chefe restaurado.
- Todo ataque é evitável e nenhuma situação trava a luta (mãos e cabeça sempre voltam ao alcance).
- Teste vence o chefe só com sequências de comandos.

## Evidência
- Novos: `secret_03_boss.py` (partes), `secret_03_boss_fight.py` (regras), `tests/test_secret_03_boss.py`. Alterado: `secret_03_session.py` (`boss`, `victory`, `boss.update` dentro de `step` na arena; recriado no `restart`).
- Comando: `python -m unittest tests.test_secret_03_boss tests.test_secret_03_climb tests.test_secret_03_physics` (venv, SDL dummy): 47 testes, OK.
- Correção QA F1: golpe do chefe que toca o jogador (mesmo invulnerável) retorna na hora, sem repouso, e a espada não alcança a parte até o próximo ataque. Tempos e vida inalterados.
- F1, Red: os 2 testes de `TestDodgingIsRequired` falharam antes da correção; Green depois. Parado atacando (9 posições, golpe lateral e para cima, 10 sementes): nenhuma vitória.
- F1, amostra extra (16 posições x 3 sementes; 6 padrões, incluindo pulos no lugar e virar): 0 vitórias, no máximo 10 de 22 acertos. Bot que desvia: 20/20 vitórias em 22-30 s, sem dano.
- Verified: cabeça protegida com mão viva; mão destruída não ataca; cabeça só recebe dano baixada e sem mãos; dano só no golpe anunciado; bot que só desvia não sofre dano (8 sementes x 3 posições, 60 s cada); reinício restaura o chefe; subida + chefe vencidos só com comandos (sementes 0-4).
- Not Verified: leitura visual, ritmo e dificuldade na janela (depende de 009-04; AC-21 é do usuário). Suíte completa não executada (tarefa intermediária).
- TDD: testes escritos antes do código, mas sem execução da fase Red.
- Auditoria, item 1: "PROTEGIDA" (evento, anel e texto) só com alguma mão viva; sem mãos, golpe alto demais não sinaliza nada. 2 testes novos, Red e depois Green; suíte completa: 387 testes, OK.
