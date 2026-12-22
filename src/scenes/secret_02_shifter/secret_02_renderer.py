"""
Secret Stage 2 renderer: containment frame, hypercube modules, player sprite,
shifter overlay, HUD banners, warnings, and victory overlay.
"""
import math
import pygame

from src.core.constants import (
    COLOR_BLACK,
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_LIGHT_GRAY,
    COLOR_MID_GRAY,
    COLOR_PURPLE,
    COLOR_RED,
    COLOR_WHITE,
    INTERNAL_HEIGHT,
    INTERNAL_WIDTH,
)
from src.entities.secret_02_shifter.secret_02_module import ShifterModule
from src.shared.ui.text_renderer import TextRenderer


def draw_module(
    surface: pygame.Surface,
    module: ShifterModule,
    is_selected: bool,
    is_cursor: bool,
    is_occupied_by_player: bool,
    has_hypercube_key: bool,
) -> None:
    """Renders a single 2x3 shifter module with platforms, spikes, key, portal, and highlights."""
    rx = int(module.current_x)
    ry = int(module.current_y)
    rect = pygame.Rect(rx, ry, module.width, module.height)

    # Background
    if is_selected:
        bg_col = (50, 40, 75)
    elif is_occupied_by_player and is_cursor:
        bg_col = (45, 25, 30)  # Warning tint if hovered over occupied module
    else:
        bg_col = (20, 24, 38)
    pygame.draw.rect(surface, bg_col, rect)

    # Solid platforms
    for solid in module.local_solids:
        world_solid = solid.move(rx, ry)
        pygame.draw.rect(surface, (60, 70, 95), world_solid)
        pygame.draw.rect(surface, (95, 110, 150), world_solid, width=1)
        pygame.draw.line(
            surface,
            COLOR_CYAN,
            (world_solid.left, world_solid.top),
            (world_solid.right - 1, world_solid.top),
            2,
        )

    # Spikes
    if module.has_spikes:
        spike_y = ry + module.height - 10
        for sx in range(rx + 20, rx + module.width - 20, 16):
            pts = [(sx, spike_y + 10), (sx + 8, spike_y), (sx + 16, spike_y + 10)]
            pygame.draw.polygon(surface, COLOR_RED, pts)

    # Hypercube Key
    if module.has_key and not module.key_collected:
        kx, ky = module.get_key_world_pos()
        bob = math.sin(pygame.time.get_ticks() / 180.0) * 3
        draw_ky = int(ky + bob)
        draw_kx = int(kx)

        key_pts = [
            (draw_kx, draw_ky - module.KEY_RADIUS),
            (draw_kx + module.KEY_RADIUS, draw_ky),
            (draw_kx, draw_ky + module.KEY_RADIUS),
            (draw_kx - module.KEY_RADIUS, draw_ky),
        ]
        pygame.draw.polygon(surface, COLOR_GOLD, key_pts)
        pygame.draw.polygon(surface, COLOR_WHITE, key_pts, width=1)
        pygame.draw.circle(surface, COLOR_CYAN, (draw_kx, draw_ky), 2)

    # Exit Portal
    if module.is_exit:
        px, py = module.get_portal_world_pos()
        int_px = int(px)
        int_py = int(py)

        if has_hypercube_key:
            pulse = math.sin(pygame.time.get_ticks() / 200.0) * 3
            portal_radius = int(module.PORTAL_RADIUS + pulse)
            pygame.draw.circle(surface, COLOR_GOLD, (int_px, int_py), portal_radius, width=3)
            pygame.draw.circle(surface, COLOR_PURPLE, (int_px, int_py), 9)
            pygame.draw.circle(surface, COLOR_CYAN, (int_px, int_py), 4)
        else:
            pygame.draw.circle(
                surface,
                (80, 50, 60),
                (int_px, int_py),
                module.PORTAL_RADIUS,
                width=2,
            )
            pygame.draw.circle(
                surface,
                (30, 20, 25),
                (int_px, int_py),
                module.PORTAL_RADIUS - 3,
            )
            lock_rect = pygame.Rect(int_px - 4, int_py - 2, 8, 7)
            pygame.draw.rect(surface, COLOR_RED, lock_rect)
            pygame.draw.circle(surface, COLOR_RED, (int_px, int_py - 4), 3, width=1)

    # Frame border highlighting
    if is_selected:
        border_col = COLOR_GOLD
        border_w = 3
    elif is_cursor:
        border_col = COLOR_RED if is_occupied_by_player else COLOR_CYAN
        border_w = 3
    else:
        border_col = (35, 42, 60)
        border_w = 1

    pygame.draw.rect(surface, border_col, rect, width=border_w)

    # Corner module identifier
    label_col = COLOR_GOLD if is_selected else COLOR_LIGHT_GRAY
    TextRenderer.draw_text(
        surface,
        f"[{module.label}]",
        rx + 8,
        ry + 6,
        size=15,
        color=label_col,
    )

    # Tag if occupied
    if is_occupied_by_player:
        TextRenderer.draw_text(
            surface,
            "VOCÊ ESTÁ AQUI",
            rx + module.width - 8,
            ry + 6,
            size=12,
            color=COLOR_CYAN,
            align="topright",
        )


