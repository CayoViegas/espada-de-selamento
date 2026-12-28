# QA task-010-03: teleporte e câmera travada na fase 4

**Resultado: PASS** (headless). A verificação na janela (AC-12) continua com o usuário.

## Escopo e diff
- Mudança mínima em `stage_04_player.py` (duas guardas) e 3 testes em `tests/test_stage_04_castlevania.py`.
- Anterior à spec-010: `git diff --stat baa2f3a HEAD` no controlador do jogador sai vazio.

## Verified
Os scripts ficam no scratchpad da sessão, fora do repositório; "antigo" é o controlador de `HEAD`.

| Verificação | Antigo | Corrigido |
|---|---|---|
| Suíte completa (`unittest discover -s tests`) | - | 416 testes, OK |
| Os 3 testes de `TestStage04NoCollisionTeleport` | 2 falham, 1 passa (proteção) | 3 passam |
| Varredura de 9558 posições, ↓ + Z parado, andando e correndo (inclui junções e bordas) | 18276 falhas | 0 |
| Mesma varredura (x de 3 em 3 px), pulos curtos e longos | 107 falhas | 0 |
| Fuzz na cena real, 4000 execuções x 300 quadros | salto em x 486, sobreposição 131, fora do mapa 179, câmera do chefe indevida 157 | nenhuma ocorrência |

- Falha = salto horizontal ou sobreposição a um sólido. No fuzz, cada execução para na primeira ocorrência.
- O fuzz cobre dash, ataque, pulo duplo, wall jump por acaso, inimigos e chefe reais, knockback extra, portão do chefe, parede secreta e inícios junto a eles.
- Alcance (BFS com a física real, portão aberto e parede quebrada, com e sem pulo duplo): as mesmas 467 células de apoio antes e depois; nenhuma perdida. Os três checkpoints, a antessala, o gatilho do chefe e a alcova continuam alcançáveis. Recusar pousos sem altura não fecha nenhuma rota.
- Toda plataforma vazada mantém posições onde se pode ficar de pé. Não há vão de 24 px entre dois sólidos no mapa.
- Atravessar plataforma vazada com ↓ + Z continua funcionando (teste e BFS).
- Outros caminhos para ficar dentro de um sólido: portão (o gatilho fica além dele), parede secreta (só some; volta apenas com reinício completo), respawn e knockback (só altera `vy`). A altura do herói é constante.

## Observações (não bloqueiam)
- Quando a travessia é recusada, `drop_through_timer` ainda é armado por 0,18 s. Sair do piso sólido para uma plataforma vazada na mesma altura dentro desse tempo poderia atravessá-la. Não observei isso em nenhum teste; é comportamento anterior.
- Os testes novos não cobrem ↓ + Z com dash nem na junção sólido/vazada; a varredura cobriu ambos.

## Not Verified
- Jogo na tela: `.\venv\Scripts\python.exe main.py`. Na fase 4, testar ↓ + Z andando e correndo no pátio; atravessar para baixo uma plataforma de madeira; pular nas bordas dos poços de escada entre o salão e as catacumbas; subir a torre do sino até o fim.
