# Specification: Stage 07 — Caverna do Vazio (Rework Estilo EarthBound Solo)

## Identifier

`spec-005`

## Title

Stage 07 — Caverna do Vazio: Rework em RPG Solo Estilo EarthBound com Layout de Batalha Inferior

## Status

Complete

> **Revision Record (1):** Updated on 2026-12-23 per user request: nome provisório `Prece` para o comando narrativo, 3 faixas de inimigos (`fácil`, `médio`, `difícil`) com vitória automática probabilística (< 100%) apenas para fáceis, chance baixa de drop de itens, remoção de progressão de nível, Coragem baseada em valor base + itens passivos na mochila, 5 salas conectadas, descrição visível dos itens na mochila e mensagem/pista ambiental na caverna ligando a `Prece` ao chefe final.
> **Approval Record (v1):** Explicitly approved by the user on 2026-12-23 (`Draft → Approved`).
> **Implementation Started (v1):** 2026-12-23 (`Approved → In Progress`).
> **Completion Record (v1):** All 3 tasks (`task-005-01`..`03`) passed independent QA and final independent audit (`audit-spec-005-stage-07-earthbound-rework.md`) passed on 2026-12-23 (`In Progress → Complete`).
> **Revision Record (2):** Reopened to `Draft` on 2026-12-24 after playtesting by the writer and user: melhorar drasticamente o feedback passo a passo de combate (fases distintas entre ação do jogador e ataque inimigo, números/efeitos visuais claros), rebalancear inimigos (reduzir força/dano excessivo), adicionar caixa compacta com odômetro de HP perto da cabeça do inimigo, renderizar também o HP do jogador como odômetro mecânico rolante, ampliar a janela real de reação do contador rolante (ritmo bem mais lento, sem drenar enquanto o controle do jogador estiver travado em animações/mensagens, com alerta visual claro ao sofrer dano), corrigir a rotação/detecção dos inimigos no mapa (sem girar instantaneamente para o jogador) e adicionar **golpe de iniciação no mapa estilo *Persona*** (acertar pelos lados/costas = Vantagem do Jogador; acertar de frente = Combate Normal; inimigo encostar primeiro = Desvantagem do Jogador).
> **Approval Record (v2):** Explicitly approved by the user on 2026-12-24 (`Draft → Approved`).
> **Implementation Started (v2):** 2026-12-24 (`Approved → In Progress`).
> **Completion Record (v2):** Revision 2 tasks (`task-005-04`, `task-005-05`) passed independent QA and Revision 2 independent audit (`audit-spec-005-stage-07-earthbound-rework.md`) passed on 2026-12-24 (`In Progress → Complete`).
> **Revision Record (3):** Reopened to `Draft` on 2026-12-25 per user request: impedir ataque pelas costas/flanco no Chefe Final do Stage 07 — ao entrar na Sala 5 (Câmara do Chefe) enquanto o chefe ainda estiver vivo, dispara automaticamente um diálogo introdutório (editável em JSON) seguido imediatamente do início da batalha contra o chefe em iniciativa neutra (`neutral`).
> **Approval Record (v3):** Explicitly approved by the user on 2026-12-26 (`Draft → Approved`).
> **Implementation Started (v3):** 2026-12-26 (`Approved → In Progress`, Lite Tier).
> **Completion Record (v3):** Revision 3 Lite task (`task-005-06`) passed independent combined QA + Audit (`audit-spec-005-stage-07-earthbound-rework.md`) on 2026-12-26 (`In Progress → Complete`).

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
- **AC-04**: Ao sofrer dano em combate, o HP real alvo do jogador é reduzido, mas o **HP exibido** desce continuamente em tempo real por meio de um **odômetro mecânico rolante** (dígitos com rolagem visual estilo *EarthBound*) na interface inferior.
- **AC-05**: A velocidade de queda do contador rolante é calibrada **sensivelmente mais lenta para combate solo** (ex.: ~4–6 HP/s, configurável nos dados) e **pausa/não drena fatalmente enquanto o jogador estiver sem controle do menu** (durante animações ou pausas de leitura de turno), garantindo vários segundos reais de janela ativa no turno do jogador para perceber o dano, abrir a `Mochila` e se curar (ou finalizar a batalha) antes que o contador chegue a `0`.
- **AC-05a (Alerta de Dano Rolando)**: Enquanto o HP do jogador está descendo (`displayed_hp > target_hp`), o odômetro e o painel do jogador exibem **sinalização visual imediata e inequívoca** de dano em andamento (ex.: destaque/piscar âmbar ou vermelho crítico quando o dano pendente é alto/letal), evitando que o jogador continue atacando sem notar que precisa se curar.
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
- **AC-11a (Balanceamento Justo para Solo)**: Os valores de HP e dano de ataque de todos os inimigos (`fácil`, `médio`, `difícil` e `chefe`) são balanceados para uma travessia justa das 5 salas por um protagonista solo com mochila de 6 slots — sem golpes punitivos demais logo nos primeiros encontros:
  - **Fáceis**: derrotáveis em poucos golpes, causando dano leve;
  - **Médios**: combates moderados vencíveis sem esgotar a mochila;
  - **Difíceis** e **Chefe**: desafiadores e tensos, exigindo atenção ao contador rolante e uso tático de curas/itens, mas sem dano desproporcional que elimine o jogador antes de reagir.