def draw_player(
    surface: pygame.Surface,
    player_x: float,
    player_y: float,
    player_width: int,
    player_height: int,
    is_shifter_mode: bool,
    off_x: int,
    off_y: int,
) -> None:
    """Renders the player avatar and contact shadow."""
    px = int(player_x + off_x)
    py = int(player_y + off_y)

    shadow_surf = pygame.Surface((16, 6), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow_surf, (0, 0, 0, 110), (0, 0, 16, 6))
    surface.blit(shadow_surf, (px - 8, py + player_height // 2 - 2))

    player_col = (130, 70, 230) if not is_shifter_mode else COLOR_GOLD
    rect = pygame.Rect(
        px - player_width // 2,
        py - player_height // 2,
        player_width,
        player_height,
    )
    pygame.draw.rect(surface, player_col, rect, border_radius=3)
    pygame.draw.rect(surface, COLOR_WHITE, rect, width=1, border_radius=3)

    eye_y = py - player_height // 2 + 5
    pygame.draw.circle(surface, COLOR_WHITE, (px + 2, eye_y), 2)
    pygame.draw.circle(surface, COLOR_BLACK, (px + 2, eye_y), 1)


def draw_hud(
    surface: pygame.Surface,
    is_shifter_mode: bool,
    has_key: bool,
    warning_text: str,
    warning_timer: float,
    is_level_cleared: bool,
    grid_origin_y: int,
    total_grid_h: int,
) -> None:
    """Renders mode header, key badge, timed warnings, victory overlay, and controls footer."""
    mode_text = (
        "[MODO MANIPULAÇÃO DO GRID 2x3]"
        if is_shifter_mode
        else "[MODO PLATAFORMA 2D]"
    )
    mode_color = COLOR_GOLD if is_shifter_mode else COLOR_CYAN

    # Header Banner
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(10, 8, 380, 26),
        bg_color=(20, 24, 34),
        border_color=mode_color,
        border_width=1,
    )
    TextRenderer.draw_text(
        surface,
        f"SECRET 2: LEVEL SHIFTER - {mode_text}",
        20,
        14,
        size=16,
        color=mode_color,
    )

    # Key Status indicator in top right
    key_color = COLOR_GOLD if has_key else COLOR_MID_GRAY
    key_label = "CHAVE: OBTIDA" if has_key else "CHAVE: NÃO ENCONTRADA"
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(INTERNAL_WIDTH - 220, 8, 210, 26),
        bg_color=(20, 24, 34),
        border_color=key_color,
        border_width=1,
    )
    TextRenderer.draw_text(
        surface,
        f"[{key_label}]",
        INTERNAL_WIDTH - 115,
        14,
        size=14,
        color=key_color,
        align="center",
    )

    # Warning / Alert tooltip banner
    if warning_text and warning_timer > 0:
        box_w = 460
        box_h = 30
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = grid_origin_y + total_grid_h - 35
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(35, 18, 24),
            border_color=COLOR_RED if not has_key else COLOR_GOLD,
            border_width=2,
        )
        TextRenderer.draw_text(
            surface,
            warning_text,
            INTERNAL_WIDTH // 2,
            box_y + 8,
            size=14,
            color=COLOR_WHITE,
            align="center",
        )

    # Victory Banner
    if is_level_cleared:
        win_box = pygame.Rect(
            (INTERNAL_WIDTH - 380) // 2,
            (INTERNAL_HEIGHT - 84) // 2,
            380,
            84,
        )
        TextRenderer.draw_panel(
            surface,
            win_box,
            bg_color=(25, 30, 45),
            border_color=COLOR_GOLD,
            border_width=2,
        )
        TextRenderer.draw_text(
            surface,
            "PORTAL DO HIPERCUBO ALCANÇADO!",
            INTERNAL_WIDTH // 2,
            win_box.y + 18,
            size=18,
            color=COLOR_GOLD,
            align="center",
        )
        TextRenderer.draw_text(
            surface,
            "SELO DO HIPERCUBO CONQUISTADO!",
            INTERNAL_WIDTH // 2,
            win_box.y + 40,
            size=16,
            color=COLOR_CYAN,
            align="center",
        )
        TextRenderer.draw_text(
            surface,
            "[ESC] Voltar ao Santuário  |  [R] Jogar Novamente",
            INTERNAL_WIDTH // 2,
            win_box.y + 64,
            size=15,
            color=COLOR_WHITE,
            align="center",
        )

    # Controls Footer
    if is_shifter_mode:
        footer = (
            "Setas/WASD: Mover Cursor  |  "
            "[ESPAÇO/E]: Selecionar & Trocar  |  [TAB]: Voltar à Ação"
        )
    else:
        footer = (
            "A/D: Correr  |  [ESPAÇO]: Pular  |  "
            "[TAB/SHIFT]: Modo Shifter  |  [ESC]: Menu"
        )
    TextRenderer.draw_text(
        surface,
        footer,
        INTERNAL_WIDTH // 2,
        INTERNAL_HEIGHT - 16,
        size=15,
        color=COLOR_LIGHT_GRAY,
        align="center",
    )


