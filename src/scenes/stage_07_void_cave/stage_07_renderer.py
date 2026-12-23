"""Procedural + asset-backed renderer for Stage 07 (Caverna do Vazio)."""
import math
import pygame

from src.core.constants import (
    COLOR_BLACK,
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_DEEP_PURPLE,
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
    DialogueNode,
    EnemyState,
    ItemData,
    PlayerSurvivalState,
    Stage07Catalog,
)
from src.shared.ui.text_renderer import TextRenderer
from src.systems.stage_07_void_cave.stage_07_combat import CombatSession
from src.systems.stage_07_void_cave.stage_07_exploration import Stage07Exploration
from src.systems.stage_07_void_cave.stage_07_media import Stage07MediaStore
from src.systems.stage_07_void_cave.stage_07_survival import (
    COIN_HEADS,
    COIN_TAILS,
    CoinFlipResult,
    get_distortion_level,
)

VOID_FLOOR_DARK = (18, 15, 28)
VOID_FLOOR_TILE = (24, 20, 36)
VOID_VEIN_PURPLE = (62, 30, 95)
VOID_VEIN_CRIMSON = (88, 24, 42)
VOID_WALL_BASE = (36, 31, 48)
VOID_WALL_RIM = (72, 54, 96)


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


def _draw_enemy_sprite(
    surface: pygame.Surface,
    enemy: EnemyState,
    media: Stage07MediaStore,
    elapsed: float,
) -> None:
    ex, ey = int(enemy.x), int(enemy.y)
    legs_part = enemy.get_part("legs")
    legs_severed = enemy.legs_severed_pre_combat or (legs_part is not None and legs_part.destroyed)

    if legs_severed:
        # Visible crimson puddle & severed leg marks on the cave floor
        pygame.draw.ellipse(surface, (110, 18, 28), (ex - 16, ey + 2, 32, 12))
        pygame.draw.line(surface, (165, 32, 42), (ex - 10, ey + 9), (ex - 4, ey + 13), 2)
        pygame.draw.line(surface, (165, 32, 42), (ex + 5, ey + 9), (ex + 11, ey + 13), 2)

    sprite = media.get_sprite(enemy.sprite_key)
    if sprite is not None:
        rect = sprite.get_rect(center=(ex, ey + (4 if legs_severed else 0)))
        surface.blit(sprite, rect)
    elif enemy.enemy_id == "void_pursuer":
        bob = int(math.sin(elapsed * 4.0) * (1 if legs_severed else 2))
        body_y = ey + (4 if legs_severed else 0) + bob
        # Heavy void cloak & shoulders
        pygame.draw.rect(surface, (52, 24, 62), (ex - 11, body_y - 12, 22, 18), border_radius=3)
        pygame.draw.circle(surface, (190, 180, 195), (ex, body_y - 14), 6)
        pygame.draw.circle(surface, COLOR_RED, (ex - 2, body_y - 15), 1)
        pygame.draw.circle(surface, COLOR_RED, (ex + 2, body_y - 15), 1)
        # Cleaver blade
        pygame.draw.polygon(
            surface,
            (180, 185, 200),
            [(ex + 10, body_y - 10), (ex + 20, body_y - 4), (ex + 17, body_y + 7), (ex + 9, body_y + 2)],
        )
        if not legs_severed:
            pygame.draw.line(surface, (70, 52, 84), (ex - 5, body_y + 6), (ex - 6, body_y + 14), 3)
            pygame.draw.line(surface, (70, 52, 84), (ex + 5, body_y + 6), (ex + 6, body_y + 14), 3)
    elif enemy.enemy_id == "void_hound":
        bob = int(math.sin(elapsed * 6.0) * 1.5)
        pygame.draw.ellipse(surface, (74, 30, 54), (ex - 13, ey - 7 + bob, 26, 14))
        pygame.draw.circle(surface, (95, 36, 62), (ex + 10, ey - 4 + bob), 6)
        pygame.draw.circle(surface, COLOR_GOLD, (ex + 12, ey - 6 + bob), 2)
        if not legs_severed:
            for lx in (-9, -3, 4, 9):
                pygame.draw.line(surface, (55, 22, 42), (ex + lx, ey + 5), (ex + lx, ey + 11), 2)
    else:
        # void_adept / generic intelligent cultist
        bob = int(math.sin(elapsed * 3.0) * 1.5)
        cloak_col = (58, 72, 118) if enemy.pacified else (74, 32, 110)
        pygame.draw.polygon(
            surface,
            cloak_col,
            [(ex, ey - 16 + bob), (ex + 11, ey + 11), (ex - 11, ey + 11)],
        )
        pygame.draw.circle(surface, (205, 198, 215), (ex, ey - 12 + bob), 5)
        # Void staff
        pygame.draw.line(surface, COLOR_GOLD, (ex + 10, ey - 14), (ex + 10, ey + 11), 2)
        orb_col = COLOR_CYAN if enemy.pacified else COLOR_PURPLE
        pygame.draw.circle(surface, orb_col, (ex + 10, ey - 15), 3)

    if enemy.pacified:
        pygame.draw.circle(surface, COLOR_CYAN, (ex, ey), 16, 1)
        TextRenderer.draw_text(
            surface,
            "Pacificado",
            ex,
            ey - 26,
            size=12,
            color=COLOR_CYAN,
            align="midbottom",
        )
    elif enemy.distracted_pos is not None:
        TextRenderer.draw_text(
            surface,
            "Distraído!",
            ex,
            ey - 22,
            size=12,
            color=COLOR_GOLD,
            align="midbottom",
        )
    elif legs_severed:
        TextRenderer.draw_text(
            surface,
            "Sem Pernas",
            ex,
            ey - 24,
            size=12,
            color=COLOR_RED,
            align="midbottom",
        )


