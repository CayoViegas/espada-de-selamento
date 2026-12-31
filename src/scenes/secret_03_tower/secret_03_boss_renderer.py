"""
The Secret 3 boss: a stone colossus (a head with three crystals and two fists),
its announced attacks and its states.

Reading the colours: orange/red means "this is about to hurt", gold means "open
to the sword". The two shots have their own colours and shapes: an orange dart
flies straight, a magenta orb follows the player (who gets a reticle while one is
being charged). A fist coming back is violet. The laser of a lone fist is green: a thin dashed aim that follows the player, a solid
line once it stops, then the ray.
"""
import math

import pygame

from src.core.constants import INTERNAL_WIDTH
from src.entities.secret_03_tower import secret_03_layout as layout
from src.entities.secret_03_tower.secret_03_boss import (
    HOMING,
    LOCK,
    REST,
    REVIVING,
    STRAIGHT,
    STRIKE,
    WARN,
)
from src.shared.render import gfx
from src.shared.ui.text_renderer import TextRenderer
from src.systems.secret_03_tower.secret_03_boss_fight import (
    LASER_WIDTH,
    REVIVE_WARNING,
    SHOT_WARNING,
)

STONE = (126, 138, 150)
STONE_DARK = (72, 80, 96)
STONE_LIGHT = (186, 198, 208)
WARNING = (255, 150, 50)
DANGER = (255, 70, 60)
OPEN = (255, 216, 80)
STRAIGHT_SHOT = (255, 128, 36)
HOMING_SHOT = (236, 72, 224)
REVIVE = (176, 128, 255)
LASER = (120, 255, 90)
RUBBLE = (84, 80, 88)


def _veil(surface, rect, color, alpha: int) -> None:
    x, y, width, height = rect
    if width <= 0 or height <= 0:
        return
    layer = gfx.layer(surface, (round(width), round(height)), pygame.SRCALPHA)
    layer.fill((*color, alpha))
    surface.blit(layer, (x, y))


def draw_warning(surface, part, now: float, ox: float, sy: float) -> None:
    """The area an announced attack is going to cross, drawn before it moves."""
    floor = layout.ARENA_FLOOR.top + sy
    color = WARNING if int(now * 8) % 2 else DANGER
    alpha = 70 if part.phase == WARN else 40
    if part.attack == "sweep":
        left, right = layout.WALLS[0].right + ox, layout.WALLS[1].left + ox
        top = floor - part.height
        _veil(surface, (left, top, right - left, part.height), color, alpha)
        gfx.line(surface, color, (left, top), (right, top), 2)
        way = part.direction
        for x in range(int(left) + 60, int(right) - 30, 70):
            gfx.lines(
                surface, color, False,
                [(x - way * 6, top + 6), (x + way * 6, top + 16), (x - way * 6, top + 26)], 3,
            )
        if part.phase == WARN:  # the hand comes from this side
            edge = left + 16 if way > 0 else right - 16
            _exclamation(surface, color, edge, top - 24)
            TextRenderer.draw_text(
                surface, "PULE!", INTERNAL_WIDTH // 2, top - 12, size=18, color=OPEN, align="center"
            )
        return
    x = part.target + ox
    half = part.width / 2
    top = part.rect.bottom + sy
    _veil(surface, (x - half, top, part.width, floor - top), color, alpha)
    for side in (-half, half):
        gfx.line(surface, color, (x + side, top), (x + side, floor), 2)
    gfx.rect(surface, color, (x - half, floor - 4, part.width, 4))
    if part.phase == WARN:
        _exclamation(surface, color, x, floor - 30)


def _exclamation(surface, color, x: float, y: float) -> None:
    gfx.polygon(surface, color, [(x, y - 14), (x + 13, y + 10), (x - 13, y + 10)])
    gfx.rect(surface, (40, 15, 15), (x - 1.5, y - 6, 3, 9))
    gfx.rect(surface, (40, 15, 15), (x - 1.5, y + 5, 3, 3))


