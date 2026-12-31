# Task 011-04: Cabeça sem proteção

Spec: `spec-011` | Origem: pedido do usuário | ACs: 09, 10, 12, 13, 16 | Status: Complete (QA PASS: qa/qa-task-011-04-unguarded-head.md)

## Arquivos
- `src/{entities,systems,scenes}/secret_03_tower/`, `tests/test_secret_03_*.py`, `README.md`

## Escopo
- Nota do orquestrador: a vida 22 da cabeça foi decisão da implementação, informada ao usuário e ajustável a pedido dele.
- A cabeça abaixada recebe dano com ou sem mãos vivas; vencê-la encerra a luta.
- Remover o sinal de proteção (cadeado, anel, "PROTEGIDA!" e textos que mandem derrotar as mãos).
- Manter: cabeça abaixada para receber dano, golpe que acerta recolhe sem abertura.
- Conferir que estratégias cegas continuam sem vencer.

## Evidência

### Mudanças
- Cabeça abaixada recebe dano com qualquer número de mãos; na vitória as mãos são destruídas junto (sem laser, golpe, tiro, carga ou renascimento) e viram entulho.
- Removidos: cadeado, anel, "PROTEGIDA!", `boss_protected`, `blocked_steps`, estado "Cabeça protegida/exposta" no HUD. Banners: "Uma mão caiu!", "As duas mãos caíram!", "A mão voltou!". README atualizado.
- **AC-10, vida da cabeça 10 -> 22** (`HEAD_HP`): com 10, caminhada em ritmo fixo com golpe periódico vencia 26 de 3.096 combinações (30 a 47 s). Com 22 (total de golpes da luta anterior, 6+6+10), nenhuma. Cadência, descansos e tiros inalterados; sem novo bloqueio. Alternativas medidas e descartadas: 14/18/20 de vida (7/1/1 vitórias), limite de 1 ou 2 golpes por mergulho (5/20 vitórias).
- HUD: barra da cabeça (22 células) e da mão direita reposicionadas.

### Testes substituídos (exigiam a proteção)
- `test_the_head_is_protected_while_any_hand_lives` -> `test_a_lowered_head_takes_damage_with_two_one_or_no_hands`
- `test_without_hands_a_hit_on_a_high_head_does_not_say_protected` -> `test_a_hit_on_a_head_that_is_not_lowered_does_nothing`
- `test_a_revived_hand_protects_the_head_and_attacks_again` -> `test_a_revived_hand_attacks_again_and_does_not_guard_the_head`
- `test_a_blocked_head_is_signalled`, `test_the_protected_message_*` (3) -> `test_nothing_says_the_head_is_guarded_by_the_hands` (o rótulo "VOLTANDO!" deixou de ter teste de posição)
- Ajuste: a asserção "Cabeça protegida" do fluxo agora exige a ausência de "protegida"; `boss_bot` golpeia a cabeça sempre que ela descansa (`hands=False` ignora as mãos).

### Verificado
- Suíte: `unittest discover -s tests` = 454 testes, OK (uma execução simultânea à varredura falhou só em 2 testes de tempo de desenho, fases 3 e 4).
- Varredura cega com o código final: 7.606 execuções (parado, pulos, ritmo, ritmo com pausas, ritmo com pulos; até 30 seeds), 0 vitórias.
- Bot vencedor, 20 seeds: atacando mãos e cabeça, 20/20 em 43-77 s (mediana 55); ignorando as mãos, 20/20 em 70-103 s (mediana 85). Antes desta task: 29-99 s.

### Não verificado
- Aparência, HUD e dificuldade na janela (AC-14, usuário): `.\venv\Scripts\python.exe main.py`.
