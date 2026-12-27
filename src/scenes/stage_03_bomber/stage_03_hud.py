"""
HUD, route minimap, and screen overlays for Stage 3 (Forest of Echoes - Bomberman Maze).
Draws the forest branching route minimap, hearts, enemy legend, upgrade telemetry,
floating feedback banner, controls bar, victory/game-over screens, and glade fade transitions.
"""
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_BLACK,
    COLOR_LIGHT_GRAY,
    COLOR_GREEN,
    COLOR_PINK,
    COLOR_ORANGE,
    COLOR_PURPLE,
)
from src.shared.render import gfx
from src.shared.ui.text_renderer import TextRenderer
from src.entities.stage_03_bomber.stage_03_enemies import PatrolBeetle, EchoStalker


def draw_stage_03_overlays(stage, surface: pygame.Surface):
    """Renders HUD, victory/game-over overlays, and glade fade transitions."""
    draw_hud(stage, surface)

    if stage.seal_collected:
        draw_victory_screen(stage, surface)
    elif stage.is_dead:
        draw_game_over(surface)

    if stage.transition_phase != 0:
        draw_transition_overlay(stage, surface)


def draw_route_minimap(stage, surface: pygame.Surface):
    """Draws a compact forest branching route diagram on the left panel."""
    panel_rect = pygame.Rect(14, 68, 136, 136)
    TextRenderer.draw_panel(
        surface,
        panel_rect,
        bg_color=(16, 24, 18),
        border_color=(52, 80, 56),
        border_width=1,
    )
    TextRenderer.draw_text(surface, "MAPA DA FLORESTA", 82, 79, size=12, color=COLOR_GOLD, align="center")

    # Node positions inside the mini-map panel
    nodes = {
        "altar": (78, 102),
        "easy_2": (44, 126),
        "easy_1": (44, 154),
        "hard_1": (108, 140),
        "entrance": (78, 180),
    }
    edges = [
        ("entrance", "easy_1"),
        ("easy_1", "easy_2"),
        ("easy_2", "altar"),
        ("entrance", "hard_1"),
        ("hard_1", "altar"),
    ]

    # Draw connecting forest paths
    for a, b in edges:
        gfx.line(surface, (75, 100, 78), nodes[a], nodes[b], 2)

    # Reveal secret exit node once discovered in hard_1
    secret_revealed = bool(stage.glade_states.get("hard_1", {}).get("secret_opened", False))
    if secret_revealed:
        secret_node = (136, 140)
        gfx.line(surface, COLOR_PURPLE, nodes["hard_1"], secret_node, 2)
        gfx.circle(surface, COLOR_PURPLE, secret_node, 7)
        gfx.circle(surface, COLOR_GOLD, secret_node, 7, width=1)
        TextRenderer.draw_text(surface, "?", secret_node[0], secret_node[1], size=10, color=COLOR_GOLD, align="center")

    # Draw glade nodes
    short_labels = {
        "altar": "A",
        "easy_2": "F2",
        "easy_1": "F1",
        "hard_1": "D",
        "entrance": "E",
    }
    for gid, (nx, ny) in nodes.items():
        is_current = (gid == stage.current_glade_id)
        visited_state = stage.glade_states.get(gid)
        is_cleared = bool(visited_state and visited_state["is_cleared"])

        if is_current:
            fill_col = COLOR_CYAN
            ring_col = COLOR_WHITE
        elif gid == "altar":
            fill_col = COLOR_GOLD
            ring_col = COLOR_WHITE
        elif is_cleared and gid != "entrance":
            fill_col = COLOR_GREEN
            ring_col = COLOR_WHITE
        elif gid == "hard_1":
            fill_col = (120, 35, 45)
            ring_col = COLOR_RED
        else:
            fill_col = (36, 52, 40)
            ring_col = COLOR_LIGHT_GRAY

        radius = 9 if is_current else 8
        gfx.circle(surface, fill_col, (nx, ny), radius)
        gfx.circle(surface, ring_col, (nx, ny), radius, width=1)
        TextRenderer.draw_text(
            surface,
            short_labels[gid],
            nx,
            ny,
            size=10,
            color=COLOR_BLACK if is_current or gid == "altar" else COLOR_WHITE,
            align="center",
            # A black shadow under black ink reads as a double letter.
            shadow=not (is_current or gid == "altar"),
        )


