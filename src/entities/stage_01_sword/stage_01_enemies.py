"""
Stage 01 (The City of Whispers) enemy entities.
Contains BaseEnemy, ChaserEnemy (melee), and SpitterEnemy (ranged kiting).
"""
import math
import pygame
from src.core.constants import (
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PINK,
    COLOR_CYAN,
    COLOR_PURPLE,
    COLOR_BLACK,
)
from src.entities.stage_01_sword.stage_01_objects import DarkProjectile


class BaseEnemy:
    """Base class for all enemy archetypes."""

    KNOCKBACK_DECAY = 12.0
    FLASH_DURATION = 0.14

    def __init__(self, x: float, y: float, radius: int, max_hp: int, speed: float):
        self.x = x
        self.y = y
        self.radius = radius
        self.max_hp = max_hp
        self.hp = max_hp
        self.speed = speed

        self.knockback_vx = 0.0
        self.knockback_vy = 0.0
        self.flash_timer = 0.0
        self.is_dead = False

    def take_hit(self, damage: int, push_dir_x: float, push_dir_y: float, push_force: float):
        self.hp -= damage
        self.flash_timer = self.FLASH_DURATION
        self.knockback_vx = push_dir_x * push_force
        self.knockback_vy = push_dir_y * push_force
        if self.hp <= 0:
            self.is_dead = True

    def resolve_overlap(self, solids: list[pygame.Rect]):
        """Pushes enemy out if it starts or ends overlapping any solid obstacle."""
        for s in solids:
            rect = self.get_rect()
            if rect.colliderect(s):
                overlap_left = (self.x + self.radius) - s.left
                overlap_right = s.right - (self.x - self.radius)
                overlap_top = (self.y + self.radius) - s.top
                overlap_bottom = s.bottom - (self.y - self.radius)

                min_overlap = min(overlap_left, overlap_right, overlap_top, overlap_bottom)
                if min_overlap == overlap_left:
                    self.x = s.left - self.radius
                elif min_overlap == overlap_right:
                    self.x = s.right + self.radius
                elif min_overlap == overlap_top:
                    self.y = s.top - self.radius
                else:
                    self.y = s.bottom + self.radius

    def update_physics(self, dt: float, solids: list[pygame.Rect]) -> bool:
        """Handles damage flash, overlap de-penetration, and knockback with solid collisions."""
        if self.flash_timer > 0:
            self.flash_timer -= dt

        # Always ensure enemy is not embedded inside an obstacle
        self.resolve_overlap(solids)

        if abs(self.knockback_vx) > 5.0 or abs(self.knockback_vy) > 5.0:
            # Axis-separated knockback movement against solids
            move_x = self.knockback_vx * dt
            self.x += move_x
            rect_x = self.get_rect()
            for s in solids:
                if rect_x.colliderect(s):
                    if move_x > 0:
                        self.x = s.left - self.radius
                    elif move_x < 0:
                        self.x = s.right + self.radius
                    self.knockback_vx = 0.0
                    break

            move_y = self.knockback_vy * dt
            self.y += move_y
            rect_y = self.get_rect()
            for s in solids:
                if rect_y.colliderect(s):
                    if move_y > 0:
                        self.y = s.top - self.radius
                    elif move_y < 0:
                        self.y = s.bottom + self.radius
                    self.knockback_vy = 0.0
                    break

            decay = math.exp(-self.KNOCKBACK_DECAY * dt)
            self.knockback_vx *= decay
            self.knockback_vy *= decay
            return True
        return False

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.radius),
            int(self.y - self.radius),
            self.radius * 2,
            self.radius * 2,
        )

    def draw_health_bar(self, surface: pygame.Surface, px: int, py: int):
        bar_w = 20
        bar_h = 3
        bar_x = px - bar_w // 2
        bar_y = py - self.radius - 6
        pygame.draw.rect(surface, COLOR_BLACK, (bar_x - 1, bar_y - 1, bar_w + 2, bar_h + 2))
        fill_w = max(0, int((self.hp / self.max_hp) * bar_w))
        pygame.draw.rect(surface, COLOR_RED, (bar_x, bar_y, fill_w, bar_h))


