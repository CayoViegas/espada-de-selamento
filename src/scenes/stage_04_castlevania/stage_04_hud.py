"""
HUD, architectural mini-map builder/renderer, banners, Victory, and Game Over
overlays for Stage 04 (Citadel of the Forgotten).
"""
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
    COLOR_BLACK,
    COLOR_LIGHT_GRAY,
    COLOR_PINK,
)
from src.shared.render import gfx
from src.shared.ui.text_renderer import TextRenderer
from src.entities.stage_04_castlevania.stage_04_boss import CitadelWarden
from src.entities.stage_04_castlevania.stage_04_player import CitadelPlayer
from src.systems.stage_04_castlevania.stage_04_citadel_map import (
    MAP_COLS,
    MAP_ROWS,
    TILE_BOSS_GATE,
    TILE_ONE_WAY,
    TILE_SECRET_WALL,
    TILE_SIZE,
    TILE_SOLID,
    TILE_SPIKE,
    CitadelLevelData,
)
from src.scenes.stage_04_castlevania.stage_04_boss_renderer import draw_boss_hud


def build_minimap_surface(level: CitadelLevelData, secret_wall_broken: bool, target=None):
    """Pre-renders a 1px-per-tile architectural silhouette (hiding secret chamber until broken)."""
    surf = gfx.layer(target, (MAP_COLS, MAP_ROWS))
    surf.fill((14, 12, 22))
    sc1, sr1, sc2, sr2 = level.secret_alcove_bounds

    for r in range(MAP_ROWS):
        for c in range(MAP_COLS):
            # Keep secret chamber disguised as solid stone on mini-map until discovered!
            in_secret_alcove = (sc1 <= c <= sc2 and sr1 <= r <= sr2)
            if in_secret_alcove:
                if not secret_wall_broken:
                    surf.set_at((c, r), (48, 42, 64))
                else:
                    surf.set_at((c, r), (118, 48, 165))
                continue

            tile = level.grid[r][c]
            if tile in (TILE_SOLID, TILE_SECRET_WALL):
                surf.set_at((c, r), (48, 42, 64))
            elif tile == TILE_ONE_WAY:
                surf.set_at((c, r), (110, 80, 62))
            elif tile == TILE_SPIKE:
                surf.set_at((c, r), COLOR_RED)
            elif tile == TILE_BOSS_GATE:
                surf.set_at((c, r), COLOR_GOLD)
            else:
                if c >= 86 and 18 <= r <= 32:
                    surf.set_at((c, r), (52, 22, 34))
                else:
                    surf.set_at((c, r), (24, 24, 42))
    return surf


