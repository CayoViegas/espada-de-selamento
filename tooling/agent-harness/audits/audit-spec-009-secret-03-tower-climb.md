# Audit: spec-009 (Secret Stage 3: Interior da Torre)

Auditor: `spec-auditor` | 2026-12-27 | Nível: Full
**Veredito: PASS** (AC-01..AC-20 e AC-22). **AC-21 pendente (usuário)**; a spec não deve ir a `Complete` antes dele.

## Verificação
- Suíte completa (SDL dummy): `.\venv\Scripts\python.exe -m unittest discover -s tests`: 385 testes, OK.
- Leitura do diff e de todos os arquivos não rastreados de código e teste da fase.
- Sondagem própria fora do repositório: capturas 1280x720 (início, meio da subida, arena), golpe na cabeça sem mãos, ritmo cego no chefe.

## Critérios
| AC | Resultado | Evidência |
| :--- | :--- | :--- |
| 01 | Pass | `lobby_stage.py` libera só por `secret_03_unlocked`, marcada apenas em `stage_06_combat.py`; passagem da fase 3 não libera (`test_secret_03_scene.TestLobbyAccess`) |
| 02 | Pass | `ESC` vai ao lobby; `enter` cria nova `Session` (`test_ac02_...`) |
| 03 | Pass | `collect_seal("secret_03")`; `TOTAL_SEALS = 10`; portal mostra CONCLUÍDO (teste por teclas até a vitória) |
| 04 | Pass | Teclas WASD/setas, `Z`/`Espaço`, `X`/`J`, baixo + pulo (`test_ac04_...`, testes de física) |
| 05 | Pass | Golpes lateral, cima e baixo só no ar; sem projéteis (`secret_03_player.py`, física) |
| 06 | Pass | Plataformas de mão única (física e testes) |
| 07 | Pass | Mundo de 6 telas; câmera só sobe (`TestLayout`, `TestCameraAndFalls`) |
| 08 | Pass | Sentinelas, voadores e destroços anunciados (`TestThreats`) |
| 09 | Pass | 6 de vida, 120 passos invulnerável, queda -1 com volta a plataforma visível |
| 10 | Pass | Ponto de controle no início e na arena; reinício restaura o chefe |
| 11 | Pass | Degraus de até 44 px, próxima plataforma já na tela |
| 12 | Pass | Câmera para em 0; cabeça e duas mãos geométricas (captura) |
| 13 | Pass | Mãos atacam (queda e varredura) e apanham no chão |
| 14 | Pass | `head_vulnerable`: sem mãos e cabeça abaixada |
| 15 | Pass, com observação 1 | Vida por parte; mão destruída sai dos turnos; cabeça protegida com mão viva e mais frequente sem mãos |
| 16 | Pass | Avisos de 0,9 a 1,1 s; bot que só desvia não sofre dano |
| 17 | Pass | Barras de vida, flash, partículas e tremor |
| 18 | Pass | Textos em português, sem `▯` nas capturas; desenho em 1280x720 |
| 19 | Pass | Subida e chefe vencidos só por comandos e por eventos de tecla |
| 20 | Pass | Suíte acima; `README.md` descreve acesso, controles, vida, chefe e saída |
| 21 | **Pendente** | Usuário: jogar na janela entrando pela fase 6 |
| 22 | Pass | 5% por inimigo, +1 até 6, não revive (`TestHearts`) |

## Restrições e não objetivos
- Pass: sem dependências novas; `assets/` intocado; módulos `secret_03_*` sem importar outras fases; layout em dados separado das regras; física das demais fases sem alteração.
- Pass: sem armas à distância, som, diálogos, LDtk, save ou gamepad; pendências das specs 007/008 não tocadas.
- Arquivos da fase não citam roteirista.

## Processo
- `Draft → Approved → In Progress → QA` registrado na spec; quatro tarefas `Complete` com QA independente PASS (re-revisões após os FAIL de 009-02 e 009-03).
- Desvio registrado: 009-03 sem fase Red executada (declarado na própria tarefa); os testes atuais passam.

## Observações (não bloqueiam)
1. **Aviso errado sem mãos.** Golpe na cabeça fora da linha de "abaixada" (reproduzido com a base em y=222, pulo + golpe para cima) emite `boss_protected`, e a tela diz "PROTEGIDA! Derrote as mãos" com as duas mãos destruídas e o HUD em "Cabeça exposta". Causa: `_take_hits` usa o mesmo evento para os dois casos. Correção pequena sugerida: proteger/avisar só com `alive_hands`, ou outro texto.
2. **Golpe sem resposta.** Parte que acabou de atingir o jogador (`connected`) ignora a espada sem sinal, inclusive a cabeça com mãos vivas; e um mergulho que acerta não deixa a cabeça abrir nesse turno. Coerente com a correção F1; avaliar na janela.
3. **`R` além da spec.** Volta ao ponto de controle, segue a convenção do repositório e consta no HUD e no README. Não contraria critério nem não objetivo. Na subida, um toque acidental volta ao início sem confirmação: o usuário decide se mantém.
4. **Ritmo cego (F2 do QA 009-03), reproduzido.** Vaivém fixo atacando, sem ler avisos, venceu 4/40 (120 passos), 18/40 (135), 5/40 (150) e 8/40 (180). Nenhum AC é violado; pesa sobre o "padrão que dá para ler e aprender" do Outcome e deve ser julgado em AC-21.

## Próximo passo
Usuário executa o AC-21. Aprovado, pode-se registrar a conclusão.