def draw_hud(stage, surface: pygame.Surface):
    """Draws current glade header, hearts, forest route mini-map, legend, telemetry, and hints."""
    # Top Glade Title Banner (Left-aligned above panel)
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(14, 10, 140, 26),
        bg_color=(16, 26, 18),
        border_color=COLOR_GREEN,
        border_width=1,
    )
    TextRenderer.draw_text(surface, stage.current_glade.route_tag, 84, 23, size=13, color=COLOR_GOLD, align="center")

    # Player Hearts (Left side under route tag)
    heart_start_x = 24
    heart_y = 44
    for i in range(stage.PLAYER_MAX_HP):
        h_col = COLOR_RED if i < stage.player_hp else COLOR_DARK_GRAY
        cx = heart_start_x + i * 20 + 6
        cy = heart_y + 4
        gfx.circle(surface, h_col, (cx - 3, cy - 2), 4)
        gfx.circle(surface, h_col, (cx + 3, cy - 2), 4)
        pts = [(cx - 7, cy), (cx + 7, cy), (cx, cy + 7)]
        gfx.polygon(surface, h_col, pts)

    # Forest Route Mini-Map (Left Panel)
    draw_route_minimap(stage, surface)

    # Enemy Legend (Lower Left Panel)
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(14, 214, 136, 68),
        bg_color=(16, 24, 18),
        border_color=(52, 80, 56),
        border_width=1,
    )
    TextRenderer.draw_text(surface, "INIMIGOS", 24, 220, size=12, color=COLOR_GOLD)
    gfx.circle(surface, PatrolBeetle.COLOR_SHELL, (26, 242), 4)
    TextRenderer.draw_text(surface, "Besouro (Patrulha)", 36, 237, size=11, color=COLOR_LIGHT_GRAY)
    gfx.circle(surface, EchoStalker.COLOR_CLOAK_BORDER, (26, 262), 4)
    TextRenderer.draw_text(surface, "Predador (Persegue)", 36, 257, size=11, color=COLOR_PINK)

    # Glade Info & Upgrades Telemetry (Right Side Panel)
    telemetry_x = stage.GRID_OFFSET_X + stage.GRID_PIXEL_WIDTH + 16
    alive_enemies = sum(1 for e in stage.enemies if not e.is_dead)
    total_enemies = len(stage.enemies)

    TextRenderer.draw_panel(
        surface,
        pygame.Rect(telemetry_x, 38, 136, 196),
        bg_color=(16, 24, 18),
        border_color=(52, 80, 56),
        border_width=1,
    )
    TextRenderer.draw_text(surface, stage.current_glade.title, telemetry_x + 68, 49, size=11, color=COLOR_GOLD, align="center")

    if total_enemies > 0:
        enemy_col = COLOR_GREEN if alive_enemies == 0 else COLOR_RED
        status_str = f"Inimigos: {alive_enemies}/{total_enemies}"
    elif stage.current_glade.is_altar:
        enemy_col = COLOR_GOLD
        status_str = "Altar Sagrado"
    else:
        enemy_col = COLOR_CYAN
        status_str = "Área Segura"
    TextRenderer.draw_text(surface, status_str, telemetry_x + 10, 66, size=13, color=enemy_col)

    TextRenderer.draw_text(surface, "MELHORIAS", telemetry_x + 10, 94, size=12, color=COLOR_GOLD)
    TextRenderer.draw_text(surface, f"Raio: {stage.blast_radius} blocos", telemetry_x + 10, 112, size=13, color=COLOR_ORANGE)
    TextRenderer.draw_text(surface, f"Runas: {len(stage.active_runes)}/{stage.max_runes}", telemetry_x + 10, 130, size=13, color=COLOR_CYAN)
    TextRenderer.draw_text(surface, f"Veloc.: {stage.tiles_per_second:.1f}", telemetry_x + 10, 148, size=13, color=COLOR_GREEN)

    TextRenderer.draw_text(surface, "POSIÇÃO", telemetry_x + 10, 176, size=12, color=COLOR_LIGHT_GRAY)
    TextRenderer.draw_text(surface, f"Col: {stage.tile_x} | Lin: {stage.tile_y}", telemetry_x + 10, 194, size=13, color=COLOR_WHITE)

    # Floating Feedback Banner (Centered Top)
    if stage.feedback_text and stage.feedback_timer > 0:
        # Narrow enough to sit between the left and right side panels.
        banner = pygame.Rect((INTERNAL_WIDTH - 320) // 2, 2, 320, 20)
        TextRenderer.draw_panel(
            surface,
            banner,
            bg_color=(15, 22, 16),
            border_color=stage.feedback_color,
            border_width=1,
        )
        TextRenderer.draw_text(
            surface,
            stage.feedback_text,
            banner.centerx,
            banner.centery,
            size=13,
            color=stage.feedback_color,
            align="center",
        )

    # Bottom Controls Bar
    TextRenderer.draw_panel(
        surface,
        pygame.Rect((INTERNAL_WIDTH - 520) // 2, INTERNAL_HEIGHT - 22, 520, 19),
        bg_color=(14, 22, 16),
        border_color=(45, 70, 50),
        border_width=1,
    )
    hint = "[ESPAÇO / Z / X] Runa de Luz   |   [SETAS] Mover   |   [R] Reiniciar   |   [ESC] Santuário"
    TextRenderer.draw_text(
        surface,
        hint,
        INTERNAL_WIDTH // 2,
        INTERNAL_HEIGHT - 12,
        size=13,
        color=COLOR_LIGHT_GRAY,
        align="center",
    )


def draw_victory_screen(stage, surface: pygame.Surface):
    """Renders celebratory Victory panel upon claiming the Third Cosmic Seal."""
    overlay = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((10, 22, 14, 175))
    surface.blit(overlay, (0, 0))

    box_w = 450
    box_h = 118
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(16, 30, 22),
        border_color=COLOR_GOLD,
        border_width=2,
    )
    TextRenderer.draw_text(
        surface,
        "★ TERCEIRO SELO CÓSMICO RESGATADO! ★",
        INTERNAL_WIDTH // 2,
        box_y + 16,
        size=19,
        color=COLOR_GOLD,
        align="center",
    )
    TextRenderer.draw_text(
        surface,
        "A Floresta dos Ecos foi purificada pela Luz.",
        INTERNAL_WIDTH // 2,
        box_y + 42,
        size=15,
        color=COLOR_WHITE,
        align="center",
    )
    route_col = COLOR_PINK if "Difícil" in stage.route_taken else COLOR_GREEN
    TextRenderer.draw_text(
        surface,
        f"Caminho: {stage.route_taken}",
        INTERNAL_WIDTH // 2,
        box_y + 64,
        size=14,
        color=route_col,
        align="center",
    )
    TextRenderer.draw_text(
        surface,
        "[ESC] Voltar ao Santuário   |   [R] Jogar Novamente",
        INTERNAL_WIDTH // 2,
        box_y + 90,
        size=14,
        color=COLOR_CYAN,
        align="center",
    )


def draw_game_over(surface: pygame.Surface):
    """Renders Game Over overlay when player is defeated."""
    overlay = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((15, 20, 15, 185))
    surface.blit(overlay, (0, 0))

    box_w = 400
    box_h = 88
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(28, 18, 22),
        border_color=COLOR_RED,
        border_width=2,
    )
    TextRenderer.draw_text(surface, "VOCÊ FOI DERROTADO NA FLORESTA", INTERNAL_WIDTH // 2, box_y + 18, size=19, color=COLOR_RED, align="center")
    TextRenderer.draw_text(surface, "[R] Reiniciar Floresta   |   [ESC] Santuário", INTERNAL_WIDTH // 2, box_y + 50, size=15, color=COLOR_WHITE, align="center")


def draw_transition_overlay(stage, surface: pygame.Surface):
    """Renders dark woodland fade overlay during glade-to-glade transitions."""
    ratio = min(1.0, stage.transition_timer / stage.TRANSITION_HALF_DURATION)
    alpha = int(255 * ratio) if stage.transition_phase == 1 else int(255 * (1.0 - ratio))
    overlay = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((8, 18, 10, alpha))
    surface.blit(overlay, (0, 0))
