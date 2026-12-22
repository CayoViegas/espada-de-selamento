# QA Review — Specification `spec-001` (Re-revisão pós-atualização)

## Metadados da Revisão

- **Spec Avaliada**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Identificador**: `spec-001`
- **Título**: Refatoração Modular da Codebase para Eliminação de Arquivos Excessivamente Longos
- **Status Observado da Spec**: `Draft` *(não alterado — revisão estritamente somente leitura)*
- **Papel Executor**: `spec-reviewer` (`.agent-harness/agents/review-spec.md`)
- **Artefato de QA**: `tooling/agent-harness/qa/qa-spec-001-modular-codebase-refactoring.md`
- **Escopo desta Revisão**: Re-revisão independente completa após atualização da spec (introdução da separação raiz `assets/` e `src/` por categorias arquiteturais e identificação inequívoca de pertencimento a fase).
- **Veredito**: **Aprovada com ressalvas não bloqueantes**
- **Prontidão para Aprovação (`Approval Readiness`)**: **Pronta para aprovação (`Approval-Ready`)**
- **Questões Bloqueadoras**: **0 (nenhuma)**

---

## 1. Resumo Executivo

A versão atualizada da `spec-001` incorpora de forma consistente e sem contradições internas a nova exigência estrutural — separação raiz entre `assets/` (preparada para recursos futuros) e `src/` (organizada por categorias lógicas), preservação de `main.py` na raiz e identificação inequívoca de pertencimento a fase para cada módulo específico de fase — mantendo todas as garantias anteriores de decomposição coesa sem limite numérico fixo de linhas e preservação comportamental validada por testes automatizados.

Todas as seções obrigatórias do schema estão presentes, as referências legadas a manter `core/`, `shared/` e `stages/` na raiz foram atualizadas de forma coerente em toda a especificação, os dados factuais de `Context` conferem exatamente com o repositório atual, e todas as premissas estão classificadas sem pendências materiais em aberto.

A especificação encontra-se **pronta para aprovação explícita** (`Draft → Approved`), acompanhada de **7 ressalvas não bloqueantes** que orientam decisões de planejamento, QA e auditoria (incluindo taxonomia consistente sob `src/` em um jogo antológico sem entidades compartilhadas, resolução de imports a partir de `main.py` sem `PYTHONPATH`, precedência da spec sobre caminhos legados em `.agent-harness/skills/pygame-architecture/SKILL.md`, e limites empíricos do ambiente `venv`).

---

## 2. Validação de Schema e Consistência Interna

### 2.1 Conformidade com Seções Obrigatórias e Opcionais

| Seção | Obrigatória? | Presente? | Avaliação |
| --- | --- | --- | --- |
| `Identifier` | Sim | Sim | Válida (`spec-001`). |
| `Title` | Sim | Sim | Válida *(nota menor: destaca apenas a eliminação de arquivos longos, enquanto `Summary` e `Outcome` também abrangem a reorganização `assets/` + `src/` — não bloqueante)*. |
| `Status` | Sim | Sim | Válida (`Draft`, conforme `state-machine.md`). |
| `Summary` | Sim | Sim | Completa e alinhada à revisão (cobre `assets/`, `src/`, pertencimento a fase, decomposição modular e testes). |
| `Outcome` | Sim | Sim | 6 resultados observáveis rastreáveis aos critérios de aceitação. |
| `Acceptance Criteria` | Sim | Sim | 9 critérios numerados, claros e consistentes entre si. |
| `Assumptions` | Sim | Sim | 7 premissas explicitamente classificadas (`4 [Confirmed]`, `3 [Non-Material]`). |
| `Constraints` | Sim | Sim | 6 restrições explícitas, incluindo migração limpa sem código duplicado/órfão na raiz. |
| `Non Goals` | Sim | Sim | 6 exclusões explícitas e atualizadas para evitar conflito com `assets/` e migração para `src/`. |
| `Context` | Opcional | Sim | Precisa e verificada contra o repositório atual. |
| `Risks` | Opcional | Sim | Atualizada com o risco específico de quebra de imports na migração estrutural para `src/`. |
| `Open Questions` / `Research Required` / `Dependencies` | Opcional | Não | Ausência legítima — não há dúvidas abertas nem pesquisa bloqueante. |

**Resultado de Schema**: **Sem problemas de schema.**

### 2.2 Verificação de Contradições Internas e Consistência Factual

