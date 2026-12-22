# Research Artifact — `research-001`

## Identifier

`research-001`

## Title

Auditoria Arquitetural da Codebase, Taxonomia `src/` + `assets/` + `tests/`, Mapa de Decomposição Modular e Viabilidade de Testes Headless

## Status

`Complete`

- **Target Spec**: `tooling/agent-harness/specs/spec-001-modular-codebase-refactoring.md`
- **Requested By**: `spec-implementer`
- **Completed By**: `spec-researcher`

---

## Request

Investigar integralmente os 30 arquivos Python existentes no repositório (*A Espada de Selamento*) para responder com evidências concretas do código:

1. **Inventário completo da codebase e mapa de acoplamento**: arquivos, contagem de linhas, classes, interfaces públicas, imports e dependências cruzadas (incluindo contratos de flags entre fases e o Lobby).
2. **Taxonomia alvo (`src/`, `assets/`, `tests/`) e convenção inequívoca de identificação de fase**: satisfazendo AC 1 e AC 2 da `spec-001`, rodando nativamente com `.\venv\Scripts\python.exe main.py` sem `PYTHONPATH` manual, sem pastas vazias artificiais e habilitando tarefas paralelas por fase nas Ondas 2–3 sem conflito de arquivos.
3. **Mapa lógico de decomposição por arquivo extenso**: separação por coesão de domínio para todos os arquivos multi-responsabilidade, com justificativa explícita para módulos coesos de responsabilidade única que devem permanecer íntegros (AC 3 e AC 4).
4. **Viabilidade de testes headless e invariantes críticos por fase**: verificação em runtime real com `.\venv\Scripts\python.exe` + `SDL_VIDEODRIVER=dummy` + `SDL_AUDIODRIVER=dummy`, além dos invariantes de fumaça e regressão para `core`, `shared` e todas as 8 fases (AC 5 e AC 8).

---

## Context

- Ambiente verificado na sandbox: Windows PowerShell 5.1, `.\venv\Scripts\python.exe` rodando **Python 3.14.4** com **pygame-ce 2.5.8 (SDL 2.32.10)**.
- Dependências externas declaradas em `requirements.txt`: apenas `pygame-ce>=2.5.0`. A biblioteca padrão `unittest` está disponível sem dependências adicionais.
- Atualmente existem **30 arquivos `.py`** (totalizando **13.599 linhas**): `main.py` (1), `core/` (5), `shared/` (2) e `stages/` (22, incluindo `stages/base_stage.py` e `stages/stage_06_tower_defense/__init__.py`). Não existem diretórios `src/`, `assets/` nem `tests/`.

---

## Findings

### 1. Inventário Completo da Codebase e Mapa de Acoplamento (30 Arquivos)

#### 1.1 Núcleo, Ponto de Entrada e Utilitários Compartilhados (9 arquivos, 485 linhas)

| Arquivo Atual | Linhas | Classes / Funções Principais | Dependências Internas | Papel Atual |
|---|---:|---|---|---|
| `main.py` | 12 | `main()` | `core.engine.Engine` | Entry point raiz |
| `core/constants.py` | 34 | Constantes de resolução (`640x360`, `1280x720`, `FPS=60`) e paleta RGB | *(nenhuma)* | Configurações globais |
| `core/engine.py` | 113 | `Engine` (`__init__`, `run`, `_render_to_window`) | `core.*`, todas as 8 classes de fase em `stages.*` | Loop principal, letterbox scaling e registro das 8 fases |
| `core/game_state.py` | 41 | `GameState` (`seals_collected`, `collect_seal`, `reset_for_stage`) | *(nenhuma)* | Estado global persistente (HP, selos, desbloqueios, flags) |
| `core/input_manager.py` | 69 | `InputManager` (`process_events`, `is_held`, `just_pressed`, `just_released`, `get_axis`) | *(nenhuma interna)* | Mapeamento de ações + conjuntos de teclas do frame |
| `core/scene_manager.py` | 90 | `SceneManager` (`register_stage`, `switch_to`, `_load_stage`, `handle_event`, `update`, `draw`) | `core.constants` | FSM de cenas com transição de fade |
| `stages/base_stage.py` | 35 | `BaseStage(ABC)` (`enter`, `exit`, `handle_event`, `update`, `draw`) | *(nenhuma interna)* | Contrato abstrato das 8 fases |
| `shared/fx/effects.py` | 95 | `ScreenShake`, `Particle`, `ParticleEmitter` | *(nenhuma interna)* | Efeitos visuais reutilizáveis |
| `shared/ui/text_renderer.py` | 56 | `TextRenderer` (`get_font`, `draw_text`, `draw_panel`) | `core.constants` | Renderização de texto com sombra e painéis |

#### 1.2 Fases Registradas no `Engine` (21 arquivos, 13.114 linhas)

