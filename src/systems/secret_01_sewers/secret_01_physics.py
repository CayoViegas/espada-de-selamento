"""Deterministic fixed-step platformer physics for the Secret 1 stage.

API: `step(player, commands, solids)` advances `player` by exactly DT (1/120 s)
against a sequence of `pygame.Rect` solids. No clock, keyboard or randomness, so
the same commands always give the same result. Script it with
`for c in command_steps(n, move_x=1, jump=True): step(player, c, solids)`.
Screen edges are not solid: the room adds its own walls and treats falling below
the screen as death. Recharge the dash (crystals) with `player.can_dash = True`.

Approximate reach, player 12x16 px, tiles 20 px (measured with these constants;
horizontal distances are edge-to-edge gaps on flat ground):
- Full jump: 48 px high (clears a 2-tile step), 90 px across at full run
  (4 tiles). Tapped jump: 17 px high.
- Dash: 54 px horizontal or up (diagonal: 38 px each axis), 0.15 s, no gravity.
- Jump + up dash: up to 114 px high (5 tiles).
- Jump + late dash across: 157 px horizontal, 175 px diagonal up.
- Coyote jumps add about 12 px to any gap, so keep gaps meant to be crossed at
  6 tiles or less, and do not rely on less than 10 tiles to block a crossing.
- Wall jump: 48 px up, up to 38 px away; without the dash a single wall cannot
  be climbed. From a single wall, jump + dash back + jump touches it again
  about 93 px higher (highest point 141 px); it does not repeat in the air.

A jump during a dash cancels it when there is floor or coyote time (keeping only
run speed, and recharging the dash if on the floor).
"""
from collections.abc import Sequence
import math

import pygame

from src.entities.secret_01_sewers.secret_01_player import (
    HEIGHT,
    WIDTH,
    Commands,
    Player,
)

DT = 1 / 120

# Tuning: speeds in px/s, accelerations in px/s^2, times in seconds.
RUN_SPEED = 130.0
GROUND_ACCEL = 1400.0
GROUND_FRICTION = 1800.0
AIR_ACCEL = 1000.0
JUMP_SPEED = 300.0
RISE_GRAVITY = 900.0
RELEASE_GRAVITY = 2700.0  # rising from a jump with the key released
FALL_GRAVITY = 1400.0
MAX_FALL_SPEED = 320.0
WALL_SLIDE_SPEED = 60.0
WALL_JUMP_SPEED_X = 170.0
WALL_JUMP_LOCK_TIME = 0.14
WALL_REACH = 2  # px: how close a wall must be to slide on or jump from it
DASH_SPEED = 360.0
DASH_TIME = 0.15
DASH_END_SPEED_Y = 150.0
COYOTE_TIME = 0.1
JUMP_BUFFER_TIME = 0.1
CORNER_CORRECTION = 4  # px


def _collides(x: float, y: float, solids: Sequence[pygame.Rect]) -> bool:
    return any(
        x < s.right and x + WIDTH > s.left and y < s.bottom and y + HEIGHT > s.top
        for s in solids
    )


def _wall_dir(player: Player, solids: Sequence[pygame.Rect]) -> int:
    for side in (1, -1):
        if _collides(player.x + side * WALL_REACH, player.y, solids):
            return side
    return 0


def _approach(value: float, target: float, amount: float) -> float:
    if value < target:
        return min(value + amount, target)
    return max(value - amount, target)


def _sense(player: Player, solids: Sequence[pygame.Rect]) -> None:
    """Updates ground/wall contact and recharges the dash on the floor."""
    player.on_ground = player.vy >= 0 and _collides(player.x, player.y + 1, solids)
    player.wall_dir = _wall_dir(player, solids)
    if player.on_ground and not player.dash_steps:
        player.can_dash = True


