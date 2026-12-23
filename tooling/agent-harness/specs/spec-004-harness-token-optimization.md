# Specification: Otimização de Tokens e Eliminação de Redundâncias da Harness

## Identifier

`spec-004`

## Title

Otimização da Agent Harness para Redução de Consumo de Tokens Mantendo Qualidade e Verificação Independente

## Status

Complete

> **Approval Record:** Explicitly approved by the user on 2026-12-22 (`Draft → Approved`).
> **Implementation Started:** 2026-12-22 (`Approved → In Progress`).
> **Completion Record:** Both tasks passed independent QA (`qa-task-004-01`, `qa-task-004-02`) and independent final audit (`audit-spec-004-harness-token-optimization.md`) passed on 2026-12-23 (`QA → Complete`).

## Summary

Otimizar a estrutura, as instruções e o fluxo operacional da agent harness em `.agent-harness/` e `.agents/` para reduzir significativamente o consumo de tokens — especialmente em specs pequenas, médias e revisões pontuais — eliminando redundâncias documentais, leituras repetidas de arquivos de instrução por subagentes, cerimônia desproporcional ao tamanho da mudança e reexecuções/relatórios duplicados, **sem abrir mão da separação de papéis, da verificação independente e da qualidade da entrega**.

## Context

- Nas execuções das specs anteriores (`spec-001`, `spec-002` e `spec-003`), o alto consumo de tokens em mudanças complexas (`spec-001`) era esperado, mas em specs menores (`spec-002`, revisões pontuais como `task-003-05` e tarefas individuais da `spec-003`) o custo permaneceu elevado por sobrecarga estrutural da própria harness:
  - As definições em `.agent-harness/` (~35 KB distribuídos em 29 arquivos entre `AGENTS.md`, `state-machine.md`, `skill-assignment.md`, `agents/*.md` e `skills/*/SKILL.md`) repetem regras idênticas de caminhos, fronteiras, hard stops e ciclo de vida em múltiplos arquivos.
  - Cada subagente (`task-coder`, `qa-reviewer`, `spec-auditor`) recarrega repetidamente vários documentos de bootstrap e até 9 arquivos de skill por invocação, além de reler specs/planos/relatórios longos mesmo quando atua em uma tarefa pequena.
  - A harness aplica o mesmo fluxo pesado de múltiplos artefatos e múltiplas camadas de revisão (`plan` + `task` + `qa-reviewer` por tarefa + `spec-auditor` separado + `completion`) tanto para refatorações arquiteturais grandes quanto para ajustes simples de 1 tarefa.
  - Relatórios de tarefa, QA, auditoria e conclusão tendem a repetir extensamente o mesmo conteúdo e acionar múltiplas rodadas redundantes da suíte inteira de testes em sequência.
- O objetivo é tornar a harness proporcional à complexidade real do problema, preservando seu diferencial: rigor, rastreabilidade e verificação independente.

## Outcome

A harness passa a operar de forma enxuta, sem redundâncias e escalonada por complexidade, reduzindo drasticamente o volume de tokens gastos por spec pequena/média e por revisão incremental, enquanto mantém intactas todas as garantias de qualidade: nenhum agente aprova ou verifica o próprio trabalho, toda entrega possui evidência objetiva de testes/verificação independente e todos os fluxos `/harness-*` continuam funcionando de forma previsível.

## Acceptance Criteria

### 1. Eliminação de Redundâncias e Compactação de Instruções
- **AC-01 (Fonte única de verdade para regras globais):** Regras globais de caminhos (`.agent-harness` vs. `tooling/agent-harness`), fronteiras de papel, ciclo de vida e hard stops não são mais duplicadas integralmente em múltiplos arquivos; cada definição de agente e skill contém apenas o que é específico do seu papel.
- **AC-02 (Redução mensurável do payload de instruções):** O tamanho combinado (em bytes/linhas) dos documentos de instrução carregados pela harness em `.agent-harness/` é reduzido de forma mensurável (meta mínima: **≥ 35% de redução total** em relação ao estado atual de ~35 KB), preservando 100% das regras operacionais essenciais.
- **AC-03 (Carregamento mínimo por papel e tarefa):** Cada papel e subagente carrega apenas o subconjunto estritamente necessário de instruções e skills para sua execução (evitando leitura automática de todos os arquivos de skill em toda tarefa e evitando re-leitura de documentos de referência já sintetizados no briefing do papel).

