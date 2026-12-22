"""Renderer and boss HUD for the Shadow Dragon in Stage 05 (Forest Hill Arena)."""
import math
import pygame
from src.core.constants import (
    COLOR_GOLD,
    COLOR_ORANGE,
    COLOR_PINK,
    COLOR_PURPLE,
    COLOR_RED,
    COLOR_WHITE,
    INTERNAL_WIDTH,
)
from src.entities.stage_05_pong.stage_05_boss import ShadowDragon
from src.shared.ui.text_renderer import TextRenderer

# Shadow Dragon Visual Palette & Animation Frequency
COLOR_SCALE_DARK = (26, 20, 38)
COLOR_SCALE_MID = (48, 34, 68)
COLOR_SCALE_HIGHLIGHT = (82, 54, 112)
COLOR_WING_MEMBRANE = (64, 24, 58)
COLOR_WING_PHASE_2 = (86, 26, 62)
COLOR_WING_PHASE_3 = (116, 22, 46)
COLOR_HORN = (175, 168, 192)
WING_FLAP_FREQ_BY_PHASE = {1: 4.5, 2: 6.4, 3: 8.6}


def draw_shadow_dragon(surface: pygame.Surface, dragon: ShadowDragon, off_x: int, off_y: int) -> None:
    """Renders the colossal Shadow Dragon Body, beating wings, sinuous neck, and Head Paddle."""
    if dragon.is_defeated:
        return

    body_x = int(dragon.BODY_GOAL_X + off_x)
    top_y = int(dragon.arena_top + off_y)
    bot_y = int(dragon.arena_bottom + off_y)
    center_y = (top_y + bot_y) // 2

    # 1. Colossal Beating Dragon Wings & Looming Shadow Body (Goal Zone: x >= BODY_GOAL_X)
    flap_freq = WING_FLAP_FREQ_BY_PHASE[dragon.phase]
    wing_flap = int(math.sin(dragon.anim_time * flap_freq) * (14 + dragon.phase * 2))
    body_col = COLOR_WHITE if dragon.body_flash_timer > 0 else COLOR_SCALE_DARK
    scale_col = COLOR_PINK if dragon.body_flash_timer > 0 else COLOR_SCALE_MID

    if dragon.body_flash_timer > 0:
        wing_col = COLOR_RED
    elif dragon.phase == 3:
        wing_col = COLOR_WING_PHASE_3
    elif dragon.phase == 2:
        wing_col = COLOR_WING_PHASE_2
    else:
        wing_col = COLOR_WING_MEMBRANE

    # Phase 2/3 Enraged Shadow Aura behind Body Goal line
    if dragon.phase >= 2:
        aura_w = 24 if dragon.phase == 2 else 36
        aura_col = COLOR_ORANGE if dragon.phase == 2 else COLOR_RED
        pulse = int(42 + math.sin(dragon.anim_time * 9.0) * 20)
        aura_surf = pygame.Surface((aura_w, bot_y - top_y), pygame.SRCALPHA)
        aura_surf.fill((*aura_col, max(20, pulse)))
        surface.blit(aura_surf, (body_x - aura_w, top_y))

    # Upper & Lower giant wing silhouettes extending behind the goal line
    upper_wing = [
        (body_x + 8, center_y - 25),
        (body_x - 36, top_y + 12 + wing_flap),
        (INTERNAL_WIDTH, top_y + 4),
        (INTERNAL_WIDTH, center_y),
    ]
    lower_wing = [
        (body_x + 8, center_y + 25),
        (body_x - 36, bot_y - 12 - wing_flap),
        (INTERNAL_WIDTH, bot_y - 4),
        (INTERNAL_WIDTH, center_y),
    ]
    pygame.draw.polygon(surface, wing_col, upper_wing)
    pygame.draw.polygon(surface, wing_col, lower_wing)
    pygame.draw.polygon(surface, COLOR_SCALE_HIGHLIGHT, upper_wing, width=1)
    pygame.draw.polygon(surface, COLOR_SCALE_HIGHLIGHT, lower_wing, width=1)

    # Massive Shadow Dragon Torso Wall (Body Goal Zone!)
    body_rect = pygame.Rect(body_x, top_y + 2, INTERNAL_WIDTH - body_x, bot_y - top_y - 4)
    pygame.draw.rect(surface, body_col, body_rect)
    border_col = COLOR_WHITE if dragon.body_flash_timer > 0 else (COLOR_RED if dragon.phase == 3 else COLOR_PURPLE)
    pygame.draw.line(surface, border_col, (body_x, top_y + 2), (body_x, bot_y - 2), 3)

    # Glowing ribbed chest scales along the Body Goal line
    node_col = (
        COLOR_GOLD
        if dragon.body_flash_timer > 0
        else (COLOR_RED if dragon.phase == 3 else (COLOR_ORANGE if dragon.phase == 2 else (110, 42, 130)))
    )
    for sy in range(top_y + 18, bot_y - 14, 24):
        pygame.draw.arc(surface, scale_col, (body_x + 4, sy - 8, 34, 18), math.pi * 0.6, math.pi * 1.4, 3)
        pygame.draw.circle(surface, node_col, (body_x + 22, sy), 3)

    # 2. Sinuous Segmented Dragon Neck connecting Torso -> Moving Head Paddle
    hx = int(dragon.HEAD_X + off_x)
    hy = int(dragon.head_y + off_y)
    neck_start = (body_x + 12, center_y)
    for i in range(1, 5):
        t = i / 5.0
        nx = int(neck_start[0] + (hx + 10 - neck_start[0]) * t)
        ny = int(neck_start[1] + (hy - neck_start[1]) * t + math.sin(dragon.anim_time * 5.0 + i) * 4.0)
        seg_r = int(14 - i * 1.2)
        pygame.draw.circle(surface, COLOR_SCALE_MID, (nx, ny), seg_r)
        pygame.draw.circle(surface, COLOR_SCALE_HIGHLIGHT, (nx, ny), seg_r, width=1)

    # 3. Horned Shadow Dragon HEAD (The Opposing Pong Paddle!)
    head_rect = dragon.get_head_rect().move(off_x, off_y)
    head_col = COLOR_WHITE if dragon.head_flash_timer > 0 else COLOR_SCALE_MID
    jaw_open = 8 if dragon.phase_roar_timer > 0 else (6 if dragon.charge_type != dragon.CHARGE_NONE else 2)

    # Subtle paddle boundary glow so player clearly sees the Head's Pong paddle reach
    paddle_glow = pygame.Surface((head_rect.width + 8, head_rect.height + 8), pygame.SRCALPHA)
    if dragon.head_flash_timer > 0:
        glow_col = COLOR_GOLD
    elif dragon.phase == 3:
        glow_col = COLOR_RED
    elif dragon.phase == 2:
        glow_col = COLOR_ORANGE
    else:
        glow_col = COLOR_PURPLE
    pygame.draw.rect(paddle_glow, (*glow_col, 72), (0, 0, head_rect.width + 8, head_rect.height + 8), border_radius=8)
    surface.blit(paddle_glow, (head_rect.left - 4, head_rect.top - 4))

    # Swept Back Horns (top & bottom of head paddle!)
    horn_col = COLOR_GOLD if dragon.phase == 3 else COLOR_HORN
    top_horn = [(hx + 2, head_rect.top + 8), (hx + 24, head_rect.top - 10), (hx + 12, head_rect.top + 18)]
    bot_horn = [(hx + 2, head_rect.bottom - 8), (hx + 24, head_rect.bottom + 10), (hx + 12, head_rect.bottom - 18)]
    pygame.draw.polygon(surface, horn_col, top_horn)
    pygame.draw.polygon(surface, horn_col, bot_horn)

    # Upper Cranium & Snout
    upper_snout = [
        (head_rect.left, hy - 2 - jaw_open),
        (head_rect.left + 8, head_rect.top + 4),
        (head_rect.right, head_rect.top + 6),
        (head_rect.right, hy - 1),
    ]
    pygame.draw.polygon(surface, head_col, upper_snout)
    outline_col = COLOR_GOLD if dragon.head_flash_timer > 0 else (COLOR_RED if dragon.phase == 3 else COLOR_SCALE_HIGHLIGHT)
    pygame.draw.polygon(surface, outline_col, upper_snout, width=2)

    # Lower Jaw
    lower_jaw = [
        (head_rect.left + 4, hy + 2 + jaw_open),
        (head_rect.right, hy + 2),
        (head_rect.right, head_rect.bottom - 6),
        (head_rect.left + 10, head_rect.bottom - 4),
    ]
    pygame.draw.polygon(surface, COLOR_SCALE_DARK if dragon.head_flash_timer <= 0 else COLOR_PINK, lower_jaw)
    pygame.draw.polygon(surface, outline_col, lower_jaw, width=2)

    # Fierce Glowing Dragon Eye
    eye_col = COLOR_GOLD if (dragon.head_stun_timer > 0 or dragon.phase >= 2) else COLOR_RED
    pygame.draw.polygon(surface, eye_col, [(hx - 6, hy - 12), (hx + 4, hy - 16), (hx + 2, hy - 9)])
    pygame.draw.circle(surface, COLOR_WHITE, (hx - 2, hy - 12), 1)

    # Telegraphed Mouth Charge Orb / Combined Volley Dual-Ring!
    if dragon.charge_type != dragon.CHARGE_NONE:
        mx, my = head_rect.left - 2, hy + 2
        charge_r = 5 + int(math.sin(dragon.anim_time * 32.0) * 2)
        if dragon.charge_type == dragon.CHARGE_ORB:
            pygame.draw.circle(surface, COLOR_ORANGE, (mx, my), charge_r + 2)
            pygame.draw.circle(surface, COLOR_GOLD, (mx, my), charge_r)
        elif dragon.charge_type == dragon.CHARGE_BOLT:
            pygame.draw.circle(surface, COLOR_PURPLE, (mx, my), charge_r + 2)
            pygame.draw.circle(surface, COLOR_RED, (mx, my), charge_r)
        else:
            # Combined Volley: Pulsing Purple outer ring + blazing Orange/Gold core!
            pygame.draw.circle(surface, COLOR_PURPLE, (mx, my), charge_r + 5, width=2)
            pygame.draw.circle(surface, COLOR_ORANGE, (mx, my), charge_r + 2)
            pygame.draw.circle(surface, COLOR_GOLD, (mx, my), max(2, charge_r - 1))


