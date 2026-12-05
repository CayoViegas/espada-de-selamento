"""
Mega Man X / Zero inspired Platformer Controller & 3-Hit Sword Combo System for Stage 4.
Controls (conflict-free):
- Arrow Keys (LEFT/RIGHT/DOWN): Run, Wall-Slide, Drop through one-way platforms
- Z: Variable-height Jump, Coyote Time, Jump Buffer, Wall-Jump, Dash-Jump
- X: 3-Hit Ground Sword Combo (Cut 1 -> Cut 2 -> Cut 3 Finisher) & Air Slash
- A: High-speed Ground Dash (with afterimages & Dash-Jump momentum)
"""
from dataclasses import dataclass
import math
import pygame
from core.constants import (
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_CYAN,
    COLOR_BLUE,
    COLOR_BLACK,
    COLOR_ORANGE,
)
from shared.fx.effects import ParticleEmitter


@dataclass
class Afterimage:
    """Fading silhouette trail spawned during Dash and Dash-Jump."""
    x: float
    y: float
    facing: int
    timer: float
    max_timer: float


class CitadelPlayer:
    """Playable hero with Mega Man X/Zero mobility and a 3-hit chained sword combo."""
    # Body Dimensions (rect centered horizontally on x, feet resting on y)
    WIDTH = 16
    HEIGHT = 26

    # Horizontal & Vertical Movement Constants
    RUN_SPEED = 155.0
    GRAVITY = 920.0
    MAX_FALL_SPEED = 420.0
    JUMP_VELOCITY = -345.0
    DOUBLE_JUMP_VELOCITY = -325.0
    JUMP_CUT_MULTIPLIER = 0.48

    # Forgiving Platformer Timers
    COYOTE_TIME = 0.09
    JUMP_BUFFER_TIME = 0.10
    DROP_THROUGH_DURATION = 0.18

    # Dash & Dash-Jump Constants
    DASH_SPEED = 310.0
    DASH_DURATION = 0.24
    DASH_COOLDOWN = 0.12
    AFTERIMAGE_INTERVAL = 0.032
    AFTERIMAGE_LIFETIME = 0.16

    # Wall-Slide & Wall-Jump Constants
    WALL_SLIDE_SPEED = 75.0
    WALL_JUMP_VX = 210.0
    WALL_JUMP_VY = -335.0
    WALL_JUMP_LOCK_TIME = 0.11

    # 3-Hit Sword Combo Constants
    COMBO_NONE = 0
    COMBO_CUT_1 = 1
    COMBO_CUT_2 = 2
    COMBO_CUT_3 = 3
    COMBO_AIR_SLASH = 4

    CUT_1_DURATION = 0.15
    CUT_2_DURATION = 0.16
    CUT_3_DURATION = 0.24
    AIR_SLASH_DURATION = 0.22

    COMBO_WINDOW_DURATION = 0.28
    COMBO_FINISHER_RECOVERY = 0.14
    AIR_SLASH_COOLDOWN = 0.10

    CUT_1_DAMAGE = 1
    CUT_2_DAMAGE = 1
    CUT_3_DAMAGE = 2
    AIR_SLASH_DAMAGE = 1

    CUT_1_SIZE = (34, 22)
    CUT_2_SIZE = (38, 28)
    CUT_3_SIZE = (48, 34)
    AIR_SLASH_RADIUS = 22          # Circular spin hitbox (44x44) centered around the 16x26 hero
    AIR_SLASH_SPIN_ROTATIONS = 2.0

    # Palette
    COLOR_TUNIC = COLOR_BLUE
    COLOR_CAPE = (180, 42, 58)
    COLOR_CAPE_DARK = (120, 26, 40)
    COLOR_SKIN = (235, 205, 175)
    COLOR_AFTERIMAGE = (60, 190, 235)
    COLOR_CUT_2 = (140, 240, 255)

    def __init__(self, spawn_x: float, spawn_y: float):
        self.spawn_x = spawn_x
        self.spawn_y = spawn_y

        # Position (x = horizontal center, y = bottom feet)
        self.x = spawn_x
        self.y = spawn_y
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1  # 1 = right, -1 = left

        # Ground, Double Jump Upgrade & Wall State
        self.is_grounded = False
        self.coyote_timer = 0.0
        self.jump_buffer_timer = 0.0
        self.drop_through_timer = 0.0
        self.has_double_jump = False
        self.air_jumps_remaining = 0

        self.is_wall_sliding = False
        self.wall_dir = 0  # -1 = left wall, +1 = right wall
        self.wall_jump_lock_timer = 0.0

        # Dash & Dash-Jump State
        self.is_dashing = False
        self.dash_timer = 0.0
        self.dash_cooldown_timer = 0.0
        self.is_dash_jumping = False
        self.afterimage_timer = 0.0
        self.afterimages: list[Afterimage] = []

        # 3-Hit Sword Combo State
        self.combo_step = self.COMBO_NONE
        self.attack_timer = 0.0
        self.attack_duration = 0.0
        self.combo_window_timer = 0.0
        self.attack_recovery_timer = 0.0
        self.attack_queued = False
        self.last_ground_cut = self.COMBO_NONE
        self.sword_hitbox: pygame.Rect | None = None
        self.hit_targets_this_swing: set[int] = set()

        # Animation & Telemetry
        self.anim_time = 0.0

    def reset(self, x: float | None = None, y: float | None = None, keep_upgrades: bool = True):
        """Resets player physics, mobility, and combo state (preserving Double Jump on checkpoint respawn)."""
        self.x = self.spawn_x if x is None else x
        self.y = self.spawn_y if y is None else y
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1

        self.is_grounded = False
        self.coyote_timer = 0.0
        self.jump_buffer_timer = 0.0
        self.drop_through_timer = 0.0
        if not keep_upgrades:
            self.has_double_jump = False
        self.air_jumps_remaining = 1 if self.has_double_jump else 0

        self.is_wall_sliding = False
        self.wall_dir = 0
        self.wall_jump_lock_timer = 0.0

        self.is_dashing = False
        self.dash_timer = 0.0
        self.dash_cooldown_timer = 0.0
        self.is_dash_jumping = False
        self.afterimages.clear()

        self.combo_step = self.COMBO_NONE
        self.attack_timer = 0.0
        self.attack_duration = 0.0
        self.combo_window_timer = 0.0
        self.attack_recovery_timer = 0.0
        self.attack_queued = False
        self.last_ground_cut = self.COMBO_NONE
        self.sword_hitbox = None
        self.hit_targets_this_swing.clear()

    def get_rect(self) -> pygame.Rect:
        """Returns the player's world-space collision bounding box."""
        return pygame.Rect(
            int(self.x - self.WIDTH / 2),
            int(self.y - self.HEIGHT),
            self.WIDTH,
            self.HEIGHT,
        )

    @property
    def is_attacking(self) -> bool:
        return self.combo_step != self.COMBO_NONE

    @property
    def current_attack_damage(self) -> int:
        if self.combo_step == self.COMBO_CUT_3:
            return self.CUT_3_DAMAGE
        if self.combo_step == self.COMBO_CUT_2:
            return self.CUT_2_DAMAGE
        if self.combo_step == self.COMBO_AIR_SLASH:
            return self.AIR_SLASH_DAMAGE
        if self.combo_step == self.COMBO_CUT_1:
            return self.CUT_1_DAMAGE
        return 0

    @property
    def state_label(self) -> str:
        """Human-readable mobility state for HUD telemetry."""
        if self.is_wall_sliding:
            return "WALL-SLIDE"
        if self.is_dashing:
            return "DASH"
        if self.is_dash_jumping:
            return "DASH-JUMP"
        if not self.is_grounded:
            return "NO AR"
        if abs(self.vx) > 5.0:
            return "CORRENDO"
        return "PARADO"

    def update(
        self,
        dt: float,
        input_manager,
        solids: list[pygame.Rect],
        one_way_platforms: list[pygame.Rect],
        particles: ParticleEmitter,
    ):
        """Processes inputs, updates Mega Man X/Zero physics, and advances the 3-hit sword combo."""
        self.anim_time += dt

        # Read dedicated conflict-free Stage 4 controls directly
        held = input_manager.current_keys
        pressed = input_manager.just_pressed_keys
        released = input_manager.just_released_keys

        move_dir = 0
        if pygame.K_LEFT in held:
            move_dir -= 1
        if pygame.K_RIGHT in held:
            move_dir += 1
        down_held = pygame.K_DOWN in held

        jump_pressed = pygame.K_z in pressed
        jump_released = pygame.K_z in released
        attack_pressed = pygame.K_x in pressed
        dash_pressed = pygame.K_a in pressed
        dash_held = pygame.K_a in held

        # Decrement timers
        if self.coyote_timer > 0:
            self.coyote_timer -= dt
        if self.jump_buffer_timer > 0:
            self.jump_buffer_timer -= dt
        if self.drop_through_timer > 0:
            self.drop_through_timer -= dt
        if self.dash_cooldown_timer > 0:
            self.dash_cooldown_timer -= dt
        if self.wall_jump_lock_timer > 0:
            self.wall_jump_lock_timer -= dt
        if self.attack_recovery_timer > 0:
            self.attack_recovery_timer -= dt
        if self.combo_window_timer > 0:
            self.combo_window_timer -= dt
            if self.combo_window_timer <= 0:
                self.last_ground_cut = self.COMBO_NONE

        # Buffer jump input
        if jump_pressed:
            if down_held and self.is_grounded:
                # Drop through one-way platforms
                self.drop_through_timer = self.DROP_THROUGH_DURATION
                self.is_grounded = False
                self.y += 2.0
            else:
                self.jump_buffer_timer = self.JUMP_BUFFER_TIME

        # 1. Handle Dash initiation (Ground Dash)
        if dash_pressed and self.is_grounded and not self.is_dashing and self.dash_cooldown_timer <= 0:
            if move_dir != 0:
                self.facing = move_dir
            self.is_dashing = True
            self.dash_timer = self.DASH_DURATION
            self.vx = self.facing * self.DASH_SPEED
            particles.burst(self.x - self.facing * 6, self.y - 4, count=8, color=COLOR_CYAN, speed=80.0, size=2.5)

        # 2. Update Active Dash
        if self.is_dashing:
            self.dash_timer -= dt
            # Stop dash if player releases direction against dash, leaves ground without jumping, or timer ends
            reversing = (move_dir != 0 and move_dir != self.facing)
            if self.dash_timer <= 0 or reversing or not self.is_grounded:
                self.is_dashing = False
                self.dash_cooldown_timer = self.DASH_COOLDOWN

        # 3. Handle Wall-Jump, Normal/Dash Jump, and Mid-Air Double Jump (when Relic unlocked!)
        if self.jump_buffer_timer > 0:
            if self.is_wall_sliding:
                # Iconic Mega Man X/Zero Wall-Jump (and Wall Dash-Jump if holding A!)
                self.jump_buffer_timer = 0.0
                self.is_wall_sliding = False
                self.air_jumps_remaining = 1 if self.has_double_jump else 0
                kick_dir = -self.wall_dir
                self.facing = kick_dir
                if dash_held:
                    self.is_dash_jumping = True
                    self.vx = kick_dir * self.DASH_SPEED
                else:
                    self.is_dash_jumping = False
                    self.vx = kick_dir * self.WALL_JUMP_VX
                self.vy = self.WALL_JUMP_VY
                self.wall_jump_lock_timer = self.WALL_JUMP_LOCK_TIME
                particles.burst(self.x + self.wall_dir * 8, self.y - 12, count=8, color=COLOR_WHITE, speed=75.0, size=2.5)

            elif self.is_grounded or self.coyote_timer > 0:
                self.jump_buffer_timer = 0.0
                self.coyote_timer = 0.0
                self.is_grounded = False
                self.vy = self.JUMP_VELOCITY
                if self.is_dashing or dash_held:
                    # Dash-Jump preserves high dash horizontal speed in mid-air!
                    self.is_dash_jumping = True
                    self.is_dashing = False
                    self.dash_cooldown_timer = self.DASH_COOLDOWN
                    particles.burst(self.x, self.y - 2, count=10, color=COLOR_CYAN, speed=90.0, size=2.5)
                else:
                    self.is_dash_jumping = False
                    particles.burst(self.x, self.y - 2, count=5, color=COLOR_WHITE, speed=50.0, size=2.0)

            elif self.has_double_jump and self.air_jumps_remaining > 0:
                # Relic Upgrade: Mid-Air Double Jump with glowing wing burst!
                self.jump_buffer_timer = 0.0
                self.air_jumps_remaining -= 1
                self.vy = self.DOUBLE_JUMP_VELOCITY
                if move_dir != 0:
                    self.facing = move_dir
                self.afterimages.append(Afterimage(self.x, self.y, self.facing, self.AFTERIMAGE_LIFETIME, self.AFTERIMAGE_LIFETIME))
                particles.burst(self.x, self.y - 2, count=12, color=COLOR_CYAN, speed=110.0, size=2.5)
                particles.burst(self.x, self.y - 2, count=6, color=COLOR_GOLD, speed=85.0, size=2.0)

        # Variable jump height cut when releasing Z early
        if jump_released and self.vy < 0:
            self.vy *= self.JUMP_CUT_MULTIPLIER

        # 4. Horizontal Velocity Calculation
        if self.wall_jump_lock_timer <= 0:
            if self.is_dashing:
                self.vx = self.facing * self.DASH_SPEED
            elif self.is_grounded and self.is_attacking and self.combo_step in (self.COMBO_CUT_1, self.COMBO_CUT_2, self.COMBO_CUT_3):
                # Ground combo slashes apply gentle friction so you feel grounded during strikes
                self.vx *= max(0.0, 1.0 - 16.0 * dt)
            else:
                if move_dir != 0:
                    if not self.is_attacking:
                        self.facing = move_dir
                    if self.is_dash_jumping:
                        if move_dir != self.facing:
                            # Reversing mid-air cancels dash-jump boost cleanly
                            self.is_dash_jumping = False
                            self.facing = move_dir
                            self.vx = move_dir * self.RUN_SPEED
                        else:
                            self.vx = move_dir * self.DASH_SPEED
                    else:
                        self.vx = move_dir * self.RUN_SPEED
                else:
                    self.vx = 0.0
                    if self.is_grounded:
                        self.is_dash_jumping = False

        # 5. Apply Gravity (or Wall-Slide drag)
        if self.is_wall_sliding and self.vy > 0:
            self.vy = min(self.vy + self.GRAVITY * 0.35 * dt, self.WALL_SLIDE_SPEED)
        else:
            self.vy = min(self.vy + self.GRAVITY * dt, self.MAX_FALL_SPEED)

        # 6. Axis-Separated Collision Resolution
        prev_bottom = self.y
        self._move_and_collide_x(dt, solids)
        self._move_and_collide_y(dt, prev_bottom, solids, one_way_platforms)

        # 7. Detect Wall-Slide State
        self._update_wall_slide(move_dir, solids, particles)

        # 8. Update 3-Hit Sword Combo State Machine
        self._update_sword_combo(dt, attack_pressed, particles)

        # 9. Update Dash / Dash-Jump Afterimages
        self._update_afterimages(dt)

    def _move_and_collide_x(self, dt: float, solids: list[pygame.Rect]):
        """Advances horizontal position and resolves collisions against solid geometry."""
        self.x += self.vx * dt
        rect = self.get_rect()

        for s in solids:
            if rect.colliderect(s):
                if self.vx > 0:
                    self.x = s.left - self.WIDTH / 2
                elif self.vx < 0:
                    self.x = s.right + self.WIDTH / 2
                self.vx = 0.0
                if self.is_dashing:
                    self.is_dashing = False
                    self.dash_cooldown_timer = self.DASH_COOLDOWN
                rect = self.get_rect()

    def _move_and_collide_y(
        self,
        dt: float,
        prev_bottom: float,
        solids: list[pygame.Rect],
        one_way_platforms: list[pygame.Rect],
    ):
        """Advances vertical position and resolves collisions against solids and one-way platforms."""
        was_grounded = self.is_grounded
        self.y += self.vy * dt
        self.is_grounded = False

        # Use ceil for downward probes so sub-pixel gravity never flickers is_grounded to False
        rect = self.get_rect()
        if self.vy >= 0:
            rect.height = max(self.HEIGHT, math.ceil(self.y) - rect.top)

        # Solid floor & ceiling collisions
        for s in solids:
            if rect.colliderect(s):
                if self.vy >= 0:
                    self.y = float(s.top)
                    self.vy = 0.0
                    self.is_grounded = True
                    self.is_dash_jumping = False
                elif self.vy < 0:
                    self.y = float(s.bottom + self.HEIGHT)
                    self.vy = 0.0
                rect = self.get_rect()

        # One-way platform landings (only when falling and not dropping through)
        if self.vy >= 0 and self.drop_through_timer <= 0:
            probe_rect = self.get_rect()
            probe_rect.height = max(self.HEIGHT, math.ceil(self.y) - probe_rect.top)
            for plat in one_way_platforms:
                if probe_rect.colliderect(plat) and prev_bottom <= plat.top + 5:
                    self.y = float(plat.top)
                    self.vy = 0.0
                    self.is_grounded = True
                    self.is_dash_jumping = False
                    break

        # Trigger coyote time if walking off a ledge without jumping, and refresh air jump on landing
        if was_grounded and not self.is_grounded and self.vy >= 0:
            self.coyote_timer = self.COYOTE_TIME
        elif self.is_grounded:
            self.coyote_timer = self.COYOTE_TIME
            self.air_jumps_remaining = 1 if self.has_double_jump else 0

    def _update_wall_slide(self, move_dir: int, solids: list[pygame.Rect], particles: ParticleEmitter):
        """Checks if player is pressing into an adjacent solid wall while airborne."""
        self.is_wall_sliding = False
        self.wall_dir = 0

        if self.is_grounded or self.vy <= 0 or move_dir == 0:
            return

        # Probe 2 pixels in the pressed horizontal direction
        probe = self.get_rect().move(move_dir * 2, 0)
        if any(probe.colliderect(s) for s in solids):
            self.is_wall_sliding = True
            self.wall_dir = move_dir
            self.is_dash_jumping = False
            if int(self.anim_time * 30) % 4 == 0:
                particles.burst(self.x + move_dir * 8, self.y - 16, count=1, color=COLOR_WHITE, speed=25.0, size=2.0)

    def _update_sword_combo(self, dt: float, attack_pressed: bool, particles: ParticleEmitter):
        """Manages the 3-step ground sword combo (Cut 1 -> Cut 2 -> Cut 3) and Air Slash."""
        if attack_pressed:
            if not self.is_attacking and self.attack_recovery_timer <= 0:
                self._start_next_attack(particles)
            elif self.is_attacking and self.combo_step in (self.COMBO_CUT_1, self.COMBO_CUT_2):
                # Buffer next combo cut seamlessly when X is pressed mid-swing!
                self.attack_queued = True

        if self.is_attacking:
            # Cancel rolling aerial spin cleanly upon touching the ground
            if self.combo_step == self.COMBO_AIR_SLASH and self.is_grounded:
                self.combo_step = self.COMBO_NONE
                self.sword_hitbox = None
                self.attack_timer = 0.0
                self.attack_queued = False
                return

            self.attack_timer -= dt
            self._refresh_sword_hitbox()

            if self.attack_timer <= 0:
                finished_step = self.combo_step
                self.combo_step = self.COMBO_NONE
                self.sword_hitbox = None

                if finished_step in (self.COMBO_CUT_1, self.COMBO_CUT_2):
                    self.last_ground_cut = finished_step
                    self.combo_window_timer = self.COMBO_WINDOW_DURATION
                    if self.attack_queued and self.is_grounded:
                        self.attack_queued = False
                        self._start_next_attack(particles)
                elif finished_step == self.COMBO_CUT_3:
                    self.last_ground_cut = self.COMBO_NONE
                    self.combo_window_timer = 0.0
                    self.attack_recovery_timer = self.COMBO_FINISHER_RECOVERY
                    self.attack_queued = False
                elif finished_step == self.COMBO_AIR_SLASH:
                    self.attack_recovery_timer = self.AIR_SLASH_COOLDOWN
                    self.attack_queued = False

    def _start_next_attack(self, particles: ParticleEmitter):
        """Initiates the appropriate sword cut based on ground state and combo chain."""
        self.hit_targets_this_swing.clear()
        self.attack_queued = False

        if not self.is_grounded:
            self.combo_step = self.COMBO_AIR_SLASH
            self.attack_duration = self.AIR_SLASH_DURATION
            self.attack_timer = self.AIR_SLASH_DURATION
            spark_col = COLOR_CYAN
        else:
            # Determine next step in Cut 1 -> Cut 2 -> Cut 3 chain
            if self.last_ground_cut == self.COMBO_CUT_1 and self.combo_window_timer > 0:
                self.combo_step = self.COMBO_CUT_2
                self.attack_duration = self.CUT_2_DURATION
                self.attack_timer = self.CUT_2_DURATION
                spark_col = self.COLOR_CUT_2
                if not self.is_dashing:
                    self.vx = self.facing * 55.0
            elif self.last_ground_cut == self.COMBO_CUT_2 and self.combo_window_timer > 0:
                self.combo_step = self.COMBO_CUT_3
                self.attack_duration = self.CUT_3_DURATION
                self.attack_timer = self.CUT_3_DURATION
                spark_col = COLOR_GOLD
                if not self.is_dashing:
                    self.vx = self.facing * 110.0
            else:
                self.combo_step = self.COMBO_CUT_1
                self.attack_duration = self.CUT_1_DURATION
                self.attack_timer = self.CUT_1_DURATION
                spark_col = COLOR_CYAN
                if not self.is_dashing:
                    self.vx = self.facing * 35.0

        self._refresh_sword_hitbox()
        if self.combo_step == self.COMBO_AIR_SLASH:
            particles.burst(self.x, self.y - self.HEIGHT * 0.5, count=10, color=spark_col, speed=115.0, size=2.5)
        else:
            slash_x = self.x + self.facing * 22
            slash_y = self.y - self.HEIGHT * 0.55
            spark_count = 12 if self.combo_step == self.COMBO_CUT_3 else 6
            particles.burst(slash_x, slash_y, count=spark_count, color=spark_col, speed=110.0, size=2.5)

    def _refresh_sword_hitbox(self):
        """Updates the active sword hitbox aligned with the player's current position and facing."""
        if not self.is_attacking:
            self.sword_hitbox = None
            return

        if self.combo_step == self.COMBO_AIR_SLASH:
            # 360-degree circular spin hitbox centered around the hero (Sonic / Rolling Slash)
            center_x = self.x
            center_y = self.y - self.HEIGHT * 0.5
            r = self.AIR_SLASH_RADIUS
            self.sword_hitbox = pygame.Rect(int(center_x - r), int(center_y - r), r * 2, r * 2)
            return

        if self.combo_step == self.COMBO_CUT_1:
            w, h = self.CUT_1_SIZE
            top_offset = -22
        elif self.combo_step == self.COMBO_CUT_2:
            w, h = self.CUT_2_SIZE
            top_offset = -30
        else:  # COMBO_CUT_3
            w, h = self.CUT_3_SIZE
            top_offset = -32

        if self.facing > 0:
            hb_x = int(self.x + 2)
        else:
            hb_x = int(self.x - 2 - w)
        hb_y = int(self.y + top_offset)
        self.sword_hitbox = pygame.Rect(hb_x, hb_y, w, h)

    def _update_afterimages(self, dt: float):
        """Spawns and fades Mega Man X/Zero dash silhouettes."""
        if self.is_dashing or self.is_dash_jumping:
            self.afterimage_timer -= dt
            if self.afterimage_timer <= 0:
                self.afterimage_timer = self.AFTERIMAGE_INTERVAL
                self.afterimages.append(
                    Afterimage(self.x, self.y, self.facing, self.AFTERIMAGE_LIFETIME, self.AFTERIMAGE_LIFETIME)
                )

        alive: list[Afterimage] = []
        for img in self.afterimages:
            img.timer -= dt
            if img.timer > 0:
                alive.append(img)
        self.afterimages = alive

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        """Renders afterimages, hero body, flowing cape, and animated 3-hit sword slash arcs."""
        # 1. Dash / Dash-Jump Afterimage Trail
        for img in self.afterimages:
            alpha = int(150 * (img.timer / img.max_timer))
            ax = int(img.x - cam_x)
            ay = int(img.y - cam_y)
            ghost = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(ghost, (*self.COLOR_AFTERIMAGE, alpha), (0, 0, self.WIDTH, self.HEIGHT), border_radius=3)
            surface.blit(ghost, (ax - self.WIDTH // 2, ay - self.HEIGHT))

        px = int(self.x - cam_x)
        py = int(self.y - cam_y)

        # 2-4. Hero Body (curls into a spinning orb during Sonic-style Air Slash!)
        if self.combo_step == self.COMBO_AIR_SLASH:
            spin_cy = py - self.HEIGHT // 2
            pygame.draw.circle(surface, self.COLOR_TUNIC, (px, spin_cy), 10)
            pygame.draw.circle(surface, self.COLOR_CAPE, (px, spin_cy), 7, width=2)
            pygame.draw.circle(surface, COLOR_WHITE, (px, spin_cy), 10, width=1)
        else:
            # 2. Flowing Crimson Scarf / Cape
            wave = math.sin(self.anim_time * 14.0) * 3.0 if (abs(self.vx) > 10 or not self.is_grounded) else math.sin(self.anim_time * 4.0) * 1.5
            cape_len = 16 if (self.is_dashing or self.is_dash_jumping) else 10
            cape_pts = [
                (px - self.facing * 4, py - self.HEIGHT + 9),
                (px - self.facing * (4 + cape_len), py - self.HEIGHT + 13 + int(wave)),
                (px - self.facing * (2 + cape_len // 2), py - self.HEIGHT + 19 + int(wave * 0.5)),
                (px - self.facing * 2, py - self.HEIGHT + 15),
            ]
            pygame.draw.polygon(surface, self.COLOR_CAPE, cape_pts)

            # 3. Hero Body (slight lean forward while dashing)
            lean_h = self.HEIGHT - 3 if self.is_dashing else self.HEIGHT
            body_rect = pygame.Rect(px - self.WIDTH // 2, py - lean_h + 7, self.WIDTH, lean_h - 7)
            pygame.draw.rect(surface, self.COLOR_TUNIC, body_rect, border_radius=3)
            pygame.draw.rect(surface, COLOR_WHITE, body_rect, width=1, border_radius=3)

            # Belt accent
            pygame.draw.line(surface, COLOR_GOLD, (body_rect.left + 2, py - 8), (body_rect.right - 2, py - 8), 2)

            # 4. Head & Eyes
            head_y = py - lean_h + 5
            pygame.draw.circle(surface, self.COLOR_SKIN, (px, head_y), 6)
            # Helmet / Hair crest
            pygame.draw.arc(surface, COLOR_BLUE, (px - 7, head_y - 7, 14, 12), 0.1, math.pi - 0.1, 3)
            eye_x = px + self.facing * 3
            pygame.draw.circle(surface, COLOR_WHITE, (eye_x, head_y), 2)
            pygame.draw.circle(surface, COLOR_BLACK, (eye_x + self.facing, head_y), 1)

        # 5. Sword Slash Arc Visuals (distinct per combo step!)
        if self.is_attacking and self.sword_hitbox:
            self._draw_sword_arc(surface, cam_x, cam_y)

    def _draw_sword_arc(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        """Renders distinct crescent sword slash arcs for Cut 1, Cut 2, Cut 3 Finisher, and Air Slash."""
        hb = self.sword_hitbox.move(-cam_x, -cam_y)
        progress = 1.0 - (self.attack_timer / max(0.01, self.attack_duration))
        alpha = int(max(40, (1.0 - progress * 0.65) * 245))

        arc_surf = pygame.Surface((hb.width, hb.height), pygame.SRCALPHA)

        if self.combo_step == self.COMBO_CUT_1:
            col = (*COLOR_CYAN, alpha)
            width = 4
            if self.facing > 0:
                pygame.draw.arc(arc_surf, col, (-hb.width // 2, 0, int(hb.width * 1.45), hb.height), -0.8, 0.9, width)
                pygame.draw.line(arc_surf, (*COLOR_WHITE, alpha), (2, hb.height // 2 - 4), (hb.width - 3, hb.height // 2 + 4), 2)
            else:
                pygame.draw.arc(arc_surf, col, (0, 0, int(hb.width * 1.45), hb.height), math.pi - 0.9, math.pi + 0.8, width)
                pygame.draw.line(arc_surf, (*COLOR_WHITE, alpha), (hb.width - 2, hb.height // 2 - 4), (3, hb.height // 2 + 4), 2)

        elif self.combo_step == self.COMBO_CUT_2:
            col = (*self.COLOR_CUT_2, alpha)
            width = 5
            if self.facing > 0:
                pygame.draw.arc(arc_surf, col, (-hb.width // 2, -2, int(hb.width * 1.45), hb.height + 4), -1.1, 1.3, width)
                pygame.draw.line(arc_surf, (*COLOR_WHITE, alpha), (4, hb.height - 4), (hb.width - 3, 4), 2)
            else:
                pygame.draw.arc(arc_surf, col, (0, -2, int(hb.width * 1.45), hb.height + 4), math.pi - 1.3, math.pi + 1.1, width)
                pygame.draw.line(arc_surf, (*COLOR_WHITE, alpha), (hb.width - 4, hb.height - 4), (3, 4), 2)

        elif self.combo_step == self.COMBO_CUT_3:
            # Massive Golden Finisher Crescent!
            outer_col = (*COLOR_ORANGE, alpha // 2)
            core_col = (*COLOR_GOLD, alpha)
            if self.facing > 0:
                pygame.draw.arc(arc_surf, outer_col, (-hb.width // 2, 0, int(hb.width * 1.48), hb.height), -1.35, 1.35, 9)
                pygame.draw.arc(arc_surf, core_col, (-hb.width // 2, 0, int(hb.width * 1.48), hb.height), -1.25, 1.25, 5)
                pygame.draw.arc(arc_surf, (*COLOR_WHITE, alpha), (-hb.width // 2 + 3, 3, int(hb.width * 1.42), hb.height - 6), -1.0, 1.0, 2)
            else:
                pygame.draw.arc(arc_surf, outer_col, (0, 0, int(hb.width * 1.48), hb.height), math.pi - 1.35, math.pi + 1.35, 9)
                pygame.draw.arc(arc_surf, core_col, (0, 0, int(hb.width * 1.48), hb.height), math.pi - 1.25, math.pi + 1.25, 5)
                pygame.draw.arc(arc_surf, (*COLOR_WHITE, alpha), (3, 3, int(hb.width * 1.42), hb.height - 6), math.pi - 1.0, math.pi + 1.0, 2)

        else:  # COMBO_AIR_SLASH (360-degree Sonic-style circular rolling slash)
            r = self.AIR_SLASH_RADIUS
            center = (r, r)

            # Soft outer energy halo showing the full circular hitbox
            pygame.draw.circle(arc_surf, (*COLOR_CYAN, alpha // 3), center, r)
            pygame.draw.circle(arc_surf, (*COLOR_CYAN, alpha), center, r, width=2)

            # Two opposing spinning crescent slash blades orbiting at high speed
            base_angle = -progress * 2.0 * math.pi * self.AIR_SLASH_SPIN_ROTATIONS * self.facing
            ring_rect = pygame.Rect(1, 1, r * 2 - 2, r * 2 - 2)
            inner_rect = pygame.Rect(5, 5, r * 2 - 10, r * 2 - 10)

            for offset in (0.0, math.pi):
                start = base_angle + offset
                end = start + 1.85
                pygame.draw.arc(arc_surf, (*self.COLOR_CUT_2, alpha), ring_rect, start, end, 4)
                pygame.draw.arc(arc_surf, (*COLOR_WHITE, alpha), inner_rect, start + 0.25, end - 0.15, 2)

        surface.blit(arc_surf, hb.topleft)
