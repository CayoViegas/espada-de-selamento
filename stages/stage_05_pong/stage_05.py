"""
STAGE 5: Forest Hill Arena (Colina da Floresta).
Genre-Shifter: Action-Pong Boss Battle defending the village behind the hero.
Step 1: Forest Hill Arena, Vertical Defender (Paddle), Pong Physics & Super Smash:
- Full-screen 640x360 Pong arena with the lit village/city barrier on the left and bankable wind rails.
- Responsive vertical hero movement (Arrows / WASD) + Vertical Dash (Z / A / Shift) with afterimages.
- Authentic Pong angle deflection based on paddle hit offset.
- Timed Super Smash (X / Space / J) boosting speed, igniting orbs gold, and dealing 2x damage.
- Dual vitality HUD: Hero HP (ready for dark projectiles in Step 2) and City Integrity Shield.
- Step 1 practice orb launcher on the right wall to test angled shots, bank bounces, and Super Smashes.
"""
from dataclasses import dataclass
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
    COLOR_GREEN,
    COLOR_BLUE,
    COLOR_ORANGE,
    COLOR_PINK,
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ScreenShake, ParticleEmitter


@dataclass
class VerticalAfterimage:
    """Fading cyan silhouette left behind during the hero's Vertical Dash."""
    x: float
    y: float
    timer: float
    max_timer: float


@dataclass
class FloatingCallout:
    """Temporary floating combat callout (e.g., SUPER SMASH!, -1 CIDADE)."""
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    timer: float


class PongOrb:
    """Deflectable energy orb governed by Pong wall-bounce and paddle-angle physics."""
    RADIUS = 7
    BASE_SPEED = 240.0
    SPEED_STEP_PER_BOUNCE = 18.0
    SMASH_SPEED_MULT = 1.42
    MAX_SPEED = 470.0
    TRAIL_MAX_LEN = 8

    def __init__(self, x: float, y: float, angle_rad: float, speed: float | None = None):
        self.x = x
        self.y = y
        self.speed = self.BASE_SPEED if speed is None else speed
        self.vx = math.cos(angle_rad) * self.speed
        self.vy = math.sin(angle_rad) * self.speed
        self.is_reflected = False      # True when flying right toward the Boss/Target
        self.is_super_smashed = False  # True when ignited via timed Super Smash (2x damage)
        self.damage = 1
        self.is_destroyed = False
        self.trail: list[tuple[float, float]] = []

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.RADIUS),
            int(self.y - self.RADIUS),
            self.RADIUS * 2,
            self.RADIUS * 2,
        )

    def deflect_right(self, angle_rad: float, is_smash: bool):
        """Reverses orb rightward with Pong paddle angle and optional Super Smash boost."""
        self.is_reflected = True
        if is_smash:
            self.is_super_smashed = True
            self.damage = 2
            self.speed = min(self.MAX_SPEED, max(self.speed, self.BASE_SPEED) * self.SMASH_SPEED_MULT)
        else:
            self.is_super_smashed = False
            self.damage = 1
            self.speed = min(self.MAX_SPEED, self.speed + self.SPEED_STEP_PER_BOUNCE)

        self.vx = abs(math.cos(angle_rad) * self.speed)
        self.vy = math.sin(angle_rad) * self.speed

    def update(self, dt: float, top_y: float, bottom_y: float, particles: ParticleEmitter):
        """Advances orb and bounces cleanly off upper and lower arena wind rails."""
        if self.is_destroyed:
            return

        self.trail.append((self.x, self.y))
        if len(self.trail) > self.TRAIL_MAX_LEN:
            self.trail.pop(0)

        self.x += self.vx * dt
        self.y += self.vy * dt

        # Top rail bounce
        if self.y - self.RADIUS <= top_y:
            self.y = top_y + self.RADIUS
            self.vy = abs(self.vy)
            col = COLOR_GOLD if self.is_super_smashed else COLOR_CYAN
            particles.burst(self.x, top_y + 2, count=7, color=col, speed=85.0, size=2.0)

        # Bottom rail bounce
        elif self.y + self.RADIUS >= bottom_y:
            self.y = bottom_y - self.RADIUS
            self.vy = -abs(self.vy)
            col = COLOR_GOLD if self.is_super_smashed else COLOR_CYAN
            particles.burst(self.x, bottom_y - 2, count=7, color=col, speed=85.0, size=2.0)

    def draw(self, surface: pygame.Surface):
        if self.is_destroyed:
            return

        # Motion Trail
        trail_col = COLOR_GOLD if self.is_super_smashed else (COLOR_CYAN if self.is_reflected else COLOR_ORANGE)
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
        else:
            pygame.draw.circle(surface, COLOR_RED, (cx, cy), outer_r)
            pygame.draw.circle(surface, COLOR_ORANGE, (cx, cy), self.RADIUS - 1)
            pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 3)


