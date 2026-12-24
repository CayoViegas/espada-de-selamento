# Specification: Stage 07 — Caverna do Vazio (Rework Estilo EarthBound Solo)

## Identifier

`spec-005`

## Title

Stage 07 — Caverna do Vazio: Rework em RPG Solo Estilo EarthBound com Layout de Batalha Inferior

## Status

Complete

> **Revision Record (1):** Updated on 2026-12-23 per user request: nome provisório `Prece` para o comando narrativo, 3 faixas de inimigos (`fácil`, `médio`, `difícil`) com vitória automática probabilística (< 100%) apenas para fáceis, chance baixa de drop de itens, remoção de progressão de nível, Coragem baseada em valor base + itens passivos na mochila, 5 salas conectadas, descrição visível dos itens na mochila e mensagem/pista ambiental na caverna ligando a `Prece` ao chefe final.
> **Approval Record:** Explicitly approved by the user on 2026-12-23 (`Draft → Approved`).
> **Implementation Started:** 2026-12-23 (`Approved → In Progress`).
> **Completion Record:** All 3 tasks (`task-005-01`..`03`) passed independent QA and final independent audit (`audit-spec-005-stage-07-earthbound-rework.md`) passed on 2026-12-23 (`In Progress → Complete`).

## Summary

Refazer o **Stage 07 (`stage_07` — Caverna do Vazio)** substituindo as mecânicas anteriores estilo *Fear & Hunger* (`spec-003`, consideradas excessivamente complexas) por um **RPG solo por turnos estilo *EarthBound*** focado em cinco pilares objetivos: **Contador Rolante de HP** calibrado para jogo solo, **Comando Narrativo Exclusivo** (estilo *Pray*) central para o clímax contra o chefe, **Inimigos no Mapa com Vantagem de Contato e Vitória Automática**, **Mochila Pequena** como única gestão de sobrevivência, e **Coragem (*Guts*) + Status Excêntrico Seguro**. A interface de batalha adota uma composição inspirada na referência visual de *Fear & Hunger*: toda a metade/porção superior da tela fica livre de HUD para destacar a arte do inimigo e mostrar o protagonista de costas em primeiro plano, concentrando comandos, status, contador rolante e mensagens exclusivamente na faixa inferior.

## Context

- A primeira implementação do Stage 07 (`spec-003`) seguiu o estilo *Fear & Hunger* (membros amputáveis, fome, sanidade/tocha, Cara ou Coroa). Em testes/feedback de design, a fase foi avaliada como complicada demais e o direcionamento mudou para o estilo *EarthBound* adaptado para um protagonista solo.
- O Stage 07 continua integrado ao Lobby, ao `GameState` (`stage_07_cleared`, 8 Selos Cósmicos no total) e ao universo de *A Espada de Selamento* (o portador da Espada de Selamento atravessando sozinho a Caverna do Vazio até o confronto final pela conquista do 7º Selo Cósmico).
- A referência visual fornecida pelo roteirista (tela de batalha de *Fear & Hunger*) define a organização espacial desejada para o combate: inimigo em destaque ao centro-topo em cenário de caverna, protagonista visto de costas no plano inferior-central voltado ao inimigo, e uma barra inferior dividida em painéis lado a lado (menu de comandos à esquerda; status/informações à direita), sem caixas de texto no topo da tela.

## Outcome

O jogador entra no portal **Stage 7: Caverna do Vazio** pelo Lobby, explora a caverna em visão top-down encontrando inimigos visíveis no mapa (podendo atacá-los pelas costas para garantir vantagem ou vencê-los automaticamente quando muito mais fracos), gerencia uma mochila pequena de itens entre curas de emergência e dano explosivo, enfrenta combates solo tensos com contador rolante de HP reagível, críticos `SMAAAASH!!`, sobrevivência heroica com 1 HP via Coragem (*Guts*) e um status excêntrico que desorienta sem travar turnos, tudo em uma tela de batalha que valoriza a arte dos inimigos no topo e exibe o protagonista de costas acima de uma interface limpa na base da tela. Ao chegar sozinho ao final da caverna e usar o Comando Narrativo Exclusivo como peça central para derrotar o chefe do Vazio, o jogador conquista o Selo Cósmico de `stage_07` e retorna ao Lobby.