def _draw_player_sprite(
    surface: pygame.Surface,
    exploration: Stage07Exploration,
    player: PlayerSurvivalState,
    media: Stage07MediaStore,
) -> None:
    px, py = int(exploration.player_x), int(exploration.player_y)
    sprite = media.get_sprite("player")
    if sprite is not None:
        rect = sprite.get_rect(center=(px, py))
        surface.blit(sprite, rect)
        return

    # Seal-Bearer procedural sprite
    pygame.draw.ellipse(surface, (8, 6, 14), (px - 9, py + 5, 18, 7))
    cloak_col = (44, 62, 108)
    pygame.draw.rect(surface, cloak_col, (px - 7, py - 6, 14, 14), border_radius=3)
    pygame.draw.circle(surface, (232, 215, 195), (px, py - 10), 5)
    pygame.draw.arc(surface, COLOR_GOLD, (px - 6, py - 15, 12, 8), 0.2, 2.9, 2)

    # Espada de Selamento
    fx, fy = exploration.player_facing
    sword_col = COLOR_MID_GRAY if player.right_arm_crippled else COLOR_CYAN
    hilt_x = px + int(fx * 6) + 4
    hilt_y = py + int(fy * 4)
    tip_x = hilt_x + int(fx * 12) + 3
    tip_y = hilt_y + int(fy * 12) - 4
    pygame.draw.line(surface, sword_col, (hilt_x, hilt_y), (tip_x, tip_y), 2)
    pygame.draw.circle(surface, COLOR_GOLD, (hilt_x, hilt_y), 2)

    # Lit torch glow in off-hand
    if player.torch_lit:
        tx, ty = px - 9, py - 4
        pygame.draw.line(surface, (140, 95, 50), (tx, ty + 5), (tx, ty - 2), 2)
        pygame.draw.circle(surface, COLOR_ORANGE, (tx, ty - 4), 4)
        pygame.draw.circle(surface, COLOR_GOLD, (tx, ty - 4), 2)


