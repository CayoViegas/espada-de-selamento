"""Projectiles and transient visual/combat entities for Stage 05 (Forest Hill Arena)."""
from dataclasses import dataclass
import math
import pygame
from src.core.constants import (
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_ORANGE,
    COLOR_PINK,
    COLOR_PURPLE,
    COLOR_RED,
    COLOR_WHITE,
)
from src.shared.fx.effects import ParticleEmitter


@dataclass
class DragonSpawn:
    """Projectile spawn descriptor emitted by the Shadow Dragon's firing state machine."""
    kind: str  # "orb" or "bolt"
    x: float
    y: float
    angle_rad: float
    speed: float
    curve_rate: float = 0.0


@dataclass
class VerticalAfterimage:
    """Fading cyan silhouette left behind during the hero's Vertical Dash."""
    x: float
    y: float
    timer: float
    max_timer: float


@dataclass
class FloatingCallout:
    """Temporary floating combat callout (e.g., SUPER SMASH!, CRÍTICO NA CABEÇA!, GOL NO CORPO!)."""
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    timer: float


class ShadowBolt:
    """Hazardous dark-purple shadow spear fired by the Shadow Dragon; dodge or counter with Super Smash!"""
    WIDTH = 22
    HEIGHT = 10
    BASE_SPEED = 235.0
    SMASH_SPEED_MULT = 1.45
    MAX_SPEED = 510.0
    TRAIL_MAX_LEN = 7

    def __init__(self, x: float, y: float, angle_rad: float, speed: float | None = None):
        self.x = x
        self.y = y
        self.speed = self.BASE_SPEED if speed is None else speed
        self.vx = math.cos(angle_rad) * self.speed
        self.vy = math.sin(angle_rad) * self.speed
        self.is_reflected = False      # True when counter-deflected rightward via timed Super Smash!
        self.is_super_smashed = False  # Always True when reflected -> deals Head Crit (-3) or Body Goal (-1)
        self.is_destroyed = False
        self.anim_time = 0.0
        self.trail: list[tuple[float, float]] = []

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.y - self.HEIGHT // 2),
            self.WIDTH,
            self.HEIGHT,
        )

    def deflect_right_smash(self, angle_rad: float):
        """Counter-deflects the Shadow Bolt rightward as a blazing golden Super Smash spear."""
        self.is_reflected = True
        self.is_super_smashed = True
        self.speed = min(self.MAX_SPEED, max(self.speed, self.BASE_SPEED) * self.SMASH_SPEED_MULT)
        self.vx = abs(math.cos(angle_rad) * self.speed)
        self.vy = math.sin(angle_rad) * self.speed

    def update(self, dt: float, top_y: float, bottom_y: float, particles: ParticleEmitter):
        """Advances shadow bolt and bounces cleanly off top/bottom wind rails."""
        if self.is_destroyed:
            return
        self.anim_time += dt
        if self.is_reflected:
            self.trail.append((self.x, self.y))
            if len(self.trail) > self.TRAIL_MAX_LEN:
                self.trail.pop(0)
        self.x += self.vx * dt
        self.y += self.vy * dt

        half_h = self.HEIGHT * 0.5
        bounce_col = COLOR_GOLD if self.is_reflected else COLOR_PURPLE
        if self.y - half_h <= top_y:
            self.y = top_y + half_h
            self.vy = abs(self.vy)
            particles.burst(self.x, top_y + 2, count=5, color=bounce_col, speed=65.0, size=2.0)
        elif self.y + half_h >= bottom_y:
            self.y = bottom_y - half_h
            self.vy = -abs(self.vy)
            particles.burst(self.x, bottom_y - 2, count=5, color=bounce_col, speed=65.0, size=2.0)

    def draw(self, surface: pygame.Surface):
        if self.is_destroyed:
            return

        cx, cy = int(self.x), int(self.y)
        flicker = int(math.sin(self.anim_time * 28.0) * 2)

        if self.is_reflected:
            # Blazing golden trail + right-pointing Super Smashed spear!
            for idx, (tx, ty) in enumerate(self.trail):
                ratio = (idx + 1) / max(1, len(self.trail))
                r = max(2, int(6 * ratio))
                t_surf = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(t_surf, (*COLOR_GOLD, int(140 * ratio)), (r + 1, r + 1), r)
                surface.blit(t_surf, (int(tx - r - 1), int(ty - r - 1)))

            aura = pygame.Surface((36, 22), pygame.SRCALPHA)
            pygame.draw.ellipse(aura, (255, 185, 45, 130), (0, 0, 36, 22))
            surface.blit(aura, (cx - 18, cy - 11))

            spear_pts = [
                (cx + 14, cy),               # Blazing front tip pointing RIGHT at the Dragon
                (cx + 2, cy - 6 - flicker),  # Upper barb
                (cx - 12, cy - 3),           # Upper tail
                (cx - 7, cy),                # Tail notch
                (cx - 12, cy + 3),           # Lower tail
                (cx + 2, cy + 6 + flicker),  # Lower barb
            ]
            pygame.draw.polygon(surface, COLOR_ORANGE, spear_pts)
            pygame.draw.polygon(surface, COLOR_GOLD, spear_pts, width=2)
            pygame.draw.line(surface, COLOR_WHITE, (cx + 10, cy), (cx - 5, cy), 2)
            return

        # Jagged dark-purple barbed spear pointing left (clear visual contrast vs round golden orbs!)
        aura = pygame.Surface((32, 20), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (160, 35, 195, 95), (0, 0, 32, 20))
        surface.blit(aura, (cx - 16, cy - 10))

        spear_pts = [
            (cx - 13, cy),              # Razor front tip
            (cx - 2, cy - 6 - flicker), # Upper barb
            (cx + 11, cy - 3),          # Upper tail
            (cx + 6, cy),               # Tail notch
            (cx + 11, cy + 3),          # Lower tail
            (cx - 2, cy + 6 + flicker), # Lower barb
        ]
        pygame.draw.polygon(surface, (58, 16, 86), spear_pts)
        pygame.draw.polygon(surface, COLOR_RED, spear_pts, width=2)
        # Inner crimson core streak
        pygame.draw.line(surface, COLOR_PINK, (cx - 9, cy), (cx + 4, cy), 2)


