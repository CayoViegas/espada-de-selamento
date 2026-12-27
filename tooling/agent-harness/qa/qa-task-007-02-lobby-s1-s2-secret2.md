# QA: Task 007-02 (lobby, fases 1 e 2, secreta 2)

Spec: `spec-007` (AC-03, 04, 09, 12) | Verdict: **Pass** (findings não bloqueantes)

## Verified
- `unittest tests.test_lobby tests.test_stage_01_sword tests.test_stage_02_timing tests.test_secret_02_shifter tests.test_render_canvas` (drivers dummy): 88 testes OK.
- AC-03: nenhum `pygame.draw.*`, `pygame.Surface(` ou `font.render` nos arquivos do escopo; nenhuma conta de escala nas fases.
- AC-04: capturas `Surface` 1x contra `Canvas` 2x (fora do repositório) de lobby (cada portal), fase 1 (salas, porta aberta, derrota, vitória), fase 2 (travessia, cutscene, cada ataque, atordoado, selo, vitória, derrota) e secreta 2 (normal, aviso, shifter, vitória): mesma composição, sem frestas nem `▯`. Alguns estados foram forçados por atributos.
- Medição dos retângulos de texto em `Canvas` 2x: nenhum texto fora da tela ou atravessando painel; as únicas sobreposições são rótulos de módulo cobertos pelo painel de vitória da secreta 2 (ordem de desenho correta).
- AC-09: caixa em y 320–358, abaixo da sala; não cobre portais nem o herói na posição mais baixa. Esconde só a barra de controles.
- AC-12: chave e aviso centrados e com margem nas duas caixas.
- Ajustes AC-13 da tarefa (painel da fase 1, controles e aviso da fase 2): sem novas sobreposições.

## Findings
1. Linha de base em texto com símbolos (`text_renderer.py`, escopo 007-01): a causa não são os parênteses. Trechos com acento alto (`Ó`, `Ã`) são renderizados pelo `font.render` com linhas extras no topo, e `_render` alinha os trechos pelo topo, então o trecho acentuado desce (1 px lógico em 1x, 2–3 px físicos em 2x). Visível em "★ SEGUNDO SELO CÓSMICO ★ (PRESSIONE [X]...": "SEGUNDO SELO CÓSMICO" fica abaixo de "(PRESSIONE...". Cosmético; sugestão para 007-05: compensar a altura extra de cada trecho.
2. No texto 2x há espaçamento irregular entre letras em algumas palavras ("T RANCADO", "Sel ecionar", "PAR A"). Legível; vem da renderização de texto da 007-01. Conferir na janela.
3. Perto de um portal, a dica "ESC: Menu" do lobby deixa de aparecer (consequência da posição da caixa).

## Not Verified
- Suíte completa (tarefas em paralelo), desempenho (AC-06).
- Aparência, fluidez e jogabilidade na janela (usuário, AC-16).