def _draw_torch_and_sanity_overlays(
    surface: pygame.Surface,
    exploration: Stage07Exploration,
    player: PlayerSurvivalState,
    elapsed: float,
) -> None:
    darkness = exploration.current_room.ambient_darkness
    alpha = int(max(40, min(215, darkness * (145 if player.torch_lit else 225))))

    overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((6, 4, 14, alpha))

    px, py = int(exploration.player_x), int(exploration.player_y)
    flicker = int(math.sin(elapsed * 9.0) * 4) if player.torch_lit else 0
    outer_r = (150 if player.torch_lit else 76) + flicker
    mid_r = int(outer_r * 0.68)
    inner_r = int(outer_r * 0.40)

    pygame.draw.circle(overlay, (14, 10, 22, max(0, alpha - 55)), (px, py), outer_r)
    pygame.draw.circle(overlay, (18, 12, 24, max(0, alpha - 115)), (px, py), mid_r)
    pygame.draw.circle(overlay, (0, 0, 0, 0), (px, py), inner_r)

    # Keep top/bottom HUD clear
    overlay.fill((0, 0, 0, 0), (0, 0, INTERNAL_WIDTH, 44))
    overlay.fill((0, 0, 0, 0), (0, INTERNAL_HEIGHT - 44, INTERNAL_WIDTH, 44))
    surface.blit(overlay, (0, 0))

    # Sanity distortion tint when Mind is low
    distortion = get_distortion_level(player)
    if distortion > 0.0:
        pulse = 0.5 + 0.5 * math.sin(elapsed * 5.5)
        tint_alpha = int(min(110, (35 + 65 * distortion) * (0.7 + 0.3 * pulse)))
        sanity_surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        pygame.draw.rect(
            sanity_surf,
            (130, 22, 165, tint_alpha),
            (0, 44, INTERNAL_WIDTH, INTERNAL_HEIGHT - 88),
            width=10,
        )
        # Subtle void whisper flicker lines
        for idx in range(3):
            ly = 60 + int(((elapsed * 45 + idx * 83) % (INTERNAL_HEIGHT - 120)))
            pygame.draw.line(
                sanity_surf,
                (170, 50, 210, tint_alpha // 2),
                (24, ly),
                (INTERNAL_WIDTH - 24, ly),
                1,
            )
        surface.blit(sanity_surf, (0, 0))


def draw_exploration(
    surface: pygame.Surface,
    exploration: Stage07Exploration,
    player: PlayerSurvivalState,
    catalog: Stage07Catalog,
    media: Stage07MediaStore,
    elapsed: float,
) -> None:
    """Renders the top-down Void Cave room, entities, traps, bait, and darkness."""
    room = exploration.current_room
    surface.fill(VOID_FLOOR_DARK)

    # Floor tiles (optional tile asset or procedural stone grid + void veins)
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
                    pygame.draw.rect(surface, VOID_FLOOR_TILE, (gx, gy, 32, 32))
        # Corruption veins
        pygame.draw.line(surface, VOID_VEIN_PURPLE, (40, 90), (220, 145), 2)
        pygame.draw.line(surface, VOID_VEIN_CRIMSON, (220, 145), (340, 250), 2)
        pygame.draw.line(surface, VOID_VEIN_PURPLE, (430, 80), (575, 225), 2)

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
        pulse = int(math.sin(elapsed * 4.0) * 20)
        exit_col = (min(255, 80 + pulse), 48, min(255, 140 + pulse))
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
                size=12,
                color=COLOR_LIGHT_GRAY,
                align=align,
            )

    # Pickups
    pickup_colors = {
        "torch": COLOR_GOLD,
        "ration": COLOR_ORANGE,
        "bandage": COLOR_WHITE,
        "purifying_herb": COLOR_GREEN,
        "lucky_coin": (255, 225, 90),
        "bear_trap": COLOR_LIGHT_GRAY,
    }
    for pickup in exploration.current_pickups:
        if pickup.collected:
            continue
        px, py = int(pickup.x), int(pickup.y)
        col = pickup_colors.get(pickup.item_id, COLOR_CYAN)
        bob = int(math.sin(elapsed * 4.5 + px) * 2)
        pygame.draw.circle(surface, (20, 14, 30), (px, py + 4), 8)
        pygame.draw.circle(surface, col, (px, py + bob), 6)
        pygame.draw.circle(surface, COLOR_WHITE, (px, py + bob), 6, 1)
        item = catalog.items.get(pickup.item_id)
        label = item.name.split()[0] if item else pickup.item_id
        TextRenderer.draw_text(
            surface,
            f"{label} x{pickup.quantity}",
            px,
            py - 12,
            size=11,
            color=col,
            align="midbottom",
        )

    # Risk Interactables (Relicário do Vazio)
    for risk in exploration.current_risk_interactables:
        rx, ry = int(risk.x), int(risk.y)
        chest_sprite = media.get_sprite("risk_chest")
        if chest_sprite is not None:
            surface.blit(chest_sprite, chest_sprite.get_rect(center=(rx, ry)))
        else:
            body_col = (52, 46, 62) if risk.resolved else (96, 36, 64)
            rim_col = COLOR_MID_GRAY if risk.resolved else COLOR_GOLD
            pygame.draw.rect(surface, body_col, (rx - 12, ry - 9, 24, 18), border_radius=3)
            pygame.draw.rect(surface, rim_col, (rx - 12, ry - 9, 24, 18), 2, border_radius=3)
            if not risk.resolved:
                pygame.draw.circle(surface, COLOR_RED, (rx, ry), 3)
        tag = "Aberto" if risk.resolved else risk.name
        TextRenderer.draw_text(
            surface,
            tag,
            rx,
            ry - 13,
            size=11,
            color=COLOR_MID_GRAY if risk.resolved else COLOR_GOLD,
            align="midbottom",
        )

    # Seal Altar (7th Cosmic Seal)
    altar = room.seal_altar
    if altar is not None:
        ax, ay = int(altar.x), int(altar.y)
        altar_sprite = media.get_sprite("seal_altar")
        if altar_sprite is not None:
            surface.blit(altar_sprite, altar_sprite.get_rect(center=(ax, ay)))
        else:
            glow_r = 22 + int(math.sin(elapsed * 3.5) * 4)
            pygame.draw.circle(surface, COLOR_DEEP_PURPLE, (ax, ay), glow_r)
            pygame.draw.circle(surface, COLOR_CYAN, (ax, ay), glow_r, 2)
            pygame.draw.rect(surface, (48, 42, 68), (ax - 16, ay - 10, 32, 20), border_radius=4)
            crest = [(ax, ay - 12), (ax + 9, ay), (ax, ay + 12), (ax - 9, ay)]
            pygame.draw.polygon(surface, COLOR_GOLD, crest)
            pygame.draw.polygon(surface, COLOR_WHITE, crest, 1)
        TextRenderer.draw_text(
            surface,
            altar.name,
            ax,
            ay - 28,
            size=13,
            color=COLOR_GOLD,
            align="midbottom",
        )

    # Placed Bear Traps
    for trap in exploration.current_traps:
        tx, ty = int(trap.x), int(trap.y)
        trap_sprite = media.get_sprite("bear_trap")
        if trap_sprite is not None:
            surface.blit(trap_sprite, trap_sprite.get_rect(center=(tx, ty)))
        elif trap.armed:
            pygame.draw.circle(surface, (150, 155, 170), (tx, ty), 9, 2)
            pygame.draw.circle(surface, COLOR_RED, (tx, ty), 3)
            for angle in range(0, 360, 60):
                rad = math.radians(angle)
                pygame.draw.line(
                    surface,
                    COLOR_WHITE,
                    (tx + int(math.cos(rad) * 5), ty + int(math.sin(rad) * 5)),
                    (tx + int(math.cos(rad) * 9), ty + int(math.sin(rad) * 9)),
                    1,
                )
        else:
            pygame.draw.line(surface, COLOR_RED, (tx - 7, ty - 4), (tx + 7, ty + 4), 2)
            pygame.draw.line(surface, COLOR_RED, (tx - 7, ty + 4), (tx + 7, ty - 4), 2)

    # Dropped Bait
    for bait in exploration.current_baits:
        bx, by = int(bait.x), int(bait.y)
        bait_sprite = media.get_sprite("bait")
        if bait_sprite is not None:
            surface.blit(bait_sprite, bait_sprite.get_rect(center=(bx, by)))
        else:
            ring_r = 10 + int((elapsed * 18) % 14)
            pygame.draw.circle(surface, COLOR_ORANGE, (bx, by), ring_r, 1)
            pygame.draw.ellipse(surface, (195, 105, 55), (bx - 6, by - 4, 12, 8))
            pygame.draw.ellipse(surface, COLOR_GOLD, (bx - 6, by - 4, 12, 8), 1)

    # Enemies
    for enemy in exploration.current_enemies:
        if not enemy.alive:
            continue
        _draw_enemy_sprite(surface, enemy, media, elapsed)

    # Player
    _draw_player_sprite(surface, exploration, player, media)

    # Lighting & Sanity distortion
    _draw_torch_and_sanity_overlays(surface, exploration, player, elapsed)


