# Task 009-01: Jogador, espada e plataformas

Spec: `spec-009` | ACs: 04–06 | Status: Complete (QA PASS: qa/qa-task-009-01-player.md)

## Arquivos
- `src/entities/secret_03_tower/` (`__init__.py`, `secret_03_player.py`)
- `src/systems/secret_03_tower/` (`__init__.py`, `secret_03_physics.py`)
- `tests/test_secret_03_physics.py`

## Escopo
- Passo fixo: andar, pular, plataformas de mão única (atravessa por baixo, sustenta por cima), `↓` + pulo desce. O chão sólido da base não é atravessável.
- Espada: áreas de acerto para os lados, para cima e, só no ar, para baixo; um acerto por alvo por golpe. Sem projéteis.
- Comandos entram como estado abstrato (esquerda, direita, cima, baixo, pulo, golpe), sem ler teclado.

## Evidência
- Arquivos: `src/entities/secret_03_tower/{__init__,secret_03_player}.py`, `src/systems/secret_03_tower/{__init__,secret_03_physics}.py`, `tests/test_secret_03_physics.py`.
- Red: testes falharam na importação antes do código. Green (SDL dummy):
  - `.\venv\Scripts\python.exe -m unittest tests.test_secret_03_physics`: 18/18 OK.
  - `.\venv\Scripts\python.exe -m unittest tests.test_project_structure_and_imports`: 6/7; falha `test_stage_specific_modules_carry_subpackage_and_filename_prefix` ("Unknown stage subpackage secret_03_tower"). Importações, ciclos e isolamento entre fases passam.
- Pendência (009-04): registrar `secret_03_tower` em `STAGE_OWNERSHIP_PREFIXES` (o teste também exige o pacote `scenes/secret_03_tower`). Arquivo fora do escopo desta tarefa.
- Not Verified: sensação dos controles e hitboxes na janela (usuário, AC-21).
