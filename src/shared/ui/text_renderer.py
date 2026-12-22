"""
Retro UI and text rendering utilities.
Provides cached font loading, text with drop shadows, and styled retro panels.
"""
import pygame
from src.core.constants import COLOR_WHITE, COLOR_BLACK, COLOR_DARK_GRAY, COLOR_GOLD

class TextRenderer:
    _fonts: dict[int, pygame.font.Font] = {}

    @classmethod
    def get_font(cls, size: int) -> pygame.font.Font:
        if size not in cls._fonts:
            # Uses Pygame's built-in default font to avoid external file dependencies
            cls._fonts[size] = pygame.font.Font(None, size)
        return cls._fonts[size]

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
        """Renders text with an optional 1-pixel drop shadow."""
        font = cls.get_font(size)
        text_surf = font.render(text, True, color)
        rect = text_surf.get_rect(**{align: (x, y)})

        if shadow:
            shadow_surf = font.render(text, True, shadow_color)
            shadow_rect = shadow_surf.get_rect(**{align: (x + 1, y + 1)})
            surface.blit(shadow_surf, shadow_rect)

        surface.blit(text_surf, rect)
        return rect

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
        pygame.draw.rect(surface, bg_color, rect)
        if border_width > 0:
            pygame.draw.rect(surface, border_color, rect, border_width)
