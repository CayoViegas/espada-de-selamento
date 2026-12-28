# Specification: Secret Stage 3 — Interior da Torre

## Identifier

`spec-009`

## Title

Escalada vertical com espada e chefe gigante no topo (inspirada na fase da cachoeira de Contra)

## Status

Complete

> **Approval Record:** Explicitly approved by the user on 2026-12-27 (`Draft → Approved`).
> **Implementation Started:** 2026-12-27 (`Approved → In Progress`), nível Full.
> **Completed:** 2026-12-27 (`QA → Complete`), após auditoria `PASS` e aprovação do usuário na janela (AC-21). Registro: `completion/completion-009-secret-03-tower-climb.md`.

## Summary

Criar a Secret Stage 3: uma subida vertical dentro da torre, só com golpes de espada, que termina numa luta contra um chefe vulnerável nas mãos e na cabeça.

## Context

- `GAME_IDEA.txt`: "SECRET STAGE 3 - side scroll", mapa "inside the tower", chefe no estilo Contra.
- Pedido: estrutura da fase 3 de Contra (subindo); o chefe apanha nas mãos e, quando a abaixa, na cabeça; o jogador usa a espada de sempre.
- O lobby já tem o portal "Secret 3: Interior da Torre", trancado. As portas abertas da fase 6 marcam `secret_03_unlocked`, mas nada lê essa marca.
- A passagem secreta da fase 3 também deixa o jogador ao lado desse portal, sem liberá-lo.

## Outcome

Quem entra na torre pela fase 6 sobe lutando, enfrenta um chefe grande cujo padrão dá para ler e aprender, e recebe um selo ao vencer.

## Acceptance Criteria

### Acesso e progresso
- **AC-01:** O portal fica trancado até a entrada pelas portas da fase 6; depois, abre e leva à fase.
- **AC-02:** `ESC` volta ao lobby. Entrar de novo recomeça do início da subida.
- **AC-03:** Vencer o chefe concede o selo da Secret 3 uma única vez. O total passa a 10 e o portal exibe a marca de concluído.

### Movimento e combate
- **AC-04:** Mover com `WASD` ou setas, pular com `Z` ou `Espaço`, golpear com `X` ou `J`. `↓` + pulo desce de uma plataforma.
- **AC-05:** A espada golpeia para os lados, para cima e, no ar, para baixo. Não há ataque à distância.
- **AC-06:** As plataformas podem ser atravessadas por baixo e sustentam por cima.

### Subida
- **AC-07:** A câmera só sobe, acompanhando o jogador. A subida tem cerca de 6 alturas de tela.
- **AC-08:** A subida tem pelo menos três ameaças que a espada resolve ou que o jogador evita: inimigos parados em plataformas, inimigos voadores e destroços que caem.
- **AC-09:** O jogador tem 6 pontos de vida e um breve período invulnerável após ser atingido. Cair abaixo da tela tira 1 ponto e devolve o jogador a uma plataforma segura.
- **AC-10:** Com a vida zerada, o jogador recomeça do último ponto de controle: o início da subida ou a entrada do chefe.
- **AC-11:** A rota pode ser percorrida sem salto às cegas.

### Chefe
- **AC-12:** No topo, a câmera para numa arena onde aparece um chefe gigante e original, com duas mãos e uma cabeça.
- **AC-13:** As mãos atacam e podem ser golpeadas quando estão ao alcance.
- **AC-14:** A cabeça só recebe dano quando abaixada ao alcance da espada e com as duas mãos já vencidas (AC-15).
- **AC-15:** Cada mão e a cabeça têm resistência própria. Mão destruída para de atacar. Vencidas as duas, a cabeça passa a abaixar com mais frequência. A cabeça é sempre a última a cair: com alguma mão de pé, ela não recebe dano, e o golpe mostra que está protegida. Sem nenhuma mão, ela passa a receber dano quando abaixa, e vencê-la derrota o chefe.
- **AC-16:** Todo ataque do chefe é anunciado antes e pode ser evitado.
- **AC-17:** Vida do jogador e do chefe ficam visíveis, e cada acerto tem resposta visual.

### Leitura e verificação
- **AC-18:** Os textos são em português, sem `▯`, desenhados em 1280x720.
- **AC-19:** Testes automatizados completam a subida e derrotam o chefe com sequências de comandos.
- **AC-20:** A suíte completa passa, e o `README.md` descreve a fase e os controles.
- **AC-21 (verificação do usuário):** A fase é jogada até o fim na janela, entrando pela fase 6, e controles, ritmo e dificuldade são aprovados.
- **AC-22:** Inimigos derrotados deixam cair um coração muito raramente. Coletado, ele devolve 1 ponto de vida, sem passar de 6.

## Assumptions

- **[Confirmado]** Vida em 6 pontos com ponto de controle no chefe, em vez da morte em um golpe de Contra.
- **[Confirmado]** É preciso derrotar também as mãos para vencer, e a cabeça é a última a cair (AC-15).
- **[Confirmado]** Décimo selo.
- **[Confirmado]** A passagem da fase 3 continua como está e não libera este portal.
- **[Confirmado]** Sem comando de teste que abra com o portal liberado.
- **[Confirmado]** Execução no nível Full.
- **[Confirmado]** Corações caem raramente dos inimigos derrotados (AC-22). Fora isso, não há itens, melhorias de arma ou vidas extras.
- **[Confirmado]** Personagem, inimigos, chefe e cenário são originais, em formas geométricas do `pygame-ce`.
- **[Confirmado]** Testes que fixam o total de 9 selos são atualizados para 10.
- **[Razoável]** A chance de um coração cair é de cerca de 5% por inimigo derrotado, ajustável na verificação.

## Constraints

- Sem dependências novas e sem arquivos em `assets/`.
- Módulos próprios da fase, sem importar código de outras fases; o layout da subida fica separado das regras.
- A física e o combate desta fase não alteram os das demais.

## Non Goals

- Armas à distância, coleta de armas e modo cooperativo.
- Música, efeitos sonoros, diálogos e cutscenes.
- Importar mapas do LDtk, salvamento em disco e gamepad.
- Corrigir as pendências das specs 007 e 008.

## Risks

- A verificação na janela exige vencer a fase 6 a cada abertura do jogo. Mitigação: os testes automatizados cobrem a fase sem passar pela 6 (AC-19).
- Só com espada, inimigos distantes frustram. Mitigação: todo inimigo pode ser alcançado ou evitado.
- Um chefe grande pode ficar ilegível na tela. Mitigação: AC-16 e a verificação do usuário.

## Dependencies

- `spec-008` concluída e na `main`.
