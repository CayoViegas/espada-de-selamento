"""
Shared visual effects: ScreenShake and ParticleEmitter systems.
"""
import random
import pygame
from src.shared.render import gfx

class ScreenShake:
    DEFAULT_DURATION = 0.15
    DEFAULT_MAGNITUDE = 4.0

    def __init__(self):
        self.time_remaining = 0.0
        self.magnitude = 0.0
        self.offset_x = 0
        self.offset_y = 0

    def trigger(self, duration: float = DEFAULT_DURATION, magnitude: float = DEFAULT_MAGNITUDE):
        self.time_remaining = max(self.time_remaining, duration)
        self.magnitude = max(self.magnitude, magnitude)

    def update(self, dt: float):
        if self.time_remaining > 0:
            self.time_remaining -= dt
            max_mag = int(self.magnitude)
            self.offset_x = random.randint(-max_mag, max_mag)
            self.offset_y = random.randint(-max_mag, max_mag)
        else:
            self.offset_x = 0
            self.offset_y = 0

    def get_offset(self) -> tuple[int, int]:
        return self.offset_x, self.offset_y


class Particle:
    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        color: tuple[int, int, int],
        lifetime: float,
        size: float = 3.0,
    ):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = size

    def update(self, dt: float) -> bool:
        self.lifetime -= dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        return self.lifetime > 0

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        if self.lifetime <= 0:
            return
        alpha_ratio = max(0.0, self.lifetime / self.max_lifetime)
        current_size = max(1, int(self.size * alpha_ratio))
        draw_x = int(self.x + offset_x)
        draw_y = int(self.y + offset_y)
        gfx.rect(surface, self.color, (draw_x, draw_y, current_size, current_size))


class ParticleEmitter:
    def __init__(self):
        self.particles: list[Particle] = []

    def burst(
        self,
        x: float,
        y: float,
        count: int = 10,
        color: tuple[int, int, int] = (255, 255, 255),
        speed: float = 120.0,
        size: float = 3.0,
    ):
        for _ in range(count):
            angle_speed_x = (random.random() * 2 - 1) * speed
            angle_speed_y = (random.random() * 2 - 1) * speed
            lifetime = random.uniform(0.2, 0.45)
            self.particles.append(Particle(x, y, angle_speed_x, angle_speed_y, color, lifetime, size))

    def update(self, dt: float):
        self.particles = [p for p in self.particles if p.update(dt)]

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        for p in self.particles:
            p.draw(surface, offset_x, offset_y)
