"""
STAGE 5: Forest Hill Arena (Colina da Floresta).
Genre-Shifter: Action-Pong Boss Battle defending the village behind the hero.
Orchestrates player vertical controls/dash/smash, Shadow Dragon boss updates,
rally combat system, world rendering, and HUD overlays.
"""
import math
import random
import pygame
from src.core.base_stage import BaseStage
from src.core.constants import (
    COLOR_CYAN,
    COLOR_GOLD,
    INTERNAL_WIDTH,
)
from src.entities.stage_05_pong.stage_05_boss import ShadowDragon
from src.entities.stage_05_pong.stage_05_projectiles import (
    FloatingCallout,
    PongOrb,
    ShadowBolt,
    VerticalAfterimage,
)
from src.scenes.stage_05_pong.stage_05_hud import draw_stage_ui
from src.scenes.stage_05_pong.stage_05_renderer import draw_stage_world
from src.shared.fx.effects import ParticleEmitter, ScreenShake
from src.systems.stage_05_pong.stage_05_rally_system import (
    check_phase_announcement,
    spawn_dragon_projectiles,
    update_fifth_seal,
    update_orbs,
    update_shadow_bolts,
)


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

    # Phase Escalation Banner Metadata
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
            update_fifth_seal(self, dt)
            return

        # 2. Update Shadow Dragon Boss AI & Projectile Spawning (Single, Curved, or Combined Volley!)
        spawns = self.dragon.update(dt, self.player_y, self.orbs, self.particles)
        if spawns:
            spawn_dragon_projectiles(self, spawns)

        # 3. Update Deflectable Pong Orbs (Player Paddle, Dragon Head Rally/Crit, Body Goal, City Shield)
        update_orbs(self, dt)

        # 4. Update Hazardous Shadow Bolts (Must be dodged or Counter-Smashed -> damages Hero HP on contact!)
        update_shadow_bolts(self, dt)

        # 5. Trigger Phase Transition Banner & Roar FX if Shadow Dragon just entered Phase 2 or 3
        check_phase_announcement(self)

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

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()
        draw_stage_world(surface, self, off_x, off_y)
        draw_stage_ui(surface, self)
