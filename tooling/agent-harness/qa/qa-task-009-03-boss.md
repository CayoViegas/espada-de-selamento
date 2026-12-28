# QA: Task 009-03 (chefe e arena)

Spec `spec-009` | ACs 10, 12-16, 19 | **Veredito: FAIL** (1 achado; os ACs de regra passam)

## Achado

- **F1 (alto): a luta é vencida parado, só apertando ataque.** Sem andar, sem pular e sem ler o aviso (`attack` a cada 35 passos, `x=313`), 27 de 100 sementes vencem o chefe. Em amostra com 8 posições x 20 sementes (ataque a cada 36 passos): 43/160 com golpe lateral e 71/160 com `up`.
  - Causa: parte em repouso não machuca e pode ser golpeada com o jogador dentro dela; o slam e o mergulho miram o jogador, então a parte pousa em cima dele. Cada ataque custa 1 de vida e rende cerca de 5-7 golpes. Só a varredura manda a mão para longe.
  - Impacto: com recomeço ilimitado no ponto de controle, poucas tentativas garantem a vitória sem aprender o padrão (contraria o Outcome da spec).
  - Correção sugerida (ajuste, não verificada): reduzir a janela de golpe (`HAND_REST`, `HEAD_REST_OPEN`) e/ou aumentar `HAND_HP`/`HEAD_HP`; adicionar teste "atacar parado não vence" em várias sementes, mantendo o bot que vence.

## Verified

- `python -m unittest tests.test_secret_03_boss tests.test_secret_03_climb tests.test_secret_03_physics` (venv, SDL dummy): 45 testes, OK.
- AC-10: o reinício recria chefe e jogador, vida 6, câmera na arena, 60 passos sem eventos; sem coração revivendo (teste e `Session.restart`).
- AC-12/13: duas mãos e cabeça; mão em repouso fica em y 288-320, ao alcance do golpe lateral; cabeça baixada, base em 306, também.
- AC-14/15: com mão viva a cabeça só gera `boss_protected`; mão destruída sai dos turnos; sem mãos a cabeça ataca em todo turno e só perde vida baixada.
- AC-16:
  - Avisos de 0,9 a 1,1 s; dano do chefe só na fase `strike`.
  - Slam e mergulho, posições de `x` 24 a 602 (passo 12): todas evitáveis, mesmo começando a correr 60 passos (0,5 s) depois do aviso.
  - Varredura (mão esquerda; `x` amostrado de 24 a 602): sempre evitável com pulo; menor janela medida cerca de 15 passos (0,125 s), apertada mas possível.
  - Sem ponto seguro permanente: slam, mergulho e varredura cobrem o chão inteiro.
- Softlock: não encontrado; mãos pousam no chão e a cabeça volta aos turnos.
- Vitória final: `boss.update` retorna após a derrota; 1200 passos sem eventos.
- AC-19: o teste sobe e vence só com `Commands` (sementes 0-4). Os bots só leem o estado; `climb_bot.target` é memória do próprio bot. `boss_bot` venceu 60/60 sementes sem dano.

## Notas (não bloqueiam)

- Na varredura, o evento `boss_warning` traz a coluna de **destino**, não o lado de partida; o renderer da 009-04 não deve marcar isso como o ponto de origem do golpe.
- A evidência da task declara que a fase Red do TDD não foi executada.

## Not Verified

- Leitura visual, ritmo e dificuldade na janela (AC-21, usuário; depende da 009-04).
- Suíte completa (tarefa intermediária).

## Re-revisão (correção de F1)

**Veredito: PASS** (F1 fechado; 1 risco residual não bloqueante, F2)

### Verified
- `python -m unittest tests.test_secret_03_boss tests.test_secret_03_climb tests.test_secret_03_physics` (venv, SDL dummy): 47 testes, OK.
- F1 fechado: atacar parado não vence (teste novo, 9 posições x lateral/cima x 10 sementes). Pulo repetido + ataque (lateral e para cima), vaivém curto (2 a 90 passos), comandos aleatórios e perseguir a parte atacando: 0 vitórias (8 sementes x 3 posições).
- Sem softlock: bot que desvia venceu 90/90 (30 sementes x 3 posições), sem dano, em 22-40 s. Depois de um golpe que conecta (com mãos e na fase só da cabeça), as partes voltam a ser atingidas e a luta termina em vitória.
- Cabeça protegida com mão viva, fase sem mãos, vitória e recomeço: cobertos pelos testes, OK.

### F2 (médio, não bloqueante): vaivém cego ainda vence parte das tentativas
- Andar para um lado e para o outro em ritmo fixo, atacando a cada 36 passos, sem pular e sem ler avisos, vence. Por tempo em cada direção (passos; 120 = 1 s), em 80 tentativas cada: 120: 2; 135: 38; 150: 21; 165: 16; 180: 22; 210: 10.
- Nas vitórias, sobram em média cerca de 2 dos 6 pontos de vida.
- Nenhum AC é violado e exige movimento (não é o F1), mas com recomeço ilimitado quem achar o ritmo vence sem aprender o padrão. Avaliar em AC-21; se o coordenador quiser endurecer, reduzir `HAND_REST`/`HEAD_REST_OPEN` ou aumentar a vida das partes e medir de novo.

### Not Verified
- Leitura visual, ritmo e dificuldade na janela (AC-21, usuário; depende da 009-04).
- Suíte completa (tarefa intermediária).

## Pós-auditoria (item 1: aviso "PROTEGIDA" sem mãos)

**Veredito: PASS**

### Verified
- Suíte completa (venv, SDL dummy): `python -m unittest discover -s tests`: 387 testes, OK.
- Sem mãos: golpe na cabeça alta não emite `boss_protected` nem acende o anel (`test_without_hands_a_hit_on_a_high_head_does_not_say_protected`); o texto do renderer exige `alive_hands`; o HUD mostra "Cabeça exposta".
- Com mão viva: evento, anel e texto continuam (testes de chefe e de cena).
- AC-14/15: regra de dano inalterada (só com a cabeça baixada e sem mãos).

### Nota (não bloqueia)
- O desenho do anel (`blocked_steps`) não verifica `alive_hands`: em estado forçado por sondagem (cabeça golpeada e última mão destruída em menos de 18 passos) ele persiste até 0,15 s. No jogo, pela geometria (pulo de cerca de 54 px e um só atacante por vez), não se alcançam as duas partes nesse intervalo (análise, não teste exaustivo).

### User Verified
- Nada; leitura na janela segue em AC-21.