| Fase (ID em `Engine`) | Arquivo Atual | Linhas | Classes / Funções | Imports Internos |
|---|---|---:|---|---|
| `lobby` | `stages/lobby/lobby_stage.py` | 403 | `Pedestal`, `LobbyStage` | `core.constants`, `stages.base_stage`, `shared.ui.text_renderer`, `shared.fx.effects` |
| `stage_01` | `stages/stage_01_sword/stage_01.py` | 888 | `SolidObstacle`, `BreakablePot`, `DarkProjectile`, `BaseEnemy`, `ChaserEnemy`, `SpitterEnemy`, `Stage01Sword` | `core.constants`, `stages.base_stage`, `shared.*`, **lazy import** `stages.stage_01_sword.room_generator` |
| `stage_01` | `stages/stage_01_sword/room_generator.py` | 173 | `RoomData`, `RoomGenerator` | `core.constants`, **`stages.stage_01_sword.stage_01`** *(ciclo!)* |
| `stage_02` | `stages/stage_02_timing/stage_02.py` | 627 | `Stage02Timing` | `core.constants`, `stages.base_stage`, `shared.*`, `boss_dark_scythe`, `duel_hud` |
| `stage_02` | `stages/stage_02_timing/boss_dark_scythe.py` | 453 | `BossDarkScythe` | `core.constants`, `shared.fx.effects`, `shared.ui.text_renderer` |
| `stage_02` | `stages/stage_02_timing/duel_hud.py` | 163 | `DuelHUD` | `core.constants`, `shared.ui.text_renderer` |
| `stage_03` | `stages/stage_03_bomber/stage_03.py` | 1.557 | `LightRune`, `ExplosionFlame`, `PowerUp`, `Stage03Bomber` | `core.constants`, `stages.base_stage`, `shared.*`, `enemies`, `glade_maps` |
| `stage_03` | `stages/stage_03_bomber/glade_maps.py` | 367 | `GladeExit`, `GladeConfig`, `get_forest_glades`, `build_glade_grid` | *(nenhum interno)* |
| `stage_03` | `stages/stage_03_bomber/enemies.py` | 335 | `GridEnemy`, `PatrolBeetle`, `EchoStalker` | `core.constants`, `shared.ui.text_renderer` |
| `stage_04` | `stages/stage_04_castlevania/stage_04.py` | 1.331 | `FloatingPopup`, `TrainingDummy`, `Stage04Castlevania` | `core.constants`, `stages.base_stage`, `shared.*`, `player_controller`, `citadel_map`, `enemies`, `boss_citadel` |
| `stage_04` | `stages/stage_04_castlevania/player_controller.py` | 720 | `Afterimage`, `CitadelPlayer` | `core.constants`, `shared.fx.effects` |
| `stage_04` | `stages/stage_04_castlevania/enemies.py` | 648 | `CitadelProjectile`, `HeartPickup`, `DoubleJumpPickup`, `GothicCandle`, `BaseCitadelEnemy`, `SkeletonKnight`, `MedusaWisp`, `BoneTurret` | `core.constants`, `shared.fx.effects` |
| `stage_04` | `stages/stage_04_castlevania/boss_citadel.py` | 590 | `BossAfterimage`, `BossHazardWave`, `CitadelWarden` | `core.constants`, `shared.fx.effects`, `shared.ui.text_renderer` |
| `stage_04` | `stages/stage_04_castlevania/citadel_map.py` | 390 | `Checkpoint`, `ZoneLabel`, `CitadelLevelData`, `build_citadel_level` | *(nenhum interno)* |
| `stage_05` | `stages/stage_05_pong/stage_05.py` | 1.213 | `VerticalAfterimage`, `FloatingCallout`, `PongOrb`, `Stage05Pong` | `core.constants`, `stages.base_stage`, `shared.*`, `boss_shadow_dragon` |
| `stage_05` | `stages/stage_05_pong/boss_shadow_dragon.py` | 710 | `DragonSpawn`, `ShadowBolt`, `ShadowDragon` | `core.constants`, `shared.fx.effects`, `shared.ui.text_renderer` |
| `stage_06` | `stages/stage_06_tower_defense/stage_06.py` | 1.524 | `RunicSlot`, `FloatingCallout`, `FragmentDrop`, `Stage06TowerDefense` | `core.constants`, `stages.base_stage`, `shared.*`, `defenses`, `enemies` |
| `stage_06` | `stages/stage_06_tower_defense/enemies.py` | 518 | `EnemyBolt`, `TowerEnemy`, `SpawnEvent`, `WaveDirector` | `core.constants`, `shared.fx.effects` |
| `stage_06` | `stages/stage_06_tower_defense/defenses.py` | 452 | `TurretShot`, `FixedTurret`, `FlyingSword` | `core.constants`, `shared.fx.effects` |
| `stage_06` | `stages/stage_06_tower_defense/__init__.py` | 1 | *(vazio)* | *(nenhum)* |
| `secret_02` | `stages/secret_02_shifter/secret_02.py` | 698 | `ShifterModule`, `Secret02Shifter` | `core.constants`, `stages.base_stage`, `shared.*` |

#### 1.3 Achados Críticos de Acoplamento e Contratos Implícitos

1. **Dependência circular real na Stage 01**: `stages/stage_01_sword/room_generator.py` importa no topo 5 classes de `stages/stage_01_sword/stage_01.py`, obrigando `Stage01Sword.__init__` a fazer `from stages.stage_01_sword.room_generator import RoomGenerator, RoomData` de forma tardia. Extrair as entidades da Stage 01 elimina o ciclo permanentemente.
2. **Isolamento total entre fases**: Nenhuma fase importa código de outra fase — o único acoplamento entre fases ocorre por meio de `GameState` (`collected_seals`, `unlocked_stages`, `flags`) e `SceneManager.switch_to(...)`. Isso confirma que refatorações por fase podem ocorrer em paralelo com total segurança após a migração estrutural inicial.
3. **Ausência de entidades compartilhadas entre gêneros**: Como o projeto é uma antologia *genre-shifter* (Zelda top-down, Timing Hero, Bomberman, Castlevania/Mega Man, Pong Boss, Tower Defense, Level Shifter), não existem entidades de gameplay compartilhadas entre fases — apenas `ScreenShake`, `ParticleEmitter` e `TextRenderer` em `shared/`.
4. **Nomes genéricos ambíguos atuais**: Existem três arquivos chamados `enemies.py` (`stage_03`, `stage_04`, `stage_06`), duas classes `FloatingCallout` (`stage_05`, `stage_06`) e múltiplas classes de projétil/afterimage sem prefixo de fase nos nomes de arquivo.
5. **Contratos de progressão e warps secretos (`GameState` ↔ `LobbyStage`)** que devem ser 100% preservados:
   - `stage_01` → `game_state.collect_seal("stage_01")`
   - `stage_02` → `game_state.collect_seal("stage_02")`
   - `stage_03` → `game_state.collect_seal("stage_03")`; saída secreta em `hard_1` define `flags["stage_03_secret_warp"] = True` e `flags["secret_03_discovered"] = True` → `LobbyStage.enter("stage_03")` faz `pop("stage_03_secret_warp", False)` e posiciona o herói em `(460.0, 222.0)` junto ao pedestal `secret_03`.
   - `stage_04` → `game_state.collect_seal("stage_04")`; fenda secreta atrás da parede quebrável define `flags["stage_04_secret_warp"] = True` e `flags["secret_01_unlocked"] = True` → `LobbyStage.enter("stage_04")` faz `pop("stage_04_secret_warp", False)` e posiciona o herói em `(320.0, 230.0)` junto ao pedestal `secret_01`.
   - `stage_05` → `game_state.collect_seal("stage_05")` e `unlocked_stages.add("stage_06")`.
   - `stage_06` → `game_state.collect_seal("stage_06")` e `unlocked_stages.add("stage_07")`; portas secretas abertas pós-vitória definem `flags["stage_06_secret_warp"] = True` e `flags["secret_03_unlocked"] = True` → `LobbyStage.enter("stage_06")` faz `pop("stage_06_secret_warp", False)` e posiciona o herói em `(460.0, 222.0)` junto ao pedestal `secret_03`.
   - `secret_02` → define `flags["secret_02_cleared"] = True` (propositalmente **não** chama `collect_seal`, pois não é um dos 7 Selos Cósmicos).
