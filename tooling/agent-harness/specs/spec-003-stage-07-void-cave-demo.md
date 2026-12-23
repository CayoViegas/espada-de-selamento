# Specification: Stage 07 — Caverna do Vazio (Fear & Hunger Demo Foundation)

## Identifier

`spec-003`

## Title

Stage 07 — Caverna do Vazio: Demo Jogável e Base Extensível (Estilo Fear & Hunger)

## Status

Complete

> **Approval Record:** Explicitly approved by the user on 2026-12-22 (`Draft → Approved`).
> **Revision Record (1):** Updated on 2026-12-22 per user request to explicitly align all Stage 07 mechanics, terminology, items, enemies, visual identity, and shortcuts with the existing theme of *A Espada de Selamento*.
> **Implementation Started:** 2026-12-22 (`Approved → In Progress`).
> **Completion Record (v1):** All 4 initial tasks passed independent QA, final independent audit (`audit-spec-003-stage-07-void-cave-demo.md`) passed on 2026-12-22 (`QA → Complete`).
> **Revision Record (2):** Reopened to `Approved` on 2026-12-22 per user request to update the global Cosmic Seals maximum (`TOTAL_SEALS`) and Lobby HUD counter from `7` to `8` to reflect Stage 07's newly added seal alongside `stage_01`–`stage_06` and `secret_02` (AC-02).
> **Completion Record (v2):** Revision task `task-003-05` passed independent QA (`qa-task-003-05`), and Revision 2 independent audit (`audit-spec-003-stage-07-void-cave-demo.md`) passed on 2026-12-23 (`QA → Complete`).

## Summary

Implementar a demo jogável do **Stage 07 (`stage_07` — Caverna do Vazio)** integrada ao Lobby e ao estado global de selos do jogo, estabelecendo a base modular e editável por dados (mapas/salas, inimigos e partes do corpo, itens, diálogos, cenas, referências de assets visuais e pistas de áudio) para a expansão futura da fase final. A experiência concreta da demo materializa os cinco pilares indispensáveis do estilo *Fear & Hunger* — **Zero XP**, **Combate Cirúrgico**, **Dano Funcional**, **Par de Desgaste (Escassez + Pressão Ambiental)** e **Aposta Cruel Mitigável (Cara ou Coroa + Moeda da Sorte)** — além de duas interações fora do combate padrão no mapa: uma **armadilha posicionável** que mutila as pernas de um perseguidor antes da luta e uma **solução não-violenta situacional** para contornar uma ameaça sem combate.

## Context

- O projeto **A Espada de Selamento** é uma antologia em Python / `pygame-ce` na qual cada estágio representa um gênero distinto, acessado por pedestais no Lobby.
- O pedestal `stage_07` ("Stage 7: Caverna do Vazio" — "Fear & Hunger Turn-Based") já existe no Lobby em estado inativo (`is_ready = False`), e o `GameState` já rastreia `stage_07_cleared` e os Selos Cósmicos.
- Esta entrega é uma **demo jogável completa de ponta a ponta** (início, exploração, combate/evasão, vitória com conquista do Selo ou derrota com reinício/retorno ao Lobby), mas concebida desde o início para ser facilmente expandida com novos mapas, inimigos, diálogos, cenas, sprites e sons sem reescrever a lógica central.

## Outcome

O jogador consegue entrar no portal **Stage 7: Caverna do Vazio** pelo Lobby, explorar um trecho jogável da caverna em visão top-down sob pressão contínua de escassez e ambiente, interagir com itens, armadilhas e encontros sem precisar vencer combates para progredir, enfrentar (quando não evitados) batalhas por turnos com mira em partes do corpo, guarda contra ataques telegrafados, ferimentos que alteram capacidades e apostas de Cara ou Coroa mitigáveis por Moeda da Sorte, e alcançar o objetivo da demo para conquistar o Selo Cósmico de `stage_07` e retornar ao Lobby. Além disso, o conteúdo da fase (salas, encontros, inimigos/partes, itens, diálogos e mapeamento de assets/sons) é definido de forma declarativa e editável, permitindo expandir a demo até a versão final sem alterar regras centrais.

## Acceptance Criteria