- **Migração `core/`, `shared/`, `stages/` → `src/`**: Verificada ponta a ponta em `Summary`, `Outcome`, `AC 1`, `AC 6`, `AC 8`, `Assumptions #2/#3/#5`, `Constraints #3/#4/#5`, `Non Goals #3` e `Risks #2`. Não restaram referências obsoletas afirmando que `core/`, `shared/` e `stages/` permaneceriam na raiz.
- **Criação de `assets/` vs. `Non Goals`**: `Outcome #1`, `AC 1`, `Assumptions #2/#5` e `Non Goals #2` são totalmente consistentes: a pasta raiz `assets/` é criada e versionada com marcador mínimo (ex.: `.gitkeep`), sem incluir nem integrar novos assets reais de arte, sprites, fontes ou áudio. Verificação do repositório confirma que **não existem hoje arquivos de mídia** (imagens, fontes ou áudio) no projeto.
- **Preservação de `main.py` na raiz vs. `README.md`**: `README.md` instrui execução direta via `python main.py` (sem mencionar caminhos internos `core/`, `shared/`, `stages/`), permanecendo compatível sem exigir edição de documentação (`Non Goals #6`).
- **Dados factuais de `Context`**: Conferidos diretamente no repositório (excluindo `venv/`, `.git/`, `__pycache__/` e artefatos de harness):
  - **30 arquivos `.py` de produção** na raiz e em `core/`, `shared/` e `stages/` — *confirmado*.
  - **0 arquivos de teste automatizado** e **0 assets de mídia** — *confirmado*.
  - `main.py`, `core/` e `shared/` compactos (até **113 linhas** em `core/engine.py`) — *confirmado*.
  - **4 arquivos acima de 1.200 linhas** (`stage_03.py`: 1.557; `stage_06.py`: 1.524; `stage_04.py`: 1.331; `stage_05.py`: 1.213) e **15 arquivos acima de 400 linhas** — *confirmado*.

**Resultado de Consistência Interna**: **Sem contradições internas.**

---

## 3. Aplicação da Política de Ambiguidade

Avaliação das seis dimensões de ambiguidade material:

| Dimensão | Ambiguidade Material? | Análise |
| --- | --- | --- |
| **Critérios de aceitação** | Não (ressalvas não bloqueantes) | A ausência de teto numérico fixo (AC 3, AC 4, AC 9) é decisão confirmada. A formulação flexível de AC 1 ("como `core`, sistemas, cenas/fases, entidades, estados e utilitários compartilhados") e AC 2 ("por meio de seu caminho e/ou nome de arquivo") evita prescrever implementação, mas permite dois estilos estruturais válidos sob `src/` (horizontal por categoria vs. híbrido/vertical por fase), exigindo decisão única e consistente no planejamento. |
| **Artefatos produzidos** | Não (ressalvas não bloqueantes) | `assets/`, `src/`, `main.py` na raiz e estrutura dedicada de testes estão claros. O nome exato da pasta de testes (ex.: `tests/`), o runner (`unittest`) e a taxonomia concreta de subpastas sob `src/` permanecem como decisões de implementação dentro das fronteiras definidas. |
| **Interfaces públicas** | Não (ressalva não bloqueante) | O ponto de entrada `main.py` e os 8 IDs de fase registrados (`lobby`, `stage_01`..`stage_06`, `secret_02`) são explicitamente preservados em AC 6. O contrato interno `BaseStage` decorre de `Non Goals #3` e `Constraints #1`. |
| **Formatos de arquivo / Estruturas de dados** | Não | Não há alteração de formatos externos ou persistência. |
| **Comportamento visível ao usuário** | Não | Preservação integral de gameplay, controles, regras, transições e apresentação visual está inequívoca em `Outcome`, AC 7, `Constraints #1` e `Non Goals #4`. |

**Resultado de Ambiguidade**: **Sem ambiguidades materiais bloqueadoras.**

---

## 4. Avaliação de Testabilidade dos Critérios de Aceitação

