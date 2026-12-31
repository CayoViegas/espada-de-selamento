# Task 011-01: Regras do chefe

Spec: `spec-011` | ACs: 01–12 | Status: Complete (QA PASS: qa/qa-task-011-01-boss-rules.md)

## Arquivos
- `src/entities/secret_03_tower/`, `src/systems/secret_03_tower/`
- `tests/test_secret_03_boss.py` (e `test_secret_03_scene.py` se afetado)

## Escopo
- Ritmo mais rápido, tiros retos e teleguiados da cabeça, renascimento individual das mãos com vida cheia, fim da vitória por ritmo fixo.
- O visual fica para a 011-02.

## Evidência

### Arquivos
- `secret_03_boss.py` (`Shot`, fase `reviving`), `secret_03_boss_fight.py` (ritmo, tiros, renascimento; estado e eventos no docstring), `tests/test_secret_03_boss.py`.

### Tempos (steps a 120/s; antes -> agora)
- Intro 120->90, pausa 72->48, avisos slam/dive/sweep 108/132/120->76/92/84, golpes 30/48->22/34, varredura 260->340 px/s, descansos mão/cabeça protegida/exposta 168/120/216->120/84/150, retorno 72->52.
- Renascimento: 1440 (12 s) + 120 de aviso, vida cheia.
- Tiros: aviso 78; intervalo 300 com mãos, 40 sem; reto 170 px/s; teleguiado 105 px/s, persegue 180 steps; vida máxima 600.

### Decisões
- Relógio dos tiros parado enquanto a cabeça golpeia/descansa e durante a varredura.
- A varredura segura o aviso na parede até não haver tiro no ar. Golpe vertical (slam/dive) e tiro podem coexistir.

### Testes antigos ajustados
- Aviso mínimo 90->72 steps; dano por tiro não exige `connected` (AC-01, AC-04).
- "Sempre dá para desviar": mais longo, com 2/1/0 mãos e tiros; o bot agora prevê o que está na tela.
- "Mão destruída não ataca mais": mantém a mão caída na marra (renascimento testado à parte).
- "Ataque que acerta recua": espera o golpe conectar, não qualquer dano.
- Vitória por comandos: `hand_destroyed >= 2` e exige renascimentos (AC-06).

### Verified
- Vermelho antes: ritmo fixo vencia 14 casos no código antigo; 261 padrões agora não vencem.
- Suíte completa: 430 testes OK.
- Bot só de defesa (desvia e corta tiros): 0 dano em 270 lutas de 120 s (30 seeds, 3 posições, 0/1/2 mãos caídas).
- Bot vencedor (só estado visível), 16 seeds desde a subida: 16/16, 20-197 s (mediana ~67 s), 0-7 renascimentos, 0 dano.

### Correções do QA (`qa-task-011-01-boss-rules.md`)
- AC-09: relógio dos tiros parado também no `return` da cabeça; recarga interrompida repete o aviso inteiro (78) com a cabeça já no alto. Intervalo com mãos 300->240 para manter a frequência (11-15 tiros/min parado; 32 sem mãos).
- Morte e golpe final no mesmo step: a morte prevalece (golpes não contam com vida 0); só `restart`, sem selo.
- Testes novos (vermelhos antes): recarga segurada pelo mergulho, golpe duplo (regras e cena), e "nada sai da cabeça baixa" agora cobre a subida.
- Reverificado: suíte 433 testes OK; bot de defesa 270/270 sem dano; bot vencedor 16/16, 18-100 s (mediana ~55 s), 0-3 renascimentos (substitui os números acima).

### Correção da auditoria (`audit-spec-011-secret-03-boss-rework.md`)
- Varredura em espera não zerava `velocity`: a mão derivava para fora da arena. Agora reinicia a fase `warn` parada (`begin(WARN, 1)`). Nenhum outro ponto prolonga uma fase mantendo velocidade.
- Testes de posição (vermelhos antes, até 94 px abaixo do chão): mão parada na parede durante a espera, golpe na altura do chão até a parede oposta; o teste de várias seeds confere altura e limites.
- Reverificado: suíte 439 testes OK; parado, 347 de 350 varreduras acertam; bot de defesa 0 dano em 270/270; 400 estratégias cegas x 8 seeds sem vitória (menor vida da cabeça 2/10); bot vencedor 16/16, 18-106 s (mediana ~49 s), 0-6 renascimentos, sem dano (substitui os números acima).
- Os testes de tempo de desenho da Secret 1 falharam uma vez com a máquina carregada; passam isolados e na execução seguinte.

### Not Verified
- Esquiva sem usar a espada nos tiros: o bot leva dano em parte das lutas; não está provado que sempre haja saída só andando/pulando (AC-09 depende da espada, AC-05).
- Dificuldade e leitura na janela (AC-14). Visual dos tiros/renascimento é a 011-02.
- `README.md` (AC-13) fora dos arquivos desta task.