### 1. Integração ao Jogo e Loop da Demo
- **AC-01**: O pedestal `stage_07` no Lobby fica ativo (`is_ready = True`), permite iniciar a cena do Stage 07 e, ao sair ou concluir a fase, retorna o jogador ao Lobby posicionado próximo ao pedestal correspondente.
- **AC-02**: O Stage 07 possui um objetivo claro e alcançável de conclusão da demo (alcançar e interagir com o Altar/Selo do Vazio no fim do percurso). Ao concluí-lo, o Selo Cósmico de `stage_07` é registrado no `GameState` (`stage_07_cleared = True`, sem duplicar contagem em repetições), e o máximo global de Selos Cósmicos exibido na HUD do Lobby é atualizado de `7` para `8` (`stage_01`–`stage_07` + `secret_02`).
- **AC-03**: A fase suporta derrota (morte por HP zerado ou colapso letal em combate/evento) com tela/estado claro de fim de tentativa oferecendo reiniciar o Stage 07 ou retornar ao Lobby, além de respeitar os atalhos universais do jogo (`ESC` para retornar ao Lobby e `R` para reiniciar a fase).
- **AC-04**: É possível concluir a demo inteira sem vencer nenhum combate (evitando, sabotando ou resolvendo ameaças de forma não-violenta), bem como vencendo ou fugindo de combates.

### 2. Pilar 1 — Zero XP (Combate como Punição, Não Recompensa)
- **AC-05**: Participar ou vencer combates **não concede XP, níveis nem melhoria permanente de atributos**.
- **AC-06**: Combates consomem recursos finitos do jogador (HP, integridade de membros, consumíveis, desgaste de turno e/ou Moedas da Sorte) e não garantem saque superior ao custo de lutar; a interface e o feedback deixam claro que lutar é um risco a ser evitado ou preparado.

### 3. Pilar 2 — Combate Cirúrgico (Partes do Corpo + Guarda contra Golpes Telegrafados)
- **AC-07**: Durante o combate por turnos, o jogador escolhe explicitamente qual **parte do corpo** do inimigo atacar (ex.: Braço/Arma, Pernas, Tronco, Cabeça), com feedback visual e textual do estado de cada parte (íntegra, danificada, destruída/decepada) e das chances/efeitos relevantes.
- **AC-08**: Destruir uma parte do corpo do inimigo altera imediatamente o comportamento dele no combate (ex.: destruir o braço armado desabilita o ataque pesado ou de decepamento associado; destruir as pernas reduz evasão/mobilidade ou expõe a cabeça/tronco).
- **AC-09**: Golpes especiais, mutiladores ou de Cara ou Coroa são **telegrafados com antecedência** (aviso claro no turno anterior ou antes da janela de decisão do jogador).
- **AC-10**: A ação **Guardar (Guard)** reduz dano recebido no turno e **anula/bloqueia completamente** ataques telegrafados de Cara ou Coroa ou efeitos mutiladores associados, premiando leitura e paciência em vez de troca cega de golpes.

### 4. Pilar 3 — Dano que Muda o que Você Consegue Fazer
- **AC-11**: O jogador está sujeito a condições funcionais além da perda simples de HP, incluindo no mínimo:
  - **Sangramento** (perda contínua de HP por turno em combate e/ou por intervalo/passos na exploração até ser estancado);
  - **Membro comprometido/decepado** (ex.: braço ferido/perdido reduz dano ou bloqueia ações pesadas/de duas mãos; pernas feridas reduzem velocidade de movimento na exploração e/ou chance de fuga em combate);
  - **Infecção** (ou estado agravante equivalente que piora se não tratado com item específico).
- **AC-12**: O HUD/menu de status exibe de forma legível as condições ativas e seus efeitos práticos, e consumíveis específicos tratam condições específicas (ex.: bandagem estanca sangramento, erva/tônico trata infecção).

### 5. Pilar 4 — Par de Desgaste (Escassez + Pressão Ambiental)
- **AC-13**: Existem dois medidores de desgaste acoplados e visíveis no HUD:
  - **Escassez / Fome**: progride durante a exploração e/ou turnos; níveis críticos aplicam penalidades reais (ex.: redução de HP efetivo máximo ou de poder de ataque) até o jogador consumir comida.
  - **Pressão Ambiental / Mente (Sanidade) & Luz**: a escuridão da Caverna do Vazio drena continuamente a Mente/Sanidade do jogador; manter uma **Tocha** acesa (recurso finito com duração limitada) reduz ou interrompe esse dreno, enquanto Mente baixa impõe penalidades claras (ex.: distorção visual/alucinação ou desvantagem em combate).
- **AC-14**: Os suprimentos no mapa da demo (comida, tochas, bandagens, tônicos, Moedas da Sorte, armadilha, isca) são finitos e posicionados para criar dilemas reais de uso (como consumir comida para aliviar a fome versus usá-la para distrair uma fera).