6. **Leitura direta de teclas do `InputManager`**: `Stage02Timing`, `Stage03Bomber`, `CitadelPlayer`, `Stage04Castlevania`, `Stage05Pong` e `Stage06TowerDefense` consultam diretamente `input_manager.current_keys`, `just_pressed_keys` e `just_released_keys` com códigos `pygame.K_*`, além dos métodos abstratos `is_held`/`just_pressed`/`get_axis`. Testes devem acionar entradas via `InputManager.process_events([pygame.event.Event(...)])`.

---

### 2. Taxonomia Alvo (`src/`, `assets/`, `tests/`) e Convenção de Identificação de Fase

#### Estrutura Proposta

```text
espada-de-selamento/
├── main.py                                    # Ponto de entrada raiz (importa src.core.engine.Engine)
├── assets/
│   └── .gitkeep                               # Pasta dedicada a futuros assets (sem mídia nesta entrega)
├── src/
│   ├── __init__.py
│   ├── core/                                  # Motor, constantes, input, FSM de cenas e contrato BaseStage
│   │   ├── __init__.py
│   │   ├── base_stage.py
│   │   ├── constants.py
│   │   ├── engine.py
│   │   ├── input_manager.py
│   │   └── scene_manager.py
│   ├── states/                                # Estado global persistente entre fases
│   │   ├── __init__.py
│   │   └── game_state.py
│   ├── shared/                                # Utilitários verdadeiramente cross-stage
│   │   ├── __init__.py
│   │   ├── fx/
│   │   │   ├── __init__.py
│   │   │   └── effects.py
│   │   └── ui/
│   │       ├── __init__.py
│   │       └── text_renderer.py
│   ├── entities/                              # Entidades, inimigos, chefes, projéteis, itens (por fase)
│   │   ├── __init__.py
│   │   ├── lobby/
│   │   │   ├── __init__.py
│   │   │   └── lobby_pedestal.py
│   │   ├── stage_01_sword/
│   │   │   ├── __init__.py
│   │   │   ├── stage_01_objects.py
│   │   │   └── stage_01_enemies.py
│   │   ├── stage_02_timing/
│   │   │   ├── __init__.py
│   │   │   └── stage_02_boss.py
│   │   ├── stage_03_bomber/
│   │   │   ├── __init__.py
│   │   │   ├── stage_03_enemies.py
│   │   │   └── stage_03_items.py
│   │   ├── stage_04_castlevania/
│   │   │   ├── __init__.py
│   │   │   ├── stage_04_player.py
│   │   │   ├── stage_04_enemies.py
│   │   │   ├── stage_04_pickups.py
│   │   │   └── stage_04_boss.py
│   │   ├── stage_05_pong/
│   │   │   ├── __init__.py
│   │   │   ├── stage_05_projectiles.py
│   │   │   └── stage_05_boss.py
│   │   ├── stage_06_tower_defense/
│   │   │   ├── __init__.py
│   │   │   ├── stage_06_turrets.py
│   │   │   ├── stage_06_drones.py
│   │   │   ├── stage_06_enemies.py
│   │   │   └── stage_06_drops.py
│   │   └── secret_02_shifter/
│   │       ├── __init__.py
│   │       └── secret_02_module.py
│   ├── systems/                               # Geradores/mapas, física, combate, ondas e mecânicas (por fase)
│   │   ├── __init__.py
│   │   ├── stage_01_sword/
│   │   │   ├── __init__.py
│   │   │   └── stage_01_room_generator.py
│   │   ├── stage_03_bomber/
│   │   │   ├── __init__.py
│   │   │   ├── stage_03_glade_maps.py
│   │   │   └── stage_03_bomb_system.py
│   │   ├── stage_04_castlevania/
│   │   │   ├── __init__.py
│   │   │   ├── stage_04_citadel_map.py
│   │   │   ├── stage_04_player_combo.py
│   │   │   └── stage_04_combat.py
│   │   ├── stage_05_pong/
│   │   │   ├── __init__.py
│   │   │   └── stage_05_rally_system.py
│   │   ├── stage_06_tower_defense/
│   │   │   ├── __init__.py
│   │   │   ├── stage_06_wave_director.py
│   │   │   └── stage_06_combat.py
│   │   └── secret_02_shifter/
│   │       ├── __init__.py
│   │       └── secret_02_shifter_system.py
│   └── scenes/                                # Orquestradores BaseStage, renderers e HUDs (por fase)
│       ├── __init__.py
│       ├── lobby/
│       │   ├── __init__.py
│       │   ├── lobby_stage.py
│       │   └── lobby_renderer.py
│       ├── stage_01_sword/
│       │   ├── __init__.py
│       │   ├── stage_01_scene.py
│       │   └── stage_01_renderer.py
│       ├── stage_02_timing/
│       │   ├── __init__.py
│       │   ├── stage_02_scene.py
│       │   ├── stage_02_renderer.py
│       │   ├── stage_02_boss_renderer.py
│       │   └── stage_02_hud.py
│       ├── stage_03_bomber/
│       │   ├── __init__.py
│       │   ├── stage_03_scene.py
│       │   ├── stage_03_renderer.py
│       │   └── stage_03_hud.py
│       ├── stage_04_castlevania/
│       │   ├── __init__.py
│       │   ├── stage_04_scene.py
│       │   ├── stage_04_renderer.py
│       │   ├── stage_04_hud.py
│       │   ├── stage_04_player_renderer.py
│       │   └── stage_04_boss_renderer.py
│       ├── stage_05_pong/
│       │   ├── __init__.py
│       │   ├── stage_05_scene.py
│       │   ├── stage_05_renderer.py
│       │   ├── stage_05_boss_renderer.py
│       │   └── stage_05_hud.py
│       ├── stage_06_tower_defense/
│       │   ├── __init__.py
│       │   ├── stage_06_scene.py
│       │   ├── stage_06_renderer.py
│       │   └── stage_06_hud.py
│       └── secret_02_shifter/
│           ├── __init__.py
│           ├── secret_02_scene.py
│           └── secret_02_renderer.py
└── tests/                                     # Suíte unittest modular por núcleo/shared/fase
    ├── __init__.py
    ├── helpers.py
    ├── test_core_engine.py
    ├── test_shared_utilities.py
    ├── test_lobby.py
    ├── test_stage_01_sword.py
    ├── test_stage_02_timing.py
    ├── test_stage_03_bomber.py
    ├── test_stage_04_castlevania.py
    ├── test_stage_05_pong.py
    ├── test_stage_06_tower_defense.py
    └── test_secret_02_shifter.py
```

#### Convenções e Garantias da Taxonomia

