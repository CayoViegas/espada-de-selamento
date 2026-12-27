"""
Secret 1 renderer: a dark sewer in geometric shapes.

Order matters for legibility: bricks and pipes, then the darkness with its hole
around the player, and only then what must be readable anywhere (ledge rims,
platforms, hazards, crystals, exits, sewage and the player).
"""
import math
import random

import pygame

from src.core.constants import INTERNAL_HEIGHT, INTERNAL_WIDTH
from src.entities.secret_01_sewers.secret_01_player import HEIGHT, WIDTH
from src.entities.secret_01_sewers.secret_01_rooms import COLS, ROWS, TILE
from src.scenes.secret_01_sewers.secret_01_hud import draw_hud, draw_victory
from src.shared.render import gfx

DASH_READY = (250, 125, 60)
DASH_SPENT = (85, 140, 205)
DARKNESS = 210  # alpha far from the player
LIGHT_INNER, LIGHT_OUTER = 55, 150


def _darkness(target):
    """Overlay twice the screen size, clear at its centre."""
    layer = gfx.layer(target, (INTERNAL_WIDTH * 2, INTERNAL_HEIGHT * 2), pygame.SRCALPHA)
    layer.fill((0, 0, 0, DARKNESS))
    center = (INTERNAL_WIDTH, INTERNAL_HEIGHT)
    for radius in range(LIGHT_OUTER, LIGHT_INNER - 1, -5):
        fade = (radius - LIGHT_INNER) / (LIGHT_OUTER - LIGHT_INNER + 5)
        gfx.circle(layer, (0, 0, 0, int(DARKNESS * fade)), center, radius)
    return layer


