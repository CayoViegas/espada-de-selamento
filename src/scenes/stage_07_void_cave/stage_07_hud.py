"""Battle bottom-bar HUD, Exploration HUD, and Backpack UI for Stage 07 (640x360)."""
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
    ECCENTRIC_STATUS_NAME,
    ItemData,
    PlayerState,
    Stage07Catalog,
)
from src.shared.render import gfx
from src.shared.ui.text_renderer import TextRenderer
from src.systems.stage_07_void_cave.stage_07_combat import CombatSession
from src.systems.stage_07_void_cave.stage_07_exploration import PendingItemOffer
from src.systems.stage_07_void_cave.stage_07_survival import (
    get_effective_courage,
    has_eccentric_status,
)

# Fear & Hunger-inspired battle layout: upper 70% free for art, bottom 30% for HUD
BATTLE_HUD_TOP_Y: int = 252

HUD_BG = (14, 11, 22)
HUD_PANEL_BG = (20, 16, 30)
HUD_BORDER = (96, 64, 128)
BAR_BG = (28, 22, 38)

_CATEGORY_LABELS: dict[str, str] = {
    "heal": "Cura",
    "status_cure": "Alívio",
    "burst_damage": "Explosivo",
    "courage_relic": "Relíquia Passiva",
}


def get_battle_layout(
    width: int = INTERNAL_WIDTH,
    height: int = INTERNAL_HEIGHT,
) -> dict[str, pygame.Rect]:
    """Returns canonical battle rects keeping the upper ~70% viewport HUD-free except enemy head odometer."""
    hud_top_y = int(round(height * 0.70))
    hud_h = height - hud_top_y

    enemy_w = min(180, int(width * 0.30))
    enemy_h = min(136, int(hud_top_y * 0.54))
    enemy_art = pygame.Rect((width - enemy_w) // 2, 26, enemy_w, enemy_h)

    odo_w = 74
    odo_h = 20
    enemy_odometer_rect = pygame.Rect(
        enemy_art.centerx - odo_w // 2,
        max(4, enemy_art.top - odo_h),
        odo_w,
        odo_h,
    )

    player_w = min(84, int(width * 0.14))
    player_h = min(76, int(hud_top_y * 0.31))
    player_back = pygame.Rect(
        (width - player_w) // 2,
        hud_top_y - player_h - 2,
        player_w,
        player_h,
    )

    cmd_w = min(174, int(width * 0.28))
    command_panel = pygame.Rect(6, hud_top_y + 4, cmd_w, hud_h - 8)
    status_x = command_panel.right + 6
    status_panel = pygame.Rect(
        status_x, hud_top_y + 4, width - status_x - 6, hud_h - 8
    )

    return {
        "viewport": pygame.Rect(0, 0, width, hud_top_y),
        "enemy_art": enemy_art,
        "enemy_odometer_rect": enemy_odometer_rect,
        "player_back": player_back,
        "hud_bar": pygame.Rect(0, hud_top_y, width, hud_h),
        "command_panel": command_panel,
        "status_panel": status_panel,
    }


def draw_odometer(
    surface: pygame.Surface,
    rect: pygame.Rect,
    displayed_value: float,
    digits: int = 3,
    label: str = "HP",
    bg_color: tuple[int, int, int] = (14, 12, 24),
    drum_color: tuple[int, int, int] = (8, 8, 14),
    border_color: tuple[int, int, int] = HUD_BORDER,
    digit_color: tuple[int, int, int] = COLOR_WHITE,
    label_color: tuple[int, int, int] = COLOR_LIGHT_GRAY,
    font_size: int = 15,
) -> pygame.Rect:
    """Renders an EarthBound-style mechanical rolling digit odometer with smooth drum scroll."""
    gfx.rect(surface, bg_color, rect, border_radius=2)
    gfx.rect(surface, border_color, rect, 1, border_radius=2)

    inner_x = rect.left + 3
    if label:
        label_w = 20
        TextRenderer.draw_text(
            surface,
            label,
            inner_x + label_w // 2,
            rect.centery,
            size=max(11, font_size - 3),
            color=label_color,
            align="center",
        )
        inner_x += label_w + 2

    max_val = float(10**digits - 1)
    val = max(0.0, min(max_val, float(displayed_value)))
    floor_v = int(math.floor(val))

    gap = 2
    avail_w = max(digits * 8, rect.right - 3 - inner_x)
    drum_w = max(8, (avail_w - gap * (digits - 1)) // digits)
    drum_h = max(10, rect.height - 4)
    drum_y = rect.top + 2

    old_clip = surface.get_clip()
    for idx in range(digits):
        power = 10 ** (digits - 1 - idx)
        d_low = (floor_v // power) % 10
        d_high = (d_low + 1) % 10
        if power == 1:
            roll_frac = val - floor_v
        else:
            rem = val % power
            threshold = float(power - 1)
            roll_frac = (rem - threshold) if rem > threshold else 0.0

        slot = pygame.Rect(inner_x + idx * (drum_w + gap), drum_y, drum_w, drum_h)
        gfx.rect(surface, drum_color, slot, border_radius=1)
        gfx.line(
            surface,
            (38, 34, 54),
            (slot.left + 1, slot.top + 1),
            (slot.right - 2, slot.top + 1),
            1,
        )

        clipped = slot.clip(old_clip) if old_clip.width > 0 and old_clip.height > 0 else slot
        surface.set_clip(clipped)
        low_y = slot.centery + int(round(roll_frac * drum_h))
        TextRenderer.draw_text(
            surface,
            str(d_low),
            slot.centerx,
            low_y,
            size=font_size,
            color=digit_color,
            align="center",
            shadow=False,
        )
        if roll_frac > 0.01:
            high_y = slot.centery - int(round((1.0 - roll_frac) * drum_h))
            TextRenderer.draw_text(
                surface,
                str(d_high),
                slot.centerx,
                high_y,
                size=font_size,
                color=digit_color,
                align="center",
                shadow=False,
            )
        surface.set_clip(old_clip)
        gfx.rect(surface, (52, 42, 74), slot, 1, border_radius=1)

    return rect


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


def draw_battle_hud(
    surface: pygame.Surface,
    combat: CombatSession,
    submenu: str,
    action_index: int,
    item_index: int,
    items_catalog: dict[str, ItemData],
    elapsed: float,
) -> None:
    """Draws the unified bottom battle UI bar (strictly y >= BATTLE_HUD_TOP_Y)."""
    w, h = surface.get_size()
    layout = get_battle_layout(w, h)
    hud_bar = layout["hud_bar"]
    cmd_panel = layout["command_panel"]
    status_panel = layout["status_panel"]

    # Full-width dark bottom UI bar
    gfx.rect(surface, HUD_BG, hud_bar)
    gfx.line(
        surface, HUD_BORDER, (hud_bar.left, hud_bar.top), (hud_bar.right, hud_bar.top), 2
    )

    # --- Left Panel: Vertical Command Menu ---
    can_act = combat.can_player_act
    cmd_border = COLOR_GOLD if (submenu == "action" and can_act) else HUD_BORDER
    TextRenderer.draw_panel(
        surface, cmd_panel, bg_color=HUD_PANEL_BG, border_color=cmd_border, border_width=1
    )
    commands = combat.get_command_labels()
    for idx, label in enumerate(commands):
        selected = idx == action_index
        prefix = "▶ " if selected else "  "
        if not can_act:
            col = COLOR_LIGHT_GRAY if selected else COLOR_MID_GRAY
        elif selected and submenu == "action":
            col = COLOR_GOLD
        elif selected and submenu == "item":
            col = COLOR_CYAN
        else:
            col = COLOR_WHITE if submenu == "action" else COLOR_MID_GRAY
        TextRenderer.draw_text(
            surface,
            f"{prefix}{label}",
            cmd_panel.left + 8,
            cmd_panel.top + 6 + idx * 18,
            size=14,
            color=col,
        )

    # --- Right Panel: Protagonist Status, Rolling HP Odometer & Message/Backpack ---
    player = combat.player
    rolling_down = combat.is_player_hp_rolling
    mortal_danger = combat.is_player_in_mortal_danger
    rolling_up = player.displayed_hp < float(player.target_hp) - 0.05
    pulse_fast = int(elapsed * 10.0) % 2 == 0

    if mortal_danger:
        status_border = COLOR_RED if pulse_fast else COLOR_GOLD
        panel_bg = (42, 12, 18) if pulse_fast else (28, 12, 20)
    elif rolling_down:
        status_border = COLOR_ORANGE if pulse_fast else COLOR_GOLD
        panel_bg = (34, 20, 16) if pulse_fast else HUD_PANEL_BG
    elif submenu == "item":
        status_border = COLOR_CYAN
        panel_bg = HUD_PANEL_BG
    else:
        status_border = HUD_BORDER
        panel_bg = HUD_PANEL_BG

    TextRenderer.draw_panel(
        surface,
        status_panel,
        bg_color=panel_bg,
        border_color=status_border,
        border_width=2 if (mortal_danger or rolling_down) else 1,
    )

    eff_courage = get_effective_courage(player, items_catalog)

    # Header row: Protagonist name + Courage + eccentric status + Turn/Phase badge
    TextRenderer.draw_text(
        surface,
        player.name,
        status_panel.left + 8,
        status_panel.top + 4,
        size=14,
        color=COLOR_GOLD,
    )
    TextRenderer.draw_text(
        surface,
        f"Coragem: {eff_courage}",
        status_panel.left + 162,
        status_panel.top + 5,
        size=13,
        color=COLOR_CYAN,
    )
    if has_eccentric_status(player):
        pulse_col = (230, 120, 255) if int(elapsed * 6) % 2 == 0 else COLOR_PURPLE
        TextRenderer.draw_text(
            surface,
            "[VERTIGEM]",
            status_panel.left + 244,
            status_panel.top + 5,
            size=12,
            color=pulse_col,
        )

    if combat.phase == "player_turn":
        phase_text, phase_col = "SUA VEZ", COLOR_GREEN
    elif combat.phase == "enemy_feedback":
        phase_text, phase_col = "ATAQUE INIMIGO!", COLOR_RED
    elif combat.phase == "player_feedback":
        phase_text, phase_col = "AÇÃO...", COLOR_CYAN
    else:
        phase_text, phase_col = "INICIANDO...", COLOR_GOLD

    TextRenderer.draw_text(
        surface,
        phase_text,
        status_panel.right - 8,
        status_panel.top + 5,
        size=12,
        color=phase_col,
        align="topright",
    )

    # Mechanical Rolling HP Odometer + proportional HP bar + danger alert
    displayed_int = max(0, int(math.ceil(player.displayed_hp)))
    if mortal_danger:
        odo_bg = (96, 16, 24) if pulse_fast else (56, 12, 20)
        odo_drum = (42, 8, 14) if pulse_fast else (22, 8, 14)
        odo_border = COLOR_RED if pulse_fast else COLOR_GOLD
        odo_digit_col = COLOR_GOLD if pulse_fast else COLOR_WHITE
        bar_col = COLOR_RED
    elif rolling_down:
        odo_bg = (74, 38, 14) if pulse_fast else (44, 24, 16)
        odo_drum = (28, 16, 10)
        odo_border = COLOR_ORANGE if pulse_fast else COLOR_GOLD
        odo_digit_col = COLOR_GOLD
        bar_col = COLOR_ORANGE
    elif rolling_up:
        odo_bg = (16, 56, 40)
        odo_drum = (10, 32, 24)
        odo_border = COLOR_GREEN
        odo_digit_col = COLOR_GREEN
        bar_col = COLOR_GREEN
    else:
        odo_bg = (16, 14, 28)
        odo_drum = (8, 8, 16)
        odo_border = HUD_BORDER
        odo_digit_col = COLOR_WHITE if displayed_int > player.max_hp * 0.25 else COLOR_RED
        bar_col = COLOR_GREEN if displayed_int > player.max_hp * 0.35 else COLOR_ORANGE

    odo_rect = pygame.Rect(status_panel.left + 8, status_panel.top + 21, 86, 20)
    draw_odometer(
        surface,
        odo_rect,
        player.displayed_hp,
        digits=3,
        label="HP",
        bg_color=odo_bg,
        drum_color=odo_drum,
        border_color=odo_border,
        digit_color=odo_digit_col,
        label_color=odo_digit_col if (mortal_danger or rolling_down) else COLOR_LIGHT_GRAY,
        font_size=15,
    )
    TextRenderer.draw_text(
        surface,
        f"/{player.max_hp:03d}",
        odo_rect.right + 3,
        status_panel.top + 25,
        size=12,
        color=COLOR_LIGHT_GRAY,
    )

    alert_reserve = 0
    if mortal_danger:
        alert_text = "PERIGO! CURE-SE!"
        alert_col = COLOR_RED if pulse_fast else COLOR_GOLD
        TextRenderer.draw_text(
            surface,
            alert_text,
            status_panel.right - 8,
            status_panel.top + 25,
            size=12,
            color=alert_col,
            align="topright",
        )
        alert_reserve = 114
    elif rolling_down:
        alert_text = "ROLANDO!"
        alert_col = COLOR_ORANGE if pulse_fast else COLOR_GOLD
        TextRenderer.draw_text(
            surface,
            alert_text,
            status_panel.right - 8,
            status_panel.top + 25,
            size=12,
            color=alert_col,
            align="topright",
        )
        alert_reserve = 68

    bar_left = odo_rect.right + 36
    bar_width = max(40, status_panel.right - bar_left - 10 - alert_reserve)
    bar_rect = pygame.Rect(bar_left, status_panel.top + 25, bar_width, 12)
    gfx.rect(surface, BAR_BG, bar_rect)
    disp_ratio = max(0.0, min(1.0, player.displayed_hp / max(1, player.max_hp)))
    fill_w = int(bar_rect.width * disp_ratio)
    if fill_w > 0:
        gfx.rect(surface, bar_col, (bar_rect.left, bar_rect.top, fill_w, bar_rect.height))
    if rolling_down:
        target_ratio = max(0.0, min(1.0, player.target_hp / max(1, player.max_hp)))
        marker_x = bar_rect.left + int(bar_rect.width * target_ratio)
        gfx.line(
            surface, COLOR_GOLD, (marker_x, bar_rect.top), (marker_x, bar_rect.bottom), 2
        )
    gfx.rect(surface, odo_border, bar_rect, 1)

    # Divider line inside right panel
    sep_y = status_panel.top + 44
    gfx.line(
        surface,
        (64, 44, 88),
        (status_panel.left + 6, sep_y),
        (status_panel.right - 6, sep_y),
        1,
    )

    if submenu == "item":
        _draw_combat_backpack_area(
            surface, status_panel, sep_y + 2, player, item_index, items_catalog
        )
    else:
        _draw_combat_message_area(surface, status_panel, sep_y + 3, combat)


def _draw_combat_backpack_area(
    surface: pygame.Surface,
    status_panel: pygame.Rect,
    top_y: int,
    player: PlayerState,
    item_index: int,
    items_catalog: dict[str, ItemData],
) -> None:
    if not player.backpack:
        TextRenderer.draw_text(
            surface,
            "Mochila vazia. ([Z] Voltar)",
            status_panel.left + 8,
            top_y + 6,
            size=13,
            color=COLOR_MID_GRAY,
        )
        return

    col_w = (status_panel.width - 16) // 2
    selected_item: ItemData | None = None
    for idx, item_id in enumerate(player.backpack[:6]):
        item = items_catalog.get(item_id)
        if item is None:
            continue
        is_sel = idx == item_index
        if is_sel:
            selected_item = item
        col = idx // 3
        row = idx % 3
        ix = status_panel.left + 8 + col * col_w
        iy = top_y + row * 11
        prefix = "▶" if is_sel else " "
        txt_col = COLOR_GOLD if is_sel else (COLOR_CYAN if item.is_passive else COLOR_WHITE)
        TextRenderer.draw_text(
            surface,
            f"{prefix}{item.name[:24]}",
            ix,
            iy,
            size=12,
            color=txt_col,
        )

    if selected_item is not None:
        for i, line in enumerate(_wrap_text(selected_item.description, 84)[:2]):
            TextRenderer.draw_text(
                surface,
                line,
                status_panel.left + 8,
                status_panel.bottom - 20 + i * 10,
                size=11,
                color=COLOR_LIGHT_GRAY,
            )


def _draw_combat_message_area(
    surface: pygame.Surface,
    status_panel: pygame.Rect,
    top_y: int,
    combat: CombatSession,
) -> None:
    enemy = combat.enemy
    if enemy.is_boss and enemy.prece_stages_required > 0:
        enemy_line = (
            f"{enemy.name}  •  Barreira do Vazio "
            f"({enemy.prece_stages_completed}/{enemy.prece_stages_required})"
        )
        enemy_col = COLOR_GOLD
    else:
        enemy_line = f"{enemy.name}  •  HP {enemy.hp}/{enemy.max_hp}"
        enemy_col = COLOR_LIGHT_GRAY

    TextRenderer.draw_text(
        surface,
        enemy_line,
        status_panel.left + 8,
        top_y,
        size=12,
        color=enemy_col,
    )

    msg = combat.latest_message
    msg_col = COLOR_WHITE
    if "SMAAAASH!!" in msg:
        msg_col = COLOR_GOLD
    elif "CORAGEM!" in msg:
        msg_col = COLOR_CYAN
    elif "Prece" in msg:
        msg_col = (245, 225, 165)

    lines = _wrap_text(msg, 68)[:3]
    # Long narrative lines drop one size so a third line fits in the panel.
    size, first_y, pitch = (13, 15, 15) if len(lines) <= 2 else (12, 13, 12)
    for idx, line in enumerate(lines):
        TextRenderer.draw_text(
            surface,
            line,
            status_panel.left + 8,
            top_y + first_y + idx * pitch,
            size=size,
            color=msg_col,
        )


def draw_exploration_hud(
    surface: pygame.Surface,
    player: PlayerState,
    items_catalog: dict[str, ItemData],
    room_name: str,
    status_message: str,
    nearby_prompt: str | None = None,
    auto_win_banner: str = "",
    auto_win_timer: float = 0.0,
) -> None:
    """Draws the compact top/bottom exploration HUD bars and optional Auto-Win banner."""
    # Top bar (y=0..44)
    gfx.rect(surface, HUD_BG, (0, 0, INTERNAL_WIDTH, 44))
    gfx.line(surface, HUD_BORDER, (0, 43), (INTERNAL_WIDTH, 43), 1)

    TextRenderer.draw_text(surface, room_name, 8, 4, size=15, color=COLOR_GOLD)

    hp_disp = max(0, int(math.ceil(player.displayed_hp)))
    hp_col = COLOR_GREEN if hp_disp > player.max_hp * 0.35 else COLOR_RED
    eff_courage = get_effective_courage(player, items_catalog)

    TextRenderer.draw_text(
        surface,
        f"HP: {hp_disp}/{player.max_hp}",
        8,
        24,
        size=13,
        color=hp_col,
    )
    TextRenderer.draw_text(
        surface,
        f"Coragem: {eff_courage}",
        118,
        24,
        size=13,
        color=COLOR_CYAN,
    )
    TextRenderer.draw_text(
        surface,
        f"Mochila: {len(player.backpack)}/{player.backpack_capacity}",
        232,
        24,
        size=13,
        color=COLOR_WHITE if not player.is_backpack_full() else COLOR_ORANGE,
    )

    if has_eccentric_status(player):
        TextRenderer.draw_text(
            surface,
            f"VERTIGEM: CONTROLES INVERTIDOS",
            INTERNAL_WIDTH - 8,
            6,
            size=13,
            color=(235, 130, 255),
            align="topright",
        )
        TextRenderer.draw_text(
            surface,
            ECCENTRIC_STATUS_NAME,
            INTERNAL_WIDTH - 8,
            24,
            size=12,
            color=COLOR_PURPLE,
            align="topright",
        )

    # Bottom bar (y=316..360)
    gfx.rect(surface, HUD_BG, (0, INTERNAL_HEIGHT - 44, INTERNAL_WIDTH, 44))
    gfx.line(
        surface, HUD_BORDER, (0, INTERNAL_HEIGHT - 44), (INTERNAL_WIDTH, INTERNAL_HEIGHT - 44), 1
    )

    if nearby_prompt:
        TextRenderer.draw_text(
            surface, nearby_prompt, 8, INTERNAL_HEIGHT - 40, size=14, color=COLOR_GOLD
        )
    elif status_message:
        lines = _wrap_text(status_message, 95)[:2]
        size = 13 if len(lines) == 1 else 12
        for i, line in enumerate(lines):
            TextRenderer.draw_text(
                surface, line, 8, INTERNAL_HEIGHT - 40 + i * 11, size=size, color=COLOR_WHITE
            )

    TextRenderer.draw_text(
        surface,
        "[WASD/Setas] Mover  [Espaço/J] Golpe  [E] Interagir  [I] Mochila  [R] Reset  [ESC] Lobby",
        8,
        INTERNAL_HEIGHT - 14,
        size=12,
        color=COLOR_LIGHT_GRAY,
    )

    # Quick Auto-Win banner
    if auto_win_timer > 0.0 and auto_win_banner:
        banner = pygame.Rect(76, 52, INTERNAL_WIDTH - 152, 28)
        TextRenderer.draw_panel(
            surface, banner, bg_color=(24, 52, 42), border_color=COLOR_GOLD, border_width=2
        )
        TextRenderer.draw_text(
            surface,
            f"★ {auto_win_banner}"[:72],
            banner.centerx,
            banner.centery,
            size=13,
            color=COLOR_GOLD,
            align="center",
        )


def draw_backpack_overlay(
    surface: pygame.Surface,
    player: PlayerState,
    catalog: Stage07Catalog,
    selected_index: int,
    pending_offer: PendingItemOffer | None = None,
    status_message: str = "",
) -> None:
    """Draws the 6-slot Backpack overlay with item descriptions and full-bag swap UI."""
    dim = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    dim.fill((6, 4, 12, 190))
    surface.blit(dim, (0, 0))

    panel = pygame.Rect(42, 48, INTERNAL_WIDTH - 84, INTERNAL_HEIGHT - 96)
    border_col = COLOR_ORANGE if pending_offer is not None else COLOR_GOLD
    TextRenderer.draw_panel(surface, panel, bg_color=(18, 14, 28), border_color=border_col)

    eff_courage = get_effective_courage(player, catalog.items)
    if pending_offer is not None:
        offer_item = catalog.items.get(pending_offer.item_id)
        offer_name = offer_item.name if offer_item is not None else pending_offer.item_id
        title = f"MOCHILA CHEIA — TROCAR POR: {offer_name}"
        TextRenderer.draw_text(
            surface, title, panel.centerx, panel.top + 8, size=15, color=COLOR_ORANGE, align="midtop"
        )
        if offer_item is not None:
            lines = _wrap_text(f"Novo item: {offer_item.description}", 84)[:2]
            for i, line in enumerate(lines):
                TextRenderer.draw_text(
                    surface,
                    line,
                    panel.centerx,
                    panel.top + 26 + i * 11,
                    size=12,
                    color=COLOR_CYAN,
                    align="midtop",
                )
    else:
        TextRenderer.draw_text(
            surface,
            f"MOCHILA ({len(player.backpack)}/{player.backpack_capacity})  •  Coragem Efetiva: {eff_courage}",
            panel.centerx,
            panel.top + 10,
            size=16,
            color=COLOR_GOLD,
            align="midtop",
        )

    list_top = panel.top + 48
    selected_item: ItemData | None = None

    if not player.backpack and pending_offer is None:
        TextRenderer.draw_text(
            surface,
            "Sua mochila está vazia.",
            panel.left + 16,
            list_top + 8,
            size=14,
            color=COLOR_MID_GRAY,
        )
    else:
        for idx, item_id in enumerate(player.backpack):
            item = catalog.items.get(item_id)
            if item is None:
                continue
            is_sel = idx == selected_index
            if is_sel:
                selected_item = item
            prefix = "▶ " if is_sel else "  "
            cat_tag = _CATEGORY_LABELS.get(item.category, item.category)
            row_col = COLOR_GOLD if is_sel else (COLOR_CYAN if item.is_passive else COLOR_WHITE)
            TextRenderer.draw_text(
                surface,
                f"{prefix}{idx + 1}. {item.name}",
                panel.left + 14,
                list_top + idx * 20,
                size=14,
                color=row_col,
            )
            TextRenderer.draw_text(
                surface,
                f"[{cat_tag}]",
                panel.right - 14,
                list_top + idx * 20,
                size=12,
                color=COLOR_LIGHT_GRAY,
                align="topright",
            )

    # Explicit Decline option when full-bag swap is active
    if pending_offer is not None:
        decline_idx = len(player.backpack)
        is_sel = selected_index == decline_idx
        prefix = "▶ " if is_sel else "  "
        TextRenderer.draw_text(
            surface,
            f"{prefix}Recusar item (manter mochila atual)",
            panel.left + 14,
            list_top + decline_idx * 20 + 2,
            size=14,
            color=COLOR_RED if is_sel else COLOR_LIGHT_GRAY,
        )

    # Selected item description box
    desc_rect = pygame.Rect(panel.left + 12, panel.bottom - 72, panel.width - 24, 44)
    TextRenderer.draw_panel(
        surface, desc_rect, bg_color=(12, 10, 20), border_color=HUD_BORDER, border_width=1
    )
    if selected_item is not None:
        desc_lines = _wrap_text(selected_item.description, 68)[:2]
        for i, line in enumerate(desc_lines):
            TextRenderer.draw_text(
                surface,
                line,
                desc_rect.left + 8,
                desc_rect.top + 6 + i * 16,
                size=12,
                color=COLOR_WHITE,
            )
    elif pending_offer is not None:
        TextRenderer.draw_text(
            surface,
            "Recusa o novo item sem perder nada da sua mochila.",
            desc_rect.left + 8,
            desc_rect.top + 12,
            size=12,
            color=COLOR_LIGHT_GRAY,
        )
    elif status_message:
        for i, line in enumerate(_wrap_text(status_message, 68)[:2]):
            TextRenderer.draw_text(
                surface,
                line,
                desc_rect.left + 8,
                desc_rect.top + 8 + i * 16,
                size=12,
                color=COLOR_LIGHT_GRAY,
            )

    footer = (
        "[↑/↓] Escolher espaço  [E/Enter] Trocar/Confirmar  [Z/Bksp] Recusar"
        if pending_offer is not None
        else "[↑/↓] Selecionar  [E] Usar  [X] Descartar  [I/TAB/Z] Fechar"
    )
    TextRenderer.draw_text(
        surface,
        footer,
        panel.centerx,
        panel.bottom - 18,
        size=12,
        color=COLOR_GOLD,
        align="midtop",
    )
