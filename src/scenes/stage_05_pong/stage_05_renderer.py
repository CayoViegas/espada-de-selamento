"""World, arena, hero defender, and 5th Cosmic Seal renderer for Stage 05 (Forest Hill Arena)."""
import math
import pygame
from src.core.constants import (
    COLOR_BLUE,
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_GREEN,
    COLOR_ORANGE,
    COLOR_RED,
    COLOR_WHITE,
    INTERNAL_HEIGHT,
    INTERNAL_WIDTH,
)
from src.scenes.stage_05_pong.stage_05_boss_renderer import draw_shadow_dragon
from src.shared.ui.text_renderer import TextRenderer

# Forest Hill Twilight Palette (escalates subtly across Boss Phases 1 -> 2 -> 3)
COLOR_SKY_TOP_BY_PHASE = {
    1: (12, 18, 30),
    2: (22, 14, 34),
    3: (32, 12, 24),
}
COLOR_SKY_HORIZON_BY_PHASE = {
    1: (24, 38, 46),
    2: (40, 26, 48),
    3: (54, 22, 34),
}
COLOR_HILL_FAR = (18, 34, 28)
COLOR_HILL_NEAR = (26, 48, 34)
COLOR_CITY_TOWER = (34, 38, 56)
COLOR_CITY_ROOF = (68, 42, 54)
COLOR_RAIL = (65, 130, 155)
SEAL_ORBIT_COUNT = 5


def draw_background(surface: pygame.Surface, stage, off_x: int, off_y: int) -> None:
    """Renders atmospheric twilight sky over the Forest Hill Arena, intensifying by boss phase."""
    sky_top = COLOR_SKY_TOP_BY_PHASE.get(stage.dragon.phase, COLOR_SKY_TOP_BY_PHASE[1])
    sky_horizon = COLOR_SKY_HORIZON_BY_PHASE.get(stage.dragon.phase, COLOR_SKY_HORIZON_BY_PHASE[1])
    surface.fill(sky_top)
    pygame.draw.rect(surface, sky_horizon, (0, 175, INTERNAL_WIDTH, INTERNAL_HEIGHT - 175))

    for idx, (sx, sy) in enumerate(stage.stars):
        col = COLOR_WHITE if (idx + int(stage.anim_time * 3)) % 5 == 0 else (120, 145, 170)
        surface.set_at((sx, sy), col)

    far_pts = [
        (0, INTERNAL_HEIGHT),
        (0, 260),
        (180 + off_x, 210 + off_y),
        (370 + off_x, 245 + off_y),
        (540 + off_x, 195 + off_y),
        (INTERNAL_WIDTH, 235),
        (INTERNAL_WIDTH, INTERNAL_HEIGHT),
    ]
    pygame.draw.polygon(surface, COLOR_HILL_FAR, far_pts)

    near_pts = [
        (0, INTERNAL_HEIGHT),
        (0, 290),
        (150 + off_x, 268 + off_y),
        (320 + off_x, 288 + off_y),
        (490 + off_x, 262 + off_y),
        (INTERNAL_WIDTH, 285),
        (INTERNAL_WIDTH, INTERNAL_HEIGHT),
    ]
    pygame.draw.polygon(surface, COLOR_HILL_NEAR, near_pts)

    # Subtle center Pong divider line
    center_x = INTERNAL_WIDTH // 2 + off_x
    for dy in range(int(stage.ARENA_TOP) + 8, int(stage.ARENA_BOTTOM) - 6, 16):
        pygame.draw.line(surface, (42, 62, 68), (center_x, dy), (center_x, dy + 8), 2)