### 6. Pilar 5 — Aposta Cruel Mitigável (Cara ou Coroa + Moeda da Sorte)
- **AC-15**: Situações de alto risco (como ataques letais/especiais não defendidos em combate e pelo menos um evento/baú/altar de risco no mapa) acionam uma mecânica interativa de **Cara ou Coroa**, na qual o jogador escolhe Cara ou Coroa e observa o resultado com clareza visual.
- **AC-16**: Antes de lançar a moeda, se o jogador possuir pelo menos uma **Moeda da Sorte**, pode optar por gastá-la para lançar **duas moedas simultaneamente**, vencendo a aposta se qualquer uma corresponder à escolha feita.
- **AC-17**: A aposta cruel em combate é mitigável por preparo e decisão: usar **Guardar** no turno telegrafado evita o Cara ou Coroa, destruir a parte do corpo responsável remove o ataque, e contornar/sabotar o inimigo fora de combate evita a luta.

### 7. Interações Fora do Combate Padrão no Mapa
- **AC-18 (Armadilha Posicionável)**: O jogador pode coletar e posicionar uma **Armadilha de Urso** no chão durante a exploração top-down. Quando um inimigo perseguidor pisa na armadilha armada, ela dispara no mapa com feedback visual/sonoro, **arranca/destrói as pernas do perseguidor antes mesmo da luta começar**, reduz sua mobilidade na exploração e faz com que, caso o combate seja iniciado depois, o inimigo já comece a batalha com as pernas destruídas e dano prévio aplicado.
- **AC-19 (Solução Não-Violenta Situacional)**: O mapa da demo inclui pelo menos uma ameaça contornável de forma não-violenta fora do combate padrão — suportando distração por item no mapa (ex.: arremessar comida/isca para atrair uma fera para fora da passagem) e/ou resolução por diálogo ramificado (ex.: enganar, barganhar ou pacificar um inimigo inteligente), permitindo atravessar a área sem iniciar batalha.

### 8. Base Editável e Extensível para o Jogo Final
- **AC-20**: Os conteúdos da fase — definição de salas/mapa e objetos interativos, catálogo de inimigos e suas partes do corpo/habilidades, catálogo de itens, árvores de diálogo/eventos e manifestos de assets visuais e sons — são carregados a partir de arquivos de dados legíveis e editáveis (ex.: JSON sob diretório de conteúdo do estágio), sem exigir alteração na lógica central para adicionar/editar textos, atributos, encontros ou salas.
- **AC-21**: Quando sprites, tilesets ou arquivos de áudio ainda não existirem nos caminhos configurados pelos dados, a fase renderiza placeholders procedurais coerentes e executa sem falhas (fallback seguro para ausência de áudio/imagem), garantindo que substituir ou adicionar arquivos reais de arte e som funcione sem quebrar a demo.
- **AC-22**: A lógica central de exploração, combate cirúrgico, condições, desgaste, Cara ou Coroa, armadilhas e resoluções não-violentas possui cobertura de testes automatizados executáveis em ambiente headless (compatível com a suíte de testes existente do projeto).

### 9. Coesão Temática com *A Espada de Selamento*
- **AC-23**: Todas as mecânicas dos 5 pilares, itens, condições, inimigos, interações no mapa e diálogos devem ser apresentados dentro do tema, vocabulário e identidade visual já estabelecidos em *A Espada de Selamento* (o portador da **Espada de Selamento** descendo à **Caverna do Vazio** em busca do **7º Selo Cósmico**):
  - O protagonista empunha a **Espada de Selamento** (inclusive refletindo no combate cirúrgico e na restrição funcional caso um braço seja comprometido);
  - A pressão ambiental e as aflições dialogam com a temática do **Vazio / Selamento** (ex.: escuridão opressiva da Caverna do Vazio mitigada por **Tocha / Chama Rúnica**, **Corrupção/Infecção do Vazio** tratável por item purificador, **Sangramento** tratável por atadura, **Fome** por provisões de viagem);
  - Inimigos, armadilhas, moedas e interações não-violentas pertencem à fantasia sombria/cósmica da Caverna do Vazio (ex.: perseguidor/fera corrompida pelo Vazio, guardião/adepto inteligente das sombras, **Armadilha de Garra/Urso**, **Moeda da Sorte**, **Altar do Selo Cósmico**), mantendo a paleta retrô e o tom das fases anteriores em português.

## Assumptions