def _outline(part, is_open: bool) -> tuple[tuple[int, int, int], int]:
    if part.phase == STRIKE:
        return DANGER, 3
    if part.phase in (WARN, LOCK):
        return WARNING, 2
    if is_open:
        return OPEN, 3
    return STONE_LIGHT, 1


def draw_hand(surface, part, is_open: bool, now: float, ox: float, sy: float) -> None:
    rect = part.rect.move(ox, sy)
    x, y, w, h = rect
    fill = (255, 255, 255) if part.flash_steps else STONE
    edge, width = _outline(part, is_open)
    body = [(x + 6, y), (x + w - 6, y), (x + w, y + 8), (x + w, y + h), (x, y + h), (x, y + 8)]
    gfx.polygon(surface, fill, body)
    for finger in range(1, 4):
        fx = x + finger * w / 4
        gfx.line(surface, STONE_DARK, (fx, y + h * 0.55), (fx, y + h - 1), 3)
    gfx.line(surface, STONE_DARK, (x + 3, y + h * 0.55), (x + w - 4, y + h * 0.55), 2)
    gem = OPEN if is_open else (WARNING if part.phase in (WARN, STRIKE) else (120, 90, 170))
    if part.attack == "laser" and part.phase in (WARN, LOCK, STRIKE):
        gem = LASER
    cx = x + w / 2
    gfx.polygon(surface, gem, [(cx, y + 3), (cx + 6, y + 9), (cx, y + 15), (cx - 6, y + 9)])
    gfx.polygon(surface, edge, body, width)


def draw_head(surface, boss, now: float, ox: float, sy: float) -> None:
    head = boss.head
    x, y, w, h = head.rect.move(ox, sy)
    cx = x + w / 2
    fill = (255, 255, 255) if head.flash_steps else STONE
    # After a dive that connected the sword cannot reach it: it must not look open.
    edge, width = _outline(head, boss.head_vulnerable and not head.connected)
    for dx, tall in ((-32, 14), (0, 22), (32, 14)):  # crystal crown
        gfx.polygon(
            surface, (140, 110, 215),
            [(cx + dx - 9, y + 4), (cx + dx, y + 4 - tall), (cx + dx + 9, y + 4)],
        )
    body = [
        (x + 18, y), (x + w - 18, y), (x + w, y + 22), (x + w - 6, y + h - 16),
        (x + w - 26, y + h), (x + 26, y + h), (x + 6, y + h - 16), (x, y + 22),
    ]
    gfx.polygon(surface, fill, body)
    gfx.polygon(surface, edge, body, width)
    gfx.line(surface, STONE_DARK, (x + 14, y + 27), (cx - 6, y + 35), 6)
    gfx.line(surface, STONE_DARK, (x + w - 14, y + 27), (cx + 6, y + 35), 6)
    eye = DANGER if head.phase in (WARN, STRIKE) else (255, 190, 70)
    for side in (-1, 1):
        ex = cx + side * 25
        gfx.polygon(surface, (28, 20, 34), [(ex - 13, y + 34), (ex + 13, y + 38), (ex, y + 49)])
        gfx.circle(surface, eye, (ex, y + 40), 4)
    gfx.rect(surface, (38, 28, 44), (cx - 26, y + 58, 52, 13))
    for tooth in range(5):
        tx = cx - 23 + tooth * 11
        gfx.polygon(surface, STONE_LIGHT, [(tx - 4, y + 58), (tx + 4, y + 58), (tx, y + 66)])
    # Forehead core: burning, dull while out of reach.
    if head.connected:  # until its next attack
        gfx.circle(surface, (110, 60, 55), (cx, y + 16), 9)
    else:
        pulse = 9 + (2 if int(now * 6) % 2 else 0)
        gfx.circle(surface, (255, 120, 60), (cx, y + 16), pulse)
        gfx.circle(surface, OPEN, (cx, y + 16), pulse - 4)


