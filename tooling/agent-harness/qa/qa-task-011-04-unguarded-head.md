# QA: task-011-04 (cabeça sem proteção)

**Veredito: PASS** (revisão independente; ACs 09, 10, 12, 13, 16). Há um ponto de dificuldade para o usuário julgar (AC-14).

## Verified
- Suíte: `unittest discover -s tests` = 454 testes, OK (198 s).
- AC-16: cabeça abaixada ao alcance da espada lateral perde vida com 2, 1 e 0 mãos (445 golpes; as 2 falhas são da sonda, cabeça já subindo acima do alcance).
- Vitória em 300 momentos de lutas vivas (slam, sweep, laser em mira/trava, voltas): `boss_defeated` uma vez; sem ator, raio, tiro, carga, mão viva, evento ou dano nos 2000 steps seguintes. Selo concedido uma vez.
- Morte no mesmo step (slam, sweep, laser, tiro) com o golpe final: reinicia, sem vitória.
- Textos e tela: sem "protegida", cadeado ou anel no código, README ou capturas (o grep só acha usos sem relação).
- HUD em capturas offscreen 1280x720 (vistas): 22 células sem sobrepor "Mão esq."/"Mão dir."; "VOLTANDO!" legível e livre do aviso; tela de vitória limpa, três montes de entulho.
- AC-10, 9 estratégias cegas próprias (pogo andando e parado, teclas aleatórias, ritmo irregular, centro golpeando para cima, com e sem pulo, alternar lados, seguir a coluna da cabeça com e sem pulo), 60 seeds cada: 0 vitórias com 22 e com 10.
- README descreve a luta atual (AC-13).

## Vida da cabeça 10 -> 22 (não pedida)
- Algum ajuste era necessário. Amostra de 2000 combinações do ritmo fixo do teste: com 10 vence 38; com 14, 5; com 22, 0.
- Mantido como decisão informada ao usuário; 22 é o único valor dessa amostra sem vitórias (15 a 21 não medidos aqui).

## Dificuldade (bot com reação atrasada e erro de mira; 20 seeds, até 8 mortes)
Aproximação grosseira, serve só para comparar. "1ª" = vence sem morrer; "no fim" = vence dentro das mortes.

| Reação / erro | Versão | 1ª | no fim | tempo mediano até vencer |
|---|---|---|---|---|
| 150 ms / 4 px | 22, atacando mãos | 14/20 | 20/20 | 99 s |
| 150 ms / 4 px | 22, ignorando mãos | 2/20 | 12/20 | 234 s |
| 150 ms / 4 px | 10, atacando mãos | 20/20 | 20/20 | 51 s |
| 150 ms / 4 px | 10 protegida (anterior, simulada) | 9/20 | 17/20 | 164 s |
| 200 ms / 6 px | 22, atacando mãos | 2/20 | 10/20 | 187 s |
| 200 ms / 6 px | 22, ignorando mãos | 0/20 | 1/20 | 337 s |
| 200 ms / 6 px | 10, atacando mãos | 11/20 | 20/20 | 67 s |
| 200 ms / 6 px | 10 protegida | 1/20 | 4/20 | 145 s |
| 300 ms / 10 px | 22, qualquer | 0/20 | 0/20 | - |
| 300 ms / 10 px | 10 protegida | 0/20 | 0/20 | - |

- Com 22, a luta fica mais fácil que a anterior se o jogador ataca as mãos, mas o ganho é bem menor do que o da remoção do bloqueio sozinha (10).
- Com 22, ignorar as mãos é claramente a pior escolha: vale avisar o usuário, pois "poder bater na cabeça" não significa que compensa pular as mãos.
- Se ainda estiver difícil, a alternativa é baixar `HEAD_HP` e revisar a meta do AC-10 (ou tratá-lo por outro meio).

## Testes substituídos
- Proteção -> dano com 2/1/0 mãos, cabeça não abaixada, vitória com mãos de pé (inclui laser, tiro, carga, renascimento), ausência de textos: cobrem o novo comportamento; nenhum enfraquecimento relevante.
- A posição de "VOLTANDO!" ficou sem asserção (só presença). Aceitável: o texto com que colidia deixou de existir.

## Observações menores (não bloqueiam)
- AC-16 diz "sempre que está abaixada", mas a cabeça que acabou de acertar o herói recolhe sem receber dano (previsto na task e no README). Vale ajustar a redação da spec.
- Docstring de `tests/test_secret_03_boss.py` ("two hands, then the head") está desatualizada.

## Not Verified
- Aparência em movimento, ritmo e dificuldade na janela (AC-14, usuário): `.\venv\Scripts\python.exe main.py`.
- AC-09 com esquiva perfeita: coberto só pela suíte, sem sonda nova (padrões de ataque inalterados nesta task).
