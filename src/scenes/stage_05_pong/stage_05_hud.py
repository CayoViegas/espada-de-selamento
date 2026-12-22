"""HUD, Phase II/III escalation banner, victory screen, and game over overlays for Stage 05."""
import pygame
from src.core.constants import (
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_GOLD,
    COLOR_LIGHT_GRAY,
    COLOR_ORANGE,
    COLOR_PINK,
    COLOR_PURPLE,
    COLOR_RED,
    COLOR_WHITE,
    INTERNAL_HEIGHT,
    INTERNAL_WIDTH,
)
from src.scenes.stage_05_pong.stage_05_boss_renderer import draw_boss_hud
from src.shared.ui.text_renderer import TextRenderer


def draw_hud(surface: pygame.Surface, stage) -> None:
    """Draws Dual Vitality Bars (Hero HP & City Shield), Shadow Dragon HP Bar, and Controls."""
    # Top-Left: Dual Vitality Panel
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(12, 6, 210, 40),
        bg_color=(16, 22, 32),
        border_color=COLOR_CYAN,
        border_width=1,
    )
    TextRenderer.draw_text(surface, "HERÓI", 18, 10, size=11, color=COLOR_PINK)
    for i in range(stage.HERO_MAX_HP):
        sx = 72 + i * 18
        filled = i < stage.hero_hp
        col = COLOR_RED if filled else (42, 28, 38)
        pygame.draw.rect(surface, col, (sx, 10, 14, 10), border_radius=2)
        pygame.draw.rect(surface, COLOR_PINK if filled else COLOR_DARK_GRAY, (sx, 10, 14, 10), width=1, border_radius=2)

    TextRenderer.draw_text(surface, "CIDADE", 18, 26, size=11, color=COLOR_CYAN)
    for i in range(stage.CITY_MAX_HP):
        sx = 72 + i * 18
        filled = i < stage.city_hp
        col = COLOR_CYAN if filled else (26, 38, 46)
        pygame.draw.rect(surface, col, (sx, 26, 14, 10), border_radius=2)
        pygame.draw.rect(surface, COLOR_WHITE if filled else COLOR_DARK_GRAY, (sx, 26, 14, 10), width=1, border_radius=2)

    # Top-Center Compact Legend (Orange = Rebater | Purple = Desviar ou Smash!)
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(228, 6, 150, 40),
        bg_color=(16, 20, 30),
        border_color=(52, 68, 86),
        border_width=1,
    )
    pygame.draw.circle(surface, COLOR_ORANGE, (240, 16), 4)
    TextRenderer.draw_text(surface, "Orbe: REBATER", 249, 11, size=10, color=COLOR_GOLD)
    pygame.draw.circle(surface, COLOR_PURPLE, (240, 32), 4)
    TextRenderer.draw_text(surface, "Lança: DESVIAR/SMASH", 249, 27, size=10, color=COLOR_PINK)

    # Top-Right: Shadow Dragon Boss HP Bar
    draw_boss_hud(surface, stage.dragon)

    # Bottom Controls Bar
    TextRenderer.draw_panel(
        surface,
        pygame.Rect((INTERNAL_WIDTH - 600) // 2, INTERNAL_HEIGHT - 22, 600, 19),
        bg_color=(14, 20, 28),
        border_color=(50, 75, 90),
        border_width=1,
    )
    hint = "[▲/▼] Mover  [X/ESPAÇO] Super Smash (Crítico na Cabeça!)  [Z/SHIFT] Dash  [R] Reset  [ESC] Menu"
    TextRenderer.draw_text(surface, hint, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 17, size=11, color=COLOR_LIGHT_GRAY, align="center")


def draw_phase_banner(surface: pygame.Surface, stage) -> None:
    """Renders the centered Phase II / Phase III escalation announcement banner."""
    box_w = 340
    box_h = 46
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = 68
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(20, 12, 26),
        border_color=stage.phase_banner_color,
        border_width=2,
    )
    TextRenderer.draw_text(
        surface,
        f"★ {stage.phase_banner_title} ★",
        INTERNAL_WIDTH // 2,
        box_y + 8,
        size=14,
        color=stage.phase_banner_color,
        align="center",
    )
    if stage.phase_banner_sub:
        TextRenderer.draw_text(
            surface,
            stage.phase_banner_sub,
            INTERNAL_WIDTH // 2,
            box_y + 27,
            size=11,
            color=COLOR_GOLD,
            align="center",
        )


def draw_victory_screen(surface: pygame.Surface, stage) -> None:
    """Renders celebratory Victory Screen upon catching the Fifth Cosmic Seal."""
    overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((10, 16, 26, 185))
    surface.blit(overlay, (0, 0))

    box_w = 480
    box_h = 136
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(16, 24, 38),
        border_color=COLOR_GOLD,
        border_width=2,
    )
    TextRenderer.draw_text(
        surface,
        "★ QUINTO SELO CÓSMICO RESGATADO! ★",
        INTERNAL_WIDTH // 2,
        box_y + 16,
        size=19,
        color=COLOR_GOLD,
        align="center",
    )
    TextRenderer.draw_text(
        surface,
        "O Dragão das Sombras foi selado e a cidade está a salvo!",
        INTERNAL_WIDTH // 2,
        box_y + 44,
        size=13,
        color=COLOR_WHITE,
        align="center",
    )
    stats = (
        f"Críticos na Cabeça: {stage.head_crit_count}   |   Gols no Corpo: {stage.body_goal_count}"
        f"   |   Cidade: {stage.city_hp}/{stage.CITY_MAX_HP}   |   Herói: {stage.hero_hp}/{stage.HERO_MAX_HP}"
    )
    TextRenderer.draw_text(surface, stats, INTERNAL_WIDTH // 2, box_y + 72, size=11, color=COLOR_CYAN, align="center")
    TextRenderer.draw_text(
        surface,
        "[ENTER / ESC] Voltar ao Santuário   |   [R] Revanche",
        INTERNAL_WIDTH // 2,
        box_y + 102,
        size=14,
        color=COLOR_GOLD,
        align="center",
    )


def draw_game_over(surface: pygame.Surface, stage) -> None:
    """Renders Game Over overlay if the City falls or Hero is defeated."""
    overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((14, 12, 22, 185))
    surface.blit(overlay, (0, 0))

    box_w = 430
    box_h = 94
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(24, 16, 28),
        border_color=COLOR_RED,
        border_width=2,
    )
    TextRenderer.draw_text(
        surface,
        stage.fail_reason or "DEFESA QUEBRADA!",
        INTERNAL_WIDTH // 2,
        box_y + 18,
        size=17,
        color=COLOR_RED,
        align="center",
    )
    TextRenderer.draw_text(
        surface,
        "[R] Tentar Novamente   |   [ESC] Voltar ao Santuário",
        INTERNAL_WIDTH // 2,
        box_y + 54,
        size=14,
        color=COLOR_WHITE,
        align="center",
    )


def draw_stage_ui(surface: pygame.Surface, stage) -> None:
    """Renders HUD, active phase transition banner, and victory/game over overlays."""
    draw_hud(surface, stage)
    if stage.phase_banner_timer > 0 and not stage.dragon.is_defeated and not stage.is_dead:
        draw_phase_banner(surface, stage)

    if stage.seal_collected:
        draw_victory_screen(surface, stage)
    elif stage.is_dead:
        draw_game_over(surface, stage)