## Acceptance Criteria

### 1. Substituição do Stage 07 e Integração ao Jogo
- **AC-01**: O Stage 07 (`stage_07`) substitui o loop complexo anterior (fome, sanidade/tocha, mira cirúrgica em partes do corpo, amputação e Cara ou Coroa) pelo novo loop RPG solo estilo *EarthBound*, mantendo o pedestal ativo no Lobby (`is_ready = True`) com rótulo/descrição atualizados para refletir o novo estilo.
- **AC-02**: Ao derrotar o chefe final da Caverna do Vazio (ou concluir o encerramento da batalha final) e interagir/reivindicar o objetivo de encerramento da fase, o Selo Cósmico de `stage_07` é registrado no `GameState` (`stage_07_cleared = True`, sem duplicar contagem em repetições) e o jogador retorna ao Lobby posicionado próximo ao pedestal do Stage 07.
- **AC-03**: Derrota (quando o HP exibido pelo contador rolante atinge `0`) apresenta estado claro de fim de tentativa com opções de reiniciar o Stage 07 ou retornar ao Lobby; os atalhos universais (`ESC` para Lobby, `R` para reiniciar a fase) funcionam em todos os estados do estágio.

### 2. Pilar 1 — Contador Rolante de HP (Calibrado para Solo)
- **AC-04**: Ao sofrer dano em combate, o HP real alvo do jogador é reduzido, mas o **HP exibido** desce continuamente em tempo real por meio de um **contador rolante (odômetro)** visível na interface inferior.
- **AC-05**: A velocidade de queda do contador rolante é calibrada **mais lenta para combate solo**, garantindo janela humana reagível para o jogador navegar no menu no seu próprio turno e usar uma cura ou finalizar a batalha antes que o contador atinja `0`, preservando a urgência sem gerar mortes instantâneas inevitáveis.
- **AC-06**: Se o jogador curar HP ou vencer o combate enquanto o contador ainda está descendo (antes de atingir `0`), a queda é interrompida/revertida imediatamente — dano letal pendente não mata o jogador caso a cura ou a vitória aconteça a tempo.
- **AC-07**: O jogador só é derrotado no momento em que o valor atual do contador rolante efetivamente chega a `0`.

### 3. Pilar 2 — Comando Narrativo Exclusivo (`Prece`, estilo *Pray*)
- **AC-08**: O menu de combate inclui o botão fixo **`Prece`** (rótulo editável nos dados para eventuais ajustes futuros), ligado à história do protagonista chegando sozinho ao fim da Caverna do Vazio.
- **AC-09**: Fora da luta contra o chefe, usar **`Prece`** produz feedback narrativo claro na interface inferior e efeito temático útil/consistente (ex.: ressonância da Espada de Selamento, alívio/recuperação moderada ou eco da jornada), sem quebrar o ritmo dos combates comuns.
- **AC-10**: Na batalha contra o **Chefe Final da Caverna do Vazio**, **`Prece`** é a **peça central para derrotá-lo**: ataques comuns sozinhos não bastam para selar/finalizar o chefe (na fase decisiva ou ao longo da luta, acionar `Prece` avança estágios narrativos de carga emocional crescente que quebram a barreira/causam o golpe decisivo de selamento), culminando na derrota do chefe.
- **AC-10a (Pista Ambiental na Caverna)**: Ao menos uma das salas anteriores à Câmara do Chefe contém uma **mensagem/inscrição interativa na caverna** (ex.: runa, eco ou registro deixado na parede) que liga narrativamente a **`Prece`** ao **Chefe Final**, preparando o jogador antes do confronto sem depender de tutorial fora do universo.

### 4. Pilar 3 — Inimigos no Mapa (3 Faixas) + Vantagem de Contato + Vitória Automática
- **AC-11**: Os inimigos são **entidades visíveis** no mapa top-down das **5 salas conectadas** da Caverna do Vazio (patrulhando, vigiando ou perseguindo o jogador), sem encontros aleatórios invisíveis e sem sistema de XP/subida de nível. Os encontros distribuem-se em **três faixas de dificuldade**:
  - **Fáceis**: ameaças menores com alta chance de vitória automática;
  - **Médios**: combates por turnos balanceados padrão;
  - **Difíceis**: encontros mais desafiadores que pressionam o contador rolante e exigem uso tático da mochila.
