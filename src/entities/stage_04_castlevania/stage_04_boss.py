"""
1v1 Boss AI and Combat FSM for Stage 04 (Citadel of the Forgotten).
Boss: The Crimson Warden (Guardião da Cidadela) — an armored Mega Man X/Zero & Castlevania rival.
Features:
- Dramatic aerial drop-in intro sequence with progressive HP bar fill.
- Three distinct, telegraphed attack patterns:
  1. Dash Cleave: High-speed horizontal dash with crimson afterimages & wide finisher slash.
  2. Shockwave Slam: Tracking leap slam generating low ground shockwaves across the stone floor.
  3. Blade Volley: Telegraphed crescent energy waves (destructible by the hero's sword!).
- Phase 2 Enrage at <= 50% HP: Crimson aura, faster windups, dual shockwaves, and 3-wave volleys.
"""
from dataclasses import dataclass
import random
import pygame
from src.core.constants import (
    COLOR_GOLD,
    COLOR_RED,
    COLOR_ORANGE,
)
from src.shared.fx.effects import ParticleEmitter, ScreenShake


@dataclass
class BossAfterimage:
    """Fading crimson silhouette left behind during the Boss's Dash Cleave."""
    x: float
    y: float
    facing: int
    timer: float
    max_timer: float


class BossHazardWave:
    """Ground shockwave or mid-air crescent energy blade launched by the Crimson Warden."""
    TYPE_SHOCKWAVE = "shockwave"
    TYPE_BLADE = "blade"

    SHOCKWAVE_WIDTH = 22
    SHOCKWAVE_HEIGHT = 18
    SHOCKWAVE_SPEED = 205.0

    BLADE_WIDTH = 16
    BLADE_HEIGHT = 28
    BLADE_SPEED = 195.0

    def __init__(self, x: float, y: float, direction: int, wave_type: str):
        self.x = x
        self.y = y  # Bottom y for shockwave, center y for blade
        self.direction = direction
        self.wave_type = wave_type
        self.speed = self.SHOCKWAVE_SPEED if wave_type == self.TYPE_SHOCKWAVE else self.BLADE_SPEED
        self.is_destroyed = False
        self.anim_time = 0.0

    @property
    def can_be_sliced(self) -> bool:
        """Crescent energy blades can be cut mid-air by the hero's sword; ground shockwaves must be jumped."""
        return self.wave_type == self.TYPE_BLADE

    def get_rect(self) -> pygame.Rect:
        if self.wave_type == self.TYPE_SHOCKWAVE:
            return pygame.Rect(
                int(self.x - self.SHOCKWAVE_WIDTH // 2),
                int(self.y - self.SHOCKWAVE_HEIGHT),
                self.SHOCKWAVE_WIDTH,
                self.SHOCKWAVE_HEIGHT,
            )
        return pygame.Rect(
            int(self.x - self.BLADE_WIDTH // 2),
            int(self.y - self.BLADE_HEIGHT // 2),
            self.BLADE_WIDTH,
            self.BLADE_HEIGHT,
        )

    def update(self, dt: float, min_x: float, max_x: float) -> bool:
        """Advances wave across the arena. Returns False once out of bounds or destroyed."""
        if self.is_destroyed:
            return False
        self.anim_time += dt
        self.x += self.direction * self.speed * dt
        if self.x < min_x - 16 or self.x > max_x + 16:
            self.is_destroyed = True
            return False
        return True


class CitadelWarden:
    """Boss of Stage 4: Armored Crimson Warden duel opponent inside the locked 640x360 arena."""
    WIDTH = 28
    HEIGHT = 46
    MAX_HP = 36
    PHASE_2_THRESHOLD = 18

    # States
    STATE_DORMANT = 0
    STATE_INTRO = 1
    STATE_IDLE = 2
    STATE_WINDUP = 3
    STATE_ACTIVE = 4
    STATE_RECOVERY = 5
    STATE_DEFEATED = 6

    # Attack Patterns
    ATTACK_DASH_CLEAVE = 1
    ATTACK_SHOCKWAVE_SLAM = 2
    ATTACK_BLADE_VOLLEY = 3

    # Movement & Attack Tuning
    INTRO_DURATION = 1.40
    GRAVITY = 900.0
    DASH_SPEED = 325.0
    SLAM_JUMP_VY = -420.0
    DASH_WINDUP = 0.56
    SLAM_WINDUP = 0.42
    VOLLEY_WINDUP = 0.50
    RECOVERY_DURATION = 0.68
    PHASE_2_SPEED_MULT = 0.82  # Faster windups & recovery in Phase 2

    AFTERIMAGE_INTERVAL = 0.035
    AFTERIMAGE_LIFETIME = 0.18
    FLASH_DURATION = 0.12

    # Palette (referenced by renderer)
    COLOR_ARMOR_DARK = (46, 36, 56)
    COLOR_ARMOR_MID = (86, 68, 102)
    COLOR_ARMOR_TRIM = COLOR_GOLD
    COLOR_CAPE_CRIMSON = (168, 28, 48)
    COLOR_BLADE_STEEL = (225, 225, 240)

    def __init__(self, spawn_x: float, floor_y: float, arena_min_x: float, arena_max_x: float):
        self.spawn_x = spawn_x
        self.floor_y = floor_y
        self.arena_min_x = arena_min_x
        self.arena_max_x = arena_max_x

        self.x = spawn_x
        self.y = floor_y - 220.0
        self.vx = 0.0
        self.vy = 0.0
        self.facing = -1

        self.hp = self.MAX_HP
        self.display_hp_ratio = 0.0  # Fills dramatically during intro
        self.state = self.STATE_DORMANT
        self.state_timer = 0.0
        self.current_attack = self.ATTACK_DASH_CLEAVE
        self.last_attack = 0

        # Sub-attack tracking
        self.dash_cleave_swing_timer = 0.0
        self.volley_shots_left = 0
        self.volley_shot_timer = 0.0
        self.active_sword_hitbox: pygame.Rect | None = None

        # Feedback & VFX
        self.flash_timer = 0.0
        self.afterimage_timer = 0.0
        self.afterimages: list[BossAfterimage] = []
        self.waves: list[BossHazardWave] = []
        self.anim_time = 0.0

    @property
    def is_phase_2(self) -> bool:
        return self.hp <= self.PHASE_2_THRESHOLD

    @property
    def is_active_fight(self) -> bool:
        return self.state in (self.STATE_IDLE, self.STATE_WINDUP, self.STATE_ACTIVE, self.STATE_RECOVERY)

    @property
    def is_defeated(self) -> bool:
        return self.state == self.STATE_DEFEATED

    def reset(self):
        """Resets Boss to dormant state awaiting player entry into the chamber."""
        self.x = self.spawn_x
        self.y = self.floor_y - 220.0
        self.vx = 0.0
        self.vy = 0.0
        self.facing = -1
        self.hp = self.MAX_HP
        self.display_hp_ratio = 0.0
        self.state = self.STATE_DORMANT
        self.state_timer = 0.0
        self.last_attack = 0
        self.active_sword_hitbox = None
        self.flash_timer = 0.0
        self.afterimages.clear()
        self.waves.clear()

    def start_intro(self):
        """Triggers the boss's aerial entrance and HP bar fill."""
        self.reset()
        self.state = self.STATE_INTRO
        self.state_timer = self.INTRO_DURATION

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.y - self.HEIGHT),
            self.WIDTH,
            self.HEIGHT,
        )

    def take_damage(self, amount: int) -> bool:
        """Applies sword damage during active combat. Returns True if lethal."""
        if not self.is_active_fight:
            return False

        self.hp = max(0, self.hp - amount)
        self.flash_timer = self.FLASH_DURATION
        self.display_hp_ratio = self.hp / self.MAX_HP

        if self.hp <= 0:
            self.state = self.STATE_DEFEATED
            self.active_sword_hitbox = None
            self.waves.clear()
            self.vx = 0.0
            self.vy = 0.0
            return True
        return False

    def update(self, dt: float, player_x: float, player_y: float, shake: ScreenShake, particles: ParticleEmitter):
        """Advances Boss state machine, physics, attack waves, and afterimages."""
        self.anim_time += dt
        if self.flash_timer > 0:
            self.flash_timer -= dt

        self._update_afterimages(dt)

        # Update active shockwaves & energy blades
        alive_waves: list[BossHazardWave] = []
        for w in self.waves:
            if w.update(dt, self.arena_min_x - 20, self.arena_max_x + 20):
                alive_waves.append(w)
        self.waves = alive_waves

        if self.state in (self.STATE_DORMANT, self.STATE_DEFEATED):
            return

        # Phase 2 crimson ember aura
        if self.is_phase_2 and self.is_active_fight and random.random() < 0.28:
            particles.burst(self.x + random.uniform(-12, 12), self.y - random.uniform(6, 40), count=1, color=COLOR_RED, speed=30.0, size=2.0)

        if self.state == self.STATE_INTRO:
            self._update_intro(dt, shake, particles)
        elif self.state == self.STATE_IDLE:
            self._update_idle(dt, player_x)
        elif self.state == self.STATE_WINDUP:
            self._update_windup(dt, player_x, particles)
        elif self.state == self.STATE_ACTIVE:
            self._update_active(dt, player_x, shake, particles)
        elif self.state == self.STATE_RECOVERY:
            self._update_recovery(dt)

    def _update_intro(self, dt: float, shake: ScreenShake, particles: ParticleEmitter):
        """Drops the boss onto the arena floor and fills the Boss HP gauge."""
        self.state_timer -= dt
        progress = 1.0 - max(0.0, self.state_timer / self.INTRO_DURATION)
        self.display_hp_ratio = min(1.0, progress * 1.15)

        if self.y < self.floor_y:
            self.vy += self.GRAVITY * 1.3 * dt
            self.y += self.vy * dt
            if self.y >= self.floor_y:
                self.y = self.floor_y
                self.vy = 0.0
                shake.trigger(duration=0.22, magnitude=5.0)
                particles.burst(self.x, self.floor_y - 4, count=22, color=COLOR_RED, speed=140.0, size=3.0)
                particles.burst(self.x, self.floor_y - 4, count=12, color=COLOR_GOLD, speed=100.0, size=2.5)

        if self.state_timer <= 0:
            self.display_hp_ratio = 1.0
            self.state = self.STATE_IDLE
            self.state_timer = 0.45

    def _update_idle(self, dt: float, player_x: float):
        """Faces player briefly before selecting the next telegraphed attack pattern."""
        self.active_sword_hitbox = None
        self.facing = 1 if player_x >= self.x else -1
        self.state_timer -= dt
        if self.state_timer <= 0:
            self._choose_next_attack(player_x)

    def _choose_next_attack(self, player_x: float):
        """Picks a varied attack pattern avoiding back-to-back repeats."""
        pool = [self.ATTACK_DASH_CLEAVE, self.ATTACK_SHOCKWAVE_SLAM, self.ATTACK_BLADE_VOLLEY]
        choices = [a for a in pool if a != self.last_attack]
        self.current_attack = random.choice(choices)
        self.last_attack = self.current_attack
        self.facing = 1 if player_x >= self.x else -1

        mult = self.PHASE_2_SPEED_MULT if self.is_phase_2 else 1.0
        self.state = self.STATE_WINDUP
        if self.current_attack == self.ATTACK_DASH_CLEAVE:
            self.state_timer = self.DASH_WINDUP * mult
        elif self.current_attack == self.ATTACK_SHOCKWAVE_SLAM:
            self.state_timer = self.SLAM_WINDUP * mult
        else:
            self.state_timer = self.VOLLEY_WINDUP * mult

    def _update_windup(self, dt: float, player_x: float, particles: ParticleEmitter):
        """Charges telegraph visual cues before launching the active strike."""
        self.facing = 1 if player_x >= self.x else -1
        self.state_timer -= dt

        if int(self.anim_time * 24) % 3 == 0:
            col = COLOR_RED if self.current_attack == self.ATTACK_DASH_CLEAVE else COLOR_GOLD
            particles.burst(self.x + self.facing * 12, self.y - 26, count=1, color=col, speed=45.0, size=2.0)

        if self.state_timer <= 0:
            self.state = self.STATE_ACTIVE
            if self.current_attack == self.ATTACK_DASH_CLEAVE:
                self.vx = self.facing * (self.DASH_SPEED * (1.12 if self.is_phase_2 else 1.0))
                self.state_timer = 0.58
                self.dash_cleave_swing_timer = 0.0
                particles.burst(self.x - self.facing * 10, self.y - 10, count=12, color=COLOR_RED, speed=110.0, size=3.0)
            elif self.current_attack == self.ATTACK_SHOCKWAVE_SLAM:
                # Calculate horizontal velocity to arc smoothly toward the player's current X
                target_x = max(self.arena_min_x + 30, min(self.arena_max_x - 30, player_x))
                air_time = abs(2.0 * self.SLAM_JUMP_VY / self.GRAVITY)
                self.vx = (target_x - self.x) / max(0.35, air_time)
                self.vy = self.SLAM_JUMP_VY
                particles.burst(self.x, self.y - 4, count=14, color=COLOR_GOLD, speed=95.0, size=2.5)
            elif self.current_attack == self.ATTACK_BLADE_VOLLEY:
                self.volley_shots_left = 3 if self.is_phase_2 else 2
                self.volley_shot_timer = 0.0
                self.vx = 0.0

    def _update_active(self, dt: float, player_x: float, shake: ScreenShake, particles: ParticleEmitter):
        """Executes the active phase of the current boss pattern."""
        if self.current_attack == self.ATTACK_DASH_CLEAVE:
            if self.dash_cleave_swing_timer > 0:
                self.dash_cleave_swing_timer -= dt
                self.vx *= max(0.0, 1.0 - 10.0 * dt)
                self.x = max(self.arena_min_x, min(self.arena_max_x, self.x + self.vx * dt))
                # Wide finishing greatsword cleave hitbox
                hb_x = int(self.x) if self.facing > 0 else int(self.x - 52)
                self.active_sword_hitbox = pygame.Rect(hb_x, int(self.y - 40), 52, 36)
                if self.dash_cleave_swing_timer <= 0:
                    self.active_sword_hitbox = None
                    self._enter_recovery()
            else:
                self.state_timer -= dt
                self.x += self.vx * dt
                self._spawn_afterimage(dt)

                hit_edge = (self.x <= self.arena_min_x + 12 and self.vx < 0) or (self.x >= self.arena_max_x - 12 and self.vx > 0)
                if hit_edge or self.state_timer <= 0:
                    self.x = max(self.arena_min_x, min(self.arena_max_x, self.x))
                    self.dash_cleave_swing_timer = 0.16
                    shake.trigger(duration=0.10, magnitude=3.0)
                    particles.burst(self.x + self.facing * 26, self.y - 22, count=12, color=COLOR_RED, speed=130.0, size=3.0)

        elif self.current_attack == self.ATTACK_SHOCKWAVE_SLAM:
            self.vy += self.GRAVITY * dt
            self.x = max(self.arena_min_x, min(self.arena_max_x, self.x + self.vx * dt))
            self.y += self.vy * dt
            self._spawn_afterimage(dt)

            if self.y >= self.floor_y:
                self.y = self.floor_y
                self.vx = 0.0
                self.vy = 0.0
                shake.trigger(duration=0.26, magnitude=6.0)
                particles.burst(self.x, self.floor_y - 4, count=26, color=COLOR_ORANGE, speed=170.0, size=3.5)

                # Spawn low floor shockwaves on both sides
                self.waves.append(BossHazardWave(self.x - 16, self.floor_y, -1, BossHazardWave.TYPE_SHOCKWAVE))
                self.waves.append(BossHazardWave(self.x + 16, self.floor_y, 1, BossHazardWave.TYPE_SHOCKWAVE))
                self._enter_recovery()

        elif self.current_attack == self.ATTACK_BLADE_VOLLEY:
            self.volley_shot_timer -= dt
            if self.volley_shot_timer <= 0 and self.volley_shots_left > 0:
                self.facing = 1 if player_x >= self.x else -1
                # Alternate low and mid-height crescent blades so the hero must jump, dash, or slice!
                is_low = (self.volley_shots_left % 2 == 0)
                wave_y = self.floor_y - (18.0 if is_low else 42.0)
                self.waves.append(BossHazardWave(self.x + self.facing * 22, wave_y, self.facing, BossHazardWave.TYPE_BLADE))
                particles.burst(self.x + self.facing * 22, wave_y, count=10, color=COLOR_GOLD, speed=110.0, size=2.5)
                shake.trigger(duration=0.07, magnitude=2.0)
                self.volley_shots_left -= 1
                self.volley_shot_timer = 0.34 if self.is_phase_2 else 0.42

            if self.volley_shots_left <= 0 and self.volley_shot_timer <= 0.10:
                self._enter_recovery()

    def _enter_recovery(self):
        """Transitions to open vulnerability window where the hero can land a full 3-Hit Combo."""
        self.vx = 0.0
        self.active_sword_hitbox = None
        mult = self.PHASE_2_SPEED_MULT if self.is_phase_2 else 1.0
        self.state = self.STATE_RECOVERY
        self.state_timer = self.RECOVERY_DURATION * mult

    def _update_recovery(self, dt: float):
        self.state_timer -= dt
        if self.state_timer <= 0:
            self.state = self.STATE_IDLE
            self.state_timer = 0.35 if self.is_phase_2 else 0.50

    def _spawn_afterimage(self, dt: float):
        self.afterimage_timer -= dt
        if self.afterimage_timer <= 0:
            self.afterimage_timer = self.AFTERIMAGE_INTERVAL
            self.afterimages.append(BossAfterimage(self.x, self.y, self.facing, self.AFTERIMAGE_LIFETIME, self.AFTERIMAGE_LIFETIME))

    def _update_afterimages(self, dt: float):
        alive: list[BossAfterimage] = []
        for img in self.afterimages:
            img.timer -= dt
            if img.timer > 0:
                alive.append(img)
        self.afterimages = alive
