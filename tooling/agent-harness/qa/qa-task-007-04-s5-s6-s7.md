# QA: Task 007-04 (fases 5, 6 e 7)

Spec: `spec-007` | Verdict: **Pass** (AC-03, AC-04, AC-11; findings não bloqueantes)

## Verified
- `tests.test_stage_05_pong`, `test_stage_06_tower_defense`, os 4 `test_stage_07_*` e `test_render_canvas` (drivers dummy): 111 OK.
- Busca nas pastas das fases 5-7: nenhum `pygame.draw/font`, `font.render` ou `pygame.Surface(` de desenho; `transform.*` só em imagens carregadas do disco. Nenhuma conta de escala (AC-03).
- AC-04: PNGs 1x ampliado x `Canvas` 2x (fora do repo) das fases 5 e 6 (jogo, selo, vitória/portas, game over) e 7 (salas, batalhas, mochila, inscrição, vitória, derrota, vertigem, odômetro rolando). Todos desenham; na amostra inspecionada, posições, camadas, alfas e recorte coincidem. Desenho: 1,4 a 5,2 ms por quadro.
- AC-11: os 2 testes novos falham sem o desvio (2/2) e passam com ele.
- AC-11, estresse: 800 perseguições por sala (4000), jogador parado, metade encostado em paredes/obstáculos, direção inicial aleatória, `aggro_radius` forçado, até 30 s: 0 presos, 0 penetrações em parede. Sala 1 usou um inimigo emprestado.
- Custo de `_next_chase_waypoint` por inimigo: média <= 0,4 ms, p99 <= 3,4 ms, máximo 7,6 ms (máximo de 2 inimigos por sala).
- Visão e vantagem (diff): só o movimento do inimigo alertado mudou; cone, alerta, perda de alvo, rotação do olhar e cálculo de vantagem intactos. Sem obstáculo no caminho, o movimento é o anterior.

## Findings
1. **Patrulha presa (preexistente, fora do AC-11; recomendado corrigir em 007-05 ou registrar):** `sala2_larva_1` patrulha de (465,240) a (295,240) através do obstáculo (380,192,36,72) e fica parada em (428,240) desde o início da sala (60 s simulados). É um candidato provável ao "inimigo parado na sala 2". A patrulha usa `_step_enemy_toward`, não alterado.
2. **Após perder o jogador (preexistente):** a patrulha volta em linha reta; partindo de várias posições atrás de obstáculos (salas 2, 3 e 4) o inimigo não retoma a rota. Mesma causa do item 1; o contorno poderia ser reutilizado na patrulha.
3. O teste `test_chases_around_wall_to_player_hugging_it` só confere o contato; não há teste automatizado de que o desvio não altera o olhar (conferido por diff).

## Adiados para 007-05 (conhecidos)
- Descrição de item cortada no combate, rótulos de saída sob o jogador, textos de painéis encostando no topo.

## Not Verified
- Suíte completa (007-05); motor em 1280x720.
- Perseguição com o raio de visão real quando o contorno afasta o inimigo além de 1,35x `aggro_radius`, e com jogador em movimento.
- Aparência, fluidez e jogabilidade na janela (usuário).
