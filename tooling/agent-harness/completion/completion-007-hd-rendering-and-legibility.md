# Completion Report: spec-007 — Renderização em 1280x720 e legibilidade

- **Spec:** `tooling/agent-harness/specs/spec-007-hd-rendering-and-legibility.md`
- **Completed:** 2026-12-27
- **Execution:** Standard/Full; `task-coder`, `qa-reviewer` e `spec-auditor` independentes.

## Delivered
- Camada de escala `src/shared/render/`: desenho em 1280x720, lógica em 640x360.
- Setas, losangos e estrelas desenhados como geometria pelo `TextRenderer`.
- Commits (feitos pelo usuário): `09ed7f7`, `00665bd`.

## Legibility Fixes (AC-09–AC-13)
- Lobby: caixa de informação abaixo da sala.
- Fase 1: painel superior de 300 para 270 px (cobria a porta norte).
- Fase 2: texto de controles centralizado; aviso de combate em y=90.
- Secreta 2: texto da chave com margem; título centralizado na vertical.
- Fase 3: faixa de rota inteira; letras do minimapa centralizadas, sem sombra preta.
- Fase 4: números de combo centralizados, sem sombra preta.
- Fases 3–6: textos centralizados na vertical em painéis, faixas e rodapés.
- Fontes: linha de base corrigida em trechos acentuados com símbolos; supersampling.
- Fase 7: perseguição contorna obstáculos; descrições e mensagens quebram linha; rótulos de saída acima da porta.

## Accepted Scope Addition
- Na fase 7, a patrulha e o retorno à patrulha também contornam obstáculos (achado F1 da auditoria; altera a trajetória de `sala2_larva_1`). Aceito pelo usuário em 2026-12-27.

## Verification
- **Verified:** AC-01–AC-15, `PASS` em `audits/audit-spec-007-hd-rendering-and-legibility.md`; 266 testes headless OK.
- **User Verified:** AC-16 em 2026-12-27: todas as fases testadas na janela, "fluido e bonito"; correção da patrulha aprovada.

## Known Limitations
- Travadinha de menos de 1 s ao entrar na fase 7 pela primeira vez no teste. Não reproduzida sem janela (carga 1 ms, primeiro quadro 12 ms); causa não identificada.
- Perto de um portal, a caixa do lobby substitui a barra de controles (some a dica `ESC: Menu`).
- Imagens da fase 7 lidas do disco são reduzidas ao tamanho lógico e ampliadas 2x; rever quando chegar o primeiro asset.
- Textos da fase 6 sem acentos; espaçamento em "PAR A"; faixa de checkpoint da fase 4 encosta no minimapa.
- Fora de 1280x720 a ampliação é por vizinho mais próximo.
- O teste de texto em painéis cobre só o estado inicial de cada tela.
