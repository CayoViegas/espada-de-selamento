# Audit: spec-008 Secret Stage 1 — Os Esgotos

Papel: `spec-auditor` | Data: 2026-12-27 | Branch: `spec-008-secret-01` | Nível: Full
**Veredito: PASS** (AC-01–AC-20). AC-21 pendente (usuário); a spec não deve ir a `Complete` sem ele.

## Ciclo de vida e artefatos
- Spec em `QA`, com registro de `Draft → Approved` (usuário) e `Approved → In Progress`. Diff da spec contra o commit: só status e registros; ACs inalterados.
- Cadeia presente: spec, plano, tarefas 008-01/02/03 (`Complete`), um QA por tarefa. Pesquisa: nenhuma (declarado no plano). Relatório de conclusão: ainda não existe (próximo passo do orquestrador).
- QA: 008-01 FAIL → PASS (revisor novo); 008-02 FAIL → PASS; 008-03 PASS. Os achados bloqueantes estão corrigidos no código atual.
- Nota de registro (não bloqueante): a rodada 2 do QA 008-02 não declara se o revisor era novo.

## ACs
| AC | Resultado | Evidência verificada |
| :--- | :--- | :--- |
| 01 | Pass | `is_ready` segue `secret_01_unlocked`, marcado só no portal da parede rachada (`stage_04_combat.py:249`); único outro uso é em testes; teste de portal trancado/aberto |
| 02 | Pass | `ESC` → lobby; a cena é recriada com `Session()` na tela 1; teste |
| 03 | Pass | `collect_seal` em conjunto (sem duplicar), `TOTAL_SEALS = 9`, lobby `/9` e `CONCLUÍDO`; testes |
| 04 | Pass | conjuntos de teclas da cena; `InputManager` sem diff; testes |
| 05 | Pass | `RELEASE_GRAVITY`; teste |
| 06 | Pass | deslize (segurando para a parede) e pulo de parede; testes |
| 07 | Pass | 8 direções, frente sem direção, um por vez, recarga no chão; testes |
| 08 | Pass | coyote e buffer de 0,1 s, inclusive com dash em curso; testes |
| 09 | Pass | correção de quina até 4 px; testes |
| 10 | Pass | morte 0,5 s, tela reconstruída, sem vidas; testes |
| 11 | Pass | `R` chama `restart_room` sem contar morte; testes |
| 12 | Pass | 10 telas 32x18 (640x360), saída avança e vira reinício; testes |
| 13 | Pass | dados das telas: 1–3 sem cristal/plataforma, 4–6 cristais, 7–9 plataformas, 10 esgoto |
| 14 | Pass (julgamento) | primeiros usos sobre chão seguro ou com morte de 0,5 s; confirmar no AC-21 |
| 15 | Pass | 10 soluções pela mesma `Session.step` da cena, também com gatilhos +/-4 px |
| 16 | Pass | teste de brilho; capturas próprias das telas 1, 9 e 10 |
| 17 | Pass | cor do capuz indica o dash; efeitos em dash, pouso e morte; testes |
| 18 | Pass | tela final com mortes, espera 0,8 s e confirmação, volta ao lobby; teste e captura |
| 19 | Pass | textos em português, sem `▯` nas capturas, tela 2x (1280x720) |
| 20 | Pass | suíte e seção no `README.md` |
| 21 | **Pendente** | verificação do usuário |

## Escopo
- Sem excesso de escopo: três pacotes `secret_01_sewers`, registro no engine, selo/flag, portal do lobby (inclui `Pedestal.locked_text` e cor verde), README e testes ajustados de 8 para 9 sem afrouxar.
- `.agent-harness/skills/repo-awareness/SKILL.md`: 2 linhas de mapa, previstas na tarefa 008-03.
- Sem diff nas outras fases, em `InputManager`, `src/shared/`, `requirements`; imports só de stdlib, `pygame` e `src`; `assets/` só com `.gitkeep`.

## Verificação
- **Verified:** `-m unittest discover -s tests` (headless): 323 testes, OK.
- **Verified:** inspeção do código novo e do diff; capturas das telas 1, 9, 10, tela final e portal trancado.
- **Not Verified:** janela real, sensação dos controles, animações, ritmo e dificuldade (AC-21).
- **Not Verified:** ausência total de atalhos nas telas (o teste de cristal só prova que o roteiro falha; a busca do QA é heurística).

## Achados (nenhum bloqueante)
- F1 (cosmético): em `react()` de `secret_01_scene.py`, `crumbled` solta partículas também das plataformas que já tinham caído.
- F2 (baixo): `X` + pulo no mesmo passo, logo após sair da beirada, gasta o dash sem movimento (O5 do QA 008-01).
- F3 (baixo): o teste de tempo de desenho de `stage_06` já falhou uma vez por carga (relato do coder e do QA 008-03); não reproduzido aqui.

## Antes de testar na janela
- Acesso a cada abertura do jogo: fase 4, quebrar a parede rachada com a espada, entrar no portal (`↑`/`E`/`Enter`), depois o portal Secret 1 no lobby.
- `ESC` ou fechar o jogo perde o avanço nas telas. Sem som e sem gamepad.
- Deslizar na parede exige segurar para o lado dela. Encostar numa plataforma podre já inicia a queda.
- Dash apertado durante outro dash, ou antes de tocar o cristal, é ignorado.
- Tela 2: o primeiro salto sobre espinhos tem a menor janela medida pelo QA (cerca de 0,12 s).
- Tela 10: parado no início, o esgoto alcança em cerca de 5 s; o nível da saída é coberto em cerca de 16 s (rota do QA: 9,2 s).
