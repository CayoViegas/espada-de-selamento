# Agent Harness — A Espada de Selamento (Antigravity)

Esta pasta configura um fluxo de engenharia **orientado a especificações (spec-driven)** para **A Espada de Selamento** (`Python 3.10+` + `pygame-ce`), integrado nativamente ao **Google Antigravity** (regras de workspace, skills slash-invocáveis e subagentes independentes).

Abra sempre a **raiz do repositório** (`espada-de-selamento`) no Antigravity. Todos os caminhos da harness são resolvidos a partir da raiz do projeto.

---

## Estrutura da Harness

| Caminho no projeto | Finalidade |
| :--- | :--- |
| `.agent-harness/AGENTS.md` | Bootstrap da harness, mapa de papéis e regras de fronteira e delegação. |
| `.agent-harness/agents/` | Definições dos 8 papéis especializados (`create-spec`, `review-spec`, `update-spec`, `research-spec`, `implement-spec`, `code-task`, `review-task`, `audit-spec`). |
| `.agent-harness/skills/` | Skills reutilizáveis e mapa de atribuição (`skill-assignment.md`), incluindo `python-style` e `pygame-architecture` (regras da Anthology Engine). |
| `.agent-harness/state/state-machine.md` | Ciclo de vida e transições válidas de specs, tasks e pesquisas. |
| `.agents/rules/harness.md` | Rule `always_on` do Antigravity que ativa a harness em prompts `/harness-*` ou `harness ...`. |
| `.agents/skills/harness-*/` | Skills invocáveis por `/` no chat do Antigravity. |
| `tooling/agent-harness/` | Artefatos gerados em tempo de execução (`specs/`, `plans/`, `tasks/`, `research/`, `qa/`, `audits/`, `completion/`). Criado sob demanda. |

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
O `spec-implementer` cria o plano em `tooling/agent-harness/plans/`, quebra o trabalho em tarefas pequenas em `tooling/agent-harness/tasks/` e delega pesquisa, código, QA e auditoria para subagentes independentes até produzir o relatório final em `tooling/agent-harness/completion/`.

---

## Skills Disponíveis no Antigravity

| Skill | Papel ativado | Quando usar |
| :--- | :--- | :--- |
| `/harness-spec-create` | `spec-creator` | Criar uma nova especificação orientada a resultado. |
| `/harness-spec-review` | `spec-reviewer` | Revisar uma spec existente (somente leitura) e checar prontidão. |
| `/harness-spec-update` | `spec-updater` | Aplicar revisões a uma spec existente preservando a intenção. |
| `/harness-spec-approve` | `spec-creator` | Registrar aprovação explícita e mudar o status de `Draft` para `Approved`. |
| `/harness-research` | `spec-researcher` | Investigar dúvidas técnicas com evidências antes de planejar/codar. |
| `/harness-implement` | `spec-implementer` | Orquestrar plano, tarefas, codificação, QA, auditoria e conclusão. |
| `/harness-code-task` | `task-coder` | Implementar uma tarefa específica manualmente usando TDD. |
| `/harness-review-task` | `qa-reviewer` | Revisar independentemente uma tarefa concluída e gerar relatório de QA. |
| `/harness-audit` | `spec-auditor` | Auditar toda a cadeia de artefatos e evidências de uma spec. |

---

## Delegação com Subagentes no Antigravity

O `spec-implementer` atua **apenas como coordenador**: ele não escreve código de produção, não executa QA de tarefas e não faz auditoria final.

No Antigravity, essa separação de papéis é executada nativamente com **`define_subagent`** e **`invoke_subagent`**:

- **Pesquisa** → subagente `spec-researcher`
- **Implementação de tarefa (TDD)** → subagente `task-coder`
- **Revisão independente de tarefa** → subagente `qa-reviewer`
- **Auditoria final da spec** → subagente `spec-auditor`

Se uma tarefa for rejeitada no QA (`QA → In Progress`), o orquestrador devolve os achados ao `task-coder` (via `send_message` ou nova invocação) e aciona uma nova revisão independente no `qa-reviewer`. Tarefas independentes que não tocam os mesmos arquivos podem rodar em paralelo.

Caso o spawn de subagente falhe ou não esteja disponível na sessão, o orquestrador **interrompe com um handoff explícito** indicando papel, arquivo de agente, entrada, saída esperada e qual skill `/harness-*` executar em seguida — nunca assume outro papel na mesma sessão.

---

## Convenções do Projeto e Verificação (`pygame-ce`)

A harness está calibrada para a arquitetura de **A Espada de Selamento**:

- **Arquitetura da Engine (`pygame-architecture`)**:
  - Renderização sempre na superfície virtual retrô `640x360` (`INTERNAL_WIDTH`, `INTERNAL_HEIGHT`), nunca diretamente na janela.
  - Fases isoladas herdando de `BaseStage` (`stages/base_stage.py`) e registradas em `core/engine.py`.
  - Uso dos serviços compartilhados (`core/constants.py`, `core/input_manager.py`, `core/game_state.py`, `core/scene_manager.py`, `shared/fx/`, `shared/ui/`).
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