| Critério | Testável Objetivamente? | Análise e Pontos de Atenção |
| --- | --- | --- |
| **AC 1** — Separação estrutural entre `assets/` e `src/` | Sim | Verificável objetivamente por inspeção da árvore do repositório: existência de `assets/` (sem nova mídia), `src/` organizado em categorias lógicas claras, `main.py` funcional na raiz e ausência de diretórios legados duplicados/órfãos (`core/`, `shared/`, `stages/`) na raiz. |
| **AC 2** — Identificação inequívoca de pertencimento a fase | Sim | Verificável por inspeção de caminho/nome de cada módulo sob `src/`: todo arquivo específico de fase deve identificar explicitamente uma das 8 fases (`lobby`, `stage_01`..`stage_06`, `secret_02`) no caminho e/ou nome do arquivo, sem confundir com módulos globais/compartilhados. |
| **AC 3** — Decomposição lógica de arquivos multi-responsabilidade | Parcialmente (qualitativo por design) | Enumera alvos claros (`stage_01`..`stage_06`, `secret_02`, `lobby`, entidades, chefes, controladores) e eixos de responsabilidade. Porém, não exige registro formal de auditoria para arquivos fronteiriços (335–590 linhas), o que convém formalizar no plano/QA. |
| **AC 4** — Eliminação de monolíticos sem teto arbitrário | Parcialmente (qualitativo por design) | Coerente com a rejeição confirmada a limites numéricos. Exceções ("única responsabilidade coesa e indivisível", ex.: dados de mapa) ficam mais auditáveis quando justificadas explicitamente na entrega. |
| **AC 5** — Organização modular dos testes criados | Sim | Melhorou em relação à versão anterior ao explicitar "em estrutura dedicada de testes". Verificável por inspeção da separação por responsabilidade/fase sem arquivos monolíticos. |
| **AC 6** — Integridade de módulos e ponto de entrada | Sim | Verificável via importação limpa de `main.py` e de todos os módulos sob `src/` com `.\venv\Scripts\python.exe`, mais carregamento das 8 fases registradas. Nota prática: `main.py` inicia loop interativo `pygame` e chama `sys.exit()`, exigindo verificação headless controlada de `Engine` combinada à checagem do ponto de entrada `main.py`. |
| **AC 7** — Preservação integral do comportamento observável | Parcialmente (fronteira headless vs. manual implícita) | Como o repositório parte de 0 testes e `Non Goals #5` exclui diff pixel-a-pixel e 100% de cobertura, a evidência prática de AC 7 combina testes automatizados de caracterização/regressão (AC 8) com verificação manual interativa de fluidez/fidelidade visual (`Risks #3` / `human-verification-loop`). |
| **AC 8** — Suíte automatizada de testes de fumaça e regressão aprovada | Sim (com leve abertura de profundidade) | Critério sólido: 100% de sucesso via `.\venv\Scripts\python.exe`, cobrindo `core`, sistemas, estados e utilitários compartilhados sob `src/`, ciclo de vida e renderização offscreen das 8 fases, além de invariantes/fluxos críticos das lógicas extraídas. |
| **AC 9** — Ausência de bloqueio rígido por contagem de linhas | Sim | 100% objetivo e verificável por inspeção da suíte e configurações do repositório. |

---

## 5. Validação de Premissas, Restrições, Não-Objetivos e Riscos

### 5.1 Premissas (`Assumptions`)

1. `[Confirmed]` Sem limite numérico fixo de linhas — *válida e coerente com AC 4, AC 9 e `Non Goals #1`*.
2. `[Confirmed]` Separação explícita de `assets/` e `src/` por categorias lógicas com identificação inequívoca de fase — *válida e refletida em `Outcome`, AC 1 e AC 2*.
3. `[Confirmed]` Escopo abrange `main.py`, todo o código sob `src/` e todos os testes criados — *válida*.
4. `[Confirmed]` Refatoração/reorganização + testes automatizados sem gate de contagem de linhas — *válida*.
5. `[Non-Material]` Nomes `src/` e `assets/` (com marcador mínimo como `.gitkeep`) e `main.py` na raiz — *válida e consistente com AC 1 e `Non Goals #2`*.
6. `[Non-Material]` Testes determinísticos em modo headless usando ambiente padrão Python/`pygame-ce` — **validada na codebase**: nenhum módulo atual de `stages/` usa `pygame.display.set_mode`, `convert()`, `convert_alpha()` ou `sys.exit()`; apenas `core/engine.py` usa `pygame.display.set_mode` e `sys.exit()`, compatível com `SDL_VIDEODRIVER=dummy` e superfícies offscreen.
7. `[Non-Material]` Nenhuma nova dependência de runtime além de `requirements.txt` (`pygame-ce>=2.5.0`) e stdlib — **validada no ambiente**: `.\venv\Scripts\python.exe` (Python 3.14.4) possui instalados apenas `pip==26.0.1` e `pygame-ce==2.5.8` (**sem `pytest`**), reforçando o uso de `unittest` da biblioteca padrão sob `Constraint #6`.

