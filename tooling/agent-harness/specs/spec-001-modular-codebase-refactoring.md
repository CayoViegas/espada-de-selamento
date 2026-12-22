# Specification

## Identifier

`spec-001`

## Title

Refatoração Modular da Codebase para Eliminação de Arquivos Excessivamente Longos

## Status

`Approved`

- **Approved By:** Usuário (aprovação explícita via `/harness-spec-approve spec-001`)
- **Approved At:** 2026-12-22
- **Review Reference:** `tooling/agent-harness/qa/qa-spec-001-modular-codebase-refactoring.md` (veredito: `Approval-Ready`, 0 bloqueadores)

## Summary

Refatorar e reorganizar a codebase Python do projeto *A Espada de Selamento* para decompor arquivos excessivamente longos e monolíticos em módulos menores e logicamente coesos por responsabilidade — sem impor um limite numérico rígido de linhas — estruturando o repositório com separação explícita entre uma pasta dedicada para futuros assets (`assets/`) e uma pasta de código-fonte (`src/`) organizada por categorias lógicas (como `core`, sistemas, cenas/fases, entidades, estados e utilitários compartilhados), garantindo identificação inequívoca de a qual fase pertence cada arquivo específico de fase. A entrega abrange todo o código Python de produção e os arquivos de teste criados, acompanhada de uma suíte automatizada de testes de fumaça e regressão que assegure preservação integral do comportamento do jogo.

## Context

Atualmente o repositório conta com 30 arquivos Python na raiz e em `core/`, `shared/` e `stages/`, sem separação entre código-fonte e futuros assets e sem nenhuma suíte automatizada de testes. Embora os módulos de `core/`, `shared/` e `main.py` já sejam compactos (até 113 linhas), diversos arquivos em `stages/` concentram múltiplas responsabilidades e atingem grande extensão — incluindo quatro arquivos acima de 1.200 linhas (chegando a 1.557 linhas em `stages/stage_03_bomber/stage_03.py`) e quinze arquivos acima de 400 linhas.

O objetivo da refatoração não é atender a um teto arbitrário de linhas por arquivo, mas organizar o código em uma estrutura clara e escalável (separando `assets/` e `src/`), manter imediatamente identificável a fase a que cada arquivo pertence e decompor arquivos extensos por coesão lógica, garantindo via testes automatizados que o comportamento do jogo permaneça inalterado.

## Outcome

- O repositório passa a separar explicitamente uma pasta raiz dedicada a recursos futuros (`assets/`) e uma pasta raiz dedicada ao código-fonte (`src/`), organizada em categorias arquiteturais claras (como núcleo/core, sistemas, cenas/fases, entidades, estados e utilitários compartilhados), mantendo `main.py` na raiz como ponto de entrada funcional.
- Todo arquivo específico de uma fase deixa imediatamente evidente a qual fase (`lobby`, `stage_01` a `stage_06` e `secret_02`) pertence, distinguindo sem ambiguidade módulos específicos de fase de módulos globais ou compartilhados.
- Arquivos monolíticos e excessivamente longos da codebase são divididos em módulos menores, claros e coesos por responsabilidade lógica de domínio, eliminando concentração excessiva de preocupações em um único arquivo sem fragmentação artificial.
- Todo o código Python de produção (`main.py` e todo o código sob `src/`) e todos os arquivos de teste criados seguem essa organização modular e logicamente coerente.
- Uma suíte automatizada de testes de fumaça e regressão, executável localmente com `.\venv\Scripts\python.exe`, valida o núcleo/sistemas compartilhados e todas as fases (`lobby`, `stage_01` a `stage_06` e `secret_02`), confirmando que a refatoração preservou o comportamento existente.
- O jogo inicia e executa normalmente a partir de `main.py`, mantendo experiência, regras, controles, transições e apresentação visual equivalentes ao estado anterior à refatoração.

## Acceptance Criteria

