# Completion Report: spec-010 — Novos acessos das fases secretas

- **Spec:** `tooling/agent-harness/specs/spec-010-secret-stage-access.md`
- **Completed:** 2026-12-28
- **Execution:** Full.

## Delivered
- Secret 1 pelo poço na primeira sala da fase 1; Secret 2 pelas árvores escuras da fase 3; Secret 3 pelas portas da fase 6, como antes. Os três portais começam trancados.
- Item na parede rachada da fase 4: vida máxima de 6 para 8, só nessa fase, até o jogo ser fechado.
- Correção do teleporte com câmera travada na fase 4, em `src/entities/stage_04_castlevania/stage_04_player.py`.
- Testes `tests/test_secret_access.py`, `tests/test_stage_04_life_item.py` e `TestStage04NoCollisionTeleport`; `README.md` atualizado.

## Spawn Log
| Task | task-coder | qa-reviewer |
| :--- | :--- | :--- |
| 010-01 acessos | 1 | PASS |
| 010-02 item da fase 4 | 1 | PASS com achado menor (espaçamento), corrigido |
| 010-03 teleporte na fase 4 | 1 | PASS |

Auditoria: `spec-auditor` independente, `PASS`. Plano, tarefas e QA em `plans/`, `tasks/`, `qa/`.

## Verification
- **Verified:** AC-01–AC-11, `PASS` em `audits/audit-spec-010-secret-stage-access.md` (413 testes); 416 testes headless OK após a tarefa 010-03, com `PASS` em `qa/qa-task-010-03-stage4-teleport.md`.
- **User Verified:** AC-12 em 2026-12-28: "Fase aprovada".

## Desvios
- A tarefa 010-03 nasceu da verificação do usuário, depois da auditoria; foi coberta só pela própria QA. O defeito era anterior à spec-010.

## Known Limitations
- Uma travessia recusada (↓ + Z em chão sólido) ainda arma o temporizador de travessia por 0,18 s; nenhum efeito foi observado.
- A câmera de chefe da fase 4 ignora a altura e não há tratamento para queda fora do mapa; nenhum dos dois foi alcançado após a correção.
- O painel direito do HUD da fase 3 cobre parte da trilha externa de árvores escuras.
- Nomes de testes desatualizados em `test_secret_01_scene.py` e `test_secret_03_scene.py`; o mapa da skill `repo-awareness` omite `secret_03_` e os testes novos.