class Stage05Pong(BaseStage):
    """Stage 5: Forest Hill Arena - Action-Pong defense prototype (Step 1)."""
    # Arena Boundaries
    ARENA_TOP = 54.0
    ARENA_BOTTOM = 330.0
    CITY_WALL_X = 68.0
    PLAYER_X = 114.0
    RIGHT_TARGET_X = 588.0

    # Player Paddle & Vertical Dash Constants
    PADDLE_WIDTH = 16
    PADDLE_HEIGHT = 54
    PLAYER_SPEED = 245.0
    DASH_SPEED = 540.0
    DASH_DURATION = 0.14
    DASH_COOLDOWN = 0.30
    AFTERIMAGE_INTERVAL = 0.025
    AFTERIMAGE_LIFETIME = 0.14

    # Super Smash Timing Constants
    SMASH_WINDOW = 0.16
    SMASH_COOLDOWN = 0.24
    SMASH_EXTRA_REACH = 14
    MAX_BOUNCE_ANGLE_RAD = math.radians(54.0)

    # Dual Vitality Bars
    HERO_MAX_HP = 4
    CITY_MAX_HP = 5

    # Step 1 Practice Launcher Cadence
    SERVE_DELAY = 1.05
    HITSTOP_SMASH = 3
    HITSTOP_NORMAL = 1

    # Forest Hill Twilight Palette
    COLOR_SKY_TOP = (12, 18, 30)
    COLOR_SKY_HORIZON = (24, 38, 46)
    COLOR_HILL_FAR = (18, 34, 28)
    COLOR_HILL_NEAR = (26, 48, 34)
    COLOR_CITY_TOWER = (34, 38, 56)
    COLOR_CITY_ROOF = (68, 42, 54)
    COLOR_RAIL = (65, 130, 155)

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        # Player Vertical State
        self.player_y = (self.ARENA_TOP + self.ARENA_BOTTOM) * 0.5
        self.player_vy = 0.0
        self.hero_hp = self.HERO_MAX_HP
        self.city_hp = self.CITY_MAX_HP
        self.city_flash_timer = 0.0
        self.is_dead = False
        self.fail_reason = ""

        # Vertical Dash State
        self.is_dashing = False
        self.dash_dir = 0
        self.dash_timer = 0.0
        self.dash_cooldown_timer = 0.0
        self.afterimage_timer = 0.0
        self.afterimages: list[VerticalAfterimage] = []

        # Super Smash State
        self.is_smashing = False
        self.smash_timer = 0.0
        self.smash_cooldown_timer = 0.0

        # Active Orbs & Practice Target (Step 1)
        self.orbs: list[PongOrb] = []
        self.serve_timer = 0.6
        self.target_y = (self.ARENA_TOP + self.ARENA_BOTTOM) * 0.5
        self.target_flash_timer = 0.0
        self.deflect_count = 0
        self.smash_count = 0

        # Visual Juice
        self.shake = ScreenShake()
        self.particles = ParticleEmitter()
        self.callouts: list[FloatingCallout] = []
        self.hitstop = 0
        self.anim_time = 0.0
        self.stars = [(random.randint(80, INTERNAL_WIDTH - 20), random.randint(58, 175)) for _ in range(28)]

        self._reset_stage()

    def _reset_stage(self):
        """Resets Stage 5 arena, dual vitality bars, and serves a fresh opening orb."""
        self.player_y = (self.ARENA_TOP + self.ARENA_BOTTOM) * 0.5
        self.player_vy = 0.0
        self.hero_hp = self.HERO_MAX_HP
        self.city_hp = self.CITY_MAX_HP
        self.city_flash_timer = 0.0
        self.is_dead = False
        self.fail_reason = ""

        self.is_dashing = False
        self.dash_dir = 0
        self.dash_timer = 0.0
        self.dash_cooldown_timer = 0.0
        self.afterimages.clear()

        self.is_smashing = False
        self.smash_timer = 0.0
        self.smash_cooldown_timer = 0.0

        self.orbs.clear()
        self.callouts.clear()
        self.serve_timer = 0.55
        self.target_flash_timer = 0.0
        self.deflect_count = 0
        self.smash_count = 0
        self.hitstop = 0

    def enter(self, previous_stage_id: str | None = None):
        self._reset_stage()

    def exit(self):
        pass

    def handle_event(self, event: pygame.event.Event):
        pass

    def get_paddle_rect(self) -> pygame.Rect:
        """Returns the hero's vertical deflection paddle bounding box."""
        return pygame.Rect(
            int(self.PLAYER_X - self.PADDLE_WIDTH // 2),
            int(self.player_y - self.PADDLE_HEIGHT // 2),
            self.PADDLE_WIDTH,
            self.PADDLE_HEIGHT,
        )

    def get_smash_rect(self) -> pygame.Rect:
        """Returns the slightly wider golden arc hitbox active during a timed Super Smash."""
        base = self.get_paddle_rect()
        return pygame.Rect(
            base.left,
            base.top - 6,
            base.width + self.SMASH_EXTRA_REACH,
            base.height + 12,
        )

    def update(self, dt: float):
        # Universal Menu & Reset shortcuts
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return

        if self.input_manager.just_pressed("RESET"):
            self._reset_stage()
            return

        self.anim_time += dt

        if self.hitstop > 0:
            self.hitstop -= 1
            return

        self.shake.update(dt)
        self.particles.update(dt)

        if self.city_flash_timer > 0:
            self.city_flash_timer -= dt
        if self.target_flash_timer > 0:
            self.target_flash_timer -= dt

        # Update floating callouts
        alive_callouts: list[FloatingCallout] = []
        for c in self.callouts:
            c.timer -= dt
            c.y -= 26.0 * dt
            if c.timer > 0:
                alive_callouts.append(c)
        self.callouts = alive_callouts

        if self.is_dead:
            return

        # 1. Update Vertical Defender Movement, Dash & Super Smash
        self._update_player(dt)

        # 2. Step 1 Practice Launcher (replaced by Boss Shadow Dragon in Step 2)
        self._update_practice_launcher(dt)

        # 3. Update Pong Orbs, Paddle Deflections & City Barrier Impacts
        self._update_orbs(dt)

    def _update_player(self, dt: float):
        """Processes vertical movement, vertical dash, and timed Super Smash."""
        held = self.input_manager.current_keys
        pressed = self.input_manager.just_pressed_keys

        # Vertical input (Arrows or W/S)
        move_y = 0
        if pygame.K_UP in held or pygame.K_w in held:
            move_y -= 1
        if pygame.K_DOWN in held or pygame.K_s in held:
            move_y += 1

        dash_pressed = (
            pygame.K_z in pressed
            or pygame.K_LSHIFT in pressed
            or pygame.K_RSHIFT in pressed
            or pygame.K_a in pressed
        )
        smash_pressed = (
            pygame.K_x in pressed
            or pygame.K_SPACE in pressed
            or pygame.K_j in pressed
        )

        # Cooldowns
        if self.dash_cooldown_timer > 0:
            self.dash_cooldown_timer -= dt
        if self.smash_cooldown_timer > 0:
            self.smash_cooldown_timer -= dt

        # Initiate Vertical Dash
        if dash_pressed and not self.is_dashing and self.dash_cooldown_timer <= 0 and move_y != 0:
            self.is_dashing = True
            self.dash_dir = move_y
            self.dash_timer = self.DASH_DURATION
            self.particles.burst(self.PLAYER_X, self.player_y, count=7, color=COLOR_CYAN, speed=85.0, size=2.5)

        # Update Vertical Position
        if self.is_dashing:
            self.dash_timer -= dt
            self.player_vy = self.dash_dir * self.DASH_SPEED
            self.afterimage_timer -= dt
            if self.afterimage_timer <= 0:
                self.afterimage_timer = self.AFTERIMAGE_INTERVAL
                self.afterimages.append(
                    VerticalAfterimage(self.PLAYER_X, self.player_y, self.AFTERIMAGE_LIFETIME, self.AFTERIMAGE_LIFETIME)
                )
            if self.dash_timer <= 0:
                self.is_dashing = False
                self.dash_cooldown_timer = self.DASH_COOLDOWN
        else:
            self.player_vy = move_y * self.PLAYER_SPEED

        self.player_y += self.player_vy * dt

        # Clamp paddle cleanly inside top/bottom rails
        half_h = self.PADDLE_HEIGHT * 0.5
        min_y = self.ARENA_TOP + half_h + 2.0
        max_y = self.ARENA_BOTTOM - half_h - 2.0
        if self.player_y < min_y:
            self.player_y = min_y
            self.is_dashing = False
        elif self.player_y > max_y:
            self.player_y = max_y
            self.is_dashing = False

        # Fade dash afterimages
        alive_imgs: list[VerticalAfterimage] = []
        for img in self.afterimages:
            img.timer -= dt
            if img.timer > 0:
                alive_imgs.append(img)
        self.afterimages = alive_imgs

        # Initiate & Update Super Smash Timing Window
        if smash_pressed and not self.is_smashing and self.smash_cooldown_timer <= 0:
            self.is_smashing = True
            self.smash_timer = self.SMASH_WINDOW
            self.particles.burst(self.PLAYER_X + 14, self.player_y, count=6, color=COLOR_GOLD, speed=90.0, size=2.0)

        if self.is_smashing:
            self.smash_timer -= dt
            if self.smash_timer <= 0:
                self.is_smashing = False
                self.smash_cooldown_timer = self.SMASH_COOLDOWN

    def _update_practice_launcher(self, dt: float):
        """Step 1 moving practice target on the right serving angled & banked Pong orbs."""
        center_y = (self.ARENA_TOP + self.ARENA_BOTTOM) * 0.5
        self.target_y = center_y + math.sin(self.anim_time * 1.45) * 90.0

        if len(self.orbs) == 0:
            self.serve_timer -= dt
            if self.serve_timer <= 0:
                self._serve_practice_orb()

    def _serve_practice_orb(self):
        """Fires a practice deflectable orb at a challenging Pong angle (including bank shots)."""
        # Choose challenging leftward angle between -48 deg and +48 deg around pi (left)
        deg = random.choice([-44.0, -32.0, -18.0, 0.0, 18.0, 32.0, 44.0])
        angle_rad = math.pi + math.radians(deg)
        orb = PongOrb(self.RIGHT_TARGET_X - 18.0, self.target_y, angle_rad)
        self.orbs.append(orb)
        self.particles.burst(self.RIGHT_TARGET_X - 18.0, self.target_y, count=10, color=COLOR_ORANGE, speed=95.0, size=2.5)

    def _update_orbs(self, dt: float):
        """Updates all active Pong orbs, checking paddle deflection, Super Smash, right target, and City impact."""
        paddle_rect = self.get_paddle_rect()
        smash_rect = self.get_smash_rect()

        alive_orbs: list[PongOrb] = []
        for orb in self.orbs:
            orb.update(dt, self.ARENA_TOP, self.ARENA_BOTTOM, self.particles)
            orb_rect = orb.get_rect()

            # 1. Check Paddle / Super Smash Deflection (only on incoming leftward orbs)
            if orb.vx < 0:
                hit_smash = self.is_smashing and orb_rect.colliderect(smash_rect)
                hit_paddle = orb_rect.colliderect(paddle_rect)

                if hit_smash or hit_paddle:
                    # Compute authentic Pong bounce angle from vertical impact offset [-1.0 .. +1.0]
                    offset_norm = (orb.y - self.player_y) / (self.PADDLE_HEIGHT * 0.5)
                    offset_norm = max(-1.0, min(1.0, offset_norm))
                    out_angle = offset_norm * self.MAX_BOUNCE_ANGLE_RAD

                    orb.x = self.PLAYER_X + self.PADDLE_WIDTH * 0.5 + orb.RADIUS + 2.0
                    orb.deflect_right(out_angle, is_smash=hit_smash)
                    self.deflect_count += 1

                    if hit_smash:
                        self.smash_count += 1
                        self.hitstop = self.HITSTOP_SMASH
                        self.shake.trigger(duration=0.18, magnitude=4.5)
                        self.particles.burst(orb.x, orb.y, count=22, color=COLOR_GOLD, speed=175.0, size=3.5)
                        self.particles.burst(orb.x, orb.y, count=12, color=COLOR_WHITE, speed=130.0, size=2.5)
                        self.callouts.append(FloatingCallout(orb.x + 26, orb.y - 18, "★ SUPER SMASH! (2x) ★", COLOR_GOLD, 0.80))
                    else:
                        self.hitstop = self.HITSTOP_NORMAL
                        self.shake.trigger(duration=0.08, magnitude=2.0)
                        self.particles.burst(orb.x, orb.y, count=10, color=COLOR_CYAN, speed=115.0, size=2.5)

            # 2. Check Impact on Right Practice Target / Wall (Step 1)
            if orb.vx > 0 and orb.x + orb.RADIUS >= self.RIGHT_TARGET_X:
                orb.is_destroyed = True
                self.target_flash_timer = 0.16
                self.shake.trigger(duration=0.14 if orb.is_super_smashed else 0.08, magnitude=4.0 if orb.is_super_smashed else 2.0)
                col = COLOR_GOLD if orb.is_super_smashed else COLOR_CYAN
                self.particles.burst(self.RIGHT_TARGET_X - 4, orb.y, count=18 if orb.is_super_smashed else 10, color=col, speed=145.0, size=3.0)
                dmg_lbl = f"-{orb.damage} SMASH!" if orb.is_super_smashed else f"-{orb.damage} DANO"
                self.callouts.append(FloatingCallout(self.RIGHT_TARGET_X - 44, orb.y - 12, dmg_lbl, col, 0.70))
                self.serve_timer = self.SERVE_DELAY
                continue

            # 3. Check Missed Orb Hitting the City Barrier behind the hero!
            if orb.vx < 0 and orb.x - orb.RADIUS <= self.CITY_WALL_X:
                orb.is_destroyed = True
                self._damage_city(orb.y)
                self.serve_timer = self.SERVE_DELAY
                continue

            if not orb.is_destroyed:
                alive_orbs.append(orb)

        self.orbs = alive_orbs

    def _damage_city(self, impact_y: float):
        """Damages the protected village barrier when a deflectable orb slips past the hero."""
        self.city_hp = max(0, self.city_hp - 1)
        self.city_flash_timer = 0.25
        self.shake.trigger(duration=0.26, magnitude=6.0)
        self.particles.burst(self.CITY_WALL_X, impact_y, count=22, color=COLOR_RED, speed=150.0, size=3.5)
        self.particles.burst(self.CITY_WALL_X, impact_y, count=10, color=COLOR_ORANGE, speed=110.0, size=2.5)
        self.callouts.append(FloatingCallout(self.CITY_WALL_X + 42, impact_y - 12, "-1 ESCUDO CIDADE!", COLOR_RED, 0.85))

        if self.city_hp <= 0:
            self.is_dead = True
            self.fail_reason = "A CIDADE FOI DESTRUÍDA PELAS CHAMAS!"

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()

        # 1. Forest Hill Twilight Sky, Stars & Rolling Pine Hills
        self._draw_background(surface, off_x, off_y)

        # 2. Protected City Silhouette & Vertical Barrier on the Left
        self._draw_city_barrier(surface, off_x, off_y)

        # 3. Bankable Top & Bottom Wind Rails
        self._draw_arena_rails(surface, off_x, off_y)

        # 4. Step 1 Practice Target Pillar (Right Side)
        self._draw_practice_target(surface, off_x, off_y)

        # 5. Hero Vertical Defender (Paddle + Smash Arc + Afterimages)
        self._draw_player(surface, off_x, off_y)

        # 6. Pong Orbs & Particles
        for orb in self.orbs:
            orb.draw(surface)
        self.particles.draw(surface, off_x, off_y)

        # 7. Floating Combat Callouts
        for c in self.callouts:
            TextRenderer.draw_text(surface, c.text, int(c.x + off_x), int(c.y + off_y), size=13, color=c.color, align="center")

        # 8. Dual Vitality HUD & Bottom Controls
        self._draw_hud(surface)

        # 9. Game Over Overlay
        if self.is_dead:
            self._draw_game_over(surface)

    def _draw_background(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders atmospheric twilight sky over the Forest Hill Arena."""
        surface.fill(self.COLOR_SKY_TOP)
        pygame.draw.rect(surface, self.COLOR_SKY_HORIZON, (0, 175, INTERNAL_WIDTH, INTERNAL_HEIGHT - 175))

        # Twinkling stars
        for idx, (sx, sy) in enumerate(self.stars):
            col = COLOR_WHITE if (idx + int(self.anim_time * 3)) % 5 == 0 else (120, 145, 170)
            surface.set_at((sx, sy), col)

        # Distant rolling forest hill silhouettes
        far_pts = [
            (0, INTERNAL_HEIGHT),
            (0, 260),
            (180 + off_x, 210 + off_y),
            (370 + off_x, 245 + off_y),
            (540 + off_x, 195 + off_y),
            (INTERNAL_WIDTH, 235),
            (INTERNAL_WIDTH, INTERNAL_HEIGHT),
        ]
        pygame.draw.polygon(surface, self.COLOR_HILL_FAR, far_pts)

        near_pts = [
            (0, INTERNAL_HEIGHT),
            (0, 290),
            (150 + off_x, 268 + off_y),
            (320 + off_x, 288 + off_y),
            (490 + off_x, 262 + off_y),
            (INTERNAL_WIDTH, 285),
            (INTERNAL_WIDTH, INTERNAL_HEIGHT),
        ]
        pygame.draw.polygon(surface, self.COLOR_HILL_NEAR, near_pts)

        # Subtle center Pong divider line on the hill
        center_x = INTERNAL_WIDTH // 2 + off_x
        for dy in range(int(self.ARENA_TOP) + 8, int(self.ARENA_BOTTOM) - 6, 16):
            pygame.draw.line(surface, (42, 62, 68), (center_x, dy), (center_x, dy + 8), 2)

    def _draw_city_barrier(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the village silhouette behind the hero and its glowing protective energy shield."""
        wall_x = int(self.CITY_WALL_X + off_x)
        top_y = int(self.ARENA_TOP + off_y)
        bot_y = int(self.ARENA_BOTTOM + off_y)

        # Village backdrop houses & watchtowers (x = 0..wall_x)
        buildings = [
            (6, 110, 28, 215),
            (32, 155, 24, 170),
            (12, 210, 38, 115),
        ]
        for bx, by, bw, bh in buildings:
            rect = pygame.Rect(bx + off_x, by + off_y, bw, min(bh, bot_y - by))
            pygame.draw.rect(surface, self.COLOR_CITY_TOWER, rect)
            pygame.draw.polygon(surface, self.COLOR_CITY_ROOF, [(rect.left - 3, rect.top), (rect.centerx, rect.top - 16), (rect.right + 3, rect.top)])
            # Warm lit village windows
            for wy in range(rect.top + 14, rect.bottom - 16, 22):
                win_col = COLOR_RED if self.city_flash_timer > 0 else COLOR_GOLD
                pygame.draw.rect(surface, win_col, (rect.left + 6, wy, 5, 8))
                if bw > 26:
                    pygame.draw.rect(surface, win_col, (rect.right - 11, wy, 5, 8))

        # Glowing Magical City Shield Line
        shield_col = COLOR_RED if self.city_flash_timer > 0 else COLOR_CYAN
        glow_w = 10
        glow_surf = pygame.Surface((glow_w, bot_y - top_y), pygame.SRCALPHA)
        glow_alpha = 150 if self.city_flash_timer > 0 else 65
        glow_surf.fill((*shield_col, glow_alpha))
        surface.blit(glow_surf, (wall_x - glow_w // 2, top_y))
        pygame.draw.line(surface, shield_col, (wall_x, top_y), (wall_x, bot_y), 2)

    def _draw_arena_rails(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders upper and lower Pong rebound rails framing the Forest Hill battleground."""
        top_y = int(self.ARENA_TOP + off_y)
        bot_y = int(self.ARENA_BOTTOM + off_y)
        pygame.draw.line(surface, self.COLOR_RAIL, (int(self.CITY_WALL_X), top_y), (INTERNAL_WIDTH - 12, top_y), 3)
        pygame.draw.line(surface, COLOR_WHITE, (int(self.CITY_WALL_X), top_y), (INTERNAL_WIDTH - 12, top_y), 1)
        pygame.draw.line(surface, self.COLOR_RAIL, (int(self.CITY_WALL_X), bot_y), (INTERNAL_WIDTH - 12, bot_y), 3)
        pygame.draw.line(surface, COLOR_WHITE, (int(self.CITY_WALL_X), bot_y), (INTERNAL_WIDTH - 12, bot_y), 1)

    def _draw_practice_target(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the Step 1 moving runic target on the right (replaced by Shadow Dragon in Step 2)."""
        tx = int(self.RIGHT_TARGET_X + off_x)
        ty = int(self.target_y + off_y)
        col = COLOR_WHITE if self.target_flash_timer > 0 else COLOR_PURPLE
        pygame.draw.rect(surface, col, (tx - 6, ty - 34, 14, 68), border_radius=4)
        pygame.draw.rect(surface, COLOR_GOLD, (tx - 6, ty - 34, 14, 68), width=2, border_radius=4)
        pygame.draw.circle(surface, COLOR_ORANGE, (tx - 2, ty), 5)
        TextRenderer.draw_text(surface, "ALVO", tx, ty - 48, size=10, color=COLOR_LIGHT_GRAY, align="center")

    def _draw_player(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the vertical defender paddle, hero sprite, dash trail, and Super Smash arc."""
        # 1. Vertical Dash Afterimages
        for img in self.afterimages:
            alpha = int(145 * (img.timer / img.max_timer))
            ghost = pygame.Surface((self.PADDLE_WIDTH, self.PADDLE_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(ghost, (*COLOR_CYAN, alpha), (0, 0, self.PADDLE_WIDTH, self.PADDLE_HEIGHT), border_radius=4)
            surface.blit(ghost, (int(img.x - self.PADDLE_WIDTH // 2 + off_x), int(img.y - self.PADDLE_HEIGHT // 2 + off_y)))

        px = int(self.PLAYER_X + off_x)
        py = int(self.player_y + off_y)
        paddle = self.get_paddle_rect().move(off_x, off_y)

        # 2. Luminous Sealing Sword Energy Paddle (exact deflection hitbox!)
        guard_col = COLOR_GOLD if self.is_smashing else COLOR_CYAN
        aura = pygame.Surface((paddle.width + 10, paddle.height + 10), pygame.SRCALPHA)
        pygame.draw.rect(aura, (*guard_col, 70), (0, 0, paddle.width + 10, paddle.height + 10), border_radius=6)
        surface.blit(aura, (paddle.left - 5, paddle.top - 5))

        pygame.draw.rect(surface, (24, 46, 72), paddle, border_radius=4)
        pygame.draw.rect(surface, guard_col, paddle, width=2, border_radius=4)
        # Bright blade edge on right side of paddle
        pygame.draw.line(surface, COLOR_WHITE, (paddle.right - 2, paddle.top + 4), (paddle.right - 2, paddle.bottom - 4), 2)

        # 3. Hero Crest inside the defense paddle
        pygame.draw.circle(surface, COLOR_BLUE, (px - 2, py), 6)
        pygame.draw.circle(surface, (235, 205, 175), (px - 2, py - 7), 4)
        pygame.draw.circle(surface, COLOR_WHITE, (px, py - 7), 1)

        # 4. Blazing Golden Super Smash Arc when active
        if self.is_smashing:
            smash_r = self.get_smash_rect().move(off_x, off_y)
            arc_surf = pygame.Surface((smash_r.width, smash_r.height), pygame.SRCALPHA)
            pygame.draw.arc(arc_surf, (*COLOR_ORANGE, 180), (-smash_r.width // 2, 0, int(smash_r.width * 1.45), smash_r.height), -1.3, 1.3, 8)
            pygame.draw.arc(arc_surf, (*COLOR_GOLD, 245), (-smash_r.width // 2 + 2, 2, int(smash_r.width * 1.4), smash_r.height - 4), -1.2, 1.2, 4)
            pygame.draw.arc(arc_surf, (*COLOR_WHITE, 250), (-smash_r.width // 2 + 4, 4, int(smash_r.width * 1.35), smash_r.height - 8), -1.0, 1.0, 2)
            surface.blit(arc_surf, smash_r.topleft)

    def _draw_hud(self, surface: pygame.Surface):
        """Draws Dual Vitality Bars (Hero HP & City Shield), Practice Counters, and Controls Bar."""
        # Top-Left: Dual Vitality Panel (Hero HP + City Integrity Shield)
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(12, 6, 252, 42),
            bg_color=(16, 22, 32),
            border_color=COLOR_CYAN,
            border_width=1,
        )

        # Row 1: Hero HP
        TextRenderer.draw_text(surface, "HERÓI", 20, 11, size=11, color=COLOR_PINK)
        for i in range(self.HERO_MAX_HP):
            sx = 74 + i * 18
            filled = i < self.hero_hp
            col = COLOR_RED if filled else (42, 28, 38)
            pygame.draw.rect(surface, col, (sx, 11, 14, 10), border_radius=2)
            pygame.draw.rect(surface, COLOR_PINK if filled else COLOR_DARK_GRAY, (sx, 11, 14, 10), width=1, border_radius=2)

        # Row 2: City Shield Integrity
        TextRenderer.draw_text(surface, "CIDADE", 20, 28, size=11, color=COLOR_CYAN)
        for i in range(self.CITY_MAX_HP):
            sx = 74 + i * 18
            filled = i < self.city_hp
            col = COLOR_CYAN if filled else (26, 38, 46)
            pygame.draw.rect(surface, col, (sx, 28, 14, 10), border_radius=2)
            pygame.draw.rect(surface, COLOR_WHITE if filled else COLOR_DARK_GRAY, (sx, 28, 14, 10), width=1, border_radius=2)

        # Top-Right: Stage Title & Pong Practice Telemetry
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(INTERNAL_WIDTH - 242, 6, 230, 42),
            bg_color=(16, 22, 32),
            border_color=COLOR_GOLD,
            border_width=1,
        )
        TextRenderer.draw_text(surface, "STAGE 5: COLINA DA FLORESTA", INTERNAL_WIDTH - 127, 11, size=12, color=COLOR_GOLD, align="center")
        stats = f"Rebates: {self.deflect_count}   |   Smashes: {self.smash_count}"
        TextRenderer.draw_text(surface, stats, INTERNAL_WIDTH - 127, 29, size=12, color=COLOR_CYAN, align="center")

        # Bottom Controls Bar
        TextRenderer.draw_panel(
            surface,
            pygame.Rect((INTERNAL_WIDTH - 596) // 2, INTERNAL_HEIGHT - 22, 596, 19),
            bg_color=(14, 20, 28),
            border_color=(50, 75, 90),
            border_width=1,
        )
        hint = "[▲/▼ ou W/S] Mover   [X / ESPAÇO] Super Smash (2x)   [Z / A / SHIFT] Dash Vertical   [R] Reset   [ESC] Menu"
        TextRenderer.draw_text(surface, hint, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 17, size=11, color=COLOR_LIGHT_GRAY, align="center")

    def _draw_game_over(self, surface: pygame.Surface):
        """Renders Game Over overlay if the City falls or Hero is defeated."""
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((14, 12, 22, 185))
        surface.blit(overlay, (0, 0))

        box_w = 430
        box_h = 94
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = (INTERNAL_HEIGHT - box_h) // 2
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(24, 16, 28),
            border_color=COLOR_RED,
            border_width=2,
        )
        TextRenderer.draw_text(surface, self.fail_reason or "DEFESA QUEBRADA!", INTERNAL_WIDTH // 2, box_y + 18, size=17, color=COLOR_RED, align="center")
        TextRenderer.draw_text(surface, "[R] Tentar Novamente   |   [ESC] Voltar ao Santuário", INTERNAL_WIDTH // 2, box_y + 54, size=14, color=COLOR_WHITE, align="center")