class PongOrb:
    """Deflectable dragon fire orb governed by Pong wall-bounce, paddle-angle, and curveball physics."""
    RADIUS = 7
    BASE_SPEED = 240.0
    SPEED_STEP_PER_BOUNCE = 22.0
    SMASH_SPEED_MULT = 1.42
    MAX_SPEED = 510.0
    MAX_CURVE_ANGLE_RAD = math.radians(56.0)
    TRAIL_MAX_LEN = 9

    def __init__(
        self,
        x: float,
        y: float,
        angle_rad: float,
        speed: float | None = None,
        curve_rate: float = 0.0,
    ):
        self.x = x
        self.y = y
        self.speed = self.BASE_SPEED if speed is None else speed
        self.vx = math.cos(angle_rad) * self.speed
        self.vy = math.sin(angle_rad) * self.speed
        self.curve_rate = curve_rate   # Angular velocity (rad/s) for incoming Phase 2/3 curved orbs
        self.is_reflected = False      # True when flying right toward the Dragon
        self.is_super_smashed = False  # True when ignited via timed Super Smash (Head Crit!)
        self.is_destroyed = False
        self.anim_time = 0.0
        self.trail: list[tuple[float, float]] = []

    @property
    def is_curved(self) -> bool:
        return (not self.is_reflected) and abs(self.curve_rate) > 0.01

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.RADIUS),
            int(self.y - self.RADIUS),
            self.RADIUS * 2,
            self.RADIUS * 2,
        )

    def deflect_right(self, angle_rad: float, is_smash: bool):
        """Reverses orb rightward with Pong paddle angle, purifying curve spin into a straight shot."""
        self.is_reflected = True
        self.curve_rate = 0.0
        if is_smash:
            self.is_super_smashed = True
            self.speed = min(self.MAX_SPEED, max(self.speed, self.BASE_SPEED) * self.SMASH_SPEED_MULT)
        else:
            self.is_super_smashed = False
            self.speed = min(self.MAX_SPEED, self.speed + self.SPEED_STEP_PER_BOUNCE)

        self.vx = abs(math.cos(angle_rad) * self.speed)
        self.vy = math.sin(angle_rad) * self.speed

    def deflect_left(self, angle_rad: float, curve_rate: float = 0.0):
        """Dragon Head paddle bats a normal orb back leftward in an accelerating Pong rally."""
        self.is_reflected = False
        self.is_super_smashed = False
        self.curve_rate = curve_rate
        self.speed = min(self.MAX_SPEED, self.speed + self.SPEED_STEP_PER_BOUNCE)
        self.vx = -abs(math.cos(angle_rad) * self.speed)
        self.vy = math.sin(angle_rad) * self.speed

    def update(self, dt: float, top_y: float, bottom_y: float, particles: ParticleEmitter):
        """Advances orb, applies incoming banana-curve spin if active, and bounces off wind rails."""
        if self.is_destroyed:
            return

        self.anim_time += dt
        self.trail.append((self.x, self.y))
        if len(self.trail) > self.TRAIL_MAX_LEN:
            self.trail.pop(0)

        # Apply smooth angular curve spin on incoming curved orbs while preserving leftward speed
        if self.is_curved and self.vx < 0:
            rel_angle = math.atan2(self.vy, -self.vx)
            rel_angle = max(
                -self.MAX_CURVE_ANGLE_RAD,
                min(self.MAX_CURVE_ANGLE_RAD, rel_angle + self.curve_rate * dt),
            )
            self.vx = -math.cos(rel_angle) * self.speed
            self.vy = math.sin(rel_angle) * self.speed

        self.x += self.vx * dt
        self.y += self.vy * dt

        if self.y - self.RADIUS <= top_y:
            self.y = top_y + self.RADIUS
            self.vy = abs(self.vy)
            if self.curve_rate < 0:
                self.curve_rate = -self.curve_rate
            col = COLOR_GOLD if self.is_super_smashed else (COLOR_PINK if self.is_curved else COLOR_CYAN)
            particles.burst(self.x, top_y + 2, count=7, color=col, speed=85.0, size=2.0)

        elif self.y + self.RADIUS >= bottom_y:
            self.y = bottom_y - self.RADIUS
            self.vy = -abs(self.vy)
            if self.curve_rate > 0:
                self.curve_rate = -self.curve_rate
            col = COLOR_GOLD if self.is_super_smashed else (COLOR_PINK if self.is_curved else COLOR_CYAN)
            particles.burst(self.x, bottom_y - 2, count=7, color=col, speed=85.0, size=2.0)

    def draw(self, surface: pygame.Surface):
        if self.is_destroyed:
            return

        if self.is_super_smashed:
            trail_col = COLOR_GOLD
        elif self.is_reflected:
            trail_col = COLOR_CYAN
        elif self.is_curved:
            trail_col = COLOR_PINK
        else:
            trail_col = COLOR_ORANGE

        for idx, (tx, ty) in enumerate(self.trail):
            ratio = (idx + 1) / max(1, len(self.trail))
            r = max(2, int(self.RADIUS * ratio * 0.85))
            alpha = int(130 * ratio)
            t_surf = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(t_surf, (*trail_col, alpha), (r + 1, r + 1), r)
            surface.blit(t_surf, (int(tx - r - 1), int(ty - r - 1)))

        cx, cy = int(self.x), int(self.y)
        outer_r = self.RADIUS + (3 if self.is_super_smashed else 1)

        if self.is_super_smashed:
            pygame.draw.circle(surface, COLOR_ORANGE, (cx, cy), outer_r)
            pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), self.RADIUS)
            pygame.draw.circle(surface, COLOR_WHITE, (cx, cy), 4)
        elif self.is_reflected:
            pygame.draw.circle(surface, COLOR_CYAN, (cx, cy), outer_r)
            pygame.draw.circle(surface, COLOR_WHITE, (cx, cy), self.RADIUS - 2)
        elif self.is_curved:
            # Distinct swirling curveball visual: twin orbiting sparks + bright magenta-gold halo!
            spin = self.anim_time * (13.0 if self.curve_rate > 0 else -13.0)
            orbit_r = self.RADIUS + 4
            ox1 = int(cx + math.cos(spin) * orbit_r)
            oy1 = int(cy + math.sin(spin) * orbit_r)
            ox2 = int(cx + math.cos(spin + math.pi) * orbit_r)
            oy2 = int(cy + math.sin(spin + math.pi) * orbit_r)
            pygame.draw.circle(surface, COLOR_PINK, (cx, cy), outer_r + 1, width=2)
            pygame.draw.circle(surface, COLOR_ORANGE, (cx, cy), self.RADIUS)
            pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 4)
            pygame.draw.circle(surface, COLOR_GOLD, (ox1, oy1), 2)
            pygame.draw.circle(surface, COLOR_WHITE, (ox2, oy2), 2)
        else:
            pygame.draw.circle(surface, COLOR_RED, (cx, cy), outer_r)
            pygame.draw.circle(surface, COLOR_ORANGE, (cx, cy), self.RADIUS - 1)
            pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 3)
