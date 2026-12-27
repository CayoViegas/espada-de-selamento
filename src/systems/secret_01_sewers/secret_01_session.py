"""Rules of the Secret 1 stage: hazards, crystals, crumbling platforms, sewage,
death/respawn and room progression. Deterministic and display-free.

API for the scene:
- `session = Session()` starts at room 0 (`Session(index)` for a given room).
- `events = session.step(commands)` advances exactly `DT` (1/120 s); the scene
  accumulates frame time and calls it once per DT, passing the `*_pressed` flags
  only to the first step after the key goes down. Events (strings): "dash",
  "land", "crystal", "crumbled", "died", "respawned", "room" (next room loaded),
  "completed".
- `session.restart_room()` for the R key (does not count a death).
- State to draw: `room` (name, number of `room_index + 1`), `walls`, `spikes`
  (list of (hitbox, direction "^v<>")), `water`, `exits` (rects);
  `crystals` (`.rect`, `.active`), `crumbles` (`.rect`, `.gone`, `.shaking`),
  `sewage_y` (surface height, None in rooms without it), `player`
  (`.hitbox`, `.facing`, `.can_dash`, `.dash_steps`), `dead` (True during the
  respawn pause, `player` stays where it died), `deaths`, `completed`.

All rects are `pygame.Rect` in logical 640x360 coordinates.
"""
from dataclasses import dataclass

import pygame

from src.entities.secret_01_sewers.secret_01_player import HEIGHT, WIDTH, Commands, Player
from src.entities.secret_01_sewers.secret_01_rooms import ROOMS, TILE
from src.systems.secret_01_sewers.secret_01_physics import DT, WALL_REACH, step

DEATH_TIME = 0.5  # s between dying and reappearing
CRUMBLE_TIME = 0.6  # s from first touch to collapse
CRYSTAL_RESPAWN_TIME = 2.5
SCREEN_HEIGHT = 360

# Hazard hitboxes (inside the tile), smaller than the drawn tile to be fair.
SPIKE_BOXES = {
    "^": (2, 12, 16, 8),
    "v": (2, 0, 16, 8),
    "<": (12, 2, 8, 16),
    ">": (0, 2, 8, 16),
}
WATER_BOX = (0, 6, 20, 14)
CRYSTAL_BOX = (-2, -2, 24, 24)


@dataclass
class Crystal:
    rect: pygame.Rect
    respawn_steps: int = 0

    @property
    def active(self) -> bool:
        return not self.respawn_steps


@dataclass
class Crumble:
    rect: pygame.Rect
    steps_left: int | None = None  # None until touched; 0 once collapsed

    @property
    def shaking(self) -> bool:
        return bool(self.steps_left)

    @property
    def gone(self) -> bool:
        return self.steps_left == 0


def _runs(rows: tuple[str, ...], char: str) -> list[pygame.Rect]:
    """One rect per horizontal run of `char`."""
    rects = []
    for row, line in enumerate(rows):
        start = None
        for col, value in enumerate(line + " "):
            if value == char:
                start = col if start is None else start
            elif start is not None:
                rects.append(pygame.Rect(start * TILE, row * TILE, (col - start) * TILE, TILE))
                start = None
    return rects


def _tiles(rows: tuple[str, ...], chars: str):
    for row, line in enumerate(rows):
        for col, value in enumerate(line):
            if value in chars:
                yield value, col * TILE, row * TILE


