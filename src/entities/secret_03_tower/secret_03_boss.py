"""Parts of the Secret 3 tower boss (state only, no rendering).

A stone colossus: a giant head and two detached hands. `x`/`y` are centers in
world coordinates. A part moves in a straight line during each timed phase.
"""
from dataclasses import dataclass

import pygame

HEAD_SIZE = (112, 80)
HAND_SIZE = (56, 32)
HEAD_HP = 22  # open on every dive: less than this and a clock alone can win
HAND_HP = 6
HEAD_HOME = (320.0, 110.0)
HAND_HOMES = (("left_hand", 150.0, 160.0), ("right_hand", 490.0, 160.0))

# Phases: warn (announced, harmless), strike (hurts), rest (on the floor, open),
# return (going home), then idle. A strike that touches the player skips the rest.
# The laser of a lone hand: warn (aiming), lock (the aim stands still), strike
# (the ray), drop (harmless, to the floor), then rest and return as above.
# A beaten hand is "destroyed" for a while, then "reviving" (announced, at home,
# harmless and out of the fight) and idle again. A beaten head stays "destroyed".
IDLE, WARN, STRIKE, REST, RETURN = "idle", "warn", "strike", "rest", "return"
LOCK, DROP = "lock", "drop"
DESTROYED, REVIVING = "destroyed", "reviving"

SHOT_SIZE = (12, 12)
STRAIGHT, HOMING = "straight", "homing"  # shot kinds


@dataclass(eq=False)
class BossPart:
    name: str  # "head", "left_hand" or "right_hand"
    x: float
    y: float
    width: int
    height: int
    hp: int
    max_hp: int = 0  # full health: halved each time a hand comes back
    phase: str = IDLE
    attack: str = ""  # "slam", "sweep" or "laser" (hands), "dive" (head)
    target: float = 0.0  # column a slam or dive falls on; where a sweep ends
    direction: int = 1  # of a sweep
    steps_left: int = 0
    connected: bool = False  # this attack hit the player: the sword cannot reach it
    flash_steps: int = 0  # just took damage
    velocity: tuple[float, float] = (0.0, 0.0)  # px per step

    @property
    def rect(self) -> pygame.FRect:
        return pygame.FRect(
            self.x - self.width / 2, self.y - self.height / 2, self.width, self.height
        )

    @property
    def alive(self) -> bool:
        return self.hp > 0

    def begin(self, phase: str, steps: int = 0, to: tuple[float, float] | None = None) -> None:
        """Starts a phase of `steps` steps, travelling to `to` (or holding still)."""
        self.phase = phase
        self.steps_left = steps
        self.velocity = (
            ((to[0] - self.x) / steps, (to[1] - self.y) / steps) if to else (0.0, 0.0)
        )

    def advance(self) -> bool:
        """One step of the current phase; True when it ends."""
        self.x += self.velocity[0]
        self.y += self.velocity[1]
        self.steps_left -= 1
        return self.steps_left <= 0


@dataclass(eq=False)
class Shot:
    """A shot of the head. x/y are its center, velocity is in px per step."""

    kind: str  # STRAIGHT or HOMING
    x: float
    y: float
    vx: float
    vy: float
    homing_steps: int = 0  # steps it still follows the player; then it flies straight
    life_steps: int = 0  # steps left before it fades

    @property
    def rect(self) -> pygame.FRect:
        width, height = SHOT_SIZE
        return pygame.FRect(self.x - width / 2, self.y - height / 2, width, height)


def new_head() -> BossPart:
    return BossPart("head", *HEAD_HOME, *HEAD_SIZE, HEAD_HP, HEAD_HP)


def new_hands() -> list[BossPart]:
    return [
        BossPart(name, x, y, *HAND_SIZE, HAND_HP, HAND_HP) for name, x, y in HAND_HOMES
    ]
