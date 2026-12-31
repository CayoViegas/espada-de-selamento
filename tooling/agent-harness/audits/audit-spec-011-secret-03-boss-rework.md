# Audit: spec-011 (Chefe da Secret 3 mais desafiador)

**Resultado: PASS** (revisão 2, 2026-12-31: AC-16). Independente; código e testes não editados.

## Histórico
- 1ª auditoria: FAIL (mão derivava na varredura em espera). Corrigido; 2ª: PASS.
- Revisão 1 (mãos mais fracas e laser, task 011-03): PASS.
- Revisão 2 (cabeça sem proteção, task 011-04, QA PASS).

## ACs afetados

| AC | Veredito | Evidência |
| :--- | :--- | :--- |
| 07 | PASS | Ciclos reais: 6, 3, 2, 1, 1 |
| 09 | PASS com ressalva | Suíte (bot de defesa); padrões de ataque inalterados segundo a task; ressalva do laser abaixo |
| 10 | PASS | 300 estratégias cegas sorteadas: nenhuma vitória |
| 12 | PASS | Testes de tiros, renascimento, laser e vitória por comandos na suíte |
| 13 | PASS | 454 testes OK; README descreve a luta atual |
| 16 | PASS | Com 0, 1 e 2 mãos caídas, a cabeça abaixada perde vida; a vitória derruba as mãos, sem tiros nem eventos depois |
| 14 | PASS (usuário) | Luta aprovada na janela pelo usuário, conforme informado pelo orquestrador |

- Demais ACs: PASS em auditorias anteriores; cobertos pela suíte atual.
- Vitória por comandos, 12 seeds novas: 12/12, 41-61 s, sem dano.

## spec-009, restrições, não objetivos
- AC-16: vale (ataques anunciados). AC-19: vale (subida e vitória por comandos na suíte).
- AC-14 e AC-15: a exigência das mãos derrotadas está substituída, como declara a spec-011.
- Restrições respeitadas: sem dependências, `assets/` só com `.gitkeep`, sem imports entre fases.

## Ressalvas (não reprovam)
- Vida da cabeça 10 -> 22: não estava na spec; o usuário a manteve após jogar, conforme informado pelo orquestrador.
- AC-16 diz "sempre que está abaixada", mas a cabeça que acabou de acertar o herói recolhe sem receber dano (task e README dizem isso; a spec não).
- Laser, da auditoria anterior (não remedido): só correndo, quem continua andando contra a parede após a trava pode ser atingido com reação de 0,4-0,5 s; pular resolve.
- O plano lista só as tarefas 011-01 e 011-02.
- A seção Context da spec ainda descreve o comportamento anterior à mudança.

## Comandos
- `.\venv\Scripts\python.exe -m unittest discover -s tests` (headless, UTF-8): 454 testes, OK.
- Sonda em scratchpad (`probe_f.py`).