class ChaserEnemy(BaseEnemy):
    """Enemy Type 1: Melee Cultist Stalker with wide arena awareness."""

    RADIUS = 12
    MAX_HP = 3
    SPEED = 68.0
    DETECTION_RADIUS = 400.0
    MIN_DISTANCE = 8.0

    def __init__(self, x: float, y: float):
        super().__init__(x, y, self.RADIUS, self.MAX_HP, self.SPEED)

    def update(self, dt: float, player_x: float, player_y: float, solids: list[pygame.Rect]):
        if self.is_dead:
            return

        if self.update_physics(dt, solids):
            return

        dx = player_x - self.x
        dy = player_y - self.y
        dist = math.hypot(dx, dy)

        if self.MIN_DISTANCE < dist < self.DETECTION_RADIUS:
            dir_x = dx / dist
            dir_y = dy / dist

            new_x = self.x + dir_x * self.speed * dt
            rect_x = pygame.Rect(int(new_x - self.radius), int(self.y - self.radius), self.radius * 2, self.radius * 2)
            if not any(rect_x.colliderect(s) for s in solids):
                self.x = new_x

            new_y = self.y + dir_y * self.speed * dt
            rect_y = pygame.Rect(int(self.x - self.radius), int(new_y - self.radius), self.radius * 2, self.radius * 2)
            if not any(rect_y.colliderect(s) for s in solids):
                self.y = new_y

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        if self.is_dead:
            return
        px = int(self.x + offset_x)
        py = int(self.y + offset_y)

        shadow_surf = pygame.Surface((self.radius * 2, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 90), (0, 0, self.radius * 2, 8))
        surface.blit(shadow_surf, (px - self.radius, py + self.radius - 4))

        body_color = COLOR_WHITE if self.flash_timer > 0 else (190, 45, 80)
        pygame.draw.circle(surface, body_color, (px, py), self.radius)

        pygame.draw.circle(surface, COLOR_GOLD, (px - 4, py - 3), 2)
        pygame.draw.circle(surface, COLOR_GOLD, (px + 4, py - 3), 2)

        self.draw_health_bar(surface, px, py)


class SpitterEnemy(BaseEnemy):
    """Enemy Type 2: Tactical Ranged Occultist with extended detection and kiting range."""

    RADIUS = 13
    MAX_HP = 2
    SPEED = 50.0
    DETECTION_RADIUS = 420.0
    IDEAL_MIN_DIST = 130.0
    IDEAL_MAX_DIST = 260.0
    ATTACK_INTERVAL = 2.2
    CHARGE_DURATION = 0.45

    def __init__(self, x: float, y: float):
        super().__init__(x, y, self.RADIUS, self.MAX_HP, self.SPEED)
        self.attack_timer = 1.0
        self.is_charging = False

    def update(
        self,
        dt: float,
        player_x: float,
        player_y: float,
        solids: list[pygame.Rect],
        projectiles_out: list[DarkProjectile],
    ):
        if self.is_dead:
            return

        if self.update_physics(dt, solids):
            return

        dx = player_x - self.x
        dy = player_y - self.y
        dist = max(0.001, math.hypot(dx, dy))

        # Only engage and reposition if player is within detection radius
        if dist > self.DETECTION_RADIUS:
            return

        move_dir = 0.0
        if dist < self.IDEAL_MIN_DIST:
            move_dir = -1.0
        elif dist > self.IDEAL_MAX_DIST:
            move_dir = 1.0

        if move_dir != 0.0:
            dir_x = (dx / dist) * move_dir
            dir_y = (dy / dist) * move_dir

            new_x = self.x + dir_x * self.speed * dt
            rect_x = pygame.Rect(int(new_x - self.radius), int(self.y - self.radius), self.radius * 2, self.radius * 2)
            if not any(rect_x.colliderect(s) for s in solids):
                self.x = new_x

            new_y = self.y + dir_y * self.speed * dt
            rect_y = pygame.Rect(int(self.x - self.radius), int(new_y - self.radius), self.radius * 2, self.radius * 2)
            if not any(rect_y.colliderect(s) for s in solids):
                self.y = new_y

        self.attack_timer -= dt
        self.is_charging = (self.attack_timer <= self.CHARGE_DURATION)

        if self.attack_timer <= 0.0:
            self.attack_timer = self.ATTACK_INTERVAL
            self.is_charging = False
            projectiles_out.append(DarkProjectile(self.x, self.y, player_x, player_y))

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        if self.is_dead:
            return
        px = int(self.x + offset_x)
        py = int(self.y + offset_y)

        shadow_surf = pygame.Surface((self.radius * 2, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 90), (0, 0, self.radius * 2, 8))
        surface.blit(shadow_surf, (px - self.radius, py + self.radius - 4))

        body_color = COLOR_WHITE if self.flash_timer > 0 else (90, 40, 150)
        pts = [
            (px, py - self.radius),
            (px + self.radius, py),
            (px, py + self.radius),
            (px - self.radius, py),
        ]
        pygame.draw.polygon(surface, body_color, pts)
        border_col = COLOR_PINK if self.is_charging else COLOR_PURPLE
        pygame.draw.polygon(surface, border_col, pts, width=2)

        eye_color = COLOR_GOLD if self.is_charging else COLOR_CYAN
        eye_radius = 4 if self.is_charging else 2
        pygame.draw.circle(surface, eye_color, (px, py), eye_radius)

        self.draw_health_bar(surface, px, py)
