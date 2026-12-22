"""
Projectiles, pickups, breakable candles, training dummy, and combat popups
for Stage 04 (Citadel of the Forgotten).
"""
from dataclasses import dataclass
import math
import random
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_CYAN,
    COLOR_BLACK,
    COLOR_ORANGE,
    COLOR_PINK,
)
from src.shared.ui.text_renderer import TextRenderer


@dataclass
class FloatingPopup:
    """Floating combat number or callout rising above struck targets."""
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    timer: float
    max_timer: float


class TrainingDummy:
    """Reactive Gothic training scarecrow for testing the 3-hit sword combo across the map."""
    WIDTH = 20
    HEIGHT = 34
    FLASH_DURATION = 0.14
    RECOIL_DECAY = 12.0

    def __init__(self, x: float, ground_y: float):
        self.x = x
        self.ground_y = ground_y
        self.flash_timer = 0.0
        self.recoil_x = 0.0
        self.total_hits_in_chain = 0
        self.total_damage_in_chain = 0
        self.chain_reset_timer = 0.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.ground_y - self.HEIGHT),
            self.WIDTH,
            self.HEIGHT,
        )

    def on_hit(self, damage: int, facing: int, is_finisher: bool):
        """Triggers hit flash, recoil impulse, and updates the live combo chain counter."""
        self.flash_timer = self.FLASH_DURATION
        self.recoil_x = facing * (10.0 if is_finisher else 5.0)
        self.total_hits_in_chain += 1
        self.total_damage_in_chain += damage
        self.chain_reset_timer = 1.6

    def update(self, dt: float):
        if self.flash_timer > 0:
            self.flash_timer -= dt
        if abs(self.recoil_x) > 0.1:
            self.recoil_x *= max(0.0, 1.0 - self.RECOIL_DECAY * dt)
        else:
            self.recoil_x = 0.0
        if self.chain_reset_timer > 0:
            self.chain_reset_timer -= dt
            if self.chain_reset_timer <= 0:
                self.total_hits_in_chain = 0
                self.total_damage_in_chain = 0

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        dx = int(self.x + self.recoil_x - cam_x)
        dy = int(self.ground_y - cam_y)
        if dx < -30 or dx > INTERNAL_WIDTH + 30 or dy < -40 or dy > INTERNAL_HEIGHT + 40:
            return

        # Wooden post & crossbar
        pygame.draw.rect(surface, (85, 58, 40), (dx - 3, dy - self.HEIGHT, 6, self.HEIGHT))
        pygame.draw.rect(surface, (85, 58, 40), (dx - 12, dy - 24, 24, 4))

        # Armored torso dummy
        body_col = COLOR_WHITE if self.flash_timer > 0 else (110, 95, 85)
        border_col = COLOR_GOLD if self.flash_timer > 0 else (55, 45, 40)
        torso = pygame.Rect(dx - 8, dy - 26, 16, 16)
        pygame.draw.rect(surface, body_col, torso, border_radius=3)
        pygame.draw.rect(surface, border_col, torso, width=1, border_radius=3)

        # Helmet head
        head_col = COLOR_WHITE if self.flash_timer > 0 else (130, 120, 125)
        pygame.draw.circle(surface, head_col, (dx, dy - 31), 6)
        pygame.draw.circle(surface, border_col, (dx, dy - 31), 6, width=1)
        pygame.draw.line(surface, COLOR_BLACK, (dx - 4, dy - 31), (dx + 4, dy - 31), 2)

        if self.total_hits_in_chain > 0:
            label = f"{self.total_hits_in_chain} HITS ({self.total_damage_in_chain} DANO)"
            col = COLOR_GOLD if self.total_hits_in_chain >= 3 else COLOR_CYAN
            TextRenderer.draw_text(surface, label, dx, dy - self.HEIGHT - 16, size=12, color=col, align="center")


class CitadelProjectile:
    """Enemy fireball projectile traveling horizontally; can be sliced away by the hero's sword."""
    RADIUS = 5
    SPEED = 165.0
    MAX_LIFETIME = 3.2

    def __init__(self, x: float, y: float, direction: int):
        self.x = x
        self.y = y
        self.vx = direction * self.SPEED
        self.lifetime = self.MAX_LIFETIME
        self.is_destroyed = False
        self.anim_time = 0.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.RADIUS),
            int(self.y - self.RADIUS),
            self.RADIUS * 2,
            self.RADIUS * 2,
        )

    def update(self, dt: float, solids: list[pygame.Rect]) -> bool:
        """Advances projectile. Returns False when expired or stopped by a solid wall."""
        if self.is_destroyed:
            return False

        self.anim_time += dt
        self.lifetime -= dt
        if self.lifetime <= 0:
            self.is_destroyed = True
            return False

        self.x += self.vx * dt
        rect = self.get_rect()
        if any(rect.colliderect(s) for s in solids):
            self.is_destroyed = True
            return False

        return True

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        if sx < -16 or sx > INTERNAL_WIDTH + 16 or sy < -16 or sy > INTERNAL_HEIGHT + 16:
            return

        pulse = int(math.sin(self.anim_time * 24.0) * 1.5)
        pygame.draw.circle(surface, COLOR_ORANGE, (sx, sy), self.RADIUS + 2 + pulse)
        pygame.draw.circle(surface, COLOR_RED, (sx, sy), self.RADIUS)
        pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), 2)


