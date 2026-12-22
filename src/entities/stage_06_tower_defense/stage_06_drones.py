"""
Autonomous Flying Sword drone entity for Stage 6 (Tower Pinnacle — Action Tower Defense).
Patrols both flanks of the Central Tower and scales flight speed, attack speed, and cadence
across global speed tiers (Nv. 1 -> Nv. 3).
"""
import math
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_ORANGE,
    COLOR_GREEN,
)
from src.shared.fx.effects import ParticleEmitter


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