def draw_combat(
    surface: pygame.Surface,
    combat: CombatSession,
    media: Stage07MediaStore,
    submenu: str,
    action_index: int,
    target_index: int,
    item_index: int,
    consumable_ids: list[str],
    items_catalog: dict[str, ItemData],
    elapsed: float,
) -> None:
    """Renders the turn-based surgical combat view with body parts and telegraphs."""
    surface.fill((12, 9, 20))

    # Arena frame between top HUD (44) and bottom HUD (316)
    arena = pygame.Rect(8, 48, INTERNAL_WIDTH - 16, 264)
    TextRenderer.draw_panel(surface, arena, bg_color=(16, 12, 26), border_color=(90, 48, 118))

    # Header bar inside arena
    TextRenderer.draw_text(
        surface,
        f"COMBATE CIRÚRGICO — {combat.enemy.name.upper()}  (Turno {combat.turn_number})",
        arena.left + 10,
        arena.top + 6,
        size=16,
        color=COLOR_GOLD,
    )
    TextRenderer.draw_text(
        surface,
        "ZERO XP: Lutar consome recursos",
        arena.right - 10,
        arena.top + 8,
        size=13,
        color=COLOR_LIGHT_GRAY,
        align="topright",
    )

    # Telegraphed warning banner (AC-09 / AC-10)
    if combat.pending_telegraph is not None:
        pulse = int(math.sin(elapsed * 8.0) * 35)
        warn_bg = (min(255, 130 + pulse), 22, 34)
        warn_rect = pygame.Rect(arena.left + 10, arena.top + 26, arena.width - 20, 24)
        TextRenderer.draw_panel(surface, warn_rect, bg_color=warn_bg, border_color=COLOR_GOLD, border_width=1)
        warn_txt = (
            combat.pending_telegraph.telegraph_text
            or f"AVISO: {combat.enemy.name} prepara {combat.pending_telegraph.name}! Use GUARDAR!"
        )
        TextRenderer.draw_text(
            surface,
            f"⚠ {warn_txt}"[:84],
            warn_rect.centerx,
            warn_rect.centery,
            size=13,
            color=COLOR_WHITE,
            align="center",
        )

    # Left panel: Action / Item Menu
    menu_rect = pygame.Rect(arena.left + 10, arena.top + 56, 224, 134)
    TextRenderer.draw_panel(surface, menu_rect, bg_color=(22, 18, 34), border_color=COLOR_MID_GRAY, border_width=1)

    if submenu == "item":
        TextRenderer.draw_text(
            surface,
            "ITENS DE SOBREVIVÊNCIA ([Z] Voltar)",
            menu_rect.left + 8,
            menu_rect.top + 6,
            size=13,
            color=COLOR_CYAN,
        )
        if not consumable_ids:
            TextRenderer.draw_text(
                surface,
                "Nenhum consumível disponível.",
                menu_rect.left + 10,
                menu_rect.top + 32,
                size=13,
                color=COLOR_MID_GRAY,
            )
        else:
            for idx, item_id in enumerate(consumable_ids):
                item = items_catalog[item_id]
                qty = combat.player.inventory.get(item_id, 0)
                selected = idx == item_index
                prefix = "▶ " if selected else "  "
                col = COLOR_GOLD if selected else COLOR_WHITE
                TextRenderer.draw_text(
                    surface,
                    f"{prefix}{item.name} (x{qty})",
                    menu_rect.left + 8,
                    menu_rect.top + 28 + idx * 22,
                    size=14,
                    color=col,
                )
    else:
        header = "ESCOLHA A AÇÃO:" if submenu == "action" else "SELECIONE A PARTE DO CORPO →"
        TextRenderer.draw_text(
            surface,
            header,
            menu_rect.left + 8,
            menu_rect.top + 6,
            size=13,
            color=COLOR_GOLD if submenu == "target" else COLOR_CYAN,
        )
        heavy_ok = combat.can_heavy_strike()
        flee_pct = int(combat.get_flee_chance() * 100)
        actions = [
            ("Golpe (Espada)", True),
            ("Golpe Pesado" if heavy_ok else "Golpe Pesado [BLOQ.]", heavy_ok),
            ("Guardar (Anula Aposta)", True),
            ("Itens (Consumíveis)", True),
            (f"Fugir ({flee_pct}%)", True),
        ]
        for idx, (label, enabled) in enumerate(actions):
            selected = idx == action_index
            prefix = "▶ " if selected else "  "
            if not enabled:
                col = COLOR_MID_GRAY
            elif selected:
                col = COLOR_GOLD
            else:
                col = COLOR_WHITE
            TextRenderer.draw_text(
                surface,
                f"{prefix}{label}",
                menu_rect.left + 8,
                menu_rect.top + 26 + idx * 20,
                size=14,
                color=col,
            )

    # Right panel: Enemy Portrait + Selectable Body Parts (AC-07)
    parts_rect = pygame.Rect(menu_rect.right + 10, arena.top + 56, arena.right - menu_rect.right - 20, 134)
    TextRenderer.draw_panel(surface, parts_rect, bg_color=(22, 16, 32), border_color=COLOR_MID_GRAY, border_width=1)

    portrait = media.get_portrait(combat.enemy.sprite_key)
    if portrait is not None:
        scaled = pygame.transform.scale(portrait, (56, 56))
        surface.blit(scaled, (parts_rect.left + 8, parts_rect.top + 10))
    else:
        # Mini enemy silhouette box showing severed parts
        sil_rect = pygame.Rect(parts_rect.left + 8, parts_rect.top + 10, 56, 112)
        pygame.draw.rect(surface, (14, 10, 22), sil_rect)
        pygame.draw.rect(surface, (70, 48, 95), sil_rect, 1)
        cx, cy = sil_rect.centerx, sil_rect.centery
        head_p = next((p for p in combat.enemy.parts if p.role == "head"), None)
        arm_p = next((p for p in combat.enemy.parts if p.role == "weapon"), None)
        legs_p = next((p for p in combat.enemy.parts if p.role == "legs"), None)
        torso_p = next((p for p in combat.enemy.parts if p.role == "torso"), None)
        pygame.draw.circle(
            surface,
            COLOR_MID_GRAY if (head_p and head_p.destroyed) else COLOR_WHITE,
            (cx, cy - 30),
            9,
        )
        pygame.draw.rect(
            surface,
            COLOR_RED if (torso_p and torso_p.hp < torso_p.max_hp) else COLOR_PURPLE,
            (cx - 12, cy - 18, 24, 30),
        )
        if not (arm_p and arm_p.destroyed):
            pygame.draw.line(surface, COLOR_GOLD, (cx + 12, cy - 12), (cx + 24, cy + 4), 3)
        if not (legs_p and legs_p.destroyed):
            pygame.draw.line(surface, COLOR_LIGHT_GRAY, (cx - 6, cy + 12), (cx - 8, cy + 38), 3)
            pygame.draw.line(surface, COLOR_LIGHT_GRAY, (cx + 6, cy + 12), (cx + 8, cy + 38), 3)
        else:
            TextRenderer.draw_text(surface, "X", cx, cy + 28, size=16, color=COLOR_RED, align="center")

    # Body part cards
    card_x = parts_rect.left + 72
    card_w = parts_rect.width - 80
    is_heavy = submenu == "target" and action_index == 1
    for idx, part in enumerate(combat.enemy.parts):
        cy = parts_rect.top + 8 + idx * 30
        selected = submenu == "target" and idx == target_index
        border_col = COLOR_GOLD if selected else (COLOR_RED if part.destroyed else (72, 54, 96))
        bg_col = (38, 24, 52) if selected else (28, 20, 40)
        card = pygame.Rect(card_x, cy, card_w, 26)
        TextRenderer.draw_panel(surface, card, bg_color=bg_col, border_color=border_col, border_width=1)

        if part.destroyed:
            status_str = part.destroyed_label
            status_col = COLOR_RED
        elif part.hp < part.max_hp:
            status_str = f"Ferido {part.hp}/{part.max_hp}"
            status_col = COLOR_ORANGE
        else:
            status_str = f"Íntegro {part.hp}/{part.max_hp}"
            status_col = COLOR_GREEN

        hit_pct = int(combat.get_target_hit_chance(part.id, heavy=is_heavy) * 100)
        prefix = "▶ " if selected else ""
        TextRenderer.draw_text(
            surface,
            f"{prefix}{part.name}",
            card.left + 6,
            card.top + 5,
            size=13,
            color=COLOR_MID_GRAY if part.destroyed else COLOR_WHITE,
        )
        TextRenderer.draw_text(
            surface,
            f"{status_str}  ({hit_pct}%)",
            card.right - 6,
            card.top + 5,
            size=12,
            color=status_col,
            align="topright",
        )

    # Bottom combat log box
    log_rect = pygame.Rect(arena.left + 10, menu_rect.bottom + 8, arena.width - 20, 60)
    TextRenderer.draw_panel(surface, log_rect, bg_color=(14, 10, 22), border_color=(72, 54, 96), border_width=1)
    recent_logs = combat.combat_log[-3:]
    for idx, line in enumerate(recent_logs):
        col = COLOR_GOLD if "AVISO:" in line else (COLOR_WHITE if idx == len(recent_logs) - 1 else COLOR_LIGHT_GRAY)
        TextRenderer.draw_text(
            surface,
            line[:86],
            log_rect.left + 8,
            log_rect.top + 6 + idx * 17,
            size=13,
            color=col,
        )


