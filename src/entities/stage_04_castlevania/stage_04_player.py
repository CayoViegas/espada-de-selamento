"""
Mega Man X / Zero inspired Platformer Controller for Stage 04 (Citadel of the Forgotten).
Controls (conflict-free):
- Arrow Keys (LEFT/RIGHT/DOWN): Run, Wall-Slide, Drop through one-way platforms
- Z: Variable-height Jump, Coyote Time, Jump Buffer, Wall-Jump, Dash-Jump, Double Jump
- X: 3-Hit Ground Sword Combo (delegated to stage_04_player_combo) & Air Slash
- A: High-speed Ground Dash (with afterimages & Dash-Jump momentum)
"""
from dataclasses import dataclass
import math
import pygame
from src.core.constants import (
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_CYAN,
    COLOR_BLUE,
)
from src.shared.fx.effects import ParticleEmitter
from src.systems.stage_04_castlevania.stage_04_player_combo import (
    AIR_SLASH_COOLDOWN,
    AIR_SLASH_DAMAGE,
    AIR_SLASH_DURATION,
    AIR_SLASH_RADIUS,
    AIR_SLASH_SPIN_ROTATIONS,
    COLOR_CUT_2,
    COMBO_AIR_SLASH,
    COMBO_CUT_1,
    COMBO_CUT_2,
    COMBO_CUT_3,
    COMBO_FINISHER_RECOVERY,
    COMBO_NONE,
    COMBO_WINDOW_DURATION,
    CUT_1_DAMAGE,
    CUT_1_DURATION,
    CUT_1_SIZE,
    CUT_2_DAMAGE,
    CUT_2_DURATION,
    CUT_2_SIZE,
    CUT_3_DAMAGE,
    CUT_3_DURATION,
    CUT_3_SIZE,
    get_attack_damage,
    reset_combo_state,
    update_sword_combo,
)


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

    # Re-exported Combo Constants (canonical definitions in stage_04_player_combo)
    COMBO_NONE = COMBO_NONE
    COMBO_CUT_1 = COMBO_CUT_1
    COMBO_CUT_2 = COMBO_CUT_2
    COMBO_CUT_3 = COMBO_CUT_3
    COMBO_AIR_SLASH = COMBO_AIR_SLASH

    CUT_1_DURATION = CUT_1_DURATION
    CUT_2_DURATION = CUT_2_DURATION
    CUT_3_DURATION = CUT_3_DURATION
    AIR_SLASH_DURATION = AIR_SLASH_DURATION

    COMBO_WINDOW_DURATION = COMBO_WINDOW_DURATION
    COMBO_FINISHER_RECOVERY = COMBO_FINISHER_RECOVERY
    AIR_SLASH_COOLDOWN = AIR_SLASH_COOLDOWN

    CUT_1_DAMAGE = CUT_1_DAMAGE
    CUT_2_DAMAGE = CUT_2_DAMAGE
    CUT_3_DAMAGE = CUT_3_DAMAGE
    AIR_SLASH_DAMAGE = AIR_SLASH_DAMAGE

    CUT_1_SIZE = CUT_1_SIZE
    CUT_2_SIZE = CUT_2_SIZE
    CUT_3_SIZE = CUT_3_SIZE
    AIR_SLASH_RADIUS = AIR_SLASH_RADIUS
    AIR_SLASH_SPIN_ROTATIONS = AIR_SLASH_SPIN_ROTATIONS

    # Palette (referenced by renderer and HUD)
    COLOR_TUNIC = COLOR_BLUE
    COLOR_CAPE = (180, 42, 58)
    COLOR_CAPE_DARK = (120, 26, 40)
    COLOR_SKIN = (235, 205, 175)
    COLOR_AFTERIMAGE = (60, 190, 235)
    COLOR_CUT_2 = COLOR_CUT_2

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

        reset_combo_state(self)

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
        return get_attack_damage(self.combo_step)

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
                # Never push the body into solid floor: the X collision would throw it to the floor's far end
                if self.get_rect().move(0, 2).collidelist(solids) < 0:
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
            reversing = (move_dir != 0 and move_dir != self.facing)
            if self.dash_timer <= 0 or reversing or not self.is_grounded:
                self.is_dashing = False
                self.dash_cooldown_timer = self.DASH_COOLDOWN

        # 3. Handle Wall-Jump, Normal/Dash Jump, and Mid-Air Double Jump (when Relic unlocked!)
        if self.jump_buffer_timer > 0:
            if self.is_wall_sliding:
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
                    self.is_dash_jumping = True
                    self.is_dashing = False
                    self.dash_cooldown_timer = self.DASH_COOLDOWN
                    particles.burst(self.x, self.y - 2, count=10, color=COLOR_CYAN, speed=90.0, size=2.5)
                else:
                    self.is_dash_jumping = False
                    particles.burst(self.x, self.y - 2, count=5, color=COLOR_WHITE, speed=50.0, size=2.0)

            elif self.has_double_jump and self.air_jumps_remaining > 0:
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
                self.vx *= max(0.0, 1.0 - 16.0 * dt)
            else:
                if move_dir != 0:
                    if not self.is_attacking:
                        self.facing = move_dir
                    if self.is_dash_jumping:
                        if move_dir != self.facing:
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
        update_sword_combo(self, dt, attack_pressed, particles)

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
                    # A platform closer to the ceiling than the body's height cannot be stood on
                    standing = pygame.Rect(probe_rect.x, plat.top - self.HEIGHT, self.WIDTH, self.HEIGHT)
                    if standing.collidelist(solids) >= 0:
                        continue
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