- **AC-12 (Golpe de Iniciação estilo *Persona*, Visão Justa e Vantagem de Contato)**:
  - Os inimigos comuns no mapa seguem sua orientação de patrulha e **não viram instantaneamente para o jogador** fora do seu cone frontal de visão/alcance justo (rotação/alerta com atraso perceptível), permitindo contorná-los pelos flancos e pelas costas.
  - Durante a exploração top-down, o protagonista pode desferir um **golpe rápido de espada no mapa** (com arco visual claro na direção em que olha, estilo *Persona*) para iniciar o encontro ativamente contra inimigos comuns.
  - A iniciativa do combate contra inimigos comuns é determinada pela forma como o encontro começa:
    - **Golpe do jogador acertando o inimigo pelos lados (flancos) ou pelas costas**: inicia com **Vantagem do Jogador** (primeiro turno garantido e feedback claro de emboscada favorável);
    - **Golpe do jogador acertando o inimigo de frente**: inicia em **Combate Normal (Neutro)**;
    - **Inimigo encostando no jogador primeiro** (sem ser atingido pelo golpe do jogador antes): inicia com **Desvantagem do Jogador / Vantagem do Inimigo** (inimigo age primeiro).
- **AC-12a (Entrada na Sala do Chefe Final — Diálogo Automático sem Ataque pelas Costas)**:
  - **Não é possível** atacar o **Chefe Final** pelas costas/flancos nem obter Vantagem do Jogador por contato/golpe no mapa contra ele.
  - Assim que o jogador **entra na Sala 5 (Câmara do Chefe)** enquanto o chefe ainda estiver vivo, dispara automaticamente um **diálogo introdutório do chefe** (editável via JSON em `dialogues.json`) e, imediatamente ao encerrar esse diálogo, a batalha contra o Chefe Final começa em **iniciativa neutra (`neutral`)**.
  - Após o chefe ser derrotado, entrar novamente na Sala 5 não repete o diálogo nem reinicia a batalha, mantendo o Altar do Selo livre para interação.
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