### 5.2 Restrições, Não-Objetivos e Riscos

- **`Constraints`**: Claras, completas e coerentes (preservação comportamental, Windows/Python 3.10+/`pygame-ce` em `.\venv\Scripts\python.exe`, migração limpa sem código duplicado/órfão na raiz, sem fragmentação artificial, sem acoplamento circular frágil, minimização de dependências).
- **`Non Goals`**: Bem calibrados após a revisão — protegem explicitamente contra criação de mídia real em `assets/`, reescrita desnecessária da engine, mudanças de gameplay, cobertura 100%/pixel-diff e alterações fora do código Python e testes (documentação, `.agent-harness/`, `.agents/`, `venv/`).
- **`Risks`**: Cobre adequadamente os 4 riscos reais da entrega (regressões de estado mutável, quebra de imports na migração para `src/`, limites da verificação headless e excesso de fragmentação).

---

## 6. Alinhamento com `outcome-driven`

A especificação preserva excelente disciplina `outcome-driven` mesmo após incorporar requisitos estruturais:

- Define a separação estrutural (`assets/` + `src/` por categorias lógicas) e a propriedade observável de rastreabilidade por fase (AC 1 e AC 2) sem engessar prematuramente nomes exatos de todos os submódulos internos.
- Mantém mapeamento direto entre todos os itens de `Outcome` e os critérios `AC 1–AC 9`.

---

## 7. Achados Consolidados

### 7.1 Questões Bloqueadoras

Nenhuma questão bloqueadora foi encontrada.

### 7.2 Ressalvas e Recomendações Não Bloqueantes

1. **[NB-01] Taxonomia consistente sob `src/` em jogo antológico sem entidades compartilhadas (AC 1, AC 2, Restrição 4)**
   - **Observação**: Na codebase atual, **todas as entidades** (inimigos, chefes, projéteis, controlador do jogador, defesas, pedestais, módulos shifter) são específicas de uma única fase — não existem entidades compartilhadas entre gêneros. Assim, AC 1 + AC 2 admitem tanto organização horizontal sob `src/` (`src/entities/stage_04_...` ou `src/entities/stage_04/...`, `src/systems/...`, `src/scenes/...`, `src/states/...`) quanto um modelo híbrido (categorias globais em `src/` + categorias internas sob cada fase). Além disso, hoje existem três arquivos homônimos `enemies.py` (em `stage_03`, `stage_04` e `stage_06`).
   - **Recomendação**: O `spec-implementer` deve definir **uma única convenção estrutural consistente** para todas as 8 fases antes de abrir tarefas paralelas, garantindo que: (a) nenhuma pasta de categoria vazia/artificial seja criada sob `src/`; (b) todo módulo específico de fase carregue identificação inequívoca da fase no caminho e/ou nome (eliminando qualquer risco de colisão ou ambiguidade como `enemies.py` solto); e (c) continue preservado o isolamento entre fases (nenhuma fase importando módulos internos de outra fase).

2. **[NB-02] Precedência da spec sobre caminhos legados em `.agent-harness/skills/pygame-architecture/SKILL.md` (AC 1, `Non Goals #6`)**
   - **Observação**: A skill `.agent-harness/skills/pygame-architecture/SKILL.md` referencia caminhos antigos na raiz (`core/engine.py`, `shared/...`, `stages/<stage_folder>/`, `stages/base_stage.py`). Como `Non Goals #6` exclui alterações em `.agent-harness/`, essa skill permanecerá com os caminhos antigos durante a execução de `spec-001`.
   - **Recomendação**: Conforme `.agent-harness/skills/skill-assignment.md` (*Spec vs Skill*), a `spec-001` prevalece sobre a skill. O `spec-implementer` e os `task-coder`s devem registrar explicitamente esse conflito no plano/evidência, preservando as regras arquiteturais da skill (superfície virtual 640×360, isolamento entre fases, `dt` limitado, atalhos `ESC`/`R`, testabilidade headless) enquanto aplicam a nova estrutura `src/` definida pela spec sem modificar `.agent-harness/`.

