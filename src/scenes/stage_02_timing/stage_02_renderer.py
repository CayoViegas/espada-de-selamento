"""
Scene and hero rendering helpers for Stage 2 (Sacred Ruins).
Draws twilight background, stone pillars, floor slabs, hero walk/duel sprites,
walk HUD, cutscene banner, 2nd Cosmic Seal, victory panel, and game-over overlay.
"""
import math
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_BLACK,
    COLOR_LIGHT_GRAY,
    COLOR_BLUE,
)
from src.shared.ui.text_renderer import TextRenderer


def draw_background(surface: pygame.Surface, ground_y: float, off_x: int, off_y: int):
    """Draws the twilight sky, crescent moon, and distant mountain silhouettes."""
    surface.fill((12, 14, 24))

    # Crescent Moon
    pygame.draw.circle(surface, (230, 225, 205), (510 + off_x, 65 + off_y), 26)
    pygame.draw.circle(surface, (12, 14, 24), (501 + off_x, 60 + off_y), 24)

    # Distant mountain silhouettes
    pts = [
        (0, ground_y),
        (90 + off_x, 170),
        (240 + off_x, 210),
        (390 + off_x, 155),
        (530 + off_x, 200),
        (INTERNAL_WIDTH, ground_y),
    ]
    pygame.draw.polygon(surface, (24, 28, 42), pts)


def draw_pillars(surface: pygame.Surface, ground_y: float, off_x: int, off_y: int):
    """Draws the ancient carved stone pillars framing the ruins."""
    pillars = [
        pygame.Rect(18, int(ground_y - 210), 38, 210),
        pygame.Rect(585, int(ground_y - 210), 38, 210),
    ]
    for pillar in pillars:
        draw_p = pillar.move(off_x, off_y)
        pygame.draw.rect(surface, (45, 50, 70), draw_p)
        pygame.draw.rect(surface, (30, 35, 50), draw_p, width=2)
        # Carved runes on stone pillar
        for y_r in range(draw_p.top + 25, draw_p.bottom - 20, 30):
            pygame.draw.line(surface, (60, 95, 130), (draw_p.left + 8, y_r), (draw_p.right - 8, y_r), 2)


def draw_ground(surface: pygame.Surface, ground_y: float, off_y: int):
    """Draws the ground stone slab floor."""
    ground_screen_y = int(ground_y + off_y)
    pygame.draw.rect(
        surface,
        (22, 25, 35),
        (0, ground_screen_y, INTERNAL_WIDTH, INTERNAL_HEIGHT - ground_screen_y),
    )
    pygame.draw.line(surface, (70, 80, 110), (0, ground_screen_y), (INTERNAL_WIDTH, ground_screen_y), 3)


def draw_walk_player(surface: pygame.Surface, stage, off_x: int, off_y: int):
    """Draws the hero during the opening ruins traversal."""
    px = int(stage.walk_x + off_x)
    py = int(stage.GROUND_Y + off_y)
    _render_hero_sprite(surface, stage, px, py, crouch_ratio=0.0)


def draw_duel_player(surface: pygame.Surface, stage, off_x: int, off_y: int):
    """Draws the hero in the fixed duel stance with dodge offsets and invulnerability blink."""
    # Invulnerability blinking
    if stage.invulnerable_timer > 0 and int(pygame.time.get_ticks() / 60) % 2 == 0:
        return

    # Calculate current position based on dodge state
    offset_x = 0.0
    offset_y = 0.0
    crouch_ratio = 0.0

    if stage.dodge_state != stage.DODGE_NONE:
        # Trajectory progress: peak during first part, then return
        if stage.dodge_timer > stage.DODGE_RETURN_TIME:
            progress = 1.0 - (stage.dodge_timer - stage.DODGE_RETURN_TIME) / stage.DODGE_PEAK_TIME
        else:
            progress = stage.dodge_timer / stage.DODGE_RETURN_TIME

        if stage.dodge_state == stage.DODGE_UP:
            offset_y = stage.DODGE_UP_OFFSET * progress
        elif stage.dodge_state == stage.DODGE_DOWN:
            offset_y = stage.DODGE_DOWN_OFFSET * progress
            crouch_ratio = progress
        elif stage.dodge_state == stage.DODGE_BACK:
            offset_x = stage.DODGE_BACK_OFFSET * progress

    px = int(stage.PLAYER_BASE_X + offset_x + off_x)
    py = int(stage.PLAYER_BASE_Y + offset_y + off_y)

    _render_hero_sprite(surface, stage, px, py, crouch_ratio)


