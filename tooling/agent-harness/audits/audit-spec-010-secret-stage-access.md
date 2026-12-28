# Audit: spec-010 (novos acessos das fases secretas)

**Veredito: PASS** (AC-01 a AC-11, restrições e não objetivos). **AC-12 pendente** (usuário). Nenhum achado bloqueante.

## Verificação
- `PYTHONUTF8=1`, SDL dummy, `python -m unittest discover -s tests`: 413 testes, OK (os avisos "Stage 'lobby' is not registered" não são falhas).
- Revisão do diff completo de `src/`, `tests/`, `README.md` e spec, incluindo os arquivos não rastreados.
- Capturas próprias offscreen: poço na sala 1 da fase 1 e árvores de `hard_1`.

## Critérios
| AC | Resultado | Evidência |
| :--- | :--- | :--- |
| 01 | PASS | `unlocked_stages == {"stage_01"}`; três flags `_unlocked` falsas; lobby trata todo `secret_*`; pedestal da Secret 2 com `[Trancado]`. |
| 02 | PASS | `SecretWell` só na sala 1, na borda sul e centrado; `E`/`Enter` liga `secret_01_unlocked` e chega em (320, 230), junto ao portal. |
| 03 | PASS | Não sólido, visível na captura; passar por cima e `Espaço`/`X`/`J` não acionam (testes). |
| 04 | PASS | Paleta escura confirmada na captura. No mapa real, um arbusto em (11,6) precede a árvore em (12,6); ambos são destrutíveis. A passagem liga só `secret_02_unlocked` e chega em (480, 200). |
| 05 | PASS | Fase 6 fora do diff; `secret_03_unlocked` continua em `stage_06_combat.py`. |
| 06 | PASS | Nenhum código em `src/` volta flags de acesso para falso; concessão e total de selos fora do diff. |
| 07 | PASS | Parede quebra como antes; o item substitui o portal; a fase 4 não liga flag secreta nem muda de cena pela alcova. |
| 08 | PASS | `player_max_hp` 6 para 8 só na fase 4, vida cheia, aviso em português, HUD com 8 segmentos (testes). |
| 09 | PASS | Flag em `GameState`; vale em renascimento, reinício e reentrada; item não reaparece. |
| 10 | PASS | `tests/test_secret_access.py` e `tests/test_stage_04_life_item.py`. |
| 11 | PASS | Suíte passa; `README.md` descreve os três acessos e o item. |
| 12 | PENDENTE | Verificação do usuário na janela. |

## Restrições e não objetivos
- Sem dependências novas; `assets/` só com `.gitkeep`; sem import entre fases (teste estrutural na suíte).
- Fases secretas sem mudança de conteúdo; sem salvamento em disco; controles não centralizados. Nenhuma mudança alheia ao escopo nas fases 1, 3, 4 e 6.

## Processo
- `Draft -> Approved` registrado; plano, 2 tarefas `Complete` e 2 QAs PASS presentes.
- Achado menor do QA 010-02 (espaço em `self.respawn_pos:`) já não aparece no diff.
- Spec permanece em `QA`; não marcar `Complete` antes da AC-12.
- Os arquivos novos desta spec não citam o que o usuário pediu para omitir dos documentos.

## Itens desatualizados (não bloqueiam)
- `tests/test_secret_01_scene.py:103`: nome `test_ac01_cracked_wall_flag_opens_the_portal` cita o acesso antigo (o teste só liga a flag).
- `tests/test_secret_03_scene.py:85`: usa a flag removida `secret_03_discovered` como dado de teste; inofensivo.
- `.agent-harness/skills/repo-awareness/SKILL.md`: não descreve acessos, então nada contradiz a spec. O mapa omite `secret_03_` (anterior a esta spec) e os testes novos.

## Para conferir na AC-12
- O painel direito do HUD da fase 3 cobre a maior parte da trilha externa de árvores escuras (já existia); ficam visíveis a árvore do perímetro e as das pontas.