- **AC-12 (Vantagem de Contato)**: A direção/condição do contato no mapa determina a iniciativa do combate:
  - Encostar no inimigo **pelas costas** (fora do seu campo frontal) inicia a batalha com **Vantagem do Jogador** (primeiro turno garantido e feedback claro de emboscada favorável);
  - Ser tocado pelas costas ou surpreendido pelo inimigo inicia com **Vantagem do Inimigo** (inimigo age primeiro);
  - Contato frontal padrão inicia combate neutro com ordem regular.
- **AC-13 (Vitória Automática e Drops Raros)**:
  - Ao entrar em contato com inimigos da faixa **Fácil**, há uma **chance alta, porém inferior a 100%** (configurável nos dados; ex.: ~70–85%), de resolver o encontro com **Vitória Automática** instantânea (feedback visual/textual rápido sem abrir a tela de batalha completa). Quando a chance não dispara, o combate abre normalmente; inimigos **Médios**, **Difíceis** e o **Chefe** nunca sofrem vitória automática.
  - Derrotar inimigos (em combate normal ou por vitória automática) possui uma **chance baixa** (configurável nos dados) de **dropar um item**, respeitando a interface e o limite de slots da mochila.

### 5. Pilar 4 — Mochila Pequena como Única Sobrevivência
- **AC-14**: O jogador possui uma **mochila individual de capacidade reduzida e fixa** (ex.: 6 slots, sem inventário compartilhado de grupo), acessível na exploração e no combate.
- **AC-15**: Os itens disponíveis na caverna e utilizáveis/carregáveis pela mochila cobrem o dilema logístico central entre **curas de emergência** (para estancar/reverter o contador rolante de HP), **itens de alívio de status**, **itens de dano explosivo/ofensivo** (para encerrar lutas perigosas rapidamente) e **amuletos/relíquias passivas de Coragem** (que aumentam Coragem enquanto ocupam um slot da mochila).
- **AC-16**: Ao navegar pela mochila (na exploração ou em combate), a interface exibe claramente a **descrição do item selecionado** (efeito prático, tipo e bônus passivo quando aplicável). Quando a mochila está cheia, tentar coletar um novo item no mapa (ou de drop de inimigo) informa o limite de slots e permite descartar/trocar um item ou recusar a coleta sem perda silenciosa.

### 6. Pilar 5 — Coragem (*Guts*) + Status Excêntrico Seguro
- **AC-17 (Coragem / *Guts* sem Level Up)**: O protagonista possui um valor base fixo de **Coragem (*Guts*)** — sem depender de subida de nível nem de barras temporárias complexas — que pode ser ampliado de forma simples carregando **itens/relíquias passivas de Coragem** na mochila (criando troca direta entre mais Coragem e menos espaço para consumíveis). A Coragem atua como rede de segurança heroica em combate:
  - **Sobrevivência com 1 HP**: ao sofrer um golpe mortal (que levaria o HP alvo a `0` a partir de HP > 1), há chance baseada na Coragem efetiva (base + bônus de itens na mochila) de resistir na força de vontade e fixar o HP alvo em `1`, com mensagem/feedback heroico claro;
  - **Crítico (`SMAAAASH!!`)**: ataques físicos do protagonista têm chance baseada na Coragem efetiva de disparar golpe crítico com destaque visual/textual marcante (`SMAAAASH!!`) e dano amplificado.
- **AC-18 (Status Excêntrico Seguro)**: Existe um status único temático da Caverna do Vazio (ex.: **Vertigem do Vazio** / **Ecos Invertidos**) que pode ser infligido por inimigos ou perigos da caverna e **desorienta sem travar o turno do jogador**:
  - Na exploração, inverte ou embaralha de forma previsível os controles direcionais (ex.: cima↔baixo / esquerda↔direita) com indicador visual claro;
  - Em combate, reduz a precisão ou aplica efeito excêntrico mitigável sem nunca impedir o jogador de agir (nenhum inimigo ou evento aplica paralisia total, *stun* de perda de turno ou confusão letal auto-destrutiva em combate solo).
