"""Player state, commands and sword of the Secret 3 tower stage (no rendering, no input)."""
from collections.abc import Hashable
from dataclasses import dataclass, field

import pygame

WIDTH = 14
HEIGHT = 22

SIDE, UP, DOWN = "side", "up", "down"
SIDE_REACH = (28, 16)  # width, height of each sword area, logical px
UP_REACH = (24, 26)
DOWN_REACH = (24, 22)


@dataclass(frozen=True)
class Commands:
    """Keys held during one step; jump and attack act when they go down."""

    left: bool = False
    right: bool = False
    up: bool = False
    down: bool = False
    jump: bool = False
    attack: bool = False


@dataclass
class Player:
    """Player state. x/y are the top-left of the hitbox in logical pixels."""

    x: float
    y: float
    vy: float = 0.0
    facing: int = 1
    on_ground: bool = False
    coyote_steps: int = 0
    buffer_steps: int = 0
    attack_steps: int = 0  # steps left in the current swing, recovery included
    attack_dir: str = SIDE
    jump_was_held: bool = False
    attack_was_held: bool = False
    struck: set[Hashable] = field(default_factory=set)  # targets hit by this swing
    sword_active: bool = False

    @property
    def hitbox(self) -> pygame.FRect:
        return pygame.FRect(self.x, self.y, WIDTH, HEIGHT)

    @property
    def sword_hitbox(self) -> pygame.FRect | None:
        """Area the blade covers right now, or None."""
        if not self.sword_active:
            return None
        body = self.hitbox
        if self.attack_dir == UP:
            area = pygame.FRect((0, 0), UP_REACH)
            area.midbottom = body.midtop
        elif self.attack_dir == DOWN:
            area = pygame.FRect((0, 0), DOWN_REACH)
            area.midtop = body.midbottom
        else:
            area = pygame.FRect((0, 0), SIDE_REACH)
            if self.facing > 0:
                area.midleft = body.midright
            else:
                area.midright = body.midleft
        return area

    def strike(self, target: Hashable, rect: pygame.Rect | pygame.FRect) -> bool:
        """True the first time in a swing that the blade touches `target`."""
        area = self.sword_hitbox
        if area is None or target in self.struck or not area.colliderect(rect):
            return False
        self.struck.add(target)
        return True
