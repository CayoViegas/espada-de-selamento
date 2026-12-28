# QA: task 010-01 (spec-010), acessos das fases secretas

**Resultado: PASS** (sem defeitos bloqueantes). Jogo na janela: Not Verified (AC-12, usuário).

## Verified
- `unittest discover -s tests` (PYTHONUTF8=1, SDL dummy): 402 testes, OK. Os avisos "Stage 'lobby' is not registered" são de testes que não registram o lobby.

| AC | Resultado | Evidência |
| :--- | :--- | :--- |
| 01 | PASS | `unlocked_stages == {"stage_01"}`; três flags `_unlocked` falsas; lobby trata todo `secret_*`; `E`/`X` no portal trancado não entra. Grep em `src/` sem outro caminho que suponha a Secret 2 aberta. |
| 02 | PASS | Poço só na sala 1, `bottom` igual ao da arena, centrado; `E`/`Enter` leva a (320, 230) junto ao portal aberto. |
| 03 | PASS | Não sólido; sem sobreposição com pilares, potes, inimigos ou spawn (100, 200). Passar por cima, `Espaço`/`X`/`J` e `E` segurado desde antes não acionam. Alcance: 10 px além da borda. Morto, `R`, `ESC` + `E`, salas 2 a 5 não liberam; reentrada volta à sala 1 sem liberar. Captura offscreen: poço e aviso legíveis, sem HUD por cima. |
| 04 | PASS | Runa abre a árvore de `hard_1` (12, 6); a passagem libera só a Secret 2 e leva a (480, 200); `ESC` no fade não libera; flag de warp consumida. Luminância abaixo de 60% das demais; captura offscreen confirma contraste forte. |
| 05 | PASS | Stage 6 sem alteração no diff; flag e warp intactos e cobertos por teste existente. |
| 06 | PASS | Nenhum código volta flags `_unlocked` para falso; selos e `TOTAL_SEALS` sem alteração; teste dos 10 selos passa. |
| 10 | PASS (parte da 010-01) | `tests/test_secret_access.py` cobre portais trancados, poço e árvores. O item é da 010-02. |
| 11 | PASS (parte da 010-01) | Suíte passa; `README.md` descreve os três acessos. |

- Restrições: sem dependências, sem arquivos em `assets/`, sem import entre fases.

## Observações (não bloqueiam)
- `README.md` e a flag da parede rachada da Stage 4 ainda abrem a Secret 1: esperado até a 010-02.
- O painel direito do HUD da fase 3 cobre parte da trilha externa de árvores escuras (já existia); ficam visíveis a árvore do perímetro e as das pontas. Conferir na janela.
- O teste da passagem força o tile (11, 6) a chão; no mapa real há um arbusto ali, que precisa ser explodido antes da árvore (mapa inalterado).
- `tests/test_secret_03_scene.py:85` ainda usa a flag removida `secret_03_discovered` como dado de teste; inofensivo.

## Not Verified
- Janela real: descoberta e aparência do poço, contraste das árvores, fade e chegada ao lobby.