- **AC-19**: O status excêntrico pode ser curado por item específico da mochila, ponto de recuperação ou dissipação prevista, mantendo sempre contrajogada justa.

### 7. Interface de Combate (Arte no Topo, Protagonista de Costas, HUD Exclusivamente em Baixo)
- **AC-20 (Topo Livre para Arte)**: Durante todo o combate, a porção superior da tela (aprox. 65–75% superiores) permanece **completamente livre de caixas de texto, banners de log, barras de status ou menus**, exibindo o cenário da Caverna do Vazio e a **arte do inimigo em destaque no centro-superior**.
- **AC-21 (Protagonista de Costas)**: O **sprite do protagonista visto de costas** é renderizado no plano inferior-central da área de cena (logo acima da barra de UI), voltado para o inimigo ao fundo, reproduzindo a composição de perspectiva da referência visual de *Fear & Hunger* adaptada para herói solo.
- **AC-22 (HUD Unificada na Parte Inferior)**: Toda a interface de combate (menu de comandos, status do protagonista, contador rolante de HP, ícone/indicador de status ativo e caixa/faixa de mensagens de combate) fica confinada à **faixa inferior da tela**, organizada em painéis laterais claros inspirados na referência:
  - **Painel esquerdo**: lista vertical de comandos do jogador (incluindo Atacar, **`Prece`**, Mochila/Itens e Defender/Fugir);
  - **Painel direito**: identidade do protagonista, **Contador Rolante de HP** (numérico com efeito de rolagem visível + barra proporcional), indicador de Coragem efetiva/status ativo e área integrada para mensagens/feedback do turno e seleção de itens com suas descrições.

### 8. Coesão Temática, Dados Editáveis e Testabilidade
- **AC-23**: Todos os textos, inimigos, chefe, itens, status, diálogos e referências de assets/áudio são mantidos em português dentro do tema de *A Espada de Selamento* (Caverna do Vazio, portador da Espada de Selamento, Selos Cósmicos) e carregados de arquivos de dados legíveis e editáveis (JSON), com fallback procedural seguro caso sprites/sons externos ainda não existam.
- **AC-24**: Todas as mecânicas centrais (contador rolante de HP em tempo real, interrupção por cura/vitória, Comando Narrativo Exclusivo e progressão do chefe, direção de contato + vitória automática, limite da mochila, Coragem 1 HP + `SMAAAASH!!`, status excêntrico sem trava de turno e layout/fluxo de cena) possuem testes automatizados determinísticos executáveis em ambiente headless (`SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`).

## Assumptions

- **[Razoável — Capacidade da Mochila]**: A mochila do protagonista terá **6 slots** por padrão (configurável nos dados do estágio), número enxuto o suficiente para criar tensão imediata entre curas de emergência, alívio de status, itens explosivos e relíquias passivas de Coragem numa fase solo.
- **[Confirmado (sujeito a ajuste futuro) — Nome do Comando Narrativo Exclusivo]**: O botão fixo será denominado **`Prece`** nos dados iniciais do estágio, podendo ser renomeado a qualquer momento via arquivo de dados sem alterar a lógica.
- **[Razoável — Probabilidades de Vitória Automática e Drop]**: Inimigos da faixa **Fácil** terão chance alta porém inferior a 100% de vitória automática (ex.: `75%`, opcionalmente com leve bônus se pegos pelas costas, sempre `< 100%` e configurável em JSON), e drops de itens de inimigos derrotados terão chance baixa (ex.: `15%–25%`, configurável por inimigo no JSON).
- **[Razoável — Coragem via Itens Passivos na Mochila]**: Por ser uma fase autocontida sem subida de nível, o protagonista parte com uma Coragem base fixa e pode aumentá-la mantendo itens/relíquias passivas de Coragem na mochila (sem exigir equipar/desequipar separado nem barrinha volátil de combate). Essa mecânica é orientada a dados para facilitar ajustes futuros caso outra ideia substitua ou complemente o modelo.
- **[Confirmado — Estrutura do Percurso (5 Salas)]**: A Caverna do Vazio será composta por **5 salas conectadas** (ex.: Sala 1 — Entrada e suprimentos iniciais; Sala 2 — Galeria dos Ecos com inimigos fáceis e pista/suprimento; Sala 3 — Abismo Invertido com inimigos médios, status excêntrico e item/relíquia; Sala 4 — Antecâmara do Selo com inimigo difícil e a mensagem/inscrição ligando a `Prece` ao chefe; Sala 5 — Câmara do Chefe Final / Altar do Selo).
- **[Razoável — Substituição Limpa]**: Os módulos antigos exclusivos do estilo *Fear & Hunger* em `stage_07_void_cave` serão substituídos ou simplificados para o novo modelo *EarthBound*, evitando código morto ou regras conflitantes.
- **[Razoável — Controles]**: Serão preservados os controles padrão do projeto (setas/WASD para mover e navegar menus, confirmar/interagir, cancelar/voltar, além de `ESC` e `R`).

