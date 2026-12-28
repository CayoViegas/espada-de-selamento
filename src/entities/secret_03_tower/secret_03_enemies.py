"""Climb threats and pickups of the Secret 3 tower (state only, no rendering).

`x`/`y` are centers in world coordinates. Enemies are wider than the player, so one
that touches the player always sticks out on a side the sword can reach.
"""
import math
from dataclasses import dataclass

import pygame

SENTINEL_SIZE = (16, 18)
FLYER_SIZE = (18, 14)
DEBRIS_SIZE = (16, 16)
HEART_SIZE = (12, 12)

FLYER_PACE = 1.1  # radians per second along the patrol
FLYER_BOB = 8.0


def _centered(x: float, y: float, size: tuple[int, int]) -> pygame.FRect:
    return pygame.FRect(x - size[0] / 2, y - size[1] / 2, *size)


@dataclass(eq=False)
class Sentinel:
    """Stands still on a platform."""

    x: float
    y: float

    @property
    def rect(self) -> pygame.FRect:
        return _centered(self.x, self.y, SENTINEL_SIZE)


@dataclass(eq=False)
class Flyer:
    """Patrols sideways around its home, bobbing."""

    home_x: float
    home_y: float
    half_range: float
    phase: float
    x: float = 0.0
    y: float = 0.0

    def __post_init__(self) -> None:
        self.move(0.0)

    def move(self, seconds: float) -> None:
        angle = seconds * FLYER_PACE + self.phase
        self.x = self.home_x + self.half_range * math.sin(angle)
        self.y = self.home_y + FLYER_BOB * math.sin(angle * 4)

    @property
    def rect(self) -> pygame.FRect:
        return _centered(self.x, self.y, FLYER_SIZE)


@dataclass(eq=False)
class Debris:
    """A falling rock. While `warning_steps` > 0 it is only announced at column x."""

    x: float
    warning_steps: int
    y: float = 0.0

    @property
    def rect(self) -> pygame.FRect:
        return _centered(self.x, self.y, DEBRIS_SIZE)


@dataclass(eq=False)
class Heart:
    x: float
    y: float

    @property
    def rect(self) -> pygame.FRect:
        return _centered(self.x, self.y, HEART_SIZE)
