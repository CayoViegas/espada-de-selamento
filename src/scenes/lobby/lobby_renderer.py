"""Rendering functions for the Lobby sanctuary hub (room, hero, seal bar, and tooltips)."""
import pygame
from src.core.constants import (
    COLOR_BLACK,
    COLOR_BLUE,
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_LIGHT_GRAY,
    COLOR_MID_GRAY,
    COLOR_RED,
    COLOR_WHITE,
    INTERNAL_HEIGHT,
    INTERNAL_WIDTH,
)
from src.entities.lobby.lobby_pedestal import Pedestal
from src.shared.render import gfx
from src.shared.ui.text_renderer import TextRenderer


def draw_room(surface: pygame.Surface, room_rect: pygame.Rect, tile_size: int) -> None:
    """Draws the sanctuary room background, checkered stone floor, and perimeter walls."""
    surface.fill((12, 14, 20))

    for ty in range(room_rect.top, room_rect.bottom, tile_size):
        for tx in range(room_rect.left, room_rect.right, tile_size):
            col_index = ((tx // tile_size) + (ty // tile_size)) % 2
            color = (22, 25, 34) if col_index == 0 else (18, 20, 28)
            rect_w = min(tile_size, room_rect.right - tx)
            rect_h = min(tile_size, room_rect.bottom - ty)
            gfx.rect(surface, color, (tx, ty, rect_w, rect_h))

    gfx.rect(surface, (55, 62, 85), room_rect, width=3)
    gfx.rect(surface, (35, 40, 55), room_rect.inflate(6, 6), width=2)


def draw_hero(
    surface: pygame.Surface,
    player_x: float,
    player_y: float,
    facing: tuple[int, int],
) -> None:
    """Draws the top-down lobby hero sprite with drop shadow and directional eyes."""
    px = int(player_x)
    py = int(player_y)

    # Drop shadow
    shadow_rect = pygame.Rect(px - 10, py + 4, 20, 8)
    shadow_surf = gfx.layer(surface, (20, 8), pygame.SRCALPHA)
    gfx.ellipse(shadow_surf, (0, 0, 0, 110), (0, 0, 20, 8))
    surface.blit(shadow_surf, shadow_rect)

    # Body / Tunic
    gfx.rect(surface, COLOR_BLUE, (px - 7, py - 12, 14, 16), border_radius=3)
    # Head / Hair
    gfx.circle(surface, (230, 185, 140), (px, py - 14), 6)
    gfx.circle(surface, (80, 50, 30), (px, py - 17), 5)

    # Sheathed sword on back
    gfx.line(surface, COLOR_GOLD, (px - 5, py - 10), (px + 6, py - 18), 2)

    # Directional eyes
    fx, fy = facing
    eye_x = px + fx * 2
    eye_y = py - 14 + fy * 2
    gfx.circle(surface, COLOR_WHITE, (eye_x, eye_y), 2)
    gfx.circle(surface, COLOR_BLACK, (eye_x, eye_y), 1)


def draw_top_bar(surface: pygame.Surface, game_state) -> None:
    """Draws the sanctuary header panel and Cosmic Seals counter."""
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(42, 10, 406, 26),
        bg_color=(20, 22, 32),
        border_color=COLOR_GOLD,
        border_width=1,
    )
    TextRenderer.draw_text(
        surface,
        "SANTUÁRIO DOS PORTAIS (HUB DE DEMOS)",
        245,
        23,
        size=17,
        color=COLOR_GOLD,
        align="center",
    )

    seals_count = game_state.seals_collected
    total_seals = getattr(game_state, "TOTAL_SEALS", 8)
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(458, 10, 140, 26),
        bg_color=(20, 24, 36),
        border_color=COLOR_CYAN if seals_count > 0 else COLOR_MID_GRAY,
        border_width=1,
    )
    TextRenderer.draw_text(
        surface,
        f"★ SELOS: {seals_count}/{total_seals}",
        528,
        23,
        size=15,
        color=COLOR_GOLD if seals_count > 0 else COLOR_LIGHT_GRAY,
        align="center",
    )


def draw_controls_bar(surface: pygame.Surface) -> None:
    """Draws the bottom control hints line."""
    controls_text = "WASD / Setas: Mover  |  E / Espaço: Interagir  |  ESC: Menu"
    TextRenderer.draw_text(
        surface,
        controls_text,
        INTERNAL_WIDTH // 2,
        INTERNAL_HEIGHT - 18,
        size=16,
        color=COLOR_LIGHT_GRAY,
        align="center",
    )


def draw_pedestal_tooltip(
    surface: pygame.Surface,
    pedestal: Pedestal,
    room_rect: pygame.Rect,
    is_cleared: bool,
) -> None:
    """Draws the portal inspection dialog below the room, over the controls bar."""
    # Below the room floor, so it never hides portals or the hero.
    box_w = room_rect.width
    box_h = 38
    box_x = room_rect.left
    box_y = room_rect.bottom + 5

    border_col = pedestal.color if pedestal.is_ready else COLOR_MID_GRAY
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(20, 22, 30),
        border_color=border_col,
        border_width=2,
    )

    TextRenderer.draw_text(surface, pedestal.title, box_x + 12, box_y + 6, size=18, color=border_col)
    if is_cleared:
        TextRenderer.draw_text(
            surface,
            "★ CONCLUÍDO",
            box_x + box_w - 12,
            box_y + 8,
            size=13,
            color=COLOR_CYAN,
            align="topright",
        )
    TextRenderer.draw_text(
        surface,
        f"Gênero: {pedestal.genre}",
        box_x + 12,
        box_y + 23,
        size=15,
        color=COLOR_LIGHT_GRAY,
    )

    if pedestal.is_ready:
        action_text = "[E] ou [ESPAÇO] Entrar no Portal"
        TextRenderer.draw_text(
            surface,
            action_text,
            box_x + box_w - 12,
            box_y + 23,
            size=15,
            color=COLOR_GOLD,
            align="topright",
        )
    else:
        TextRenderer.draw_text(
            surface,
            "[Em Desenvolvimento - Futuro]",
            box_x + box_w - 12,
            box_y + 23,
            size=14,
            color=COLOR_RED,
            align="topright",
        )


def draw_lobby(
    surface: pygame.Surface,
    room_rect: pygame.Rect,
    tile_size: int,
    particles,
    pedestals: list[Pedestal],
    active_pedestal: Pedestal | None,
    player_x: float,
    player_y: float,
    facing: tuple[int, int],
    game_state,
) -> None:
    """Renders the full lobby scene onto the internal retro surface."""
    draw_room(surface, room_rect, tile_size)
    particles.draw(surface)

    for pedestal in pedestals:
        is_cleared = bool(game_state.flags.get(f"{pedestal.stage_id}_cleared", False))
        pedestal.draw(surface, is_cleared=is_cleared)

    draw_hero(surface, player_x, player_y, facing)
    draw_top_bar(surface, game_state)
    if not active_pedestal:
        draw_controls_bar(surface)
    else:
        is_cleared = bool(game_state.flags.get(f"{active_pedestal.stage_id}_cleared", False))
        draw_pedestal_tooltip(surface, active_pedestal, room_rect, is_cleared=is_cleared)
