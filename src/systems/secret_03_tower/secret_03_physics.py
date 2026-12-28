"""Deterministic fixed-step movement and sword timing for the Secret 3 tower stage.

`step(player, commands, solids, platforms)` advances `player` by exactly DT.
`solids` block from every side; `platforms` only hold from above (jump up through
them, down + jump drops). Screen edges are not solid: the layout adds walls.

Reach with these constants, on flat ground: a jump rises about 53 px and covers
about 84 px at full run, so keep platform steps at 48 px or less.
"""
from collections.abc import Sequence

import pygame

from src.entities.secret_03_tower.secret_03_player import (
    DOWN,
    HEIGHT,
    SIDE,
    UP,
    WIDTH,
    Commands,
    Player,
)

DT = 1 / 120

# Tuning: speeds in px/s, gravity in px/s^2, times in steps.
RUN_SPEED = 130.0
JUMP_SPEED = 330.0
GRAVITY = 1000.0
MAX_FALL_SPEED = 360.0
COYOTE_STEPS = 10
JUMP_BUFFER_STEPS = 12
SWING_STEPS = 34  # whole swing: a new one can start only after it
ACTIVE_STEPS = 18  # part of the swing in which the blade hits


def step(
    player: Player,
    commands: Commands,
    solids: Sequence[pygame.Rect],
    platforms: Sequence[pygame.Rect] = (),
) -> None:
    """Advances the player by one fixed step of DT seconds."""
    jump_pressed = commands.jump and not player.jump_was_held
    attack_pressed = commands.attack and not player.attack_was_held
    player.jump_was_held = commands.jump
    player.attack_was_held = commands.attack
    move = commands.right - commands.left

    if player.attack_steps:
        player.attack_steps -= 1
    elif move:
        player.facing = move  # facing is locked during a swing

    player.coyote_steps = (
        COYOTE_STEPS if player.on_ground else max(player.coyote_steps - 1, 0)
    )
    player.buffer_steps = max(player.buffer_steps - 1, 0)
    if jump_pressed:
        if commands.down and _on_platform_only(player, solids, platforms):
            player.y += 1  # below the surface, the platform no longer holds
            player.on_ground = False
            player.coyote_steps = player.buffer_steps = 0
        else:
            player.buffer_steps = JUMP_BUFFER_STEPS
    if player.buffer_steps and player.coyote_steps:
        player.vy = -JUMP_SPEED
        player.buffer_steps = player.coyote_steps = 0

    _move_x(player, move * RUN_SPEED * DT, solids)
    player.vy = min(player.vy + GRAVITY * DT, MAX_FALL_SPEED)
    _move_y(player, player.vy * DT, solids, platforms)

    if attack_pressed and not player.attack_steps:
        player.attack_steps = SWING_STEPS
        player.struck.clear()
        if commands.up:
            player.attack_dir = UP
        elif commands.down and not player.on_ground:
            player.attack_dir = DOWN
        else:
            player.attack_dir = SIDE
    player.sword_active = player.attack_steps > SWING_STEPS - ACTIVE_STEPS and not (
        player.attack_dir == DOWN and player.on_ground
    )


def _under_feet(player: Player, rects: Sequence[pygame.Rect]) -> bool:
    bottom = player.y + HEIGHT
    return any(
        r.top == bottom and player.x < r.right and player.x + WIDTH > r.left
        for r in rects
    )


def _on_platform_only(
    player: Player,
    solids: Sequence[pygame.Rect],
    platforms: Sequence[pygame.Rect],
) -> bool:
    return _under_feet(player, platforms) and not _under_feet(player, solids)


def _move_x(player: Player, distance: float, solids: Sequence[pygame.Rect]) -> None:
    if not distance:
        return
    player.x += distance
    body = player.hitbox
    for solid in solids:
        if body.colliderect(solid):
            player.x = float(solid.left - WIDTH if distance > 0 else solid.right)
            body = player.hitbox


def _move_y(
    player: Player,
    distance: float,
    solids: Sequence[pygame.Rect],
    platforms: Sequence[pygame.Rect],
) -> None:
    # A step moves at most 3 px, so nothing thicker than that can be skipped.
    old_bottom = player.y + HEIGHT
    player.y += distance
    player.on_ground = False
    body = player.hitbox
    landing = [
        p
        for p in platforms
        if distance > 0
        and old_bottom <= p.top < player.y + HEIGHT
        and body.left < p.right
        and body.right > p.left
    ]
    for rect in [*(s for s in solids if body.colliderect(s)), *landing]:
        if distance > 0:
            player.y = min(player.y, float(rect.top - HEIGHT))
            player.on_ground = True
        else:
            player.y = max(player.y, float(rect.bottom))
        player.vy = 0.0
