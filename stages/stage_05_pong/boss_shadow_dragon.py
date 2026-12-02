"""
Boss Entity, AI Paddle, and Shadow Projectiles for Stage 5 (Forest Hill Arena).
Boss: Shadow Dragon (Dragão das Sombras).
Unique Pong Boss Mechanics:
- The Dragon's moving horned HEAD acts as the opposing Pong paddle!
  - Normal reflected orb hitting the Head -> Dragon bats it back in a faster Pong rally!
  - SUPER SMASH orb hitting the Head -> CRITICAL HIT (-3 HP) shattering through its guard!
- Any reflected orb that slips past the Head into the looming Dragon BODY -> GOAL (-1 HP)!
- Fires two visually distinct projectile types:
  1. Deflectable Dragon Orbs (Orange/Gold) at challenging diagonal & banked Pong angles.
  2. Corrupted Shadow Bolts (Dark Purple/Red) that harm the Hero on contact and must be dodged!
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
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_BLACK,
    COLOR_LIGHT_GRAY,
    COLOR_ORANGE,
    COLOR_PINK,
)
from shared.fx.effects import ParticleEmitter, ScreenShake
from shared.ui.text_renderer import TextRenderer


class ShadowBolt:
    """Hazardous dark-purple shadow spear fired by the Shadow Dragon; damages the Hero on contact."""
    WIDTH = 22
    HEIGHT = 10
    BASE_SPEED = 235.0

    def __init__(self, x: float, y: float, angle_rad: float, speed: float | None = None):
        self.x = x
        self.y = y
        self.speed = self.BASE_SPEED if speed is None else speed
        self.vx = math.cos(angle_rad) * self.speed
        self.vy = math.sin(angle_rad) * self.speed
        self.is_destroyed = False
        self.anim_time = 0.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.y - self.HEIGHT // 2),
            self.WIDTH,
            self.HEIGHT,
        )

    def update(self, dt: float, top_y: float, bottom_y: float, particles: ParticleEmitter):
        """Advances shadow bolt and bounces cleanly off top/bottom wind rails."""
        if self.is_destroyed:
            return
        self.anim_time += dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        half_h = self.HEIGHT * 0.5
        if self.y - half_h <= top_y:
            self.y = top_y + half_h
            self.vy = abs(self.vy)
            particles.burst(self.x, top_y + 2, count=5, color=COLOR_PURPLE, speed=65.0, size=2.0)
        elif self.y + half_h >= bottom_y:
            self.y = bottom_y - half_h
            self.vy = -abs(self.vy)
            particles.burst(self.x, bottom_y - 2, count=5, color=COLOR_PURPLE, speed=65.0, size=2.0)

    def draw(self, surface: pygame.Surface):
        if self.is_destroyed:
            return

        cx, cy = int(self.x), int(self.y)
        flicker = int(math.sin(self.anim_time * 28.0) * 2)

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


class ShadowDragon:
    """Colossal Shadow Dragon boss whose head serves as the opposing Pong paddle."""
    MAX_HP = 30
    HEAD_CRIT_DAMAGE = 3
    BODY_GOAL_DAMAGE = 1

    # Positioning & Dimensions
    HEAD_X = 532.0
    BODY_GOAL_X = 592.0
    HEAD_WIDTH = 36
    HEAD_HEIGHT = 60

    # AI Movement & Combat Tuning
    HEAD_TRACK_SPEED = 162.0
    HEAD_PATROL_SPEED = 115.0
    HEAD_STUN_DURATION = 0.45
    MAX_RETURN_ANGLE_RAD = math.radians(48.0)

    ORB_WINDUP = 0.44
    BOLT_WINDUP = 0.48
    ORB_SERVE_COOLDOWN = 0.95
    BOLT_COOLDOWN = 2.85

    # Charge Types
    CHARGE_NONE = 0
    CHARGE_ORB = 1
    CHARGE_BOLT = 2

    # Palette
    COLOR_SCALE_DARK = (26, 20, 38)
    COLOR_SCALE_MID = (48, 34, 68)
    COLOR_SCALE_HIGHLIGHT = (82, 54, 112)
    COLOR_WING_MEMBRANE = (64, 24, 58)
    COLOR_HORN = (175, 168, 192)

    def __init__(self, arena_top: float, arena_bottom: float):
        self.arena_top = arena_top
        self.arena_bottom = arena_bottom

        self.hp = self.MAX_HP
        self.head_y = (arena_top + arena_bottom) * 0.5
        self.patrol_target_y = self.head_y

        # Timers & Feedback
        self.is_defeated = False
        self.head_flash_timer = 0.0
        self.body_flash_timer = 0.0
        self.head_stun_timer = 0.0
        self.anim_time = 0.0

        # Firing State Machine
        self.charge_type = self.CHARGE_NONE
        self.charge_timer = 0.0
        self.orb_serve_timer = 0.70
        self.bolt_cooldown_timer = 2.20

    def reset(self):
        """Resets Shadow Dragon HP, head position, and firing timers."""
        self.hp = self.MAX_HP
        self.head_y = (self.arena_top + self.arena_bottom) * 0.5
        self.patrol_target_y = self.head_y
        self.is_defeated = False
        self.head_flash_timer = 0.0
        self.body_flash_timer = 0.0
        self.head_stun_timer = 0.0
        self.charge_type = self.CHARGE_NONE
        self.charge_timer = 0.0
        self.orb_serve_timer = 0.70
        self.bolt_cooldown_timer = 2.20

    def get_head_rect(self) -> pygame.Rect:
        """Returns the Dragon Head Pong paddle hitbox."""
        return pygame.Rect(
            int(self.HEAD_X - self.HEAD_WIDTH // 2),
            int(self.head_y - self.HEAD_HEIGHT // 2),
            self.HEAD_WIDTH,
            self.HEAD_HEIGHT,
        )

    def take_head_critical(self) -> bool:
        """Applies critical damage when a Super Smashed orb slams into the Dragon's Head."""
        if self.is_defeated:
            return False
        self.hp = max(0, self.hp - self.HEAD_CRIT_DAMAGE)
        self.head_flash_timer = 0.24
        self.head_stun_timer = self.HEAD_STUN_DURATION
        self.charge_type = self.CHARGE_NONE
        if self.hp <= 0:
            self.is_defeated = True
            return True
        return False

    def take_body_goal(self) -> bool:
        """Applies body damage when a reflected orb gets past the Head and hits the Dragon's Body."""
        if self.is_defeated:
            return False
        self.hp = max(0, self.hp - self.BODY_GOAL_DAMAGE)
        self.body_flash_timer = 0.20
        if self.hp <= 0:
            self.is_defeated = True
            return True
        return False

    def compute_head_deflection_angle(self, orb_y: float) -> float:
        """Returns a challenging leftward Pong angle when the Dragon's Head bats back a normal orb."""
        offset_norm = (orb_y - self.head_y) / (self.HEAD_HEIGHT * 0.5)
        offset_norm = max(-1.0, min(1.0, offset_norm))
        # Add subtle angle bias so returns are never boring dead-flat loops
        if abs(offset_norm) < 0.20:
            offset_norm = random.choice([-0.42, 0.42])
        return math.pi - (offset_norm * self.MAX_RETURN_ANGLE_RAD)

    def update(
        self,
        dt: float,
        player_y: float,
        active_orbs: list,
        particles: ParticleEmitter,
    ) -> tuple[str | None, float, float, float]:
        """
        Updates Dragon Head Pong tracking and firing charge timers.
        Returns a spawn command tuple: (kind, x, y, angle_rad) where kind is 'orb', 'bolt', or None.
        """
        self.anim_time += dt
        if self.head_flash_timer > 0:
            self.head_flash_timer -= dt
        if self.body_flash_timer > 0:
            self.body_flash_timer -= dt
        if self.head_stun_timer > 0:
            self.head_stun_timer -= dt

        if self.is_defeated:
            return (None, 0.0, 0.0, 0.0)

        # 1. Head Pong Paddle AI Tracking
        if self.head_stun_timer <= 0:
            incoming_orbs = [o for o in active_orbs if not o.is_destroyed and o.vx > 0]
            if incoming_orbs:
                # Track the closest orb heading right toward the Dragon!
                closest = max(incoming_orbs, key=lambda o: o.x)
                diff = closest.y - self.head_y
                max_step = self.HEAD_TRACK_SPEED * dt
                if abs(diff) <= max_step:
                    self.head_y = closest.y
                else:
                    self.head_y += max_step if diff > 0 else -max_step
            else:
                # Patrol smoothly across heights so shots come from varied lanes
                if abs(self.patrol_target_y - self.head_y) < 10.0:
                    margin = self.HEAD_HEIGHT * 0.5 + 16.0
                    self.patrol_target_y = random.uniform(self.arena_top + margin, self.arena_bottom - margin)
                diff = self.patrol_target_y - self.head_y
                step = self.HEAD_PATROL_SPEED * dt
                self.head_y += step if diff > 0 else -step

        # Clamp head inside top/bottom wind rails
        half_h = self.HEAD_HEIGHT * 0.5
        self.head_y = max(self.arena_top + half_h + 4.0, min(self.arena_bottom - half_h - 4.0, self.head_y))

        # 2. Charging & Firing Telegraphed Projectiles
        if self.charge_type != self.CHARGE_NONE:
            self.charge_timer -= dt
            # Visual mouth charging sparks
            if int(self.anim_time * 24) % 2 == 0:
                col = COLOR_ORANGE if self.charge_type == self.CHARGE_ORB else COLOR_PURPLE
                particles.burst(self.HEAD_X - 20, self.head_y + 4, count=1, color=col, speed=45.0, size=2.0)

            if self.charge_timer <= 0:
                fired_kind = "orb" if self.charge_type == self.CHARGE_ORB else "bolt"
                self.charge_type = self.CHARGE_NONE
                muzzle_x = self.HEAD_X - 22.0
                muzzle_y = self.head_y + 2.0

                if fired_kind == "orb":
                    self.orb_serve_timer = self.ORB_SERVE_COOLDOWN
                    angle = self._choose_challenging_orb_angle()
                    return ("orb", muzzle_x, muzzle_y, angle)
                else:
                    self.bolt_cooldown_timer = self.BOLT_COOLDOWN
                    # Aim dark shadow bolt toward player's current height (with slight angle variance!)
                    dx = 114.0 - muzzle_x
                    dy = (player_y + random.uniform(-22.0, 22.0)) - muzzle_y
                    angle = math.atan2(dy, dx)
                    return ("bolt", muzzle_x, muzzle_y, angle)
            return (None, 0.0, 0.0, 0.0)

        # 3. Decide When to Start Charging Next Orb or Shadow Bolt
        if self.head_stun_timer > 0:
            return (None, 0.0, 0.0, 0.0)

        # Priority 1: Keep a deflectable Pong Orb in play!
        if len(active_orbs) == 0:
            self.orb_serve_timer -= dt
            if self.orb_serve_timer <= 0:
                self.charge_type = self.CHARGE_ORB
                self.charge_timer = self.ORB_WINDUP
                return (None, 0.0, 0.0, 0.0)

        # Priority 2: Weave hazardous Shadow Bolts to pressure the player to dodge!
        self.bolt_cooldown_timer -= dt
        if self.bolt_cooldown_timer <= 0:
            self.charge_type = self.CHARGE_BOLT
            self.charge_timer = self.BOLT_WINDUP
            return (None, 0.0, 0.0, 0.0)

        return (None, 0.0, 0.0, 0.0)

    def _choose_challenging_orb_angle(self) -> float:
        """Selects sharp diagonal & bank-shot angles to test the player's Pong reflexes."""
        # Mix of sharp bank-shots (36..48 deg) and tricky diagonals (16..28 deg)
        deg = random.choice([-46.0, -36.0, -24.0, -14.0, 14.0, 24.0, 36.0, 46.0])
        return math.pi + math.radians(deg)

    def draw(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the colossal Shadow Dragon Body, beating wings, sinuous neck, and Head Paddle."""
        if self.is_defeated:
            return

        body_x = int(self.BODY_GOAL_X + off_x)
        top_y = int(self.arena_top + off_y)
        bot_y = int(self.arena_bottom + off_y)
        center_y = (top_y + bot_y) // 2

        # 1. Colossal Beating Dragon Wings & Looming Shadow Body (Goal Zone: x >= BODY_GOAL_X)
        wing_flap = int(math.sin(self.anim_time * 4.5) * 14)
        body_col = COLOR_WHITE if self.body_flash_timer > 0 else self.COLOR_SCALE_DARK
        scale_col = COLOR_PINK if self.body_flash_timer > 0 else self.COLOR_SCALE_MID
        wing_col = COLOR_RED if self.body_flash_timer > 0 else self.COLOR_WING_MEMBRANE

        # Upper & Lower giant wing silhouettes extending behind the goal line
        upper_wing = [
            (body_x + 8, center_y - 25),
            (body_x - 36, top_y + 12 + wing_flap),
            (INTERNAL_WIDTH, top_y + 4),
            (INTERNAL_WIDTH, center_y),
        ]
        lower_wing = [
            (body_x + 8, center_y + 25),
            (body_x - 36, bot_y - 12 - wing_flap),
            (INTERNAL_WIDTH, bot_y - 4),
            (INTERNAL_WIDTH, center_y),
        ]
        pygame.draw.polygon(surface, wing_col, upper_wing)
        pygame.draw.polygon(surface, wing_col, lower_wing)
        pygame.draw.polygon(surface, self.COLOR_SCALE_HIGHLIGHT, upper_wing, width=1)
        pygame.draw.polygon(surface, self.COLOR_SCALE_HIGHLIGHT, lower_wing, width=1)

        # Massive Shadow Dragon Torso Wall (Body Goal Zone!)
        body_rect = pygame.Rect(body_x, top_y + 2, INTERNAL_WIDTH - body_x, bot_y - top_y - 4)
        pygame.draw.rect(surface, body_col, body_rect)
        pygame.draw.line(surface, COLOR_PURPLE if self.body_flash_timer <= 0 else COLOR_WHITE, (body_x, top_y + 2), (body_x, bot_y - 2), 3)

        # Glowing ribbed chest scales along the Body Goal line
        for sy in range(top_y + 18, bot_y - 14, 24):
            pygame.draw.arc(surface, scale_col, (body_x + 4, sy - 8, 34, 18), math.pi * 0.6, math.pi * 1.4, 3)
            pygame.draw.circle(surface, (110, 42, 130) if self.body_flash_timer <= 0 else COLOR_GOLD, (body_x + 22, sy), 3)

        # 2. Sinuous Segmented Dragon Neck connecting Torso -> Moving Head Paddle
        hx = int(self.HEAD_X + off_x)
        hy = int(self.head_y + off_y)
        neck_start = (body_x + 12, center_y)
        for i in range(1, 5):
            t = i / 5.0
            nx = int(neck_start[0] + (hx + 10 - neck_start[0]) * t)
            ny = int(neck_start[1] + (hy - neck_start[1]) * t + math.sin(self.anim_time * 5.0 + i) * 4.0)
            seg_r = int(14 - i * 1.2)
            pygame.draw.circle(surface, self.COLOR_SCALE_MID, (nx, ny), seg_r)
            pygame.draw.circle(surface, self.COLOR_SCALE_HIGHLIGHT, (nx, ny), seg_r, width=1)

        # 3. Horned Shadow Dragon HEAD (The Opposing Pong Paddle!)
        head_rect = self.get_head_rect().move(off_x, off_y)
        head_col = COLOR_WHITE if self.head_flash_timer > 0 else self.COLOR_SCALE_MID
        jaw_open = 6 if self.charge_type != self.CHARGE_NONE else 2

        # Subtle paddle boundary glow so player clearly sees the Head's Pong paddle reach
        paddle_glow = pygame.Surface((head_rect.width + 8, head_rect.height + 8), pygame.SRCALPHA)
        glow_col = COLOR_GOLD if self.head_flash_timer > 0 else COLOR_PURPLE
        pygame.draw.rect(paddle_glow, (*glow_col, 65), (0, 0, head_rect.width + 8, head_rect.height + 8), border_radius=8)
        surface.blit(paddle_glow, (head_rect.left - 4, head_rect.top - 4))

        # Swept Back Horns (top & bottom of head paddle!)
        top_horn = [(hx + 2, head_rect.top + 8), (hx + 24, head_rect.top - 10), (hx + 12, head_rect.top + 18)]
        bot_horn = [(hx + 2, head_rect.bottom - 8), (hx + 24, head_rect.bottom + 10), (hx + 12, head_rect.bottom - 18)]
        pygame.draw.polygon(surface, self.COLOR_HORN, top_horn)
        pygame.draw.polygon(surface, self.COLOR_HORN, bot_horn)

        # Upper Cranium & Snout
        upper_snout = [
            (head_rect.left, hy - 2 - jaw_open),
            (head_rect.left + 8, head_rect.top + 4),
            (head_rect.right, head_rect.top + 6),
            (head_rect.right, hy - 1),
        ]
        pygame.draw.polygon(surface, head_col, upper_snout)
        pygame.draw.polygon(surface, COLOR_GOLD if self.head_flash_timer > 0 else self.COLOR_SCALE_HIGHLIGHT, upper_snout, width=2)

        # Lower Jaw
        lower_jaw = [
            (head_rect.left + 4, hy + 2 + jaw_open),
            (head_rect.right, hy + 2),
            (head_rect.right, head_rect.bottom - 6),
            (head_rect.left + 10, head_rect.bottom - 4),
        ]
        pygame.draw.polygon(surface, self.COLOR_SCALE_DARK if self.head_flash_timer <= 0 else COLOR_PINK, lower_jaw)
        pygame.draw.polygon(surface, self.COLOR_SCALE_HIGHLIGHT, lower_jaw, width=2)

        # Fierce Glowing Dragon Eye
        eye_col = COLOR_GOLD if self.head_stun_timer > 0 else COLOR_RED
        pygame.draw.polygon(surface, eye_col, [(hx - 6, hy - 12), (hx + 4, hy - 16), (hx + 2, hy - 9)])
        pygame.draw.circle(surface, COLOR_WHITE, (hx - 2, hy - 12), 1)

        # Telegraphed Mouth Charge Orb!
        if self.charge_type != self.CHARGE_NONE:
            mx, my = head_rect.left - 2, hy + 2
            charge_r = 5 + int(math.sin(self.anim_time * 32.0) * 2)
            if self.charge_type == self.CHARGE_ORB:
                pygame.draw.circle(surface, COLOR_ORANGE, (mx, my), charge_r + 2)
                pygame.draw.circle(surface, COLOR_GOLD, (mx, my), charge_r)
            else:
                pygame.draw.circle(surface, COLOR_PURPLE, (mx, my), charge_r + 2)
                pygame.draw.circle(surface, COLOR_RED, (mx, my), charge_r)

    def draw_boss_hud(self, surface: pygame.Surface):
        """Draws the Shadow Dragon's HP bar at the top-right of the Forest Hill Arena."""
        bar_w = 236
        bar_h = 11
        bar_x = INTERNAL_WIDTH - bar_w - 18
        bar_y = 26

        TextRenderer.draw_panel(
            surface,
            pygame.Rect(bar_x - 8, 6, bar_w + 16, 40),
            bg_color=(20, 14, 28),
            border_color=COLOR_PURPLE,
            border_width=1,
        )
        TextRenderer.draw_text(
            surface,
            f"DRAGÃO DAS SOMBRAS ({self.hp}/{self.MAX_HP} HP)",
            bar_x + bar_w // 2,
            10,
            size=11,
            color=COLOR_RED if self.hp <= self.MAX_HP // 3 else COLOR_GOLD,
            align="center",
        )
        pygame.draw.rect(surface, (30, 18, 36), (bar_x, bar_y, bar_w, bar_h))
        fill_w = max(0, int(bar_w * (self.hp / self.MAX_HP)))
        if fill_w > 0:
            fill_col = COLOR_RED if self.hp <= self.MAX_HP // 3 else COLOR_PURPLE
            pygame.draw.rect(surface, fill_col, (bar_x, bar_y, fill_w, bar_h))
            pygame.draw.line(surface, COLOR_PINK, (bar_x, bar_y + 1), (bar_x + fill_w, bar_y + 1), 1)
        pygame.draw.rect(surface, COLOR_GOLD, (bar_x, bar_y, bar_w, bar_h), width=1)
