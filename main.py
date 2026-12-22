"""
Ponto de entrada do jogo A Espada de Selamento (The Sealing Sword).
Executa o motor Anthology Engine inicializando no Lobby Top-Down.
"""
from src.core.engine import Engine

def main():
    game = Engine()
    game.run()

if __name__ == "__main__":
    main()
