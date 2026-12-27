# Task 008-01: Jogador e física

Spec: `specs/spec-008-secret-01-sewers-platformer.md` (AC-05–09) | Plan: `plans/plan-008-secret-01-sewers-platformer.md`

## Status

Complete

## Rules
- Seguir `.agent-harness/AGENTS.md` e as skills `tdd`, `minimal-code`, `outcome-driven`, `sandbox-awareness`, `python-style`, `pygame-architecture`, `dependency-minimization`, `human-verification-loop`.
- Coordenadas lógicas 640x360. Sem dependências novas; nada em `assets/`. Sem commit.

## Files
`src/entities/secret_01_sewers/`, `src/systems/secret_01_sewers/` (`__init__.py`, `secret_01_physics.py`), `tests/test_secret_01_physics.py`.

## Acceptance
- Estado do jogador separado dos comandos de um passo (mover x/y, pulo pressionado, pulo segurado, dash pressionado); passo fixo de 1/120 s contra uma lista de sólidos; sem acesso a teclado, relógio ou aleatoriedade.
- AC-05 pulo variável; AC-06 deslizar e pular da parede (para longe dela); AC-07 dash em 8 direções (sem direção: para onde olha), um por vez no ar, recarrega no chão; AC-08 coyote e buffer >= 0,08 s; AC-09 correção de quina até 4 px.
- Sem atravessar sólidos em velocidade de dash.
- Constantes de física em um único lugar, fáceis de ajustar.
- Documentar a API e os alcances (altura/distância de pulo, pulo + dash) para quem vai desenhar as telas.

## Delta
- `src/entities/secret_01_sewers/` (novo): `Commands`, `Player`, `command_steps`.
- `src/systems/secret_01_sewers/` (novo): `step(player, commands, solids)`, `DT`, constantes e alcances no topo de `secret_01_physics.py`.
- `tests/test_secret_01_physics.py` (novo).
- Fora da lista de arquivos: `tests/test_project_structure_and_imports.py` ganhou o prefixo `secret_01_sewers` (sem ele a suíte falha com o pacote novo).
- Notas para 008-02: bordas da tela não são sólidas; cristal = `player.can_dash = True`; `player.hitbox` é `FRect`; pulo durante o dash cancela o dash quando há chão/coyote (ver docstring).

- QA F1 (AC-08) corrigido: pulo com chão/coyote cancela o dash (`vx` volta à velocidade de corrida; recarrega o dash só no chão). Testes dos três casos; teste do AC-05 usa toque real; docstring com coyote, pulo + dash diagonal e parede + dash.

## Verification
- Verified: `-m unittest tests.test_secret_01_physics` (25 OK); suíte completa: 291 testes, 1 falha esperada até a 008-03.
- Falha: `test_stage_specific_modules_carry_subpackage_and_filename_prefix` exige `src/scenes/secret_01_sewers/`, que é escopo da 008-03 (um pacote vazio também falharia).
- Not Verified: sensação de controle na janela (AC-21, usuário; depende de 008-03).
