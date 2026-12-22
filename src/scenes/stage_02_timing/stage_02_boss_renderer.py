"""
Rendering helpers for BossDarkScythe (Stage 2: Sacred Ruins).
Draws Dark Scythe's shadow, hooded body, glowing eyes/stagger stars, colossal scythe,
and telegraphed danger zone prompts.
"""
import math
import pygame
from src.core.constants import (
    COLOR_BLACK,
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_PINK,
    COLOR_PURPLE,
    COLOR_RED,
    COLOR_WHITE,
)
from src.entities.stage_02_timing.stage_02_boss import BossDarkScythe
from src.shared.ui.text_renderer import TextRenderer


def draw_boss(surface: pygame.Surface, boss: BossDarkScythe, off_x: int, off_y: int):
    """Renders Dark Scythe, its scythe weapon, and active telegraph warnings."""
    if boss.is_dead:
        return

    # Floating bobbing motion when hovering in neutral/windup
    bob = math.sin(boss.anim_time * 3.5) * 6.0 if boss.state != boss.STATE_STAGGERED else 0.0
    stagger_drop = 30.0 if boss.is_staggered else 0.0

    bx = int(boss.x + off_x)
    by = int(boss.ground_y + bob + stagger_drop + off_y)

    # 1. Shadow underneath
    shadow_w = 90 if not boss.is_staggered else 110
    shadow_surf = pygame.Surface((shadow_w, 18), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow_surf, (0, 0, 0, 120), (0, 0, shadow_w, 18))
    surface.blit(shadow_surf, (bx - shadow_w // 2, int(boss.ground_y + off_y - 8)))

    # 2. Boss Body & Robes
    _draw_body(surface, boss, bx, by)

    # 3. Colossal Scythe
    _draw_scythe(surface, boss, bx, by)

    # 4. Telegraphed Warnings (Visible during windup or rhythm combo)
    if boss.state == boss.STATE_WINDUP or (
        boss.state == boss.STATE_ACTIVE and boss.current_attack == boss.ATTACK_TYPE_COMBO
    ):
        _draw_telegraph_warning(surface, boss, bx, by)


def _draw_body(surface: pygame.Surface, boss: BossDarkScythe, bx: int, by: int):
    body_h = boss.BOSS_HEIGHT if not boss.is_staggered else boss.BOSS_HEIGHT - 32
    body_w = boss.BOSS_WIDTH
    top_y = by - body_h

    # Damage flash or standard dark robe colors
    robe_col = COLOR_WHITE if boss.flash_timer > 0 else (26, 20, 36)
    robe_inner = (45, 32, 60) if boss.flash_timer <= 0 else COLOR_PINK

    # Cloak silhouette polygon
    pts = [
        (bx, top_y),                          # Hood top
        (bx + body_w // 2 + 10, top_y + 35),  # Right shoulder
        (bx + body_w // 2 + 20, by),          # Right bottom flare
        (bx - body_w // 2 - 20, by),          # Left bottom flare
        (bx - body_w // 2 - 10, top_y + 35),  # Left shoulder
    ]
    pygame.draw.polygon(surface, robe_col, pts)
    pygame.draw.polygon(surface, robe_inner, pts, width=2)

    # Dark Hood Void
    hood_rect = pygame.Rect(bx - 20, top_y + 12, 40, 32)
    pygame.draw.ellipse(surface, COLOR_BLACK, hood_rect)

    # Glowing Piercing Eyes
    if not boss.is_staggered:
        eye_col = (
            COLOR_RED
            if boss.state == boss.STATE_ACTIVE
            else (COLOR_CYAN if boss.state == boss.STATE_WINDUP else COLOR_PURPLE)
        )
        eye_y = top_y + 24
        pygame.draw.circle(surface, eye_col, (bx - 9, eye_y), 4)
        pygame.draw.circle(surface, eye_col, (bx + 7, eye_y), 4)
        pygame.draw.circle(surface, COLOR_WHITE, (bx - 10, eye_y - 1), 2)
        pygame.draw.circle(surface, COLOR_WHITE, (bx + 6, eye_y - 1), 2)
    else:
        # Dizzy stars when staggered
        star_angle = boss.anim_time * 8.0
        for i in range(3):
            ang = star_angle + i * (2.0 * math.pi / 3.0)
            sx = bx + int(math.cos(ang) * 26)
            sy = top_y + 8 + int(math.sin(ang) * 10)
            pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), 3)


def _draw_scythe(surface: pygame.Surface, boss: BossDarkScythe, bx: int, by: int):
    body_top = by - boss.BOSS_HEIGHT

    if boss.state == boss.STATE_WINDUP:
        if boss.current_attack == boss.ATTACK_TYPE_SWEEP:
            # Scythe held back low near floor
            shaft_start = (bx + 30, by - 15)
            shaft_end = (bx - 40, by + 10)
        elif boss.current_attack == boss.ATTACK_TYPE_SLAM:
            # Scythe raised high over head
            shaft_start = (bx + 15, by - 30)
            shaft_end = (bx - 50, body_top - 65)
        elif boss.current_attack == boss.ATTACK_TYPE_HIGH_SLASH:
            # Scythe held at chest level
            shaft_start = (bx + 40, by - 65)
            shaft_end = (bx - 60, by - 65)
        else:
            # Combo stance
            shaft_start = (bx + 25, by - 40)
            shaft_end = (bx - 65, body_top - 30)

    elif boss.state == boss.STATE_ACTIVE:
        if boss.current_attack == boss.ATTACK_TYPE_SWEEP:
            # Horizontal low floor sweep cutting across left
            shaft_start = (bx + 10, by - 20)
            shaft_end = (bx - 260, by - 8)
        elif boss.current_attack == boss.ATTACK_TYPE_SLAM:
            # Vertical guillotine slamming into the stone floor
            shaft_start = (bx - 20, body_top - 20)
            shaft_end = (bx - 230, by - 4)
        elif boss.current_attack == boss.ATTACK_TYPE_HIGH_SLASH:
            # High horizontal cut
            shaft_start = (bx + 20, by - 60)
            shaft_end = (bx - 250, by - 60)
        else:
            # Combo strike thrust/slash
            shaft_start = (bx, by - 50)
            shaft_end = (bx - 240, by - 40 + (boss.combo_step % 2) * 25)

    elif boss.is_staggered:
        # Dropped scythe on the floor
        shaft_start = (bx + 60, by - 6)
        shaft_end = (bx - 120, by - 6)
    else:
        # Idle ready stance
        shaft_start = (bx + 20, by - 20)
        shaft_end = (bx - 45, body_top - 35)

    # Scythe Dark Wooden Shaft
    pygame.draw.line(surface, (60, 40, 30), shaft_start, shaft_end, 5)

    # Giant Curved Crescent Blade
    blade_col = COLOR_WHITE if boss.state == boss.STATE_ACTIVE else (200, 205, 225)
    edge_col = boss.get_attack_color() if boss.state == boss.STATE_ACTIVE else COLOR_PURPLE

    blade_tip = (shaft_end[0] - 45, shaft_end[1] + 35)
    blade_mid = (shaft_end[0] - 25, shaft_end[1] - 12)
    blade_back = (shaft_end[0] - 8, shaft_end[1] + 12)

    blade_pts = [shaft_end, blade_mid, blade_tip, blade_back]
    pygame.draw.polygon(surface, blade_col, blade_pts)
    pygame.draw.polygon(surface, edge_col, blade_pts, width=2)


def _draw_telegraph_warning(surface: pygame.Surface, boss: BossDarkScythe, bx: int, by: int):
    """Draws visual telegraph zone and prompt instructing player how to react."""
    flash_alpha = int(140 + math.sin(boss.anim_time * 26.0) * 90)

    if boss.current_attack == boss.ATTACK_TYPE_SWEEP:
        # Ground wave danger zone (JUMP OVER IT!)
        warn_w = 340
        warn_h = 32
        warn_surf = pygame.Surface((warn_w, warn_h), pygame.SRCALPHA)
        warn_surf.fill((160, 40, 200, flash_alpha // 3))
        pygame.draw.rect(warn_surf, (220, 80, 255, flash_alpha), (0, 0, warn_w, warn_h), width=2)
        surface.blit(warn_surf, (bx - warn_w, by - warn_h))

        TextRenderer.draw_text(
            surface,
            "▲ PULAR! [SETA CIMA] ▲",
            bx - warn_w // 2,
            by - warn_h - 22,
            size=18,
            color=COLOR_PURPLE,
            align="center",
        )

    elif boss.current_attack == boss.ATTACK_TYPE_SLAM:
        # Vertical crash zone on player's base (STEP BACK / DODGE!)
        warn_w = 120
        warn_h = 130
        warn_surf = pygame.Surface((warn_w, warn_h), pygame.SRCALPHA)
        warn_surf.fill((230, 40, 50, flash_alpha // 3))
        pygame.draw.rect(warn_surf, (255, 90, 100, flash_alpha), (0, 0, warn_w, warn_h), width=2)
        surface.blit(warn_surf, (bx - 320, by - warn_h))

        TextRenderer.draw_text(
            surface,
            "◄ RECUAR! [SETA ESQUERDA] ◄",
            bx - 260,
            by - warn_h - 22,
            size=18,
            color=COLOR_RED,
            align="center",
        )

    elif boss.current_attack == boss.ATTACK_TYPE_HIGH_SLASH:
        # High chest-level danger beam (DUCK / DODGE DOWN!)
        warn_w = 340
        warn_h = 34
        warn_surf = pygame.Surface((warn_w, warn_h), pygame.SRCALPHA)
        warn_surf.fill((240, 190, 50, flash_alpha // 3))
        pygame.draw.rect(warn_surf, (255, 230, 80, flash_alpha), (0, 0, warn_w, warn_h), width=2)
        surface.blit(warn_surf, (bx - warn_w, by - 80))

        TextRenderer.draw_text(
            surface,
            "▼ ABAIXAR! [SETA BAIXO] ▼",
            bx - warn_w // 2,
            by - 104,
            size=18,
            color=COLOR_GOLD,
            align="center",
        )

    elif boss.current_attack == boss.ATTACK_TYPE_COMBO:
        # Rhythm combo pulse (PARRY ON Z!)
        warn_w = 300
        warn_h = 60
        warn_surf = pygame.Surface((warn_w, warn_h), pygame.SRCALPHA)
        warn_surf.fill((40, 180, 220, flash_alpha // 3))
        pygame.draw.rect(warn_surf, (80, 220, 255, flash_alpha), (0, 0, warn_w, warn_h), width=2)
        surface.blit(warn_surf, (bx - warn_w, by - 70))

        prompt = (
            f"★ PARRY NO [Z]! ({boss.combo_step}/3) ★"
            if boss.state == boss.STATE_ACTIVE
            else "★ PREPARE O PARRY [Z]! ★"
        )
        TextRenderer.draw_text(
            surface,
            prompt,
            bx - warn_w // 2,
            by - 94,
            size=18,
            color=COLOR_CYAN,
            align="center",
        )