def draw_rubble(surface, x: float, floor: float) -> None:
    """Low, dull stones: scenery, neither a threat nor a target."""
    for dx, size in ((-18, 6), (-3, 8), (15, 5)):
        gfx.polygon(
            surface, RUBBLE,
            [(x + dx - size, floor), (x + dx - 2, floor - size), (x + dx + size, floor)],
        )


def draw_reviving(surface, hand, now: float, ox: float, sy: float) -> None:
    """A hollow fist at home, filling from below as its stones come back."""
    x, y, w, h = hand.rect.move(ox, sy)
    done = 1 - hand.steps_left / REVIVE_WARNING
    body = [(x + 6, y), (x + w - 6, y), (x + w, y + 8), (x + w, y + h), (x, y + h), (x, y + 8)]
    _veil(surface, (x, y + h * (1 - done), w, h * done), REVIVE, 120)
    gfx.polygon(surface, REVIVE if int(now * 8) % 2 else (228, 210, 255), body, 2)
    for index in range(6):  # stones closing in
        angle = index * math.tau / 6 + now * 3
        reach = 14 + 30 * (1 - done)
        cx = x + w / 2 + math.cos(angle) * reach
        cy = y + h / 2 + math.sin(angle) * reach * 0.7
        gfx.polygon(surface, STONE_LIGHT, [(cx, cy - 4), (cx + 4, cy), (cx, cy + 4), (cx - 4, cy)])
    TextRenderer.draw_text(
        surface, "VOLTANDO!", x + w / 2, y - 14, size=16, color=REVIVE, align="center"
    )


def draw_laser(surface, hand, beam, now: float, ox: float, sy: float) -> None:
    """The aim, the stopped aim and the ray, on the line that is going to hurt."""
    (x0, y0), (x1, y1) = ((x + ox, y + sy) for x, y in beam)
    length = math.hypot(x1 - x0, y1 - y0)
    dx, dy = (x1 - x0) / length, (y1 - y0) / length
    if hand.phase == WARN:  # still following: thin and broken
        for start in range(int(now * 40) % 16 + 20, int(length) - 6, 16):
            gfx.line(
                surface, LASER,
                (x0 + dx * start, y0 + dy * start),
                (x0 + dx * (start + 6), y0 + dy * (start + 6)), 1,
            )
        return
    if hand.phase == LOCK:  # stopped: a whole line and where it lands
        gfx.line(surface, LASER, (x0, y0), (x1, y1), 3)
        if int(now * 10) % 2:
            gfx.line(surface, (235, 255, 225), (x0, y0), (x1, y1), 1)
        gfx.polygon(surface, LASER, [(x1, y1 - 10), (x1 + 9, y1), (x1, y1 + 2), (x1 - 9, y1)])
        TextRenderer.draw_text(
            surface, "TRAVOU!", x0, hand.rect.top + sy - 9, size=16, color=LASER, align="center"
        )
        return
    half = LASER_WIDTH / 2
    for width, color in ((half + 2, (60, 170, 60)), (half, LASER), (1.5, (245, 255, 240))):
        nx, ny = -dy * width, dx * width
        gfx.polygon(
            surface, color,
            [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)],
        )
    gfx.circle(surface, LASER, (x0, y0), 9)
    gfx.circle(surface, (245, 255, 240), (x1, y1), 7)


