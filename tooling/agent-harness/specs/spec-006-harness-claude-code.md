# Specification: Harness compatível com Claude Code e Antigravity

## Identifier

`spec-006`

## Title

Núcleo de harness neutro, com adaptadores para Claude Code e Google Antigravity

## Status

Complete

> **Approval Record:** Explicitly approved by the user on 2026-12-26 (`Draft → Approved`).
> **Implementation Started:** 2026-12-26 (`Approved → In Progress`).
> **Completion Record:** Independent QA + Audit passed (AC-01–AC-16) and AC-17 verified by the user on 2026-12-26 (`QA → Complete`).

## Summary

Fazer a agent harness funcionar no Claude Code sem deixar de funcionar no Antigravity, com as regras escritas uma única vez, e atualizar a documentação do projeto.

## Context

- A harness atual foi escrita para o Antigravity (`define_subagent`, `invoke_subagent`, `.agents/`, modelos `flash`, limitações do sandbox).
- Não há `CLAUDE.md` nem `.claude/` no repositório.
- A skill `repo-awareness` não cita a fase 7, e o `README.md` ainda a descreve como *Fear & Hunger*.

## Outcome

Os mesmos 9 comandos `/harness-*` podem ser usados nas duas ferramentas, seguindo o mesmo ciclo de vida e gravando artefatos no mesmo lugar.

## Acceptance Criteria

### Núcleo comum (`.agent-harness/`)
- **AC-01:** Nenhum arquivo do núcleo cita ferramentas, APIs ou modelos exclusivos de uma das plataformas. A delegação é descrita como "subagente independente".
- **AC-02:** `sandbox-awareness` contém só o que vale nas duas ferramentas (PowerShell 5.1, `venv`, testes sem janela, verificação humana). Limitações de sandbox de cada uma ficam no respectivo adaptador.
- **AC-03:** `repo-awareness` descreve o repositório atual, incluindo a fase 7, `data/` e os testes dela.
- **AC-04:** Permanecem sem mudança de comportamento: níveis Lite e Standard/Full, aprovação explícita (`Draft → Approved`), proibição de autoaprovação e máquina de estados.

### Adaptador do Claude Code
- **AC-05:** Um `CLAUDE.md` curto na raiz informa o que é o projeto, como rodar os testes e quando ler `.agent-harness/AGENTS.md`. Ele não carrega a harness inteira em pedidos comuns.
- **AC-06:** `.claude/skills/` contém os 9 comandos `/harness-*`, que apontam para o núcleo sem duplicar regras.
- **AC-07:** `harness-spec-approve` só pode ser acionada pelo usuário (`disable-model-invocation`).
- **AC-08:** `.claude/agents/` define os 4 papéis delegados (`spec-researcher`, `task-coder`, `qa-reviewer`, `spec-auditor`). A coordenação fica na sessão principal.

### Adaptador do Antigravity (`.agents/`)
- **AC-09:** A rule e as 9 skills continuam válidas, e o que saiu do núcleo (spawn de subagentes, escolha de modelo, sandbox) passa a estar aqui.

### Documentação
- **AC-10:** `README.md` descreve a fase 7 atual (estilo e controles, conferidos no código).
- **AC-11:** `README HARNESS.md` explica o uso nas duas ferramentas e o que é comum ou específico.
- **AC-12:** `.gitignore` ignora `.claude/settings.local.json`.

### Git
- **AC-13:** A harness orienta que agentes não fazem commit, push nem PR. Eles listam os arquivos, sugerem a mensagem em Conventional Commits e o usuário executa.

### Verificação
- **AC-14:** Todos os caminhos citados nos arquivos de instrução existem (exceto os artefatos criados sob demanda).
- **AC-15:** A suíte completa passa usando `.\venv\Scripts\python.exe` com drivers SDL `dummy`.
- **AC-16:** Uma revisão por subagente independente confirma os critérios acima.
- **AC-17 (verificação do usuário):** Os comandos aparecem numa sessão nova do Claude Code, e um `/harness-spec-review` funciona no Antigravity.

## Assumptions

- **[Razoável]** O núcleo continua em `.agent-harness/`, e os artefatos em `tooling/agent-harness/`.
- **[Razoável]** A regra de git do AC-13 vale para as duas ferramentas.
- **[Razoável]** Esta spec não segue o ciclo completo com plano e tarefas: a sessão principal implementa e um subagente independente faz QA e auditoria numa única passagem, porque a harness que seria usada é a própria coisa sendo alterada.

## Constraints

- Sem dependências novas.
- Só Markdown e configuração nativa das ferramentas.
- Artefatos antigos em `tooling/agent-harness/` não são alterados.

## Non Goals

- Alterar `src/`, `data/`, `assets/` ou `tests/`.
- Fundir, cortar ou reorganizar as skills de apoio.
- Criar scripts para sincronizar os dois adaptadores.

## Risks

- O Antigravity não pode ser testado a partir do Claude Code. Mitigação: AC-17 e mudanças mínimas em `.agents/`.
- Adaptadores podem divergir com o tempo. Mitigação: eles só apontam para o núcleo e contêm o que é específico da ferramenta.
