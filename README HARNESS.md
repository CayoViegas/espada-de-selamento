# Agent Harness — A Espada de Selamento (Antigravity)

Esta pasta configura um fluxo de engenharia **orientado a especificações (spec-driven)** para **A Espada de Selamento** (`Python 3.10+` + `pygame-ce`), integrado nativamente ao **Google Antigravity** (regras de workspace, skills slash-invocáveis e subagentes independentes) e otimizado para **baixo consumo de tokens** sem abrir mão da verificação independente.

Abra sempre a **raiz do repositório** (`espada-de-selamento`) no Antigravity. Todos os caminhos da harness são resolvidos a partir da raiz do projeto.

---

## Estrutura da Harness

| Caminho no projeto | Finalidade |
| :--- | :--- |
| `.agent-harness/AGENTS.md` | Fonte única de verdade: regras globais, níveis de execução (**Lite** vs. **Standard/Full**), carregamento mínimo, mapa de papéis e fronteiras. |
| `.agent-harness/agents/` | Definições enxutas dos 8 papéis especializados (`create-spec`, `review-spec`, `update-spec`, `research-spec`, `implement-spec`, `code-task`, `review-task`, `audit-spec`). |
| `.agent-harness/skills/` | Skills reutilizáveis e mapa de atribuição mínima (`.agent-harness/skills/skill-assignment.md`), incluindo skills contextuais `python-style` e `pygame-architecture`. |
| `.agent-harness/state/state-machine.md` | Ciclo de vida e transições válidas de specs, tasks e pesquisas. |
| `.agents/rules/harness.md` | Rule `always_on` do Antigravity que ativa a harness em prompts `/harness-*` ou `harness ...`. |
| `.agents/skills/` | 9 skills invocáveis por `/` no chat do Antigravity (`harness-*/SKILL.md`). |
| `tooling/agent-harness/` | Artefatos compactos gerados em tempo de execução (`specs/`, `plans/`, `tasks/`, `research/`, `qa/`, `audits/`, `completion/`). Criado sob demanda. |

> **Nota:** Os arquivos em `.agent-harness/` são instruções operacionais (não enforcement programático). Nunca crie diretórios `specs/`, `tasks/`, `plans/`, `qa/`, `research/`, `audits/` ou `completion/` na raiz do projeto — todos os artefatos de execução ficam exclusivamente em `tooling/agent-harness/`.

---

## Fluxo de Trabalho no Antigravity

No chat do Antigravity, invoque as skills com `/` (ou envie comandos equivalentes em linguagem natural começando por `harness ...`, nunca como comando de terminal):

### 1. Criar a especificação (`Draft`)
```text
/harness-spec-create Adicionar o Stage 7 (Caverna do Vazio) integrado ao Lobby e ao GameState
```
O `spec-creator` cria a spec focada em resultado observável e critérios de aceitação em `tooling/agent-harness/specs/spec-<id>-<slug>.md` com status `Draft`.

### 2. Revisar a especificação
```text
/harness-spec-review <spec-id>
```
O `spec-reviewer` avalia completude, ambiguidade e prontidão para aprovação sem alterar a spec, registrando o relatório em `tooling/agent-harness/qa/qa-spec-<id>-<slug>.md`.

*(Se precisar ajustar algo com base na revisão, use `/harness-spec-update <spec-id> <ajustes>`.)*

### 3. Aprovar explicitamente (`Draft → Approved`)
Depois de revisar a spec, aprove explicitamente via skill ou linguagem natural:
```text
/harness-spec-approve <spec-id>
```
*(Ou: `harness spec approve <spec-id>`.)*

Nenhuma implementação começa sem aprovação explícita.

### 4. Orquestrar a implementação
```text
/harness-implement <spec-id>
```
O `spec-implementer` escolhe o nível mais leve adequado (**Lite** ou **Standard/Full**, respeitando override explícito do usuário), coordena tarefas e delega para subagentes independentes até produzir o registro de conclusão em `tooling/agent-harness/completion/`.

---

## Níveis de Execução e Otimização de Tokens

A harness escala a cerimônia conforme a complexidade da mudança, preservando sempre a regra **No-Self-Approval** (nenhum agente verifica ou aprova o próprio código):

- **Modo Lite** (`<= 1` tarefa, escopo pequeno, baixo risco, sem pesquisa — ex.: bug fix, ajuste pontual ou feature pequena):
  - Dispensa `plan-*.md` separado (escopo e ACs ficam concisos na própria tarefa).
  - Invoca apenas **2 subagentes independentes**: `task-coder` + 1 passagem independente combinada de **QA + Auditoria** (`audits/audit-spec-<id>-<slug>.md`), seguida de registro compacto de conclusão.
- **Modo Standard/Full** (múltiplas tarefas, múltiplos subsistemas, mudanças arquiteturais ou alto risco, ou quando o usuário solicitar explicitamente):
  - Mantém `plan-*.md`, `spec-researcher` opcional, execução paralela segura de tarefas com arquivos disjuntos, `qa-reviewer` por tarefa, `spec-auditor` final e relatório de conclusão.
- **Carregamento Mínimo e Briefings Auto-contidos**:
  - Cada agente/subagente carrega apenas seu arquivo de papel e o subconjunto mínimo de skills atribuídas em `.agent-harness/skills/skill-assignment.md` (`python-style` e `pygame-architecture` apenas ao editar/revisar `.py`/`src/`).
  - O orquestrador envia briefings compactos (ACs relevantes, arquivos atribuídos, caminho de saída, skills mínimas) e pode usar modelos mais leves em checagens mecânicas simples, mantendo modelos completos (`inherit`) para código complexo e auditorias críticas.
