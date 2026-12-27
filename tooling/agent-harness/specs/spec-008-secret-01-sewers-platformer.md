# Specification: Secret Stage 1 — Os Esgotos

## Identifier

`spec-008`

## Title

Plataforma de precisão sombria nos esgotos (estilo Celeste)

## Status

Complete

> **Approval Record:** Explicitly approved by the user on 2026-12-27 (`Draft → Approved`).
> **Implementation Started:** 2026-12-27 (`Approved → In Progress`), nível Full.
> **Completed:** 2026-12-27 (`QA → Complete`), após auditoria `PASS` e aprovação do usuário na janela (AC-21). Registro: `completion/completion-008-secret-01-sewers-platformer.md`.

## Summary

Criar a Secret Stage 1: 10 telas fixas de plataforma de precisão, com pulo variável, parede e dash, um final de fuga e um nono selo.

## Context

- `GAME_IDEA.txt`: "DARK 2D PLATFORMER TYPE SHIT", mapa "SEWERS". O roteirista especificou o estilo Celeste.
- O lobby já tem o portal "Secret 1: Os Esgotos", trancado.
- A parede rachada da fase 4 marca `secret_01_unlocked`, mas nada lê essa marca.

## Outcome

Quem descobre a passagem na fase 4 joga uma fase difícil e justa: cada tela ensina ou combina uma ideia, a morte custa menos de um segundo, e concluir a fase rende um selo.

## Acceptance Criteria

### Acesso e progresso
- **AC-01:** O portal da Secret 1 fica trancado até a passagem da parede rachada da fase 4 ser usada; depois, abre e leva à fase. Não há outro acesso.
- **AC-02:** `ESC` volta ao lobby. Entrar de novo recomeça da tela 1.
- **AC-03:** Concluir a fase concede o selo da Secret 1 uma única vez. O total passa a 9, o contador do lobby mostra `/9` e o portal exibe a marca de concluído.

### Movimento
- **AC-04:** Mover com `WASD` ou setas; pular com `Z` ou `Espaço`; dash com `X` ou `Shift`. `W` e `↑` miram e não pulam.
- **AC-05:** Soltar o pulo cedo resulta num pulo mais baixo que segurá-lo.
- **AC-06:** Encostado numa parede no ar, o personagem pode deslizar (queda mais lenta) e pular para longe dela.
- **AC-07:** O dash vai em 8 direções (sem direção, para a frente), vale uma vez no ar e recarrega ao tocar o chão.
- **AC-08:** O pulo ainda funciona até pelo menos 0,08 s depois de sair da beirada, e um pulo apertado até pelo menos 0,08 s antes de pousar é executado.
- **AC-09:** Ao bater a cabeça numa quina por até 4 px (coordenadas lógicas), o personagem desvia para o lado e o pulo continua.

### Morte e telas
- **AC-10:** Tocar um perigo ou cair no abismo faz o personagem reaparecer no início da mesma tela em menos de 1 s, com a tela restaurada. Não há vidas nem game over.
- **AC-11:** `R` reinicia a tela atual.
- **AC-12:** São 10 telas, cada uma visível inteira, sem rolagem. Alcançar a saída leva à próxima, que vira o ponto de reinício.
- **AC-13:** As telas seguem esta progressão:
  - 1–3: pulo, parede, dash, espinhos e água tóxica;
  - 4–6: cristais que recarregam o dash no ar;
  - 7–9: plataformas que desmoronam, combinadas com o anterior;
  - 10: fuga com o esgoto subindo, sem chefe.
- **AC-14:** Cada mecânica nova aparece primeiro num trecho em que errar é improvável ou barato.
- **AC-15:** Um teste automatizado conclui cada tela com uma sequência de comandos, provando que todas têm solução.

### Leitura e clima
- **AC-16:** O cenário é escuro, com luz em volta do personagem; perigos, plataformas, cristais e saídas continuam visíveis fora da luz.
- **AC-17:** A aparência do personagem mostra se o dash está disponível. Dash, pouso e morte têm resposta visual.
- **AC-18:** Ao concluir, uma tela mostra o total de mortes da tentativa (reinícios com `R` não contam) até o jogador confirmar; então volta ao lobby.
- **AC-19:** Os textos são em português, sem `▯`, desenhados em 1280x720.

### Verificação
- **AC-20:** A suíte completa passa, e o `README.md` descreve a fase e os controles.
- **AC-21 (verificação do usuário):** A fase é jogada até o fim na janela e a dificuldade e a resposta dos controles são aprovadas.

## Assumptions

- **[Confirmada pelo usuário]** Pulo variável, deslizar e pular na parede, dash em 8 direções e as tolerâncias; sem escalada com fôlego.
- **[Confirmada pelo usuário]** 10 telas em três blocos, final de fuga sem chefe, cenário escuro, nono selo e contador de mortes.
- **[Confirmada pelo usuário]** A tela 10 é a fuga; os três blocos ocupam as telas 1 a 9.
- **[Confirmada pelo usuário]** O acesso é só pela fase 4; sair da fase recomeça da tela 1; o progresso só existe enquanto o jogo está aberto.
- **[Confirmada pelo usuário]** Teclas do AC-04.
- **[Razoável]**  Os valores de física são ajustados até a verificação do usuário.
- **[Razoável]** Personagem, telas e visual são originais, em formas geométricas do `pygame-ce`.
- **[Razoável]** Testes que fixam o total de 8 selos são atualizados para 9.
- **[Confirmada pelo usuário]** Execução no nível Full.

## Constraints

- Sem dependências novas e sem arquivos em `assets/`.
- Módulos próprios da fase, na organização atual; o layout das telas fica separado da física, para facilitar mudanças.
- A física desta fase não altera a das demais.

## Non Goals

- Escalada com fôlego, chefe, modo assistido.
- Diálogos, cutscenes, música e efeitos sonoros.
- Salvamento em disco e controle (gamepad).
- Mudar a fase 4 além do necessário para o acesso.

## Risks

- "Gostoso de jogar" não se prova por teste. Mitigação: AC-21, com ajustes antes da conclusão.
- Telas impossíveis ou fáceis demais. Mitigação: AC-15 e a verificação do usuário.
- Testar exige passar pela fase 4 a cada abertura do jogo. Aceito pelo usuário.

## Dependencies

- `spec-007` concluída e na `main`.
