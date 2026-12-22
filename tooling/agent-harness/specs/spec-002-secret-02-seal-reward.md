# Specification

## Identifier

`spec-002`

## Title

Concessão de Selo ao Concluir o Hipercubo Fraturado (`secret_02`)

## Status

`Approved`

- **Approved By:** Usuário (aprovação explícita via `/harness-spec-approve spec-002`)
- **Approved At:** 2026-12-22

## Summary

Alterar a conclusão da fase secreta *O Hipercubo Fraturado* (`secret_02`) para que alcançar o portal de saída destrancado (com a chave coletada) conceda automaticamente um Selo no estado global do jogo, incrementando o contador de selos exibido no Santuário dos Portais (mantendo o denominador `/7`) e comunicando a conquista do selo no banner de vitória da fase.

## Context

Atualmente, ao alcançar o portal de saída do Hipercubo Fraturado com a chave coletada, a fase marca `is_level_cleared = True` e define apenas a flag `flags["secret_02_cleared"] = True`, sem registrar um selo em `GameState.collected_seals`. Como resultado, o contador `★ SELOS: X/7` no Lobby não aumenta ao concluir a fase e o banner de vitória informa apenas `"PORTAL DO HIPERCUBO ALCANÇADO!"`. Além disso, a suíte atual de testes (`tests/test_secret_02_shifter.py`) valida o comportamento legado de não incrementar `collected_seals`, o que deverá ser atualizado para refletir o novo comportamento.

## Outcome

- Alcançar o portal de saída destrancado do Hipercubo Fraturado (após coletar a chave) concede automaticamente o selo correspondente a `secret_02` no estado global do jogo, de forma idempotente (sem duplicar a contagem ao rejogar a fase).
- O contador de selos exibido no Santuário dos Portais (Lobby) reflete o selo conquistado no Hipercubo Fraturado, mantendo o denominador exibido em `/7` (`TOTAL_SEALS = 7`).
- O banner de vitória exibido ao concluir o Hipercubo Fraturado comunica explicitamente ao jogador que o selo foi conquistado, mantendo as opções de retorno ao Santuário (`ESC`) e reinício (`R`).
- A suíte de testes automatizados (`unittest`) reflete e valida o novo comportamento de concessão de selo e passa integralmente em modo headless via `.\venv\Scripts\python.exe`.

## Acceptance Criteria

1. **Concessão automática do selo no final da fase**: Quando o jogador alcança o portal de saída do Hipercubo Fraturado com a chave coletada (`has_key == True`), o jogo registra o selo de `secret_02` no estado global (`"secret_02"` presente em `game_state.collected_seals`), mantém `game_state.flags["secret_02_cleared"] == True` e incrementa `game_state.seals_collected` em 1.
2. **Portal trancado não concede selo**: Alcançar o portal de saída sem a chave coletada (`has_key == False`) não conclui a fase, não registra selo em `collected_seals` e mantém o aviso de portal trancado.
3. **Idempotência ao rejogar**: Concluir o Hipercubo Fraturado múltiplas vezes (por exemplo, via reinício `R` ou reentrada pelo Lobby) não duplica a contagem em `game_state.seals_collected`.
4. **Contador no Lobby com denominador `/7` preservado**: `GameState.TOTAL_SEALS` permanece igual a `7` e o Santuário dos Portais passa a exibir o selo do Hipercubo contabilizado no painel `★ SELOS: X/7` (além de manter a indicação visual de fase concluída no pedestal `secret_02`).
5. **Banner de vitória comunica a conquista do selo**: Ao concluir a fase, o banner de vitória exibido na tela informa claramente ao jogador que o selo foi obtido, preservando as instruções de `[ESC]` (voltar ao Santuário) e `[R]` (jogar novamente).
6. **Preservação das demais mecânicas e fases**: A movimentação, o Modo Shifter (grid 2x3 e regra de ancoragem), a coleta da chave, o comportamento do Lobby e a contagem de selos das demais fases (`stage_01` a `stage_06`) permanecem inalterados.
7. **Testes automatizados atualizados e aprovados**: Os testes automatizados em `tests/` (incluindo `tests/test_secret_02_shifter.py` e demais testes de regressão) são atualizados para validar o novo comportamento de concessão de selo, idempotência e preservação de `TOTAL_SEALS = 7`, executando com 100% de aprovação via `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` em modo headless.

## Assumptions

- `[Confirmed]` O denominador de selos exibido no Lobby permanece em `/7` (`TOTAL_SEALS = 7`), com o selo do Hipercubo Fraturado somado ao contador de selos coletados.
- `[Confirmed]` O selo é concedido automaticamente ao alcançar o portal destrancado (sem necessidade de gerar um objeto coletável separado), e o banner de vitória da fase é atualizado para confirmar a conquista do selo.
- `[Non-Material]` O identificador registrado no conjunto de selos segue a convenção das demais fases (`"secret_02"` via `game_state.collect_seal("secret_02")`).
- `[Non-Material]` O texto do banner de vitória permanece em português, coerente com o estilo visual e textual do jogo.

## Constraints

- **Escopo estritamente focado**: Alterar apenas o necessário para a concessão do selo, atualização do banner de vitória de `secret_02` e testes correspondentes.
- **Preservação da arquitetura modular**: Respeitar a estrutura atual sob `src/` (DAG acíclico, sem imports entre fases irmãs) e compatibilidade com Python 3.10+ / `pygame-ce` em `.\venv\Scripts\python.exe`.
- **Sem novas dependências**: Não adicionar bibliotecas externas ou assets de mídia.

## Non Goals

- Alterar o valor de `TOTAL_SEALS` de `7` para outro número ou criar um contador separado para selos secretos.
- Criar um novo objeto físico/coletável de selo no mapa do Hipercubo Fraturado ou alterar o layout/puzzle dos módulos 2x3.
- Implementar batalha de chefe no Hipercubo Fraturado ou modificar a concessão de selos de outras fases (`stage_01` a `stage_06`).
- Adicionar áudio, sprites novos ou sistema de persistência em disco (save/load).

## Risks

- **Quebra de teste legado de regressão**: `tests/test_secret_02_shifter.py` atualmente afirma explicitamente que concluir `secret_02` não incrementa `collected_seals`; esse teste deve ser atualizado para validar a nova regra (concessão + idempotência).
- **Legibilidade visual do banner em `640×360`**: Alterar o texto do banner de vitória requer garantir que o texto continue cabendo confortavelmente dentro do painel na resolução interna de `640×360` (validação visual final recomendável pelo usuário em `.\venv\Scripts\python.exe main.py`).
