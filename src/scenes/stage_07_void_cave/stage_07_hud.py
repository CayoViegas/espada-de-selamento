"""Compact Portuguese HUD and Inventory/Status overlay for Stage 07 (640x360)."""
import pygame

from src.core.constants import (
    COLOR_BLACK,
    COLOR_CYAN,
    COLOR_DARK_GRAY,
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
    PlayerSurvivalState,
    Stage07Catalog,
)
from src.shared.ui.text_renderer import TextRenderer
from src.systems.stage_07_void_cave.stage_07_survival import (
    CRITICAL_HUNGER_THRESHOLD,
    LOW_MIND_THRESHOLD,
    get_active_conditions,
)

HUD_BG = (14, 11, 22)
HUD_BORDER = (86, 52, 116)
BAR_BG = (28, 22, 38)


def _draw_meter(
    surface: pygame.Surface,
    x: int,
    y: int,
    width: int,
    height: int,
    value: float,
    max_value: float,
    fill_color: tuple[int, int, int],
    label: str,
    warn: bool = False,
) -> None:
    ratio = max(0.0, min(1.0, value / max_value if max_value > 0 else 0.0))
    pygame.draw.rect(surface, BAR_BG, (x, y, width, height))
    fill_w = int(width * ratio)
    if fill_w > 0:
        pygame.draw.rect(surface, fill_color, (x, y, fill_w, height))
    border_col = COLOR_RED if warn else HUD_BORDER
    pygame.draw.rect(surface, border_col, (x, y, width, height), 1)
    TextRenderer.draw_text(
        surface,
        label,
        x + 3,
        y + 1,
        size=13,
        color=COLOR_WHITE if not warn else COLOR_GOLD,
        shadow=True,
    )


def draw_stage_07_hud(
    surface: pygame.Surface,
    player: PlayerSurvivalState,
    room_name: str,
    status_message: str,
    nearby_prompt: str | None = None,
    mode: str = "EXPLORE",
) -> None:
    """Draws the top survival bar and bottom afflictions/controls strip."""
    # Top bar (y=0..44)
    top_rect = pygame.Rect(0, 0, INTERNAL_WIDTH, 44)
    pygame.draw.rect(surface, HUD_BG, top_rect)
    pygame.draw.line(surface, HUD_BORDER, (0, 43), (INTERNAL_WIDTH, 43), 1)

    # Room title & Zero-XP cue
    TextRenderer.draw_text(
        surface,
        room_name,
        8,
        4,
        size=16,
        color=COLOR_GOLD,
    )
    TextRenderer.draw_text(
        surface,
        "SEM XP",
        8,
        22,
        size=13,
        color=COLOR_LIGHT_GRAY,
    )

    # HP bar (shows effective_max_hp when hunger caps it)
    eff_max = player.effective_max_hp
    hp_warn = player.hp <= eff_max * 0.30
    hp_label = f"HP {int(player.hp)}/{int(eff_max)}"
    _draw_meter(
        surface,
        152,
        6,
        118,
        14,
        player.hp,
        player.max_hp,
        COLOR_RED if not hp_warn else (255, 90, 90),
        hp_label,
        warn=hp_warn,
    )

    # Fome (Escassez)
    hunger_warn = player.hunger <= CRITICAL_HUNGER_THRESHOLD
    _draw_meter(
        surface,
        152,
        24,
        118,
        14,
        player.hunger,
        100.0,
        COLOR_ORANGE if not hunger_warn else COLOR_RED,
        f"Fome {int(player.hunger)}%",
        warn=hunger_warn,
    )

    # Mente (Pressão Ambiental)
    mind_warn = player.mind <= LOW_MIND_THRESHOLD
    _draw_meter(
        surface,
        278,
        6,
        118,
        14,
        player.mind,
        100.0,
        COLOR_CYAN if not mind_warn else COLOR_PURPLE,
        f"Mente {int(player.mind)}%",
        warn=mind_warn,
    )

    # Tocha Rúnica status
    if player.torch_lit:
        torch_text = f"Tocha: {int(player.torch_timer)}s"
        torch_color = COLOR_GOLD
    else:
        torch_text = "Escuridão!"
        torch_color = (180, 120, 230)
    TextRenderer.draw_text(
        surface,
        torch_text,
        280,
        25,
        size=14,
        color=torch_color,
    )

    # Moedas da Sorte & key tactical counts
    coins = player.inventory.get("lucky_coin", 0)
    traps = player.inventory.get("bear_trap", 0)
    rations = player.inventory.get("ration", 0)
    torches = player.inventory.get("torch", 0)
    bandages = player.inventory.get("bandage", 0)
    herbs = player.inventory.get("purifying_herb", 0)

    TextRenderer.draw_text(
        surface,
        f"Moedas: {coins}",
        406,
        6,
        size=15,
        color=COLOR_GOLD if coins > 0 else COLOR_MID_GRAY,
    )
    TextRenderer.draw_text(
        surface,
        f"Arm:{traps}  Carne:{rations}  Tocha:{torches}",
        406,
        25,
        size=13,
        color=COLOR_LIGHT_GRAY,
    )
    TextRenderer.draw_text(
        surface,
        f"Atad:{bandages}  Erva:{herbs}",
        552,
        6,
        size=13,
        color=COLOR_GREEN if (bandages + herbs) > 0 else COLOR_MID_GRAY,
    )

    # Bottom bar (y=316..360)
    bottom_rect = pygame.Rect(0, INTERNAL_HEIGHT - 44, INTERNAL_WIDTH, 44)
    pygame.draw.rect(surface, HUD_BG, bottom_rect)
    pygame.draw.line(
        surface,
        HUD_BORDER,
        (0, INTERNAL_HEIGHT - 44),
        (INTERNAL_WIDTH, INTERNAL_HEIGHT - 44),
        1,
    )

    conditions = get_active_conditions(player)
    if conditions:
        badges = " | ".join(label for label, _ in conditions[:4])
        TextRenderer.draw_text(
            surface,
            f"Aflições: {badges}",
            8,
            INTERNAL_HEIGHT - 40,
            size=13,
            color=COLOR_RED,
        )
    elif nearby_prompt and mode == "EXPLORE":
        TextRenderer.draw_text(
            surface,
            nearby_prompt,
            8,
            INTERNAL_HEIGHT - 40,
            size=14,
            color=COLOR_GOLD,
        )
    elif status_message:
        TextRenderer.draw_text(
            surface,
            status_message[:88],
            8,
            INTERNAL_HEIGHT - 40,
            size=13,
            color=COLOR_WHITE,
        )

    # Second line of bottom bar: prompt (if afflictions took line 1) or quick keys
    if conditions and nearby_prompt and mode == "EXPLORE":
        second_line = nearby_prompt
        second_color = COLOR_GOLD
    elif mode == "EXPLORE":
        second_line = (
            "[E]Interagir [1]Armadilha [2]Isca [3]Tocha "
            "[4]Atadura [5]Erva [6]Comer [I]Status [R]Reiniciar [ESC]Lobby"
        )
        second_color = COLOR_LIGHT_GRAY
    else:
        second_line = "[Setas/WASD]Navegar  [E/Enter]Confirmar  [Z/Bksp]Voltar  [R]Reiniciar  [ESC]Lobby"
        second_color = COLOR_LIGHT_GRAY

    TextRenderer.draw_text(
        surface,
        second_line,
        8,
        INTERNAL_HEIGHT - 20,
        size=12,
        color=second_color,
    )


