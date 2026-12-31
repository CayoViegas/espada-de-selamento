"""Secret 3 HUD: health of the player and of the boss, controls and the final screen."""
import pygame

from src.core.constants import (
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_LIGHT_GRAY,
    COLOR_WHITE,
    INTERNAL_WIDTH,
)
from src.entities.secret_03_tower import secret_03_layout as layout
from src.entities.secret_03_tower.secret_03_boss import HEAD_HP, REVIVING
from src.scenes.secret_03_tower.secret_03_boss_renderer import REVIVE
from src.shared.render import gfx
from src.shared.ui.text_renderer import TextRenderer
from src.systems.secret_03_tower.secret_03_boss_fight import REVIVE_WARNING
from src.systems.secret_03_tower.secret_03_session import MAX_HP

CONTROLS_TEXT = "WASD/Setas: mover   Z/Espaço: pular   X/J: espada   ↓+pulo: descer   R: reiniciar   ESC: sair"


def heart_points(x: float, y: float, size: float) -> list[tuple[float, float]]:
    shape = ((0, -0.2), (0.22, -0.45), (0.5, -0.2), (0.42, 0.1), (0, 0.5), (-0.42, 0.1), (-0.5, -0.2), (-0.22, -0.45))
    return [(x + px * size, y + py * size) for px, py in shape]


def _bar(surface, label: str, x: int, part_hp: int, full: int, color) -> None:
    TextRenderer.draw_text(surface, label, x, 10, size=14, color=COLOR_WHITE, align="midright")
    for index in range(full):
        cell = (x + 5 + index * 7, 5, 6, 10)
        gfx.rect(surface, color if index < part_hp else (52, 46, 62), cell)


def _hand_bar(surface, label: str, x: int, hand) -> None:
    """A coming-back fist refills its bar in violet before it counts as alive."""
    if hand.phase == REVIVING:
        filled = int(hand.max_hp * (1 - hand.steps_left / REVIVE_WARNING))
        _bar(surface, label, x, filled, hand.max_hp, REVIVE)
    else:
        _bar(surface, label, x, hand.hp, hand.max_hp, (175, 190, 205))


def draw_hud(surface: pygame.Surface, session) -> None:
    TextRenderer.draw_panel(
        surface, pygame.Rect(0, 0, INTERNAL_WIDTH, 20), bg_color=(12, 10, 20), border_width=0
    )
    TextRenderer.draw_text(surface, "Vida", 6, 10, size=14, color=COLOR_GOLD, align="midleft")
    for index in range(MAX_HP):
        points = heart_points(40 + index * 13, 10, 11)
        gfx.polygon(surface, (240, 70, 105) if index < session.hp else (60, 40, 56), points)
        gfx.polygon(surface, (255, 190, 205), points, 1)

    if not session.in_arena:
        climbed = (layout.FLOOR.top - session.player.hitbox.bottom) / (layout.FLOOR.top - layout.ARENA_FLOOR.top)
        TextRenderer.draw_text(
            surface, CONTROLS_TEXT, 342, 10, size=13, color=COLOR_LIGHT_GRAY, align="center"
        )
        TextRenderer.draw_text(
            surface, f"Subida {round(min(max(climbed, 0), 1) * 100)}%", INTERNAL_WIDTH - 6, 10,
            size=14, color=COLOR_CYAN, align="midright",
        )
        return
    boss = session.boss
    left, right = boss.hands
    _hand_bar(surface, "Mão esq.", 178, left)
    _bar(surface, "Cabeça", 278, boss.head.hp, HEAD_HP, (255, 130, 70))
    _hand_bar(surface, "Mão dir.", 510, right)


def draw_victory(surface: pygame.Surface, seals: int, total: int, can_confirm: bool) -> None:
    veil = gfx.layer(surface, surface.get_size(), pygame.SRCALPHA)
    veil.fill((8, 4, 16, 180))
    surface.blit(veil, (0, 0))
    box = pygame.Rect(120, 112, 400, 136)
    TextRenderer.draw_panel(surface, box, bg_color=(26, 20, 38), border_color=COLOR_GOLD, border_width=2)
    lines = [
        ("O COLOSSO DA TORRE CAIU!", 22, COLOR_GOLD, 28),
        ("Selo da Torre conquistado!", 18, COLOR_CYAN, 58),
        (f"Selos: {seals}/{total}", 20, COLOR_WHITE, 84),
    ]
    if can_confirm:
        lines.append(("[Enter / Z / Espaço] Voltar ao Santuário", 15, COLOR_LIGHT_GRAY, 115))
    for text, size, color, y in lines:
        TextRenderer.draw_text(
            surface, text, INTERNAL_WIDTH // 2, box.y + y, size=size, color=color, align="center"
        )
