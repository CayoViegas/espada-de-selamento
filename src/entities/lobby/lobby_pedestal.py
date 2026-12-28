"""Lobby portal pedestals entity and default sanctuary portal catalog."""
import math
import pygame
from src.core.constants import (
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_GOLD,
    COLOR_GREEN,
    COLOR_MID_GRAY,
    COLOR_ORANGE,
    COLOR_PURPLE,
    COLOR_RED,
    COLOR_WHITE,
)
from src.shared.render import gfx


class Pedestal:
    PEDESTAL_RADIUS = 20
    INTERACTION_RADIUS = 42
    PULSE_SPEED = 3.0
    BASE_WIDTH = 36
    BASE_HEIGHT = 24

    def __init__(
        self,
        stage_id: str,
        title: str,
        genre: str,
        x: int,
        y: int,
        color: tuple[int, int, int],
        is_ready: bool = True,
        locked_text: str = "[Em Desenvolvimento - Futuro]",
    ):
        self.stage_id = stage_id
        self.title = title
        self.genre = genre
        self.x = x
        self.y = y
        self.color = color
        self.is_ready = is_ready
        self.locked_text = locked_text
        self.pulse = 0.0
        self.rect = pygame.Rect(
            x - self.BASE_WIDTH // 2,
            y - self.BASE_HEIGHT // 2,
            self.BASE_WIDTH,
            self.BASE_HEIGHT,
        )

    def update(self, dt: float):
        self.pulse = (self.pulse + dt * self.PULSE_SPEED) % (math.pi * 2)

    def is_near(self, player_x: float, player_y: float) -> bool:
        dist = math.hypot(self.x - player_x, self.y - player_y)
        return dist <= self.INTERACTION_RADIUS

    def draw(self, surface: pygame.Surface, is_cleared: bool = False):
        # Stone base
        gfx.rect(
            surface,
            COLOR_DARK_GRAY,
            (self.x - 18, self.y - 12, self.BASE_WIDTH, self.BASE_HEIGHT),
            border_radius=4,
        )
        gfx.rect(
            surface,
            (45, 50, 68),
            (self.x - 16, self.y - 10, self.BASE_WIDTH - 4, self.BASE_HEIGHT - 4),
            border_radius=3,
        )

        # Mystical portal aura
        pulse_offset = math.sin(self.pulse) * 3
        glow_size = int(self.PEDESTAL_RADIUS + pulse_offset) if self.is_ready else self.PEDESTAL_RADIUS - 4
        portal_color = self.color if self.is_ready else COLOR_MID_GRAY

        gfx.circle(surface, portal_color, (self.x, self.y), glow_size, width=2)
        inner_color = (
            min(255, portal_color[0] + 50),
            min(255, portal_color[1] + 50),
            min(255, portal_color[2] + 50),
        ) if self.is_ready else (40, 40, 45)
        gfx.circle(surface, inner_color, (self.x, self.y), 6)

        # Floating golden seal crest above cleared stages
        if is_cleared:
            bob = int(math.sin(self.pulse * 1.4) * 2)
            cy = self.y - 22 + bob
            crest = [(self.x, cy - 5), (self.x + 5, cy), (self.x, cy + 5), (self.x - 5, cy)]
            gfx.polygon(surface, COLOR_GOLD, crest)
            gfx.polygon(surface, COLOR_WHITE, crest, width=1)


def create_default_pedestals() -> list[Pedestal]:
    """Builds the sanctuary portal pedestals in their canonical layout."""
    return [
        Pedestal("stage_01", "Stage 1: A Cidade dos Murmúrios", "Zelda Top-Down Sword Combat", 160, 160, COLOR_CYAN, True),
        Pedestal("stage_02", "Stage 2: Ruínas Sagradas", "Timing Hero / Reflex RPG", 100, 95, COLOR_GOLD, True),
        Pedestal("secret_02", "Secret 2: O Hipercubo Fraturado", "Plataforma + Grid 2x3 Shifter", 480, 160, COLOR_PURPLE, False, "[Trancado]"),
        Pedestal("stage_03", "Stage 3: Floresta dos Ecos", "Bomberman Maze", 210, 95, COLOR_GOLD, True),
        Pedestal("stage_04", "Stage 4: Cidadela dos Esquecidos", "Castlevania / Mega Man Action", 320, 95, COLOR_GOLD, True),
        Pedestal("stage_05", "Stage 5: Colina da Floresta", "Pong Boss Battle", 430, 95, COLOR_GOLD, True),
        Pedestal("stage_06", "Stage 6: Pináculo da Torre", "Tower Defense (Old One's Army)", 540, 95, COLOR_GOLD, True),
        Pedestal("stage_07", "Stage 7: Caverna do Vazio", "EarthBound Solo RPG", 180, 260, COLOR_RED, True),
        Pedestal("secret_01", "Secret 1: Os Esgotos", "Celeste Precision Platformer", 320, 268, COLOR_GREEN, False, "[Trancado]"),
        Pedestal("secret_03", "Secret 3: Interior da Torre", "Contra Boss Battle", 460, 260, COLOR_ORANGE, False, "[Trancado]"),
    ]
