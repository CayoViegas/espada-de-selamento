"""
Stage 01 (The City of Whispers) arena objects and projectiles.
Contains SolidObstacle, BreakablePot, and DarkProjectile.
"""
import math
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_PINK,
    COLOR_PURPLE,
)
from src.shared.render import gfx


class SolidObstacle:
    """Impassable stone pillar or wall."""

    def __init__(self, rect: pygame.Rect):
        self.rect = rect

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        draw_rect = self.rect.move(offset_x, offset_y)
        gfx.rect(surface, (45, 52, 70), draw_rect)
        gfx.rect(surface, (30, 35, 48), draw_rect, width=2)
        inner_rect = draw_rect.inflate(-6, -6)
        if inner_rect.width > 8 and inner_rect.height > 8:
            gfx.rect(surface, (55, 64, 85), inner_rect, width=1)


class BreakablePot:
    """Destructible obstacle that blocks movement until struck by sword."""

    WIDTH = 22
    HEIGHT = 22

    def __init__(self, x: int, y: int):
        self.rect = pygame.Rect(x, y, self.WIDTH, self.HEIGHT)
        self.is_broken = False

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        if self.is_broken:
            return
        draw_rect = self.rect.move(offset_x, offset_y)
        gfx.rect(surface, (170, 100, 50), draw_rect, border_radius=4)
        gfx.rect(surface, (120, 65, 30), draw_rect, width=2, border_radius=4)
        gfx.rect(surface, (200, 130, 70), (draw_rect.x + 3, draw_rect.y - 2, 16, 4))


class SecretWell:
    """Old stone well hiding a passage. Not solid, so it never gets in the way of a fight."""

    WIDTH = 34
    HEIGHT = 26
    REACH = 10

    def __init__(self, center_x: int, bottom: int):
        self.rect = pygame.Rect(0, 0, self.WIDTH, self.HEIGHT)
        self.rect.midbottom = (center_x, bottom)

    def is_near(self, player_rect: pygame.Rect) -> bool:
        return self.rect.inflate(self.REACH * 2, self.REACH * 2).colliderect(player_rect)

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        draw_rect = self.rect.move(offset_x, offset_y)
        gfx.ellipse(surface, (105, 112, 128), draw_rect)
        gfx.ellipse(surface, (60, 66, 82), draw_rect, width=2)
        mouth = draw_rect.inflate(-10, -10)
        gfx.ellipse(surface, (5, 7, 12), mouth)
        gfx.ellipse(surface, (45, 85, 120), mouth, width=1)


class DarkProjectile:
    """Ranged energy ball fired by SpitterEnemy. Can be slashed/destroyed by sword."""

    RADIUS = 6
    SPEED = 140.0
    DAMAGE = 1

    def __init__(self, x: float, y: float, target_x: float, target_y: float):
        self.x = x
        self.y = y
        self.is_destroyed = False

        dx = target_x - x
        dy = target_y - y
        dist = max(0.001, math.hypot(dx, dy))
        self.vx = (dx / dist) * self.SPEED
        self.vy = (dy / dist) * self.SPEED

    def update(self, dt: float, solids: list[pygame.Rect]) -> bool:
        if self.is_destroyed:
            return False

        self.x += self.vx * dt
        self.y += self.vy * dt

        proj_rect = self.get_rect()
        for solid in solids:
            if proj_rect.colliderect(solid):
                self.is_destroyed = True
                return False

        if not (0 <= self.x <= INTERNAL_WIDTH and 0 <= self.y <= INTERNAL_HEIGHT):
            self.is_destroyed = True
            return False

        return True

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.RADIUS),
            int(self.y - self.RADIUS),
            self.RADIUS * 2,
            self.RADIUS * 2,
        )

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        if self.is_destroyed:
            return
        draw_x = int(self.x + offset_x)
        draw_y = int(self.y + offset_y)
        gfx.circle(surface, COLOR_PURPLE, (draw_x, draw_y), self.RADIUS)
        gfx.circle(surface, COLOR_PINK, (draw_x, draw_y), max(2, self.RADIUS - 3))
