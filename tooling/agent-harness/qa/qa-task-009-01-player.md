# QA 009-01: Jogador, espada e plataformas

Spec: `spec-009` | ACs: 04–06 | **Veredito: PASS**

## Verified (SDL dummy)
- `.\venv\Scripts\python.exe -m unittest tests.test_secret_03_physics tests.test_project_structure_and_imports`: 25 testes, 24 OK, 1 falha conhecida.
  - Falha: `test_stage_specific_modules_carry_subpackage_and_filename_prefix`, "Unknown stage subpackage 'src/entities/secret_03_tower'" (registro na 009-04).
  - O teste para nesse ponto; prefixos `secret_03_` e imports dos quatro módulos foram conferidos à parte: só stdlib, `pygame` e módulos da própria fase. Importação limpa e ciclos passam.
- Sondagem adversarial (script temporário fora do repositório):
  - Pulo: sobe 53,1 px; corrida cobre 85,6 px; degrau de 48 px alcançado.
  - Plataformas em y = 260, 0, -1900, -2160 e 4000: apoio estável por 1200 passos, `↓`+pulo desce, subida por baixo pousa em cima.
  - Plataformas empilhadas: segurar `↓`+pulo desce só um nível.
  - 300 sequências aleatórias de 2000 passos: 0 sobreposições com sólidos, 0 acertos repetidos no mesmo golpe.
- AC-04 (parte desta tarefa): comandos abstratos, pulo e golpe só na borda de pressionar, `↓`+pulo não atravessa sólido.
- AC-05: lados, cima e baixo só no ar; sem projéteis.
- AC-06: plataformas de mão única.
- Escopo: nenhum arquivo existente de código ou teste alterado.

## Observações (não bloqueiam)
1. Golpe para baixo: ao pousar, a área some; um novo pulo dentro da janela ativa (18 passos) a reativa. Continua só no ar e não repete acerto.
2. Inverter a direção e golpear exatamente no passo em que o golpe anterior expira: anda para o novo lado, golpeia para o antigo (janela de 1 passo, 8 ms).
3. Alvo inteiramente dentro da hitbox do jogador não é atingido pelo golpe lateral (a área começa na borda do corpo). Considerar em 009-02 (contato e invulnerabilidade).
4. Golpe apertado durante um golpe em curso é ignorado, sem buffer; direção travada até o fim do golpe (0,28 s). Avaliar na janela.
5. Testes não cobrem pousar e pular de novo no mesmo golpe nem descida com plataformas empilhadas.

## Not Verified
- Mapeamento de teclas (AC-04): é da 009-04.
- Sensação dos controles e hitboxes na janela: usuário (AC-21).