### 7. Interface de Combate (Arte no Topo, Odômetros, Protagonista de Costas, HUD em Baixo e Feedback Claro)
- **AC-20 (Topo Livre para Arte)**: Durante todo o combate, a porção superior da tela (aprox. 65–75% superiores) permanece **livre de caixas de texto, banners de log, menus ou barras globais**, exibindo o cenário da Caverna do Vazio e a **arte do inimigo em destaque no centro-superior**, admitindo como única exceção pontual a **caixa compacta do odômetro de HP do inimigo próxima à cabeça dele** (`AC-20a`).
- **AC-20a (Odômetro de HP do Inimigo)**: O HP do inimigo é exibido em uma **caixa compacta com odômetro numérico rolante** posicionada **perto da cabeça do inimigo** (acima ou imediatamente ao lado da parte superior da arte do inimigo), rolando suavemente quando o inimigo sofre dano sem cobrir o corpo/arte principal nem invadir os cantos com banners.
- **AC-21 (Protagonista de Costas)**: O **sprite do protagonista visto de costas** é renderizado no plano inferior-central da área de cena (logo acima da barra de UI), voltado para o inimigo ao fundo, reproduzindo a composição de perspectiva da referência visual de *Fear & Hunger* adaptada para herói solo.
- **AC-22 (HUD Unificada na Parte Inferior com Odômetro do Jogador)**: Toda a interface de controle e informações do protagonista (menu de comandos, status do protagonista, odômetro rolante de HP, ícone/indicador de status ativo e caixa/faixa de mensagens de combate) fica confinada à **faixa inferior da tela**, organizada em painéis laterais claros inspirados na referência:
  - **Painel esquerdo**: lista vertical de comandos do jogador (incluindo Atacar, **`Prece`**, Mochila/Itens e Defender/Fugir);
  - **Painel direito**: identidade do protagonista, **Odômetro Mecânico Rolante de HP** (dígitos em caixas individuais com animação vertical de rolagem + barra proporcional e alerta visual quando drenando), indicador de Coragem efetiva/status ativo e área integrada para mensagens/feedback do turno e seleção de itens com suas descrições.
- **AC-22a (Feedback Claro e Cadenciado de Combate)**: Cada ação de combate (ataque do jogador, crítico `SMAAAASH!!`, erro por `vertigem_vazio`, uso de item, `Prece`, barreira do chefe, contra-ataque do inimigo, sobrevivência com `1 HP` por Coragem) é comunicada em **etapas legíveis e separadas** — nunca sobrescrevendo instantaneamente a ação do jogador com a resposta do inimigo no mesmo frame:
  - Há uma pausa curta/cadência clara entre a ação do jogador e a reação do inimigo (e confirmação visual clara do momento em que o jogador volta a ter o turno no menu);
  - Impactos, curas, críticos, erros e ataques recebidos disparam **feedback visual imediato na cena** (ex.: flash/tremor no alvo atingido, números flutuantes de dano/cura ou aviso destacado de `SMAAAASH!!` / `ERROU!` / `DANO!`) acompanhado de mensagens curtas e explícitas no painel inferior.

### 8. Coesão Temática, Dados Editáveis e Testabilidade
- **AC-23**: Todos os textos, inimigos, chefe, itens, status, diálogos e referências de assets/áudio são mantidos em português dentro do tema de *A Espada de Selamento* (Caverna do Vazio, portador da Espada de Selamento, Selos Cósmicos) e carregados de arquivos de dados legíveis e editáveis (JSON), com fallback procedural seguro caso sprites/sons externos ainda não existam.
- **AC-24**: Todas as mecânicas centrais (contador rolante de HP em tempo real com pausa fora do controle do jogador, interrupção por cura/vitória, Comando Narrativo Exclusivo `Prece` e progressão do chefe, golpe de iniciação no mapa + visão/rotação justa + vantagem de contato + vitória automática, limite da mochila e descrições, Coragem 1 HP + `SMAAAASH!!`, status excêntrico sem trava de turno, odômetros de jogador/inimigo, cadência de feedback e layout/fluxo de cena) possuem testes automatizados determinísticos executáveis em ambiente headless (`SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`).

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
- **Disciplina de UI**: Nenhum menu, painel de status do jogador, banner global ou caixa de log pode invadir a porção superior da tela reservada à arte do inimigo e ao cenário — apenas a caixa compacta do odômetro de HP do inimigo próxima à cabeça dele e indicadores visuais efêmeros de impacto (números de dano/`SMAAAASH!!`) são permitidos na área de cena.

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
