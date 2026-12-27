# QA: task-008-03 Cena, visual e integração

Spec: `spec-008` (AC-01–04, AC-11, AC-16–20) | Papel: `qa-reviewer` | Veredito: **PASS** | Status: `QA → Complete`

## Achados
Nenhum bloqueante.
- O1 (cosmético): `secret_01_scene.py`, `react()`, evento `"crumbled"`: a explosão de partículas percorre todas as plataformas com `gone`, então as que já tinham caído soltam partículas de novo a cada nova queda (telas 7, 9, 10). Ação opcional: emitir só para a que acabou de cair.

## ACs
| AC | Resultado | Evidência |
| :--- | :--- | :--- |
| 01 | Pass | trancado não entra com E/Enter/Espaço/X/J, mostra `[Trancado]`; quebrar a parede da fase 4 e usar o portal volta ao lobby com a flag; portal abre; sem outro `switch_to` para a fase |
| 02 | Pass | `ESC` com fade volta ao lobby; reentrar dá tela 1, 0 mortes |
| 03 | Pass | selo único após 3 conclusões; lobby `1/9` e `CONCLUÍDO`; testes de 8 para 9 sem afrouxar |
| 04 | Pass | 10 telas concluídas com WASD/Z/X, setas/Espaço/RShift e LShift; `W`/`↑` não pulam; `InputManager` sem mudança |
| 11 | Pass | `R` reinicia sem contar morte, inclusive durante a morte |
| 16 | Pass | capturas das 10 telas: perigos, plataformas, cristais, saídas e esgoto visíveis fora da luz |
| 17 | Pass | cor muda com o dash (teste); efeitos de dash, pouso e morte |
| 18 | Pass | tela final com total de mortes, espera confirmação, volta ao lado do portal |
| 19 | Pass | textos em português a 1280x720, sem `▯` nem sobreposição; HUD só cobre a linha de teto |
| 20 | Pass | suíte e `README.md` |

## Verificação
- **Verified:** suíte completa headless, 323 OK em 6 execuções (uma via PowerShell, cinco via Git Bash).
- **Verified:** sonda própria no laço real `Engine.run()` com eventos de teclado (scratchpad, fora do repositório): fluxo fase 4 → lobby → 10 telas → selo → tela final → lobby; tecla de entrada segurada (Espaço, E, Enter, X, J) não gera pulo nem dash; toques de Z/Espaço/X/LShift/RShift a 500 fps são consumidos uma vez; reaparecimento em cerca de 0,5 s. Atalhos da sonda: entrada na fase 4 por `switch_to`, teleporte junto à parede e ao portal; telas jogadas com 1 passo por quadro, pelos roteiros de `test_secret_01_rooms`.
- **Verified:** inspeção visual das 10 telas, tela final, lobby (trancado, aberto, concluído) e morte.
- **Verified:** falha de tempo em `stage_06` é flutuação: `stage_06` e `src/shared` sem diff; mediana 2,7 ms, máximo 3,3 ms em 20 medições de 30 quadros (limite 10 ms). Fase nova: 1,3–2,5 ms médios; primeiro quadro de cada tela 9–18 ms (montagem de cache).
- **Not Verified:** janela real, sensação dos controles, animações e ritmo (AC-21, usuário).