1. **Identificação dupla e inequívoca de fase (AC 2)**: Todo módulo específico de fase possui **tanto o subpacote da fase** (`stage_04_castlevania/`, `lobby/`, `secret_02_shifter/`) **quanto o prefixo da fase no nome do arquivo** (`stage_04_enemies.py`, `stage_06_enemies.py`, `stage_03_enemies.py`, `lobby_pedestal.py`, `secret_02_module.py`). Módulos globais/compartilhados ficam exclusivamente em `src/core/`, `src/states/` e `src/shared/` sem prefixo de fase.
2. **Nenhuma pasta vazia artificial (AC 1)**: Todas as 6 categorias sob `src/` (`core`, `states`, `shared`, `entities`, `systems`, `scenes`) contêm módulos reais. Note que `lobby/` e `stage_02_timing/` não têm subpasta em `src/systems/` porque suas mecânicas já são compactas e coesas em `scenes/` + `entities/` (sem fragmentação artificial).
3. **Execução nativa sem `PYTHONPATH` (AC 6)**: Com `src/__init__.py`, `src` é um pacote Python regular importável diretamente a partir da raiz (`from src.core.engine import Engine`). Tanto `.\venv\Scripts\python.exe main.py` quanto `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"` resolvem `src.*` automaticamente sem alterar `sys.path` nem variáveis de ambiente.
4. **Grafo estritamente acíclico (DAG)**:
   - Camada 0: `src/core/constants.py`, `src/core/base_stage.py`, `src/states/game_state.py`, `src/shared/*`
   - Camada 1: `src/entities/<fase>/*` (importa apenas Camada 0)
   - Camada 2: `src/systems/<fase>/*` (importa Camadas 0–1; nunca importa `scenes/`)
   - Camada 3: `src/scenes/<fase>/*_renderer.py`, `*_hud.py` (importa Camadas 0–1; recebe dados/estado como parâmetros; nunca importa `*_scene.py`)
   - Camada 4: `src/scenes/<fase>/*_scene.py` (orquestra Camadas 0–3)
   - Camada 5: `src/core/engine.py` ← `main.py`
5. **Estratégia segura para paralelismo (Ondas 1 → 2/3 → 4)**:
   - **Onda 1 (Sequencial — Fundação)**: Cria `assets/.gitkeep`, `src/core/`, `src/states/`, `src/shared/`, move os pontos de entrada das 8 fases já para seus caminhos finais `src/scenes/<fase>/<fase>_scene.py` (e arquivos auxiliares inicialmente intactos no pacote da fase), atualiza `src/core/engine.py` e `main.py`, remove as pastas legadas `core/`, `shared/`, `stages/` e adiciona `tests/helpers.py`, `tests/test_core_engine.py` e `tests/test_shared_utilities.py`.
   - **Ondas 2–3 (Paralelas por fase)**: `main.py`, `src/core/engine.py`, `src/states/` e `src/shared/` ficam **congelados**. Cada tarefa de fase modifica **apenas** `src/entities/<fase>/`, `src/systems/<fase>/`, `src/scenes/<fase>/` e `tests/test_<fase>.py` — zero conflito de edição entre fases paralelas!

---

### 3. Mapa Lógico de Decomposição por Arquivo

#### 3.1 Módulos Coesos que Permanecem Íntegros (Sem Fragmentação Artificial — AC 4)

| Arquivo Atual | Linhas | Destino Alvo | Justificativa de Coesão |
|---|---:|---|---|
| `main.py` | 12 | `main.py` | Entry point mínimo; apenas atualiza import para `src.core.engine`. |
| `core/constants.py` | 34 | `src/core/constants.py` | Tabela única de resolução e paleta global. |
| `core/engine.py` | 113 | `src/core/engine.py` | Loop de 60 FPS, scaling e registro das cenas. |
| `core/game_state.py` | 41 | `src/states/game_state.py` | Modelo único de estado global persistente. |
| `core/input_manager.py` | 69 | `src/core/input_manager.py` | Gerenciador único de teclado/ações. |
| `core/scene_manager.py` | 90 | `src/core/scene_manager.py` | FSM única de troca de cenas e fade. |
| `stages/base_stage.py` | 35 | `src/core/base_stage.py` | Interface abstrata `BaseStage`. |
| `shared/fx/effects.py` | 95 | `src/shared/fx/effects.py` | `ScreenShake` + `Particle`/`ParticleEmitter` (95L totais). |
| `shared/ui/text_renderer.py` | 56 | `src/shared/ui/text_renderer.py` | Helper de fontes/texto/painéis. |
| `stages/stage_01_sword/room_generator.py` | 173 | `src/systems/stage_01_sword/stage_01_room_generator.py` | Templates e gerador das 5 salas; após mover entidades, perde o import circular. |
| `stages/stage_02_timing/duel_hud.py` | 163 | `src/scenes/stage_02_timing/stage_02_hud.py` | Já isolado apenas no HUD do duelo. |
| `stages/stage_03_bomber/glade_maps.py` | 367 | `src/systems/stage_03_bomber/stage_03_glade_maps.py` | **Responsabilidade única indivisível**: grafo estático das 5 clareiras (`GladeExit`, `GladeConfig`) e construtor determinístico de grade 13x13. |
| `stages/stage_03_bomber/enemies.py` | 335 | `src/entities/stage_03_bomber/stage_03_enemies.py` | Hierarquia coesa de 2 inimigos de grade (`GridEnemy`, `PatrolBeetle`, `EchoStalker` com LOS/BFS). |
| `stages/stage_04_castlevania/citadel_map.py` | 390 | `src/systems/stage_04_castlevania/stage_04_citadel_map.py` | **Responsabilidade única indivisível**: definição geométrica do labirinto 112x36, fusão horizontal de colisão e tabelas de spawn. |

*(Obs.: `stages/stage_06_tower_defense/__init__.py` (1L) é removido na migração.)*

#### 3.2 Arquivos Multi-Responsabilidade a Decompor (15 Arquivos Extensos > 400L)

