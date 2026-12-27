"""
Drawing functions that accept either a Canvas or a plain pygame.Surface.

With a plain Surface every call is forwarded unchanged to pygame. With a Canvas,
coordinates, radii, widths and border radii are given in logical units and
rasterized at physical resolution. width=0 still means filled.

How to convert drawing code (`from src.shared.render import gfx`):
    pygame.draw.X(surface, ...)        -> gfx.X(surface, ...)
        X: rect, circle, ellipse, arc, line, lines, polygon (same signatures;
        the returned Rect is logical)
    pygame.Surface((w, h), flags)      -> gfx.layer(surface, (w, h), flags)
        where `surface` is the destination the layer will be blitted onto
    surface.blit / fill / set_at / set_clip / get_clip / get_size / get_rect
        -> unchanged (Canvas implements them in logical units)
    text                               -> TextRenderer.draw_text (unchanged);
                                          never font.render

Helpers that build art without receiving the destination must take it as an
argument (`target=None`) and pass it to layer(); None gives a plain Surface.
Art cached across frames must be rebuilt when scale_of(cached) differs from
scale_of(surface): a Canvas cannot be blitted onto a plain Surface, and a
Canvas of another scale is rejected.
"""
import pygame

from src.shared.render.canvas import Canvas, scale_rect, unscale_rect


def scale_of(target) -> int:
    return target.scale if isinstance(target, Canvas) else 1


def layer(target, size: tuple[int, int], flags: int = 0):
    """Auxiliary buffer of logical `size` matching the resolution of `target`."""
    if isinstance(target, Canvas):
        return Canvas(size, target.scale, flags)
    return pygame.Surface(size, flags)


def _width(width, scale: int) -> int:
    return round(width * scale)


def _point(point, scale: int) -> tuple[float, float]:
    return (point[0] * scale, point[1] * scale)


def rect(surface, color, rect, width=0, border_radius=0, *corner_radii, **corner_kwargs):
    if not isinstance(surface, Canvas):
        return pygame.draw.rect(surface, color, rect, width, border_radius, *corner_radii, **corner_kwargs)
    s = surface.scale
    # -1 means "use border_radius" and must stay untouched.
    drawn = pygame.draw.rect(
        surface.surface,
        color,
        scale_rect(rect, s),
        _width(width, s),
        border_radius * s if border_radius > 0 else border_radius,
        *(r * s if r > 0 else r for r in corner_radii),
        **{name: r * s if r > 0 else r for name, r in corner_kwargs.items()},
    )
    return unscale_rect(drawn, s)


def circle(surface, color, center, radius, width=0, *quadrants, **quadrant_kwargs):
    if not isinstance(surface, Canvas):
        return pygame.draw.circle(surface, color, center, radius, width, *quadrants, **quadrant_kwargs)
    s = surface.scale
    drawn = pygame.draw.circle(
        surface.surface, color, _point(center, s), radius * s, _width(width, s), *quadrants, **quadrant_kwargs
    )
    return unscale_rect(drawn, s)


def ellipse(surface, color, rect, width=0):
    if not isinstance(surface, Canvas):
        return pygame.draw.ellipse(surface, color, rect, width)
    s = surface.scale
    drawn = pygame.draw.ellipse(surface.surface, color, scale_rect(rect, s), _width(width, s))
    return unscale_rect(drawn, s)


def arc(surface, color, rect, start_angle, stop_angle, width=1):
    if not isinstance(surface, Canvas):
        return pygame.draw.arc(surface, color, rect, start_angle, stop_angle, width)
    s = surface.scale
    drawn = pygame.draw.arc(
        surface.surface, color, scale_rect(rect, s), start_angle, stop_angle, _width(width, s)
    )
    return unscale_rect(drawn, s)


def line(surface, color, start_pos, end_pos, width=1):
    if not isinstance(surface, Canvas):
        return pygame.draw.line(surface, color, start_pos, end_pos, width)
    s = surface.scale
    drawn = pygame.draw.line(
        surface.surface, color, _point(start_pos, s), _point(end_pos, s), _width(width, s)
    )
    return unscale_rect(drawn, s)


def lines(surface, color, closed, points, width=1):
    if not isinstance(surface, Canvas):
        return pygame.draw.lines(surface, color, closed, points, width)
    s = surface.scale
    drawn = pygame.draw.lines(
        surface.surface, color, closed, [_point(p, s) for p in points], _width(width, s)
    )
    return unscale_rect(drawn, s)


def polygon(surface, color, points, width=0):
    if not isinstance(surface, Canvas):
        return pygame.draw.polygon(surface, color, points, width)
    s = surface.scale
    drawn = pygame.draw.polygon(
        surface.surface, color, [_point(p, s) for p in points], _width(width, s)
    )
    return unscale_rect(drawn, s)
