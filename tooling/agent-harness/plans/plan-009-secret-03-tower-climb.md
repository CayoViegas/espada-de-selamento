# Plan 009: Secret Stage 3 — Interior da Torre

Spec: `specs/spec-009-secret-03-tower-climb.md` | Tier: Full | Research: nenhuma.

## Arquitetura
- Pacotes `src/{entities,systems,scenes}/secret_03_tower/`, arquivos com prefixo `secret_03_`, sem importar outras fases.
- Simulação em passo fixo, determinística (aleatoriedade com semente injetável) e sem display, para os testes jogarem com o mesmo código do jogo.
- Coordenadas lógicas 640x360 (desenho em 1280x720 via `src/shared/render/`).
- Layout da subida como dados, separado das regras.
- Teclas lidas pela própria cena; `InputManager` não muda para as outras fases.

## Tarefas (sequenciais)
| Task | Escopo | ACs |
| :--- | :--- | :--- |
| 009-01 | Jogador, espada, plataformas | 04–06 |
| 009-02 | Subida: layout, câmera, ameaças, vida, ponto de controle, corações | 07–11, 22 |
| 009-03 | Chefe e arena | 10 (chefe), 12–16 |
| 009-04 | Cena, visual, HUD, lobby, selo, README | 01–03, 17–20 |

## Verificação
QA independente por tarefa; auditoria final com a suíte completa; AC-21 é do usuário.