### 2. Escalonamento por Complexidade (Fluxo Proporcional ao Escopo)
- **AC-04 (Níveis explícitos de cerimônia na harness):** A harness define claramente níveis de execução proporcionais à complexidade da spec/revisão (no mínimo **Lite** para specs pequenas de 1 tarefa ou revisões pontuais, e **Standard/Full** para specs multi-tarefa ou arquiteturais complexas), com critérios objetivos de escolha definidos no fluxo do `spec-implementer` e/ou na própria spec.
- **AC-05 (Caminho enxuto para specs pequenas e revisões):** Em mudanças classificadas como **Lite** (ex.: ajuste pontual, correção de bug ou spec de 1 tarefa isolada):
  - Reduz-se o número de subagentes e artefatos intermediários redundantes (ex.: dispensar plano separado quando há 1 única tarefa e consolidar a revisão independente de QA + auditoria em uma única passagem independente de verificação/auditoria);
  - O total de invocações de subagentes para concluir a mudança cai de forma clara (ex.: de 3+ subagentes para **2 subagentes**: 1 implementador + 1 verificador/auditor independente).
- **AC-06 (Preservação do rigor para problemas complexos):** Em specs classificadas como **Standard/Full** (múltiplas tarefas, múltiplos subsistemas ou alto risco), a harness mantém planejamento explícito, execução paralela segura quando aplicável, QA independente e auditoria final alinhada aos critérios de aceitação.

### 3. Invariantes de Qualidade e Independência
- **AC-07 (Verificação independente inviolável):** Em **todos** os níveis (inclusive **Lite**), permanece estritamente proibido que o agente autor do código verifique ou aprove a própria entrega; a verificação/auditoria ocorre sempre em contexto independente.
- **AC-08 (Aprovação explícita preservada):** Specs continuam iniciando em `Draft` e exigindo aprovação explícita do usuário (`Draft → Approved`) antes da implementação.
- **AC-09 (Compatibilidade total dos comandos `/harness-*`):** Todos os 9 comandos slash existentes (`/harness-spec-create`, `/harness-spec-review`, `/harness-spec-update`, `/harness-spec-approve`, `/harness-research`, `/harness-implement`, `/harness-code-task`, `/harness-review-task`, `/harness-audit`) e a regra `.agents/rules/harness.md` continuam válidos, consistentes e apontando corretamente para os arquivos atualizados.

### 4. Eficiência em Artefatos, Testes e Delegação
- **AC-10 (Artefatos concisos e não-repetitivos):** As instruções de geração de artefatos (`plan`, `task`, `qa`, `audit`, `completion`) determinam formato compacto e orientado a delta/evidência (listas objetivas, comandos executados e resultados resumidos), proibindo copiar extensamente o texto da spec ou repetir resumos já registrados em artefatos anteriores.
- **AC-11 (Estratégia inteligente de execução de testes):** Durante tarefas intermediárias de specs multi-tarefa, os agentes executam preferencialmente os testes direcionados ao escopo da tarefa; a suíte completa do repositório é executada apenas nos marcos necessários (integração final / verificação independente final), evitando múltiplas execuções redundantes da suíte inteira para o mesmo estado de código.
- **AC-12 (Política de escolha de modelo e contexto para subagentes):** A harness define diretrizes claras para passar briefings auto-contidos e enxutos aos subagentes (evitando que cada subagente releia arquivos irrelevantes do repositório) e orienta o uso opcional de modelos mais leves quando adequado a tarefas mecânicas/simples, sem comprometer o raciocínio em tarefas complexas ou auditorias críticas.

