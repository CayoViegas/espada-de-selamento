"""
Visual renderer and Boss HP gauge for The Crimson Warden (CitadelWarden)
and its hazard waves in Stage 04 (Citadel of the Forgotten).
"""
import math
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_ORANGE,
    COLOR_PINK,
    COLOR_LIGHT_GRAY,
)
from src.shared.ui.text_renderer import TextRenderer
from src.entities.stage_04_castlevania.stage_04_boss import (
    BossHazardWave,
    CitadelWarden,
)


def draw_hazard_wave(surface: pygame.Surface, wave: BossHazardWave, cam_x: int, cam_y: int) -> None:
    """Renders a boss ground shockwave or crescent energy blade."""
    sx = int(wave.x - cam_x)
    sy = int(wave.y - cam_y)

    if wave.wave_type == BossHazardWave.TYPE_SHOCKWAVE:
        # Jagged surging crimson/orange floor shockwave
        flicker = int(math.sin(wave.anim_time * 30.0) * 3)
        pts = [
            (sx - 12, sy),
            (sx - 5, sy - 14 - flicker),
            (sx + wave.direction * 4, sy - 20 + flicker),
            (sx + 12, sy),
        ]
        pygame.draw.polygon(surface, COLOR_ORANGE, pts)
        inner = [
            (sx - 6, sy),
            (sx + wave.direction * 2, sy - 12),
            (sx + 6, sy),
        ]
        pygame.draw.polygon(surface, COLOR_GOLD, inner)
    else:
        # Glowing crescent energy blade
        rect = wave.get_rect().move(-cam_x, -cam_y)
        arc_surf = pygame.Surface((rect.width + 8, rect.height + 4), pygame.SRCALPHA)
        if wave.direction > 0:
            pygame.draw.arc(arc_surf, (*COLOR_RED, 235), (-8, 2, rect.width + 8, rect.height), -1.3, 1.3, 5)
            pygame.draw.arc(arc_surf, (*COLOR_GOLD, 245), (-6, 4, rect.width + 4, rect.height - 4), -1.1, 1.1, 2)
        else:
            pygame.draw.arc(arc_surf, (*COLOR_RED, 235), (6, 2, rect.width + 8, rect.height), math.pi - 1.3, math.pi + 1.3, 5)
            pygame.draw.arc(arc_surf, (*COLOR_GOLD, 245), (8, 4, rect.width + 4, rect.height - 4), math.pi - 1.1, math.pi + 1.1, 2)
        surface.blit(arc_surf, (rect.left - 4, rect.top - 2))