def draw_secret_02_scene(
    surface: pygame.Surface,
    stage,
    player_module: ShifterModule | None,
) -> None:
    """Renders the complete Secret Stage 2 frame onto the virtual retro surface."""
    off_x, off_y = stage.shake.get_offset()
    surface.fill((10, 12, 18))

    # Draw containment frame perimeter around 2x3 grid
    frame_rect = pygame.Rect(
        stage.grid_origin_x - 3 + off_x,
        stage.grid_origin_y - 3 + off_y,
        stage.total_grid_w + 6,
        stage.total_grid_h + 6,
    )
    pygame.draw.rect(surface, (45, 55, 75), frame_rect, width=3)
    pygame.draw.rect(surface, (25, 30, 45), frame_rect.inflate(6, 6), width=2)

    # Draw outer boundary solid fills
    for barrier in stage.boundary_solids:
        draw_b = barrier.move(off_x, off_y)
        pygame.draw.rect(surface, (14, 16, 24), draw_b)
        pygame.draw.rect(surface, (28, 34, 48), draw_b, width=2)

    # Draw all 6 modules
    for r in range(stage.GRID_ROWS):
        for c in range(stage.GRID_COLS):
            mod = stage.grid[r][c]
            is_selected = stage.selected_module == mod
            is_cursor = (
                stage.is_shifter_mode
                and stage.cursor_row == r
                and stage.cursor_col == c
            )
            is_occupied = mod == player_module
            draw_module(surface, mod, is_selected, is_cursor, is_occupied, stage.has_key)

    stage.particles.draw(surface, off_x, off_y)
    draw_player(
        surface,
        stage.player_x,
        stage.player_y,
        stage.PLAYER_WIDTH,
        stage.PLAYER_HEIGHT,
        stage.is_shifter_mode,
        off_x,
        off_y,
    )

    # Shifter mode overlay
    if stage.is_shifter_mode:
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((40, 20, 70, 45))
        surface.blit(overlay, (0, 0))

    draw_hud(
        surface,
        stage.is_shifter_mode,
        stage.has_key,
        stage.warning_text,
        stage.warning_timer,
        stage.is_level_cleared,
        stage.grid_origin_y,
        stage.total_grid_h,
    )
