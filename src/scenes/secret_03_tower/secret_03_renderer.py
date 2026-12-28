"""
Secret 3 renderer: the inside of a stone tower in geometric shapes.

Back to front: brickwork and windows, walls and ledges, enemies and hearts, the
boss with its warnings, the player and sword, falling rocks, effects and HUD.
World y becomes screen y by subtracting the camera.
"""
import math

import pygame

from src.core.constants import INTERNAL_HEIGHT, INTERNAL_WIDTH
from src.entities.secret_03_tower import secret_03_layout as layout
from src.entities.secret_03_tower.secret_03_player import DOWN, HEIGHT, UP, WIDTH
from src.scenes.secret_03_tower.secret_03_boss_renderer import draw_boss
from src.scenes.secret_03_tower.secret_03_hud import draw_hud, draw_victory, heart_points
from src.shared.render import gfx
from src.shared.ui.text_renderer import TextRenderer

MORTAR = (25, 23, 36)
BRICK = (36, 33, 50)
COURSE = 16  # height of a brick row; the pattern repeats every two rows
WINDOW_SPACING = 250


def _bricks(target):
    """Opaque brickwork one pattern taller than the screen, so it can scroll."""
    layer = gfx.layer(target, (INTERNAL_WIDTH, INTERNAL_HEIGHT + 2 * COURSE))
    layer.fill(MORTAR)
    for row in range((INTERNAL_HEIGHT + 2 * COURSE) // COURSE):
        for x in range(-(row % 2) * 24, INTERNAL_WIDTH, 48):
            gfx.rect(layer, BRICK, (x + 1, row * COURSE + 1, 46, COURSE - 2))
    return layer


def draw_windows(surface, camera_y: float, ox: int, oy: int) -> None:
    """Arched windows to the night, a fixed set per height of the tower."""
    for index in range(layout.WORLD_HEIGHT // WINDOW_SPACING + 1):
        top = index * WINDOW_SPACING + 70 - camera_y
        if not -90 < top < INTERNAL_HEIGHT:
            continue
        x = (120, 470, 300)[index % 3] + ox
        top += oy
        gfx.circle(surface, (62, 56, 80), (x + 18, top + 18), 22)
        gfx.rect(surface, (62, 56, 80), (x - 4, top + 18, 44, 52))
        gfx.circle(surface, (20, 30, 62), (x + 18, top + 18), 17)
        gfx.rect(surface, (20, 30, 62), (x + 1, top + 18, 34, 48))
        for star in ((8, 20), (25, 34), (14, 52)):
            gfx.rect(surface, (150, 165, 210), (x + star[0], top + star[1], 2, 2))
        gfx.line(surface, (62, 56, 80), (x + 18, top), (x + 18, top + 66), 2)
        gfx.line(surface, (62, 56, 80), (x, top + 36), (x + 36, top + 36), 2)


def draw_walls(surface, camera_y: float, ox: int, oy: int) -> None:
    for wall in layout.WALLS:
        x = wall.x + ox
        gfx.rect(surface, (70, 64, 82), (x, 0, wall.width, INTERNAL_HEIGHT))
        first = -int(camera_y % 24)
        for y in range(first - 24, INTERNAL_HEIGHT + 24, 24):
            gfx.rect(surface, (90, 82, 102), (x + 2, y + oy + 2, wall.width - 4, 20))
            gfx.line(surface, (120, 110, 132), (x + 2, y + oy + 2), (x + wall.width - 3, y + oy + 2))


def draw_ledges(surface, platforms, camera_y: float, ox: int, oy: int) -> None:
    for rect in (*layout.PLATFORMS, layout.ARENA_FLOOR, layout.FLOOR):
        top = rect.top - camera_y + oy
        if not -12 < top < INTERNAL_HEIGHT:
            continue
        x = rect.x + ox
        if rect is layout.FLOOR or rect is layout.ARENA_FLOOR:
            depth = INTERNAL_HEIGHT - top if rect is layout.FLOOR else 14
            gfx.rect(surface, (104, 92, 88), (x, top, rect.width, depth))
            for seam in range(20, rect.width, 40):
                gfx.line(surface, (66, 56, 58), (x + seam, top + 3), (x + seam, top + 13), 2)
        else:
            gfx.rect(surface, (146, 104, 66), (x, top, rect.width, rect.height))
            for bracket in (x + 6, x + rect.width - 6):
                gfx.polygon(
                    surface, (90, 66, 50),
                    [(bracket - 4, top + 8), (bracket + 4, top + 8), (bracket, top + 15)],
                )
        gfx.line(surface, (245, 212, 148), (x, top + 1), (x + rect.width - 1, top + 1), 2)


def draw_sentinel(surface, x: float, y: float, facing: int, now: float) -> None:
    """A squat red idol with two horns and one lantern eye."""
    body = [(x - 8, y + 9), (x - 6, y - 5), (x + 6, y - 5), (x + 8, y + 9)]
    gfx.polygon(surface, (196, 62, 74), body)
    gfx.polygon(surface, (255, 165, 150), body, 1)
    for side in (-1, 1):
        gfx.polygon(
            surface, (232, 214, 190),
            [(x + side * 6, y - 5), (x + side * 9, y - 11), (x + side * 2, y - 5)],
        )
    glow = 3 + math.sin(now * 5) * 0.5
    gfx.circle(surface, (255, 226, 90), (x + facing * 2, y), glow)
    gfx.circle(surface, (60, 20, 20), (x + facing * 3, y), 1)


def draw_flyer(surface, x: float, y: float, now: float) -> None:
    """A violet crystal with two shard wings."""
    flap = math.sin(now * 12) * 4
    for side in (-1, 1):
        wing = [(x + side * 4, y - 1), (x + side * 12, y - 5 + flap), (x + side * 8, y + 4)]
        gfx.polygon(surface, (130, 225, 215), wing)
    body = [(x, y - 8), (x + 6, y), (x, y + 8), (x - 6, y)]
    gfx.polygon(surface, (182, 96, 224), body)
    gfx.polygon(surface, (240, 205, 255), body, 1)
    gfx.circle(surface, (255, 255, 255), (x, y - 1), 2)


def draw_debris(surface, debris, camera_y: float, now: float, ox: int, oy: int) -> None:
    for rock in debris:
        x = rock.x + ox
        if rock.warning_steps:  # announced at the top of its column, below the HUD
            color = (255, 210, 80) if int(now * 8) % 2 else (255, 110, 70)
            for y in range(50, INTERNAL_HEIGHT, 24):
                gfx.line(surface, (120, 80, 60), (x, y), (x, y + 8))
            gfx.polygon(surface, color, [(x - 10, 24), (x + 10, 24), (x, 44)])
            gfx.rect(surface, (40, 20, 20), (x - 1.5, 27, 3, 8))
            gfx.rect(surface, (40, 20, 20), (x - 1.5, 37, 3, 3))
            continue
        y = rock.y - camera_y + oy
        points = [(x - 8, y - 2), (x - 3, y - 8), (x + 6, y - 6), (x + 8, y + 3), (x + 1, y + 8), (x - 6, y + 6)]
        gfx.polygon(surface, (165, 150, 140), points)
        gfx.polygon(surface, (240, 225, 205), points, 1)
        gfx.lines(surface, (85, 72, 68), False, [(x - 2, y - 6), (x + 1, y), (x - 3, y + 5)])


def draw_player(surface, player, ox: float, oy: float) -> None:
    """A small swordsman in a teal coat with a white plume."""
    facing = player.facing
    cx = player.x + WIDTH / 2 + ox
    feet = player.y + HEIGHT + oy
    top = feet - HEIGHT
    gfx.rect(surface, (30, 30, 44), (cx - 5, feet - 5, 4, 5))
    gfx.rect(surface, (30, 30, 44), (cx + 1, feet - 5, 4, 5))
    coat = [(cx - 5, top + 9), (cx + 5, top + 9), (cx + 7, feet - 4), (cx - 7, feet - 4)]
    gfx.polygon(surface, (46, 186, 170), coat)
    gfx.polygon(surface, (215, 255, 245), coat, 1)
    gfx.line(surface, (250, 205, 80), (cx - 5, top + 14), (cx + 5, top + 14), 2)
    gfx.circle(surface, (232, 190, 148), (cx, top + 5), 5)
    gfx.rect(surface, (200, 210, 225), (cx - 5, top - 0.5, 10, 4), border_radius=2)
    gfx.polygon(
        surface, (245, 245, 250),
        [(cx, top), (cx - facing * 9, top - 2), (cx - facing * 4, top + 3)],
    )
    gfx.rect(surface, (25, 25, 35), (cx + facing * 2 - 1, top + 4, 2, 2))
    if not player.sword_active:  # blade carried at the hip
        gfx.line(surface, (225, 232, 245), (cx + facing * 4, top + 14), (cx + facing * 10, top + 19), 2)


def draw_sword(surface, player, ox: float, oy: float) -> None:
    """The swing: a crescent and a blade filling exactly the area that hits."""
    area = player.sword_hitbox
    if area is None:
        return
    area = area.move(ox, oy)

    def at(along: float, across: float) -> tuple[float, float]:
        """`along` goes from the player outwards, `across` sweeps the blade."""
        if player.attack_dir == UP:
            return area.left + across * area.width, area.bottom - along * area.height
        if player.attack_dir == DOWN:
            return area.left + across * area.width, area.top + along * area.height
        x = area.left + along * area.width if player.facing > 0 else area.right - along * area.width
        return x, area.top + across * area.height

    crescent = [(0.3, 0.0), (0.8, 0.12), (1.0, 0.5), (0.8, 0.88), (0.3, 1.0), (0.65, 0.5)]
    gfx.polygon(surface, (190, 232, 255), [at(*p) for p in crescent])
    gfx.polygon(surface, (255, 255, 255), [at(*p) for p in crescent], 1)
    gfx.line(surface, (255, 255, 255), at(0.0, 0.5), at(0.95, 0.5), 2)
    gfx.line(surface, (250, 205, 80), at(0.15, 0.3), at(0.15, 0.7), 2)


class TowerRenderer:
    """Draws the scene, caching the brickwork."""

    def __init__(self) -> None:
        self._bricks = None

    def draw(self, surface: pygame.Surface, stage) -> None:
        session = stage.session
        now = stage.time
        camera_y = session.camera_y
        ox, oy = stage.shake.get_offset()
        if self._bricks is None or gfx.scale_of(self._bricks) != gfx.scale_of(surface):
            self._bricks = _bricks(surface)

        surface.blit(self._bricks, (0, -(camera_y % (2 * COURSE))))
        draw_windows(surface, camera_y, ox, oy)
        draw_walls(surface, camera_y, ox, oy)
        draw_ledges(surface, session.platforms, camera_y, ox, oy)

        sy = oy - camera_y
        player = session.player
        for sentinel in session.sentinels:
            facing = 1 if player.x > sentinel.x else -1
            draw_sentinel(surface, sentinel.x + ox, sentinel.y + sy, facing, now)
        for flyer in session.flyers:
            draw_flyer(surface, flyer.x + ox, flyer.y + sy, now)
        for heart in session.hearts:
            points = heart_points(heart.x + ox, heart.y + sy + math.sin(now * 4), 13)
            gfx.polygon(surface, (240, 70, 105), points)
            gfx.polygon(surface, (255, 210, 220), points, 1)

        if session.in_arena:
            draw_boss(surface, session.boss, now, ox, sy, stage.protected_time > 0)

        # Blinks while invulnerable.
        if not session.invulnerable_steps or session.invulnerable_steps // 8 % 2 == 0 or session.victory:
            draw_player(surface, player, ox, sy)
        draw_sword(surface, player, ox, sy)
        draw_debris(surface, session.debris, camera_y, now, ox, oy)
        stage.particles.draw(surface, ox, int(sy))

        draw_hud(surface, session)
        if stage.banner_time and not session.victory:
            draw_banner(surface, stage.banner)
        if session.victory:
            draw_victory(
                surface, stage.game_state.seals_collected, stage.game_state.TOTAL_SEALS,
                stage.won_time >= stage.CONFIRM_DELAY,
            )


def draw_banner(surface, text: str) -> None:
    TextRenderer.draw_panel(surface, pygame.Rect(160, 28, 320, 24), bg_color=(18, 14, 28), border_width=1)
    TextRenderer.draw_text(surface, text, INTERNAL_WIDTH // 2, 40, size=18, align="center")