def draw_boss(surface: pygame.Surface, boss: CitadelWarden, cam_x: int, cam_y: int) -> None:
    """Renders afterimages, Crimson Warden knight body, greatsword, telegraphs, and hazard waves."""
    # 1. Draw active shockwaves & energy blades
    for w in boss.waves:
        draw_hazard_wave(surface, w, cam_x, cam_y)

    if boss.state in (boss.STATE_DORMANT, boss.STATE_DEFEATED):
        return

    # 2. Crimson Dash Afterimages
    for img in boss.afterimages:
        alpha = int(140 * (img.timer / img.max_timer))
        ax = int(img.x - cam_x)
        ay = int(img.y - cam_y)
        ghost = pygame.Surface((boss.WIDTH, boss.HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(ghost, (220, 45, 65, alpha), (0, 0, boss.WIDTH, boss.HEIGHT), border_radius=4)
        surface.blit(ghost, (ax - boss.WIDTH // 2, ay - boss.HEIGHT))

    bx = int(boss.x - cam_x)
    by = int(boss.y - cam_y)

    # 3. Ground Shadow
    shadow_y = int(boss.floor_y - cam_y - 3)
    shadow = pygame.Surface((36, 8), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 120), (0, 0, 36, 8))
    surface.blit(shadow, (bx - 18, shadow_y))

    # 4. Phase 2 Enrage Halo
    if boss.is_phase_2:
        aura = pygame.Surface((56, 60), pygame.SRCALPHA)
        aura_alpha = int(55 + math.sin(boss.anim_time * 12.0) * 25)
        pygame.draw.ellipse(aura, (230, 40, 60, aura_alpha), (0, 0, 56, 60))
        surface.blit(aura, (bx - 28, by - 54))

    # 5. Billowing Crimson Cloak
    cape_wave = int(math.sin(boss.anim_time * 10.0) * 4.0)
    cape_pts = [
        (bx - boss.facing * 4, by - 36),
        (bx - boss.facing * 24, by - 22 + cape_wave),
        (bx - boss.facing * 20, by - 3),
        (bx - boss.facing * 4, by - 8),
    ]
    pygame.draw.polygon(surface, boss.COLOR_CAPE_CRIMSON, cape_pts)

    # 6. Heavy Gothic Plate Armor
    armor_col = COLOR_WHITE if boss.flash_timer > 0 else boss.COLOR_ARMOR_MID
    dark_col = COLOR_PINK if boss.flash_timer > 0 else boss.COLOR_ARMOR_DARK
    crouch = 6 if (boss.state == boss.STATE_WINDUP and boss.current_attack == boss.ATTACK_DASH_CLEAVE) else 0

    torso = pygame.Rect(bx - 11, by - 34 + crouch, 22, 26 - crouch)
    pygame.draw.rect(surface, armor_col, torso, border_radius=4)
    pygame.draw.rect(surface, boss.COLOR_ARMOR_TRIM, torso, width=2, border_radius=4)
    # Pauldrons
    pygame.draw.circle(surface, dark_col, (bx - 11, by - 30 + crouch), 6)
    pygame.draw.circle(surface, dark_col, (bx + 11, by - 30 + crouch), 6)
    # Boots
    pygame.draw.rect(surface, dark_col, (bx - 10, by - 10, 8, 10), border_radius=2)
    pygame.draw.rect(surface, dark_col, (bx + 2, by - 10, 8, 10), border_radius=2)

    # 7. Horned Gothic Helm & Visor Glow
    helm_y = by - 40 + crouch
    pygame.draw.circle(surface, dark_col, (bx, helm_y), 9)
    pygame.draw.circle(surface, boss.COLOR_ARMOR_TRIM, (bx, helm_y), 9, width=1)
    # Twin metallic horns
    pygame.draw.polygon(surface, COLOR_LIGHT_GRAY, [(bx - 6, helm_y - 5), (bx - 13, helm_y - 14), (bx - 2, helm_y - 8)])
    pygame.draw.polygon(surface, COLOR_LIGHT_GRAY, [(bx + 6, helm_y - 5), (bx + 13, helm_y - 14), (bx + 2, helm_y - 8)])
    # Piercing Crimson Eye Slit
    eye_col = COLOR_GOLD if boss.state == boss.STATE_WINDUP else COLOR_RED
    pygame.draw.line(surface, eye_col, (bx + boss.facing * 2, helm_y), (bx + boss.facing * 7, helm_y), 3)

    # 8. Colossal Crimson Greatsword
    if boss.state == boss.STATE_WINDUP and boss.current_attack == boss.ATTACK_SHOCKWAVE_SLAM:
        # Held skyward overhead
        pygame.draw.line(surface, boss.COLOR_BLADE_STEEL, (bx, by - 38), (bx, by - 78), 4)
        pygame.draw.line(surface, COLOR_GOLD, (bx - 8, by - 42), (bx + 8, by - 42), 3)
    elif boss.active_sword_hitbox is not None:
        # Active sweeping crimson greatsword cleave arc
        hb = boss.active_sword_hitbox.move(-cam_x, -cam_y)
        arc_surf = pygame.Surface((hb.width, hb.height), pygame.SRCALPHA)
        if boss.facing > 0:
            pygame.draw.arc(arc_surf, (*COLOR_RED, 230), (-hb.width // 2, 0, int(hb.width * 1.45), hb.height), -1.2, 1.2, 7)
            pygame.draw.arc(arc_surf, (*COLOR_GOLD, 240), (-hb.width // 2 + 2, 2, int(hb.width * 1.4), hb.height - 4), -1.0, 1.0, 3)
        else:
            pygame.draw.arc(arc_surf, (*COLOR_RED, 230), (0, 0, int(hb.width * 1.45), hb.height), math.pi - 1.2, math.pi + 1.2, 7)
            pygame.draw.arc(arc_surf, (*COLOR_GOLD, 240), (2, 2, int(hb.width * 1.4), hb.height - 4), math.pi - 1.0, math.pi + 1.0, 3)
        surface.blit(arc_surf, hb.topleft)
    else:
        # Ready stance angled blade
        sword_base = (bx + boss.facing * 8, by - 22 + crouch)
        sword_tip = (bx + boss.facing * 32, by - 46 + crouch)
        pygame.draw.line(surface, boss.COLOR_BLADE_STEEL, sword_base, sword_tip, 4)
        pygame.draw.line(surface, COLOR_RED, sword_base, sword_tip, 1)

    # 9. Crisp Windup Telegraph Callout
    if boss.state == boss.STATE_WINDUP:
        if boss.current_attack == boss.ATTACK_DASH_CLEAVE:
            warn_txt, warn_col = "► INVESTIDA!", COLOR_RED
        elif boss.current_attack == boss.ATTACK_SHOCKWAVE_SLAM:
            warn_txt, warn_col = "▼ ONDA DE CHOQUE!", COLOR_ORANGE
        else:
            warn_txt, warn_col = "★ LÂMINAS!", COLOR_GOLD
        TextRenderer.draw_text(surface, warn_txt, bx, by - 64, size=12, color=warn_col, align="center")


def draw_boss_hud(surface: pygame.Surface, boss: CitadelWarden) -> None:
    """Draws the classic Mega Man / Castlevania Boss Vitality Bar."""
    if boss.state in (boss.STATE_DORMANT, boss.STATE_DEFEATED):
        return

    bar_w = 280
    bar_h = 10
    bar_x = (INTERNAL_WIDTH - bar_w) // 2
    bar_y = 76

    title = "GUARDIÃO DA CIDADELA (FÚRIA)" if boss.is_phase_2 else "GUARDIÃO DA CIDADELA"
    title_col = COLOR_ORANGE if boss.is_phase_2 else COLOR_RED
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(bar_x - 10, bar_y - 18, bar_w + 20, 34),
        bg_color=(20, 12, 22),
        border_color=title_col,
        border_width=1,
    )
    TextRenderer.draw_text(surface, title, INTERNAL_WIDTH // 2, bar_y - 14, size=12, color=title_col, align="center")

    pygame.draw.rect(surface, (30, 18, 28), (bar_x, bar_y, bar_w, bar_h))
    fill_w = max(0, int(bar_w * boss.display_hp_ratio))
    if fill_w > 0:
        fill_col = COLOR_ORANGE if boss.is_phase_2 else COLOR_RED
        pygame.draw.rect(surface, fill_col, (bar_x, bar_y, fill_w, bar_h))
        pygame.draw.line(surface, COLOR_GOLD, (bar_x, bar_y + 1), (bar_x + fill_w, bar_y + 1), 1)
    pygame.draw.rect(surface, COLOR_GOLD, (bar_x, bar_y, bar_w, bar_h), width=1)
