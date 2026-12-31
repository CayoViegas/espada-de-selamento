# A Espada de Selamento

Protótipo jogável em Python (`pygame-ce`) de **A Espada de Selamento** — um jogo retrô antológico onde cada fase explora um gênero diferente, acessíveis a partir do **Santuário dos Portais (Lobby)**.

---

## Pré-requisitos

- **Python 3.10 ou superior** instalado ([python.org](https://www.python.org/downloads/)).
  - *No Windows, durante a instalação do Python, lembre-se de marcar a opção **"Add Python to PATH"**.*

---

## Como baixar e executar

### 1. Baixe o projeto
Você pode clonar o repositório com Git:
```bash
git clone <URL_DO_REPOSITORIO>
cd espada-de-selamento
```
*(Ou clique no botão verde **Code → Download ZIP** no GitHub, extraia a pasta e abra o terminal dentro dela.)*

### 2. Instale a dependência (`pygame-ce`)
```bash
pip install -r requirements.txt
```

<details>
<summary>Opcional: usando ambiente virtual (venv)</summary>

```bash
python -m venv venv
# No Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# No Linux / macOS:
source venv/bin/activate

pip install -r requirements.txt
```
</details>

### 3. Execute o jogo
```bash
python main.py
```

---

## Controles e Fases Disponíveis

### Atalhos Universais (dentro de qualquer fase)
- **`ESC`**: Voltar ao Santuário (Lobby)
- **`R`**: Reiniciar a fase atual

### Santuário dos Portais (Lobby)
- **`WASD` / `Setas`**: Caminhar entre os portais
- **`E` / `Espaço`**: Entrar no portal ativo

### Fases Jogáveis
| Fase | Estilo | Controles Principais |
| :--- | :--- | :--- |
| **Stage 1: Cidade dos Murmúrios** | Top-Down (Zelda / Isaac) | `WASD / Setas`: Mover • `Espaço / J / X`: Espada • `E / Enter`: Entrar no poço |
| **Stage 2: Ruínas Sagradas** | Duelo *Timing Hero* (Boss) | `▲ / ▼ / ◄`: Esquivas • `Z`: Parry • `X`: Ataque / Crítico |
| **Stage 3: Floresta dos Ecos** | Labirinto *Bomberman* | `Setas / WASD`: Grid • `Espaço / Z / X`: Runa de Luz |
| **Stage 4: Cidadela dos Esquecidos** | *Castlevania / Mega Man X-Zero* | `Setas`: Mover • `Z`: Pulo / Wall-Jump • `▼+Z`: Descer • `X`: Combo / Giro Aéreo • `A`: Dash |
| **Stage 5: Colina da Floresta** | *Action-Pong Boss Battle* | `▲ / ▼`: Mover • `X / Espaço`: Super Smash (Crítico na Cabeça) • `Z / Shift`: Dash Vertical |
| **Stage 6: Pináculo da Torre** | *Tower Defense (Old One's Army)* | `Setas / AD`: Mover • `Z / Espaço`: Pular • `X / J`: Espada • `1 / E`: Torreta • `2 / 3`: Espadas Voadoras • `Enter`: Pular Espera |
| **Stage 7: Caverna do Vazio** | RPG solo por turnos (*EarthBound*) | `WASD / Setas`: Mover / Menu • `Espaço / J / X / Z`: Golpe no mapa • `E / Enter`: Interagir • `E / Enter / Espaço`: Confirmar • `◄ / ►` ou `A / D`: Paginar itens no combate • `Z / Backspace`: Voltar • `I / TAB`: Mochila (`X / Delete`: Descartar) |
| **Secret 1: Os Esgotos** | Plataforma de precisão (10 telas) | `WASD / Setas`: Mover e mirar • `Z / Espaço`: Pular • `X / Shift`: Dash • `R`: Reiniciar a tela • `ESC`: Santuário |
| **Secret 2: O Hipercubo Fraturado** | Plataforma + *Level Shifter* 2x3 | `WASD / Setas`: Mover • `Espaço / W`: Pular • `TAB / Shift`: Modo Shifter |
| **Secret 3: Interior da Torre** | Escalada com espada + chefe gigante | `WASD / Setas`: Mover e mirar • `Z / Espaço`: Pular • `X / J`: Espada • `▼ + pulo`: Descer • `R`: Voltar ao ponto de controle • `ESC`: Santuário |

### Stage 4: Cidadela dos Esquecidos
- **Item escondido:** a parede rachada no topo da torre do campanário guarda um item que aumenta a vida máxima de 6 para 8 (só nesta fase) e enche a vida. Depois de coletado, o bônus vale até o jogo ser fechado.

### Secret 1: Os Esgotos
- **Acesso:** o portal começa trancado. Na primeira sala da Stage 1 há um poço junto à parede sul: chegue ao lado dele e pressione `E` ou `Enter`. O progresso vale enquanto o jogo está aberto.
- **Objetivo:** atravessar 10 telas escuras; a última é uma fuga com o esgoto subindo. Concluir rende um selo e mostra o total de mortes.
- **Movimento:** segurar o pulo sobe mais alto; encostado numa parede dá para deslizar e pular para longe; o dash vai em 8 direções, uma vez por salto, e recarrega no chão ou em um cristal. A cor do capuz mostra se o dash está disponível.
- **Perigos:** espinhos, água tóxica e abismos levam de volta ao início da tela; plataformas podres desmoronam.
- **Sair:** `ESC` volta ao Santuário, e a fase recomeça da primeira tela.

### Secret 2: O Hipercubo Fraturado
- **Acesso:** o portal começa trancado. Na clareira da rota difícil da Stage 3, há árvores mais escuras que as demais a leste: exploda-as com uma Runa de Luz e siga a trilha (o progresso vale enquanto o jogo está aberto).

### Secret 3: Interior da Torre
- **Acesso:** o portal começa trancado. Ele abre depois que as portas da torre, na Stage 6, são usadas (o progresso vale enquanto o jogo está aberto).
- **Objetivo:** subir a torre e derrotar o Colosso no topo. Vencer rende um selo.
- **Combate:** só a espada. Ela golpeia para os lados, para cima (`W`/`▲` + golpe) e, no ar, para baixo (`S`/`▼` + golpe).
- **Vida:** 6 pontos, com um instante de invulnerabilidade após cada golpe recebido; cair abaixo da tela custa 1. Inimigos derrotados raramente deixam um coração. Sem vida, você volta ao início da subida ou à entrada do chefe.
- **Chefe:** todo ataque é anunciado (pule a varredura, saia da coluna marcada). A cabeça pode ser ferida sempre que desce até o alcance da espada, com as mãos de pé ou não, e vencê-la encerra a luta. Um golpe que acerta o herói recolhe na hora: só quem desvia ganha a abertura.
- **Tiros da cabeça:** ela atira durante toda a luta, e mais vezes sem mãos. O brilho na boca avisa o tipo: o dardo laranja segue reto; o orbe magenta (com uma mira sobre o herói) persegue por um tempo e depois segue reto. A espada destrói os dois; cada acerto tira 1 ponto de vida.
- **Mãos que renascem:** cada mão destruída volta depois de um tempo, mesmo que a outra continue de pé, com cada vez menos vida: metade na primeira volta, um quarto na segunda e assim por diante (6, 3, 2, 1), sempre pelo menos 1. Derrubar as mãos é opcional: sem elas, só a cabeça ataca, mas atira mais.
- **Laser:** com uma mão destruída, a outra passa a alternar os golpes dela com um laser. A mira tracejada segue o herói, trava (linha contínua, "TRAVOU!") e só então o raio sai: saia da linha correndo. A espada não o corta, e o acerto tira 1 ponto de vida. Se o raio errar, a mão desce ao chão e pode ser golpeada.
- **Sair:** `ESC` volta ao Santuário, e a fase recomeça do início.