def _render_hero_sprite(surface: pygame.Surface, stage, px: int, py: int, crouch_ratio: float):
    # Shadow
    shadow_w = 36 if crouch_ratio < 0.5 else 44
    shadow_surf = pygame.Surface((shadow_w, 10), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow_surf, (0, 0, 0, 110), (0, 0, shadow_w, 10))
    surface.blit(shadow_surf, (px - shadow_w // 2, int(stage.GROUND_Y - 4)))

    # Height adjusting for crouching/ducking
    curr_h = int(stage.PLAYER_HEIGHT * (1.0 - crouch_ratio * 0.45))
    top_y = py - curr_h

    # Cape & Tunic
    tunic_color = COLOR_CYAN if stage.is_parrying else COLOR_BLUE
    tunic_rect = pygame.Rect(px - stage.PLAYER_WIDTH // 2, top_y + 16, stage.PLAYER_WIDTH, curr_h - 16)
    pygame.draw.rect(surface, tunic_color, tunic_rect, border_radius=4)
    pygame.draw.rect(surface, COLOR_WHITE, tunic_rect, width=2, border_radius=4)

    # Hero Cape
    cape_pts = [
        (px - stage.PLAYER_WIDTH // 2, top_y + 18),
        (px - stage.PLAYER_WIDTH // 2 - 14, py - 4),
        (px - 4, py - 2),
        (px - 2, top_y + 20),
    ]
    pygame.draw.polygon(surface, (30, 45, 90), cape_pts)

    # Head & Eyes
    head_radius = 11
    head_center = (px, top_y + 11)
    pygame.draw.circle(surface, (235, 205, 175), head_center, head_radius)
    # Eye facing right
    pygame.draw.circle(surface, COLOR_WHITE, (px + 4, top_y + 10), 3)
    pygame.draw.circle(surface, COLOR_BLACK, (px + 5, top_y + 10), 1)

    # Parry Guard Stance
    if stage.is_parrying:
        guard_rect = pygame.Rect(px + 10, top_y + 4, 18, curr_h)
        glow_surf = pygame.Surface((guard_rect.width + 16, guard_rect.height + 16), pygame.SRCALPHA)
        pygame.draw.rect(
            glow_surf,
            (60, 200, 220, 160),
            (0, 0, guard_rect.width + 16, guard_rect.height + 16),
            border_radius=6,
        )
        surface.blit(glow_surf, (guard_rect.left - 8, guard_rect.top - 8))
        pygame.draw.rect(surface, COLOR_WHITE, guard_rect, width=2, border_radius=4)

    # Sword Attack Arc
    if stage.is_attacking:
        arc_w = stage.SWORD_REACH
        arc_h = 70
        arc_surf = pygame.Surface((arc_w, arc_h), pygame.SRCALPHA)
        arc_col = (255, 220, 80, 230) if stage.boss.is_staggered else (150, 230, 255, 230)
        pygame.draw.arc(arc_surf, arc_col, (0, 0, arc_w, arc_h), -math.pi / 2, math.pi / 2, 4)
        surface.blit(arc_surf, (px + 10, top_y))


def draw_walk_hud(surface: pygame.Surface):
    """Draws the title panel and movement prompt during the walk phase."""
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(16, 12, 340, 28),
        bg_color=(20, 24, 34),
        border_color=COLOR_CYAN,
        border_width=1,
    )
    TextRenderer.draw_text(surface, "STAGE 2: RUÍNAS SAGRADAS (TRAVESSIA)", 26, 18, size=16, color=COLOR_CYAN)

    hint = "[SETA DIREITA / D] Avançar pelas Ruínas Sagradas"
    TextRenderer.draw_text(
        surface,
        hint,
        INTERNAL_WIDTH // 2,
        INTERNAL_HEIGHT - 18,
        size=15,
        color=COLOR_LIGHT_GRAY,
        align="center",
    )


def draw_cutscene_banner(surface: pygame.Surface):
    """Draws the Dark Scythe appearance cutscene banner."""
    TextRenderer.draw_panel(
        surface,
        pygame.Rect((INTERNAL_WIDTH - 440) // 2, 45, 440, 36),
        bg_color=(25, 18, 30),
        border_color=COLOR_RED,
        border_width=2,
    )
    TextRenderer.draw_text(
        surface,
        "A FOICE SOMBRIA SE MANIFESTA NAS RUÍNAS!",
        INTERNAL_WIDTH // 2,
        63,
        size=18,
        color=COLOR_RED,
        align="center",
    )


def draw_cosmic_seal(
    surface: pygame.Surface,
    ground_y: float,
    seal_collected: bool,
    off_x: int,
    off_y: int,
):
    """Draws the floating 2nd Cosmic Seal reward upon defeating Dark Scythe."""
    seal_x = int(420 + off_x)
    bob = math.sin(pygame.time.get_ticks() / 200.0) * 5
    seal_y = int(ground_y - 50 + bob + off_y)

    pygame.draw.circle(surface, COLOR_GOLD, (seal_x, seal_y), 16, width=3)
    pygame.draw.circle(surface, COLOR_PURPLE, (seal_x, seal_y), 10)
    pygame.draw.circle(surface, COLOR_CYAN, (seal_x, seal_y), 5)

    if not seal_collected:
        TextRenderer.draw_text(
            surface,
            "★ SEGUNDO SELO CÓSMICO ★ (PRESSIONE [X] PARA COLETAR)",
            seal_x,
            seal_y - 28,
            size=16,
            color=COLOR_GOLD,
            align="center",
        )


def draw_victory_screen(surface: pygame.Surface, seal_collected: bool):
    """Draws the stage victory confirmation modal once the 2nd seal is collected."""
    if not seal_collected:
        return

    box_w = 440
    box_h = 105
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(20, 30, 48),
        border_color=COLOR_GOLD,
        border_width=2,
    )
    TextRenderer.draw_text(
        surface,
        "SEGUNDO SELO CÓSMICO RESGATADO!",
        INTERNAL_WIDTH // 2,
        box_y + 18,
        size=20,
        color=COLOR_GOLD,
        align="center",
    )
    TextRenderer.draw_text(
        surface,
        "Dark Scythe foi selado e as ruínas repousam em paz.",
        INTERNAL_WIDTH // 2,
        box_y + 44,
        size=15,
        color=COLOR_WHITE,
        align="center",
    )
    TextRenderer.draw_text(
        surface,
        "[ESC] Voltar ao Santuário   |   [R] Jogar o Duelo Novamente",
        INTERNAL_WIDTH // 2,
        box_y + 74,
        size=15,
        color=COLOR_CYAN,
        align="center",
    )


def draw_game_over_screen(surface: pygame.Surface):
    """Draws the game-over dimmed overlay and quick-retry prompt."""
    overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((15, 10, 22, 190))
    surface.blit(overlay, (0, 0))

    box_w = 400
    box_h = 88
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(28, 18, 30),
        border_color=COLOR_RED,
        border_width=2,
    )
    TextRenderer.draw_text(
        surface,
        "VOCÊ SUCUMBIU À FOICE SOMBRIA",
        INTERNAL_WIDTH // 2,
        box_y + 18,
        size=20,
        color=COLOR_RED,
        align="center",
    )
    TextRenderer.draw_text(
        surface,
        "[R] Reiniciar Duelo Instantaneamente   |   [ESC] Santuário",
        INTERNAL_WIDTH // 2,
        box_y + 50,
        size=15,
        color=COLOR_WHITE,
        align="center",
    )
