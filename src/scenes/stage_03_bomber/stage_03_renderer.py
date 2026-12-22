"""
World and entity renderer for Stage 3 (Forest of Echoes - Bomberman Maze).
Draws the pre-rendered GBA canopy backdrop, outer forest trails, glade grid,
tree borders, pillars, destructible trunks/bushes, mystical secret trees,
light runes, cross explosion flames, power-ups, hero sprite, and the 3rd Cosmic Seal.
"""
import math
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_CYAN,
    COLOR_BLACK,
    COLOR_LIGHT_GRAY,
    COLOR_GREEN,
    COLOR_BLUE,
    COLOR_PINK,
    COLOR_ORANGE,
    COLOR_PURPLE,
)
from src.shared.ui.text_renderer import TextRenderer
from src.entities.stage_03_bomber.stage_03_items import PowerUp


def build_canopy_backdrop(stage) -> pygame.Surface:
    """Pre-renders a lush GBA-style layered forest tree canopy backdrop for fast blitting."""
    surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    surf.fill(stage.COLOR_FOREST_BG)

    # Tile overlapping forest tree crowns across the entire screen
    step = 24
    for row in range(-1, INTERNAL_HEIGHT // step + 2):
        for col in range(-1, INTERNAL_WIDTH // step + 2):
            # Slight staggered offset per row for organic GBA woodland density
            ox = (row % 2) * 12
            cx = col * step + ox
            cy = row * step

            # Tree crown shadow -> dark canopy -> mid leaf -> sunlit highlight
            pygame.draw.circle(surf, stage.COLOR_CANOPY_SHADOW, (cx, cy + 4), 16)
            pygame.draw.circle(surf, stage.COLOR_CANOPY_DARK, (cx, cy), 14)
            pygame.draw.circle(surf, stage.COLOR_CANOPY_MID, (cx - 2, cy - 3), 10)
            pygame.draw.circle(surf, stage.COLOR_CANOPY_LIGHT, (cx - 4, cy - 6), 5)

    return surf


def draw_stage_03_world(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Renders all world layers of Stage 3 onto the internal retro surface."""
    # 1. GBA-Style Layered Forest Tree Canopy Backdrop
    surface.blit(stage.canopy_surface, (off_x, off_y))

    # 2. Narrow Dirt Trails extending outward from active glade exits into the trees
    draw_outer_trails(stage, surface, off_x, off_y)

    # 3. Glade Grid, Tree Perimeter, Pillars, Blocks, Exits & Altar
    draw_grid(stage, surface, off_x, off_y)

    # 4. In-world Fork Signposts (Entrance Hub) & Exit Labels
    draw_exit_indicators(stage, surface, off_x, off_y)

    # 5. Collectible Power-Ups on Floor
    draw_powerups(stage, surface, off_x, off_y)

    # 6. Active Light Runes on Floor
    draw_runes(stage, surface, off_x, off_y)

    # 7. Cross Explosion Flames (+)
    draw_explosions(stage, surface, off_x, off_y)

    # 8. Particles
    stage.particles.draw(surface, off_x, off_y)

    # 9. Grid Enemies
    for enemy in stage.enemies:
        if not enemy.is_dead:
            enemy.draw(surface, off_x, off_y)

    # 10. Hero Player
    if not stage.is_dead:
        draw_player(stage, surface, off_x, off_y)

    # 10.5. Floating Third Cosmic Seal (Altar Sanctuary Glade)
    if stage.current_glade.is_altar and not stage.seal_collected:
        draw_cosmic_seal(stage, surface, off_x, off_y)


def _draw_secret_tree(stage, surface: pygame.Surface, cx: int, cy: int, shimmer: bool = False):
    """Draws a distinct mystical violet-tinted tree hinting at a destructible secret path."""
    pygame.draw.circle(surface, stage.COLOR_SECRET_SHADOW, (cx, cy + 3), 12)
    pygame.draw.rect(surface, stage.COLOR_SECRET_TRUNK, (cx - 4, cy + 4, 8, 8))
    pygame.draw.circle(surface, stage.COLOR_SECRET_DARK, (cx, cy - 1), 11)
    pygame.draw.circle(surface, stage.COLOR_SECRET_MID, (cx - 1, cy - 3), 8)
    pygame.draw.circle(surface, stage.COLOR_SECRET_LIGHT, (cx - 3, cy - 5), 4)
    if shimmer and int(stage.anim_timer * 4.0) % 2 == 0:
        pygame.draw.circle(surface, COLOR_GOLD, (cx + 3, cy + 2), 1)


def draw_outer_trails(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Carves narrow forest trails (and subtle strange-tree secret paths) into the outer canopy."""
    for ex in stage.current_glade.exits:
        ex_x = stage.GRID_OFFSET_X + ex.tile_x * stage.TILE_SIZE + off_x
        ex_y = stage.GRID_OFFSET_Y + ex.tile_y * stage.TILE_SIZE + off_y

        if ex.is_secret:
            is_open = stage._is_exit_unlocked(ex)
            if ex.direction == "east":
                if is_open:
                    # Mystical twilight dirt trail extending East flanked by strange trees
                    trail = pygame.Rect(ex_x, ex_y, INTERNAL_WIDTH - ex_x, stage.TILE_SIZE)
                    pygame.draw.rect(surface, stage.COLOR_SECRET_DIRT, trail)
                    pygame.draw.rect(surface, stage.COLOR_SECRET_DIRT_EDGE, trail, width=2)
                    for tx_px in range(ex_x + stage.TILE_SIZE, INTERNAL_WIDTH + stage.TILE_SIZE, stage.TILE_SIZE):
                        _draw_secret_tree(stage, surface, tx_px + stage.TILE_SIZE // 2, ex_y - stage.TILE_SIZE // 2)
                        _draw_secret_tree(stage, surface, tx_px + stage.TILE_SIZE // 2, ex_y + stage.TILE_SIZE + stage.TILE_SIZE // 2)
                else:
                    # Subtle narrow line of different violet-tinted trees hinting at the hidden path
                    for tx_px in range(ex_x + stage.TILE_SIZE, INTERNAL_WIDTH + stage.TILE_SIZE, stage.TILE_SIZE):
                        _draw_secret_tree(stage, surface, tx_px + stage.TILE_SIZE // 2, ex_y + stage.TILE_SIZE // 2, shimmer=True)
            continue

        if ex.direction == "west":
            trail = pygame.Rect(0, ex_y, ex_x + stage.TILE_SIZE, stage.TILE_SIZE)
        elif ex.direction == "east":
            trail = pygame.Rect(ex_x, ex_y, INTERNAL_WIDTH - ex_x, stage.TILE_SIZE)
        elif ex.direction == "north":
            trail = pygame.Rect(ex_x, 0, stage.TILE_SIZE, ex_y + stage.TILE_SIZE)
        else:  # south
            trail = pygame.Rect(ex_x, ex_y, stage.TILE_SIZE, INTERNAL_HEIGHT - ex_y)

        pygame.draw.rect(surface, stage.COLOR_DIRT_BASE, trail)
        pygame.draw.rect(surface, stage.COLOR_DIRT_EDGE, trail, width=2)


def draw_grid(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Renders glade grass, dirt paths, forest tree borders, pillars, trunks, bushes, and altar."""
    for r in range(stage.GRID_ROWS):
        for c in range(stage.GRID_COLS):
            rect = pygame.Rect(
                stage.GRID_OFFSET_X + c * stage.TILE_SIZE + off_x,
                stage.GRID_OFFSET_Y + r * stage.TILE_SIZE + off_y,
                stage.TILE_SIZE,
                stage.TILE_SIZE,
            )
            tile_type = stage.grid[r][c]

            # 1. Base Ground Layer
            if tile_type == stage.TILE_PATH:
                pygame.draw.rect(surface, stage.COLOR_DIRT_BASE, rect)
                pygame.draw.rect(surface, stage.COLOR_DIRT_EDGE, rect, width=1)
                # Subtle trail pebbles
                pygame.draw.circle(surface, stage.COLOR_DIRT_PEBBLE, (rect.left + 6, rect.top + 8), 2)
                pygame.draw.circle(surface, stage.COLOR_DIRT_PEBBLE, (rect.right - 7, rect.bottom - 7), 1)
            else:
                is_alt = (r + c) % 2 == 0
                floor_col = stage.COLOR_GRASS_LIGHT if is_alt else stage.COLOR_GRASS_DARK
                pygame.draw.rect(surface, floor_col, rect)
                pygame.draw.rect(surface, stage.COLOR_GRID_LINE, rect, width=1)

            # 2. Obstacle / Prop Layer
            if tile_type == stage.TILE_WALL_PERIMETER:
                # GBA-Style Dense Forest Tree Tile
                cx, cy = rect.center
                pygame.draw.rect(surface, stage.COLOR_CANOPY_SHADOW, rect)
                # Trunk base peeking at bottom
                pygame.draw.rect(surface, stage.COLOR_TRUNK_BARK, (cx - 4, cy + 4, 8, 8))
                # Layered emerald tree canopy
                pygame.draw.circle(surface, stage.COLOR_CANOPY_DARK, (cx, cy - 1), 11)
                pygame.draw.circle(surface, stage.COLOR_CANOPY_MID, (cx - 1, cy - 3), 8)
                pygame.draw.circle(surface, stage.COLOR_CANOPY_LIGHT, (cx - 3, cy - 5), 4)

            elif tile_type == stage.TILE_WALL_PILLAR:
                # Ancient Mossy Stone Pillar
                pillar_rect = rect.inflate(-2, -2)
                pygame.draw.rect(surface, stage.COLOR_WALL_STONE, pillar_rect, border_radius=3)
                pygame.draw.rect(surface, stage.COLOR_WALL_BORDER, pillar_rect, width=2, border_radius=3)
                cx, cy = pillar_rect.center
                pygame.draw.line(surface, stage.COLOR_WALL_MOSS, (cx - 5, cy), (cx + 5, cy), 2)
                pygame.draw.line(surface, stage.COLOR_WALL_MOSS, (cx, cy - 5), (cx, cy + 5), 2)

            elif tile_type == stage.TILE_BLOCK_TRUNK:
                # Destructible Tree Trunk
                trunk_rect = rect.inflate(-2, -2)
                pygame.draw.rect(surface, stage.COLOR_TRUNK_BARK, trunk_rect, border_radius=4)
                pygame.draw.ellipse(surface, stage.COLOR_TRUNK_RING, trunk_rect.inflate(-4, -4))
                pygame.draw.ellipse(surface, stage.COLOR_TRUNK_INNER, trunk_rect.inflate(-8, -8))
                cx, cy = trunk_rect.center
                pygame.draw.circle(surface, stage.COLOR_TRUNK_BARK, (cx, cy), 2)

            elif tile_type == stage.TILE_BLOCK_BUSH:
                # Destructible Foliage Bush
                cx, cy = rect.center
                pygame.draw.circle(surface, stage.COLOR_BUSH_DARK, (cx, cy), 9)
                pygame.draw.circle(surface, stage.COLOR_BUSH_MID, (cx - 3, cy - 2), 6)
                pygame.draw.circle(surface, stage.COLOR_BUSH_LEAF, (cx + 3, cy - 1), 6)
                pygame.draw.circle(surface, stage.COLOR_BUSH_MID, (cx, cy + 3), 5)
                pygame.draw.circle(surface, stage.COLOR_BERRY, (cx - 4, cy + 2), 2)
                pygame.draw.circle(surface, stage.COLOR_BERRY, (cx + 4, cy + 1), 2)

            elif tile_type == stage.TILE_SECRET_TREE:
                # Destructible Mystical Strange Tree concealing the secret path
                cx, cy = rect.center
                pygame.draw.rect(surface, stage.COLOR_SECRET_SHADOW, rect)
                _draw_secret_tree(stage, surface, cx, cy, shimmer=True)

            elif tile_type == stage.TILE_ALTAR:
                # Sacred Forest Stone Altar Centerpiece
                cx, cy = rect.center
                pulse = int(math.sin(stage.anim_timer * 4.0) * 2)
                pygame.draw.rect(surface, (75, 82, 92), rect.inflate(-2, -2), border_radius=4)
                pygame.draw.rect(surface, COLOR_GOLD, rect.inflate(-2, -2), width=2, border_radius=4)
                pygame.draw.circle(surface, COLOR_CYAN, (cx, cy), 6 + pulse, width=2)
                pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 3)

    # Draw thorny brambles over locked exits or glowing arrows over unlocked exits
    for ex in stage.current_glade.exits:
        rect = pygame.Rect(
            stage.GRID_OFFSET_X + ex.tile_x * stage.TILE_SIZE + off_x,
            stage.GRID_OFFSET_Y + ex.tile_y * stage.TILE_SIZE + off_y,
            stage.TILE_SIZE,
            stage.TILE_SIZE,
        )
        cx, cy = rect.center
        if not stage._is_exit_unlocked(ex):
            # Secret exits stay disguised as strange trees until blasted open
            if ex.is_secret:
                continue
            # Locked thorny vine barricade
            pygame.draw.line(surface, stage.COLOR_BRAMBLE_DARK, rect.topleft, rect.bottomright, 4)
            pygame.draw.line(surface, stage.COLOR_BRAMBLE_DARK, rect.topright, rect.bottomleft, 4)
            pygame.draw.line(surface, stage.COLOR_BRAMBLE_THORN, (rect.left + 3, cy), (rect.right - 3, cy), 3)
            pygame.draw.circle(surface, COLOR_RED, (cx, cy), 4)
        else:
            # Unlocked glowing directional chevron
            pulse = int(math.sin(stage.anim_timer * 6.0) * 2)
            if ex.direction == "north":
                pts = [(cx, cy - 6 - pulse), (cx - 6, cy + 3 - pulse), (cx + 6, cy + 3 - pulse)]
            elif ex.direction == "south":
                pts = [(cx, cy + 6 + pulse), (cx - 6, cy - 3 + pulse), (cx + 6, cy - 3 + pulse)]
            elif ex.direction == "west":
                pts = [(cx - 6 - pulse, cy), (cx + 3 - pulse, cy - 6), (cx + 3 - pulse, cy + 6)]
            else:
                pts = [(cx + 6 + pulse, cy), (cx - 3 + pulse, cy - 6), (cx - 3 + pulse, cy + 6)]
            arrow_col = COLOR_PURPLE if ex.is_secret else COLOR_GOLD
            pygame.draw.polygon(surface, arrow_col, pts)
            if ex.is_secret:
                pygame.draw.polygon(surface, COLOR_GOLD, pts, width=1)


def draw_exit_indicators(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Draws clear route signs inside the entrance fork and above open exits."""
    color_map = {"green": COLOR_GREEN, "red": COLOR_RED, "gold": COLOR_GOLD}

    if stage.current_glade.is_hub:
        # Wooden signposts inside the hub clearing for the two routes
        left_x = stage.GRID_OFFSET_X + 3 * stage.TILE_SIZE + off_x
        right_x = stage.GRID_OFFSET_X + 10 * stage.TILE_SIZE + off_x
        sign_y = stage.GRID_OFFSET_Y + 5 * stage.TILE_SIZE + off_y - 4

        TextRenderer.draw_text(surface, "◄ FÁCIL", left_x, sign_y, size=13, color=COLOR_GREEN, align="center")
        TextRenderer.draw_text(surface, "(2 Clareiras)", left_x, sign_y + 13, size=11, color=COLOR_LIGHT_GRAY, align="center")

        TextRenderer.draw_text(surface, "DIFÍCIL ►", right_x, sign_y, size=13, color=COLOR_RED, align="center")
        TextRenderer.draw_text(surface, "(1 Clareira)", right_x, sign_y + 13, size=11, color=COLOR_PINK, align="center")

    # Show destination label near unlocked North exit when cleared
    for ex in stage.current_glade.exits:
        if ex.direction == "north" and stage._is_exit_unlocked(ex) and ex.label:
            lx = stage.GRID_OFFSET_X + ex.tile_x * stage.TILE_SIZE + stage.TILE_SIZE // 2 + off_x
            ly = stage.GRID_OFFSET_Y + stage.TILE_SIZE + 2 + off_y
            col = color_map.get(ex.label_color_key, COLOR_GOLD)
            TextRenderer.draw_text(surface, ex.label, lx, ly, size=12, color=col, align="center")


def draw_powerups(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Renders floating collectible power-up badges."""
    for p in stage.powerups:
        bob = math.sin((p.anim_time + p.phase_offset) * 4.0) * 2.0
        cx = stage.GRID_OFFSET_X + p.tile_x * stage.TILE_SIZE + stage.TILE_SIZE // 2 + off_x
        cy = int(stage.GRID_OFFSET_Y + p.tile_y * stage.TILE_SIZE + stage.TILE_SIZE // 2 + bob + off_y)

        glow_surf = pygame.Surface((20, 20), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (255, 255, 200, 90), (10, 10), 9)
        surface.blit(glow_surf, (cx - 10, cy - 10))

        if p.powerup_type == PowerUp.TYPE_FIRE:
            pygame.draw.circle(surface, COLOR_ORANGE, (cx, cy), 7)
            pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 5)
            flame_pts = [(cx, cy - 4), (cx + 3, cy), (cx, cy + 4), (cx - 3, cy)]
            pygame.draw.polygon(surface, COLOR_WHITE, flame_pts)

        elif p.powerup_type == PowerUp.TYPE_BOMB:
            pygame.draw.circle(surface, COLOR_PURPLE, (cx, cy), 7)
            pygame.draw.circle(surface, COLOR_CYAN, (cx, cy), 5)
            rune_pts = [(cx, cy - 3), (cx + 3, cy), (cx, cy + 3), (cx - 3, cy)]
            pygame.draw.polygon(surface, COLOR_WHITE, rune_pts)

        elif p.powerup_type == PowerUp.TYPE_SPEED:
            pygame.draw.circle(surface, (40, 100, 60), (cx, cy), 7)
            pygame.draw.circle(surface, COLOR_GREEN, (cx, cy), 5)
            pygame.draw.line(surface, COLOR_WHITE, (cx - 3, cy + 2), (cx + 3, cy - 2), 2)
            pygame.draw.circle(surface, COLOR_WHITE, (cx + 2, cy - 2), 2)

        elif p.powerup_type == PowerUp.TYPE_HEART:
            pygame.draw.circle(surface, (80, 25, 35), (cx, cy), 7)
            pygame.draw.circle(surface, COLOR_RED, (cx - 2, cy - 1), 3)
            pygame.draw.circle(surface, COLOR_RED, (cx + 2, cy - 1), 3)
            pts = [(cx - 5, cy), (cx + 5, cy), (cx, cy + 5)]
            pygame.draw.polygon(surface, COLOR_RED, pts)


def draw_runes(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Renders planted Light Runes with celestial pulsing rhythms."""
    for rune in stage.active_runes:
        cx = stage.GRID_OFFSET_X + rune.tile_x * stage.TILE_SIZE + stage.TILE_SIZE // 2 + off_x
        cy = stage.GRID_OFFSET_Y + rune.tile_y * stage.TILE_SIZE + stage.TILE_SIZE // 2 + off_y

        freq = 24.0 if rune.is_imminent else 8.0
        pulse = math.sin(stage.anim_timer * freq) * 1.8
        base_radius = 7.0 + pulse

        glow_surf = pygame.Surface((32, 32), pygame.SRCALPHA)
        glow_col = (255, 240, 150, 160 if rune.is_imminent else 90)
        pygame.draw.circle(glow_surf, glow_col, (16, 16), int(base_radius + 4))
        surface.blit(glow_surf, (cx - 16, cy - 16))

        rune_col = COLOR_WHITE if rune.is_imminent and int(stage.anim_timer * 30) % 2 == 0 else COLOR_GOLD
        pygame.draw.circle(surface, rune_col, (cx, cy), int(base_radius), width=2)

        d_dist = int(base_radius + 3)
        points = [(cx, cy - d_dist), (cx, cy + d_dist), (cx - d_dist, cy), (cx + d_dist, cy)]
        for px, py in points:
            pygame.draw.circle(surface, rune_col, (px, py), 2)

        pygame.draw.circle(surface, COLOR_CYAN, (cx, cy), 3)


def draw_explosions(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Renders radiant cross explosions expanding along affected tiles."""
    for flame in stage.active_explosions:
        progress = 1.0 - (flame.timer / flame.DURATION)
        alpha = int(max(0, (1.0 - progress) * 230))

        for tx, ty in flame.affected_tiles:
            rect = pygame.Rect(
                stage.GRID_OFFSET_X + tx * stage.TILE_SIZE + off_x,
                stage.GRID_OFFSET_Y + ty * stage.TILE_SIZE + off_y,
                stage.TILE_SIZE,
                stage.TILE_SIZE,
            )

            glow_surf = pygame.Surface((stage.TILE_SIZE, stage.TILE_SIZE), pygame.SRCALPHA)
            glow_surf.fill((*stage.COLOR_BLAST_OUTER, alpha // 2))
            surface.blit(glow_surf, rect.topleft)

            inset = 3
            mid_rect = rect.inflate(-inset * 2, -inset * 2)
            mid_surf = pygame.Surface((mid_rect.width, mid_rect.height), pygame.SRCALPHA)
            mid_surf.fill((*stage.COLOR_BLAST_MID, alpha))
            surface.blit(mid_surf, mid_rect.topleft)

            cx, cy = rect.center
            is_center = (tx == flame.origin_x and ty == flame.origin_y)
            if is_center:
                core_pts = [(cx, cy - 8), (cx + 8, cy), (cx, cy + 8), (cx - 8, cy)]
                pygame.draw.polygon(surface, stage.COLOR_BLAST_CORE, core_pts)
            else:
                if tx == flame.origin_x:
                    pygame.draw.line(surface, stage.COLOR_BLAST_CORE, (cx, rect.top + 2), (cx, rect.bottom - 2), 3)
                else:
                    pygame.draw.line(surface, stage.COLOR_BLAST_CORE, (rect.left + 2, cy), (rect.right - 2, cy), 3)


def draw_player(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Renders the hero sprite aligned to the grid with directional eyes and walk bobbing."""
    if stage.invulnerable_timer > 0 and int(pygame.time.get_ticks() / 70) % 2 == 0:
        return

    bob = math.sin(stage.move_progress * math.pi) * 2.5 if stage.is_moving else 0.0
    draw_x = int(stage.pixel_x + off_x)
    draw_y = int(stage.pixel_y - bob + off_y)

    shadow_rect = pygame.Rect(draw_x - 7, int(stage.pixel_y + 4 + off_y), 14, 5)
    shadow_surf = pygame.Surface((14, 5), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow_surf, (0, 0, 0, 100), (0, 0, 14, 5))
    surface.blit(shadow_surf, shadow_rect.topleft)

    half_size = stage.PLAYER_SIZE // 2
    body_rect = pygame.Rect(draw_x - half_size, draw_y - half_size, stage.PLAYER_SIZE, stage.PLAYER_SIZE)
    pygame.draw.rect(surface, COLOR_BLUE, body_rect, border_radius=3)
    pygame.draw.rect(surface, COLOR_WHITE, body_rect, width=1, border_radius=3)

    head_radius = 5
    head_center = (draw_x, draw_y - 3)
    pygame.draw.circle(surface, (235, 205, 175), head_center, head_radius)

    fx, fy = stage.facing
    eye_x = head_center[0] + fx * 2
    eye_y = head_center[1] + fy * 2
    pygame.draw.circle(surface, COLOR_BLACK, (eye_x, eye_y), 1)


def draw_cosmic_seal(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Renders the floating Third Cosmic Seal hovering above the Forest Altar centerpiece."""
    bob = math.sin(stage.anim_timer * 3.5) * 4.0
    cx = stage.GRID_OFFSET_X + stage.ALTAR_TILE_X * stage.TILE_SIZE + stage.TILE_SIZE // 2 + off_x
    cy = int(stage.GRID_OFFSET_Y + stage.ALTAR_TILE_Y * stage.TILE_SIZE + stage.TILE_SIZE // 2 - 14 + bob + off_y)

    # Radiant Emerald-Gold Halo
    halo_surf = pygame.Surface((48, 48), pygame.SRCALPHA)
    halo_alpha = int(85 + math.sin(stage.anim_timer * 5.0) * 35)
    pygame.draw.circle(halo_surf, (80, 230, 140, halo_alpha), (24, 24), 20)
    pygame.draw.circle(halo_surf, (255, 220, 80, halo_alpha), (24, 24), 14)
    surface.blit(halo_surf, (cx - 24, cy - 24))

    # Orbiting Light Motes
    for i in range(3):
        angle = stage.anim_timer * 2.8 + i * (2.0 * math.pi / 3.0)
        mx = cx + int(math.cos(angle) * 15)
        my = cy + int(math.sin(angle) * 8)
        pygame.draw.circle(surface, COLOR_GOLD, (mx, my), 2)

    # Third Cosmic Seal Emblem (Gold Ring + Emerald Core + Cyan Diamond)
    pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 11, width=2)
    pygame.draw.circle(surface, COLOR_GREEN, (cx, cy), 8)
    diamond_pts = [(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)]
    pygame.draw.polygon(surface, COLOR_CYAN, diamond_pts)
    pygame.draw.circle(surface, COLOR_WHITE, (cx, cy), 2)

    # Interactive Prompt
    if stage._is_near_altar():
        prompt = "★ [ESPAÇO / Z / X] COLETAR 3º SELO CÓSMICO ★"
        TextRenderer.draw_text(surface, prompt, cx, cy - 30, size=14, color=COLOR_GOLD, align="center")
    else:
        TextRenderer.draw_text(surface, "TERCEIRO SELO CÓSMICO", cx, cy - 26, size=13, color=COLOR_GREEN, align="center")
