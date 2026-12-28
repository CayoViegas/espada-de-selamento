# Task 010-03: Fase 4 joga o jogador para o canto e trava a câmera

Spec: `spec-010` | Origem: verificação do usuário (AC-12) | Status: Complete (QA PASS: qa/qa-task-010-03-stage4-teleport.md)

## Relato
"Na fase 4, alguma coisa, algum gatilho me joga pro canto do mapa e a câmera trava."

## Escopo
- Reproduzir, achar a causa, dizer se já existia antes da spec-010 e corrigir com teste de regressão.
- Arquivos: fase 4 (`src/{scenes,systems,entities}/stage_04_castlevania/`), `tests/`.

## Evidência
- Causa comum: o herói ficava sobreposto a um sólido longo (retângulos fundidos) e a colisão horizontal o jogava para a ponta dele.
  - Gatilho 1: ↓ + Z em chão sólido, andando ou correndo (empurrão de 2 px para dentro do chão). No piso de baixo o herói sai do mapa e cai sem fim; indo para a esquerda, x vai além da câmara do chefe e a câmera trava nela.
  - Gatilho 2: pulo sob teto a 24 px de uma plataforma vazada (poços de escada, entre outros): o pouso deixava a cabeça dentro do teto; o movimento lateral seguinte teleportava.
- Ambos anteriores à spec-010: `git diff baa2f3a` mostrava o controlador do jogador intocado.
- Correção em `stage_04_player.py`: só atravessa para baixo sem sólido sob os pés; não pousa em plataforma sem altura para o corpo.
- Testes: `TestStage04NoCollisionTeleport` em `tests/test_stage_04_castlevania.py` (os dois de regressão falharam antes; o de atravessar plataforma vazada protege o comportamento).
- Verified: suíte completa, 416 testes OK; fuzz com entradas aleatórias (500 execuções com ↓ e 500 sem) sem salto de posição, sobreposição, saída do mapa ou câmera de chefe indevida.
- Not Verified: jogo na tela (`.\venv\Scripts\python.exe main.py`): na fase 4, ↓ + Z andando no pátio; pulos no poço de escada entre o salão e as catacumbas.
- Fora do escopo, sem mudança: a câmera de chefe ignora a altura (`_update_zones`) e não há tratamento para queda fora do mapa; nenhum dos dois foi alcançado após a correção.
