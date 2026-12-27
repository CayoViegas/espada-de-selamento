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
from src.scenes.stage_07_void_cave.stage_07_hud import (
    draw_odometer,
    get_battle_layout,
)
from src.shared.render import gfx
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

    # Vision cone (patrol vs spotting vs alerted) for clear flanking/back-strike readability
    fx, fy = enemy.facing_x, enemy.facing_y
    mag = math.hypot(fx, fy)
    nx, ny = (fx / mag, fy / mag) if mag > 1e-4 else (0.0, 1.0)
    base_angle = math.atan2(ny, nx)
    half_angle = math.acos(max(-1.0, min(1.0, enemy.vision_cone_cos)))
    cone_r = min(68.0, max(32.0, enemy.aggro_radius * 0.62))

    if enemy.alerted:
        cone_rgba = (235, 65, 65, 62)
        indicator_col = COLOR_RED
    elif enemy.alert_timer > 0.0:
        cone_rgba = (245, 195, 55, 52)
        indicator_col = COLOR_GOLD
    else:
        cone_rgba = (tier_col[0], tier_col[1], tier_col[2], 30)
        indicator_col = tier_col

    cone_size = int(cone_r * 2) + 8
    cone_surf = gfx.layer(surface, (cone_size, cone_size), pygame.SRCALPHA)
    oc = cone_size // 2
    pts: list[tuple[int, int]] = [(oc, oc)]
    steps = 8
    for i in range(steps + 1):
        ang = base_angle - half_angle + (2.0 * half_angle * i / steps)
        pts.append((oc + int(math.cos(ang) * cone_r), oc + int(math.sin(ang) * cone_r)))
    gfx.polygon(cone_surf, cone_rgba, pts)
    gfx.lines(cone_surf, indicator_col, True, pts, 1)
    surface.blit(cone_surf, (ex - oc, ey - oc))

    # Facing chevron
    perp_x, perp_y = -ny, nx
    cone_tip = (int(ex + nx * 22), int(ey + ny * 22))
    cone_left = (int(ex + nx * 13 + perp_x * 8), int(ey + ny * 13 + perp_y * 8))
    cone_right = (int(ex + nx * 13 - perp_x * 8), int(ey + ny * 13 - perp_y * 8))
    gfx.polygon(surface, indicator_col, [cone_tip, cone_left, cone_right], 1)

    # Subtle tier ring around enemy
    ring_r = 16 if enemy.is_boss else 13
    gfx.circle(surface, indicator_col, (ex, ey), ring_r, 1)

    sprite_size = (32, 32) if enemy.is_boss else (24, 24)
    sprite = media.get_or_create_map_sprite(enemy.sprite_key, size=sprite_size, target=surface)
    bob = int(math.sin(elapsed * 4.0 + ex) * 1.5)
    surface.blit(sprite, sprite.get_rect(center=(ex, ey + bob)))

    if enemy.alerted:
        TextRenderer.draw_text(
            surface, "!", ex, ey - ring_r - 12, size=14, color=COLOR_RED, align="center"
        )
    elif enemy.alert_timer > 0.0:
        TextRenderer.draw_text(
            surface, "?", ex, ey - ring_r - 12, size=13, color=COLOR_GOLD, align="center"
        )


