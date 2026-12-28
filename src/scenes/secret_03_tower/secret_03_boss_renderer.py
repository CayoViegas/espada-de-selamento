"""
The Secret 3 boss: a stone colossus (a head with three crystals and two fists),
its announced attacks and its states.

Reading the colours: orange/red means "this is about to hurt", cyan means
"protected", gold means "open to the sword".
"""
import pygame

from src.core.constants import INTERNAL_WIDTH
from src.entities.secret_03_tower import secret_03_layout as layout
from src.entities.secret_03_tower.secret_03_boss import REST, STRIKE, WARN
from src.shared.render import gfx
from src.shared.ui.text_renderer import TextRenderer

STONE = (126, 138, 150)
STONE_DARK = (72, 80, 96)
STONE_LIGHT = (186, 198, 208)
WARNING = (255, 150, 50)
DANGER = (255, 70, 60)
GUARD = (100, 225, 255)
OPEN = (255, 216, 80)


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
    if part.phase == WARN:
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
    cx = x + w / 2
    gfx.polygon(surface, gem, [(cx, y + 3), (cx + 6, y + 9), (cx, y + 15), (cx - 6, y + 9)])
    gfx.polygon(surface, edge, body, width)


def draw_head(surface, boss, now: float, ox: float, sy: float, warn_protected: bool) -> None:
    head = boss.head
    x, y, w, h = head.rect.move(ox, sy)
    cx = x + w / 2
    fill = (255, 255, 255) if head.flash_steps else STONE
    guarded = bool(boss.alive_hands)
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
    # Forehead seal: locked while a hand lives, a burning core once exposed.
    if guarded:
        gfx.circle(surface, (30, 60, 80), (cx, y + 16), 10)
        gfx.circle(surface, GUARD, (cx, y + 16), 10, 2)
        gfx.rect(surface, GUARD, (cx - 4, y + 15, 8, 6))
        gfx.circle(surface, GUARD, (cx, y + 14), 3, 1)
    elif head.connected:  # out of reach until its next attack
        gfx.circle(surface, (110, 60, 55), (cx, y + 16), 9)
    else:
        pulse = 9 + (2 if int(now * 6) % 2 else 0)
        gfx.circle(surface, (255, 120, 60), (cx, y + 16), pulse)
        gfx.circle(surface, OPEN, (cx, y + 16), pulse - 4)
    if head.blocked_steps:  # the blade bounced off
        gfx.ellipse(surface, GUARD, (x - 12, y - 14, w + 24, h + 28), 3)
        gfx.ellipse(surface, (220, 250, 255), (x - 6, y - 8, w + 12, h + 16), 1)
    if warn_protected and guarded:  # outlasts the ring, so it can be read
        text = "PROTEGIDA! Derrote as mãos"
        half = TextRenderer.measure(text, 18)[0] / 2 + 28  # stays clear of the walls
        TextRenderer.draw_text(
            surface, text, min(max(cx, half), INTERNAL_WIDTH - half), y - 30,
            size=18, color=GUARD, align="center",
        )


def draw_rubble(surface, x: float, floor: float) -> None:
    for dx, size in ((-18, 9), (-3, 13), (15, 8)):
        gfx.polygon(
            surface, STONE_DARK,
            [(x + dx - size, floor), (x + dx - 2, floor - size), (x + dx + size, floor)],
        )


def draw_boss(surface, boss, now: float, ox: float, sy: float, warn_protected: bool) -> None:
    floor = layout.ARENA_FLOOR.top + sy
    if boss.defeated:
        for part in boss.parts:
            draw_rubble(surface, min(max(part.x, 50), INTERNAL_WIDTH - 50) + ox, floor)
        return
    actor = boss.actor
    if actor and actor.phase in (WARN, STRIKE):
        draw_warning(surface, actor, now, ox, sy)
    for hand in boss.hands:
        if not hand.alive:
            draw_rubble(surface, hand.x + ox, floor)
    # The head behind the fists.
    draw_head(surface, boss, now, ox, sy, warn_protected)
    for hand in boss.alive_hands:
        is_open = hand.phase == REST and not hand.connected
        draw_hand(surface, hand, is_open, now, ox, sy)
