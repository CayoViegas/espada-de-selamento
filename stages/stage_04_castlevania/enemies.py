"""
Classic Castlevania / Mega Man enemy archetypes, projectiles, breakable candles,
and healing heart pickups for Stage 4 (Citadel of the Forgotten).

Archetypes:
- SkeletonKnight: Ground patrol guard that turns at walls, cliff edges, and spikes (4 HP = 1 full 3-hit combo).
- MedusaWisp: Flying gothic specter moving along a classic sine-wave trajectory (2 HP).
- BoneTurret: Stationary skull pillar firing telegraphed horizontal fireballs (4 HP).
- GothicCandle: Breakable wall sconce that drops a healing HeartPickup when slashed.
"""
import math
import random
import pygame
from core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_BLACK,
    COLOR_ORANGE,
    COLOR_PINK,
    COLOR_DARK_GRAY,
    COLOR_LIGHT_GRAY,
)
from shared.fx.effects import ParticleEmitter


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


class BaseCitadelEnemy:
    """Base enemy class providing health, flash feedback, knockback decay, and mini HP bar."""
    FLASH_DURATION = 0.12
    HEART_DROP_CHANCE = 0.30

    def __init__(self, x: float, y: float, width: int, height: int, max_hp: int):
        self.x = x
        self.y = y  # x = center, y = bottom feet (or vertical center for flyers)
        self.width = width
        self.height = height
        self.max_hp = max_hp
        self.hp = max_hp
        self.facing = -1
        self.is_dead = False
        self.flash_timer = 0.0
        self.knockback_vx = 0.0
        self.anim_time = random.uniform(0.0, 6.0)

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.width // 2),
            int(self.y - self.height),
            self.width,
            self.height,
        )

    def take_damage(self, amount: int, hit_dir: int, is_finisher: bool) -> bool:
        """Applies damage and knockback. Returns True if the hit was lethal."""
        if self.is_dead:
            return False

        self.hp = max(0, self.hp - amount)
        self.flash_timer = self.FLASH_DURATION
        self.knockback_vx = hit_dir * (145.0 if is_finisher else 75.0)

        if self.hp <= 0:
            self.is_dead = True
            return True
        return False

    def draw_health_bar(self, surface: pygame.Surface, sx: int, top_y: int):
        """Draws a compact overhead health gauge once the enemy has taken damage."""
        if self.hp >= self.max_hp or self.is_dead:
            return
        bar_w = 22
        bar_h = 3
        bx = sx - bar_w // 2
        by = top_y - 7
        pygame.draw.rect(surface, COLOR_BLACK, (bx - 1, by - 1, bar_w + 2, bar_h + 2))
        fill_w = max(0, int((self.hp / self.max_hp) * bar_w))
        pygame.draw.rect(surface, COLOR_RED, (bx, by, fill_w, bar_h))