class Session:
    """One attempt at the stage, from a room to completion."""

    def __init__(self, room_index: int = 0, rooms=ROOMS) -> None:
        self.rooms = rooms
        self.room_index = room_index
        self.deaths = 0
        self.completed = False
        self.restart_room()

    def restart_room(self) -> None:
        """Puts the current room back as it was, with the player at its start."""
        self.room = self.rooms[self.room_index]
        rows = self.room.rows
        self.walls = _runs(rows, "#")
        self.water = [
            pygame.Rect(x + WATER_BOX[0], y + WATER_BOX[1], *WATER_BOX[2:])
            for _, x, y in _tiles(rows, "~")
        ]
        self.spikes = []
        for char, x, y in _tiles(rows, "^v<>"):
            dx, dy, w, h = SPIKE_BOXES[char]
            self.spikes.append((pygame.Rect(x + dx, y + dy, w, h), char))
        self.exits = [pygame.Rect(x, y, TILE, TILE) for _, x, y in _tiles(rows, "E")]
        self.crystals = [
            Crystal(pygame.Rect(x + CRYSTAL_BOX[0], y + CRYSTAL_BOX[1], *CRYSTAL_BOX[2:]))
            for _, x, y in _tiles(rows, "*")
        ]
        self.crumbles = [Crumble(rect) for rect in _runs(rows, "=")]
        _, x, y = next(_tiles(rows, "P"))
        self.player = Player(float(x + (TILE - WIDTH) // 2), float(y + TILE - HEIGHT))
        self.sewage_y = float(SCREEN_HEIGHT) if self.room.rise_speed else None
        self._rise_delay_steps = round(self.room.rise_delay / DT)
        self._dead_steps = 0

    @property
    def dead(self) -> bool:
        return bool(self._dead_steps)

    @property
    def solids(self) -> list[pygame.Rect]:
        return self.walls + [c.rect for c in self.crumbles if not c.gone]

    def step(self, commands: Commands) -> list[str]:
        """Advances the stage by one fixed step and returns what happened."""
        if self.completed:
            return []
        if self._dead_steps:
            self._dead_steps -= 1
            if self._dead_steps:
                return []
            self.restart_room()
            return ["respawned"]

        player = self.player
        was_dashing, was_on_ground = player.dash_steps, player.on_ground
        step(player, commands, self.solids)
        events = []
        if player.dash_steps > was_dashing:
            events.append("dash")
        if player.on_ground and not was_on_ground:
            events.append("land")
        events += self._update_crumbles()
        events += self._update_crystals()
        if self.sewage_y is not None:
            if self._rise_delay_steps:
                self._rise_delay_steps -= 1
            else:
                self.sewage_y -= self.room.rise_speed * DT

        hitbox = player.hitbox
        if (
            player.y > SCREEN_HEIGHT
            or (self.sewage_y is not None and hitbox.bottom > self.sewage_y)
            or any(hitbox.colliderect(rect) for rect in self.water)
            or any(hitbox.colliderect(rect) for rect, _ in self.spikes)
        ):
            self.deaths += 1
            self._dead_steps = round(DEATH_TIME / DT)
            return events + ["died"]

        if any(hitbox.colliderect(rect) for rect in self.exits):
            if self.room_index + 1 == len(self.rooms):
                self.completed = True
                return events + ["completed"]
            self.room_index += 1
            self.restart_room()
            return events + ["room"]
        return events

    def _update_crumbles(self) -> list[str]:
        """Standing on or clinging to a platform starts its collapse."""
        events = []
        p = self.player
        feet = pygame.FRect(p.x, p.y, WIDTH, HEIGHT + 1)
        sides = pygame.FRect(p.x - WALL_REACH, p.y, WIDTH + 2 * WALL_REACH, HEIGHT)
        for crumble in self.crumbles:
            if crumble.gone:
                continue
            if crumble.steps_left is None:
                if feet.colliderect(crumble.rect) or sides.colliderect(crumble.rect):
                    crumble.steps_left = round(CRUMBLE_TIME / DT)
                continue
            crumble.steps_left -= 1
            if crumble.gone:
                events.append("crumbled")
        return events

    def _update_crystals(self) -> list[str]:
        events = []
        for crystal in self.crystals:
            if crystal.respawn_steps:
                crystal.respawn_steps -= 1
            elif not self.player.can_dash and self.player.hitbox.colliderect(crystal.rect):
                self.player.can_dash = True
                crystal.respawn_steps = round(CRYSTAL_RESPAWN_TIME / DT)
                events.append("crystal")
        return events