- **Artefatos Compactos (Delta / Evidência)**:
  - Planos, tarefas, QA, auditorias e conclusões usam formato enxuto em tópicos com arquivos alterados, comandos executados e veredito (`Verified` / `Not Verified`), sem colar textos inteiros da spec nem repetir resumos anteriores.
- **Testes Direcionados vs. Suíte Completa**:
  - Tarefas intermediárias executam os módulos de teste direcionados ao escopo (`.\venv\Scripts\python.exe -m unittest tests.<modulo>`); a suíte completa (`unittest discover -s tests`) roda na integração final e na verificação/auditoria independente final.

---

## Skills Disponíveis no Antigravity

| Skill | Papel ativado | Quando usar |
| :--- | :--- | :--- |
| `/harness-spec-create` | `spec-creator` | Criar uma nova especificação orientada a resultado. |
| `/harness-spec-review` | `spec-reviewer` | Revisar uma spec existente (somente leitura) e checar prontidão. |
| `/harness-spec-update` | `spec-updater` | Aplicar revisões a uma spec existente preservando a intenção. |
| `/harness-spec-approve` | `spec-creator` | Registrar aprovação explícita e mudar o status de `Draft` para `Approved`. |
| `/harness-research` | `spec-researcher` | Investigar dúvidas técnicas com evidências antes de planejar/codar. |
| `/harness-implement` | `spec-implementer` | Orquestrar execução (**Lite** ou **Standard/Full**), delegação e conclusão. |
| `/harness-code-task` | `task-coder` | Implementar uma tarefa específica manualmente usando TDD. |
| `/harness-review-task` | `qa-reviewer` | Revisar independentemente uma tarefa concluída e gerar relatório de QA. |
| `/harness-audit` | `spec-auditor` | Auditar toda a cadeia de artefatos e evidências de uma spec. |

---

## Delegação com Subagentes no Antigravity

O `spec-implementer` atua **apenas como coordenador**: ele nunca escreve código de produção, não executa QA de tarefas e não faz auditoria final.

No Antigravity, essa separação de papéis é executada nativamente com **`define_subagent`** e **`invoke_subagent`**:

- **Pesquisa** → subagente `spec-researcher`
- **Implementação de tarefa (TDD)** → subagente `task-coder`
- **Revisão independente de tarefa** → subagente `qa-reviewer` (ou passagem combinada **QA + Auditoria** no modo **Lite**)
- **Auditoria final da spec** → subagente `spec-auditor`

Se uma tarefa for rejeitada no QA (`QA → In Progress`), o orquestrador devolve os achados ao `task-coder` (via `send_message` ou nova invocação) e aciona uma nova revisão independente no `qa-reviewer`. Tarefas independentes que não tocam os mesmos arquivos podem rodar em paralelo.

Caso o spawn de subagente falhe ou não esteja disponível na sessão, o orquestrador **interrompe com um handoff explícito** indicando papel, arquivo de agente, entrada, saída esperada e qual skill `/harness-*` executar em seguida — nunca assume outro papel na mesma sessão.

---

## Convenções do Projeto e Verificação (`pygame-ce`)

A harness está calibrada para a arquitetura de **A Espada de Selamento**:

- **Arquitetura da Engine (`pygame-architecture`)**:
  - Renderização sempre na superfície virtual retrô `640x360` (`INTERNAL_WIDTH`, `INTERNAL_HEIGHT`), nunca diretamente na janela.
  - Fases isoladas herdando de `BaseStage` (`src/core/base_stage.py`) e registradas em `src/core/engine.py`.
  - Uso dos serviços compartilhados (`src/core/constants.py`, `src/core/input_manager.py`, `src/states/game_state.py`, `src/core/scene_manager.py`, `src/shared/fx/`, `src/shared/ui/`).
  - Física e temporizadores baseados em `dt` e preservação dos atalhos universais (`ESC` → Lobby, `R` → Reiniciar).
- **Testes automatizados (TDD no sandbox)**:
  - Sem novas dependências externas: prefira `unittest` da biblioteca padrão em `tests/`.
  - Execute dentro do sandbox do Antigravity no Windows PowerShell com drivers SDL headless:
    ```powershell
    $env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests
    ```
- **Verificação Humana (`human-verification-loop`)**:
  - Como o sandbox não exibe janela gráfica interativa, validações de visual, *game feel*, controles, hitboxes e 60 FPS são marcadas para verificação humana rodando localmente:
    ```powershell
    .\venv\Scripts\python.exe main.py
    ```

---

## Segurança e Manutenção

- Comandos executados no Antigravity rodam sob o sandbox configurado para o workspace (sem acesso à rede por padrão); comandos fora do sandbox pedem aprovação explícita.
- Artefatos em `tooling/agent-harness/` **não** são adicionados automaticamente ao `.gitignore` nem commitados — decida por projeto/branch se deseja versioná-los como histórico de decisões.
- `GAME_IDEA.txt` permanece ignorado pelo `.gitignore` e pode ser consultado localmente como referência de visão, sem nunca ser commitado.
- Ajuste as skills em `.agent-harness/skills/` conforme novas convenções (ex.: áudio, saves, assets) forem introduzidas no jogo.