def draw_city_barrier(surface: pygame.Surface, stage, off_x: int, off_y: int) -> None:
    """Renders the village silhouette behind the hero and its glowing protective energy shield."""
    wall_x = int(stage.CITY_WALL_X + off_x)
    top_y = int(stage.ARENA_TOP + off_y)
    bot_y = int(stage.ARENA_BOTTOM + off_y)

    buildings = [
        (6, 110, 28, 215),
        (32, 155, 24, 170),
        (12, 210, 38, 115),
    ]
    for bx, by, bw, bh in buildings:
        rect = pygame.Rect(bx + off_x, by + off_y, bw, min(bh, bot_y - by))
        pygame.draw.rect(surface, COLOR_CITY_TOWER, rect)
        pygame.draw.polygon(
            surface,
            COLOR_CITY_ROOF,
            [(rect.left - 3, rect.top), (rect.centerx, rect.top - 16), (rect.right + 3, rect.top)],
        )
        for wy in range(rect.top + 14, rect.bottom - 16, 22):
            win_col = COLOR_RED if stage.city_flash_timer > 0 else COLOR_GOLD
            pygame.draw.rect(surface, win_col, (rect.left + 6, wy, 5, 8))
            if bw > 26:
                pygame.draw.rect(surface, win_col, (rect.right - 11, wy, 5, 8))

    shield_col = COLOR_RED if stage.city_flash_timer > 0 else COLOR_CYAN
    glow_w = 10
    glow_surf = pygame.Surface((glow_w, bot_y - top_y), pygame.SRCALPHA)
    glow_alpha = 150 if stage.city_flash_timer > 0 else 65
    glow_surf.fill((*shield_col, glow_alpha))
    surface.blit(glow_surf, (wall_x - glow_w // 2, top_y))
    pygame.draw.line(surface, shield_col, (wall_x, top_y), (wall_x, bot_y), 2)


def draw_arena_rails(surface: pygame.Surface, stage, off_x: int, off_y: int) -> None:
    """Renders upper and lower Pong rebound rails framing the Forest Hill battleground."""
    top_y = int(stage.ARENA_TOP + off_y)
    bot_y = int(stage.ARENA_BOTTOM + off_y)
    pygame.draw.line(surface, COLOR_RAIL, (int(stage.CITY_WALL_X), top_y), (int(stage.dragon.BODY_GOAL_X), top_y), 3)
    pygame.draw.line(surface, COLOR_WHITE, (int(stage.CITY_WALL_X), top_y), (int(stage.dragon.BODY_GOAL_X), top_y), 1)
    pygame.draw.line(surface, COLOR_RAIL, (int(stage.CITY_WALL_X), bot_y), (int(stage.dragon.BODY_GOAL_X), bot_y), 3)
    pygame.draw.line(surface, COLOR_WHITE, (int(stage.CITY_WALL_X), bot_y), (int(stage.dragon.BODY_GOAL_X), bot_y), 1)


def draw_player(surface: pygame.Surface, stage, off_x: int, off_y: int) -> None:
    """Renders the vertical defender paddle, hero sprite, dash trail, and Super Smash arc."""
    for img in stage.afterimages:
        alpha = int(145 * (img.timer / img.max_timer))
        ghost = pygame.Surface((stage.PADDLE_WIDTH, stage.PADDLE_HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(ghost, (*COLOR_CYAN, alpha), (0, 0, stage.PADDLE_WIDTH, stage.PADDLE_HEIGHT), border_radius=4)
        surface.blit(
            ghost,
            (int(img.x - stage.PADDLE_WIDTH // 2 + off_x), int(img.y - stage.PADDLE_HEIGHT // 2 + off_y)),
        )

    px = int(stage.PLAYER_X + off_x)
    py = int(stage.player_y + off_y)
    paddle = stage.get_paddle_rect().move(off_x, off_y)

    guard_col = COLOR_GOLD if stage.is_smashing else COLOR_CYAN
    aura = pygame.Surface((paddle.width + 10, paddle.height + 10), pygame.SRCALPHA)
    pygame.draw.rect(aura, (*guard_col, 70), (0, 0, paddle.width + 10, paddle.height + 10), border_radius=6)
    surface.blit(aura, (paddle.left - 5, paddle.top - 5))

    pygame.draw.rect(surface, (24, 46, 72), paddle, border_radius=4)
    pygame.draw.rect(surface, guard_col, paddle, width=2, border_radius=4)
    pygame.draw.line(surface, COLOR_WHITE, (paddle.right - 2, paddle.top + 4), (paddle.right - 2, paddle.bottom - 4), 2)

    pygame.draw.circle(surface, COLOR_BLUE, (px - 2, py), 6)
    pygame.draw.circle(surface, (235, 205, 175), (px - 2, py - 7), 4)
    pygame.draw.circle(surface, COLOR_WHITE, (px, py - 7), 1)

    if stage.is_smashing:
        smash_r = stage.get_smash_rect().move(off_x, off_y)
        arc_surf = pygame.Surface((smash_r.width, smash_r.height), pygame.SRCALPHA)
        pygame.draw.arc(
            arc_surf,
            (*COLOR_ORANGE, 180),
            (-smash_r.width // 2, 0, int(smash_r.width * 1.45), smash_r.height),
            -1.3,
            1.3,
            8,
        )
        pygame.draw.arc(
            arc_surf,
            (*COLOR_GOLD, 245),
            (-smash_r.width // 2 + 2, 2, int(smash_r.width * 1.4), smash_r.height - 4),
            -1.2,
            1.2,
            4,
        )
        pygame.draw.arc(
            arc_surf,
            (*COLOR_WHITE, 250),
            (-smash_r.width // 2 + 4, 4, int(smash_r.width * 1.35), smash_r.height - 8),
            -1.0,
            1.0,
            2,
        )
        surface.blit(arc_surf, smash_r.topleft)


def draw_fifth_seal(surface: pygame.Surface, stage, off_x: int, off_y: int) -> None:
    """Renders the radiant Fifth Cosmic Seal gliding across the Forest Hill to the Hero."""
    bob = math.sin(stage.anim_time * 4.5) * 5.0
    sx = int(stage.seal_x + off_x)
    sy = int(stage.seal_y + bob + off_y)

    # Pulsing golden-emerald cosmic halo
    halo = pygame.Surface((60, 60), pygame.SRCALPHA)
    alpha = int(115 + math.sin(stage.anim_time * 5.5) * 40)
    pygame.draw.circle(halo, (120, 240, 210, alpha // 2), (30, 30), 26)
    pygame.draw.circle(halo, (255, 220, 90, alpha), (30, 30), 17)
    surface.blit(halo, (sx - 30, sy - 30))

    # 5 Orbiting cosmic light motes (signifying the Fifth Seal!)
    for i in range(SEAL_ORBIT_COUNT):
        ang = stage.anim_time * 3.2 + i * (2.0 * math.pi / SEAL_ORBIT_COUNT)
        mx = sx + int(math.cos(ang) * 20)
        my = sy + int(math.sin(ang) * 11)
        pygame.draw.circle(surface, COLOR_GOLD if i % 2 == 0 else COLOR_CYAN, (mx, my), 2)

    # Fifth Cosmic Seal Emblem (Golden Ring + Emerald/Cyan Star Core)
    pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), 13, width=2)
    pygame.draw.circle(surface, COLOR_GREEN, (sx, sy), 9)
    star = [
        (sx, sy - 7),
        (sx + 5, sy - 2),
        (sx + 7, sy + 2),
        (sx, sy + 7),
        (sx - 7, sy + 2),
        (sx - 5, sy - 2),
    ]
    pygame.draw.polygon(surface, COLOR_CYAN, star)
    pygame.draw.circle(surface, COLOR_WHITE, (sx, sy), 3)

    prompt_x = max(145, min(INTERNAL_WIDTH - 145, sx))
    TextRenderer.draw_text(
        surface,
        "★ QUINTO SELO CÓSMICO (PEGUE!) ★",
        prompt_x,
        sy - 30,
        size=12,
        color=COLOR_GOLD,
        align="center",
    )


def draw_stage_world(surface: pygame.Surface, stage, off_x: int, off_y: int) -> None:
    """Renders the full Forest Hill world layer: sky, city, rails, dragon, hero, projectiles, FX."""
    # 1. Forest Hill Twilight Sky, Stars & Rolling Pine Hills
    draw_background(surface, stage, off_x, off_y)

    # 2. Protected City Silhouette & Vertical Barrier on the Left
    draw_city_barrier(surface, stage, off_x, off_y)

    # 3. Bankable Top & Bottom Wind Rails
    draw_arena_rails(surface, stage, off_x, off_y)

    # 4. Colossal Shadow Dragon (Body Goal Zone, Wings, Neck & Head Paddle!)
    draw_shadow_dragon(surface, stage.dragon, off_x, off_y)

    # 5. Hero Vertical Defender (blinks during invulnerability)
    if stage.hero_invuln_timer <= 0 or int(pygame.time.get_ticks() / 65) % 2 == 0:
        draw_player(surface, stage, off_x, off_y)

    # 6. Deflectable Orbs, Corrupted Shadow Bolts, Fifth Cosmic Seal & Particles
    for orb in stage.orbs:
        orb.draw(surface)
    for bolt in stage.shadow_bolts:
        bolt.draw(surface)
    if stage.seal_spawned and not stage.seal_collected:
        draw_fifth_seal(surface, stage, off_x, off_y)
    stage.particles.draw(surface, off_x, off_y)

    # 7. Floating Combat Callouts
    for c in stage.callouts:
        TextRenderer.draw_text(surface, c.text, int(c.x + off_x), int(c.y + off_y), size=13, color=c.color, align="center")
