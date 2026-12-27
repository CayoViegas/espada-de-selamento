# Specification: Renderização em 1280x720 e correções de legibilidade

## Identifier

`spec-007`

## Title

Desenho nativo em 1280x720 por camada de escala e correção dos problemas visuais da demo

## Status

Complete

> **Approval Record:** Explicitly approved by the user on 2026-12-26 (`Draft → Approved`).
> **Implementation Started:** 2026-12-26 (`Approved → In Progress`).
> **Completed:** 2026-12-27 (`QA → Complete`), após auditoria `PASS` e verificação do usuário (AC-16). Registro: `completion/completion-007-hd-rendering-and-legibility.md`.

## Summary

Desenhar o jogo em 1280x720 para a demo ficar menos pixelizada, mantendo a lógica em coordenadas 640x360, e corrigir os problemas vistos no teste em tela de 2026-12-26.

## Context

- O jogo desenha numa superfície de 640x360, que o motor amplia 2x para a janela padrão de 1280x720. Os textos são ampliados junto e ficam serrilhados.
- Os gráficos são formas e textos desenhados por código; não há arquivos de arte.
- A fonte padrão do `pygame-ce` não tem `↑ → ↓ ▲ ▶ ► ▼ ◄ ◆ ★`, que aparecem como `▯`.
- Pedido do roteirista: apresentar a demo em 1280x720.
- A demo serve para mostrar ao roteirista que as fases e mecânicas pedidas funcionam. As formas geométricas são provisórias e serão trocadas por pixel art feita por ele.

## Outcome

Em todas as telas, textos nítidos, curvas e diagonais mais lisas, nenhum `▯` e nenhuma informação cortada ou escondida, com a jogabilidade igual à atual.

## Acceptance Criteria

### Resolução
- **AC-01:** A imagem do jogo é desenhada numa superfície de 1280x720. Textos, círculos, linhas e polígonos são rasterizados nessa resolução, não ampliados a partir de 640x360.
- **AC-02:** A lógica (posições, velocidades, hitboxes, câmeras, tempos) continua em coordenadas 640x360.
- **AC-03:** A conversão de escala fica em um único lugar compartilhado; as fases não repetem a conta.
- **AC-04:** A composição de cada tela permanece a mesma: posições e tamanhos relativos, transparências, fades e a ordem das camadas.
- **AC-05:** Janelas redimensionadas continuam mantendo a proporção, com barras pretas.
- **AC-06:** Em execução sem janela, o desenho de um quadro de cada fase leva em média no máximo 10 ms.

### Legibilidade e correções
- **AC-07:** Nenhum texto exibido mostra `▯`. Setas, losangos e estrelas são desenhados com formas geométricas ou trocados por texto equivalente.
- **AC-08:** Um teste automatizado falha se um texto exibido usar um caractere que a fonte não tem.
- **AC-09:** No lobby, a caixa de informação não cobre o portal ativo, o jogador nem os demais portais.
- **AC-10:** Na fase 3, a faixa de escolha de rota aparece inteira e sem sobrepor outros painéis.
- **AC-11:** Na fase 7, um inimigo em perseguição contorna obstáculos em vez de ficar parado contra eles. As regras de visão e de vantagem de combate não mudam.
- **AC-12:** Na secreta 2, o texto da chave fica dentro da caixa, com margem.
- **AC-13:** Outros problemas que impeçam ler ou entender o jogo, encontrados durante a revisão das telas, são corrigidos e listados no registro de conclusão.

### Documentação e verificação
- **AC-14:** As instruções que citam desenho em 640x360 (`pygame-architecture`, `README HARNESS.md`) descrevem a nova regra.
- **AC-15:** A suíte completa passa.
- **AC-16 (verificação do usuário):** Cada fase é conferida na janela quanto a nitidez, composição, fluidez e jogabilidade.

## Assumptions

- **[Confirmada pelo usuário]** A abordagem é uma camada de escala, não a reescrita das coordenadas.
- **[Confirmada pelo usuário]** Até o roteirista enviar um asset, tudo continua em formas geométricas do `pygame-ce`, sem retoque visual além do necessário para a leitura.
- **[Razoável]** A resolução da pixel art (640x360 ampliada ou 1280x720) é definida quando chegar o primeiro asset; a camada de escala não impede nenhuma das duas.
- **[Razoável]** A fonte continua sendo a padrão do `pygame-ce`, em tamanho nativo maior.
- **[Razoável]** Testes podem ser ajustados onde dependem do tamanho da superfície, sem afrouxar o que verificam sobre jogabilidade.
- **[Razoável]** Execução no nível Standard/Full.

## Constraints

- Sem dependências novas e sem arquivos em `assets/`.
- Manter `ESC` e `R` e a organização atual de módulos.

## Non Goals

- Redesenhar personagens, cenários ou interface.
- Carregar assets, sistema de cutscenes/eventos ou guia de expansão (adiados pelo usuário para o fim do projeto).
- Mudar balanceamento, fases ou controles.
- Tela cheia, menu de opções ou escolha de resolução.

## Risks

- São muitos arquivos de desenho: uma chamada não convertida aparece pequena ou deslocada. Mitigação: converter fase por fase e conferir capturas de cada tela.
- Superfícies auxiliares, recortes e transparências podem se comportar diferente em 2x. Mitigação: tratá-los na camada compartilhada e testar.
- Quatro vezes mais pixels pode pesar. Mitigação: AC-06 e verificação de fluidez pelo usuário.

## Dependencies

- `spec-006` concluída (já na `main`).