def _draw_player_strike_arc(
    surface: pygame.Surface,
    px: int,
    py: int,
    exploration: Stage07Exploration,
) -> None:
    """Renders a crisp Persona-style sword-slash crescent arc in front of the player."""
    duration = max(0.01, exploration.STRIKE_DURATION)
    progress = max(0.0, min(1.0, 1.0 - (exploration.strike_timer / duration)))
    sfx, sfy = exploration.strike_facing
    base_angle = math.atan2(sfy, sfx)
    half_arc = 1.05
    outer_r = exploration.STRIKE_RANGE
    inner_r = outer_r * 0.48

    arc_size = int(outer_r * 2) + 12
    arc_surf = gfx.layer(surface, (arc_size, arc_size), pygame.SRCALPHA)
    c = arc_size // 2

    start_ang = base_angle - half_arc
    sweep_end = start_ang + (2.0 * half_arc) * min(1.0, 0.25 + progress * 0.85)
    alpha = int(205 * (1.0 - progress * 0.55))

    outer_pts: list[tuple[int, int]] = []
    inner_pts: list[tuple[int, int]] = []
    segs = 10
    for i in range(segs + 1):
        ang = start_ang + (sweep_end - start_ang) * (i / segs)
        outer_pts.append((c + int(math.cos(ang) * outer_r), c + int(math.sin(ang) * outer_r)))
        inner_pts.append((c + int(math.cos(ang) * inner_r), c + int(math.sin(ang) * inner_r)))

    poly = outer_pts + list(reversed(inner_pts))
    if len(poly) >= 3:
        gfx.polygon(arc_surf, (130, 235, 255, alpha), poly)
        gfx.lines(arc_surf, (255, 235, 140, min(255, alpha + 45)), False, outer_pts, 2)

    tip_x = c + int(math.cos(sweep_end) * outer_r)
    tip_y = c + int(math.sin(sweep_end) * outer_r)
    gfx.line(arc_surf, (255, 255, 255, min(255, alpha + 50)), (c, c), (tip_x, tip_y), 2)
    surface.blit(arc_surf, (px - c, py - c))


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
                    gfx.rect(surface, tile_alt, (gx, gy, 32, 32))

    # Status hazards (e.g., Névoa de Vertigem in Sala 3)
    for hazard in room.hazards:
        hx, hy, hw, hh = hazard.rect
        pulse = 90 + int(math.sin(elapsed * 4.5) * 35)
        mist = gfx.layer(surface, (hw, hh), pygame.SRCALPHA)
        mist.fill((145, 45, 205, pulse))
        surface.blit(mist, (hx, hy))
        gfx.rect(surface, (205, 110, 255), (hx, hy, hw, hh), 1)

    # Walls
    wall_tile = media.get_tile("wall_void")
    for wx, wy, ww, wh in room.walls:
        rect = pygame.Rect(wx, wy, ww, wh)
        if wall_tile is not None:
            surface.blit(pygame.transform.scale(wall_tile, (ww, wh)), rect)
        else:
            gfx.rect(surface, VOID_WALL_BASE, rect)
            gfx.rect(surface, VOID_WALL_RIM, rect, 2)

    # Exits
    for room_exit in room.exits:
        ex, ey, ew, eh = room_exit.rect
        pulse = int(math.sin(elapsed * 4.0) * 18)
        exit_col = (min(255, 76 + pulse), 48, min(255, 142 + pulse))
        gfx.rect(surface, exit_col, (ex, ey, ew, eh))
        gfx.rect(surface, COLOR_PURPLE, (ex, ey, ew, eh), 2)
        if room_exit.label:
            # Above the doorway: the player arrives level with its middle.
            left_side = ex < INTERNAL_WIDTH // 2
            lx = ex + 4 if left_side else ex + ew - 4
            align = "bottomleft" if left_side else "bottomright"
            TextRenderer.draw_text(
                surface,
                room_exit.label,
                lx,
                ey - 3,
                size=11,
                color=COLOR_LIGHT_GRAY,
                align=align,
            )

    # Cave inscriptions (e.g., Sala 4 Prece hint)
    for ins in exploration.current_inscriptions:
        ix, iy = int(ins.x), int(ins.y)
        glow_r = 14 + int(math.sin(elapsed * 3.5) * 2)
        gfx.circle(surface, (95, 145, 220), (ix, iy), glow_r, 1)
        ins_sprite = media.get_or_create_map_sprite("inscription", size=(22, 22), target=surface)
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
        sprite = media.get_or_create_map_sprite(cat_key, size=(20, 20), target=surface)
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
        gfx.circle(surface, ring_col, (ax, ay), glow_r, 2)
        altar_sprite = media.get_or_create_map_sprite("seal_altar", size=(28, 28), target=surface)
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

    # Player + active Persona-style sword-slash arc
    px, py = int(exploration.player_x), int(exploration.player_y)
    if exploration.is_striking:
        _draw_player_strike_arc(surface, px, py, exploration)
    player_sprite = media.get_or_create_map_sprite("player", size=(24, 24), target=surface)
    surface.blit(player_sprite, player_sprite.get_rect(center=(px, py)))
    # Subtle player facing pip
    pfx, pfy = exploration.player_facing
    gfx.circle(
        surface,
        COLOR_GOLD,
        (int(px + pfx * 11), int(py + pfy * 11)),
        2,
    )

    # Visual eccentric-status border pulse when Vertigem do Vazio is active
    if has_eccentric_status(player):
        pulse_alpha = 55 + int(abs(math.sin(elapsed * 5.0)) * 45)
        vertigo = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        gfx.rect(
            vertigo,
            (185, 60, 235, pulse_alpha),
            (0, 44, INTERNAL_WIDTH, INTERNAL_HEIGHT - 88),
            width=8,
        )
        surface.blit(vertigo, (0, 0))


