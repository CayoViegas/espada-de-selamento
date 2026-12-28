# A Espada de Selamento

Protótipo de jogo retrô antológico em Python 3.10+ com `pygame-ce`. Cada fase é de um gênero diferente; textos do jogador em português.

## Comandos (Windows PowerShell)
- Python roda sempre em UTF-8: defina `$env:PYTHONUTF8='1'` antes de qualquer comando Python e use `encoding='utf-8'` ao abrir arquivos em scripts.
- Jogar (verificação visual, feita pelo usuário): `.\venv\Scripts\python.exe main.py`
- Testes: `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'; .\venv\Scripts\python.exe -m unittest discover -s tests`

## Regras
- Não faça commit, push, merge nem PR. Liste os arquivos, sugira a mensagem em Conventional Commits e deixe o usuário executar.
- Mantenha `assets/.gitkeep` intocado e não adicione arquivos a `assets/`.

## Agent harness
Só em comandos `/harness-*` ou pedidos `harness ...` (linguagem natural, não é comando de terminal): leia `.agent-harness/AGENTS.md` e siga o carregamento mínimo. Artefatos ficam somente em `tooling/agent-harness/`. Em outros pedidos, ignore a harness.

No Claude Code:
- A sessão principal é o orquestrador. Os papéis delegados (`spec-researcher`, `task-coder`, `qa-reviewer`, `spec-auditor`) estão em `.claude/agents/`; chame cada um com a ferramenta Agent, pelo nome, com um briefing autocontido.
- Para devolver achados de QA ao mesmo `task-coder`, use SendMessage; cada nova revisão usa um `qa-reviewer` novo.
- A aprovação de spec é sempre do usuário: `/harness-spec-approve` ou um pedido explícito dele.