| Arquivo Atual (Linhas) | Responsabilidades Hoje Misturadas | Módulos Coesos Propostos |
|---|---|---|
| `stages/lobby/lobby_stage.py` (403L) | Entidade `Pedestal` + catálogo; lógica de movimento/colisão/warps; renderização da sala, herói e tooltip/HUD | • `src/entities/lobby/lobby_pedestal.py` (`Pedestal`, `create_default_pedestals`)<br>• `src/scenes/lobby/lobby_renderer.py` (piso/paredes, herói, barra superior/selos, tooltip)<br>• `src/scenes/lobby/lobby_stage.py` (`LobbyStage` orquestração, `enter` com warps secretos, `update`) |
| `stages/stage_01_sword/stage_01.py` (888L) | Obstáculos/vasos/projéteis; 3 classes de inimigo; lógica de dungeon/combate/espada; renderização de mundo/HUD/telas | • `src/entities/stage_01_sword/stage_01_objects.py` (`SolidObstacle`, `BreakablePot`, `DarkProjectile`)<br>• `src/entities/stage_01_sword/stage_01_enemies.py` (`BaseEnemy`, `ChaserEnemy`, `SpitterEnemy`)<br>• `src/scenes/stage_01_sword/stage_01_renderer.py` (arena, porta, altar, herói, arco da espada, HUD, game over/vitória)<br>• `src/scenes/stage_01_sword/stage_01_scene.py` (`Stage01Sword` orquestração, salas, movimento, combate) |
| `stages/stage_02_timing/boss_dark_scythe.py` (453L) | IA/FSM/postura/stagger do chefe + ~210L de desenho detalhado de corpo, foice e zonas de telegrafia | • `src/entities/stage_02_timing/stage_02_boss.py` (`BossDarkScythe` estado, postura, ataques, stagger)<br>• `src/scenes/stage_02_timing/stage_02_boss_renderer.py` (corpo/olhos, foice por ataque, avisos telegrafados) |
| `stages/stage_02_timing/stage_02.py` (627L) | FSM walk/cutscene/duelo/vitória + dodge/parry/ataque + ~223L de cenário, sprite do herói, selo e telas | • `src/scenes/stage_02_timing/stage_02_renderer.py` (fundo/pilares, sprite do herói walk/duel, walk HUD, 2º selo, vitória/game over)<br>• `src/scenes/stage_02_timing/stage_02_scene.py` (`Stage02Timing` FSM, esquivas, parry, resolução de golpes) |
| `stages/stage_03_bomber/stage_03.py` (1.557L) | Entidades de runa/chama/power-up; sistema de bombas/detonação/cadeia/árvore secreta; renderização do mundo/dossel; minimapa/HUD/telas; orquestração de clareiras e movimento | • `src/entities/stage_03_bomber/stage_03_items.py` (`LightRune`, `ExplosionFlame`, `PowerUp`)<br>• `src/systems/stage_03_bomber/stage_03_bomb_system.py` (plantio, detonação em cruz, reação em cadeia, blocos, drops, árvore secreta, dano de explosão)<br>• `src/scenes/stage_03_bomber/stage_03_renderer.py` (dossel pré-renderizado, trilhas externas, grade, blocos, runas, chamas, power-ups, herói, 3º selo)<br>• `src/scenes/stage_03_bomber/stage_03_hud.py` (minimapa de rotas, HUD/telemetria, vitória, game over, fade de clareira)<br>• `src/scenes/stage_03_bomber/stage_03_scene.py` (`Stage03Bomber` ciclo de vida, persistência de clareiras, movimento discreto, inimigos, altar) |
| `stages/stage_04_castlevania/player_controller.py` (720L) | Física Mega Man X/Zero (dash/wall-jump/pulo duplo) + FSM de combo 3 golpes/giro aéreo + renderização de sprite/arcos | • `src/entities/stage_04_castlevania/stage_04_player.py` (`Afterimage`, `CitadelPlayer` física, colisão, dash, wall-slide/jump)<br>• `src/systems/stage_04_castlevania/stage_04_player_combo.py` (estado e hitboxes de Cut 1/2/3 e Air Slash)<br>• `src/scenes/stage_04_castlevania/stage_04_player_renderer.py` (afterimages, herói, capa e 4 arcos de espada) |
| `stages/stage_04_castlevania/enemies.py` (648L) | Projétil + pickups (`HeartPickup`, `DoubleJumpPickup`) + `GothicCandle` misturados com 4 classes de inimigos | • `src/entities/stage_04_castlevania/stage_04_pickups.py` (`CitadelProjectile`, `HeartPickup`, `DoubleJumpPickup`, `GothicCandle`, `TrainingDummy`, `FloatingPopup`)<br>• `src/entities/stage_04_castlevania/stage_04_enemies.py` (`BaseCitadelEnemy`, `SkeletonKnight`, `MedusaWisp`, `BoneTurret`) |
| `stages/stage_04_castlevania/boss_citadel.py` (590L) | `BossAfterimage`, `BossHazardWave` e IA `CitadelWarden` (2 fases) + desenho detalhado do chefe e barra de HP | • `src/entities/stage_04_castlevania/stage_04_boss.py` (`BossAfterimage`, `BossHazardWave`, `CitadelWarden` IA/FSM)<br>• `src/scenes/stage_04_castlevania/stage_04_boss_renderer.py` (renderização do chefe/ondas + `draw_boss_hud`) |
| `stages/stage_04_castlevania/stage_04.py` (1.331L) | `FloatingPopup`/`TrainingDummy`; combate mundo + boss + parede secreta + relíquia + checkpoints + selo; renderização de mapa/parallax; minimapa/HUD/telas; orquestração/câmera | • `src/systems/stage_04_castlevania/stage_04_combat.py` (resolução de combate contra inimigos/velas/projéteis/boss, parede secreta/portal, relíquia pulo duplo, 4º selo)<br>• `src/scenes/stage_04_castlevania/stage_04_renderer.py` (céu/parallax, tiles visíveis com culling, checkpoints, portal secreto, 4º selo)<br>• `src/scenes/stage_04_castlevania/stage_04_hud.py` (construção/desenho do minimapa, painel HP/combo, banners, vitória/game over)<br>• `src/scenes/stage_04_castlevania/stage_04_scene.py` (`Stage04Castlevania` ciclo de vida, checkpoints/respawn, câmera 2D, coordenação) |
| `stages/stage_05_pong/boss_shadow_dragon.py` (710L) | `DragonSpawn`/`ShadowBolt`; IA 3 fases/paddle/rajadas do `ShadowDragon`; ~183L de desenho de asas/corpo/pescoço/cabeça + HUD do boss | • `src/entities/stage_05_pong/stage_05_projectiles.py` (`DragonSpawn`, `ShadowBolt`, `PongOrb`, `VerticalAfterimage`, `FloatingCallout`)<br>• `src/entities/stage_05_pong/stage_05_boss.py` (`ShadowDragon` IA, rastreamento da cabeça, escalonamento 3 fases, emissão de ataques)<br>• `src/scenes/stage_05_pong/stage_05_boss_renderer.py` (corpo/asas/pescoço/cabeça/telegrafia + `draw_boss_hud`) |
| `stages/stage_05_pong/stage_05.py` (1.213L) | `PongOrb`/auxiliares; movimento/dash/smash do jogador; física de rali/crítico/gol/contra-smash; renderização de colina/cidade/raquete/5º selo; HUD/banner/telas | • `src/systems/stage_05_pong/stage_05_rally_system.py` (resolução de orbes e lanças, Super Smash/Contra-Smash, crítico na cabeça, gol no corpo, dano herói/cidade, 5º selo)<br>• `src/scenes/stage_05_pong/stage_05_renderer.py` (céu/colinas por fase, silhueta/escudo da cidade, trilhos, defensor/afterimages/smash arc, 5º selo)<br>• `src/scenes/stage_05_pong/stage_05_hud.py` (barras duplas Herói/Cidade, legenda, banner Fase II/III, vitória/game over)<br>• `src/scenes/stage_05_pong/stage_05_scene.py` (`Stage05Pong` ciclo de vida, controle vertical/dash/smash, orquestração) |
| `stages/stage_06_tower_defense/defenses.py` (452L) | `TurretShot` + `FixedTurret` (terrestre em encaixe) misturado com `FlyingSword` (drone aéreo autônomo) | • `src/entities/stage_06_tower_defense/stage_06_turrets.py` (`RunicSlot`, `TurretShot`, `FixedTurret`)<br>• `src/entities/stage_06_tower_defense/stage_06_drones.py` (`FlyingSword`) |
| `stages/stage_06_tower_defense/enemies.py` (518L) | Entidades (`EnemyBolt`, `TowerEnemy`) misturadas com sistema diretor de ondas (`SpawnEvent`, `WaveDirector`) | • `src/entities/stage_06_tower_defense/stage_06_enemies.py` (`EnemyBolt`, `TowerEnemy`)<br>• `src/systems/stage_06_tower_defense/stage_06_wave_director.py` (`SpawnEvent`, `WaveDirector`) |
| `stages/stage_06_tower_defense/stage_06.py` (1.524L) | `RunicSlot`/`FloatingCallout`/`FragmentDrop`; loja/economia de defesas; combate de ondas/inimigos/projéteis/defesas; segredo das portas ociosas; renderização da torre/ameias; radar/HUD/telas; orquestração/herói/câmera | • `src/entities/stage_06_tower_defense/stage_06_drops.py` (`FragmentDrop`, `FloatingCallout`)<br>• `src/systems/stage_06_tower_defense/stage_06_combat.py` (compras/evolução/reparo de torretas e espadas, atualização de ondas/inimigos/projéteis/defesas/fragmentos, 6º selo e segredo das portas da torre)<br>• `src/scenes/stage_06_tower_defense/stage_06_renderer.py` (fundo/montanhas, torre central e portas animadas, portais do vazio, ameias/encaixes/prompts, herói/espada, 6º selo)<br>• `src/scenes/stage_06_tower_defense/stage_06_hud.py` (painel herói/fragmentos, mini-radar tático, barra torre/ondas, barra 2 linhas de loja/controles, banners, game over)<br>• `src/scenes/stage_06_tower_defense/stage_06_scene.py` (`Stage06TowerDefense` ciclo de vida, movimento/pulo/ataque do herói, câmera, orquestração) |
| `stages/secret_02_shifter/secret_02.py` (698L) | `ShifterModule` + catálogo dos 6 módulos; modo Shifter (cursor/troca/ancoragem) + física de plataforma 2D; renderização/HUD; orquestração | • `src/entities/secret_02_shifter/secret_02_module.py` (`ShifterModule`, `create_hypercube_modules`, `build_boundary_solids`)<br>• `src/systems/secret_02_shifter/secret_02_shifter_system.py` (navegação/troca no grid 2x3 com restrição do módulo ocupado + física 2D, coyote/jump buffer, chave e portal)<br>• `src/scenes/secret_02_shifter/secret_02_renderer.py` (moldura, módulos, herói, overlay shifter, HUD, avisos e vitória)<br>• `src/scenes/secret_02_shifter/secret_02_scene.py` (`Secret02Shifter` ciclo de vida, alternância de modo, reset, orquestração) |