def _apply_hit_flash(
    sprite: pygame.Surface, rgb_add: tuple[int, int, int]
) -> pygame.Surface:
    flashed = sprite.copy()
    flashed.fill(rgb_add, special_flags=pygame.BLEND_RGB_ADD)
    return flashed


def _draw_combat_visual_events(
    surface: pygame.Surface,
    combat: CombatSession,
    viewport: pygame.Rect,
    enemy_rect: pygame.Rect,
    player_rect: pygame.Rect,
) -> None:
    """Renders ephemeral floating damage numbers and callouts near affected sprites."""
    target_counts: dict[str, int] = {}
    for ev in combat.visual_events:
        idx = target_counts.get(ev.target, 0)
        target_counts[ev.target] = idx + 1

        max_ttl = max(0.01, ev.max_ttl)
        progress = max(0.0, min(1.0, 1.0 - (ev.ttl / max_ttl)))
        float_up = int(progress * 24)

        if ev.target == "enemy":
            base_x = enemy_rect.centerx
            base_y = enemy_rect.top + 38 + idx * 18
        elif ev.target == "player":
            base_x = player_rect.centerx
            base_y = player_rect.top + 8 + idx * 16
        else:
            base_x = viewport.centerx
            base_y = viewport.centery - 12 + idx * 18

        y = max(viewport.top + 10, min(viewport.bottom - 12, base_y - float_up))

        if ev.kind == "crit":
            col, size = COLOR_GOLD, 19
        elif ev.kind == "heal":
            col, size = COLOR_GREEN, 16
        elif ev.kind == "guts":
            col, size = COLOR_CYAN, 18
        elif ev.kind == "prece":
            col, size = (245, 225, 165), 17
        elif ev.kind == "miss":
            col, size = COLOR_LIGHT_GRAY, 15
        elif ev.kind == "status":
            col, size = (235, 130, 255), 15
        elif ev.kind == "info":
            col, size = COLOR_GOLD, 15
        else:
            col = COLOR_RED if ev.target == "player" else COLOR_WHITE
            size = 16

        TextRenderer.draw_text(
            surface,
            ev.text,
            base_x,
            y,
            size=size,
            color=col,
            align="center",
        )


