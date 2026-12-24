"""Procedural + asset-backed renderer for Stage 07 (Caverna do Vazio)."""
import math

import pygame

from src.core.constants import (
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_GREEN,
    COLOR_LIGHT_GRAY,
    COLOR_MID_GRAY,
    COLOR_ORANGE,
    COLOR_PURPLE,
    COLOR_RED,
    COLOR_WHITE,
    INTERNAL_HEIGHT,
    INTERNAL_WIDTH,
)
from src.entities.stage_07_void_cave.stage_07_models import (
    EnemyState,
    InscriptionText,
    PlayerState,
    Stage07Catalog,
    StageNarrativeData,
)
from src.scenes.stage_07_void_cave.stage_07_hud import get_battle_layout
from src.shared.ui.text_renderer import TextRenderer
from src.systems.stage_07_void_cave.stage_07_combat import CombatSession
from src.systems.stage_07_void_cave.stage_07_exploration import Stage07Exploration
from src.systems.stage_07_void_cave.stage_07_media import Stage07MediaStore
from src.systems.stage_07_void_cave.stage_07_survival import has_eccentric_status

VOID_WALL_BASE = (36, 30, 50)
VOID_WALL_RIM = (78, 56, 108)

_TIER_COLORS: dict[str, tuple[int, int, int]] = {
    "easy": COLOR_CYAN,
    "medium": COLOR_PURPLE,
    "hard": COLOR_ORANGE,
    "boss": COLOR_GOLD,
}


def _wrap_text(text: str, max_chars: int) -> list[str]:
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        if len(current) + 1 + len(word) <= max_chars:
            current = f"{current} {word}"
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _draw_enemy_map_entity(
    surface: pygame.Surface,
    enemy: EnemyState,
    media: Stage07MediaStore,
    elapsed: float,
) -> None:
    ex, ey = int(enemy.x), int(enemy.y)
    tier_col = _TIER_COLORS.get(enemy.tier, COLOR_PURPLE)

    # Facing direction indicator (cone + chevron) for clear back-attack readability
    fx, fy = enemy.facing_x, enemy.facing_y
    mag = math.hypot(fx, fy)
    nx, ny = (fx / mag, fy / mag) if mag > 1e-4 else (0.0, 1.0)
    perp_x, perp_y = -ny, nx

    cone_tip = (int(ex + nx * 24), int(ey + ny * 24))
    cone_left = (int(ex + nx * 13 + perp_x * 9), int(ey + ny * 13 + perp_y * 9))
    cone_right = (int(ex + nx * 13 - perp_x * 9), int(ey + ny * 13 - perp_y * 9))
    pygame.draw.polygon(surface, tier_col, [cone_tip, cone_left, cone_right], 1)
    pygame.draw.line(surface, tier_col, (ex, ey), cone_tip, 2)

    # Subtle tier ring around enemy
    ring_r = 16 if enemy.is_boss else 13
    pygame.draw.circle(surface, tier_col, (ex, ey), ring_r, 1)

    sprite_size = (32, 32) if enemy.is_boss else (24, 24)
    sprite = media.get_or_create_map_sprite(enemy.sprite_key, size=sprite_size)
    bob = int(math.sin(elapsed * 4.0 + ex) * 1.5)
    surface.blit(sprite, sprite.get_rect(center=(ex, ey + bob)))


