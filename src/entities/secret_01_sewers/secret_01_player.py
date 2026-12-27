"""Player state and per-step commands for the Secret 1 platformer (no rendering, no input)."""
from dataclasses import dataclass

import pygame

WIDTH = 12
HEIGHT = 16


@dataclass(frozen=True)
class Commands:
    """Input of one physics step.

    move_x/move_y are -1, 0 or 1 (move_y -1 is up and only aims the dash).
    The *_pressed flags are True only on the step where the key goes down.
    """

    move_x: int = 0
    move_y: int = 0
    jump_pressed: bool = False
    jump_held: bool = False
    dash_pressed: bool = False


def command_steps(
    steps: int,
    *,
    move_x: int = 0,
    move_y: int = 0,
    jump: bool = False,
    hold_jump: bool = False,
    dash: bool = False,
) -> list[Commands]:
    """Commands for `steps` consecutive steps, to script the player.

    `jump` presses on the first step and holds for all of them; `hold_jump` keeps
    holding a jump pressed earlier; `dash` presses on the first step.
    """
    return [
        Commands(move_x, move_y, jump and i == 0, jump or hold_jump, dash and i == 0)
        for i in range(steps)
    ]


@dataclass
class Player:
    """Player state. x/y are the top-left of the hitbox in logical pixels."""

    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    facing: int = 1
    on_ground: bool = False
    wall_dir: int = 0  # -1 wall on the left, 1 on the right, 0 none
    can_dash: bool = True  # set True to recharge (floor, crystals)
    jumping: bool = False  # rising from a jump, so releasing the key cuts it
    dash_steps: int = 0  # steps left in the current dash
    dash_x: float = 0.0
    dash_y: float = 0.0
    coyote_steps: int = 0
    buffer_steps: int = 0
    lock_steps: int = 0  # horizontal input ignored after a wall jump

    @property
    def hitbox(self) -> pygame.FRect:
        return pygame.FRect(self.x, self.y, WIDTH, HEIGHT)