class SkeletonKnight(BaseCitadelEnemy):
    """Ground patrol guard that walks platforms and reverses at walls, cliffs, or spikes."""
    WIDTH = 16
    HEIGHT = 28
    MAX_HP = 4  # Dies cleanly to one full 3-hit sword combo (1 + 1 + 2 = 4)!
    PATROL_SPEED = 52.0
    KNOCKBACK_DECAY = 10.0

    def __init__(self, x: float, ground_y: float):
        super().__init__(x, ground_y, self.WIDTH, self.HEIGHT, self.MAX_HP)
        self.facing = -1

    def update(
        self,
        dt: float,
        player_x: float,
        player_y: float,
        solids: list[pygame.Rect],
        one_way_platforms: list[pygame.Rect],
        spikes: list[pygame.Rect],
        projectiles_out: list[CitadelProjectile],
        particles: ParticleEmitter,
    ):
        if self.is_dead:
            return

        self.anim_time += dt
        if self.flash_timer > 0:
            self.flash_timer -= dt

        # Apply knockback if recently struck, respecting walls & cliff edges
        if abs(self.knockback_vx) > 4.0:
            step_x = self.knockback_vx * dt
            self.knockback_vx *= max(0.0, 1.0 - self.KNOCKBACK_DECAY * dt)
            next_rect = self.get_rect().move(int(step_x), 0)
            foot_probe = pygame.Rect(int(self.x + step_x - 2), int(self.y + 2), 4, 6)
            has_ground = any(foot_probe.colliderect(s) for s in solids) or any(foot_probe.colliderect(p) for p in one_way_platforms)
            if not any(next_rect.colliderect(s) for s in solids) and has_ground:
                self.x += step_x
            else:
                self.knockback_vx = 0.0
            return

        # Standard horizontal ledge patrol
        move_x = self.facing * self.PATROL_SPEED * dt
        wall_probe = self.get_rect().move(int(self.facing * 4), 0)
        foot_probe = pygame.Rect(int(self.x + self.facing * 10 - 2), int(self.y + 2), 4, 8)
        spike_probe = pygame.Rect(int(self.x + self.facing * 10 - 3), int(self.y - 6), 6, 8)

        hit_wall = any(wall_probe.colliderect(s) for s in solids)
        has_floor_ahead = any(foot_probe.colliderect(s) for s in solids) or any(foot_probe.colliderect(p) for p in one_way_platforms)
        has_spike_ahead = any(spike_probe.colliderect(sp) for sp in spikes)

        if hit_wall or not has_floor_ahead or has_spike_ahead:
            self.facing *= -1
        else:
            self.x += move_x

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        if self.is_dead:
            return

        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        if sx < -30 or sx > INTERNAL_WIDTH + 30 or sy < -40 or sy > INTERNAL_HEIGHT + 40:
            return

        bob = int(abs(math.sin(self.anim_time * 7.0)) * 2.0)
        armor_col = COLOR_WHITE if self.flash_timer > 0 else (92, 98, 118)
        bone_col = COLOR_WHITE if self.flash_timer > 0 else (225, 220, 205)

        # Dark crimson capelet
        cape_pts = [(sx - self.facing * 2, sy - 20 - bob), (sx - self.facing * 11, sy - 7), (sx - self.facing * 3, sy - 8)]
        pygame.draw.polygon(surface, (115, 28, 42), cape_pts)

        # Armored ribcage body
        body_rect = pygame.Rect(sx - 6, sy - 20 - bob, 12, 16)
        pygame.draw.rect(surface, armor_col, body_rect, border_radius=2)
        pygame.draw.rect(surface, COLOR_BLACK, body_rect, width=1, border_radius=2)

        # Skull head & glowing amber eye
        pygame.draw.circle(surface, bone_col, (sx, sy - 24 - bob), 5)
        pygame.draw.circle(surface, COLOR_BLACK, (sx, sy - 24 - bob), 5, width=1)
        pygame.draw.circle(surface, COLOR_ORANGE, (sx + self.facing * 2, sy - 24 - bob), 1)

        # Held halberd spear pointing forward
        spear_y = sy - 14 - bob
        pygame.draw.line(surface, (140, 110, 80), (sx - self.facing * 4, spear_y), (sx + self.facing * 14, spear_y), 2)
        tip = [
            (sx + self.facing * 18, spear_y),
            (sx + self.facing * 12, spear_y - 3),
            (sx + self.facing * 12, spear_y + 3),
        ]
        pygame.draw.polygon(surface, COLOR_LIGHT_GRAY, tip)

        self.draw_health_bar(surface, sx, sy - self.HEIGHT - bob)