def draw_boss_hud(surface: pygame.Surface, dragon: ShadowDragon) -> None:
    """Draws the Shadow Dragon's HP bar with Phase I/II/III badge and phase threshold ticks."""
    bar_w = 236
    bar_h = 11
    bar_x = INTERNAL_WIDTH - bar_w - 18
    bar_y = 26

    border_col = COLOR_RED if dragon.phase == 3 else (COLOR_ORANGE if dragon.phase == 2 else COLOR_PURPLE)
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(bar_x - 8, 6, bar_w + 16, 40),
        bg_color=(20, 14, 28),
        border_color=border_col,
        border_width=1,
    )
    phase_tag = dragon.PHASE_ROMAN[dragon.phase]
    title_col = COLOR_RED if dragon.phase == 3 else (COLOR_ORANGE if dragon.phase == 2 else COLOR_GOLD)
    TextRenderer.draw_text(
        surface,
        f"DRAGÃO FASE {phase_tag} ({dragon.hp}/{dragon.MAX_HP} HP)",
        bar_x + bar_w // 2,
        10,
        size=11,
        color=title_col,
        align="center",
    )
    pygame.draw.rect(surface, (30, 18, 36), (bar_x, bar_y, bar_w, bar_h))
    fill_w = max(0, int(bar_w * (dragon.hp / dragon.MAX_HP)))
    if fill_w > 0:
        fill_col = COLOR_RED if dragon.phase == 3 else ((185, 58, 128) if dragon.phase == 2 else COLOR_PURPLE)
        pygame.draw.rect(surface, fill_col, (bar_x, bar_y, fill_w, bar_h))
        pygame.draw.line(surface, COLOR_PINK, (bar_x, bar_y + 1), (bar_x + fill_w, bar_y + 1), 1)

    # Phase threshold divider ticks
    tick_1 = bar_x + int(bar_w * (dragon.PHASE_3_HP_THRESHOLD / dragon.MAX_HP))
    tick_2 = bar_x + int(bar_w * (dragon.PHASE_2_HP_THRESHOLD / dragon.MAX_HP))
    pygame.draw.line(surface, COLOR_GOLD, (tick_1, bar_y), (tick_1, bar_y + bar_h), 1)
    pygame.draw.line(surface, COLOR_GOLD, (tick_2, bar_y), (tick_2, bar_y + bar_h), 1)

    pygame.draw.rect(surface, COLOR_GOLD, (bar_x, bar_y, bar_w, bar_h), width=1)
