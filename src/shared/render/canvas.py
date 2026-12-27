"""
Canvas: a physical surface of (width * scale, height * scale) pixels that is
addressed in logical coordinates. It is the only place (together with gfx and
TextRenderer) where the scale conversion happens.

API for stages (all coordinates and sizes are logical):
    blit(source, dest, area=None, special_flags=0)
    fill(color, rect=None, special_flags=0)
    set_at(pos, color) / get_at(pos)
    set_clip(rect=None) / get_clip()
    get_size() / get_width() / get_height() / get_rect(**anchor)
    copy() / set_alpha(value) / get_alpha()
`surface` is the physical pygame.Surface and `scale` the integer factor.

A Canvas is not a pygame.Surface: pygame.draw.*, pygame.transform.* and
Surface.blit do not accept it. Draw shapes with src.shared.render.gfx.
"""
import math
import pygame


def scale_rect(rect, scale: int) -> pygame.Rect:
    """Logical rect-like to physical Rect, rounding edges so neighbours stay seamless."""
    r = pygame.FRect(rect)
    left, top = round(r.x * scale), round(r.y * scale)
    return pygame.Rect(
        left, top, round((r.x + r.w) * scale) - left, round((r.y + r.h) * scale) - top
    )


def unscale_rect(rect: pygame.Rect, scale: int) -> pygame.Rect:
    """Physical Rect to the smallest logical Rect that covers it."""
    left, top = rect.x // scale, rect.y // scale
    return pygame.Rect(
        left, top, math.ceil(rect.right / scale) - left, math.ceil(rect.bottom / scale) - top
    )


class Canvas:
    def __init__(self, size: tuple[int, int], scale: int = 2, flags: int = 0):
        self._size = (int(size[0]), int(size[1]))
        self.scale = int(scale)
        self.surface = pygame.Surface(
            (self._size[0] * self.scale, self._size[1] * self.scale), flags
        )

    def blit(self, source, dest, area=None, special_flags: int = 0) -> pygame.Rect:
        """Blits another Canvas 1:1; a plain Surface (loaded image) is upscaled."""
        s = self.scale
        if isinstance(source, Canvas):
            if source.scale != s:
                raise ValueError(f"Canvas scale mismatch: {source.scale} into {s}")
            physical = source.surface
        else:
            physical = pygame.transform.scale(
                source, (source.get_width() * s, source.get_height() * s)
            )
            physical.set_alpha(source.get_alpha())
        drawn = self.surface.blit(
            physical,
            (round(dest[0] * s), round(dest[1] * s)),
            None if area is None else scale_rect(area, s),
            special_flags,
        )
        return unscale_rect(drawn, s)

    def fill(self, color, rect=None, special_flags: int = 0) -> pygame.Rect:
        if rect is not None:
            rect = scale_rect(rect, self.scale)
        return unscale_rect(self.surface.fill(color, rect, special_flags), self.scale)

    def set_at(self, pos, color) -> None:
        self.fill(color, (pos[0], pos[1], 1, 1))

    def get_at(self, pos) -> pygame.Color:
        return self.surface.get_at((int(pos[0] * self.scale), int(pos[1] * self.scale)))

    def set_clip(self, rect=None) -> None:
        self.surface.set_clip(None if rect is None else scale_rect(rect, self.scale))

    def get_clip(self) -> pygame.Rect:
        return unscale_rect(self.surface.get_clip(), self.scale)

    def get_size(self) -> tuple[int, int]:
        return self._size

    def get_width(self) -> int:
        return self._size[0]

    def get_height(self) -> int:
        return self._size[1]

    def get_rect(self, **anchor) -> pygame.Rect:
        rect = pygame.Rect((0, 0), self._size)
        for name, value in anchor.items():
            setattr(rect, name, value)
        return rect

    def copy(self) -> "Canvas":
        clone = Canvas.__new__(Canvas)
        clone._size, clone.scale = self._size, self.scale
        clone.surface = self.surface.copy()
        return clone

    def set_alpha(self, value=None) -> None:
        self.surface.set_alpha(value)

    def get_alpha(self) -> int | None:
        return self.surface.get_alpha()