class MedusaWisp(BaseCitadelEnemy):
    """Iconic Castlevania sine-wave flying specter patrolling aerial corridors."""
    WIDTH = 18
    HEIGHT = 16
    MAX_HP = 2
    FLY_SPEED = 74.0
    SINE_AMPLITUDE = 24.0
    SINE_FREQUENCY = 3.2
    KNOCKBACK_DECAY = 8.0

    def __init__(self, x: float, base_y: float, min_x: float, max_x: float):
        super().__init__(x, base_y, self.WIDTH, self.HEIGHT, self.MAX_HP)
        self.base_y = base_y
        self.min_x = min_x
        self.max_x = max_x
        self.facing = -1

    def get_rect(self) -> pygame.Rect:
        # Centered vertically on y for flying entities
        return pygame.Rect(
            int(self.x - self.width // 2),
            int(self.y - self.height // 2),
            self.width,
            self.height,
        )

    def update(
        self,
        dt: float,
        player_x: float,
        player_y: float,
        solids: list[pygame.Rect],
        one_way_platforms: list[pygame.Rect],
        spikes: list[pygame.Rect],
        projectiles_out: list[CitadelProjectile],
        particles: ParticleEmitter,
    ):
        if self.is_dead:
            return

        self.anim_time += dt
        if self.flash_timer > 0:
            self.flash_timer -= dt

        if abs(self.knockback_vx) > 4.0:
            self.x += self.knockback_vx * dt
            self.knockback_vx *= max(0.0, 1.0 - self.KNOCKBACK_DECAY * dt)
        else:
            self.x += self.facing * self.FLY_SPEED * dt
            if self.x <= self.min_x:
                self.x = self.min_x
                self.facing = 1
            elif self.x >= self.max_x:
                self.x = self.max_x
                self.facing = -1

        self.y = self.base_y + math.sin(self.anim_time * self.SINE_FREQUENCY) * self.SINE_AMPLITUDE

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        if self.is_dead:
            return

        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        if sx < -30 or sx > INTERNAL_WIDTH + 30 or sy < -30 or sy > INTERNAL_HEIGHT + 30:
            return

        wing_flap = int(math.sin(self.anim_time * 18.0) * 6.0)
        body_col = COLOR_WHITE if self.flash_timer > 0 else COLOR_PURPLE
        wing_col = COLOR_PINK if self.flash_timer > 0 else (155, 45, 95)

        # Flapping gothic bat wings
        left_wing = [(sx - 4, sy), (sx - 13, sy - 6 + wing_flap), (sx - 9, sy + 5)]
        right_wing = [(sx + 4, sy), (sx + 13, sy - 6 + wing_flap), (sx + 9, sy + 5)]
        pygame.draw.polygon(surface, wing_col, left_wing)
        pygame.draw.polygon(surface, wing_col, right_wing)

        # Spectral core & piercing eyes
        pygame.draw.circle(surface, body_col, (sx, sy), 6)
        pygame.draw.circle(surface, COLOR_BLACK, (sx, sy), 6, width=1)
        pygame.draw.circle(surface, COLOR_GOLD, (sx + self.facing * 2 - 2, sy - 1), 1)
        pygame.draw.circle(surface, COLOR_GOLD, (sx + self.facing * 2 + 2, sy - 1), 1)

        self.draw_health_bar(surface, sx, sy - self.height // 2)


class BoneTurret(BaseCitadelEnemy):
    """Stationary Castlevania Bone Pillar firing telegraphed horizontal fireballs."""
    WIDTH = 20
    HEIGHT = 32
    MAX_HP = 4
    DETECTION_RANGE_X = 295.0
    DETECTION_RANGE_Y = 115.0
    FIRE_COOLDOWN = 2.15
    WINDUP_TIME = 0.45

    def __init__(self, x: float, ground_y: float):
        super().__init__(x, ground_y, self.WIDTH, self.HEIGHT, self.MAX_HP)
        self.fire_timer = random.uniform(0.6, 1.4)
        self.windup_timer = 0.0
        self.is_charging = False

    def take_damage(self, amount: int, hit_dir: int, is_finisher: bool) -> bool:
        # Stationary stone pillar does not slide when struck
        is_lethal = super().take_damage(amount, hit_dir, is_finisher)
        self.knockback_vx = 0.0
        return is_lethal

    def update(
        self,
        dt: float,
        player_x: float,
        player_y: float,
        solids: list[pygame.Rect],
        one_way_platforms: list[pygame.Rect],
        spikes: list[pygame.Rect],
        projectiles_out: list[CitadelProjectile],
        particles: ParticleEmitter,
    ):
        if self.is_dead:
            return

        self.anim_time += dt
        if self.flash_timer > 0:
            self.flash_timer -= dt

        dx = player_x - self.x
        dy = (player_y - 13.0) - (self.y - 18.0)
        in_range = abs(dx) <= self.DETECTION_RANGE_X and abs(dy) <= self.DETECTION_RANGE_Y

        if dx != 0:
            self.facing = 1 if dx > 0 else -1

        if self.is_charging:
            self.windup_timer -= dt
            if self.windup_timer <= 0:
                self.is_charging = False
                self.fire_timer = self.FIRE_COOLDOWN
                muzzle_x = self.x + self.facing * 12
                muzzle_y = self.y - 21
                projectiles_out.append(CitadelProjectile(muzzle_x, muzzle_y, self.facing))
                particles.burst(muzzle_x, muzzle_y, count=7, color=COLOR_ORANGE, speed=70.0, size=2.5)
        elif in_range:
            self.fire_timer -= dt
            if self.fire_timer <= 0:
                self.is_charging = True
                self.windup_timer = self.WINDUP_TIME

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        if self.is_dead:
            return

        sx = int(self.x - cam_x)
        sy = int(self.y - cam_y)
        if sx < -30 or sx > INTERNAL_WIDTH + 30 or sy < -40 or sy > INTERNAL_HEIGHT + 40:
            return

        stone_col = COLOR_WHITE if self.flash_timer > 0 else (188, 182, 168)
        shade_col = COLOR_GOLD if self.flash_timer > 0 else (112, 106, 98)

        # Base stone plinth
        pygame.draw.rect(surface, shade_col, (sx - 10, sy - 8, 20, 8), border_radius=2)
        pygame.draw.rect(surface, COLOR_BLACK, (sx - 10, sy - 8, 20, 8), width=1, border_radius=2)

        # Stacked gothic bone skulls
        for offset_y in (14, 24):
            skull = pygame.Rect(sx - 8, sy - offset_y - 4, 16, 11)
            pygame.draw.rect(surface, stone_col, skull, border_radius=3)
            pygame.draw.rect(surface, COLOR_BLACK, skull, width=1, border_radius=3)

        # Furnace mouth & glowing charge telegraph
        mouth_x = sx + self.facing * 6
        mouth_y = sy - 21
        if self.is_charging:
            charge_r = 4 + int(math.sin(self.anim_time * 30.0) * 2)
            pygame.draw.circle(surface, COLOR_ORANGE, (mouth_x, mouth_y), charge_r + 2)
            pygame.draw.circle(surface, COLOR_GOLD, (mouth_x, mouth_y), charge_r)
        else:
            pygame.draw.circle(surface, (45, 18, 25), (mouth_x, mouth_y), 3)
            pygame.draw.circle(surface, COLOR_RED, (sx + self.facing * 3, sy - 25), 2)

        self.draw_health_bar(surface, sx, sy - self.HEIGHT)
