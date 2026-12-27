"""
Retro UI and text rendering utilities.
Provides cached font loading, text with drop shadows, and styled retro panels.

draw_text and draw_panel accept a Canvas or a plain pygame.Surface. On a Canvas
the glyphs are rendered at physical size; positions and returned Rects are
always logical. Characters in SYMBOL_SHAPES are missing from the default font
and are drawn as polygons.
"""
import functools
import math
import re
import pygame
from src.core.constants import COLOR_WHITE, COLOR_BLACK, COLOR_DARK_GRAY, COLOR_GOLD
from src.shared.render import Canvas, gfx

# pygame-ce's default font renders at int(size * ratio) points.
_DEFAULT_FONT_RATIO = 0.6875

# The font rounds every glyph advance to whole pixels, which spaces small text
# unevenly. Canvas text is rendered this many times larger and smoothed down.
_SUPERSAMPLE = 4
# Widest canvas text may be relative to its logical measure, so layouts hold.
_MAX_STRETCH = 1.04

# Polygons in a unit square (x right, y down).
_UP = ((0.5, 0.0), (1.0, 0.5), (0.66, 0.5), (0.66, 1.0), (0.34, 1.0), (0.34, 0.5), (0.0, 0.5))
_TRI_UP = ((0.5, 0.08), (1.0, 0.92), (0.0, 0.92))
_TRI_RIGHT = ((0.08, 0.0), (0.92, 0.5), (0.08, 1.0))
_STAR = tuple(
    (
        0.5 + math.sin(i * math.pi / 5) * (0.55 if i % 2 == 0 else 0.23),
        0.55 - math.cos(i * math.pi / 5) * (0.55 if i % 2 == 0 else 0.23),
    )
    for i in range(10)
)

SYMBOL_SHAPES: dict[str, tuple[tuple[float, float], ...]] = {
    "↑": _UP,
    "→": tuple((1.0 - y, x) for x, y in _UP),
    "↓": tuple((x, 1.0 - y) for x, y in _UP),
    "←": tuple((y, x) for x, y in _UP),
    "▲": _TRI_UP,
    "▼": tuple((x, 1.0 - y) for x, y in _TRI_UP),
    "▶": _TRI_RIGHT,
    "►": _TRI_RIGHT,
    "◄": tuple((1.0 - x, y) for x, y in _TRI_RIGHT),
    "◆": ((0.5, 0.0), (0.95, 0.5), (0.5, 1.0), (0.05, 0.5)),
    "★": _STAR,
}
_SYMBOL_SPLIT = re.compile(f"([{''.join(SYMBOL_SHAPES)}])")


