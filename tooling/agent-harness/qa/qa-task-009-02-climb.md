# QA 009-02: Subida

Revisor: `qa-reviewer` | Spec: `spec-009` (AC-07..11, AC-22) | **Resultado: FAIL** (2 correções pequenas)

## Achados
1. **Médio, AC-10: coração ressuscita o jogador.** Em `secret_03_session.py`, `step` chama `_update_enemies` antes de `_collect_hearts`, e este não verifica `hp == 0`.
   - Reprodução: `hp=1`, com um inimigo e um coração sobre o jogador, um passo.
   - Obtido: eventos `player_hurt, heart_collected`, `hp=1`, sem `restart`. Esperado: `restart`.
   - Correção sugerida: não coletar corações com `hp == 0`, com teste de regressão.
2. **Baixo, AC-19 e escopo da task: o bot do teste altera o estado.** `tests/test_secret_03_climb.py`, `bot()`, escreve `player.facing`. A task exige apenas sequências de comandos.
   - A conclusão não depende disso: sem a escrita (sementes 0..9), e trocando-a por toque na direção, a arena foi alcançada nas 10 sementes, sem `restart`.
   - Correção sugerida: remover a linha ou expressar a direção em `Commands`.

## Observação (não bloqueia)
- Cair só conta quando o topo do jogador passa da borda inferior. Sobre uma plataforma logo abaixo da tela (topo em `camera_y + 375`), o jogador fica parado com 7 px visíveis e sem perder vida.

## Verified
- `python -m unittest tests.test_secret_03_climb tests.test_secret_03_physics` (SDL dummy): 35 testes, OK.
- AC-07: mundo de 6 telas (piso 2128, arena 320); a câmera só sobe.
- AC-08: sentinelas, voadores e destroços presentes; a espada elimina os dois tipos de inimigo; destroços têm aviso de 120 passos.
- AC-09: 6 de vida, 120 passos de invulnerabilidade; queda tira 1.
  - Respawn dentro da tela para câmera de 100 a 1800 (passo 3).
  - Parado em cada plataforma sem sentinela, só com voadores: nenhum acerto nos primeiros 240 passos.
- AC-11: cada passo da rota sobe no máximo 44 px, com vão de até 40 px, e a próxima plataforma já está na tela; o bot percorre a rota.
- AC-22: 5% por inimigo, semente injetável, destroço não gera coração, limite de 6.
- Softlock: nenhum identificado (rota encadeada a partir do piso; análise do código e do layout).
- Task reescrita pelo coder: ACs, arquivos e escopo conferem com a spec e o plano. Chefe fica na 009-03.
- Restrições: módulos não importam outras fases; layout separado das regras.

## Not Verified
- Suíte completa (task intermediária); os números da seção "Evidência" da task sobre ela não foram conferidos.
- Alcance de todo coração solto por voador no ar (os corações não expiram nem caem).
- Aparência dos avisos, ritmo e dificuldade na janela (depende da 009-04).

## User Verified
- Nada (AC-21 pendente).

## Re-revisão (2026-12-27)

`qa-reviewer` novo | **Resultado: PASS**

### Verified
- `python -m unittest tests.test_secret_03_climb tests.test_secret_03_physics` (SDL dummy): 36 testes, OK.
- Achado 1 corrigido: com `hp=1` e coração sobre o jogador, morte por inimigo ou por inimigo + destroço no mesmo passo gera `restart`, sem `heart_collected`; `hurt()` chamado fora de `step` também reinicia no passo seguinte.
- Morte só por destroço ou por queda (sem coração): `restart`. Destroço e queda rodam depois da coleta, então não há como reviver depois deles.
- O teste de regressão falha quando a guarda é removida (substituição em memória, sem editar arquivos).
- Achado 2 corrigido: `bot()` só lê o estado e devolve `Commands`; estado comparado antes e depois de cada chamada, sementes 0..19, sem mutação, arena alcançada sem `restart`.
- Suíte completa: 359 testes, 1 falha conhecida (`test_stage_specific_modules_carry_subpackage_and_filename_prefix`, subpacote `secret_03_tower`, prevista para a 009-04).

### Observação (não bloqueia)
- Coração que toca o jogador já abaixo da tela, no mesmo passo da queda, é coletado antes de a queda descontar (com `hp=1`, termina em 1, sem `restart`). O jogador não chegou a 0, então AC-10 não é violado.

### Not Verified
- Os mesmos itens da revisão anterior sobre aparência, ritmo e dificuldade (009-04) e alcance de corações soltos no ar.

### User Verified
- Nada (AC-21 pendente).
