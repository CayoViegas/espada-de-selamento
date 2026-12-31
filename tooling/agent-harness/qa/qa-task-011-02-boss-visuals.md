# QA 011-02: Visual e README do chefe

Spec: `spec-011` | ACs: 02-06, 13 (parte visual e README) | Resultado: **PASS**

## Verified
- `-m unittest discover -s tests` (headless, UTF-8): 438 testes, OK.
- Capturas 1280x720 próprias, de quadros reais da cena jogados pelo bot (vida reposta) e de estados forçados.
- AC-02/03: dardo laranja e orbe magenta distinguíveis (forma e cor), corpo coerente com o rect 12x12; pontos em órbita só enquanto persegue.
- AC-04: aviso reto (brilho e linha) e teleguiado (arcos e mira); em espera, só a brasa; retomada recomeça o aviso.
- AC-05: fim de tiro gera partículas (código e teste). A destruição pela espada é regra (011-01).
- AC-06: entulho, "VOLTANDO!", contorno que enche, barra violeta, faixa ao voltar.
- Barra do chefe e HUD sem corte; nenhum ▯ nas capturas; sem colisão entre textos nas situações simultâneas geradas.
- AC-13 (README): confere com `BossFight` e com o visual.
- `assets/` só com `.gitkeep`.

## Observações menores (não bloqueiam)
- "PROTEGIDA!" (fixo em y >= 200) pode cruzar o rosto da cabeça enquanto ela sobe; segue legível, mas com pouco contraste.
- Se a cabeça prepara o mergulho sobre a casa de uma mão renascendo, o contorno e o "VOLTANDO!" ficam por cima do rosto (caso forçado).

## Not Verified
- Janela real: animação, leitura em movimento, tremor e dificuldade (AC-14, usuário).
- Impacto de tiro no jogador não apareceu nas capturas jogadas (o bot desviou).
