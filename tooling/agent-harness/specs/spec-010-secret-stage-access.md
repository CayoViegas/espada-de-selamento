# Specification: Novos acessos das fases secretas

## Identifier

`spec-010`

## Title

Acessos das fases secretas pelas fases 1, 3 e 6, e item na parede rachada da fase 4

## Status

Complete

> **Approval Record:** Explicitly approved by the user on 2026-12-28 (`Draft → Approved`).
> **Implementation Started:** 2026-12-28 (`Approved → In Progress`), nível Full.
> **Completed:** 2026-12-28 (`QA → Complete`), após auditoria `PASS` e aprovação do usuário na janela (AC-12). Registro: `completion/completion-010-secret-stage-access.md`.

## Summary

Cada fase secreta passa a ser descoberta em uma fase específica: Secret 1 por um poço na fase 1, Secret 2 pelas árvores escuras da fase 3, Secret 3 pelas portas da fase 6 (como hoje). A parede rachada da fase 4 passa a guardar um item de vida máxima.

## Context

- Hoje a Secret 1 sai da parede rachada da fase 4, a Secret 2 começa aberta, e a passagem da fase 3 leva ao portal da Secret 3 sem liberá-lo.
- A fase 1 é uma sequência de 5 salas que avança para o norte e não tem poço.
- A fase 3 já tem árvores estranhas que a bomba destrói.

## Outcome

Quem explora as fases 1, 3 e 6 encontra uma passagem escondida em cada uma e abre no lobby a fase secreta correspondente. Explorar a fase 4 continua valendo a pena.

## Acceptance Criteria

### Acessos
- **AC-01:** Numa nova partida, os portais das três fases secretas estão trancados.
- **AC-02:** Há um poço no ponto mais ao sul da primeira sala da fase 1. Interagir com ele leva o jogador ao lobby, ao lado do portal da Secret 1, agora aberto.
- **AC-03:** O poço é visível, não atrapalha o combate da sala e não é acionado só por passar perto.
- **AC-04:** Na fase 3, as árvores que escondem a passagem são mais escuras que as demais e se destroem com bomba. A passagem leva ao lobby, ao lado do portal da Secret 2, agora aberto.
- **AC-05:** As portas da fase 6 continuam liberando a Secret 3.
- **AC-06:** Um portal aberto continua aberto até o jogo ser fechado. Vencer a fase secreta continua concedendo o mesmo selo, e o total continua 10.

### Fase 4
- **AC-07:** A parede rachada continua quebrando como hoje e revela um item no lugar da passagem. A fase 4 não libera fase secreta.
- **AC-08:** Coletar o item aumenta a vida máxima na fase 4 de 6 para 8 e enche a vida, com aviso em português e HUD atualizado.
- **AC-09:** Depois de coletado, o bônus vale nas próximas entradas na fase 4 até o jogo ser fechado, e o item não reaparece.

### Verificação
- **AC-10:** Testes automatizados cobrem os três acessos, os portais trancados no início e o item.
- **AC-11:** A suíte completa passa, e o `README.md` descreve os acessos.
- **AC-12 (verificação do usuário):** Os acessos e o item são conferidos na janela e aprovados.

## Assumptions

- **[Confirmado]** As árvores da fase 3 continuam sendo destruídas com bomba.
- **[Confirmado]** A parede rachada da fase 4 guarda um aumento de vida máxima.
- **[Confirmado]** O aumento é de 2 pontos e vale só na fase 4, não nas outras fases.
- **[Confirmado]** O poço é acionado com `E` ou `Enter`, e está disponível desde a entrada na sala.
- **[Confirmado]** O poço e o item são formas geométricas do `pygame-ce`.

## Constraints

- Sem dependências novas e sem arquivos em `assets/`.
- Nenhuma fase importa código de outra.
- Fora os pontos acima, as fases 1, 3, 4 e 6 não mudam.

## Non Goals

- Mudar o conteúdo, o chefe ou a dificuldade das fases secretas.
- Salvar o progresso em disco.
- Centralizar os controles das fases (fica para outra spec).
- Corrigir as pendências anotadas das specs anteriores.

## Risks

- A Secret 2 deixa de abrir direto, e testá-la passa a exigir encontrar a passagem da fase 3. Mitigação: os testes automatizados abrem a fase sem passar por ela.

## Dependencies

- `spec-009` concluída e na `main`.
