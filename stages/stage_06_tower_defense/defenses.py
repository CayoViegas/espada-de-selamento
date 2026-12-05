"""
Deployable Defenses for Stage 6 (Tower Pinnacle — Action Tower Defense):
1. FixedTurret (Torreta Fixa):
   - Placed on Runic Slots flanking the Central Tower.
   - Destructible HP + 3-Level Upgrade Progression (Nv. 1 -> Nv. 2 -> Nv. 3):
     - Higher Max HP (full heal on upgrade; repairable at Nv. 3).
     - Larger, faster, harder-hitting shots (Nv. 3 fires giant piercing energy orbs!).
   - Aims dynamically at both ground and flying foes.
2. FlyingSword (Espada Voadora / Drone):
   - Autonomous Sealing Sword drone patrolling both flanks of the Tower.
   - Player can buy up to 5 Flying Swords and upgrade their global speed tier (Nv. 1 -> Nv. 3),
     boosting flight speed, dash-slash velocity, and attack cadence.
"""
import math
import pygame
from core.constants import (
    INTERNAL_WIDTH,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_LIGHT_GRAY,
    COLOR_ORANGE,
    COLOR_PINK,
    COLOR_GREEN,
)
from shared.fx.effects import ParticleEmitter


class TurretShot:
    """Arcane energy projectile fired by a FixedTurret; grows in size, damage, and pierce by level."""
    RADIUS_BY_LEVEL = {1: 4, 2: 7, 3: 10}
    DAMAGE_BY_LEVEL = {1: 2, 2: 4, 3: 7}
    SPEED_BY_LEVEL = {1: 345.0, 2: 390.0, 3: 430.0}
    PIERCE_BY_LEVEL = {1: 1, 2: 1, 3: 3}
    MAX_LIFETIME = 1.6

    def __init__(self, x: float, y: float, angle_rad: float, level: int):
        self.x = x
        self.y = y
        self.level = max(1, min(3, level))
        self.radius = self.RADIUS_BY_LEVEL[self.level]
        self.damage = self.DAMAGE_BY_LEVEL[self.level]
        self.speed = self.SPEED_BY_LEVEL[self.level]
        self.pierce_left = self.PIERCE_BY_LEVEL[self.level]

        self.vx = math.cos(angle_rad) * self.speed
        self.vy = math.sin(angle_rad) * self.speed
        self.lifetime = self.MAX_LIFETIME
        self.is_destroyed = False
        self.hit_target_ids: set[int] = set()
        self.trail: list[tuple[float, float]] = []

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.radius),
            int(self.y - self.radius),
            self.radius * 2,
            self.radius * 2,
        )

    def update(self, dt: float, world_width: float, ground_y: float):
        if self.is_destroyed:
            return
        self.trail.append((self.x, self.y))
        if len(self.trail) > 5:
            self.trail.pop(0)

        self.x += self.vx * dt
        self.y += self.vy * dt
        self.lifetime -= dt
        if (
            self.lifetime <= 0
            or self.x < -20
            or self.x > world_width + 20
            or self.y < 10
            or self.y > ground_y + 8
        ):
            self.is_destroyed = True

    def register_hit(self, target_id: int) -> bool:
        """Marks target as struck; destroys shot once pierce charges are exhausted."""
        if target_id in self.hit_target_ids:
            return False
        self.hit_target_ids.add(target_id)
        self.pierce_left -= 1
        if self.pierce_left <= 0:
            self.is_destroyed = True
        return True

    def draw(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        if self.is_destroyed:
            return
        sx = int(self.x - cam_x + off_x)
        sy = int(self.y + off_y)
        if sx < -24 or sx > INTERNAL_WIDTH + 24:
            return

        # Fading energy trail
        trail_col = COLOR_GOLD if self.level == 3 else (COLOR_CYAN if self.level == 1 else COLOR_GREEN)
        for idx, (tx, ty) in enumerate(self.trail):
            ratio = (idx + 1) / max(1, len(self.trail))
            tr = max(2, int(self.radius * ratio * 0.8))
            tsx = int(tx - cam_x + off_x)
            tsy = int(ty + off_y)
            t_surf = pygame.Surface((tr * 2 + 2, tr * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(t_surf, (*trail_col, int(130 * ratio)), (tr + 1, tr + 1), tr)
            surface.blit(t_surf, (tsx - tr - 1, tsy - tr - 1))

        # Shot visual scales markedly from Nv. 1 -> Nv. 2 -> Nv. 3!
        if self.level == 1:
            pygame.draw.circle(surface, COLOR_CYAN, (sx, sy), self.radius)
            pygame.draw.circle(surface, COLOR_WHITE, (sx, sy), max(2, self.radius - 2))
        elif self.level == 2:
            pygame.draw.circle(surface, COLOR_CYAN, (sx, sy), self.radius + 1)
            pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), self.radius - 1)
            pygame.draw.circle(surface, COLOR_WHITE, (sx, sy), 3)
        else:
            # Massive piercing Nv. 3 solar-gold arcane blast!
            aura = pygame.Surface((self.radius * 2 + 12, self.radius * 2 + 12), pygame.SRCALPHA)
            pygame.draw.circle(aura, (*COLOR_ORANGE, 125), (self.radius + 6, self.radius + 6), self.radius + 5)
            surface.blit(aura, (sx - self.radius - 6, sy - self.radius - 6))
            pygame.draw.circle(surface, COLOR_ORANGE, (sx, sy), self.radius)
            pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), self.radius - 2)
            pygame.draw.circle(surface, COLOR_WHITE, (sx, sy), 4)


