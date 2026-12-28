# QA 009-04: Cena, visual, lobby, selo e README

**Resultado: PASS** (com achados menores, sem bloqueio) | ACs: 01-03, 17-20

## Verified
- Suíte completa headless (`unittest discover -s tests`): 381 testes, OK.
- AC-01: só `stage_06_combat.py` marca `secret_03_unlocked`; a passagem da fase 3 marca apenas `stage_03_secret_warp` e não libera. Portal trancado exibe `[Trancado]` (captura).
- AC-02: `ESC` troca para o lobby; reentrar cria nova `Session` (início, 6 de vida). Tecla de pulo/golpe segurada vinda do lobby é ignorada até soltar.
- AC-03: duas vitórias no mesmo `GameState` resultam em 1 selo (`set`); total 10 no HUD do lobby e na tela final; portal marca concluído. Sem outra ocorrência de total 9 em `src/`, `tests/` e README.
- AC-17: barras de vida do jogador, mãos e cabeça; flash branco, partículas e tremor nos acertos.
- AC-18: textos da cena desenhados em todo o percurso, em português; nenhum glifo ausente (`↓` é polígono). Capturas 1280x720 sem sobreposição que impeça a leitura.
- AC-19: subida e chefe vencidos só por eventos de tecla.
- AC-20: README descreve acesso, controles, vida, chefe e saída, conforme o código.
- Robustez: 2 partidas completas desenhadas (20 combinações de ataque/fase/mãos, além da queda) e 8 rodadas de entrada aleatória com `dt` variado, 16 reinícios: sem exceções.
- Desempenho de `draw` (dummy, escala 2): subida média 1,6 ms; arena 1,8 ms; vitória 3,6 ms; pico isolado 16 ms (primeiro quadro).
- `R` na arena: vida 6 e chefe inteiro (10/6/6), sem vantagem acumulável; sem efeito na tela de vitória.

## Achados (menores)
1. **"PROTEGIDA! Derrote as mãos" dura 0,15 s** (`FLASH_STEPS = 18`; `secret_03_boss_renderer.py`, `draw_head`). O texto é praticamente ilegível em jogo. AC-15 ainda é atendido pelo anel, partículas, cadeado e HUD "Cabeça protegida". Sugestão: manter o texto por cerca de 1 s.
2. **Cabeça dourada sem poder apanhar:** após um mergulho que atinge o jogador (`connected`), no começo do retorno `head_vulnerable` continua verdadeiro; contorno dourado ("aberta") aparece, mas o golpe é ignorado sem resposta. Reproduzido (fase `return`, base 293). As mãos não têm o problema (`draw_boss` considera `connected`).
3. **`R` não foi pedido pela spec** (segue o padrão do repositório). Não consta no HUD, só no README; na subida, um toque acidental volta ao início, sem confirmação.
4. **Golpe/pulo segurado durante `R` ou morte** conta como novo aperto: `Session.restart` zera `player` antes de `_place`, então `jump_was_held`/`attack_was_held` se perdem (`secret_03_session.py`, arquivo da tarefa 009-02). Verificado com `X`; efeito pequeno.

Observação fora do escopo: o painel do lobby mostra "Gênero: Contra Boss Battle" (texto anterior a esta tarefa, mesmo padrão dos demais portais).

## Not Verified
- AC-21 (usuário): jogo na janela entrando pela fase 6; controles, ritmo, animações e dificuldade.

## Re-revisão das correções (achados 1-4)

**Veredito: PASS** (sem regressão, sem achados bloqueantes)

### Verified
- Suíte completa headless (`unittest discover -s tests`): 385 testes, OK.
- Achado 1: aviso "PROTEGIDA" permanece cerca de 1 s (`PROTECTED_TIME`; presente em 0,8 s, ausente em 1,3 s). Capturas 1280x720 com a cabeça baixa, junto à parede e no alto: texto legível, dentro das paredes, sem sobrepor cabeça, coroa ou HUD.
- Achado 2: cabeça com `connected` não recebe contorno nem núcleo dourado (teste por pixels).
- Achado 3: "R: reiniciar" aparece na dica da subida, sem colidir com vida nem "Subida %" (captura).
- Achado 4: pulo e golpe segurados através de `R`, morte e queda não disparam de novo; soltar e apertar volta a pular e golpear (sonda própria).

### Observação (menor, só por leitura de código, não exige correção)
- O banner é desenhado depois do chefe e na mesma faixa do aviso quando a cabeça está no alto; só haveria sobreposição se os dois coincidissem com a cabeça no alto, onde a espada normalmente não a alcança.

### Not Verified
- AC-21 (usuário): permanece pendente (jogo na janela).