def draw_battle_scene(
    surface: pygame.Surface,
    combat: CombatSession,
    media: Stage07MediaStore,
    elapsed: float,
) -> None:
    """Renders the upper battle viewport (Void Cave, enemy art + head odometer, hero back, VFX)."""
    w, h = surface.get_size()
    layout = get_battle_layout(w, h)
    viewport = layout["viewport"]
    enemy_rect = layout["enemy_art"]
    enemy_odo_rect = layout["enemy_odometer_rect"]
    player_rect = layout["player_back"]

    # Deep atmospheric Void Cave corridor perspective (strictly inside viewport)
    gfx.rect(surface, (11, 8, 20), viewport)

    cx = viewport.centerx
    vanish_y = int(viewport.height * 0.42)

    # Receding cavern side walls
    gfx.polygon(
        surface,
        (22, 16, 36),
        [(0, 0), (cx - 125, vanish_y - 36), (cx - 125, vanish_y + 42), (0, viewport.bottom)],
    )
    gfx.polygon(
        surface,
        (22, 16, 36),
        [(w, 0), (cx + 125, vanish_y - 36), (cx + 125, vanish_y + 42), (w, viewport.bottom)],
    )
    # Stone perspective floor
    gfx.polygon(
        surface,
        (28, 22, 42),
        [(0, viewport.bottom), (cx - 125, vanish_y + 42), (cx + 125, vanish_y + 42), (w, viewport.bottom)],
    )
    # Perspective stone arch ribs
    for frac in (0.28, 0.52, 0.78):
        arch_w = int(w * frac)
        arch_h = int(viewport.height * (0.45 + 0.45 * frac))
        arch_rect = pygame.Rect(cx - arch_w // 2, viewport.bottom - arch_h, arch_w, arch_h)
        gfx.rect(surface, (46, 34, 70), arch_rect, 2)

    # Subtle glowing void crystal veins on cavern walls (pure background art, no HUD)
    vein_col = (88, 44, 138)
    gfx.line(surface, vein_col, (34, 38), (110, 94), 2)
    gfx.line(surface, vein_col, (w - 34, 38), (w - 110, 94), 2)

    # Prominent enemy battle art centered in upper-middle viewport (with hit flash & shake)
    enemy = combat.enemy
    enemy_art = media.get_or_create_enemy_battle_art(
        enemy.battle_sprite_key or enemy.sprite_key,
        size=(enemy_rect.width, enemy_rect.height),
        target=surface,
    )
    if combat.enemy_hit_flash > 0.0:
        flash_rgb = (180, 160, 70) if combat.last_smash else (150, 135, 135)
        enemy_art = _apply_hit_flash(enemy_art, flash_rgb)

    bob = int(math.sin(elapsed * 2.8) * 3)
    enemy_shake_x = (
        int(math.sin(elapsed * 70.0) * 6.0 * min(1.0, combat.enemy_shake_timer / 0.28))
        if combat.enemy_shake_timer > 0.0
        else 0
    )
    draw_enemy_rect = enemy_rect.move(enemy_shake_x, bob)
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
        gfx.circle(surface, (165, 95, 240), draw_enemy_rect.center, shield_r, 2)

    surface.blit(enemy_art, draw_enemy_rect)

    # Compact Enemy HP Odometer anchored near the enemy's head (AC-20a)
    enemy_rolling = combat.is_enemy_hp_rolling or combat.enemy_hit_flash > 0.0
    odo_draw_rect = enemy_odo_rect.move(enemy_shake_x // 2, 0)
    draw_odometer(
        surface,
        odo_draw_rect,
        combat.enemy_displayed_hp,
        digits=3,
        label="HP",
        bg_color=(42, 16, 26) if enemy_rolling else (16, 12, 26),
        drum_color=(20, 8, 16) if enemy_rolling else (8, 8, 14),
        border_color=COLOR_GOLD if enemy_rolling else (112, 74, 148),
        digit_color=COLOR_GOLD if enemy_rolling else COLOR_WHITE,
        label_color=COLOR_ORANGE if enemy_rolling else COLOR_LIGHT_GRAY,
        font_size=13,
    )

    # Protagonist back sprite in lower-middle foreground facing the enemy (with hit flash & shake)
    player_back = media.get_or_create_protagonist_back_sprite(
        size=(player_rect.width, player_rect.height), target=surface
    )
    if combat.player_hit_flash > 0.0:
        player_back = _apply_hit_flash(player_back, (175, 45, 45))

    player_shake_x = (
        int(math.sin(elapsed * 75.0) * 6.0 * min(1.0, combat.player_shake_timer / 0.28))
        if combat.player_shake_timer > 0.0
        else 0
    )
    draw_player_rect = player_rect.move(player_shake_x, 0)
    surface.blit(player_back, draw_player_rect)

    # Brief red impact border pulse inside viewport when protagonist takes damage
    if combat.player_hit_flash > 0.0:
        hit_alpha = int(110 * min(1.0, combat.player_hit_flash / 0.24))
        hit_fx = gfx.layer(surface, (viewport.width, viewport.height), pygame.SRCALPHA)
        gfx.rect(hit_fx, (220, 40, 50, hit_alpha), hit_fx.get_rect(), width=6)
        surface.blit(hit_fx, viewport.topleft)

    # Ephemeral floating combat feedback numbers/callouts (AC-22a)
    _draw_combat_visual_events(surface, combat, viewport, draw_enemy_rect, draw_player_rect)


def draw_inscription_overlay(
    surface: pygame.Surface,
    inscription: InscriptionText,
    line_index: int,
) -> None:
    """Renders an interactive cave inscription box (e.g., Sala 4 Prece clue)."""
    dim = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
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
    dim = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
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
    dim = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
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