1. **Separação estrutural entre `assets/` e código-fonte (`src/`)**: O repositório separa explicitamente uma pasta raiz `assets/` (preparada para recursos que ainda serão adicionados no futuro, sem incluir novos assets de mídia nesta entrega) e uma pasta raiz `src/` contendo o código-fonte organizado em categorias lógicas claras (como `core`, sistemas, cenas/fases, entidades, estados e utilitários compartilhados), mantendo `main.py` na raiz como ponto de entrada funcional e sem deixar pacotes legados duplicados ou órfãos na raiz (`core/`, `shared/`, `stages/`).
2. **Identificação inequívoca de pertencimento a fase**: Cada arquivo específico de fase (`lobby`, `stage_01` a `stage_06` e `secret_02`) identifica de forma explícita e imediata a qual fase pertence por meio de seu caminho e/ou nome de arquivo, distinguindo claramente módulos pertencentes a uma fase específica de módulos globais/compartilhados.
3. **Decomposição lógica de arquivos multi-responsabilidade**: Todos os arquivos extensos que hoje concentram múltiplas responsabilidades no código de produção — em especial as fases extensas (`stage_01` a `stage_06`, `secret_02`, `lobby`) e módulos grandes de entidades, chefes e controladores — são auditados e decompostos em módulos coesos onde cada arquivo possui uma responsabilidade de domínio claramente identificável (por exemplo, sem concentrar simultaneamente em um único arquivo extenso orquestração da cena/fase, mecânicas/sistemas, entidades/chefes, estados, renderização/HUD e dados estáticos).
4. **Eliminação observável de arquivos monolíticos sem teto arbitrário**: Não permanecem arquivos monolíticos multi-responsabilidade excessivamente longos na codebase; qualquer arquivo que permaneça relativamente extenso após a refatoração deve representar uma única responsabilidade coesa e indivisível (como dados estruturados de um mapa), e não o acúmulo de múltiplas preocupações.
5. **Organização modular dos testes criados**: Todos os arquivos de teste introduzidos seguem o mesmo princípio de separação lógica por responsabilidade/fase (em estrutura dedicada de testes), sem criar arquivos de teste monolíticos.
6. **Integridade de módulos e ponto de entrada**: Todos os módulos em `main.py` e sob `src/` podem ser importados de forma limpa no ambiente `.\venv\Scripts\python.exe`, sem erros de importação circular ou falhas de inicialização, preservando a execução normal a partir de `main.py` e o carregamento de todas as fases registradas (`lobby`, `stage_01` a `stage_06` e `secret_02`).
7. **Preservação integral do comportamento observável**: Mecânicas de gameplay, física, colisões, comportamento de inimigos e chefes, condições de vitória/derrota, reinício de fases, navegação pelo lobby, transições de cena, entrada do jogador e renderização permanecem funcionalmente equivalentes ao estado anterior à refatoração.
8. **Suíte automatizada de testes de fumaça e regressão aprovada**: Existe uma suíte de testes automatizados que executa e passa integralmente (100% de sucesso) via `.\venv\Scripts\python.exe`, cobrindo:
   - módulos do núcleo (`core`), sistemas, estados e utilitários compartilhados sob `src/`;
   - instanciação, ciclo de vida (entrada/reset, processamento de eventos, atualização de estado) e renderização offscreen de todas as fases (`lobby`, `stage_01` a `stage_06` e `secret_02`);
   - invariantes e fluxos críticos das lógicas extraídas durante a refatoração para detectar regressões comportamentais.
9. **Ausência de bloqueio rígido por contagem de linhas**: Nenhum teste, linter ou gate bloqueante baseado em limite numérico fixo de linhas por arquivo é adicionado ao repositório.

## Assumptions

