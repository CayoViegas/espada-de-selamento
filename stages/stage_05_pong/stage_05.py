"""
STAGE 5: Forest Hill Arena (Colina da Floresta).
Genre-Shifter: Action-Pong Boss Battle defending the village behind the hero.
Step 4 (Complete): 5th Cosmic Seal, Victory Screen & Sanctuary Progression:
- Colossal Shadow Dragon looming on the right side (30 HP, 3 Escalating Phases):
  - Its horned HEAD acts as the opposing Pong paddle:
    - Normal reflected orb hitting the Head -> Dragon bats it back in a faster (and curved in P2/P3) Pong Rally!
    - SUPER SMASH orb hitting the Head -> CRITICAL HIT (-3 HP) shattering through its jaw!
  - Any reflected orb getting PAST the Head into the looming Dragon BODY -> GOAL (-1 HP)!
- Two distinct projectile types + Phase 2/3 Escalations:
  - Dragon Fire Orbs (Orange/Gold, or Violet-Gold Spiral when Curved): Deflect back into the Dragon!
  - Corrupted Shadow Bolts (Dark Purple/Red): Must be dodged (touching them hurts the Hero!).
  - Combined Volleys (Phase 2 & 3): Simultaneous Orb + Offset Shadow Bolt(s) with dual-ring mouth telegraph!
- Defeating the Shadow Dragon releases the Fifth Cosmic Seal gliding across the hill for the Hero to catch!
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
from stages.stage_05_pong.boss_shadow_dragon import ShadowDragon, ShadowBolt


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


class Stage05Pong(BaseStage):
    """Stage 5: Forest Hill Arena - Action-Pong Boss Battle vs Shadow Dragon."""
    # Arena Boundaries
    ARENA_TOP = 54.0
    ARENA_BOTTOM = 330.0
    CITY_WALL_X = 68.0
    PLAYER_X = 114.0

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
    HERO_INVULN_TIME = 1.05
    CITY_MAX_HP = 5

    # Hitstop Frames
    HITSTOP_CRIT = 4
    HITSTOP_SMASH = 3
    HITSTOP_NORMAL = 1

    # Fifth Cosmic Seal Reward Constants
    SEAL_GLIDE_SPEED = 148.0
    SEAL_REST_X = PLAYER_X + 14.0
    SEAL_PICKUP_INFLATE_X = 36
    SEAL_PICKUP_INFLATE_Y = 20
    SEAL_ORBIT_COUNT = 5

    # Forest Hill Twilight Palette (escalates subtly across Boss Phases 1 -> 2 -> 3)
    COLOR_SKY_TOP_BY_PHASE = {
        1: (12, 18, 30),
        2: (22, 14, 34),
        3: (32, 12, 24),
    }
    COLOR_SKY_HORIZON_BY_PHASE = {
        1: (24, 38, 46),
        2: (40, 26, 48),
        3: (54, 22, 34),
    }
    COLOR_HILL_FAR = (18, 34, 28)
    COLOR_HILL_NEAR = (26, 48, 34)
    COLOR_CITY_TOWER = (34, 38, 56)
    COLOR_CITY_ROOF = (68, 42, 54)
    COLOR_RAIL = (65, 130, 155)
    PHASE_BANNER_DURATION = 2.40
    PHASE_SUBTITLES = {
        2: "Orbes com Curva & Rajadas Combinadas!",
        3: "Ralis Velozes & Tempestade de Lanças!",
    }

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        # Player Vertical State
        self.player_y = (self.ARENA_TOP + self.ARENA_BOTTOM) * 0.5
        self.player_vy = 0.0
        self.hero_hp = self.HERO_MAX_HP
        self.hero_invuln_timer = 0.0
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

        # Shadow Dragon Boss & Active Projectiles
        self.dragon = ShadowDragon(self.ARENA_TOP, self.ARENA_BOTTOM)
        self.orbs: list[PongOrb] = []
        self.shadow_bolts: list[ShadowBolt] = []

        # Combat Counters & Fifth Cosmic Seal State
        self.deflect_count = 0
        self.smash_count = 0
        self.head_crit_count = 0
        self.body_goal_count = 0
        self.seal_spawned = False
        self.seal_collected = False
        self.seal_x = ShadowDragon.HEAD_X
        self.seal_y = (self.ARENA_TOP + self.ARENA_BOTTOM) * 0.5

        # Visual Juice & Phase Transition Banner
        self.shake = ScreenShake()
        self.particles = ParticleEmitter()
        self.callouts: list[FloatingCallout] = []
        self.phase_banner_timer = 0.0
        self.phase_banner_title = ""
        self.phase_banner_sub = ""
        self.phase_banner_color = COLOR_GOLD
        self.hitstop = 0
        self.anim_time = 0.0
        self.stars = [(random.randint(80, INTERNAL_WIDTH - 60), random.randint(58, 175)) for _ in range(28)]

        self._reset_stage()

    def _reset_stage(self):
        """Resets Stage 5 arena, dual vitality bars, Shadow Dragon, and projectiles."""
        self.player_y = (self.ARENA_TOP + self.ARENA_BOTTOM) * 0.5
        self.player_vy = 0.0
        self.hero_hp = self.HERO_MAX_HP
        self.hero_invuln_timer = 0.0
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

        self.dragon.reset()
        self.orbs.clear()
        self.shadow_bolts.clear()
        self.callouts.clear()
        self.phase_banner_timer = 0.0
        self.phase_banner_title = ""
        self.phase_banner_sub = ""
        self.deflect_count = 0
        self.smash_count = 0
        self.head_crit_count = 0
        self.body_goal_count = 0
        self.seal_spawned = False
        self.seal_collected = False
        self.seal_x = ShadowDragon.HEAD_X
        self.seal_y = (self.ARENA_TOP + self.ARENA_BOTTOM) * 0.5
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
        if self.hero_invuln_timer > 0:
            self.hero_invuln_timer -= dt
        if self.phase_banner_timer > 0:
            self.phase_banner_timer -= dt

        # Update floating callouts
        alive_callouts: list[FloatingCallout] = []
        for c in self.callouts:
            c.timer -= dt
            c.y -= 26.0 * dt
            if c.timer > 0:
                alive_callouts.append(c)
        self.callouts = alive_callouts

        if self.seal_collected:
            if pygame.K_RETURN in self.input_manager.just_pressed_keys:
                self.scene_manager.switch_to("lobby")
            return

        if self.is_dead:
            return

        # 1. Update Vertical Defender Movement, Dash & Super Smash (also active while catching 5th Seal!)
        self._update_player(dt)

        # If Dragon is defeated, let the Fifth Cosmic Seal glide in for the Hero to catch!
        if self.dragon.is_defeated:
            self._update_fifth_seal(dt)
            return

        # 2. Update Shadow Dragon Boss AI & Projectile Spawning (Single, Curved, or Combined Volley!)
        spawns = self.dragon.update(dt, self.player_y, self.orbs, self.particles)
        if spawns:
            kinds = {cmd.kind for cmd in spawns}
            is_combined_volley = ("orb" in kinds and "bolt" in kinds)
            for cmd in spawns:
                if cmd.kind == "orb":
                    self.orbs.append(PongOrb(cmd.x, cmd.y, cmd.angle_rad, speed=cmd.speed, curve_rate=cmd.curve_rate))
                    burst_col = COLOR_PINK if abs(cmd.curve_rate) > 0.01 else COLOR_ORANGE
                    self.particles.burst(cmd.x, cmd.y, count=11, color=burst_col, speed=100.0, size=2.5)
                elif cmd.kind == "bolt":
                    self.shadow_bolts.append(ShadowBolt(cmd.x, cmd.y, cmd.angle_rad, speed=cmd.speed))
                    self.particles.burst(cmd.x, cmd.y, count=9, color=COLOR_PURPLE, speed=95.0, size=2.5)

            if is_combined_volley:
                self.callouts.append(
                    FloatingCallout(self.dragon.HEAD_X - 48, self.dragon.head_y - 26, "RAJADA COMBINADA!", COLOR_ORANGE, 0.80)
                )
            elif any(cmd.kind == "orb" and abs(cmd.curve_rate) > 0.01 for cmd in spawns):
                self.callouts.append(
                    FloatingCallout(self.dragon.HEAD_X - 40, self.dragon.head_y - 24, "ORBE CURVO!", COLOR_PINK, 0.70)
                )

        # 3. Update Deflectable Pong Orbs (Player Paddle, Dragon Head Rally/Crit, Body Goal, City Shield)
        self._update_orbs(dt)

        # 4. Update Hazardous Shadow Bolts (Must be dodged -> damages Hero HP on contact!)
        self._update_shadow_bolts(dt)

        # 5. Trigger Phase Transition Banner & Roar FX if Shadow Dragon just entered Phase 2 or 3
        self._check_phase_announcement()

    def _update_player(self, dt: float):
        """Processes vertical movement, vertical dash, and timed Super Smash."""
        held = self.input_manager.current_keys
        pressed = self.input_manager.just_pressed_keys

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

        if self.dash_cooldown_timer > 0:
            self.dash_cooldown_timer -= dt
        if self.smash_cooldown_timer > 0:
            self.smash_cooldown_timer -= dt

        if dash_pressed and not self.is_dashing and self.dash_cooldown_timer <= 0 and move_y != 0:
            self.is_dashing = True
            self.dash_dir = move_y
            self.dash_timer = self.DASH_DURATION
            self.particles.burst(self.PLAYER_X, self.player_y, count=7, color=COLOR_CYAN, speed=85.0, size=2.5)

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

        half_h = self.PADDLE_HEIGHT * 0.5
        min_y = self.ARENA_TOP + half_h + 2.0
        max_y = self.ARENA_BOTTOM - half_h - 2.0
        if self.player_y < min_y:
            self.player_y = min_y
            self.is_dashing = False
        elif self.player_y > max_y:
            self.player_y = max_y
            self.is_dashing = False

        alive_imgs: list[VerticalAfterimage] = []
        for img in self.afterimages:
            img.timer -= dt
            if img.timer > 0:
                alive_imgs.append(img)
        self.afterimages = alive_imgs

        if smash_pressed and not self.is_smashing and self.smash_cooldown_timer <= 0:
            self.is_smashing = True
            self.smash_timer = self.SMASH_WINDOW
            self.particles.burst(self.PLAYER_X + 14, self.player_y, count=6, color=COLOR_GOLD, speed=90.0, size=2.0)

        if self.is_smashing:
            self.smash_timer -= dt
            if self.smash_timer <= 0:
                self.is_smashing = False
                self.smash_cooldown_timer = self.SMASH_COOLDOWN

    def _update_orbs(self, dt: float):
        """Resolves Pong orb collisions against Hero paddle, Dragon Head paddle, Dragon Body, and City."""
        paddle_rect = self.get_paddle_rect()
        smash_rect = self.get_smash_rect()
        dragon_head_rect = self.dragon.get_head_rect()

        alive_orbs: list[PongOrb] = []
        for orb in self.orbs:
            orb.update(dt, self.ARENA_TOP, self.ARENA_BOTTOM, self.particles)
            orb_rect = orb.get_rect()

            # 1. Hero Paddle / Super Smash Deflection (incoming leftward orbs)
            if orb.vx < 0:
                hit_smash = self.is_smashing and orb_rect.colliderect(smash_rect)
                hit_paddle = orb_rect.colliderect(paddle_rect)

                if hit_smash or hit_paddle:
                    offset_norm = (orb.y - self.player_y) / (self.PADDLE_HEIGHT * 0.5)
                    offset_norm = max(-1.0, min(1.0, offset_norm))
                    out_angle = offset_norm * self.MAX_BOUNCE_ANGLE_RAD

                    orb.x = self.PLAYER_X + self.PADDLE_WIDTH * 0.5 + orb.RADIUS + 2.0
                    orb.deflect_right(out_angle, is_smash=hit_smash)
                    self.deflect_count += 1

                    if hit_smash:
                        self.smash_count += 1
                        self.hitstop = self.HITSTOP_SMASH
                        self.shake.trigger(duration=0.16, magnitude=4.2)
                        self.particles.burst(orb.x, orb.y, count=22, color=COLOR_GOLD, speed=175.0, size=3.5)
                        self.particles.burst(orb.x, orb.y, count=10, color=COLOR_WHITE, speed=130.0, size=2.5)
                        self.callouts.append(FloatingCallout(orb.x + 28, orb.y - 18, "★ SUPER SMASH! ★", COLOR_GOLD, 0.75))
                    else:
                        self.hitstop = self.HITSTOP_NORMAL
                        self.shake.trigger(duration=0.07, magnitude=2.0)
                        self.particles.burst(orb.x, orb.y, count=10, color=COLOR_CYAN, speed=115.0, size=2.5)

            # 2. Dragon Head Paddle Interaction (Rightward reflected orbs)
            if orb.vx > 0 and orb_rect.colliderect(dragon_head_rect):
                if orb.is_super_smashed:
                    # CRITICAL HIT ON DRAGON'S HEAD (-3 HP)!
                    orb.is_destroyed = True
                    self.head_crit_count += 1
                    is_lethal = self.dragon.take_head_critical()
                    self.hitstop = self.HITSTOP_CRIT
                    self.shake.trigger(duration=0.28, magnitude=6.0)
                    self.particles.burst(orb.x, orb.y, count=30, color=COLOR_GOLD, speed=195.0, size=3.5)
                    self.particles.burst(orb.x, orb.y, count=18, color=COLOR_RED, speed=160.0, size=3.0)
                    self.callouts.append(
                        FloatingCallout(
                            self.dragon.HEAD_X - 42,
                            self.dragon.head_y - 24,
                            f"★ CRÍTICO NA CABEÇA! -{ShadowDragon.HEAD_CRIT_DAMAGE} ★",
                            COLOR_GOLD,
                            0.95,
                        )
                    )
                    if is_lethal:
                        self._on_dragon_defeated()
                        return
                    continue
                else:
                    # Normal orb hits Dragon's Head -> Dragon bats it back in a Pong Rally (with spin in P2/P3)!
                    orb.x = self.dragon.HEAD_X - self.dragon.HEAD_WIDTH * 0.5 - orb.RADIUS - 2.0
                    ret_angle, ret_curve = self.dragon.compute_head_deflection(orb.y)
                    orb.deflect_left(ret_angle, curve_rate=ret_curve)
                    self.hitstop = self.HITSTOP_NORMAL
                    self.shake.trigger(duration=0.09, magnitude=2.5)
                    burst_col = COLOR_PINK if abs(ret_curve) > 0.01 else COLOR_PURPLE
                    self.particles.burst(orb.x, orb.y, count=12, color=burst_col, speed=125.0, size=2.5)
                    label = "REBATE CURVO!" if abs(ret_curve) > 0.01 else "REBATE!"
                    self.callouts.append(FloatingCallout(self.dragon.HEAD_X - 38, orb.y - 16, label, burst_col, 0.60))

            # 3. Goal Past Dragon's Head into the Looming Dragon Body (-1 HP)!
            if orb.vx > 0 and orb.x + orb.RADIUS >= self.dragon.BODY_GOAL_X:
                orb.is_destroyed = True
                self.body_goal_count += 1
                is_lethal = self.dragon.take_body_goal()
                self.hitstop = 2
                self.shake.trigger(duration=0.16, magnitude=4.0)
                self.particles.burst(self.dragon.BODY_GOAL_X - 4, orb.y, count=18, color=COLOR_ORANGE, speed=150.0, size=3.0)
                self.particles.burst(self.dragon.BODY_GOAL_X - 4, orb.y, count=10, color=COLOR_PURPLE, speed=120.0, size=2.5)
                self.callouts.append(
                    FloatingCallout(
                        self.dragon.BODY_GOAL_X - 54,
                        orb.y - 14,
                        f"GOL NO CORPO! -{ShadowDragon.BODY_GOAL_DAMAGE}",
                        COLOR_CYAN,
                        0.75,
                    )
                )
                if is_lethal:
                    self._on_dragon_defeated()
                    return
                continue

            # 4. Missed Orb Hitting the City Barrier behind the Hero (-1 City Shield!)
            if orb.vx < 0 and orb.x - orb.RADIUS <= self.CITY_WALL_X:
                orb.is_destroyed = True
                self._damage_city(orb.y)
                continue

            if not orb.is_destroyed:
                alive_orbs.append(orb)

        self.orbs = alive_orbs

    def _update_shadow_bolts(self, dt: float):
        """
        Updates Shadow Bolts:
        - Incoming bolts can be COUNTER-SMASHED rightward during a timed Super Smash (X/SPACE)!
        - Touching an incoming bolt without Smash damages Hero HP (-1).
        - Reflected Smash bolts deal the SAME damage as a Super Smashed Orb:
          Head Critical (-3 HP + stun) or Body Goal (-1 HP)!
        - Dodged bolts dissolve harmlessly on the City Shield.
        """
        hero_rect = self.get_paddle_rect()
        smash_rect = self.get_smash_rect()
        dragon_head_rect = self.dragon.get_head_rect()
        alive_bolts: list[ShadowBolt] = []

        for bolt in self.shadow_bolts:
            bolt.update(dt, self.ARENA_TOP, self.ARENA_BOTTOM, self.particles)
            bolt_rect = bolt.get_rect()

            # 1. Incoming Shadow Bolt vs Hero Super Smash Counter or Contact Damage
            if bolt.vx < 0:
                if self.is_smashing and bolt_rect.colliderect(smash_rect):
                    # High-risk, high-reward Super Smash Counter on Shadow Bolt!
                    offset_norm = (bolt.y - self.player_y) / (self.PADDLE_HEIGHT * 0.5)
                    offset_norm = max(-1.0, min(1.0, offset_norm))
                    out_angle = offset_norm * self.MAX_BOUNCE_ANGLE_RAD

                    bolt.x = self.PLAYER_X + self.PADDLE_WIDTH * 0.5 + bolt.WIDTH * 0.5 + 2.0
                    bolt.deflect_right_smash(out_angle)
                    self.deflect_count += 1
                    self.smash_count += 1
                    self.hitstop = self.HITSTOP_SMASH
                    self.shake.trigger(duration=0.16, magnitude=4.2)
                    self.particles.burst(bolt.x, bolt.y, count=22, color=COLOR_GOLD, speed=175.0, size=3.5)
                    self.particles.burst(bolt.x, bolt.y, count=10, color=COLOR_ORANGE, speed=135.0, size=2.5)
                    self.callouts.append(FloatingCallout(bolt.x + 30, bolt.y - 18, "★ CONTRA-SMASH! ★", COLOR_GOLD, 0.78))
                elif bolt_rect.colliderect(hero_rect):
                    if self.hero_invuln_timer <= 0:
                        bolt.is_destroyed = True
                        self._damage_hero()
                        continue

            # 2. Counter-Smashed Shadow Bolt hitting Dragon's Head -> Critical Hit (-3 HP)!
            if bolt.vx > 0 and bolt_rect.colliderect(dragon_head_rect):
                bolt.is_destroyed = True
                self.head_crit_count += 1
                is_lethal = self.dragon.take_head_critical()
                self.hitstop = self.HITSTOP_CRIT
                self.shake.trigger(duration=0.28, magnitude=6.0)
                self.particles.burst(bolt.x, bolt.y, count=30, color=COLOR_GOLD, speed=195.0, size=3.5)
                self.particles.burst(bolt.x, bolt.y, count=18, color=COLOR_RED, speed=160.0, size=3.0)
                self.callouts.append(
                    FloatingCallout(
                        self.dragon.HEAD_X - 42,
                        self.dragon.head_y - 24,
                        f"★ CRÍTICO NA CABEÇA! -{ShadowDragon.HEAD_CRIT_DAMAGE} ★",
                        COLOR_GOLD,
                        0.95,
                    )
                )
                if is_lethal:
                    self._on_dragon_defeated()
                    return
                continue

            # 3. Counter-Smashed Shadow Bolt slipping past Dragon's Head into Body -> Goal (-1 HP)!
            if bolt.vx > 0 and bolt.x + bolt.WIDTH * 0.5 >= self.dragon.BODY_GOAL_X:
                bolt.is_destroyed = True
                self.body_goal_count += 1
                is_lethal = self.dragon.take_body_goal()
                self.hitstop = 2
                self.shake.trigger(duration=0.16, magnitude=4.0)
                self.particles.burst(self.dragon.BODY_GOAL_X - 4, bolt.y, count=18, color=COLOR_ORANGE, speed=150.0, size=3.0)
                self.particles.burst(self.dragon.BODY_GOAL_X - 4, bolt.y, count=10, color=COLOR_GOLD, speed=120.0, size=2.5)
                self.callouts.append(
                    FloatingCallout(
                        self.dragon.BODY_GOAL_X - 54,
                        bolt.y - 14,
                        f"GOL NO CORPO! -{ShadowDragon.BODY_GOAL_DAMAGE}",
                        COLOR_CYAN,
                        0.75,
                    )
                )
                if is_lethal:
                    self._on_dragon_defeated()
                    return
                continue

            # 4. Dodged incoming bolt -> Dissipates harmlessly on City's light barrier!
            if bolt.vx < 0 and bolt.x <= self.CITY_WALL_X:
                bolt.is_destroyed = True
                self.particles.burst(self.CITY_WALL_X + 4, bolt.y, count=8, color=COLOR_PURPLE, speed=75.0, size=2.0)
                continue

            if not bolt.is_destroyed:
                alive_bolts.append(bolt)

        self.shadow_bolts = alive_bolts

    def _damage_hero(self):
        """Damages the Hero when struck by a corrupted Shadow Bolt."""
        self.hero_hp = max(0, self.hero_hp - 1)
        self.hero_invuln_timer = self.HERO_INVULN_TIME
        self.shake.trigger(duration=0.24, magnitude=5.5)
        self.particles.burst(self.PLAYER_X, self.player_y, count=18, color=COLOR_RED, speed=140.0, size=3.0)
        self.particles.burst(self.PLAYER_X, self.player_y, count=10, color=COLOR_PURPLE, speed=110.0, size=2.5)
        self.callouts.append(FloatingCallout(self.PLAYER_X + 26, self.player_y - 18, "-1 VIDA HERÓI!", COLOR_RED, 0.80))

        if self.hero_hp <= 0:
            self.is_dead = True
            self.fail_reason = "O HERÓI SUCUMBIU ÀS LANÇAS SOMBRIAS!"

    def _damage_city(self, impact_y: float):
        """Damages the protected village barrier when a deflectable orb slips past the hero."""
        self.city_hp = max(0, self.city_hp - 1)
        self.city_flash_timer = 0.25
        self.shake.trigger(duration=0.26, magnitude=6.0)
        self.particles.burst(self.CITY_WALL_X, impact_y, count=22, color=COLOR_RED, speed=150.0, size=3.5)
        self.particles.burst(self.CITY_WALL_X, impact_y, count=10, color=COLOR_ORANGE, speed=110.0, size=2.5)
        self.callouts.append(FloatingCallout(self.CITY_WALL_X + 44, impact_y - 12, "-1 ESCUDO CIDADE!", COLOR_RED, 0.85))

        if self.city_hp <= 0:
            self.is_dead = True
            self.fail_reason = "A CIDADE FOI DESTRUÍDA PELAS CHAMAS!"

    def _check_phase_announcement(self):
        """Triggers dramatic phase transition roar FX and banner when Dragon enters Phase 2 or 3."""
        new_phase = self.dragon.consume_phase_announcement()
        if new_phase is None:
            return
        self.phase_banner_timer = self.PHASE_BANNER_DURATION
        self.phase_banner_title = ShadowDragon.PHASE_TITLES.get(new_phase, f"FASE {new_phase}!")
        self.phase_banner_sub = self.PHASE_SUBTITLES.get(new_phase, "")
        self.phase_banner_color = COLOR_RED if new_phase == 3 else COLOR_ORANGE

        # Clear stray shadow bolts so the roar breather feels crisp and fair
        self.shadow_bolts.clear()
        self.shake.trigger(duration=0.38, magnitude=6.5)
        self.particles.burst(self.dragon.HEAD_X, self.dragon.head_y, count=30, color=self.phase_banner_color, speed=200.0, size=3.5)
        self.particles.burst(self.dragon.HEAD_X, self.dragon.head_y, count=18, color=COLOR_PURPLE, speed=165.0, size=3.0)

    def _on_dragon_defeated(self):
        """Triggers dramatic Shadow Dragon defeat burst and releases the Fifth Cosmic Seal."""
        self.orbs.clear()
        self.shadow_bolts.clear()
        self.phase_banner_timer = 0.0
        self.seal_spawned = True
        self.seal_collected = False
        self.seal_x = self.dragon.HEAD_X
        self.seal_y = self.dragon.head_y

        self.shake.trigger(duration=0.45, magnitude=7.5)
        self.particles.burst(self.dragon.HEAD_X, self.dragon.head_y, count=42, color=COLOR_PURPLE, speed=220.0, size=4.0)
        self.particles.burst(self.dragon.HEAD_X, self.dragon.head_y, count=30, color=COLOR_GOLD, speed=180.0, size=3.5)
        self.particles.burst(self.dragon.BODY_GOAL_X - 10, (self.ARENA_TOP + self.ARENA_BOTTOM) * 0.5, count=28, color=COLOR_RED, speed=195.0, size=3.5)
        self.callouts.append(
            FloatingCallout(INTERNAL_WIDTH // 2, self.ARENA_TOP + 34, "★ DRAGÃO DERROTADO! PEGUE O 5º SELO! ★", COLOR_GOLD, 2.2)
        )

    def _update_fifth_seal(self, dt: float):
        """Glides the Fifth Cosmic Seal leftward toward the Hero's lane until caught."""
        if not self.seal_spawned or self.seal_collected:
            return

        # Glide smoothly leftward until resting just in front of the Hero's lane
        center_y = (self.ARENA_TOP + self.ARENA_BOTTOM) * 0.5
        if self.seal_x > self.SEAL_REST_X:
            self.seal_x = max(self.SEAL_REST_X, self.seal_x - self.SEAL_GLIDE_SPEED * dt)
            # Gently steer toward mid-arena height so it never hovers awkwardly in a corner
            self.seal_y += (center_y - self.seal_y) * min(1.0, 2.2 * dt)

        # Ambient cosmic shimmer motes
        if random.random() < 0.35:
            col = random.choice([COLOR_GOLD, COLOR_CYAN, COLOR_GREEN])
            self.particles.burst(
                self.seal_x + random.uniform(-10, 10),
                self.seal_y + random.uniform(-10, 10),
                count=1,
                color=col,
                speed=34.0,
                size=2.0,
            )

        # Check catch by Hero's vertical defender paddle
        pickup_rect = self.get_paddle_rect().inflate(self.SEAL_PICKUP_INFLATE_X, self.SEAL_PICKUP_INFLATE_Y)
        if pickup_rect.collidepoint(int(self.seal_x), int(self.seal_y)):
            self.seal_collected = True
            self.game_state.seals_collected = max(self.game_state.seals_collected, 5)
            self.game_state.flags["stage_05_cleared"] = True
            self.game_state.unlocked_stages.add("stage_06")
            self.shake.trigger(duration=0.38, magnitude=5.5)
            self.particles.burst(self.seal_x, self.seal_y, count=36, color=COLOR_GOLD, speed=180.0, size=4.0)
            self.particles.burst(self.seal_x, self.seal_y, count=24, color=COLOR_CYAN, speed=150.0, size=3.5)
            self.particles.burst(self.seal_x, self.seal_y, count=18, color=COLOR_GREEN, speed=130.0, size=3.0)

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()

        # 1. Forest Hill Twilight Sky, Stars & Rolling Pine Hills
        self._draw_background(surface, off_x, off_y)

        # 2. Protected City Silhouette & Vertical Barrier on the Left
        self._draw_city_barrier(surface, off_x, off_y)

        # 3. Bankable Top & Bottom Wind Rails
        self._draw_arena_rails(surface, off_x, off_y)

        # 4. Colossal Shadow Dragon (Body Goal Zone, Wings, Neck & Head Paddle!)
        self.dragon.draw(surface, off_x, off_y)

        # 5. Hero Vertical Defender (blinks during invulnerability)
        if self.hero_invuln_timer <= 0 or int(pygame.time.get_ticks() / 65) % 2 == 0:
            self._draw_player(surface, off_x, off_y)

        # 6. Deflectable Orbs, Corrupted Shadow Bolts, Fifth Cosmic Seal & Particles
        for orb in self.orbs:
            orb.draw(surface)
        for bolt in self.shadow_bolts:
            bolt.draw(surface)
        if self.seal_spawned and not self.seal_collected:
            self._draw_fifth_seal(surface, off_x, off_y)
        self.particles.draw(surface, off_x, off_y)

        # 7. Floating Combat Callouts
        for c in self.callouts:
            TextRenderer.draw_text(surface, c.text, int(c.x + off_x), int(c.y + off_y), size=13, color=c.color, align="center")

        # 8. Dual Vitality HUD, Boss HP Bar, Phase Banner & Controls Bar
        self._draw_hud(surface)
        if self.phase_banner_timer > 0 and not self.dragon.is_defeated and not self.is_dead:
            self._draw_phase_banner(surface)

        # 9. Victory Screen (upon collecting 5th Cosmic Seal) / Game Over Overlay
        if self.seal_collected:
            self._draw_victory_screen(surface)
        elif self.is_dead:
            self._draw_game_over(surface)

    def _draw_background(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders atmospheric twilight sky over the Forest Hill Arena, intensifying by boss phase."""
        sky_top = self.COLOR_SKY_TOP_BY_PHASE.get(self.dragon.phase, self.COLOR_SKY_TOP_BY_PHASE[1])
        sky_horizon = self.COLOR_SKY_HORIZON_BY_PHASE.get(self.dragon.phase, self.COLOR_SKY_HORIZON_BY_PHASE[1])
        surface.fill(sky_top)
        pygame.draw.rect(surface, sky_horizon, (0, 175, INTERNAL_WIDTH, INTERNAL_HEIGHT - 175))

        for idx, (sx, sy) in enumerate(self.stars):
            col = COLOR_WHITE if (idx + int(self.anim_time * 3)) % 5 == 0 else (120, 145, 170)
            surface.set_at((sx, sy), col)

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

        # Subtle center Pong divider line
        center_x = INTERNAL_WIDTH // 2 + off_x
        for dy in range(int(self.ARENA_TOP) + 8, int(self.ARENA_BOTTOM) - 6, 16):
            pygame.draw.line(surface, (42, 62, 68), (center_x, dy), (center_x, dy + 8), 2)

    def _draw_city_barrier(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the village silhouette behind the hero and its glowing protective energy shield."""
        wall_x = int(self.CITY_WALL_X + off_x)
        top_y = int(self.ARENA_TOP + off_y)
        bot_y = int(self.ARENA_BOTTOM + off_y)

        buildings = [
            (6, 110, 28, 215),
            (32, 155, 24, 170),
            (12, 210, 38, 115),
        ]
        for bx, by, bw, bh in buildings:
            rect = pygame.Rect(bx + off_x, by + off_y, bw, min(bh, bot_y - by))
            pygame.draw.rect(surface, self.COLOR_CITY_TOWER, rect)
            pygame.draw.polygon(surface, self.COLOR_CITY_ROOF, [(rect.left - 3, rect.top), (rect.centerx, rect.top - 16), (rect.right + 3, rect.top)])
            for wy in range(rect.top + 14, rect.bottom - 16, 22):
                win_col = COLOR_RED if self.city_flash_timer > 0 else COLOR_GOLD
                pygame.draw.rect(surface, win_col, (rect.left + 6, wy, 5, 8))
                if bw > 26:
                    pygame.draw.rect(surface, win_col, (rect.right - 11, wy, 5, 8))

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
        pygame.draw.line(surface, self.COLOR_RAIL, (int(self.CITY_WALL_X), top_y), (int(self.dragon.BODY_GOAL_X), top_y), 3)
        pygame.draw.line(surface, COLOR_WHITE, (int(self.CITY_WALL_X), top_y), (int(self.dragon.BODY_GOAL_X), top_y), 1)
        pygame.draw.line(surface, self.COLOR_RAIL, (int(self.CITY_WALL_X), bot_y), (int(self.dragon.BODY_GOAL_X), bot_y), 3)
        pygame.draw.line(surface, COLOR_WHITE, (int(self.CITY_WALL_X), bot_y), (int(self.dragon.BODY_GOAL_X), bot_y), 1)

    def _draw_player(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the vertical defender paddle, hero sprite, dash trail, and Super Smash arc."""
        for img in self.afterimages:
            alpha = int(145 * (img.timer / img.max_timer))
            ghost = pygame.Surface((self.PADDLE_WIDTH, self.PADDLE_HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(ghost, (*COLOR_CYAN, alpha), (0, 0, self.PADDLE_WIDTH, self.PADDLE_HEIGHT), border_radius=4)
            surface.blit(ghost, (int(img.x - self.PADDLE_WIDTH // 2 + off_x), int(img.y - self.PADDLE_HEIGHT // 2 + off_y)))

        px = int(self.PLAYER_X + off_x)
        py = int(self.player_y + off_y)
        paddle = self.get_paddle_rect().move(off_x, off_y)

        guard_col = COLOR_GOLD if self.is_smashing else COLOR_CYAN
        aura = pygame.Surface((paddle.width + 10, paddle.height + 10), pygame.SRCALPHA)
        pygame.draw.rect(aura, (*guard_col, 70), (0, 0, paddle.width + 10, paddle.height + 10), border_radius=6)
        surface.blit(aura, (paddle.left - 5, paddle.top - 5))

        pygame.draw.rect(surface, (24, 46, 72), paddle, border_radius=4)
        pygame.draw.rect(surface, guard_col, paddle, width=2, border_radius=4)
        pygame.draw.line(surface, COLOR_WHITE, (paddle.right - 2, paddle.top + 4), (paddle.right - 2, paddle.bottom - 4), 2)

        pygame.draw.circle(surface, COLOR_BLUE, (px - 2, py), 6)
        pygame.draw.circle(surface, (235, 205, 175), (px - 2, py - 7), 4)
        pygame.draw.circle(surface, COLOR_WHITE, (px, py - 7), 1)

        if self.is_smashing:
            smash_r = self.get_smash_rect().move(off_x, off_y)
            arc_surf = pygame.Surface((smash_r.width, smash_r.height), pygame.SRCALPHA)
            pygame.draw.arc(arc_surf, (*COLOR_ORANGE, 180), (-smash_r.width // 2, 0, int(smash_r.width * 1.45), smash_r.height), -1.3, 1.3, 8)
            pygame.draw.arc(arc_surf, (*COLOR_GOLD, 245), (-smash_r.width // 2 + 2, 2, int(smash_r.width * 1.4), smash_r.height - 4), -1.2, 1.2, 4)
            pygame.draw.arc(arc_surf, (*COLOR_WHITE, 250), (-smash_r.width // 2 + 4, 4, int(smash_r.width * 1.35), smash_r.height - 8), -1.0, 1.0, 2)
            surface.blit(arc_surf, smash_r.topleft)

    def _draw_hud(self, surface: pygame.Surface):
        """Draws Dual Vitality Bars (Hero HP & City Shield), Shadow Dragon HP Bar, and Controls."""
        # Top-Left: Dual Vitality Panel
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(12, 6, 210, 40),
            bg_color=(16, 22, 32),
            border_color=COLOR_CYAN,
            border_width=1,
        )
        TextRenderer.draw_text(surface, "HERÓI", 18, 10, size=11, color=COLOR_PINK)
        for i in range(self.HERO_MAX_HP):
            sx = 72 + i * 18
            filled = i < self.hero_hp
            col = COLOR_RED if filled else (42, 28, 38)
            pygame.draw.rect(surface, col, (sx, 10, 14, 10), border_radius=2)
            pygame.draw.rect(surface, COLOR_PINK if filled else COLOR_DARK_GRAY, (sx, 10, 14, 10), width=1, border_radius=2)

        TextRenderer.draw_text(surface, "CIDADE", 18, 26, size=11, color=COLOR_CYAN)
        for i in range(self.CITY_MAX_HP):
            sx = 72 + i * 18
            filled = i < self.city_hp
            col = COLOR_CYAN if filled else (26, 38, 46)
            pygame.draw.rect(surface, col, (sx, 26, 14, 10), border_radius=2)
            pygame.draw.rect(surface, COLOR_WHITE if filled else COLOR_DARK_GRAY, (sx, 26, 14, 10), width=1, border_radius=2)

        # Top-Center Compact Legend (Orange = Rebater | Purple = Desviar ou Smash!)
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(228, 6, 150, 40),
            bg_color=(16, 20, 30),
            border_color=(52, 68, 86),
            border_width=1,
        )
        pygame.draw.circle(surface, COLOR_ORANGE, (240, 16), 4)
        TextRenderer.draw_text(surface, "Orbe: REBATER", 249, 11, size=10, color=COLOR_GOLD)
        pygame.draw.circle(surface, COLOR_PURPLE, (240, 32), 4)
        TextRenderer.draw_text(surface, "Lança: DESVIAR/SMASH", 249, 27, size=10, color=COLOR_PINK)

        # Top-Right: Shadow Dragon Boss HP Bar
        self.dragon.draw_boss_hud(surface)

        # Bottom Controls Bar
        TextRenderer.draw_panel(
            surface,
            pygame.Rect((INTERNAL_WIDTH - 600) // 2, INTERNAL_HEIGHT - 22, 600, 19),
            bg_color=(14, 20, 28),
            border_color=(50, 75, 90),
            border_width=1,
        )
        hint = "[▲/▼] Mover  [X/ESPAÇO] Super Smash (Crítico na Cabeça!)  [Z/SHIFT] Dash  [R] Reset  [ESC] Menu"
        TextRenderer.draw_text(surface, hint, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 17, size=11, color=COLOR_LIGHT_GRAY, align="center")

    def _draw_phase_banner(self, surface: pygame.Surface):
        """Renders the centered Phase II / Phase III escalation announcement banner."""
        box_w = 340
        box_h = 46
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = 68
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(20, 12, 26),
            border_color=self.phase_banner_color,
            border_width=2,
        )
        TextRenderer.draw_text(
            surface,
            f"★ {self.phase_banner_title} ★",
            INTERNAL_WIDTH // 2,
            box_y + 8,
            size=14,
            color=self.phase_banner_color,
            align="center",
        )
        if self.phase_banner_sub:
            TextRenderer.draw_text(
                surface,
                self.phase_banner_sub,
                INTERNAL_WIDTH // 2,
                box_y + 27,
                size=11,
                color=COLOR_GOLD,
                align="center",
            )

    def _draw_fifth_seal(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the radiant Fifth Cosmic Seal gliding across the Forest Hill to the Hero."""
        bob = math.sin(self.anim_time * 4.5) * 5.0
        sx = int(self.seal_x + off_x)
        sy = int(self.seal_y + bob + off_y)

        # Pulsing golden-emerald cosmic halo
        halo = pygame.Surface((60, 60), pygame.SRCALPHA)
        alpha = int(115 + math.sin(self.anim_time * 5.5) * 40)
        pygame.draw.circle(halo, (120, 240, 210, alpha // 2), (30, 30), 26)
        pygame.draw.circle(halo, (255, 220, 90, alpha), (30, 30), 17)
        surface.blit(halo, (sx - 30, sy - 30))

        # 5 Orbiting cosmic light motes (signifying the Fifth Seal!)
        for i in range(self.SEAL_ORBIT_COUNT):
            ang = self.anim_time * 3.2 + i * (2.0 * math.pi / self.SEAL_ORBIT_COUNT)
            mx = sx + int(math.cos(ang) * 20)
            my = sy + int(math.sin(ang) * 11)
            pygame.draw.circle(surface, COLOR_GOLD if i % 2 == 0 else COLOR_CYAN, (mx, my), 2)

        # Fifth Cosmic Seal Emblem (Golden Ring + Emerald/Cyan Star Core)
        pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), 13, width=2)
        pygame.draw.circle(surface, COLOR_GREEN, (sx, sy), 9)
        star = [
            (sx, sy - 7),
            (sx + 5, sy - 2),
            (sx + 7, sy + 2),
            (sx, sy + 7),
            (sx - 7, sy + 2),
            (sx - 5, sy - 2),
        ]
        pygame.draw.polygon(surface, COLOR_CYAN, star)
        pygame.draw.circle(surface, COLOR_WHITE, (sx, sy), 3)

        prompt_x = max(145, min(INTERNAL_WIDTH - 145, sx))
        TextRenderer.draw_text(
            surface,
            "★ QUINTO SELO CÓSMICO (PEGUE!) ★",
            prompt_x,
            sy - 30,
            size=12,
            color=COLOR_GOLD,
            align="center",
        )

    def _draw_victory_screen(self, surface: pygame.Surface):
        """Renders celebratory Victory Screen upon catching the Fifth Cosmic Seal."""
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 16, 26, 185))
        surface.blit(overlay, (0, 0))

        box_w = 480
        box_h = 136
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = (INTERNAL_HEIGHT - box_h) // 2
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(16, 24, 38),
            border_color=COLOR_GOLD,
            border_width=2,
        )
        TextRenderer.draw_text(
            surface,
            "★ QUINTO SELO CÓSMICO RESGATADO! ★",
            INTERNAL_WIDTH // 2,
            box_y + 16,
            size=19,
            color=COLOR_GOLD,
            align="center",
        )
        TextRenderer.draw_text(
            surface,
            "O Dragão das Sombras foi selado e a cidade está a salvo!",
            INTERNAL_WIDTH // 2,
            box_y + 44,
            size=13,
            color=COLOR_WHITE,
            align="center",
        )
        stats = (
            f"Críticos na Cabeça: {self.head_crit_count}   |   Gols no Corpo: {self.body_goal_count}"
            f"   |   Cidade: {self.city_hp}/{self.CITY_MAX_HP}   |   Herói: {self.hero_hp}/{self.HERO_MAX_HP}"
        )
        TextRenderer.draw_text(surface, stats, INTERNAL_WIDTH // 2, box_y + 72, size=11, color=COLOR_CYAN, align="center")
        TextRenderer.draw_text(
            surface,
            "[ENTER / ESC] Voltar ao Santuário   |   [R] Revanche",
            INTERNAL_WIDTH // 2,
            box_y + 102,
            size=14,
            color=COLOR_GOLD,
            align="center",
        )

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