class TextRenderer:
    _fonts: dict[int, pygame.font.Font] = {}

    @classmethod
    def get_font(cls, size: int) -> pygame.font.Font:
        if size not in cls._fonts:
            # Uses Pygame's built-in default font to avoid external file dependencies
            cls._fonts[size] = pygame.font.Font(None, size)
        return cls._fonts[size]

    @classmethod
    def _symbol_advance(cls, size: int) -> int:
        """Logical width reserved for one geometric symbol."""
        return max(5, round(cls.get_font(size).get_height() * 0.7))

    @classmethod
    def measure(cls, text: str, size: int = 24) -> tuple[int, int]:
        """Logical (width, height) of the surface draw_text produces at this size."""
        font = cls.get_font(size)
        width, height = 0, font.get_linesize()
        for part in _SYMBOL_SPLIT.split(text):
            if part in SYMBOL_SHAPES:
                width += cls._symbol_advance(size)
            elif part:
                part_width, part_height = font.size(part)
                width += part_width
                # Accented and descending glyphs can exceed the line size.
                height = max(height, part_height)
        return width, height

    @staticmethod
    def _baseline_shift(font: pygame.font.Font, run: str) -> int:
        """Pixels the baseline moves down to make room for tall accents."""
        tops = [metrics[3] for metrics in font.metrics(run) if metrics]
        return max(0, max(tops, default=0) - font.get_ascent())

    @classmethod
    @functools.lru_cache(maxsize=512)
    def _render(cls, text: str, size: int, color: tuple, scale: int) -> pygame.Surface:
        """Cached text surface at physical size. Callers must not modify it."""
        if scale == 1:
            return cls._compose(text, size, color, size, 1)
        points = math.ceil(scale * int(size * _DEFAULT_FONT_RATIO) / _DEFAULT_FONT_RATIO)
        large = cls._compose(text, size, color, points * _SUPERSAMPLE, scale * _SUPERSAMPLE)
        width, height = large.get_size()
        limit = cls.measure(text, size)[0] * scale * _MAX_STRETCH
        width = max(1, int(min(width / _SUPERSAMPLE, limit)))
        return pygame.transform.smoothscale(large, (width, round(height / _SUPERSAMPLE)))

    @classmethod
    def _compose(cls, text: str, size: int, color: tuple, points: int, scale: int) -> pygame.Surface:
        font = cls.get_font(points)
        parts = _SYMBOL_SPLIT.split(text)
        if len(parts) == 1:
            return font.render(text, True, color)

        advance = cls._symbol_advance(size) * scale
        runs = []
        for part in parts:
            if part in SYMBOL_SHAPES:
                runs.append((part, None, 0))
            elif part:
                runs.append((part, font.render(part, True, color), cls._baseline_shift(font, part)))
        baseline = max((shift for _, _, shift in runs), default=0)
        width = sum(advance if run is None else run.get_width() for _, run, _ in runs)
        height = max(
            [cls.measure(text, size)[1] * scale]
            + [baseline - shift + run.get_height() for _, run, shift in runs if run is not None]
        )
        result = pygame.Surface((width, height), pygame.SRCALPHA)
        rgb = color[:3]
        result.fill((*rgb, 0))
        line = cls.measure(text, size)[1] * scale
        side = min(line, advance * 0.85)
        top = (line - side) * 0.45
        x = 0
        for part, run, shift in runs:
            if run is None:
                left = x + (advance - side) / 2
                pygame.draw.polygon(
                    result,
                    rgb,
                    [(left + px * side, top + py * side) for px, py in SYMBOL_SHAPES[part]],
                )
                x += advance
            else:
                # MAX keeps the antialiased glyph colour intact on the transparent base.
                result.blit(run, (x, baseline - shift), special_flags=pygame.BLEND_RGBA_MAX)
                x += run.get_width()
        return result

    @classmethod
    def draw_text(
        cls,
        surface: pygame.Surface,
        text: str,
        x: int,
        y: int,
        size: int = 24,
        color: tuple[int, int, int] = COLOR_WHITE,
        align: str = "topleft",
        shadow: bool = True,
        shadow_color: tuple[int, int, int] = COLOR_BLACK,
    ) -> pygame.Rect:
        """Renders text with an optional 1-pixel drop shadow. Returns the logical Rect."""
        scale = gfx.scale_of(surface)
        target = surface.surface if isinstance(surface, Canvas) else surface

        def blit_at(ink, left, top):
            text_surf = cls._render(text, size, tuple(ink), scale)
            anchor = (left, top) if scale == 1 else (round(left * scale), round(top * scale))
            rect = text_surf.get_rect(**{align: anchor})
            target.blit(text_surf, rect)
            return rect

        if shadow:
            blit_at(shadow_color, x + 1, y + 1)
        rect = blit_at(color, x, y)

        if scale == 1:
            return rect
        logical = pygame.Rect((0, 0), cls.measure(text, size))
        setattr(logical, align, (x, y))
        return logical

    @classmethod
    def draw_panel(
        cls,
        surface: pygame.Surface,
        rect: pygame.Rect,
        bg_color: tuple[int, int, int] = COLOR_DARK_GRAY,
        border_color: tuple[int, int, int] = COLOR_GOLD,
        border_width: int = 2,
    ):
        """Renders a retro bordered panel."""
        gfx.rect(surface, bg_color, rect)
        if border_width > 0:
            gfx.rect(surface, border_color, rect, border_width)