class HeartPickup:
    """Healing heart orb dropped from shattered candles or defeated enemies."""
    RADIUS = 6
    GRAVITY = 520.0
    BOUNCE_VY = -130.0
    LIFETIME = 12.0

    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.vx = random.uniform(-28.0, 28.0)
        self.vy = self.BOUNCE_VY
        self.is_grounded = False
        self.is_collected = False
        self.lifetime = self.LIFETIME
        self.anim_time = random.uniform(0.0, 4.0)

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.RADIUS),
            int(self.y - self.RADIUS * 2),
            self.RADIUS * 2,
            self.RADIUS * 2,
        )

    def update(self, dt: float, solids: list[pygame.Rect], one_way_platforms: list[pygame.Rect]) -> bool:
        """Applies light gravity & landing so hearts rest cleanly on floors or ledges."""
        if self.is_collected:
            return False

        self.anim_time += dt
        self.lifetime -= dt
        if self.lifetime <= 0:
            return False

        if not self.is_grounded:
            prev_bottom = self.y
            self.vy = min(self.vy + self.GRAVITY * dt, 300.0)
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.vx *= max(0.0, 1.0 - 4.0 * dt)

            rect = self.get_rect()
            for s in solids:
                if rect.colliderect(s):
                    if self.vy >= 0:
                        self.y = float(s.top)
                        self.vy = 0.0
                        self.vx = 0.0
                        self.is_grounded = True
                    break

            if not self.is_grounded and self.vy >= 0:
                for plat in one_way_platforms:
                    if rect.colliderect(plat) and prev_bottom <= plat.top + 6:
                        self.y = float(plat.top)
                        self.vy = 0.0
                        self.vx = 0.0
                        self.is_grounded = True
                        break

        return True

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        # Blink when about to despawn
        if self.lifetime < 2.5 and int(self.anim_time * 12.0) % 2 == 0:
            return

        bob = math.sin(self.anim_time * 5.0) * 2.0 if self.is_grounded else 0.0
        cx = int(self.x - cam_x)
        cy = int(self.y - 8 + bob - cam_y)
        if cx < -16 or cx > INTERNAL_WIDTH + 16 or cy < -16 or cy > INTERNAL_HEIGHT + 16:
            return

        glow = pygame.Surface((20, 20), pygame.SRCALPHA)
        pygame.draw.circle(glow, (255, 80, 110, 80), (10, 10), 9)
        surface.blit(glow, (cx - 10, cy - 10))

        pygame.draw.circle(surface, COLOR_RED, (cx - 3, cy - 1), 3)
        pygame.draw.circle(surface, COLOR_RED, (cx + 3, cy - 1), 3)
        pygame.draw.polygon(surface, COLOR_RED, [(cx - 6, cy), (cx + 6, cy), (cx, cy + 6)])
        pygame.draw.circle(surface, COLOR_PINK, (cx - 3, cy - 2), 1)