def draw_minimap(surface: pygame.Surface, stage) -> None:
    """Draws the Castlevania-style architectural mini-map in the top-right corner."""
    map_x = INTERNAL_WIDTH - MAP_COLS - 14
    map_y = 60
    frame = pygame.Rect(map_x - 3, map_y - 3, MAP_COLS + 6, MAP_ROWS + 6)
    TextRenderer.draw_panel(surface, frame, bg_color=(12, 10, 18), border_color=COLOR_PURPLE, border_width=1)
    if gfx.scale_of(stage.minimap_base) != gfx.scale_of(surface):
        stage.minimap_base = build_minimap_surface(stage.level, stage.secret_wall_broken, surface)
    surface.blit(stage.minimap_base, (map_x, map_y))

    # Draw Checkpoints on Mini-Map
    for cp in stage.level.checkpoints:
        col = COLOR_CYAN if cp.is_active else COLOR_GOLD
        gfx.circle(surface, col, (map_x + cp.tile_x, map_y + cp.tile_y), 2)

    # Draw pulsing Player Marker
    ptx = max(0, min(MAP_COLS - 1, int(stage.player.x // TILE_SIZE)))
    pty = max(0, min(MAP_ROWS - 1, int((stage.player.y - 12) // TILE_SIZE)))
    marker_col = COLOR_WHITE if int(stage.anim_time * 6.0) % 2 == 0 else COLOR_CYAN
    gfx.circle(surface, marker_col, (map_x + ptx, map_y + pty), 2)


def draw_hud(surface: pygame.Surface, stage) -> None:
    """Draws Vitality gauge, current Zone, Combo Gauge, Mini-Map, and controls bar."""
    # 1. Top-Left Vitality & Zone Panel (widens with the extra life segments)
    extra_w = (stage.player_max_hp - stage.PLAYER_MAX_HP) * 16
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(12, 10, 214 + extra_w, 46),
        bg_color=(18, 14, 28),
        border_color=COLOR_PURPLE,
        border_width=1,
    )
    zone_title = stage.current_zone_name if stage.current_zone_name else "CIDADELA DOS ESQUECIDOS"
    TextRenderer.draw_text(surface, zone_title, 20, 15, size=12, color=COLOR_GOLD)

    # Segmented Mega Man / Castlevania Vitality Bar
    TextRenderer.draw_text(surface, "HP", 20, 34, size=12, color=COLOR_LIGHT_GRAY)
    for i in range(stage.player_max_hp):
        seg_x = 42 + i * 16
        seg_y = 33
        filled = i < stage.player_hp
        seg_col = COLOR_RED if filled else (38, 28, 44)
        gfx.rect(surface, seg_col, (seg_x, seg_y, 13, 12), border_radius=2)
        gfx.rect(surface, COLOR_PINK if filled else COLOR_DARK_GRAY, (seg_x, seg_y, 13, 12), width=1, border_radius=2)

    # State tag beside HP bar (+ Double Jump Relic badge once unlocked!)
    state_col = COLOR_CYAN if (stage.player.is_dashing or stage.player.is_dash_jumping) else COLOR_LIGHT_GRAY
    TextRenderer.draw_text(surface, stage.player.state_label, 145 + extra_w, 34, size=11, color=state_col)
    if stage.double_jump_collected:
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(232 + extra_w, 10, 96, 22),
            bg_color=(14, 24, 34),
            border_color=COLOR_CYAN,
            border_width=1,
        )
        TextRenderer.draw_text(surface, "★ PULO DUPLO", 280 + extra_w, 21, size=11, color=COLOR_CYAN, align="center")

    # 2. Top-Right Live 3-Hit Combo Gauge
    combo_x = INTERNAL_WIDTH - 196
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(combo_x, 10, 184, 42),
        bg_color=(18, 14, 28),
        border_color=COLOR_GOLD if stage.player.combo_step == CitadelPlayer.COMBO_CUT_3 else COLOR_MID_GRAY,
        border_width=1,
    )
    TextRenderer.draw_text(surface, "COMBO DE ESPADA", combo_x + 92, 20, size=11, color=COLOR_LIGHT_GRAY, align="center")

    active_step = stage.player.combo_step
    chained_step = stage.player.last_ground_cut if stage.player.combo_window_timer > 0 else 0
    for idx, (label, step_id, col) in enumerate([
        ("1", CitadelPlayer.COMBO_CUT_1, COLOR_CYAN),
        ("2", CitadelPlayer.COMBO_CUT_2, CitadelPlayer.COLOR_CUT_2),
        ("3!", CitadelPlayer.COMBO_CUT_3, COLOR_GOLD),
    ]):
        bx = combo_x + 14 + idx * 55
        by = 28
        is_lit = (active_step == step_id) or (chained_step >= step_id and active_step == 0)
        fill = col if is_lit else (32, 28, 44)
        txt_col = COLOR_BLACK if is_lit else COLOR_MID_GRAY
        gfx.rect(surface, fill, (bx, by, 44, 17), border_radius=3)
        gfx.rect(surface, col if is_lit else COLOR_DARK_GRAY, (bx, by, 44, 17), width=1, border_radius=3)
        TextRenderer.draw_text(surface, label, bx + 22, by + 9, size=11, color=txt_col, align="center", shadow=not is_lit)

    # 3. Architectural Mini-Map (hidden during active Boss Duel) or Boss HP Bar
    boss_hud_visible = stage.boss.state not in (CitadelWarden.STATE_DORMANT, CitadelWarden.STATE_DEFEATED)
    if boss_hud_visible:
        draw_boss_hud(surface, stage.boss)
    else:
        draw_minimap(surface, stage)

    # 4. Top-Center Diegetic Banner (Zone transition / Checkpoint / Boss Callout)
    if stage.banner_text and stage.banner_timer > 0:
        banner_y = 98 if boss_hud_visible else 60
        bw = min(440, max(230, len(stage.banner_text) * 7 + 28))
        TextRenderer.draw_panel(
            surface,
            pygame.Rect((INTERNAL_WIDTH - bw) // 2, banner_y, bw, 24),
            bg_color=(16, 12, 24),
            border_color=stage.banner_color,
            border_width=1,
        )
        TextRenderer.draw_text(surface, stage.banner_text, INTERNAL_WIDTH // 2, banner_y + 12, size=13, color=stage.banner_color, align="center")

    # 5. Bottom Controls Bar
    TextRenderer.draw_panel(
        surface,
        pygame.Rect((INTERNAL_WIDTH - 610) // 2, INTERNAL_HEIGHT - 22, 610, 19),
        bg_color=(16, 12, 24),
        border_color=(60, 48, 82),
        border_width=1,
    )
    hint = "[SETAS] Mover  [Z] Pulo/Wall-Jump  [▼+Z] Descer  [X] Combo/Giro  [A] Dash  [R] Checkpoint  [ESC] Menu"
    TextRenderer.draw_text(surface, hint, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 12, size=11, color=COLOR_LIGHT_GRAY, align="center")


def draw_victory_screen(surface: pygame.Surface) -> None:
    """Renders celebratory Gothic Victory overlay upon claiming the Fourth Cosmic Seal."""
    overlay = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((14, 10, 22, 180))
    surface.blit(overlay, (0, 0))

    box_w = 456
    box_h = 110
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(24, 16, 34),
        border_color=COLOR_GOLD,
        border_width=2,
    )
    TextRenderer.draw_text(
        surface,
        "★ QUARTO SELO CÓSMICO RESGATADO! ★",
        INTERNAL_WIDTH // 2,
        box_y + 18,
        size=19,
        color=COLOR_GOLD,
        align="center",
    )
    TextRenderer.draw_text(
        surface,
        "O Guardião foi vencido e a Cidadela repousa em silêncio.",
        INTERNAL_WIDTH // 2,
        box_y + 46,
        size=14,
        color=COLOR_WHITE,
        align="center",
    )
    TextRenderer.draw_text(
        surface,
        "[ESC] Voltar ao Santuário   |   [R] Jogar Novamente",
        INTERNAL_WIDTH // 2,
        box_y + 76,
        size=14,
        color=COLOR_CYAN,
        align="center",
    )


def draw_game_over(surface: pygame.Surface, active_checkpoint_name: str) -> None:
    """Renders Game Over overlay offering instant respawn at the last Checkpoint."""
    overlay = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((16, 10, 22, 185))
    surface.blit(overlay, (0, 0))

    box_w = 430
    box_h = 98
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(26, 16, 30),
        border_color=COLOR_RED,
        border_width=2,
    )
    TextRenderer.draw_text(surface, "VOCÊ CAIU NA CIDADELA", INTERNAL_WIDTH // 2, box_y + 16, size=19, color=COLOR_RED, align="center")
    TextRenderer.draw_text(surface, f"Último Checkpoint: {active_checkpoint_name}", INTERNAL_WIDTH // 2, box_y + 42, size=13, color=COLOR_GOLD, align="center")
    TextRenderer.draw_text(surface, "[R] Renascer no Checkpoint   |   [ESC] Santuário", INTERNAL_WIDTH // 2, box_y + 66, size=14, color=COLOR_WHITE, align="center")