def _background(target, rows, seed: int):
    """Opaque brickwork, pipes and walls of one room."""
    layer = gfx.layer(target, (INTERNAL_WIDTH, INTERNAL_HEIGHT))
    layer.fill((30, 42, 40))
    rng = random.Random(seed)
    for y in range(0, INTERNAL_HEIGHT, 12):
        gfx.line(layer, (20, 29, 29), (0, y), (INTERNAL_WIDTH, y))
        for x in range((y // 12 % 2) * 16, INTERNAL_WIDTH, 32):
            gfx.line(layer, (20, 29, 29), (x, y), (x, y + 11))
    for _ in range(3):
        x = rng.randrange(60, 580)
        gfx.rect(layer, (44, 60, 54), (x, 0, 14, INTERNAL_HEIGHT))
        gfx.line(layer, (62, 82, 72), (x + 3, 0), (x + 3, INTERNAL_HEIGHT), 2)
        for y in range(rng.randrange(20, 80), INTERNAL_HEIGHT, 90):
            gfx.rect(layer, (70, 66, 50), (x - 3, y, 20, 6))
    pipe_y = rng.randrange(60, 200)
    gfx.rect(layer, (52, 52, 40), (0, pipe_y, INTERNAL_WIDTH, 10))
    for _ in range(4):  # round outfalls
        center = (rng.randrange(40, 600), rng.randrange(50, 300))
        gfx.circle(layer, (60, 72, 66), center, 17)
        gfx.circle(layer, (8, 12, 12), center, 13)
        gfx.line(layer, (52, 112, 62), (center[0], center[1] + 9), (center[0], center[1] + 40), 3)

    for row, line in enumerate(rows):
        for col, value in enumerate(line):
            if value != "#":
                continue
            x, y = col * TILE, row * TILE
            gfx.rect(layer, (66, 82, 74), (x, y, TILE, TILE))
            gfx.rect(layer, (42, 54, 50), (x, y, TILE, TILE), 1)
            gfx.line(layer, (42, 54, 50), (x + (row % 2) * 8 + 6, y), (x + (row % 2) * 8 + 6, y + 9))
            gfx.line(layer, (42, 54, 50), (x, y + 10), (x + TILE - 1, y + 10))
    return layer


def _rims(rows) -> list[tuple[tuple[int, int, int], tuple[int, int], tuple[int, int]]]:
    """(colour, start, end) of every wall edge facing open air; floors are brightest."""
    rims = []
    for row, line in enumerate(rows):
        for col, value in enumerate(line):
            if value != "#":
                continue
            x, y = col * TILE, row * TILE
            if row and rows[row - 1][col] != "#":
                rims.append(((135, 190, 120), (x, y + 1), (x + TILE - 1, y + 1)))
            if row < ROWS - 1 and rows[row + 1][col] != "#":
                rims.append(((90, 125, 112), (x, y + TILE - 1), (x + TILE - 1, y + TILE - 1)))
            if col and line[col - 1] != "#":
                rims.append(((95, 140, 122), (x, y), (x, y + TILE - 1)))
            if col < COLS - 1 and line[col + 1] != "#":
                rims.append(((95, 140, 122), (x + TILE - 1, y), (x + TILE - 1, y + TILE - 1)))
    return rims


def draw_spikes(surface, spikes, ox: int, oy: int) -> None:
    for hitbox, direction in spikes:
        x = hitbox.centerx // TILE * TILE + ox
        y = hitbox.centery // TILE * TILE + oy
        for start in (0, 7, 14):
            # Triangle pointing up inside the tile, then turned to `direction`.
            points = [(start, 20), (start + 3, 9), (start + 6, 20)]
            if direction == "v":
                points = [(px, 20 - py) for px, py in points]
            elif direction == "<":
                points = [(py, px) for px, py in points]
            elif direction == ">":
                points = [(20 - py, px) for px, py in points]
            points = [(x + px, y + py) for px, py in points]
            gfx.polygon(surface, (225, 205, 180), points)
            gfx.polygon(surface, (170, 80, 55), points, 1)


def draw_water(surface, water, now: float, ox: int, oy: int) -> None:
    tops = {rect.topleft for rect in water}
    for rect in water:
        x, y = rect.x + ox, rect.y + oy
        if (rect.x, rect.y - TILE) in tops:  # deeper water: no surface line
            gfx.rect(surface, (55, 150, 50), (x, y - 6, TILE, TILE))
            continue
        gfx.rect(surface, (65, 170, 55), (x, y, TILE, rect.height))
        wave = math.sin(now * 3 + rect.x * 0.15) * 1.5
        gfx.line(surface, (190, 255, 110), (x, y + wave), (x + TILE - 1, y - wave), 2)
        bubble = (now * 0.7 + rect.x * 0.013) % 1.0
        gfx.circle(surface, (170, 240, 100), (x + 10, y + 12 - bubble * 8), 2)


def draw_crumbles(surface, crumbles, now: float, ox: int, oy: int) -> None:
    for crumble in crumbles:
        rect = crumble.rect.move(ox, oy)
        if crumble.gone:
            for x in range(rect.left + 3, rect.right, 10):
                gfx.line(surface, (95, 75, 50), (x, rect.top + 1), (x + 3, rect.top + 1))
            continue
        if crumble.shaking:
            rect.x += 1 if int(now * 40) % 2 else -1
        gfx.rect(surface, (150, 105, 55), (rect.x, rect.y, rect.width, 14))
        gfx.line(surface, (240, 190, 100), (rect.left, rect.top + 1), (rect.right - 1, rect.top + 1), 2)
        for x in range(rect.left, rect.right, TILE):
            gfx.lines(surface, (60, 40, 25), False, [(x + 6, rect.y + 2), (x + 11, rect.y + 7), (x + 8, rect.y + 13)])
            gfx.rect(surface, (60, 40, 25), (x, rect.y, TILE, 14), 1)


def draw_crystals(surface, crystals, now: float, ox: int, oy: int) -> None:
    for crystal in crystals:
        cx, cy = crystal.rect.centerx + ox, crystal.rect.centery + oy
        if crystal.active:
            cy += math.sin(now * 4) * 2
        points = [(cx, cy - 9), (cx + 7, cy), (cx, cy + 9), (cx - 7, cy)]
        if not crystal.active:
            gfx.polygon(surface, (70, 115, 130), points, 1)
            continue
        gfx.circle(surface, (50, 120, 140), (cx, cy), 12, 1)
        gfx.polygon(surface, (90, 230, 250), points)
        gfx.polygon(surface, (235, 255, 255), points, 1)
        gfx.line(surface, (235, 255, 255), (cx - 3, cy), (cx, cy - 5), 1)


def draw_exits(surface, exits, now: float, ox: int, oy: int) -> None:
    glow = int(20 * math.sin(now * 3))
    for rect in exits:
        rect = rect.move(ox, oy)
        gfx.rect(surface, (225 + glow, 175 + glow, 80), rect)
        gfx.rect(surface, (255, 235, 170), rect.inflate(-10, 0))


def draw_sewage(surface, surface_y: float, now: float) -> None:
    if surface_y >= INTERNAL_HEIGHT:
        return
    gfx.rect(surface, (78, 105, 35), (0, surface_y, INTERNAL_WIDTH, INTERNAL_HEIGHT - surface_y))
    crest = [(x, surface_y + math.sin(now * 4 + x * 0.06) * 2) for x in range(0, INTERNAL_WIDTH + 16, 16)]
    gfx.lines(surface, (205, 240, 90), False, crest, 3)
    for i in range(16):
        depth = (INTERNAL_HEIGHT - surface_y) * ((i * 0.37 - now * 0.2) % 1.0)
        gfx.circle(surface, (150, 185, 60), (i * 41 + 12, surface_y + depth), 2 + i % 3)


def draw_player(surface, player, land: bool, ox: int, oy: int) -> None:
    """A small hooded figure; the hood and scarf show whether the dash is ready."""
    color = DASH_READY if player.can_dash else DASH_SPENT
    facing = player.facing
    cx = player.x + WIDTH / 2 + ox
    feet = player.y + HEIGHT + oy
    half, height = (WIDTH / 2 + 2, HEIGHT - 3) if land else (WIDTH / 2, HEIGHT)
    top = feet - height

    sway = max(-3.0, min(3.0, player.vy * 0.015))
    neck = top + height * 0.5
    gfx.polygon(surface, color, [(cx, neck - 1), (cx - facing * 13, neck - 2 - sway), (cx, neck + 3)])
    gfx.rect(surface, color, (cx - half, top + height * 0.45, half * 2, height * 0.55 - 1), border_radius=2)
    gfx.rect(surface, (35, 45, 50), (cx - half + 1, feet - 2, 3, 2))
    gfx.rect(surface, (35, 45, 50), (cx + half - 4, feet - 2, 3, 2))
    gfx.circle(surface, color, (cx, top + 5), 5.5)
    gfx.circle(surface, (25, 28, 36), (cx + facing * 1.5, top + 5.5), 3.5)
    gfx.circle(surface, (255, 250, 220), (cx + facing * 3, top + 5), 1)


class SewerRenderer:
    """Draws the scene, caching the art that does not change within a room."""

    def __init__(self) -> None:
        self._dark = None
        self._room = None
        self._background = None
        self._rims = []

    def _prepare(self, surface, session) -> None:
        scale = gfx.scale_of(surface)
        if self._dark is None or gfx.scale_of(self._dark) != scale:
            self._dark = _darkness(surface)
            self._room = None
        if self._room is not session.room:
            self._room = session.room
            self._background = _background(surface, session.room.rows, session.room_index)
            self._rims = _rims(session.room.rows)

    def draw(self, surface: pygame.Surface, stage) -> None:
        session = stage.session
        player = session.player
        now = stage.time
        ox, oy = stage.shake.get_offset()
        self._prepare(surface, session)

        surface.blit(self._background, (ox, oy))
        light = (player.x + WIDTH / 2 + ox, min(player.y, INTERNAL_HEIGHT) + HEIGHT / 2 + oy)
        surface.blit(self._dark, (light[0] - INTERNAL_WIDTH, light[1] - INTERNAL_HEIGHT))

        for color, start, end in self._rims:
            gfx.line(surface, color, (start[0] + ox, start[1] + oy), (end[0] + ox, end[1] + oy), 2)
        draw_exits(surface, session.exits, now, ox, oy)
        draw_crumbles(surface, session.crumbles, now, ox, oy)
        draw_spikes(surface, session.spikes, ox, oy)
        draw_water(surface, session.water, now, ox, oy)
        draw_crystals(surface, session.crystals, now, ox, oy)

        for x, y, left in stage.trail:
            shrink = 6 * (1 - left / stage.TRAIL_TIME)
            gfx.rect(
                surface, (185, 110, 80), (x + ox + shrink / 2, y + oy + shrink / 2, WIDTH - shrink, HEIGHT - shrink), 1
            )
        stage.particles.draw(surface, ox, oy)
        if session.dead:
            radius = 6 + stage.death_time * 80
            gfx.circle(surface, (240, 110, 90), (light[0], min(light[1], 350)), radius, 2)
        else:
            draw_player(surface, player, stage.land_time > 0, ox, oy)
            if stage.spawn_time:
                gfx.circle(surface, (210, 240, 220), light, 6 + stage.spawn_time * 90, 1)
        if session.sewage_y is not None:
            draw_sewage(surface, session.sewage_y + oy, now)

        draw_hud(surface, session.room_index + 1, len(session.rooms), session.room.name, session.deaths)
        if session.completed:
            draw_victory(surface, session.deaths, stage.won_time >= stage.CONFIRM_DELAY)