class DoubleJumpPickup:
    """Unique winged Double Jump relic dropped from one randomly chosen candle or enemy per run."""
    RADIUS = 10
    GRAVITY = 520.0
    BOUNCE_VY = -165.0

    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.vx = random.uniform(-34.0, 34.0)
        self.vy = self.BOUNCE_VY
        self.is_grounded = False
        self.is_collected = False
        self.anim_time = 0.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.RADIUS),
            int(self.y - self.RADIUS * 2),
            self.RADIUS * 2,
            self.RADIUS * 2,
        )

    def update(
        self,
        dt: float,
        solids: list[pygame.Rect],
        one_way_platforms: list[pygame.Rect],
        spikes: list[pygame.Rect],
    ):
        """Applies Castlevania drop bounce physics; settles safely on floors/platforms (or hovers over spikes)."""
        if self.is_collected:
            return

        self.anim_time += dt
        if not self.is_grounded:
            prev_bottom = self.y
            self.vy = min(self.vy + self.GRAVITY * dt, 300.0)
            self.x += self.vx * dt
            self.y += self.vy * dt
            self.vx *= max(0.0, 1.0 - 4.0 * dt)

            rect = self.get_rect()
            for s in solids:
                if rect.colliderect(s):
                    if self.vy >= 0:
                        self.y = float(s.top)
                        self.vy = 0.0
                        self.vx = 0.0
                        self.is_grounded = True
                    break

            if not self.is_grounded and self.vy >= 0:
                for plat in one_way_platforms:
                    if rect.colliderect(plat) and prev_bottom <= plat.top + 6:
                        self.y = float(plat.top)
                        self.vy = 0.0
                        self.vx = 0.0
                        self.is_grounded = True
                        break

            # Hover safely above spikes if dropped directly over a spike pit
            if not self.is_grounded and self.vy >= 0:
                for sp in spikes:
                    if rect.colliderect(sp):
                        self.y = float(sp.top - 10)
                        self.vy = 0.0
                        self.vx = 0.0
                        self.is_grounded = True
                        break

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        if self.is_collected:
            return
        bob = math.sin(self.anim_time * 4.8) * 3.5 if self.is_grounded else 0.0
        rx = int(self.x - cam_x)
        ry = int(self.y - 12 + bob - cam_y)
        if rx < -40 or rx > INTERNAL_WIDTH + 40 or ry < -40 or ry > INTERNAL_HEIGHT + 40:
            return

        halo = pygame.Surface((42, 42), pygame.SRCALPHA)
        alpha = int(105 + math.sin(self.anim_time * 6.0) * 35)
        pygame.draw.circle(halo, (70, 225, 255, alpha), (21, 21), 19)
        pygame.draw.circle(halo, (255, 215, 90, alpha // 2), (21, 21), 12)
        surface.blit(halo, (rx - 21, ry - 21))

        wing_flap = int(math.sin(self.anim_time * 8.5) * 2)
        left_wing = [(rx - 2, ry + 2), (rx - 13, ry - 5 - wing_flap), (rx - 10, ry + 4), (rx - 4, ry + 5)]
        right_wing = [(rx + 2, ry + 2), (rx + 13, ry - 5 - wing_flap), (rx + 10, ry + 4), (rx + 4, ry + 5)]
        pygame.draw.polygon(surface, COLOR_CYAN, left_wing)
        pygame.draw.polygon(surface, COLOR_CYAN, right_wing)
        pygame.draw.polygon(surface, COLOR_WHITE, left_wing, width=1)
        pygame.draw.polygon(surface, COLOR_WHITE, right_wing, width=1)

        core = [(rx, ry - 6), (rx + 5, ry), (rx, ry + 6), (rx - 5, ry)]
        pygame.draw.polygon(surface, COLOR_GOLD, core)
        pygame.draw.circle(surface, COLOR_WHITE, (rx, ry), 2)


class GothicCandle:
    """Breakable Castlevania-style wall candelabra that drops a healing HeartPickup when slashed."""
    WIDTH = 14
    HEIGHT = 24

    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y  # Center bottom of sconce
        self.is_broken = False
        self.anim_time = random.uniform(0.0, 5.0)

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.y - self.HEIGHT),
            self.WIDTH,
            self.HEIGHT,
        )

    def update(self, dt: float):
        if not self.is_broken:
            self.anim_time += dt

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        if self.is_broken:
            return

        cx = int(self.x - cam_x)
        cy = int(self.y - cam_y)
        if cx < -24 or cx > INTERNAL_WIDTH + 24 or cy < -30 or cy > INTERNAL_HEIGHT + 30:
            return

        # Subtle warm flickering halo
        flicker = math.sin(self.anim_time * 15.0) * 2.0
        halo = pygame.Surface((28, 28), pygame.SRCALPHA)
        pygame.draw.circle(halo, (255, 175, 50, 55), (14, 14), 12)
        surface.blit(halo, (cx - 14, cy - 30))

        # Iron sconce bracket & white wax candle
        pygame.draw.line(surface, (110, 95, 70), (cx, cy - 4), (cx, cy - 12), 2)
        pygame.draw.line(surface, COLOR_GOLD, (cx - 5, cy - 11), (cx + 5, cy - 11), 2)
        pygame.draw.rect(surface, (235, 228, 210), (cx - 2, cy - 18, 4, 7))

        # Flame
        flame_pts = [(cx - 3, cy - 18), (cx, cy - 26 - int(flicker)), (cx + 3, cy - 18)]
        pygame.draw.polygon(surface, COLOR_ORANGE, flame_pts)
        pygame.draw.circle(surface, COLOR_GOLD, (cx, cy - 20), 2)