---

### 4. Viabilidade de Testes Headless e Invariantes Críticos por Fase

#### 4.1 Verificação Empírica Executada na Sandbox

Executado via comando somente-leitura com `$env:SDL_VIDEODRIVER='dummy'; $env:SDL_AUDIODRIVER='dummy'` e `.\venv\Scripts\python.exe`:

1. **Inicialização `pygame-ce` headless**:
   - Resultado: `Python: 3.14.4 Pygame: 2.5.8 Driver: dummy` — `set_mode((1280, 720))`, `pygame.font.SysFont` e blit de texto executaram com exit code `0`.
2. **Smoke test completo de `Engine` e todas as 8 fases registradas**:
   - Instanciação de `Engine()`, `switch_to(sid, immediate=True)`, `handle_event(NOEVENT)`, 10 ticks de `update(1/60)` e `draw(Surface((640, 360)))` para todas as 8 fases (`lobby`, `stage_01`, `stage_02`, `stage_03`, `stage_04`, `stage_05`, `stage_06`, `secret_02`): **8/8 PASSARAM (exit code 0)**.
3. **Observação sobre `unittest` em Python 3.14**: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` funciona nativamente sem dependências externas (observando que `unittest` retorna código diferente de zero quando 0 testes são descobertos).
4. **Limitação honesta da sandbox (`sandbox-awareness`)**: Testes headless validam carregamento, lógica, FSM, colisões, transições e renderização offscreen sem exceções, mas fluidez interativa a 60 FPS, resposta perceptiva de controles e fidelidade visual completa continuam dependendo de verificação manual pelo usuário rodando `.\venv\Scripts\python.exe main.py`.

#### 4.2 Invariantes Críticos de Regressão por Módulo/Fase

Todos os testes de fase devem cobrir o **contrato comum de smoke** (instanciação, `enter()`, `handle_event()`, múltiplos ticks `update(1/60)`, `draw(640x360)`, `MENU` → volta para `"lobby"`, `RESET` → restaura estado) mais os **invariantes específicos de domínio** abaixo:

- **Núcleo (`test_core_engine.py`)**:
  - `GameState`: `DEFAULT_MAX_HP == 6`, `TOTAL_SEALS == 7`, `collect_seal(id)` é idempotente (não duplica contagem em `seals_collected`) e ativa `flags[f"{id}_cleared"] = True`; `reset_for_stage()` restaura `player_hp`.
  - `InputManager`: `process_events` distingue corretamente `is_held`, `just_pressed` (apenas 1 frame) e `just_released`; `get_axis()` retorna vetor `(-1|0|1, -1|0|1)` e cancela opostos.
  - `SceneManager`: registro de fases, `switch_to(..., immediate=True)` chama `exit()` da anterior e `enter(prev_id)` da nova; `switch_to(..., immediate=False)` percorre `STATE_FADING_OUT` → troca no alpha 255 → `STATE_FADING_IN` → `STATE_ACTIVE`; stage desconhecido não lança exceção.
  - `Engine`: registra exatamente os 8 IDs (`lobby`, `stage_01`..`stage_06`, `secret_02`) e inicia em `"lobby"`.
- **Shared (`test_shared_utilities.py`)**:
  - `ScreenShake`: `trigger()` ativa deslocamento dentro de `[-mag, mag]` e retorna `(0, 0)` após expiração.
  - `ParticleEmitter`: `burst()` gera `count` partículas, `update(dt)` avança e remove expiradas, `draw()` renderiza em superfície sem erro.
  - `TextRenderer`: cache de fontes `get_font(size)`, `draw_text()` retorna `pygame.Rect` válido com sombra e alinhamento, `draw_panel()` desenha sem exceção.
- **`lobby` (`test_lobby.py`)**:
  - Contém os 10 pedestais (8 prontos, 2/3 futuros com `is_ready=False`); colisão com limites da sala e pedestais impede sair de `room_rect`.
  - Interação (`INTERACT`/`ATTACK`) próximo a pedestal `is_ready=True` aciona `scene_manager.switch_to(stage_id)`; pedestal não pronto não dispara transição.
  - `enter("stage_03")` / `enter("stage_04")` / `enter("stage_06")` com respectivas flags `*_secret_warp=True` consomem (`pop`) a flag e reposicionam o herói ao lado de `secret_03` `(460, 222)` ou `secret_01` `(320, 230)`.
- **`stage_01_sword` (`test_stage_01_sword.py`)**:
  - `RoomGenerator.generate_dungeon()` gera exatamente 5 salas (`rooms[4].is_final_room == True` e `is_door_open == True`; salas 0..3 iniciam com `is_door_open == False` e inimigos vivos).
  - Golpe de espada quebra `BreakablePot`, destrói `DarkProjectile`, causa dano + knockback em `ChaserEnemy`/`SpitterEnemy` (respeitando `hit_enemies_this_swing` por golpe).
  - Eliminar todos os inimigos abre `current_room.is_door_open`; tocar `door_rect` avança `current_room_index`; tocar altar na Sala 5 marca `is_stage_cleared=True` e registra `stage_01` em `game_state.collected_seals`.
- **`stage_02_timing` (`test_stage_02_timing.py`)**:
  - Caminhar à direita até `walk_x >= 360` transita `STATE_WALK` → `STATE_CUTSCENE` → `STATE_DUEL`.
  - Esquiva direcional evade o ataque correspondente (`SWEEP` + `DODGE_UP`, `SLAM` + `DODGE_BACK`, `HIGH_SLASH` + `DODGE_DOWN`) sem perda de HP; falha de defesa reduz `player_hp` e HP 0 leva a `STATE_GAME_OVER`.
  - Parry (`K_z`) durante golpe ativo chama `boss.on_parried()`, reduz `boss.posture` em 35 e ao zerar entra em `STATE_STAGGERED`; ataque (`K_x`) em chefe staggered aplica crítico (-20 HP); derrotar chefe transita para `STATE_VICTORY` e coletar selo chama `collect_seal("stage_02")`.
- **`stage_03_bomber` (`test_stage_03_bomber.py`)**:
  - `get_forest_glades()` contém as 5 clareiras (`entrance`, `easy_1`, `easy_2`, `hard_1`, `altar`) e `build_glade_grid()` é determinístico por `map_seed`, mantendo corredores de saída livres e `TILE_SECRET_TREE` em `hard_1` `(12, 6)`.
  - Plantio de `LightRune` respeita `max_runes`, torna-se sólido apenas após o jogador sair do tile, detona em cruz destruindo blocos, propagando reação em cadeia para outras runas e abrindo `TILE_SECRET_TREE` → `TILE_PATH`.
  - `PatrolBeetle` patrulha tiles caminháveis; `EchoStalker` ativa perseguição (`is_chasing=True`) via linha de visão ou BFS; limpar todos os inimigos desbloqueia saídas `requires_clear=True`.
  - Interagir adjacente ao altar na clareira `altar` coleta o 3º Selo (`collect_seal("stage_03")`); atravessar saída secreta aberta em `hard_1` dispara `stage_03_secret_warp` e `switch_to("lobby")`.
- **`stage_04_castlevania` (`test_stage_04_castlevania.py`)**:
  - `build_citadel_level()` produz grade `112x36`, sólidos mesclados, 3 checkpoints, `secret_wall_rect`, `boss_trigger_rect` e spawns de inimigos/velas.
  - `CitadelPlayer`: pulo variável, coyote time, wall-slide/wall-jump, dash + dash-jump, combo 3 golpes (`CUT_1` → `CUT_2` → `CUT_3` com dano `1/1/2`) e `COMBO_AIR_SLASH`, além de pulo duplo quando `has_double_jump=True`.
  - Combate: quebrar velas gera `HeartPickup` (ou `DoubleJumpPickup` no host sorteado), cortar projéteis os destrói, ativar checkpoint salva `respawn_pos` e restaura HP.
  - Boss `CitadelWarden`: entrar em `boss_trigger_rect` tranca `boss_gate_locked=True` e inicia `STATE_INTRO` → luta ativa → Fase 2 (`hp <= 18`) → derrota libera 4º Selo (`collect_seal("stage_04")`).
  - Parede secreta: 3 pontos de dano quebram `secret_wall_broken=True` e interagir no portal define `stage_04_secret_warp=True` e `secret_01_unlocked=True`.
- **`stage_05_pong` (`test_stage_05_pong.py`)**:
  - `PongOrb`: rebote nos trilhos superior/inferior, desvio normal pela raquete (`is_reflected=True`), Super Smash (`is_super_smashed=True`) e curva nas Fases 2/3.
  - `ShadowDragon`: escalonamento de fases por HP (`40..28` Fase 1, `27..14` Fase 2, `13..1` Fase 3); orbe normal na cabeça é rebatido de volta; orbe/lança Super Smashed na cabeça aplica Crítico (-3 HP + stun); orbe/lança passando pela cabeça até `BODY_GOAL_X` aplica Gol no Corpo (-1 HP).
  - `ShadowBolt`: contato sem smash fere o herói (`hero_hp -= 1`); Counter-Smash (`X`/`SPACE`) reflete como lança dourada; lança desviada dissipa na barreira sem ferir a cidade; orbe perdido fere a cidade (`city_hp -= 1`).
  - Derrotar o dragão gera o 5º Selo; capturá-lo registra `collect_seal("stage_05")` e `unlocked_stages.add("stage_06")`.
- **`stage_06_tower_defense` (`test_stage_06_tower_defense.py`)**:
  - `FixedTurret`: construção (15 frag), upgrade Nv. 1 → 2 → 3 (aumentando HP máx., dano e pierce=3 no Nv. 3), reparo e destruição por inimigos.
  - `FlyingSword`: compra até 5 drones e upgrade de velocidade global Nv. 1 → 3; persegue e ataca inimigos.
  - `WaveDirector`: 5 ondas completas com skip de preparação (`ENTER`), spawn em ambos os portais e `all_waves_cleared=True` após onda 5 (inclui `TowerEnemy` dos 6 arquétipos: Scout, Shield, Gargoyle voador ignorando torretas, Sapper suicida, Caster com `EnemyBolt` cortável, Siege Titan).
  - `FragmentDrop`: magnetização e coleta incrementando `fragments`; destruição da torre (`tower_hp == 0`) ativa `is_tower_destroyed=True`.
  - Pós-vitória: coletar 6º Selo chama `collect_seal("stage_06")` e `unlocked_stages.add("stage_07")`; permanecer imóvel por `SECRET_IDLE_THRESHOLD` (18s) abre `doors_open=True`, permitindo acionar `stage_06_secret_warp=True` e `secret_03_unlocked=True`.
- **`secret_02_shifter` (`test_secret_02_shifter.py`)**:
  - 6 módulos em grid `2x3` + barreiras externas de contenção impedem escapar pelos lados/topo.
  - Alternância `SHIFT_MODE` entre plataforma 2D e manipulação de grid; regra de ancoragem bloqueia selecionar/trocar o módulo ocupado pelo jogador e exibe aviso; troca de dois módulos desocupados permuta suas posições na matriz `grid`.
  - Portal de saída no módulo `[F]` permanece trancado sem a chave do módulo `[D]`; após coletar a chave (`has_key=True`), alcançar o portal conclui a fase (`is_level_cleared=True`, `flags["secret_02_cleared"] = True`, sem incrementar `collected_seals`).

---

## Alternatives Considered

1. **Alternativa A — Categorias arquiteturais de topo sob `src/` (`core/`, `states/`, `shared/`, `entities/`, `systems/`, `scenes/`) com subpacotes e prefixos de fase (RECOMENDADA)**:
   - *Prós*: Atende literalmente AC 1 e AC 2; elimina ambiguidade tanto em caminhos quanto em abas de editor; impõe DAG limpo sem ciclos; permite paralelismo total por fase nas Ondas 2–3 sem tocar arquivos compartilhados; escala naturalmente para `stage_07`, `secret_01` e `secret_03`.
   - *Contras*: Uma fase fica distribuída entre até 3 pastas de categoria (`scenes/`, `entities/`, `systems/`).
2. **Alternativa B — Híbrido `src/stages/<fase>/` sem `src/entities/` e `src/systems/` no topo**:
   - *Prós*: Alta localidade de arquivos de uma mesma fase em uma única pasta.
   - *Contras*: Não entrega as categorias arquiteturais de topo pedidas explicitamente na `spec-001` AC 1 (`systems`, `entities`, `scenes`, `states`), ou obrigaria manter pastas vazias artificiais em `src/entities/` (já que não há entidades cross-stage).
3. **Alternativa C — Arquivos planos prefixados diretamente em `src/entities/` e `src/scenes/` sem subpastas por fase**:
   - *Prós*: Menos níveis de diretório e menos `__init__.py`.
   - *Contras*: `src/entities/` e `src/scenes/` rapidamente acumulariam 20–35 arquivos planos, reduzindo legibilidade ao escalar para novas fases.
4. **Alternativa de importação via `sys.path.insert(0, "src")` vs pacote `src` (`src/__init__.py`)**:
   - O pacote explícito `src.*` evita mutação de `sys.path`, funciona nativamente em `main.py` e `unittest discover` sem `PYTHONPATH`, e não exige configuração extra de IDE.

---

## Recommendation

Adotar a **Alternativa A** com `src` como pacote Python explícito (`src/__init__.py`), pasta raiz `assets/.gitkeep` e suíte `tests/` espelhada por responsabilidade/fase:

1. **Onda 1 (Fundação sequencial)**: Criar `assets/.gitkeep`, migrar `core/` + `base_stage.py` → `src/core/`, `game_state.py` → `src/states/`, `shared/` → `src/shared/`, mover os 8 entrypoints de fase para `src/scenes/<fase>/<fase>_scene.py`, atualizar `src/core/engine.py` e `main.py`, remover `core/`, `shared/`, `stages/` da raiz e criar os testes de `core`, `shared` e helpers headless.
2. **Ondas 2–3 (Decomposição paralela por fase)**: Executar uma tarefa independente por fase (usando TDD: escrever/rodar testes de caracterização e regressão da fase antes e depois de decompor) seguindo o mapa da Seção 3.2, sem editar nenhum arquivo fora do escopo da respectiva fase.
3. **Onda 4 (Validação integrada)**: Rodar toda a suíte `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` em modo headless, verificar importação limpa de todos os módulos sob `src/` e `main.py` sem ciclos e orientar verificação manual visual pelo usuário em `.\venv\Scripts\python.exe main.py`.

---

## Risks

- **Preservação de estado mutável durante extração de sistemas/renderers**: Funções extraídas de `Stage03Bomber`, `Stage04Castlevania`, `Stage05Pong` e `Stage06TowerDefense` precisam manter exatamente a mesma ordem de atualização, reset e emissão de partículas/shake. Mitigação: escrever os testes de invariantes da Seção 4.2 **antes** de decompor cada fase.
- **Não-determinismo em testes envolvendo `random`**: Drop de power-ups (Stage 03), sorteio de `relic_host` (Stage 04) e escolha de ataques/curvas de chefes (Stages 02, 04, 05) usam o módulo `random` global. Mitigação: controlar `random.seed(...)` nos testes unitários sem alterar o comportamento de produção.
- **Cobertura visual em modo headless**: `SDL_VIDEODRIVER=dummy` valida execução de chamadas de desenho sem exceções, mas não substitui checagem visual humana em janela real para alinhamento de texto, cores e sensação de controles.

---

## Confidence

**High** — Baseado na leitura integral dos 30 arquivos Python do repositório, inspeção completa de AST (imports, classes e métodos) e verificação empírica executada na sandbox com `.\venv\Scripts\python.exe` (Python 3.14.4 / `pygame-ce` 2.5.8) rodando `Engine` e todas as 8 fases em modo headless com 100% de sucesso.
