"""Stage 05 (Forest Hill Arena — Pong Boss) systems package."""
from src.systems.stage_05_pong.stage_05_rally_system import (
    check_phase_announcement,
    damage_city,
    damage_hero,
    on_dragon_defeated,
    spawn_dragon_projectiles,
    update_fifth_seal,
    update_orbs,
    update_shadow_bolts,
)

__all__ = [
    "check_phase_announcement",
    "damage_city",
    "damage_hero",
    "on_dragon_defeated",
    "spawn_dragon_projectiles",
    "update_fifth_seal",
    "update_orbs",
    "update_shadow_bolts",
]
