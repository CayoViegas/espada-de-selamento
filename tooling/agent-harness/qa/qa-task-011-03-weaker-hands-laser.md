# QA 011-03: Mãos renascem mais fracas e laser

Spec: `spec-011` | ACs: 07, 09, 10, 12, 13, 15 | Resultado: **PASS** (com uma ressalva de ritmo)

## Verified
- `-m unittest discover -s tests` (headless, UTF-8): 452 testes, OK. `assets/` só com `.gitkeep`.
- AC-07: 6, 3, 2, 1, 1 por mão; restart volta a 6; HUD com células iguais à vida máxima; cabeça protegida e com dano mantido.
- AC-15: laser só com exatamente uma mão viva, um golpe sim outro não, nos mesmos turnos de antes (sem ataque a mais por turno). Mira segue, trava e só então dispara.
- AC-09, sonda própria: sem posição sem fuga, só correndo, reagindo em 0,30 s (1500 casos) e 0,50 s (3000 casos, acumulado), com as duas mãos, paredes, andando durante a mira e travando em vários pontos do pulo.
- Tiros já no ar: a mira espera o ar limpar; nenhum tiro parte com a mira travada ou com o raio.
- Interrupções (código e testes): mão que renasce cancela mira/trava/raio; mão derrotada no meio encerra o laser; restart e morte criam luta nova. Vitória durante o laser não ocorre (cabeça protegida).
- Área que fere (até 5,7 px do eixo, nas diagonais) fica dentro do raio desenhado (6 px de meia largura).
- AC-10: 2160 combinações extras de ritmo fixo, com e sem golpe e pulo: 0 vitórias.
- AC-13: README confere com o código.
- Capturas 1280x720 olhadas (mira, travada, raio, descanso, mão voltando, cancelamento): legíveis, sem caractere ausente.

## Dificuldade (bot humano, 30 lutas por caso; reação 150/225/300 ms; erro de mira 5 px)
Vitórias sem morrer / tempo médio até vencer:

| Variante | 150 ms | 225 ms | 300 ms |
| --- | --- | --- | --- |
| Atual (HP reduzido + laser) | 30 / 95 s | 29 / 102 s | 27 / 130 s |
| Só HP reduzido | 30 / 62 s | 30 / 74 s | 29 / 83 s |
| Só laser (HP cheio) | 18 / 162 s | 10 / 173 s | 2 / 178 s |
| Nenhum (antes da task) | 29 / 100 s | 19 / 123 s | 17 / 130 s |

- Conjunto: **mais fácil** que antes da task (erro de 11 px confirma: 29/26/25 contra 27/14/18).
- HP reduzido facilita muito. O laser sozinho **endurece**: o bot nunca é atingido por ele, mas acerta só 0,3 a 0,8 golpe por laser (2,1 a 2,5 por descida), e a luta se alonga.
- Variante do bot que corre em direção à mão enquanto o laser está travado: 2,2 a 2,5 golpes por laser, 90/90 vitórias sem morrer, 48 a 66 s. Quem aprende isso transforma o laser em abertura.

## Ressalva (não bloqueia; decisão do usuário em AC-14)
- "A luta não pode ficar mais difícil por causa do laser": para quem só desvia, a luta fica 40% a 55% mais longa que só com o HP reduzido, com mortes parecidas. Se incomodar na janela, aumentar o descanso após um raio errado ou descer a mão mais perto do herói.

## Observações menores
- O raio para o lado oposto pode cruzar o queixo da cabeça (só visual).

## Not Verified
- Janela real: ritmo, leitura em movimento e dificuldade sentida (AC-14, usuário). Os bots são aproximações.