class FixedTurret:
    """Destructible arcane ballista mounted on a Runic Slot; upgrades boost HP and shot size."""
    MAX_LEVEL = 3
    BUILD_COST = 15
    UPGRADE_COSTS = {1: 20, 2: 35}
    REPAIR_COST = 10

    MAX_HP_BY_LEVEL = {1: 45, 2: 85, 3: 135}
    FIRE_COOLDOWN_BY_LEVEL = {1: 0.90, 2: 0.76, 3: 0.64}
    RANGE_BY_LEVEL = {1: 275.0, 2: 320.0, 3: 370.0}

    WIDTH = 28
    HEIGHT = 34

    def __init__(self, x: float, ground_y: float, side: str, level: int = 1):
        self.x = x
        self.ground_y = ground_y
        self.side = side  # "left" or "right"
        self.level = max(1, min(self.MAX_LEVEL, level))
        self.max_hp = self.MAX_HP_BY_LEVEL[self.level]
        self.hp = self.max_hp

        self.fire_timer = 0.25
        self.aim_angle = math.pi if side == "left" else 0.0
        self.recoil = 0.0
        self.flash_timer = 0.0
        self.anim_time = 0.0

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    @property
    def turret_y(self) -> float:
        return self.ground_y - 22.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.ground_y - self.HEIGHT),
            self.WIDTH,
            self.HEIGHT,
        )

    def get_upgrade_cost(self) -> int | None:
        return self.UPGRADE_COSTS.get(self.level)

    def upgrade(self) -> bool:
        """Promotes turret to next level, increasing Max HP and fully restoring health."""
        if self.level >= self.MAX_LEVEL:
            return False
        self.level += 1
        self.max_hp = self.MAX_HP_BY_LEVEL[self.level]
        self.hp = self.max_hp
        self.flash_timer = 0.18
        return True

    def repair(self) -> bool:
        """Restores turret HP to maximum."""
        if self.hp >= self.max_hp:
            return False
        self.hp = self.max_hp
        self.flash_timer = 0.14
        return True

    def take_damage(self, amount: int) -> bool:
        """Applies enemy damage to the turret; returns True if destroyed."""
        if not self.is_alive:
            return False
        self.hp = max(0, self.hp - amount)
        self.flash_timer = 0.14
        return self.hp <= 0

    def update(self, dt: float, targets: list, particles: ParticleEmitter) -> TurretShot | None:
        """Aims at nearest alive target in range and fires a level-scaled TurretShot when ready."""
        if not self.is_alive:
            return None

        self.anim_time += dt
        if self.flash_timer > 0:
            self.flash_timer -= dt
        if self.recoil > 0:
            self.recoil = max(0.0, self.recoil - 22.0 * dt)
        if self.fire_timer > 0:
            self.fire_timer -= dt

        max_range = self.RANGE_BY_LEVEL[self.level]
        best_target = None
        best_dist = max_range
        origin_x, origin_y = self.x, self.turret_y

        for t in targets:
            if not t.is_alive:
                continue
            tx, ty = t.get_target_point()
            dist = math.hypot(tx - origin_x, ty - origin_y)
            if dist <= best_dist:
                best_dist = dist
                best_target = (tx, ty)

        if best_target is None:
            return None

        tx, ty = best_target
        self.aim_angle = math.atan2(ty - origin_y, tx - origin_x)

        if self.fire_timer <= 0:
            self.fire_timer = self.FIRE_COOLDOWN_BY_LEVEL[self.level]
            self.recoil = 5.0
            barrel_len = 15.0 + self.level * 2.5
            muzzle_x = origin_x + math.cos(self.aim_angle) * barrel_len
            muzzle_y = origin_y + math.sin(self.aim_angle) * barrel_len
            muzzle_col = COLOR_GOLD if self.level == 3 else COLOR_CYAN
            particles.burst(muzzle_x, muzzle_y, count=5 + self.level * 2, color=muzzle_col, speed=75.0, size=2.0)
            return TurretShot(muzzle_x, muzzle_y, self.aim_angle, self.level)

        return None

    def draw(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        if not self.is_alive:
            return
        sx = int(self.x - cam_x + off_x)
        gy = int(self.ground_y + off_y)
        if sx < -40 or sx > INTERNAL_WIDTH + 40:
            return

        ty = gy - 22
        base_col = COLOR_WHITE if self.flash_timer > 0 else ((56, 62, 86) if self.level == 1 else ((64, 58, 92) if self.level == 2 else (78, 56, 48)))
        trim_col = COLOR_CYAN if self.level == 1 else (COLOR_GOLD if self.level >= 2 else COLOR_LIGHT_GRAY)

        # Tier 3 golden aura
        if self.level == 3:
            aura = pygame.Surface((42, 42), pygame.SRCALPHA)
            alpha = int(58 + math.sin(self.anim_time * 5.0) * 20)
            pygame.draw.circle(aura, (*COLOR_GOLD, alpha), (21, 21), 19)
            surface.blit(aura, (sx - 21, ty - 14))

        # Armored stone/metal pedestal base (widens slightly at higher tiers)
        base_w = 24 + (self.level - 1) * 4
        pygame.draw.rect(surface, base_col, (sx - base_w // 2, gy - 16, base_w, 16), border_radius=3)
        pygame.draw.rect(surface, trim_col, (sx - base_w // 2, gy - 16, base_w, 16), width=2 if self.level >= 2 else 1, border_radius=3)

        # Rotating Cannon Barrel (grows thicker & longer by level!)
        barrel_len = 15.0 + self.level * 2.5 - self.recoil
        barrel_w = 3 + self.level * 2
        bx = int(sx + math.cos(self.aim_angle) * barrel_len)
        by = int(ty + math.sin(self.aim_angle) * barrel_len)
        pygame.draw.line(surface, (36, 42, 62), (sx, ty), (bx, by), barrel_w + 2)
        pygame.draw.line(surface, trim_col, (sx, ty), (bx, by), barrel_w)

        # Central Arcane Core Sphere
        core_r = 6 + self.level
        core_col = COLOR_ORANGE if self.level == 3 else (COLOR_GOLD if self.level == 2 else COLOR_CYAN)
        pygame.draw.circle(surface, (28, 32, 48), (sx, ty), core_r + 2)
        pygame.draw.circle(surface, core_col, (sx, ty), core_r)
        pygame.draw.circle(surface, COLOR_WHITE, (sx, ty), max(2, core_r - 3))

        # Level Stars / Pips below base
        for i in range(self.level):
            px = sx - (self.level - 1) * 4 + i * 8
            pygame.draw.circle(surface, COLOR_GOLD, (px, gy - 5), 2)

        # Mini HP Bar above turret whenever damaged
        if self.hp < self.max_hp:
            bw = 28
            fill = max(0, int(bw * (self.hp / self.max_hp)))
            pygame.draw.rect(surface, COLOR_DARK_GRAY, (sx - bw // 2, ty - 18, bw, 4))
            hp_col = COLOR_GREEN if self.hp > self.max_hp * 0.45 else COLOR_RED
            pygame.draw.rect(surface, hp_col, (sx - bw // 2, ty - 18, fill, 4))


class FlyingSword:
    """Autonomous Sealing Sword drone patrolling both flanks; upgrades scale flight & attack speed."""
    MAX_SWORDS = 5
    MAX_LEVEL = 3
    BUY_COST = 25
    UPGRADE_COSTS = {1: 30, 2: 50}
    DAMAGE = 2

    # Speed & Cadence Progression (Nv. 1 -> Nv. 2 -> Nv. 3)
    PATROL_SPEED_BY_LEVEL = {1: 175.0, 2: 245.0, 3: 335.0}
    ATTACK_SPEED_BY_LEVEL = {1: 245.0, 2: 350.0, 3: 480.0}
    SLASH_COOLDOWN_BY_LEVEL = {1: 0.70, 2: 0.46, 3: 0.28}
    STRIKE_RADIUS = 20.0
    TRAIL_MAX_LEN = 7

    def __init__(self, x: float, y: float, drone_index: int = 0):
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.drone_index = drone_index
        self.angle = -math.pi * 0.5
        self.slash_cooldown = 0.15
        self.slash_flash_timer = 0.0
        self.anim_time = drone_index * 1.35
        self.trail: list[tuple[float, float]] = []

    def update(
        self,
        dt: float,
        sword_level: int,
        anchor_x: float,
        anchor_y: float,
        tower_x: float,
        targets: list,
        particles: ParticleEmitter,
    ) -> tuple[object, int] | None:
        """
        Flies autonomously toward active targets across both flanks (or orbits the Hero when idle).
        Returns (struck_target, damage) on the frame a dash-slash connects, else None.
        """
        level = max(1, min(self.MAX_LEVEL, sword_level))
        self.anim_time += dt
        if self.slash_cooldown > 0:
            self.slash_cooldown -= dt
        if self.slash_flash_timer > 0:
            self.slash_flash_timer -= dt

        self.trail.append((self.x, self.y))
        if len(self.trail) > self.TRAIL_MAX_LEN:
            self.trail.pop(0)

        # Pick an alive target (spread slightly across multiple drones so they cover both flanks!)
        alive_targets = [t for t in targets if t.is_alive]
        chosen_target = None
        if alive_targets:
            # Sort primarily by threat proximity to Central Tower, then rotate index for multi-drone spread
            ordered = sorted(alive_targets, key=lambda t: abs(t.get_target_point()[0] - tower_x))
            chosen_target = ordered[self.drone_index % len(ordered)]

        if chosen_target is not None:
            tx, ty = chosen_target.get_target_point()
            dx = tx - self.x
            dy = ty - self.y
            dist = math.hypot(dx, dy)

            if dist <= self.STRIKE_RADIUS and self.slash_cooldown <= 0:
                self.slash_cooldown = self.SLASH_COOLDOWN_BY_LEVEL[level]
                self.slash_flash_timer = 0.14
                # Zip cleanly past the struck target with an energetic blade flourish!
                dash_angle = math.atan2(dy, dx) if dist > 1e-3 else self.angle
                self.angle = dash_angle
                dash_speed = self.ATTACK_SPEED_BY_LEVEL[level]
                self.vx = math.cos(dash_angle) * dash_speed * 0.75
                self.vy = math.sin(dash_angle) * dash_speed * 0.55 - 45.0
                spark_col = COLOR_GOLD if level == 3 else (COLOR_CYAN if level == 1 else COLOR_WHITE)
                particles.burst(tx, ty, count=7 + level * 2, color=spark_col, speed=110.0, size=2.2)
                return (chosen_target, self.DAMAGE)

            # Steer swiftly toward target
            move_speed = self.ATTACK_SPEED_BY_LEVEL[level]
            if dist > 1e-3:
                desired_vx = (dx / dist) * move_speed
                desired_vy = (dy / dist) * move_speed
                steer = min(1.0, (7.5 + level * 2.5) * dt)
                self.vx += (desired_vx - self.vx) * steer
                self.vy += (desired_vy - self.vy) * steer
            self.x += self.vx * dt
            self.y += self.vy * dt
            if math.hypot(self.vx, self.vy) > 10.0:
                self.angle = math.atan2(self.vy, self.vx)
            return None

        # Idle orbit smoothly around the Hero when no targets are active
        orbit_speed = 2.0 + level * 0.75
        orbit_ang = self.anim_time * orbit_speed
        hover_x = anchor_x + math.cos(orbit_ang) * (28.0 + (self.drone_index % 2) * 10.0)
        hover_y = anchor_y - 46.0 + math.sin(orbit_ang * 1.5) * 10.0 - (self.drone_index // 2) * 8.0

        dx = hover_x - self.x
        dy = hover_y - self.y
        dist = math.hypot(dx, dy)
        patrol_speed = self.PATROL_SPEED_BY_LEVEL[level]
        if dist > 2.0:
            step = min(dist, patrol_speed * dt)
            self.x += (dx / dist) * step
            self.y += (dy / dist) * step
            self.angle = math.atan2(dy, dx)
        else:
            self.angle = -math.pi * 0.5 + math.sin(self.anim_time * 3.0) * 0.25

        return None

    def draw(self, surface: pygame.Surface, sword_level: int, cam_x: float, off_x: int, off_y: int):
        sx = int(self.x - cam_x + off_x)
        sy = int(self.y + off_y)
        if sx < -30 or sx > INTERNAL_WIDTH + 30:
            return

        level = max(1, min(self.MAX_LEVEL, sword_level))
        blade_col = COLOR_WHITE if self.slash_flash_timer > 0 else (COLOR_GOLD if level == 3 else (COLOR_CYAN if level == 1 else (120, 245, 255)))
        trail_col = COLOR_GOLD if level == 3 else (COLOR_CYAN if level == 1 else COLOR_GREEN)

        # Speed-scaled motion trail
        trail_count = len(self.trail)
        for idx, (tx, ty) in enumerate(self.trail):
            ratio = (idx + 1) / max(1, trail_count)
            tsx = int(tx - cam_x + off_x)
            tsy = int(ty + off_y)
            r = max(1, int((2 + level) * ratio))
            t_surf = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(t_surf, (*trail_col, int(120 * ratio)), (r + 1, r + 1), r)
            surface.blit(t_surf, (tsx - r - 1, tsy - r - 1))

        # Oriented floating Sealing Sword blade + crossguard + pommel
        cos_a = math.cos(self.angle)
        sin_a = math.sin(self.angle)
        perp_x = -sin_a
        perp_y = cos_a

        tip = (int(sx + cos_a * 13), int(sy + sin_a * 13))
        hilt = (int(sx - cos_a * 8), int(sy - sin_a * 8))
        guard_l = (int(sx - cos_a * 3 + perp_x * 5), int(sy - sin_a * 3 + perp_y * 5))
        guard_r = (int(sx - cos_a * 3 - perp_x * 5), int(sy - sin_a * 3 - perp_y * 5))
        blade_l = (int(sx + cos_a * 2 + perp_x * 2.5), int(sy + sin_a * 2 + perp_y * 2.5))
        blade_r = (int(sx + cos_a * 2 - perp_x * 2.5), int(sy + sin_a * 2 - perp_y * 2.5))

        pygame.draw.polygon(surface, blade_col, [tip, blade_l, hilt, blade_r])
        pygame.draw.line(surface, COLOR_WHITE, (sx, sy), tip, 1)
        pygame.draw.line(surface, COLOR_GOLD, guard_l, guard_r, 2)
        pygame.draw.circle(surface, COLOR_PURPLE if level < 3 else COLOR_ORANGE, hilt, 2)
