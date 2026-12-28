# Task 009-02: Subida

Spec: `spec-009` | ACs: 07–11, 22 | Status: Complete (QA PASS: qa/qa-task-009-02-climb.md)

## Arquivos
- `src/entities/secret_03_tower/` (`secret_03_layout.py`, `secret_03_enemies.py`)
- `src/systems/secret_03_tower/` (`secret_03_session.py`; ajustes em física se preciso)
- `tests/test_secret_03_climb.py`

## Escopo
- Layout em dados, cerca de 6 alturas de tela (~2160 px lógicos), sem salto às cegas.
- Câmera só sobe. Cair abaixo da tela: -1 vida e volta a uma plataforma segura.
- Três ameaças: inimigo parado, inimigo voador (ambos morrem com a espada) e destroços que caem (anunciados, evitáveis).
- 6 de vida, invulnerabilidade curta; vida zerada volta ao último ponto de controle (início ou entrada do chefe).
- Coração: ~5% por inimigo derrotado (não por destroço), +1 vida até 6; semente injetável.
- A sessão expõe o ponto em que a arena começa; o chefe é da 009-03.
- Teste completa a subida só com sequências de comandos (sem teleporte nem invencibilidade).

## Evidência
- Arquivos novos: `secret_03_layout.py`, `secret_03_enemies.py`, `secret_03_session.py`, `tests/test_secret_03_climb.py`. Física de 009-01 sem alteração.
- `python -m unittest tests.test_secret_03_climb tests.test_secret_03_physics` (SDL dummy): 35 testes OK.
- Suíte completa: 358 testes, 1 falha conhecida (`test_project_structure_and_imports`, até a 009-04).
- Verificado: subida completa só por comandos em 5 sementes, sem reinício; cerca de 33 s de jogo simulado.
- Correções do QA: coração não é coletado com vida 0 (teste de regressão, vermelho antes da correção); o bot do teste vira só por `Commands`. Alvos acima: 36 testes OK.
- Não verificado: aparência, ritmo e dificuldade na janela (AC-21; depende da cena de 009-04).
