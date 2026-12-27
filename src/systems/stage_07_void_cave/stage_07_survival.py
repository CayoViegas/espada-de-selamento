"""Solo backpack, Courage (Guts), and safe eccentric status helpers for Stage 07."""
import math

from src.entities.stage_07_void_cave.stage_07_models import (
    ECCENTRIC_STATUS_ID,
    ECCENTRIC_STATUS_NAME,
    FORBIDDEN_LOCKOUT_STATUSES,
    ItemData,
    PlayerState,
)

BASE_PLAYER_HIT_CHANCE = 0.95
ECCENTRIC_ACCURACY_PENALTY = 0.15
SMASH_DAMAGE_MULTIPLIER = 1.75


def get_effective_courage(
    player: PlayerState, items_catalog: dict[str, ItemData]
) -> int:
    """Returns base Courage plus passive bonuses from relics held in the backpack."""
    return player.effective_courage(items_catalog)


def get_smash_crit_chance(courage: int) -> float:
    """Chance for a physical attack to trigger SMAAAASH!! based on Courage."""
    return min(0.60, max(0.05, courage / 100.0))


def get_guts_survive_chance(courage: int) -> float:
    """Chance to survive a mortal blow at 1 HP on willpower based on Courage."""
    return min(0.75, max(0.10, (courage * 1.5) / 100.0))


def has_eccentric_status(player: PlayerState) -> bool:
    """Returns True when the player is affected by Vertigem do Vazio."""
    return player.status == ECCENTRIC_STATUS_ID


def is_movement_inverted(player: PlayerState) -> bool:
    """Overworld directional controls invert while Vertigem do Vazio is active."""
    return has_eccentric_status(player)


def get_combat_hit_chance(player: PlayerState) -> float:
    """Combat hit chance; slightly lowered under Vertigem do Vazio (never skips turn)."""
    penalty = ECCENTRIC_ACCURACY_PENALTY if has_eccentric_status(player) else 0.0
    return max(0.55, BASE_PLAYER_HIT_CHANCE - penalty)


def inflict_eccentric_status(
    player: PlayerState, status_id: str = ECCENTRIC_STATUS_ID
) -> str | None:
    """Applies the safe eccentric cave status; rejects any turn-locking status."""
    if status_id.lower() in FORBIDDEN_LOCKOUT_STATUSES:
        raise ValueError(
            f"Status '{status_id}' é proibido no Stage 07 (sem trava de turno em combate solo)."
        )
    if player.status == status_id:
        return None
    player.status = status_id
    return (
        f"{ECCENTRIC_STATUS_NAME} ativa! Seus sentidos oscilam "
        "(precisão reduzida em combate e direção invertida na caverna)."
    )


def cure_eccentric_status(player: PlayerState) -> bool:
    """Clears the active eccentric status and returns True if a status was removed."""
    if player.status is None:
        return False
    player.status = None
    return True


def apply_player_heal(player: PlayerState, amount: int, snap_displayed: bool = False) -> int:
    """Restores HP and immediately halts any pending lethal downward roll."""
    if amount <= 0:
        return 0
    # Stop downward roll: heal starts from whichever is higher (target_hp or current displayed_hp)
    current_floor = max(player.target_hp, int(math.ceil(player.displayed_hp)))
    new_target = min(player.max_hp, current_floor + amount)
    gained = max(0, new_target - current_floor)
    player.target_hp = new_target
    if snap_displayed:
        player.displayed_hp = float(new_target)
    return gained


def describe_item(item: ItemData) -> str:
    """Returns the player-facing Portuguese description for a backpack item."""
    return item.description


def get_backpack_entries(
    player: PlayerState, items_catalog: dict[str, ItemData]
) -> list[tuple[int, ItemData]]:
    """Returns indexed (slot_index, ItemData) entries currently in the backpack."""
    entries: list[tuple[int, ItemData]] = []
    for idx, item_id in enumerate(player.backpack):
        item = items_catalog.get(item_id)
        if item is not None:
            entries.append((idx, item))
    return entries


def use_backpack_item(
    player: PlayerState,
    slot_index: int,
    items_catalog: dict[str, ItemData],
    in_combat: bool = False,
) -> tuple[bool, str, ItemData | None]:
    """Consumes one usable backpack item and applies its healing or status relief."""
    if not (0 <= slot_index < len(player.backpack)):
        return False, "Espaço da mochila vazio.", None

    item_id = player.backpack[slot_index]
    item = items_catalog.get(item_id)
    if item is None:
        return False, "Item desconhecido.", None

    if item.is_passive:
        return (
            False,
            f"{item.name} é uma relíquia passiva (+{item.courage_bonus} Coragem enquanto na mochila).",
            item,
        )

    if in_combat and not item.usable_in_combat:
        return False, f"{item.name} não pode ser usado em combate.", item
    if not in_combat and not item.usable_in_exploration:
        return False, f"{item.name} só pode ser usado em combate.", item

    player.remove_item_at(slot_index)
    effects: list[str] = []

    if item.cures_status and cure_eccentric_status(player):
        effects.append(f"{ECCENTRIC_STATUS_NAME} dissipada")
    if item.hp_restore > 0:
        apply_player_heal(player, item.hp_restore, snap_displayed=not in_combat)
        effects.append(f"+{item.hp_restore} HP")
    if item.burst_damage > 0:
        effects.append(f"{item.burst_damage} de dano explosivo")

    summary = ", ".join(effects) if effects else "efeito aplicado"
    return True, f"Usou {item.name}: {summary}.", item