### 5. Documentação e Validação da Própria Harness
- **AC-13 (Consistência documental verificada):** `README HARNESS.md` (se aplicável) e os arquivos em `.agent-harness/` e `.agents/` não contêm referências quebradas a arquivos, seções ou regras removidas/renomeadas.
- **AC-14 (Sem regressão no projeto do jogo):** Nenhuma funcionalidade ou teste do jogo (`src/`, `data/`, `tests/`) é quebrada; a suíte de testes existente continua passando integralmente.

## Assumptions

- **[Razoável — Escopo da Otimização]**: As otimizações atuam sobre os arquivos de definição da harness (`.agent-harness/`, `.agents/` e, se necessário, `README HARNESS.md`), sem alterar o código-fonte do jogo em `src/` nem os artefatos históricos já concluídos em `tooling/agent-harness/` (`spec-001` a `spec-003`).
- **[Razoável — Classificação Lite vs. Full]**: O nível **Lite** cobre specs/revisões de escopo pequeno (ex.: 1 tarefa, poucos arquivos, sem pesquisa arquitetural) e pode ser sobrescrito explicitamente pelo usuário (ex.: pedindo modo completo mesmo em spec pequena).
- **[Razoável — Consolidação QA + Auditoria no Modo Lite]**: No modo **Lite**, um único subagente independente executando verificação + auditoria final preserva integralmente a regra "nenhum agente verifica o próprio trabalho", eliminando a duplicidade de abrir dois subagentes distintos para inspecionar o mesmo diff pequeno.
- **[Razoável — Medição de Redução]**: A redução de tokens de instrução é validada objetivamente por contagem de bytes/linhas dos arquivos em `.agent-harness/` e `.agents/` (antes vs. depois) e por contagem de leituras/spawns exigidos nos fluxos **Lite** e **Standard/Full**.

## Constraints

- **Preservar localização canônica:** Todas as instruções permanecem sob `.agent-harness/` e `.agents/`, e todos os artefatos de execução continuam restritos a `tooling/agent-harness/`.
- **Não sacrificar garantias de segurança/qualidade:** Nunca permitir auto-aprovação de código, nunca pular verificação independente, nunca aprovar specs implicitamente e nunca permitir escrita de código de produção diretamente pelo `spec-implementer`.
- **Sem dependências externas:** Apenas arquivos Markdown/regras nativos da harness e ferramentas já disponíveis no ambiente Antigravity.
- **Preservar histórico:** Não alterar ou apagar artefatos já concluídos das specs `001`, `002` e `003`.

## Non Goals

- Alterar o motor ou as fases do jogo **A Espada de Selamento** (`src/`, `data/`, `assets/`, `tests/`).
- Criar scripts externos de automação complexos ou novos serviços/CLIs para gerenciar a harness.
- Remover a capacidade da harness de lidar com problemas grandes e complexos com múltiplas tarefas paralelas e auditoria rigorosa.
- Eliminar completamente a trilha de artefatos em `tooling/agent-harness/` (a rastreabilidade permanece, apenas mais concisa e proporcional).

## Risks

- **Compactação excessiva perder regras críticas:** Enxugar demais os arquivos de agente/skill pode causar regressão de comportamento (ex.: subagente esquecer regra de sandbox PowerShell 5.1 ou `assets/.gitkeep`). Mitigação: preservar todas as regras operacionais críticas em formato de checklist curto e denso, eliminando apenas repetição e prosa redundante.
- **Fronteira ambígua entre Lite e Full:** Se o critério para escolher **Lite** vs. **Standard/Full** for subjetivo, o orquestrador pode escolher errado. Mitigação: definir critérios objetivos e explícitos (número de tarefas, impacto arquitetural, risco, override do usuário).

## Dependencies

- Arquivos atuais da harness em `.agent-harness/`, `.agents/rules/harness.md`, `.agents/skills/harness-*/SKILL.md` e `README HARNESS.md`.
