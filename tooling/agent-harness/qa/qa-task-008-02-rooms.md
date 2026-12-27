# QA: task-008-02 Telas, mecânicas e soluções

Spec: `spec-008` (AC-10, AC-12–15) | Papel: `qa-reviewer` | Veredito: **FAIL** (F1, correção de uma linha) | Status indicado: `QA → In Progress`

## Achado bloqueante
**F1 (baixa gravidade, visível ao jogador).** `src/entities/secret_01_sewers/secret_01_rooms.py:169`: nome da tela 7 gravado com dupla codificação, `"ChÃ£o que cede"` (bytes `c3 83 c2 a3`; `ascii(ROOMS[6].name)` = `'Ch\xc3\xa3o que cede'`). A cena desenharia esse texto (AC-19).
- Ação: gravar `"Chão que cede"` em UTF-8; sugerido um teste que rejeite `Ã`/`Â`/`▯` nos nomes das telas.

## ACs
| AC | Resultado | Evidência |
| :--- | :--- | :--- |
| 10 | Pass | reaparece em 0,5 s; cristal, plataformas e esgoto restaurados; R não conta morte |
| 12 | Pass | 10 telas 32x18; saída carrega a próxima (reinício nela); a 10ª conclui; telas 1–9 não matam com o jogador parado 10 s |
| 13 | Pass | progressão confere nos dados; só a 10 tem esgoto |
| 14 | Pass | ver abaixo |
| 15 | Pass | as 10 soluções concluem pela API `Session.step` |

## Janela de tempo humana (passos de 1/120; limite 10–12)
Método: variar um comando por vez na solução do teste, mantendo os seguintes adaptativos; é limite inferior, não cobre todas as rotas.

| Tela | Menor janela (pulo ou dash) |
| :--- | :--- |
| 1 | 39 (0,33 s) |
| 2 | 14 (0,12 s), primeiro salto sobre os espinhos; demais >= 23 |
| 3 | 22 (0,18 s) |
| 4 | 42 |
| 5 | 19 (0,16 s), 2º dash após o cristal |
| 6 | 27 |
| 7 | 31 |
| 8 | 38 |
| 9 | 19 |
| 10 | 26; um segmento de 8 é artefato do roteiro (abaixo) |

- Pulo segurado: todas as telas aceitam faixa larga (o mínimo exigido vai até 28 passos, 0,23 s, sem máximo relevante).
- Tela 10, `("L", 8)` + `("RJ", "wall")` depois de passar o pilar: 8 passos, porque o roteiro volta ao pilar usando o buffer de pulo. Do mesmo ponto, um dash à esquerda chega à plataforma com atraso de 0 a 30 passos. Não é gargalo.
- Tela 10, esgoto: rota nominal 9,2 s; em chão firme há folga de 4,75 a 6,75 s parado.
- Conclusão: nenhuma tela exige janela menor que 0,1 s.

## Atalhos, soft locks, AC-14
- Busca própria (heurística, 90 s por caso, cerca de 500–2900 nós; evidência, não prova): nenhuma solução sem cristal (4–6, 8–10), sem plataformas (7–9) ou sem dash (3–6, 8–10). Sem dash, 2 e 7 se resolvem, e não é o que ensinam.
- Nenhum soft lock encontrado (inspeção): os trechos sem volta dão para água ou espinhos; o poço sob a 1ª plataforma da tela 7 tem 40 px (pulo de 48 px); na 10 o esgoto encerra qualquer impasse.
- Tela 4: errar é barato (0,5 s de morte, cerca de 0,7 s até a beirada; janelas de 42–46 passos). Primeira plataforma (7) sem perigo embaixo; primeiro dash (3) sobre chão seguro; espinhos (2) perto do início; esgoto espera 3 s.

## Não bloqueantes
- O1: `test_ac13_crystal_rooms_need_the_crystal` só prova que o roteiro falha sem cristal, não que a tela é impossível; plataformas e parede não têm teste equivalente.
- O2: tela 2, o primeiro espinho tem a menor janela do jogo (0,12 s); se incomodar no AC-21, trocar `^^` por `^`.
- O3: cristais (5, 6, 9, 10): dash apertado antes do toque é ignorado; observar no AC-21.

## Verificação
- **Verified:** `-m unittest tests.test_secret_01_rooms`: 14 OK.
- **Verified:** suíte completa: 305 testes, 1 falha esperada (`test_stage_specific_modules_carry_subpackage_and_filename_prefix`, tarefa 008-03).
- **Verified:** sondas de janelas, atalhos e folga do esgoto no scratchpad, fora do repositório.
- **Not Verified:** dificuldade, justiça e leitura na janela (AC-21, usuário); rotas alternativas além das buscadas.

## Rodada 2 (foco: F1)
Veredito: **PASS** | Status: `QA → Complete` (substitui o veredito da rodada 1).

- F1 corrigido: `ascii(ROOMS[6].name)` = `'Ch\xe3o que cede'`; é a única linha não ASCII de `secret_01_rooms.py`.
- Teste novo `test_ac19_room_names_are_well_encoded_and_drawable`: passa com os dados atuais e, com nomes trocados em memória, rejeita a dupla codificação original, `▯` e um caractere sem glifo.
- Demais telas: sessão (03:44) e física (03:32) sem modificação desde antes da rodada 1; dados, progressão e as 10 soluções (também +/-4 px) passam. Sem cópia da versão anterior de `secret_01_rooms.py` (não rastreado) para diff textual.
- O1–O3 seguem não bloqueantes.
- **Verified:** `-m unittest tests.test_secret_01_rooms`: 15 OK.
- **Verified:** suíte completa: 306 testes, 1 falha esperada (`test_stage_specific_modules_carry_subpackage_and_filename_prefix`, tarefa 008-03).
- **Not Verified:** dificuldade, justiça e leitura na janela (AC-21, usuário).
