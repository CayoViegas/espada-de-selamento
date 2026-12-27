"""Secret 1 HUD: a strip over the solid ceiling row and the final screen."""
import pygame

from src.core.constants import (
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_LIGHT_GRAY,
    COLOR_WHITE,
    INTERNAL_WIDTH,
)
from src.shared.render import gfx
from src.shared.ui.text_renderer import TextRenderer

CONTROLS_TEXT = "WASD/Setas: mover   Z/Espaço: pular   X/Shift: dash   R: reiniciar   ESC: sair"


def draw_hud(surface: pygame.Surface, room_number: int, room_count: int, room_name: str, deaths: int) -> None:
    TextRenderer.draw_panel(
        surface, pygame.Rect(0, 0, INTERNAL_WIDTH, 20), bg_color=(10, 16, 16), border_width=0
    )
    TextRenderer.draw_text(
        surface, f"{room_number}/{room_count} {room_name}", 6, 10, size=14, color=COLOR_GOLD, align="midleft"
    )
    TextRenderer.draw_text(
        surface, CONTROLS_TEXT, 355, 10, size=13, color=COLOR_LIGHT_GRAY, align="center"
    )
    TextRenderer.draw_text(
        surface, f"Mortes: {deaths}", INTERNAL_WIDTH - 6, 10, size=14, color=COLOR_WHITE, align="midright"
    )


def draw_victory(surface: pygame.Surface, deaths: int, can_confirm: bool) -> None:
    veil = gfx.layer(surface, surface.get_size(), pygame.SRCALPHA)
    veil.fill((4, 8, 8, 190))
    surface.blit(veil, (0, 0))
    box = pygame.Rect(120, 112, 400, 136)
    TextRenderer.draw_panel(surface, box, bg_color=(18, 28, 26), border_color=COLOR_GOLD, border_width=2)
    lines = [
        ("VOCÊ ESCAPOU DOS ESGOTOS!", 22, COLOR_GOLD, 26),
        ("Selo dos Esgotos conquistado!", 17, COLOR_CYAN, 52),
        (f"Mortes: {deaths}", 24, COLOR_WHITE, 83),
    ]
    if can_confirm:
        lines.append(("[Enter / Z / Espaço] Voltar ao Santuário", 15, COLOR_LIGHT_GRAY, 115))
    for text, size, color, y in lines:
        TextRenderer.draw_text(
            surface, text, INTERNAL_WIDTH // 2, box.y + y, size=size, color=color, align="center"
        )