def draw_charge(surface, boss, body, now: float, ox: float, sy: float) -> None:
    """The announced shot: it gathers at the mouth, and its shape tells the kind.

    Straight: a dotted line where it would go. Homing: swirling arcs and a reticle
    on the player, `body` being the player's hitbox.
    """
    x, y = boss.shot_origin
    x, y = x + ox, y + sy
    done = 1 - boss.charge_steps / SHOT_WARNING
    color = STRAIGHT_SHOT if boss.charge == STRAIGHT else HOMING_SHOT
    radius = 3 + 6 * done
    gfx.circle(surface, (20, 10, 24), (x, y), radius + 2)
    gfx.circle(surface, color, (x, y), radius)
    gfx.circle(surface, (255, 245, 225), (x, y), radius * 0.35)
    if not done:  # on hold: nothing is about to leave
        return
    tx, ty = body.centerx + ox, body.centery + sy
    if boss.charge == STRAIGHT:
        heading = math.atan2(ty - y, tx - x)
        dx, dy = math.cos(heading), math.sin(heading)
        for start in (15, 27, 39):
            gfx.line(
                surface, color,
                (x + dx * start, y + dy * start), (x + dx * (start + 7), y + dy * (start + 7)), 3,
            )
        return
    box = (x - 15, y - 15, 30, 30)
    for half in (0.0, math.pi):
        gfx.arc(surface, color, box, now * 8 + half, now * 8 + half + 1.9, 3)
    reach = 17 + 12 * (1 - done)  # the reticle closes in
    gfx.circle(surface, color, (tx, ty), reach, 2)
    for ux, uy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        gfx.line(
            surface, color,
            (tx + ux * (reach - 4), ty + uy * (reach - 4)),
            (tx + ux * (reach + 5), ty + uy * (reach + 5)), 2,
        )


def draw_shot(surface, shot, now: float, ox: float, sy: float) -> None:
    """A 12x12 body, the same as what hurts; the tail behind it is fainter."""
    x, y = shot.x + ox, shot.y + sy
    heading = math.atan2(shot.vy, shot.vx)
    dx, dy = math.cos(heading), math.sin(heading)
    if shot.kind == STRAIGHT:
        for back, size in ((9, 3.0), (14, 2.0), (18, 1.2)):
            gfx.circle(surface, (150, 70, 40), (x - dx * back, y - dy * back), size)
        dart = [
            (x + dx * 8, y + dy * 8), (x - dy * 6, y + dx * 6),
            (x - dx * 6, y - dy * 6), (x + dy * 6, y - dx * 6),
        ]
        gfx.polygon(surface, STRAIGHT_SHOT, dart)
        gfx.polygon(surface, (255, 230, 170), dart, 1)
        gfx.circle(surface, (255, 255, 235), (x, y), 2.5)
        return
    gfx.circle(surface, HOMING_SHOT, (x, y), 6.5)
    gfx.circle(surface, (255, 210, 250), (x, y), 6.5, 1)
    gfx.circle(surface, (50, 10, 60), (x, y), 3.5)  # an eye looking where it goes
    gfx.circle(surface, (255, 255, 255), (x + dx * 1.5, y + dy * 1.5), 1.8)
    if shot.homing_steps:  # still after the player
        for half in (0.0, math.pi):
            angle = now * 9 + half
            gfx.circle(
                surface, (255, 170, 240),
                (x + math.cos(angle) * 9.5, y + math.sin(angle) * 9.5), 2,
            )


def draw_boss(surface, boss, body, now: float, ox: float, sy: float) -> None:
    floor = layout.ARENA_FLOOR.top + sy
    if boss.defeated:
        for part in boss.parts:
            draw_rubble(surface, min(max(part.x, 50), INTERNAL_WIDTH - 50) + ox, floor)
        return
    actor = boss.actor
    if actor and actor.attack != "laser" and actor.phase in (WARN, STRIKE):
        draw_warning(surface, actor, now, ox, sy)
    for hand in boss.hands:
        if not hand.alive and hand.phase != REVIVING:
            draw_rubble(surface, hand.x + ox, floor)
    # The head behind the fists.
    draw_head(surface, boss, now, ox, sy)
    for hand in boss.alive_hands:
        is_open = hand.phase == REST and not hand.connected
        draw_hand(surface, hand, is_open, now, ox, sy)
    for hand in boss.hands:
        if hand.phase == REVIVING:
            draw_reviving(surface, hand, now, ox, sy)
    beam = boss.beam()
    if beam:
        draw_laser(surface, actor, beam, now, ox, sy)
    if boss.charge:
        draw_charge(surface, boss, body, now, ox, sy)
    for shot in boss.shots:
        draw_shot(surface, shot, now, ox, sy)
