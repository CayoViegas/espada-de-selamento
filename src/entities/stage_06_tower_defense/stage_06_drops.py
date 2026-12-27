"""
Pickup drops and floating combat callouts for Stage 6 (Tower Pinnacle — Action Tower Defense).
- FragmentDrop: bouncing Etherian-style fragment that magnetizes toward the Hero.
- FloatingCallout: temporary world-space combat or pickup text popup.
"""
from dataclasses import dataclass
import math
import random
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_CYAN,
)
from src.shared.render import gfx


@dataclass
class FloatingCallout:
    """Temporary world-space combat or pickup text popup."""
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    timer: float


class FragmentDrop:
    """Glowing Etherian-style fragment dropped by foes; bounces on stone and magnetizes to the Hero."""
    GRAVITY = 720.0
    BOUNCE_DAMPING = 0.42
    FRICTION_GROUND = 0.84
    MAGNET_RADIUS = 72.0
    MAGNET_SPEED = 290.0
    PICKUP_RADIUS = 16.0
    LIFETIME = 22.0
    RADIUS = 4

    def __init__(self, x: float, y: float, value: int = 5):
        self.x = x
        self.y = y
        self.vx = random.uniform(-85.0, 85.0)
        self.vy = random.uniform(-220.0, -135.0)
        self.value = value
        self.age = 0.0
        self.is_collected = False
        self.is_expired = False

    def update(self, dt: float, ground_y: float, player_x: float, player_y: float) -> bool:
        """Advances bounce physics and magnetic pull; returns True on the frame the Hero collects it."""
        if self.is_collected or self.is_expired:
            return False

        self.age += dt
        if self.age >= self.LIFETIME:
            self.is_expired = True
            return False

        dist_x = player_x - self.x
        dist_y = (player_y - 14.0) - self.y
        dist = math.hypot(dist_x, dist_y)

        if dist <= self.PICKUP_RADIUS:
            self.is_collected = True
            return True

        if dist <= self.MAGNET_RADIUS and dist > 1e-3:
            # Smooth magnetic pull toward the Hero!
            pull = self.MAGNET_SPEED * (1.25 - (dist / self.MAGNET_RADIUS) * 0.45)
            self.vx = (dist_x / dist) * pull
            self.vy = (dist_y / dist) * pull
            self.x += self.vx * dt
            self.y += self.vy * dt
        else:
            self.vy += self.GRAVITY * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            if self.y >= ground_y - self.RADIUS:
                self.y = ground_y - self.RADIUS
                if abs(self.vy) > 45.0:
                    self.vy = -self.vy * self.BOUNCE_DAMPING
                else:
                    self.vy = 0.0
                self.vx *= self.FRICTION_GROUND

        return False

    def draw(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        if self.is_collected or self.is_expired:
            return
        # Blink gently in final 3 seconds before expiring
        if self.age > self.LIFETIME - 3.0 and int(self.age * 12) % 2 == 0:
            return

        bob = math.sin(self.age * 6.5) * 2.0 if abs(self.vy) < 1.0 else 0.0
        sx = int(self.x - cam_x + off_x)
        sy = int(self.y + bob + off_y)
        if sx < -16 or sx > INTERNAL_WIDTH + 16:
            return

        diamond = [(sx, sy - 6), (sx + 5, sy), (sx, sy + 6), (sx - 5, sy)]
        gfx.polygon(surface, COLOR_CYAN, diamond)
        gfx.polygon(surface, COLOR_WHITE, diamond, width=1)
        gfx.circle(surface, COLOR_GOLD, (sx, sy), 2)
