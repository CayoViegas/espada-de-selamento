# QA 011-01: Regras do chefe

**Resultado: FAIL** (1 achado médio em AC-09, 1 baixo). Scripts: scratchpad da sessão (`human.py`, `avoid.py`, `blind.py`, `misc.py`, `pb.py`, `r3.py`, `parry.py`, `low.py`).

## Achados

### 1. Médio (AC-09): tiro sai da cabeça ainda baixa, à queima-roupa
- A recarga fica parada em golpe/descanso, mas volta a correr no `return` da cabeça (`_shoot` só bloqueia `STRIKE`/`REST`). Se faltam poucos steps, o tiro sai no primeiro step da subida, ao lado ou dentro do jogador que estava golpeando a cabeça (o contato no descanso é inofensivo).
- Contraria o docstring "nothing leaves a lowered head"; o teste `test_nothing_leaves_a_lowered_head` só olha `strike`/`rest`.
- Reprodução: sem mãos; cabeça em `rest` com `steps_left=2`, `charge="straight"`, `charge_steps=1`; jogador no chão a N px de `head.x`. Tempo do disparo ao acerto: N=0: 1 step (8 ms); 30: 14 (0,12 s); 50: 28 (0,23 s); 72 (posição normal de golpe): 43 (0,36 s).
- Em jogo natural: 27 de 312 tiros (sem mãos, jogador parado) saíram com a base da cabeça >= 250; com bot de 150 ms, 21 de 233 saíram no `return`, o mais próximo a 41 px.
- O aviso existe, mas fica congelado por mais de 1 s e o disparo vem sem nova antecipação.
- Correção sugerida: parar o relógio também no `return` da cabeça (ou enquanto `rect.bottom >= LOWERED_FROM`), com teste.

### 2. Baixo: selo coletado em morte simultânea
- Tiro mata o jogador (1 de vida) no mesmo step do último golpe: eventos `shot_hit, player_hurt, boss_hit, boss_defeated, restart`; `victory` fica False, mas a cena chama `collect_seal` em `boss_defeated`.
- Situação nova, criada pelos tiros. Sugestão: não aplicar `_take_hits` com `session.hp == 0` (ou a vitória prevalecer), com teste.

## Observações (não reprovam)
- Luta longa: bots que vencem levam medianas de 170-280 s; vários não vencem em 300 s (sem morrer). Ajustar em AC-14.
- `test_every_attack_and_shot_can_be_avoided` usa a espada nos tiros (antes a garantia era só por movimento). Demais ajustes de testes são coerentes com as ACs; não vi enfraquecimento indevido.

## Verified
- Suíte completa: 430 testes OK.
- AC-02/03: com mãos, 1 tiro a cada ~5,4 s (máx. 11,7 s); sem mãos, ~1,15 s; os dois tipos saem.
- AC-04: aviso mínimo de 78 steps antes de cada disparo (ver achado 1).
- AC-05/09, cortar o tiro: janela de acionamento de 19 a 51 steps (0,16-0,43 s), reto de 0 a 90 graus e teleguiado de 0 a 45 graus (lado ou cima).
- AC-09 sem espada: nos 4 acertos amostrados (bot sem cortar tiros), busca exaustiva achou saída só andando/pulando (recuando 0,5-1,7 s). Amostra pequena; não é prova.
- AC-06/07/08: luta real, sem escrever estado, bot com atraso e erro de mira. Vitórias: 0 ms 6/8, 150 ms 3/8, 200 ms 3/8 (em 300 s), 250 ms 3/6; nenhuma morte. Duas mãos caídas 12-19 vezes por série; intervalo mediano entre a 1a e a 2a queda 7-8 s (janela ~13 s). Renascimentos ocorrem.
- AC-10: 63 estratégias cegas x 12 seeds (ataque para cima parado, pulo periódico, ritmo com pausas, etc.): nenhuma vence; menor vida da cabeça 6/10. Três das melhores com 600 s x 6 seeds: todas morrem.
- AC-11: morte com tiro no ar remove tiros e recarga e restaura cabeça e mãos.
- Vitória com tiro no ar: tiros e recarga somem, nenhum dano depois.

