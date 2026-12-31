# Specification: Chefe da Secret 3 mais desafiador

## Identifier

`spec-011`

## Title

Chefe do topo da torre mais rápido, com tiros da cabeça e mãos que renascem

## Status

Complete

> **Approval Record:** Explicitly approved by the user on 2026-12-29 (`Draft → Approved`).
> **Implementation Started:** 2026-12-29 (`Approved → In Progress`), nível Full.
> **Revision:** 2026-12-30, pedida pelo usuário após jogar a luta (`QA → In Progress`): mãos renascem mais fracas (AC-07) e ganham o laser (AC-15).
> **Revision 2:** 2026-12-31, pedida pelo usuário (`QA → In Progress`): a cabeça deixa de ser protegida pelas mãos (AC-16).
> **Completed:** 2026-12-31 (`QA → Complete`), após auditoria `PASS` e aprovação do usuário na janela (AC-14). Registro: `completion/completion-011-secret-03-boss-rework.md`.

## Summary

O chefe da Secret Stage 3 passa a agir mais rápido, a cabeça ganha tiros (retos e teleguiados) e as mãos derrotadas podem renascer.

## Context

Situação antes desta spec:

- Hoje só uma parte do chefe age por vez: a mão desce ou varre o chão, e a cabeça mergulha. Só o golpe machuca.
- A cabeça recebe dano apenas quando está abaixada e sem nenhuma mão viva.
- Andar de um lado para o outro em ritmo fixo, sem ler os avisos, vence o chefe em parte das tentativas.

## Outcome

A luta exige ler e reagir a mais de um tipo de ameaça e continua justa: tudo é anunciado e tem como escapar.

## Acceptance Criteria

### Ritmo
- **AC-01:** Ataques, retornos e pausas do chefe são visivelmente mais rápidos que hoje, e todo ataque continua anunciado antes.

### Tiros
- **AC-02:** A cabeça atira durante toda a luta, com mais frequência quando não há mãos vivas.
- **AC-03:** Há tiro reto, que segue a direção em que foi disparado, e tiro teleguiado, que persegue o jogador por tempo limitado e depois segue reto. Os dois têm aparências diferentes.
- **AC-04:** Todo disparo é anunciado, e um tiro que acerta tira 1 ponto de vida.
- **AC-05:** A espada destrói um tiro, e nenhum tiro permanece na tela indefinidamente.

### Mãos
- **AC-06:** Cada mão derrotada renasce sozinha depois de um tempo, com aviso, mesmo que a outra continue viva, enquanto a cabeça estiver viva.
- **AC-07:** Cada renascimento de uma mão traz metade da resistência do anterior (metade, um quarto e assim por diante), com mínimo de 1.
- **AC-08:** O renascimento se repete sem limite. O tempo até ele permite derrotar as duas mãos e ainda golpear a cabeça.
- **AC-15:** Com uma mão derrotada, a outra também pode atacar com um laser. A mira segue o jogador, para antes do disparo e só então o laser sai; um acerto tira 1 ponto de vida.
- **AC-16:** A cabeça recebe dano sempre que está abaixada ao alcance da espada, com ou sem mãos vivas. Vencê-la encerra a luta, mesmo com mãos de pé. A cabeça que acaba de acertar o jogador recolhe sem receber dano.

### Justiça e leitura
- **AC-09:** Há sempre como evitar dano, inclusive quando tiros e um golpe de mão ou cabeça acontecem juntos.
- **AC-10:** Andar de um lado para o outro em ritmo fixo, sem atacar na hora certa nem reagir aos avisos, não vence o chefe.
- **AC-11:** Reiniciar no ponto de controle restaura o chefe inteiro e remove os tiros.

### Verificação
- **AC-12:** Testes automatizados cobrem tiros e renascimento e derrotam o chefe com sequências de comandos.
- **AC-13:** A suíte completa passa, e o `README.md` descreve a luta.
- **AC-14 (verificação do usuário):** A luta é jogada na janela e a dificuldade é aprovada.

## Assumptions

- **[Confirmado]** O chefe fica mais rápido.
- **[Confirmado]** A cabeça atira, às vezes teleguiado, às vezes não.
- **[Confirmado]** Mãos derrotadas podem renascer.
- **[Confirmado]** A cabeça atira desde o começo, também com as mãos vivas.
- **[Confirmado]** A espada destrói os tiros.
- **[Confirmado]** Uma mão renasce mesmo que só ela tenha caído, e volta com resistência reduzida à metade a cada vez, com mínimo de 1.
- **[Confirmado]** Com uma mão derrotada, a outra pode atacar com um laser cuja mira segue o jogador e para antes do disparo.
- **[Confirmado]** As mãos não protegem mais a cabeça.
- **[Confirmado]** A vida da cabeça passa de 10 para 22, para a AC-10 continuar valendo sem a proteção.
- **[Razoável]** Vencer a cabeça basta; as mãos passam a ser opcionais.
- **[Confirmado]** A cabeça conserva o dano, e o renascimento não tem limite.
- **[Confirmado]** A vitória do ritmo fixo é corrigida nesta spec.
- **[Razoável]** A resistência é arredondada para cima (6, 3, 2, 1), contada por mão, e volta a 6 ao reiniciar.
- **[Razoável]** O laser se alterna com os outros ataques da mão, e a espada não o corta.
- **[Razoável]** Velocidades, tempos e cadência dos tiros são ajustáveis na verificação.
- **[Razoável]** Vida do jogador (6), ponto de controle, selo e subida não mudam.

## Constraints

- Sem dependências novas e sem arquivos em `assets/`; formas geométricas do `pygame-ce`.
- Nenhuma fase importa código de outra.
- Substitui da `spec-009` apenas o comportamento do chefe (AC-14 e AC-15 deixam de exigir as mãos derrotadas; AC-16 continua).

## Non Goals

- Mudar a subida, os inimigos comuns ou os corações.
- Novas partes ou uma nova arena para o chefe.
- Música, efeitos sonoros, diálogos e cutscenes.
- Outras pendências anotadas.

## Risks

- Tiros somados a golpes podem criar situações sem saída. Mitigação: AC-09 e testes.
- A luta completa se mostrou difícil demais na primeira verificação. Mitigação: AC-07, e o laser não pode aumentar o número de ataques (AC-09).
- A dificuldade só se julga jogando, e chegar ao chefe exige vencer a fase 6 e subir a torre.

## Dependencies

- `spec-010` concluída e na `main`.