def step(player: Player, commands: Commands, solids: Sequence[pygame.Rect]) -> None:
    """Advances the player by one fixed step of DT seconds."""
    _sense(player, solids)
    if player.on_ground:
        player.coyote_steps = round(COYOTE_TIME / DT)
    elif player.coyote_steps:
        player.coyote_steps -= 1
    if commands.jump_pressed:
        player.buffer_steps = round(JUMP_BUFFER_TIME / DT)
    elif player.buffer_steps:
        player.buffer_steps -= 1
    if player.lock_steps:
        player.lock_steps -= 1
    elif commands.move_x and not player.dash_steps:
        player.facing = commands.move_x

    if commands.dash_pressed and player.can_dash and not player.dash_steps:
        x, y = commands.move_x, commands.move_y
        if not x and not y:
            x = player.facing
        length = math.hypot(x, y)
        player.dash_x, player.dash_y = x / length, y / length
        player.dash_steps = round(DASH_TIME / DT)
        player.can_dash = player.jumping = False
        player.lock_steps = 0
        if y < 0:
            player.coyote_steps = 0

    if player.dash_steps and player.buffer_steps and player.coyote_steps:
        # A jump from the floor or a ledge cancels the dash, keeping only run speed.
        player.dash_steps = 0
        player.vx = player.dash_x * RUN_SPEED
        if player.on_ground:
            player.can_dash = True

    if player.dash_steps:
        player.vx = player.dash_x * DASH_SPEED
        player.vy = player.dash_y * DASH_SPEED
    else:
        _steer(player, commands)

    _move_x(player, player.vx * DT, solids)
    _move_y(player, player.vy * DT, solids)

    if player.dash_steps:
        player.dash_steps -= 1
        if not player.dash_steps:
            player.vx = player.dash_x * RUN_SPEED
            player.vy = player.dash_y * DASH_END_SPEED_Y
    _sense(player, solids)


def _steer(player: Player, commands: Commands) -> None:
    """Running, jumping and gravity (everything outside a dash)."""
    if not player.lock_steps:
        if not player.on_ground:
            accel = AIR_ACCEL
        else:
            accel = GROUND_ACCEL if commands.move_x else GROUND_FRICTION
        player.vx = _approach(player.vx, commands.move_x * RUN_SPEED, accel * DT)

    if player.buffer_steps and (player.coyote_steps or player.wall_dir):
        if not player.coyote_steps:  # wall jump
            player.vx = -player.wall_dir * WALL_JUMP_SPEED_X
            player.facing = -player.wall_dir
            player.lock_steps = round(WALL_JUMP_LOCK_TIME / DT)
        player.vy = -JUMP_SPEED
        player.jumping = True
        player.buffer_steps = player.coyote_steps = 0

    if player.vy >= 0:
        player.jumping = False
        gravity = FALL_GRAVITY
    elif player.jumping and not commands.jump_held:
        gravity = RELEASE_GRAVITY
    else:
        gravity = RISE_GRAVITY
    player.vy = min(player.vy + gravity * DT, MAX_FALL_SPEED)

    sliding = player.wall_dir and commands.move_x == player.wall_dir
    if sliding and not player.on_ground and player.vy > WALL_SLIDE_SPEED:
        player.vy = WALL_SLIDE_SPEED


def _move_x(player: Player, distance: float, solids: Sequence[pygame.Rect]) -> None:
    # Sub-steps of at most 1 px, so no solid can be skipped over.
    parts = math.ceil(abs(distance))
    for _ in range(parts):
        x = player.x + distance / parts
        hits = [s for s in solids if _collides(x, player.y, (s,))]
        if hits:
            if distance > 0:
                player.x = float(min(s.left for s in hits) - WIDTH)
            else:
                player.x = float(max(s.right for s in hits))
            player.vx = 0.0
            return
        player.x = x


def _move_y(player: Player, distance: float, solids: Sequence[pygame.Rect]) -> None:
    parts = math.ceil(abs(distance))
    for _ in range(parts):
        y = player.y + distance / parts
        hits = [s for s in solids if _collides(player.x, y, (s,))]
        if hits and not (distance < 0 and _slip_past_corner(player, y, solids)):
            if distance > 0:
                player.y = float(min(s.top for s in hits) - HEIGHT)
            else:
                player.y = float(max(s.bottom for s in hits))
                player.jumping = False
            player.vy = 0.0
            return
        player.y = y


def _slip_past_corner(player: Player, y: float, solids: Sequence[pygame.Rect]) -> bool:
    """Head bump on a corner: shifts the player sideways if a few px are enough."""
    for offset in range(1, CORNER_CORRECTION + 1):
        for x in (player.x + offset, player.x - offset):
            if not _collides(x, player.y, solids) and not _collides(x, y, solids):
                player.x = x
                return True
    return False