- `[Confirmed]` Não existe um limite numérico fixo de linhas por arquivo; o critério de divisão é coesão lógica por responsabilidade.
- `[Confirmed]` A estrutura do repositório deve separar explicitamente uma pasta para futuros assets (`assets/`) e uma pasta para código-fonte (`src/`) organizada por categorias lógicas (core, sistemas, cenas, entidades, estados, etc.), mantendo identificação inequívoca de a qual fase pertence cada arquivo específico de fase.
- `[Confirmed]` O escopo da organização modular cobre todo o código Python de produção (`main.py` e todo o conteúdo sob `src/`) e todos os arquivos de teste criados.
- `[Confirmed]` A entrega compreende a refatoração/reorganização da codebase e a criação de testes automatizados de regressão/fumaça, sem exigir verificação automatizada de limite de linhas.
- `[Non-Material]` O diretório raiz de código-fonte utilizará o nome `src/` (convenção Python) e o diretório raiz de recursos futuros utilizará `assets/` (com marcador mínimo para versionamento enquanto estiver sem mídia, como `.gitkeep`), preservando `main.py` na raiz como ponto de entrada.
- `[Non-Material]` Os testes automatizados serão projetados para rodar de forma determinística em modo headless (sem exigir janela interativa aberta), usando os recursos padrão do ambiente Python/`pygame-ce` do projeto.
- `[Non-Material]` Nenhuma nova dependência de runtime será exigida pelo jogo além das já presentes em `requirements.txt` e na biblioteca padrão do Python.

## Constraints

- **Refatoração estritamente preservadora de comportamento**: Não introduzir novas funcionalidades, fases, mecânicas, alterações de balanceamento, mudanças visuais intencionais ou alterações de controles.
- **Compatibilidade de ambiente**: Todo o código e a suíte de testes devem funcionar em Windows com Python 3.10+ e `pygame-ce` utilizando `.\venv\Scripts\python.exe`.
- **Migração limpa sem código duplicado**: Ao reorganizar os módulos atuais (`core/`, `shared/`, `stages/`) sob `src/`, todos os imports devem ser migrados de forma consistente, sem manter cópias obsoletas ou pacotes órfãos na raiz.
- **Sem fragmentação artificial**: Módulos já pequenos e coesos (como módulos enxutos do núcleo e utilitários compartilhados) não devem ser quebrados desnecessariamente; divisões devem melhorar clareza e coesão, nunca criar micro-arquivos sem propósito claro.
- **Sem acoplamento circular frágil**: A separação em categorias e módulos sob `src/` não deve introduzir ciclos de importação que quebrem carregamento isolado ou testes.
- **Minimização de dependências**: Evitar adicionar bibliotecas externas desnecessárias tanto para produção quanto para testes.

## Non Goals

- Definir ou impor um teto numérico fixo de linhas por arquivo (ou criar scripts/testes para bloquear arquivos por contagem de linhas).
- Criar, importar ou integrar novos assets reais de arte, sprites, fontes ou áudio (a pasta `assets/` é apenas criada e preparada para uso futuro).
- Reescrever a engine do jogo, alterar o framework (`pygame-ce`) ou redesenhar a arquitetura fundamental de cenas fora do necessário para a reorganização estrutural e decomposição limpa das fases.
- Corrigir ou alterar regras de gameplay, dificuldade, arte, textos, áudio ou adicionar novos conteúdos ao jogo.
- Atingir 100% de cobertura de código ou implementar testes visuais baseados em comparação pixel-a-pixel.
- Refatorar arquivos fora do código Python do jogo e dos testes (ex.: documentação, `.agent-harness/`, `.agents/`, `venv/`).

## Risks

- **Regressões sutis em estado mutável das fases**: Módulos extensos frequentemente compartilham estado interno entre atualização, física e renderização; decomposições sem testes de regressão adequados podem alterar ordem de execução, resets ou colisões.
- **Quebra de imports durante a migração estrutural para `src/`**: Reorganizar pacotes da raiz (`core/`, `shared/`, `stages/`) para categorias sob `src/` exige atualização completa de imports e verificação de inicialização a partir de `main.py`.
- **Limites da verificação headless**: Testes automatizados validam carregamento, lógica e renderização em superfície sem erros, mas a validação final de fluidez interativa e fidelidade visual completa no jogo em execução pode requerer verificação manual do usuário.
- **Excesso de fragmentação**: Quebrar arquivos além de fronteiras naturais de domínio pode dificultar a leitura e navegação em vez de melhorá-las.
