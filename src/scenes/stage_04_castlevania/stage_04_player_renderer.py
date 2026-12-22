"""
Hero sprite, dash afterimages, flowing cape, and 4 sword slash arc renderers
for Stage 04 (Citadel of the Forgotten).
"""
import math
import pygame
from src.core.constants import (
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_CYAN,
    COLOR_BLUE,
    COLOR_BLACK,
    COLOR_ORANGE,
)
from src.entities.stage_04_castlevania.stage_04_player import CitadelPlayer


def draw_player(surface: pygame.Surface, player: CitadelPlayer, cam_x: int, cam_y: int) -> None:
    """Renders afterimages, hero body, flowing cape, and animated 3-hit sword slash arcs."""
    # 1. Dash / Dash-Jump Afterimage Trail
    for img in player.afterimages:
        alpha = int(150 * (img.timer / img.max_timer))
        ax = int(img.x - cam_x)
        ay = int(img.y - cam_y)
        ghost = pygame.Surface((player.WIDTH, player.HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(ghost, (*player.COLOR_AFTERIMAGE, alpha), (0, 0, player.WIDTH, player.HEIGHT), border_radius=3)
        surface.blit(ghost, (ax - player.WIDTH // 2, ay - player.HEIGHT))

    px = int(player.x - cam_x)
    py = int(player.y - cam_y)

    # 2-4. Hero Body (curls into a spinning orb during Sonic-style Air Slash!)
    if player.combo_step == player.COMBO_AIR_SLASH:
        spin_cy = py - player.HEIGHT // 2
        pygame.draw.circle(surface, player.COLOR_TUNIC, (px, spin_cy), 10)
        pygame.draw.circle(surface, player.COLOR_CAPE, (px, spin_cy), 7, width=2)
        pygame.draw.circle(surface, COLOR_WHITE, (px, spin_cy), 10, width=1)
    else:
        # 2. Flowing Crimson Scarf / Cape
        wave = (
            math.sin(player.anim_time * 14.0) * 3.0
            if (abs(player.vx) > 10 or not player.is_grounded)
            else math.sin(player.anim_time * 4.0) * 1.5
        )
        cape_len = 16 if (player.is_dashing or player.is_dash_jumping) else 10
        cape_pts = [
            (px - player.facing * 4, py - player.HEIGHT + 9),
            (px - player.facing * (4 + cape_len), py - player.HEIGHT + 13 + int(wave)),
            (px - player.facing * (2 + cape_len // 2), py - player.HEIGHT + 19 + int(wave * 0.5)),
            (px - player.facing * 2, py - player.HEIGHT + 15),
        ]
        pygame.draw.polygon(surface, player.COLOR_CAPE, cape_pts)

        # 3. Hero Body (slight lean forward while dashing)
        lean_h = player.HEIGHT - 3 if player.is_dashing else player.HEIGHT
        body_rect = pygame.Rect(px - player.WIDTH // 2, py - lean_h + 7, player.WIDTH, lean_h - 7)
        pygame.draw.rect(surface, player.COLOR_TUNIC, body_rect, border_radius=3)
        pygame.draw.rect(surface, COLOR_WHITE, body_rect, width=1, border_radius=3)

        # Belt accent
        pygame.draw.line(surface, COLOR_GOLD, (body_rect.left + 2, py - 8), (body_rect.right - 2, py - 8), 2)

        # 4. Head & Eyes
        head_y = py - lean_h + 5
        pygame.draw.circle(surface, player.COLOR_SKIN, (px, head_y), 6)
        # Helmet / Hair crest
        pygame.draw.arc(surface, COLOR_BLUE, (px - 7, head_y - 7, 14, 12), 0.1, math.pi - 0.1, 3)
        eye_x = px + player.facing * 3
        pygame.draw.circle(surface, COLOR_WHITE, (eye_x, head_y), 2)
        pygame.draw.circle(surface, COLOR_BLACK, (eye_x + player.facing, head_y), 1)

    # 5. Sword Slash Arc Visuals (distinct per combo step!)
    if player.is_attacking and player.sword_hitbox:
        _draw_sword_arc(surface, player, cam_x, cam_y)


def _draw_sword_arc(surface: pygame.Surface, player: CitadelPlayer, cam_x: int, cam_y: int) -> None:
    """Renders distinct crescent sword slash arcs for Cut 1, Cut 2, Cut 3 Finisher, and Air Slash."""
    hb = player.sword_hitbox.move(-cam_x, -cam_y)
    progress = 1.0 - (player.attack_timer / max(0.01, player.attack_duration))
    alpha = int(max(40, (1.0 - progress * 0.65) * 245))

    arc_surf = pygame.Surface((hb.width, hb.height), pygame.SRCALPHA)

    if player.combo_step == player.COMBO_CUT_1:
        col = (*COLOR_CYAN, alpha)
        width = 4
        if player.facing > 0:
            pygame.draw.arc(arc_surf, col, (-hb.width // 2, 0, int(hb.width * 1.45), hb.height), -0.8, 0.9, width)
            pygame.draw.line(arc_surf, (*COLOR_WHITE, alpha), (2, hb.height // 2 - 4), (hb.width - 3, hb.height // 2 + 4), 2)
        else:
            pygame.draw.arc(arc_surf, col, (0, 0, int(hb.width * 1.45), hb.height), math.pi - 0.9, math.pi + 0.8, width)
            pygame.draw.line(arc_surf, (*COLOR_WHITE, alpha), (hb.width - 2, hb.height // 2 - 4), (3, hb.height // 2 + 4), 2)

    elif player.combo_step == player.COMBO_CUT_2:
        col = (*player.COLOR_CUT_2, alpha)
        width = 5
        if player.facing > 0:
            pygame.draw.arc(arc_surf, col, (-hb.width // 2, -2, int(hb.width * 1.45), hb.height + 4), -1.1, 1.3, width)
            pygame.draw.line(arc_surf, (*COLOR_WHITE, alpha), (4, hb.height - 4), (hb.width - 3, 4), 2)
        else:
            pygame.draw.arc(arc_surf, col, (0, -2, int(hb.width * 1.45), hb.height + 4), math.pi - 1.3, math.pi + 1.1, width)
            pygame.draw.line(arc_surf, (*COLOR_WHITE, alpha), (hb.width - 4, hb.height - 4), (3, 4), 2)

    elif player.combo_step == player.COMBO_CUT_3:
        # Massive Golden Finisher Crescent!
        outer_col = (*COLOR_ORANGE, alpha // 2)
        core_col = (*COLOR_GOLD, alpha)
        if player.facing > 0:
            pygame.draw.arc(arc_surf, outer_col, (-hb.width // 2, 0, int(hb.width * 1.48), hb.height), -1.35, 1.35, 9)
            pygame.draw.arc(arc_surf, core_col, (-hb.width // 2, 0, int(hb.width * 1.48), hb.height), -1.25, 1.25, 5)
            pygame.draw.arc(arc_surf, (*COLOR_WHITE, alpha), (-hb.width // 2 + 3, 3, int(hb.width * 1.42), hb.height - 6), -1.0, 1.0, 2)
        else:
            pygame.draw.arc(arc_surf, outer_col, (0, 0, int(hb.width * 1.48), hb.height), math.pi - 1.35, math.pi + 1.35, 9)
            pygame.draw.arc(arc_surf, core_col, (0, 0, int(hb.width * 1.48), hb.height), math.pi - 1.25, math.pi + 1.25, 5)
            pygame.draw.arc(arc_surf, (*COLOR_WHITE, alpha), (3, 3, int(hb.width * 1.42), hb.height - 6), math.pi - 1.0, math.pi + 1.0, 2)

    else:  # COMBO_AIR_SLASH (360-degree Sonic-style circular rolling slash)
        r = player.AIR_SLASH_RADIUS
        center = (r, r)

        # Soft outer energy halo showing the full circular hitbox
        pygame.draw.circle(arc_surf, (*COLOR_CYAN, alpha // 3), center, r)
        pygame.draw.circle(arc_surf, (*COLOR_CYAN, alpha), center, r, width=2)

        # Two opposing spinning crescent slash blades orbiting at high speed
        base_angle = -progress * 2.0 * math.pi * player.AIR_SLASH_SPIN_ROTATIONS * player.facing
        ring_rect = pygame.Rect(1, 1, r * 2 - 2, r * 2 - 2)
        inner_rect = pygame.Rect(5, 5, r * 2 - 10, r * 2 - 10)

        for offset in (0.0, math.pi):
            start = base_angle + offset
            end = start + 1.85
            pygame.draw.arc(arc_surf, (*player.COLOR_CUT_2, alpha), ring_rect, start, end, 4)
            pygame.draw.arc(arc_surf, (*COLOR_WHITE, alpha), inner_rect, start + 0.25, end - 0.15, 2)

    surface.blit(arc_surf, hb.topleft)
