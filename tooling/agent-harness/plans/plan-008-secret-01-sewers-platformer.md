# Plan 008: Secret Stage 1 — Os Esgotos

Spec: `specs/spec-008-secret-01-sewers-platformer.md` | Tier: Full | Research: nenhuma.

## Arquitetura
- Pacotes `src/{entities,systems,scenes}/secret_01_sewers/`, arquivos com prefixo `secret_01_`.
- Sala: grade de 32x18 tiles de 20 px lógicos (640x360 exatos).
- Simulação em passo fixo de 1/120 s, determinística e sem pygame display, para o teste de soluções (AC-15) usar o mesmo código do jogo.
- Teclas lidas pela própria cena; `InputManager` das outras fases não muda de comportamento.
- Telas definidas como dados, separadas da física.

## Tarefas (sequenciais: cada uma depende da anterior)
| Task | Escopo | ACs |
| :--- | :--- | :--- |
| 008-01 | Jogador e física | 05–09 |
| 008-02 | Telas, mecânicas, morte/respawn, fuga, soluções | 10, 12–15 |
| 008-03 | Cena, visual, teclas, lobby, selo, fim, README | 01–04, 11, 16–20 |

## Verificação
QA independente por tarefa; auditoria final com a suíte completa; AC-21 é do usuário.