def draw_coin_flip_overlay(
    surface: pygame.Surface,
    title: str,
    description: str,
    selected_side: str,
    use_lucky_coin: bool,
    lucky_coins_owned: int,
    result: CoinFlipResult | None,
    elapsed: float,
) -> None:
    """Draws the interactive Cara ou Coroa overlay with Lucky Coin toggle."""
    dim = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    dim.fill((6, 4, 12, 200))
    surface.blit(dim, (0, 0))

    panel = pygame.Rect(84, 62, INTERNAL_WIDTH - 168, INTERNAL_HEIGHT - 124)
    TextRenderer.draw_panel(surface, panel, bg_color=(20, 14, 30), border_color=COLOR_GOLD, border_width=2)

    TextRenderer.draw_text(
        surface,
        title,
        panel.centerx,
        panel.top + 12,
        size=18,
        color=COLOR_GOLD,
        align="midtop",
    )

    y = panel.top + 38
    for line in _wrap_text(description, 58)[:2]:
        TextRenderer.draw_text(surface, line, panel.centerx, y, size=14, color=COLOR_WHITE, align="midtop")
        y += 17

    # Side selection buttons
    heads_rect = pygame.Rect(panel.centerx - 125, panel.top + 86, 110, 34)
    tails_rect = pygame.Rect(panel.centerx + 15, panel.top + 86, 110, 34)

    for side, rect in ((COIN_HEADS, heads_rect), (COIN_TAILS, tails_rect)):
        is_sel = selected_side == side
        TextRenderer.draw_panel(
            surface,
            rect,
            bg_color=(58, 36, 86) if is_sel else (26, 20, 38),
            border_color=COLOR_GOLD if is_sel else COLOR_MID_GRAY,
            border_width=2 if is_sel else 1,
        )
        TextRenderer.draw_text(
            surface,
            side,
            rect.centerx,
            rect.centery,
            size=16,
            color=COLOR_GOLD if is_sel else COLOR_LIGHT_GRAY,
            align="center",
        )

    # Lucky coin toggle row
    if lucky_coins_owned > 0 and result is None:
        toggle_txt = (
            f"[L] Moeda da Sorte (x{lucky_coins_owned}): ATIVADA (2 moedas!)"
            if use_lucky_coin
            else f"[L] Moeda da Sorte (x{lucky_coins_owned}): Desativada (1 moeda)"
        )
        TextRenderer.draw_text(
            surface,
            toggle_txt,
            panel.centerx,
            panel.top + 132,
            size=14,
            color=COLOR_CYAN if use_lucky_coin else COLOR_LIGHT_GRAY,
            align="midtop",
        )
    elif result is None:
        TextRenderer.draw_text(
            surface,
            "Sem Moedas da Sorte disponíveis (1 lançamento).",
            panel.centerx,
            panel.top + 132,
            size=13,
            color=COLOR_MID_GRAY,
            align="midtop",
        )

    # Coin result or prompt
    if result is not None:
        coin_y = panel.top + 162
        spacing = 64
        start_x = panel.centerx - (spacing // 2 if len(result.rolls) == 2 else 0)
        for i, roll in enumerate(result.rolls):
            cx = start_x + i * spacing
            col = COLOR_GOLD if roll == result.choice else COLOR_RED
            pygame.draw.circle(surface, col, (cx, coin_y), 20)
            pygame.draw.circle(surface, COLOR_WHITE, (cx, coin_y), 20, 2)
            TextRenderer.draw_text(surface, roll, cx, coin_y, size=13, color=COLOR_BLACK, align="center", shadow=False)

        outcome_col = COLOR_GREEN if result.won else COLOR_RED
        TextRenderer.draw_text(
            surface,
            result.message[:64],
            panel.centerx,
            panel.bottom - 38,
            size=14,
            color=outcome_col,
            align="midtop",
        )
        TextRenderer.draw_text(
            surface,
            "[E / Enter] Continuar",
            panel.centerx,
            panel.bottom - 18,
            size=13,
            color=COLOR_GOLD,
            align="midtop",
        )
    else:
        spin_w = max(4, int(abs(math.cos(elapsed * 5.0)) * 18))
        pygame.draw.ellipse(surface, COLOR_GOLD, (panel.centerx - spin_w, panel.top + 158, spin_w * 2, 24))
        TextRenderer.draw_text(
            surface,
            "[◄ / ►] Escolher Lado  •  [E / Enter] Lançar Moeda",
            panel.centerx,
            panel.bottom - 18,
            size=13,
            color=COLOR_GOLD,
            align="midtop",
        )


def draw_dialogue_overlay(
    surface: pygame.Surface,
    node: DialogueNode,
    choices_with_avail: list[tuple[object, bool]],
    selected_index: int,
    last_response: str,
    portrait_key: str | None,
    media: Stage07MediaStore,
) -> None:
    """Draws the branching dialogue box for non-violent encounters."""
    dim = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    dim.fill((6, 4, 12, 165))
    surface.blit(dim, (0, 0))

    panel = pygame.Rect(42, 76, INTERNAL_WIDTH - 84, INTERNAL_HEIGHT - 134)
    TextRenderer.draw_panel(surface, panel, bg_color=(18, 14, 30), border_color=COLOR_PURPLE, border_width=2)

    text_x = panel.left + 16
    if portrait_key:
        portrait = media.get_portrait(portrait_key)
        if portrait is not None:
            surface.blit(pygame.transform.scale(portrait, (54, 54)), (panel.left + 12, panel.top + 12))
            text_x = panel.left + 76

    TextRenderer.draw_text(surface, node.speaker, text_x, panel.top + 10, size=17, color=COLOR_GOLD)

    y = panel.top + 32
    for line in _wrap_text(node.text, 64)[:3]:
        TextRenderer.draw_text(surface, line, text_x, y, size=14, color=COLOR_WHITE)
        y += 17

    if last_response:
        TextRenderer.draw_text(
            surface,
            last_response[:74],
            panel.left + 16,
            panel.top + 92,
            size=13,
            color=COLOR_ORANGE,
        )

    cy = panel.top + 114
    for idx, (choice, available) in enumerate(choices_with_avail):
        selected = idx == selected_index
        prefix = "▶ " if selected else "  "
        suffix = "" if available else " [Item necessário]"
        if not available:
            col = COLOR_MID_GRAY
        elif selected:
            col = COLOR_GOLD
        else:
            col = COLOR_WHITE
        TextRenderer.draw_text(
            surface,
            f"{prefix}{choice.label}{suffix}"[:76],
            panel.left + 14,
            cy + idx * 22,
            size=14,
            color=col,
        )

    TextRenderer.draw_text(
        surface,
        "[▲ / ▼] Escolher  •  [E / Enter] Responder",
        panel.centerx,
        panel.bottom - 16,
        size=12,
        color=COLOR_LIGHT_GRAY,
        align="midtop",
    )


def draw_victory_overlay(
    surface: pygame.Surface,
    player: PlayerSurvivalState,
    enemies_defeated: int,
) -> None:
    """Draws the 7th Cosmic Seal victory celebration screen."""
    dim = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    dim.fill((8, 6, 18, 215))
    surface.blit(dim, (0, 0))

    panel = pygame.Rect(92, 68, INTERNAL_WIDTH - 184, INTERNAL_HEIGHT - 136)
    TextRenderer.draw_panel(surface, panel, bg_color=(20, 16, 36), border_color=COLOR_GOLD, border_width=2)

    TextRenderer.draw_text(
        surface,
        "7º SELO CÓSMICO REIVINDICADO!",
        panel.centerx,
        panel.top + 18,
        size=22,
        color=COLOR_GOLD,
        align="midtop",
    )
    TextRenderer.draw_text(
        surface,
        "A Espada de Selamento dominou a Caverna do Vazio.",
        panel.centerx,
        panel.top + 48,
        size=15,
        color=COLOR_CYAN,
        align="midtop",
    )

    if enemies_defeated == 0:
        badge = "Caminho da Astúcia: Concluído sem vencer nenhum combate!"
        badge_col = COLOR_GREEN
    else:
        badge = f"Combates vencidos: {enemies_defeated}  •  XP Ganho: 0 (Zero XP)"
        badge_col = COLOR_LIGHT_GRAY

    TextRenderer.draw_text(surface, badge, panel.centerx, panel.top + 82, size=14, color=badge_col, align="midtop")
    TextRenderer.draw_text(
        surface,
        f"HP: {int(player.hp)}/{int(player.effective_max_hp)}   •   Fome: {int(player.hunger)}%   •   Mente: {int(player.mind)}%",
        panel.centerx,
        panel.top + 112,
        size=14,
        color=COLOR_WHITE,
        align="midtop",
    )

    TextRenderer.draw_text(
        surface,
        "[E / Enter / ESC] Voltar ao Santuário   •   [R] Jogar Novamente",
        panel.centerx,
        panel.bottom - 26,
        size=14,
        color=COLOR_GOLD,
        align="midtop",
    )


def draw_game_over_overlay(
    surface: pygame.Surface,
    reason: str,
) -> None:
    """Draws the defeat / fatal collapse screen."""
    dim = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    dim.fill((20, 4, 8, 220))
    surface.blit(dim, (0, 0))

    panel = pygame.Rect(104, 86, INTERNAL_WIDTH - 208, INTERNAL_HEIGHT - 172)
    TextRenderer.draw_panel(surface, panel, bg_color=(28, 10, 16), border_color=COLOR_RED, border_width=2)

    TextRenderer.draw_text(
        surface,
        "VOCÊ TOMBOU NA CAVERNA DO VAZIO",
        panel.centerx,
        panel.top + 22,
        size=20,
        color=COLOR_RED,
        align="midtop",
    )
    TextRenderer.draw_text(
        surface,
        reason[:64],
        panel.centerx,
        panel.top + 62,
        size=14,
        color=COLOR_LIGHT_GRAY,
        align="midtop",
    )
    TextRenderer.draw_text(
        surface,
        "[R] Reiniciar Fase   •   [ESC] Voltar ao Santuário",
        panel.centerx,
        panel.bottom - 28,
        size=15,
        color=COLOR_GOLD,
        align="midtop",
    )