## Constraints

- **Sem novas dependências externas**: Apenas Python 3.10+ e `pygame-ce`.
- **Preservação do restante do jogo**: Não quebrar o Lobby, `GameState`, o total de `8` Selos Cósmicos nem nenhuma outra fase (`stage_01`–`stage_06`, `secret_02`) ou seus testes.
- **Sem arquivos em `assets/`**: Manter `assets/.gitkeep` intacto; usar placeholders procedurais coerentes quando sprites/áudios referenciados em dados não existirem.
- **Determinismo em testes**: Rolagens de Coragem (*Guts*: 1 HP e `SMAAAASH!!`), precisão sob status excêntrico e comportamento de tempo do contador rolante devem aceitar injeção de aleatoriedade/seed e avanço explícito de delta-time (`dt`) para testes headless confiáveis.
- **Disciplina de UI**: Nenhuma informação de combate (mensagens, nomes, HP, menus ou banners) pode invadir a porção superior da tela reservada à arte do inimigo e ao cenário.

## Non Goals

- Manter um modo híbrido ou alternável com as mecânicas antigas de *Fear & Hunger* (amputação, fome, sanidade/tocha, Cara ou Coroa).
- Adicionar membros extras de grupo (party) — o combate e a mochila do Stage 07 são estritamente **solo**.
- Implementar sistemas longos de RPG completo (lojas complexas, dezenas de magias PSI, múltiplos capítulos ou grind extenso de níveis).
- Produzir arte final pixel-art ou trilha sonora definitiva nesta etapa (os ganchos data-driven de sprites/sons e placeholders procedurais de alta clareza visual atendem à entrega).
- Alterar outras fases do jogo ou criar editor visual (GUI) de mapas/diálogos.

## Open Questions

- *(Não bloqueante — pode ser ajustado antes de aprovar)*: O roteirista já tem um nome definitivo para o **Chefe Final da Caverna do Vazio** ou prefere manter um nome temático editável no JSON inicial?

## Risks

- **Calibração do Contador Rolante**: Se rolar rápido demais, o jogador solo morre antes de alcançar a cura no menu; se rolar devagar demais, perde o pânico característico. Mitigação: tornar a taxa de rolagem configurável em dados e validada com testes de janela de reação.
- **Legibilidade da Barra Inferior**: Concentrar menu, status com odômetro rolante e mensagens curtas de combate apenas na parte inferior da tela exige hierarquia tipográfica limpa para não truncar textos nem invadir a área do protagonista de costas.
- **Telegrafia do Comando Narrativo no Chefe**: Se o jogador não perceber que o Comando Narrativo Exclusivo é a chave contra o chefe, pode ficar preso atacando em vão. Mitigação: feedback narrativo inequívoco nas mensagens inferiores quando ataques comuns não bastarem na fase decisiva do chefe.

## Dependencies

- Infraestrutura existente do motor em `src/core/` (`BaseStage`, `SceneManager`, `InputManager`), `src/states/game_state.py`, registro do pedestal `stage_07` em `src/scenes/lobby/` e `src/entities/lobby/`, e módulos existentes do Stage 07 em `src/*/stage_07_void_cave/` (que serão refatorados/substituídos).