3. **[NB-03] Resolução limpa de imports de `main.py` → `src/` sem `PYTHONPATH` nem instalação editável (AC 1, AC 6, Restrição 2, Restrição 3, Premissa 7)**
   - **Observação**: O projeto não possui `pyproject.toml`/`setup.py` nem instalação editável no `venv`, e é executado diretamente da raiz via `.\venv\Scripts\python.exe main.py` (conforme `README.md`).
   - **Recomendação**: Garantir que os imports de produção e de teste funcionem diretamente a partir da raiz do repositório com `.\venv\Scripts\python.exe main.py` e `.\venv\Scripts\python.exe -m unittest ...` (por exemplo, tratando `src` como pacote importável da raiz, `from src...`), evitando dependência de `PYTHONPATH` manual ou mutações frágeis de `sys.path`.

4. **[NB-04] Evidência objetiva da auditoria de arquivos fronteiriços (AC 3 e AC 4)**
   - **Observação**: Sem limite numérico fixo, arquivos intermediários entre ~335 e ~590 linhas (`lobby_stage.py`, `defenses.py`, `boss_dark_scythe.py`, `boss_citadel.py`, `citadel_map.py`, `glade_maps.py`, `stage_03_bomber/enemies.py`) ficam sujeitos a interpretação sobre decompor vs. manter coeso.
   - **Recomendação**: Manter no plano de implementação e nos artefatos de QA/auditoria um inventário explícito dos arquivos extensos auditados, registrando a justificativa de responsabilidade única para qualquer arquivo relativamente grande mantido sem subdivisão.

5. **[NB-05] Fronteira explícita de verificação para AC 7 (Headless Automatizado vs. Validação Manual)**
   - **Observação**: Como o repositório parte de 0 testes e `Non Goals #5` exclui verificação visual pixel-a-pixel e 100% de cobertura, AC 7 não pode ser provado integralmente apenas por testes pós-refatoração.
   - **Recomendação**: Na execução e na QA (`human-verification-loop`), distinguir explicitamente: (a) equivalência lógica, de estado, colisões, ciclo de vida e renderização offscreen verificada automaticamente pela suíte headless (com caracterização de comportamento antes/durante a decomposição); e (b) fluidez interativa e fidelidade visual completa em execução real de `main.py` como verificação manual do usuário.

6. **[NB-06] Ambiente `venv` sem `pytest` e validação headless de `Engine` / `main.py` (AC 6, AC 8, Premissas 6 e 7, Restrição 6)**
   - **Observação**: `.\venv\Scripts\python.exe` (Python 3.14.4) tem apenas `pip==26.0.1` e `pygame-ce==2.5.8` instalados (**sem `pytest`**). Além disso, `core/engine.py` chama `pygame.display.set_mode(...)` e `sys.exit()`.
   - **Recomendação**: Padronizar a suíte em `unittest` da biblioteca padrão (zero novas dependências) em diretório dedicado (ex.: `tests/`), usando `SDL_VIDEODRIVER=dummy` e `SDL_AUDIODRIVER=dummy` nos testes headless do motor e protegendo o encerramento de `Engine.run()` para não abortar o runner de testes.

7. **[NB-07] Critério prático de profundidade para "invariantes e fluxos críticos" (AC 8)**
   - **Observação**: O terceiro subitem de AC 8 não fixa um piso explícito de cenários por fase/módulo extraído.
   - **Recomendação**: No planejamento por fase, o `spec-implementer` deve especificar os invariantes comportamentais mínimos verificáveis de cada fase/módulo extraído (ex.: colisões, dano/vitória/derrota, estados/fases de chefes, resets limpos e atalhos `ESC`/`R`), garantindo que QA valide testes reais de regressão e não apenas smoke tests triviais.

---

## 8. Prontidão para Aprovação e Próximo Passo

- **Decisão de Prontidão**: **Pronta para aprovação (`Approval-Ready`)**.
- Todos os requisitos de validade e aprovação definidos em `.agent-harness/agents/create-spec.md` e `.agent-harness/state/state-machine.md` estão atendidos, sem bloqueadores.
- **Próximo passo recomendado**:
  - Solicitar aprovação explícita do usuário para transicionar `spec-001` de `Draft → Approved` via `/harness-spec-approve` (papel `spec-creator`), levando os itens `NB-01` a `NB-07` como diretrizes de planejamento e QA para o `spec-implementer`.
  - Opcionalmente, caso o usuário queira fixar na própria spec a escolha entre layout horizontal-por-categoria sob `src/` vs. híbrido/vertical-por-fase (`NB-01`) ou atualizar o `Title` para refletir também a reorganização `assets/` + `src/`, usar `/harness-spec-update` (papel `spec-updater`) antes da aprovação.