- **[Razoável — Escopo da Demo]**: A demo do Stage 07 será composta por um pequeno conjunto conectado de salas/corredores da Caverna do Vazio (por exemplo, 3 a 4 áreas: Entrada/Suprimentos, Corredor do Perseguidor para a Armadilha de Urso, Câmara de Ameaça para a Solução Não-Violenta e Câmara do Selo), suficientemente curto para demonstração rápida e suficiente para exercer todos os 5 pilares.
- **[Razoável — Solução Não-Violenta na Demo]**: A demo incluirá a interação de **distração por isca/comida** (ex.: fera patrulhando) **e** uma interação de **diálogo ramificado** (ex.: habitante/guardião inteligente enganável), ou ao menos uma delas em cena com a estrutura de dados já pronta para ambas. (Caso o usuário prefira restringir a demo a apenas uma das duas na prática, isso pode ser ajustado antes da aprovação.)
- **[Razoável — Formato de Dados]**: Arquivos JSON padrão (biblioteca nativa `json` do Python) serão usados para dados editáveis de salas, inimigos, itens, diálogos e referências de assets/sons, evitando dependências externas adicionais.
- **[Razoável — Controles e Resolução]**: O Stage 07 seguirá a resolução interna, o loop de cena (`BaseStage`) e o mapeamento de controles já usados nas demais fases do projeto (movimento direcional/WASD, confirmar/interagir, atacar/menu, cancelar/voltar), garantindo consistência no teclado.
- **[Razoável — Perspectiva de Combate]**: A exploração ocorre em visão top-down (com suporte a sprite de costas/direcional conforme o estilo do jogo), enquanto o combate por turnos apresenta a silhueta/partes do inimigo de forma clara para seleção cirúrgica de membros e leitura de telegrafia.

## Constraints

- **Sem novas dependências externas**: Usar apenas Python 3.10+ e `pygame-ce` (já presentes no projeto).
- **Compatibilidade com o Lobby e `GameState`**: Não quebrar nenhuma fase existente (`stage_01` a `stage_06`, `secret_02`) nem os testes existentes.
- **Execução determinística / testável**: Mecânicas probabilísticas (Cara ou Coroa, acertos, efeitos de status) devem permitir injeção de aleatoriedade/seed nos testes automatizados para verificação confiável.
- **Fallback sem assets externos**: A demo deve rodar integralmente sem exigir arquivos PNG/WAV/OGG pré-existentes, mas já preparada para carregá-los quando declarados nos dados e presentes em `assets/`.
- **Separação conteúdo vs. motor da fase**: Diálogos, textos, atributos de partes do corpo, itens, layout de salas e mapeamento de assets/sons devem ser editáveis via arquivos de dados, não espalhados de forma rígida no código.
- **Identidade temática consistente**: Não destoar da identidade retrô dark-fantasy/cósmica de *A Espada de Selamento* (portador da Espada de Selamento, Caverna do Vazio, Selos Cósmicos, paleta do jogo, idioma português e atalhos universais `ESC`/`R`).

## Non Goals

- Implementar a campanha completa do Stage 07 com dezenas de salas, múltiplos chefes ou múltiplos finais narrativos (escopo atual é a **demo jogável** como base expansível).
- Criar um editor gráfico (GUI) dedicado para mapas ou diálogos (edição direta dos arquivos de dados é suficiente nesta etapa).
- Produzir pacote final de arte pixel-art completa, trilha sonora composta ou dublagem (placeholders procedurais + ganchos de carregamento de assets/sons atendem à demo).
- Alterar regras de progressão ou mecânicas das fases `stage_01` a `stage_06`, `secret_01`, `secret_02`, `secret_03` ou do True Final Stage.
- Adicionar sistema de salvamento em disco multi-slot global para o jogo inteiro.

## Risks

- **Escopo excessivo na primeira iteração**: Combinar exploração top-down, combate cirúrgico por turnos, inventário/condições, dois medidores de desgaste, Cara ou Coroa, armadilhas, diálogo e camada data-driven em um único estágio pode inflar complexidade se a demo tentar incluir muitos inimigos ou salas. Mitigação: manter a demo enxuta (2–3 encontros distintos, 3–4 salas) enquanto mantém as estruturas de dados limpas e extensíveis.
- **Legibilidade da interface na resolução interna**: O jogo usa resolução interna compacta; exibir partes do corpo, condições funcionais, fome, sanidade/tocha e avisos telegrafados exige hierarquia visual clara para não poluir a tela.
- **Balanceamento frustrante vs. justo**: Sem telegrafia óbvia e feedback claro das consequências, o estilo *Fear & Hunger* pode parecer arbitrário em vez de cruel-porém-mitigável.

## Dependencies

- Infraestrutura existente do motor em `src/core/` (`BaseStage`, `SceneManager`, `InputManager`), `src/states/game_state.py` e registro de pedestais/transições do Lobby em `src/scenes/lobby/` e `src/entities/lobby/`.