def draw_exploration(
    surface: pygame.Surface,
    exploration: Stage07Exploration,
    player: PlayerState,
    catalog: Stage07Catalog,
    media: Stage07MediaStore,
    elapsed: float,
) -> None:
    """Renders the 5-room top-down Void Cave with facing indicators and hazards."""
    room = exploration.current_room
    r, g, b = room.ambient_tint
    surface.fill((r, g, b))
    tile_alt = (min(255, r + 6), min(255, g + 6), min(255, b + 8))

    # Floor tiles (optional tile asset or procedural cavern stone grid)
    floor_tile = media.get_tile("floor_void")
    if floor_tile is not None:
        tw, th = floor_tile.get_size()
        if tw > 0 and th > 0:
            for tx in range(0, INTERNAL_WIDTH, tw):
                for ty in range(44, INTERNAL_HEIGHT - 44, th):
                    surface.blit(floor_tile, (tx, ty))
    else:
        for gx in range(0, INTERNAL_WIDTH, 32):
            for gy in range(44, INTERNAL_HEIGHT - 44, 32):
                if (gx // 32 + gy // 32) % 2 == 0:
                    pygame.draw.rect(surface, tile_alt, (gx, gy, 32, 32))

    # Status hazards (e.g., Névoa de Vertigem in Sala 3)
    for hazard in room.hazards:
        hx, hy, hw, hh = hazard.rect
        pulse = 90 + int(math.sin(elapsed * 4.5) * 35)
        mist = pygame.Surface((hw, hh), pygame.SRCALPHA)
        mist.fill((145, 45, 205, pulse))
        surface.blit(mist, (hx, hy))
        pygame.draw.rect(surface, (205, 110, 255), (hx, hy, hw, hh), 1)

    # Walls
    wall_tile = media.get_tile("wall_void")
    for wx, wy, ww, wh in room.walls:
        rect = pygame.Rect(wx, wy, ww, wh)
        if wall_tile is not None:
            surface.blit(pygame.transform.scale(wall_tile, (ww, wh)), rect)
        else:
            pygame.draw.rect(surface, VOID_WALL_BASE, rect)
            pygame.draw.rect(surface, VOID_WALL_RIM, rect, 2)

    # Exits
    for room_exit in room.exits:
        ex, ey, ew, eh = room_exit.rect
        pulse = int(math.sin(elapsed * 4.0) * 18)
        exit_col = (min(255, 76 + pulse), 48, min(255, 142 + pulse))
        pygame.draw.rect(surface, exit_col, (ex, ey, ew, eh))
        pygame.draw.rect(surface, COLOR_PURPLE, (ex, ey, ew, eh), 2)
        if room_exit.label:
            lx = ex + ew + 4 if ex < INTERNAL_WIDTH // 2 else ex - 4
            align = "midleft" if ex < INTERNAL_WIDTH // 2 else "midright"
            TextRenderer.draw_text(
                surface,
                room_exit.label,
                lx,
                ey + eh // 2,
                size=11,
                color=COLOR_LIGHT_GRAY,
                align=align,
            )

    # Cave inscriptions (e.g., Sala 4 Prece hint)
    for ins in exploration.current_inscriptions:
        ix, iy = int(ins.x), int(ins.y)
        glow_r = 14 + int(math.sin(elapsed * 3.5) * 2)
        pygame.draw.circle(surface, (95, 145, 220), (ix, iy), glow_r, 1)
        ins_sprite = media.get_or_create_map_sprite("inscription", size=(22, 22))
        surface.blit(ins_sprite, ins_sprite.get_rect(center=(ix, iy)))
        TextRenderer.draw_text(
            surface,
            "Inscrição",
            ix,
            iy - 16,
            size=11,
            color=COLOR_CYAN if not ins.read else COLOR_LIGHT_GRAY,
            align="midbottom",
        )

    # Pickups
    for pickup in exploration.current_pickups:
        if pickup.collected:
            continue
        px, py = int(pickup.x), int(pickup.y)
        item = catalog.items.get(pickup.item_id)
        cat_key = f"pickup_{item.category}" if item is not None else "pickup_heal"
        bob = int(math.sin(elapsed * 4.5 + px) * 2)
        sprite = media.get_or_create_map_sprite(cat_key, size=(20, 20))
        surface.blit(sprite, sprite.get_rect(center=(px, py + bob)))
        if item is not None:
            TextRenderer.draw_text(
                surface,
                item.name.split()[0],
                px,
                py - 12,
                size=11,
                color=COLOR_GOLD if item.is_passive else COLOR_WHITE,
                align="midbottom",
            )

    # Final Seal Altar
    altar = room.seal_altar
    if altar is not None:
        ax, ay = int(altar.x), int(altar.y)
        locked = exploration.is_boss_alive_in_current_room()
        glow_r = 20 + int(math.sin(elapsed * 3.5) * 3)
        ring_col = COLOR_MID_GRAY if locked else COLOR_GOLD
        pygame.draw.circle(surface, ring_col, (ax, ay), glow_r, 2)
        altar_sprite = media.get_or_create_map_sprite("seal_altar", size=(28, 28))
        surface.blit(altar_sprite, altar_sprite.get_rect(center=(ax, ay)))
        TextRenderer.draw_text(
            surface,
            "7º Selo" + (" (Selado)" if locked else ""),
            ax,
            ay - 24,
            size=12,
            color=COLOR_MID_GRAY if locked else COLOR_GOLD,
            align="midbottom",
        )

    # Visible map enemies with facing indicators
    for enemy in exploration.current_enemies:
        if not enemy.alive:
            continue
        _draw_enemy_map_entity(surface, enemy, media, elapsed)

    # Player
    px, py = int(exploration.player_x), int(exploration.player_y)
    player_sprite = media.get_or_create_map_sprite("player", size=(24, 24))
    surface.blit(player_sprite, player_sprite.get_rect(center=(px, py)))
    # Subtle player facing pip
    pfx, pfy = exploration.player_facing
    pygame.draw.circle(
        surface,
        COLOR_GOLD,
        (int(px + pfx * 11), int(py + pfy * 11)),
        2,
    )

    # Visual eccentric-status border pulse when Vertigem do Vazio is active
    if has_eccentric_status(player):
        pulse_alpha = 55 + int(abs(math.sin(elapsed * 5.0)) * 45)
        vertigo = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(
            vertigo,
            (185, 60, 235, pulse_alpha),
            (0, 44, INTERNAL_WIDTH, INTERNAL_HEIGHT - 88),
            width=8,
        )
        surface.blit(vertigo, (0, 0))


def draw_battle_scene(
    surface: pygame.Surface,
    combat: CombatSession,
    media: Stage07MediaStore,
    elapsed: float,
) -> None:
    """Renders the HUD-free upper battle viewport (Void Cave corridor, enemy art, hero back)."""
    w, h = surface.get_size()
    layout = get_battle_layout(w, h)
    viewport = layout["viewport"]
    enemy_rect = layout["enemy_art"]
    player_rect = layout["player_back"]

    # Deep atmospheric Void Cave corridor perspective (strictly inside viewport)
    pygame.draw.rect(surface, (11, 8, 20), viewport)

    cx = viewport.centerx
    vanish_y = int(viewport.height * 0.42)

    # Receding cavern side walls
    pygame.draw.polygon(
        surface,
        (22, 16, 36),
        [(0, 0), (cx - 125, vanish_y - 36), (cx - 125, vanish_y + 42), (0, viewport.bottom)],
    )
    pygame.draw.polygon(
        surface,
        (22, 16, 36),
        [(w, 0), (cx + 125, vanish_y - 36), (cx + 125, vanish_y + 42), (w, viewport.bottom)],
    )
    # Stone perspective floor
    pygame.draw.polygon(
        surface,
        (28, 22, 42),
        [(0, viewport.bottom), (cx - 125, vanish_y + 42), (cx + 125, vanish_y + 42), (w, viewport.bottom)],
    )
    # Perspective stone arch ribs
    for frac in (0.28, 0.52, 0.78):
        arch_w = int(w * frac)
        arch_h = int(viewport.height * (0.45 + 0.45 * frac))
        arch_rect = pygame.Rect(cx - arch_w // 2, viewport.bottom - arch_h, arch_w, arch_h)
        pygame.draw.rect(surface, (46, 34, 70), arch_rect, 2)

    # Subtle glowing void crystal veins on cavern walls (pure background art, no HUD)
    vein_col = (88, 44, 138)
    pygame.draw.line(surface, vein_col, (34, 38), (110, 94), 2)
    pygame.draw.line(surface, vein_col, (w - 34, 38), (w - 110, 94), 2)

    # Prominent enemy battle art centered in upper-middle viewport
    enemy = combat.enemy
    enemy_art = media.get_or_create_enemy_battle_art(
        enemy.battle_sprite_key or enemy.sprite_key,
        size=(enemy_rect.width, enemy_rect.height),
    )
    bob = int(math.sin(elapsed * 2.8) * 3)
    draw_enemy_rect = enemy_rect.move(0, bob)
    if draw_enemy_rect.bottom > viewport.bottom - 4:
        draw_enemy_rect.bottom = viewport.bottom - 4
    if draw_enemy_rect.top < viewport.top:
        draw_enemy_rect.top = viewport.top

    # Boss barrier visual aura (purely visual, no text in upper viewport)
    if (
        enemy.is_boss
        and enemy.prece_stages_required > 0
        and enemy.prece_stages_completed < enemy.prece_stages_required
    ):
        shield_r = max(enemy_rect.width, enemy_rect.height) // 2 + int(math.sin(elapsed * 4.0) * 3)
        pygame.draw.circle(surface, (165, 95, 240), draw_enemy_rect.center, shield_r, 2)

    surface.blit(enemy_art, draw_enemy_rect)

    # Protagonist back sprite in lower-middle foreground facing the enemy
    player_back = media.get_or_create_protagonist_back_sprite(
        size=(player_rect.width, player_rect.height)
    )
    surface.blit(player_back, player_rect)


def draw_inscription_overlay(
    surface: pygame.Surface,
    inscription: InscriptionText,
    line_index: int,
) -> None:
    """Renders an interactive cave inscription box (e.g., Sala 4 Prece clue)."""
    dim = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    dim.fill((6, 4, 12, 165))
    surface.blit(dim, (0, 0))

    box = pygame.Rect(48, 112, INTERNAL_WIDTH - 96, 136)
    TextRenderer.draw_panel(surface, box, bg_color=(18, 16, 32), border_color=COLOR_CYAN, border_width=2)

    TextRenderer.draw_text(
        surface,
        inscription.title,
        box.left + 14,
        box.top + 10,
        size=16,
        color=COLOR_GOLD,
    )
    TextRenderer.draw_text(
        surface,
        f"{min(line_index + 1, len(inscription.lines))}/{len(inscription.lines)}",
        box.right - 14,
        box.top + 12,
        size=12,
        color=COLOR_LIGHT_GRAY,
        align="topright",
    )

    line_text = inscription.lines[line_index] if 0 <= line_index < len(inscription.lines) else ""
    for i, wrapped in enumerate(_wrap_text(line_text, 64)[:4]):
        TextRenderer.draw_text(
            surface,
            wrapped,
            box.left + 14,
            box.top + 38 + i * 18,
            size=14,
            color=COLOR_WHITE,
        )

    TextRenderer.draw_text(
        surface,
        "[E / Enter / Espaço] Continuar",
        box.centerx,
        box.bottom - 18,
        size=12,
        color=COLOR_GOLD,
        align="midtop",
    )


def draw_victory_overlay(
    surface: pygame.Surface,
    narrative: StageNarrativeData,
    enemies_defeated: int,
    auto_wins: int,
) -> None:
    """Draws the Stage 07 Cosmic Seal victory overlay."""
    dim = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    dim.fill((8, 6, 16, 210))
    surface.blit(dim, (0, 0))

    panel = pygame.Rect(74, 72, INTERNAL_WIDTH - 148, INTERNAL_HEIGHT - 144)
    TextRenderer.draw_panel(surface, panel, bg_color=(20, 16, 34), border_color=COLOR_GOLD, border_width=2)

    TextRenderer.draw_text(
        surface,
        "★ 7º SELO CÓSMICO CONQUISTADO! ★",
        panel.centerx,
        panel.top + 16,
        size=18,
        color=COLOR_GOLD,
        align="midtop",
    )

    y = panel.top + 50
    for line in narrative.stage_victory[:3]:
        for wrapped in _wrap_text(line, 58)[:2]:
            TextRenderer.draw_text(
                surface, wrapped, panel.centerx, y, size=14, color=COLOR_WHITE, align="midtop"
            )
            y += 18

    TextRenderer.draw_text(
        surface,
        f"Combates vencidos: {enemies_defeated}  •  Vitórias Automáticas: {auto_wins}",
        panel.centerx,
        panel.bottom - 58,
        size=13,
        color=COLOR_CYAN,
        align="midtop",
    )
    TextRenderer.draw_text(
        surface,
        "[E / Enter] Retornar ao Lobby  •  [R] Jogar Novamente",
        panel.centerx,
        panel.bottom - 26,
        size=13,
        color=COLOR_GOLD,
        align="midtop",
    )


def draw_defeat_overlay(surface: pygame.Surface, reason: str) -> None:
    """Draws the Stage 07 defeat overlay when rolling HP reaches 0."""
    dim = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    dim.fill((16, 4, 8, 220))
    surface.blit(dim, (0, 0))

    panel = pygame.Rect(86, 86, INTERNAL_WIDTH - 172, INTERNAL_HEIGHT - 172)
    TextRenderer.draw_panel(surface, panel, bg_color=(26, 12, 18), border_color=COLOR_RED, border_width=2)

    TextRenderer.draw_text(
        surface,
        "DERROTA NA CAVERNA DO VAZIO",
        panel.centerx,
        panel.top + 18,
        size=18,
        color=COLOR_RED,
        align="midtop",
    )

    y = panel.top + 56
    for wrapped in _wrap_text(reason, 56)[:3]:
        TextRenderer.draw_text(
            surface, wrapped, panel.centerx, y, size=14, color=COLOR_WHITE, align="midtop"
        )
        y += 18

    TextRenderer.draw_text(
        surface,
        "[E / Enter / R] Reiniciar Fase  •  [ESC] Retornar ao Lobby",
        panel.centerx,
        panel.bottom - 28,
        size=13,
        color=COLOR_GOLD,
        align="midtop",
    )
