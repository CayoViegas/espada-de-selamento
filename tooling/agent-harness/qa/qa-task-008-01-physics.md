# QA: task-008-01 Jogador e física

Spec: `spec-008` (AC-05–09) | Papel: `qa-reviewer` | Veredito: **FAIL** (AC-08) | Status indicado: `QA → In Progress`

## ACs
| AC | Resultado | Evidência |
| :--- | :--- | :--- |
| 05 | Pass | pulo cheio 48,75 px, toque 17,1 px; após pulo de parede, 48,8 vs 17,1 px |
| 06 | Pass | testes de deslize/pulo de parede; sem subida indefinida numa parede só |
| 07 | Pass | 8 direções, 54 px, um por vez no ar, recarga no chão |
| 08 | **Fail** | F1: pulo perdido quando há dash em curso |
| 09 | Pass | dois lados, pulo e dash para cima: 0,5–4 px desviam; 4,01/4,5/5 px batem |

## Achado bloqueante
**F1 (média), AC-08.** `step` decrementa `buffer_steps` e `coyote_steps` durante o dash, mas só `_steer` (não chamado no dash) pode pular. Os dois contadores (0,1 s) vencem antes do fim do dash (0,15 s).
- Dash diagonal para baixo (`Player(100, 270)`, chão em y=300, pousa no passo 6): pulo apertado de 0 a 5 passos antes do pouso nunca sai.
- Dash horizontal que sai da beirada: pulo apertado 0, 2, 6 ou 9 passos depois de sair nunca sai.
- Relacionado: dash horizontal no chão, pulo apertado nos passos 1, 3 ou 6 é ignorado (nos passos 10 e 17 sai no passo 18).
- Ação: preservar buffer e coyote enquanto `dash_steps > 0` (ou permitir o pulo cancelar o dash quando há chão/coyote) e cobrir os três casos com teste.

## Observações não bloqueantes
- O1: a docstring de alcances omite parede + dash: partindo de uma parede só (dash disponível), pulo + dash de volta + pulo chega a contato 92,7 px acima (ponto mais alto 141 px). Relevante para a 008-02.
- O2: os vãos máximos documentados não incluem coyote (cerca de +12 px); pulo + dash diagonal passa do horizontal (cerca de 175 px contra 157 px). O limite de projeto de 6 tiles segue válido, mas não serve de limite para "vão que não pode ser pulado".
- O3: em `test_ac05_...`, `tapped = peak_height()` não envia comando algum e `assertEqual(tapped, 0)` não testa o AC (a parte seguinte testa).
- O4: apertar o pulo em dois passos seguidos na parede rende 51,2 px em vez de 48,8 px (irrelevante).

## Linha fora da lista
`tests/test_project_structure_and_imports.py`: `"secret_01_sewers": "secret_01_"` é legítima. Não afrouxa: registra o pacote e passa a exigir prefixo, ausência de import entre fases e os diretórios `scenes/` e `entities/`.

## Verificação
- **Verified:** `-m unittest tests.test_secret_01_physics`: 21 OK.
- **Verified:** `-m unittest discover -s tests`: 287 testes, 1 falha, `test_stage_specific_modules_carry_subpackage_and_filename_prefix` na asserção de `src/scenes/secret_01_sewers/` (linha 280; escopo da 008-03).
- **Verified (scripts fora do repositório):**
  - fuzz de 600 cenários em tiles e 600 com sólidos finos (1–40 px), 1500 passos cada, com dash diagonal: nenhuma sobreposição com sólido nem salto de posição;
  - busca em feixe (5 s simulados) numa parede só: sem dash não há contato acima da altura inicial; com dash o ganho satura (92,7 px) e não cresce;
  - alcances da docstring conferem (48; 17; 90; 54; 38; 114; 157; parede 48/38).
- **Verified (inspeção):** sem teclado, relógio ou aleatoriedade; constantes num só lugar; determinismo coberto por teste.
- **Not Verified:** sensação de controle na janela (AC-21, usuário).

## Rodada 2 (QA novo e independente, após correção de F1)

Veredito: **PASS** | Status indicado: `QA → Complete` (substitui o FAIL da rodada 1)

| AC | Resultado | Evidência |
| :--- | :--- | :--- |
| 05 | Pass | teste com toque real (segurado 40–60 px; toque <= metade) |
| 06 | Pass | testes de deslize e pulo de parede; fuzz com paredes sem subida indefinida |
| 07 | Pass | 8 direções, um por vez no ar; recarga só com contato de chão |
| 08 | Pass | F1 corrigido: pouso de dash diagonal e coyote em dash horizontal executam o pulo |
| 09 | Pass | testes dos dois lados e do limite (4 px desvia, 6 px bate) |

### Exploits (nenhum encontrado)
- Alcance: rota "dash + pulo cancelando + 2º dash" chegou a 162 px; a mesma busca aleatória sem o bloco de cancelamento chegou a 167,6 px (162,0 com ele). Abaixo dos alcances já documentados (175 px) e do limite de 10 tiles. Busca amostral, não exaustiva.
- Altura: 115,5 px contra 114,6 px sem cancelamento (diferença irrelevante); sala plana com paredes laterais: máximo 142 px, sem subida sem limite.
- Recarga: cancelamento só recarrega com `on_ground`; em coyote o dash fica gasto.
- Sólidos: 1500 cenários x 1500 passos com comandos aleatórios, sem sobreposição nem salto > 8 px.

### Observação não bloqueante
- **O5 (baixa).** X + pulo no mesmo passo dentro do coyote (fora da beirada): o pulo sai, mas o dash é consumido sem movimento (`can_dash=False`); no chão apenas recarrega. Avaliar na verificação em janela (AC-21) se incomoda; opção: não consumir o dash quando ele é cancelado no próprio passo em que começou.
- O1–O3 da rodada 1 atendidas (docstring e teste do AC-05).

### Verificação
- **Verified:** `-m unittest tests.test_secret_01_physics`: 25 OK.
- **Verified:** suíte completa: 291 testes, 1 falha esperada (`test_stage_specific_modules_carry_subpackage_and_filename_prefix`, falta `src/scenes/secret_01_sewers/`, escopo 008-03).
- **Verified (sondas no scratchpad, fora do repositório):** itens acima; buffer antes do pouso em dash diagonal (várias alturas, até 10 passos antes) e coyote 0–9 passos após sair da beirada em dash, sem perdas a partir de posições válidas no chão.
- **Not Verified:** sensação de controle na janela (AC-21, usuário).