## Not Verified
- Leitura e dificuldade na janela (AC-14); visual e README (011-02).
- Janela de corte do teleguiado acima de 45 graus.
- Reação humana real: os bots preveem trajetórias com exatidão a partir de um estado atrasado.

## Reavaliação

**Resultado: PASS** (os dois achados corrigidos; nenhum achado novo que reprove). Scripts no scratchpad: `mut.py`, `side.py`, `blind.py`.

### Verified
- Suíte completa: 433 testes OK.
- Achado 1 (AC-09): desfazer (em memória) a parada no `return`, ou a repetição do aviso, faz `test_a_charge_held_by_the_dive_...` falhar nas 4 distâncias.
- Achado 2: sem a guarda `if session.hp`, falham o teste das regras e o da cena (selo coletado).
- Guarda de morte: o restart recria o chefe; no step da morte não há `boss_hit`/`boss_defeated`, então não há faíscas, texto de mão/cabeça nem selo; a cena anuncia só o retorno ao ponto de controle.
- Cadência (8 seeds x 120 s, parado / bot de desvio): com mãos 12,1 / 13,5 tiros/min, maior intervalo 8,3 / 9,2 s; sem mãos 32 / 19 tiros/min, maior intervalo 1,9 / 3,1 s. AC-02 vale e a carga não fica presa indefinidamente.
- Nenhum tiro com a cabeça baixa, golpeando, descansando ou subindo; todo disparo teve ao menos 78 steps de carga corrida.
- AC-10 com os tempos atuais: 63 estratégias cegas x 12 seeds (240 s), nenhuma vence; menor vida da cabeça 6/10. Testes de ritmo fixo passam na suíte.

### Observação para a 011-02
- A carga em espera (`charge` preenchido e `charge_steps == 78`) ocupa boa parte do tempo (28-70% dos steps com carga) e o evento `boss_shot_warning` não se repete na retomada: o aviso visual deve ser desenhado a partir de `charge`/`charge_steps`, não do evento.

### Not Verified
- Leitura e dificuldade na janela (AC-14); visual e README (011-02).
- Lutas vencedoras e bot de defesa não foram reexecutados à parte (valem os testes da suíte).

## Reavaliação 2

**Resultado: PASS** (achado da auditoria corrigido). Scripts no scratchpad: `qa3_probe.py`, `qa3_def.py`, `qa3_hit.py`, `qa3_draw.py`.

### Verified
- Suíte completa: 439 testes OK.
- Posição: 40 seeds x 120 s x 3 jogadores (parado, bot lutador, comandos aleatórios), 408 esperas; em espera, golpe e descanso a mão ficou sempre na altura do chão e dentro das paredes (na espera, encostada na parede).
- Testes: repondo `steps_left = 1` em memória, os dois testes de varredura falham (mão até 94 px abaixo).
- A espera termina: nenhum tiro novo é disparado durante o aviso e cada tiro some em até `SHOT_LIFE`; máximo medido 293 steps (2,4 s), mediana 82.
- Desenho na espera (imagem renderizada): mão parada na parede, faixa, "!" e "PULE!" visíveis; a carga aparece só como orbe, sem linha ou mira.
- AC-09: bot de defesa, 72 lutas de 120 s (seeds 100-107, 3 posições, 0/1/2 mãos caídas), 0 dano. Tiro e varredura seguem sem coexistir.

### Observações para AC-14 (não reprovam)
- A mão em espera fica parada e golpeável: num caso montado (tiro preso no ar por 400 steps), 6 golpes a derrubaram de vida cheia. Em jogo natural a espera é bem menor.
- "PULE!" continua na tela enquanto a mão espera; o golpe sai quando o último tiro some, não em tempo fixo.

### Not Verified
- Leitura e dificuldade na janela (AC-14).
- AC-10 e as 270 lutas do bot de defesa não foram repetidos (a execução ampla estourou o tempo da sonda).