def draw_inventory_overlay(
    surface: pygame.Surface,
    player: PlayerSurvivalState,
    catalog: Stage07Catalog,
) -> None:
    """Draws the compact Mochila & Condições Funcionais overlay (TAB / I)."""
    dim = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    dim.fill((6, 4, 12, 185))
    surface.blit(dim, (0, 0))

    panel = pygame.Rect(40, 52, INTERNAL_WIDTH - 80, INTERNAL_HEIGHT - 104)
    TextRenderer.draw_panel(surface, panel, bg_color=(18, 14, 28), border_color=COLOR_GOLD)

    TextRenderer.draw_text(
        surface,
        "MOCHILA E CONDIÇÕES — ESPADA DE SELAMENTO",
        panel.centerx,
        panel.top + 10,
        size=17,
        color=COLOR_GOLD,
        align="midtop",
    )

    # Left column: Inventory
    left_x = panel.left + 14
    y = panel.top + 36
    TextRenderer.draw_text(surface, "SUPRIMENTOS FINITOS:", left_x, y, size=14, color=COLOR_CYAN)
    y += 18

    hotkeys = {
        "bear_trap": "[1]",
        "ration": "[2 Isca / 6 Comer]",
        "torch": "[3]",
        "bandage": "[4]",
        "purifying_herb": "[5]",
        "lucky_coin": "[Cara/Coroa]",
    }

    if not player.inventory:
        TextRenderer.draw_text(
            surface,
            "Nenhum suprimento restante.",
            left_x,
            y,
            size=13,
            color=COLOR_MID_GRAY,
        )
    else:
        for item_id, qty in player.inventory.items():
            item = catalog.items.get(item_id)
            name = item.name if item else item_id
            hint = hotkeys.get(item_id, "")
            TextRenderer.draw_text(
                surface,
                f"{name} x{qty}  {hint}",
                left_x,
                y,
                size=14,
                color=COLOR_WHITE,
            )
            y += 22

    # Right column: Active functional conditions & effects
    right_x = panel.left + 290
    cy = panel.top + 36
    TextRenderer.draw_text(surface, "CONDIÇÕES ATIVAS:", right_x, cy, size=14, color=COLOR_RED)
    cy += 18

    conditions = get_active_conditions(player)
    if not conditions:
        TextRenderer.draw_text(
            surface,
            "Corpo íntegro. Nenhuma aflição ativa.",
            right_x,
            cy,
            size=13,
            color=COLOR_GREEN,
        )
    else:
        for label, effect in conditions[:5]:
            TextRenderer.draw_text(surface, f"• {label}", right_x, cy, size=13, color=COLOR_ORANGE)
            cy += 14
            TextRenderer.draw_text(
                surface,
                effect[:46],
                right_x + 8,
                cy,
                size=12,
                color=COLOR_LIGHT_GRAY,
            )
            cy += 18

    TextRenderer.draw_text(
        surface,
        "Pressione [I] ou [TAB] para fechar  •  Combate não concede XP (XP: 0)",
        panel.centerx,
        panel.bottom - 18,
        size=13,
        color=COLOR_GOLD,
        align="midtop",
    )
