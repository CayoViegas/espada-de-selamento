"""
World renderer for Stage 04 (Citadel of the Forgotten):
moonlit sky/parallax silhouettes, viewport-culled tile grid, checkpoints,
secret rift portal, floating Fourth Cosmic Seal, and world entity composition.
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
)
from src.shared.ui.text_renderer import TextRenderer
from src.systems.stage_04_castlevania.stage_04_citadel_map import (
    MAP_COLS,
    MAP_ROWS,
    TILE_BOSS_GATE,
    TILE_EMPTY,
    TILE_ONE_WAY,
    TILE_SECRET_WALL,
    TILE_SIZE,
    TILE_SOLID,
    TILE_SPIKE,
)
from src.scenes.stage_04_castlevania.stage_04_boss_renderer import draw_boss
from src.scenes.stage_04_castlevania.stage_04_player_renderer import draw_player


def draw_background(surface: pygame.Surface, stage, cam_x: int, cam_y: int) -> None:
    """Renders Gothic night sky, full moon, and parallax silhouettes adapting to elevation."""
    surface.fill(stage.COLOR_SKY_TOP)
    horizon_y = max(40, int(INTERNAL_HEIGHT * 0.55 - cam_y * 0.15))
    pygame.draw.rect(surface, stage.COLOR_SKY_MID, (0, horizon_y, INTERNAL_WIDTH, INTERNAL_HEIGHT - horizon_y))

    # Giant Gothic Full Moon
    moon_x = 500 - int(cam_x * 0.05)
    moon_y = 72 - int(cam_y * 0.06)
    halo = pygame.Surface((96, 96), pygame.SRCALPHA)
    pygame.draw.circle(halo, (220, 200, 180, 32), (48, 48), 44)
    surface.blit(halo, (moon_x - 48, moon_y - 48))
    pygame.draw.circle(surface, stage.COLOR_MOON, (moon_x, moon_y), 26)

    # Far parallax cathedral spires (factor 0.15)
    far_x = int(cam_x * 0.15)
    far_y = int(cam_y * 0.12)
    for tx in range(0, 1600, 140):
        sx = tx - far_x
        if -70 <= sx <= INTERNAL_WIDTH + 70:
            base_y = 210 - far_y
            pygame.draw.rect(surface, stage.COLOR_SILHOUETTE_FAR, (sx, base_y, 50, 260))
            pygame.draw.polygon(surface, stage.COLOR_SILHOUETTE_FAR, [(sx - 4, base_y), (sx + 25, base_y - 54), (sx + 54, base_y)])

    # Near parallax castle windows & arches (factor 0.35)
    near_x = int(cam_x * 0.35)
    near_y = int(cam_y * 0.25)
    for bx in range(0, 2200, 112):
        sx = bx - near_x
        if -80 <= sx <= INTERNAL_WIDTH + 80:
            top_y = 240 - near_y
            pygame.draw.rect(surface, stage.COLOR_SILHOUETTE_NEAR, (sx, top_y, 76, 260))
            pygame.draw.rect(surface, (105, 42, 68), (sx + 32, top_y + 22, 12, 28), border_radius=5)


def draw_visible_tiles(surface: pygame.Surface, stage, cam_x: int, cam_y: int) -> None:
    """Viewport-culled renderer for solid masonry, one-way ledges, spikes, and the Boss Gate."""
    start_c = max(0, cam_x // TILE_SIZE - 1)
    end_c = min(MAP_COLS - 1, (cam_x + INTERNAL_WIDTH) // TILE_SIZE + 1)
    start_r = max(0, cam_y // TILE_SIZE - 1)
    end_r = min(MAP_ROWS - 1, (cam_y + INTERNAL_HEIGHT) // TILE_SIZE + 1)

    grid = stage.level.grid
    for r in range(start_r, end_r + 1):
        row = grid[r]
        sy = r * TILE_SIZE - cam_y
        for c in range(start_c, end_c + 1):
            tile = row[c]
            if tile == TILE_EMPTY:
                continue

            sx = c * TILE_SIZE - cam_x
            rect = pygame.Rect(sx, sy, TILE_SIZE, TILE_SIZE)

            if tile == TILE_SOLID:
                pygame.draw.rect(surface, stage.COLOR_STONE_FILL, rect)
                if r > 0 and grid[r - 1][c] != TILE_SOLID:
                    pygame.draw.rect(surface, stage.COLOR_STONE_TOP, (sx, sy, TILE_SIZE, 4))
                pygame.draw.rect(surface, stage.COLOR_STONE_BORDER, rect, width=1)
                mortar_x = sx + (12 if (r + c) % 2 == 0 else 6)
                pygame.draw.line(surface, stage.COLOR_STONE_BORDER, (mortar_x, sy + 5), (mortar_x, sy + TILE_SIZE - 2), 1)

            elif tile == TILE_ONE_WAY:
                ledge = pygame.Rect(sx, sy, TILE_SIZE, 8)
                pygame.draw.rect(surface, stage.COLOR_PLATFORM_WOOD, ledge)
                pygame.draw.line(surface, stage.COLOR_PLATFORM_HIGHLIGHT, (sx, sy + 1), (sx + TILE_SIZE - 1, sy + 1), 2)
                pygame.draw.rect(surface, COLOR_BLACK, ledge, width=1)

            elif tile == TILE_SPIKE:
                for ox in (0, 12):
                    pts = [(sx + ox + 1, sy + TILE_SIZE), (sx + ox + 6, sy + 9), (sx + ox + 11, sy + TILE_SIZE)]
                    pygame.draw.polygon(surface, stage.COLOR_SPIKE_STEEL, pts)
                    pygame.draw.polygon(surface, COLOR_BLACK, pts, width=1)
                    tip_pts = [(sx + ox + 4, sy + 14), (sx + ox + 6, sy + 9), (sx + ox + 8, sy + 14)]
                    pygame.draw.polygon(surface, stage.COLOR_SPIKE_TIP, tip_pts)

            elif tile == TILE_BOSS_GATE:
                if stage.boss_gate_locked:
                    pygame.draw.rect(surface, (36, 28, 42), rect)
                    for bx in (sx + 4, sx + 11, sx + 18):
                        pygame.draw.line(surface, (115, 118, 138), (bx, sy), (bx, sy + TILE_SIZE), 3)
                    pygame.draw.line(surface, COLOR_RED, (sx, sy + 12), (sx + TILE_SIZE, sy + 12), 2)
                    pygame.draw.rect(surface, COLOR_GOLD, rect, width=1)
                else:
                    pulse = int(45 + math.sin(stage.anim_time * 5.0) * 25)
                    gate_surf = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
                    gate_surf.fill((220, 60, 80, pulse))
                    surface.blit(gate_surf, (sx, sy))
                    pygame.draw.line(surface, COLOR_GOLD, (sx + 2, sy), (sx + 2, sy + TILE_SIZE), 2)
                    pygame.draw.line(surface, COLOR_GOLD, (sx + TILE_SIZE - 3, sy), (sx + TILE_SIZE - 3, sy + TILE_SIZE), 2)

            elif tile == TILE_SECRET_WALL:
                fill_col = COLOR_WHITE if stage.secret_wall_flash > 0 else (58, 52, 74)
                pygame.draw.rect(surface, fill_col, rect)
                pygame.draw.rect(surface, stage.COLOR_STONE_BORDER, rect, width=1)
                damaged = stage.secret_wall_hp < stage.SECRET_WALL_MAX_HP
                crack_col = COLOR_PURPLE if damaged else (22, 16, 30)
                pygame.draw.lines(
                    surface,
                    crack_col,
                    False,
                    [(sx + 18, sy + 2), (sx + 12, sy + 9), (sx + 16, sy + 15), (sx + 8, sy + 22)],
                    2 if damaged else 1,
                )
                if damaged:
                    pygame.draw.line(surface, COLOR_GOLD, (sx + 12, sy + 9), (sx + 21, sy + 13), 1)


def draw_checkpoints(surface: pygame.Surface, stage, cam_x: int, cam_y: int) -> None:
    """Renders Gothic Sealing Braziers (dim when unlit, glowing cyan-gold when active)."""
    for cp in stage.level.checkpoints:
        cx = int(cp.pixel_x - cam_x)
        cy = int(cp.pixel_y - cam_y)
        if cx < -30 or cx > INTERNAL_WIDTH + 30 or cy < -40 or cy > INTERNAL_HEIGHT + 40:
            continue

        # Iron brazier pedestal
        pygame.draw.rect(surface, (62, 66, 80), (cx - 4, cy - 16, 8, 16))
        pygame.draw.polygon(surface, (85, 90, 108), [(cx - 9, cy - 20), (cx + 9, cy - 20), (cx + 5, cy - 13), (cx - 5, cy - 13)])
        pygame.draw.line(surface, COLOR_BLACK, (cx - 9, cy - 20), (cx + 9, cy - 20), 1)

        if cp.is_active:
            flicker = math.sin(stage.anim_time * 16.0) * 2.5
            halo = pygame.Surface((36, 36), pygame.SRCALPHA)
            pygame.draw.circle(halo, (60, 210, 230, 75), (18, 18), 16)
            surface.blit(halo, (cx - 18, cy - 42))
            flame_pts = [(cx - 6, cy - 20), (cx, cy - 34 - int(flicker)), (cx + 6, cy - 20)]
            pygame.draw.polygon(surface, COLOR_CYAN, flame_pts)
            inner_pts = [(cx - 3, cy - 20), (cx, cy - 29 - int(flicker * 0.6)), (cx + 3, cy - 20)]
            pygame.draw.polygon(surface, COLOR_GOLD, inner_pts)
        else:
            TextRenderer.draw_text(surface, "CHECKPOINT", cx, cy - 34, size=10, color=COLOR_LIGHT_GRAY, align="center")


def draw_secret_portal(surface: pygame.Surface, stage, cam_x: int, cam_y: int) -> None:
    """Renders the swirling purple Rift Portal inside the Bell Tower hidden chamber."""
    portal = stage.level.secret_portal_rect.move(-cam_x, -cam_y)
    if portal.right < -20 or portal.left > INTERNAL_WIDTH + 20 or portal.bottom < -20 or portal.top > INTERNAL_HEIGHT + 20:
        return

    cx, cy = portal.center
    pulse = int(math.sin(stage.anim_time * 5.0) * 3)

    aura = pygame.Surface((portal.width + 24, portal.height + 24), pygame.SRCALPHA)
    pygame.draw.ellipse(aura, (150, 60, 230, 85), (0, 0, portal.width + 24, portal.height + 24))
    surface.blit(aura, (portal.left - 12, portal.top - 12))

    pygame.draw.ellipse(surface, (42, 16, 68), portal)
    pygame.draw.ellipse(surface, COLOR_PURPLE, portal, width=3)
    inner = portal.inflate(-10 + pulse, -14 + pulse)
    if inner.width > 4 and inner.height > 4:
        pygame.draw.ellipse(surface, COLOR_CYAN, inner, width=2)
    pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 4)

    if stage.player.get_rect().colliderect(stage.level.secret_portal_rect):
        TextRenderer.draw_text(surface, "★ [▲ / E] PORTAL SECRETO (LOBBY) ★", cx, portal.top - 18, size=12, color=COLOR_GOLD, align="center")
    else:
        TextRenderer.draw_text(surface, "FENDA SECRETA", cx, portal.top - 16, size=11, color=COLOR_PURPLE, align="center")


def draw_fourth_seal(surface: pygame.Surface, stage, cam_x: int, cam_y: int) -> None:
    """Renders the floating Fourth Cosmic Seal hovering in the Boss Chamber after victory."""
    bob = math.sin(stage.anim_time * 3.8) * 4.5
    sx = int(stage.level.fourth_seal_pos[0] - cam_x)
    sy = int(stage.level.fourth_seal_pos[1] + bob - cam_y)

    halo = pygame.Surface((56, 56), pygame.SRCALPHA)
    alpha = int(95 + math.sin(stage.anim_time * 5.5) * 35)
    pygame.draw.circle(halo, (235, 70, 95, alpha), (28, 28), 24)
    pygame.draw.circle(halo, (255, 215, 80, alpha), (28, 28), 16)
    surface.blit(halo, (sx - 28, sy - 28))

    for i in range(4):
        ang = stage.anim_time * 3.0 + i * (math.pi * 0.5)
        mx = sx + int(math.cos(ang) * 18)
        my = sy + int(math.sin(ang) * 9)
        pygame.draw.circle(surface, COLOR_GOLD, (mx, my), 2)

    pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), 12, width=2)
    pygame.draw.circle(surface, COLOR_RED, (sx, sy), 9)
    diamond = [(sx, sy - 6), (sx + 6, sy), (sx, sy + 6), (sx - 6, sy)]
    pygame.draw.polygon(surface, COLOR_CYAN, diamond)
    pygame.draw.circle(surface, COLOR_WHITE, (sx, sy), 2)

    TextRenderer.draw_text(
        surface,
        "★ QUARTO SELO CÓSMICO (TOQUE PARA COLETAR) ★",
        sx,
        sy - 30,
        size=13,
        color=COLOR_GOLD,
        align="center",
    )


def draw_stage_world(surface: pygame.Surface, stage, cam_x: int, cam_y: int) -> None:
    """Renders the complete Stage 04 world layer in painter's order."""
    # 1. Moonlit Gothic Sky & Multi-Layer Parallax Castle Skyline
    draw_background(surface, stage, cam_x, cam_y)

    # 2. Visible Tile Grid (Solids, One-Way Platforms, Spikes & Boss Gate)
    draw_visible_tiles(surface, stage, cam_x, cam_y)

    # 3. Sealing Brazier Checkpoints, Breakable Gothic Candles & Secret Rift Portal
    draw_checkpoints(surface, stage, cam_x, cam_y)
    for candle in stage.candles:
        candle.draw(surface, cam_x, cam_y)
    if stage.secret_wall_broken:
        draw_secret_portal(surface, stage, cam_x, cam_y)

    # 4. Collectible Heart Pickups, Dropped Double Jump Relic & Floating Fourth Cosmic Seal
    for heart in stage.hearts:
        heart.draw(surface, cam_x, cam_y)
    if stage.double_jump_pickup is not None:
        stage.double_jump_pickup.draw(surface, cam_x, cam_y)
        px = int(stage.double_jump_pickup.x - cam_x)
        py = int(stage.double_jump_pickup.y - 34 - cam_y)
        TextRenderer.draw_text(surface, "★ PULO DUPLO ★", px, py, size=11, color=COLOR_CYAN, align="center")
    if stage.boss_defeated and not stage.seal_collected:
        draw_fourth_seal(surface, stage, cam_x, cam_y)

    # 5. Citadel Enemies, Boss Crimson Warden & Training Dummies
    for enemy in stage.enemies:
        enemy.draw(surface, cam_x, cam_y)
    draw_boss(surface, stage.boss, cam_x, cam_y)
    for dummy in stage.dummies:
        dummy.draw(surface, cam_x, cam_y)

    # 6. Hero Player (blinks during invulnerability)
    if not stage.is_dead:
        if stage.invulnerable_timer <= 0 or int(pygame.time.get_ticks() / 65) % 2 == 0:
            draw_player(surface, stage.player, cam_x, cam_y)

    # 7. Enemy Fireball Projectiles
    for proj in stage.projectiles:
        proj.draw(surface, cam_x, cam_y)

    # 8. World Particles
    stage.particles.draw(surface, -cam_x, -cam_y)

    # 9. Floating Combat Popups
    for pop in stage.popups:
        TextRenderer.draw_text(surface, pop.text, int(pop.x - cam_x), int(pop.y - cam_y), size=14, color=pop.color, align="center")
