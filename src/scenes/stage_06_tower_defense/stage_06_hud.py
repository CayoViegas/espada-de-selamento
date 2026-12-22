"""
HUD, Tactical Mini-Radar, Wave/Victory Banners, and Game Over overlay
for Stage 6 (Tower Pinnacle — Action Tower Defense).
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
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_LIGHT_GRAY,
    COLOR_GREEN,
    COLOR_ORANGE,
    COLOR_PINK,
)
from src.entities.stage_06_tower_defense.stage_06_drones import FlyingSword
from src.shared.ui.text_renderer import TextRenderer
from src.systems.stage_06_tower_defense.stage_06_wave_director import WaveDirector


def draw_stage_06_hud(surface: pygame.Surface, stage):
    """Draws legible Hero HP & Fragments, Tactical Mini-Radar, Tower HP, and 2-line Controls."""
    # Top-Left Panel: Hero HP, Fragment Pool & Flying Sword Squad Status
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(8, 6, 206, 46),
        bg_color=(16, 20, 32),
        border_color=COLOR_CYAN,
        border_width=1,
    )
    TextRenderer.draw_text(surface, "HERÓI", 14, 10, size=14, color=COLOR_PINK)
    for i in range(stage.HERO_MAX_HP):
        hx = 62 + i * 14
        filled = i < stage.hero_hp
        pygame.draw.rect(surface, COLOR_RED if filled else (42, 26, 36), (hx, 11, 11, 9), border_radius=2)
        pygame.draw.rect(surface, COLOR_PINK if filled else COLOR_DARK_GRAY, (hx, 11, 11, 9), width=1, border_radius=2)
    TextRenderer.draw_text(surface, f"FRAG: {stage.fragments}", 14, 29, size=15, color=COLOR_GOLD)
    TextRenderer.draw_text(
        surface,
        f"ESP: {len(stage.flying_swords)}/{FlyingSword.MAX_SWORDS} Nv{stage.sword_drone_level}",
        98,
        29,
        size=14,
        color=COLOR_CYAN,
    )

    # Top-Center Panel: Tactical Mini-Radar of the Full 1120px Battlement!
    radar_w = 216
    radar_h = 46
    radar_x = 222
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(radar_x, 6, radar_w, radar_h),
        bg_color=(14, 18, 28),
        border_color=(64, 80, 108),
        border_width=1,
    )
    TextRenderer.draw_text(surface, "RADAR (ESQ - TORRE - DIR)", radar_x + radar_w // 2, 10, size=13, color=COLOR_LIGHT_GRAY, align="center")

    track_x = radar_x + 12
    track_w = radar_w - 24
    track_y = 37
    pygame.draw.line(surface, COLOR_MID_GRAY, (track_x, track_y), (track_x + track_w, track_y), 2)

    def to_radar_x(wx: float) -> int:
        return track_x + int((wx / stage.WORLD_WIDTH) * track_w)

    # Portals, Runic Slots / Turrets, Central Tower, Enemies, Flying Swords & Hero on Radar
    pygame.draw.circle(surface, COLOR_PURPLE, (to_radar_x(stage.LEFT_PORTAL_X), track_y), 4)
    pygame.draw.circle(surface, COLOR_PURPLE, (to_radar_x(stage.RIGHT_PORTAL_X), track_y), 4)
    for slot in stage.slots:
        rx = to_radar_x(slot.x)
        if slot.turret is not None and slot.turret.is_alive:
            tcol = COLOR_GOLD if slot.turret.level == 3 else COLOR_CYAN
            pygame.draw.rect(surface, tcol, (rx - 2, track_y - 5, 4, 6))
        else:
            scol = COLOR_GOLD if slot is stage.active_slot else (65, 85, 105)
            pygame.draw.rect(surface, scol, (rx - 1, track_y - 2, 2, 4))
    for enemy in stage.enemies:
        if not enemy.is_alive:
            continue
        ex = to_radar_x(enemy.x)
        if enemy.is_boss:
            pygame.draw.rect(surface, COLOR_RED, (ex - 3, track_y - 8, 6, 8))
            pygame.draw.rect(surface, COLOR_GOLD, (ex - 3, track_y - 8, 6, 8), width=1)
        elif enemy.is_flying:
            pygame.draw.circle(surface, COLOR_ORANGE, (ex, track_y - 10), 2)
        else:
            pygame.draw.circle(surface, COLOR_RED, (ex, track_y - 4), 2)
    for sword in stage.flying_swords:
        scol = COLOR_GOLD if stage.sword_drone_level == 3 else COLOR_WHITE
        pygame.draw.circle(surface, scol, (to_radar_x(sword.x), track_y - 12), 2)
    pygame.draw.rect(surface, COLOR_GOLD, (to_radar_x(stage.TOWER_X) - 4, track_y - 9, 8, 10))
    if stage.hero_respawn_timer <= 0:
        pygame.draw.circle(surface, COLOR_CYAN, (to_radar_x(stage.player_x), track_y - 4), 3)

    # Top-Right Panel: Central Tower Vitality Bar + Active Wave Counter
    bar_w = 170
    bar_x = INTERNAL_WIDTH - bar_w - 16
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(bar_x - 8, 6, bar_w + 16, 46),
        bg_color=(18, 16, 30),
        border_color=COLOR_GOLD,
        border_width=1,
    )
    if stage.wave_director.all_waves_cleared:
        wave_label = "VITORIA 5/5!"
        w_col = COLOR_GREEN
    elif stage.wave_director.in_prep:
        wave_label = f"PREP {int(math.ceil(stage.wave_director.prep_timer))}s [ENT]"
        w_col = COLOR_CYAN
    else:
        wave_label = f"ONDA {stage.wave_director.current_wave}/{WaveDirector.TOTAL_WAVES}"
        w_col = COLOR_ORANGE
    TextRenderer.draw_text(
        surface,
        f"TORRE {stage.tower_hp} | {wave_label}",
        bar_x + bar_w // 2,
        10,
        size=13,
        color=w_col,
        align="center",
    )
    pygame.draw.rect(surface, (30, 24, 42), (bar_x, 30, bar_w, 11))
    fill_w = max(0, int(bar_w * (stage.tower_hp / stage.TOWER_MAX_HP)))
    if fill_w > 0:
        bar_col = COLOR_RED if stage.tower_hp <= 30 else COLOR_CYAN
        pygame.draw.rect(surface, bar_col, (bar_x, 30, fill_w, 11))
    pygame.draw.rect(surface, COLOR_GOLD, (bar_x, 30, bar_w, 11), width=1)

    # Bottom 2-Line Controls & Defense Shop Bar (Large, Crisp Typography!)
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(10, INTERNAL_HEIGHT - 40, INTERNAL_WIDTH - 20, 36),
        bg_color=(12, 16, 26),
        border_color=(62, 82, 112),
        border_width=1,
    )
    line1 = "[Setas/AD] Mover  [Z/Espaco] Pular  [X/J] Espada  [ENTER] Pular Espera  [ESC] Menu"
    sw_upg = FlyingSword.UPGRADE_COSTS.get(stage.sword_drone_level)
    sw_upg_str = f"[3] Vel.Espadas ({sw_upg})" if sw_upg is not None else "[3] Espadas MAX"
    line2 = f"[1/E] Torreta (no Encaixe)   |   [2] +Espada ({FlyingSword.BUY_COST})   |   {sw_upg_str}"
    TextRenderer.draw_text(surface, line1, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 36, size=14, color=COLOR_WHITE, align="center")
    TextRenderer.draw_text(surface, line2, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 19, size=14, color=COLOR_GOLD, align="center")


def draw_victory_banner(surface: pygame.Surface, stage):
    """Non-blocking celebratory Victory Banner allowing free roaming on the victorious Pinnacle."""
    box_w = 460
    box_h = 56
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = 58
    border_col = COLOR_ORANGE if stage.doors_open else COLOR_GOLD
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(16, 22, 34),
        border_color=border_col,
        border_width=2,
    )
    if stage.doors_open:
        TextRenderer.draw_text(
            surface,
            "AS PORTAS DA TORRE SE ABRIRAM...",
            INTERNAL_WIDTH // 2,
            box_y + 8,
            size=17,
            color=COLOR_ORANGE,
            align="center",
        )
        TextRenderer.draw_text(
            surface,
            "Aproxime-se da porta central  |  [ESC] Santuario",
            INTERNAL_WIDTH // 2,
            box_y + 32,
            size=14,
            color=COLOR_GOLD,
            align="center",
        )
    else:
        TextRenderer.draw_text(
            surface,
            "SEXTO SELO COSMICO RESGATADO!",
            INTERNAL_WIDTH // 2,
            box_y + 8,
            size=18,
            color=COLOR_GOLD,
            align="center",
        )
        TextRenderer.draw_text(
            surface,
            "A Torre foi salva!   [ESC] Voltar ao Santuario   |   [R] Jogar Novamente",
            INTERNAL_WIDTH // 2,
            box_y + 32,
            size=14,
            color=COLOR_CYAN,
            align="center",
        )


def draw_wave_banner(surface: pygame.Surface, stage):
    """Renders crisp Wave Start / Wave Clear announcement banner below the top HUD."""
    box_w = 420
    box_h = 30
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = 60
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(18, 14, 28),
        border_color=stage.wave_banner_color,
        border_width=2,
    )
    TextRenderer.draw_text(
        surface,
        stage.wave_banner_text,
        INTERNAL_WIDTH // 2,
        box_y + 7,
        size=16,
        color=stage.wave_banner_color,
        align="center",
    )


def draw_game_over(surface: pygame.Surface, stage):
    """Renders Game Over overlay if the Central Pinnacle Tower falls to 0 HP."""
    overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((16, 10, 22, 185))
    surface.blit(overlay, (0, 0))

    box_w = 440
    box_h = 104
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(24, 14, 28),
        border_color=COLOR_RED,
        border_width=2,
    )
    TextRenderer.draw_text(surface, "A TORRE DO PINACULO CAIU!", INTERNAL_WIDTH // 2, box_y + 16, size=20, color=COLOR_RED, align="center")
    TextRenderer.draw_text(
        surface,
        f"Onda alcancada: {stage.wave_director.current_wave}/{WaveDirector.TOTAL_WAVES}   |   Inimigos abatidos: {stage.enemies_defeated}",
        INTERNAL_WIDTH // 2,
        box_y + 46,
        size=14,
        color=COLOR_GOLD,
        align="center",
    )
    TextRenderer.draw_text(
        surface,
        "[R] Tentar Novamente   |   [ESC] Voltar ao Santuario",
        INTERNAL_WIDTH // 2,
        box_y + 74,
        size=15,
        color=COLOR_WHITE,
        align="center",
    )
