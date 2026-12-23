"""JSON content loader for Stage 07 (Caverna do Vazio)."""
import json
from pathlib import Path
from typing import Any

from src.entities.stage_07_void_cave.stage_07_models import (
    BodyPartTemplate,
    DialogueChoice,
    DialogueNode,
    DialogueTree,
    EnemyAttackData,
    EnemyTemplate,
    ItemData,
    MapPickup,
    MediaManifest,
    RiskInteractable,
    RoomData,
    RoomEnemySpawn,
    RoomExit,
    SealAltarData,
    Stage07Catalog,
)

DEFAULT_STAGE_07_DATA_DIR = (
    Path(__file__).resolve().parents[3] / "data" / "stage_07_void_cave"
)


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in '{path}'.")
    return data


def _load_items(path: Path) -> dict[str, ItemData]:
    raw = _read_json(path).get("items", {})
    items: dict[str, ItemData] = {}
    for item_id, entry in raw.items():
        items[item_id] = ItemData(
            id=item_id,
            name=str(entry["name"]),
            description=str(entry.get("description", "")),
            category=str(entry.get("category", "consumable")),
            hunger_restore=float(entry.get("hunger_restore", 0.0)),
            hp_restore=float(entry.get("hp_restore", 0.0)),
            mind_restore=float(entry.get("mind_restore", 0.0)),
            torch_duration=float(entry.get("torch_duration", 0.0)),
            cures_bleeding=bool(entry.get("cures_bleeding", False)),
            cures_infection=bool(entry.get("cures_infection", False)),
            is_bait=bool(entry.get("is_bait", False)),
            is_trap=bool(entry.get("is_trap", False)),
            is_lucky_coin=bool(entry.get("is_lucky_coin", False)),
            usable_in_combat=bool(entry.get("usable_in_combat", False)),
            usable_in_exploration=bool(entry.get("usable_in_exploration", True)),
        )
    return items


def _load_dialogues(path: Path) -> dict[str, DialogueTree]:
    raw = _read_json(path).get("dialogues", {})
    dialogues: dict[str, DialogueTree] = {}
    for tree_id, tree_entry in raw.items():
        nodes: dict[str, DialogueNode] = {}
        for node_id, node_entry in tree_entry["nodes"].items():
            choices = tuple(
                DialogueChoice(
                    id=str(choice["id"]),
                    label=str(choice["label"]),
                    next_node_id=choice.get("next_node_id"),
                    required_item_id=choice.get("required_item_id"),
                    consume_item=bool(choice.get("consume_item", False)),
                    outcome=str(choice.get("outcome", "continue")),
                    response_text=str(choice.get("response_text", "")),
                )
                for choice in node_entry.get("choices", [])
            )
            nodes[node_id] = DialogueNode(
                id=node_id,
                speaker=str(node_entry["speaker"]),
                text=str(node_entry["text"]),
                choices=choices,
            )
        start_node_id = str(tree_entry["start_node_id"])
        if start_node_id not in nodes:
            raise ValueError(
                f"Dialogue '{tree_id}' references missing start_node_id '{start_node_id}'."
            )
        dialogues[tree_id] = DialogueTree(
            id=tree_id,
            start_node_id=start_node_id,
            nodes=nodes,
        )
    return dialogues


def _load_enemies(
    path: Path, dialogues: dict[str, DialogueTree]
) -> dict[str, EnemyTemplate]:
    raw = _read_json(path).get("enemies", {})
    enemies: dict[str, EnemyTemplate] = {}
    for enemy_id, entry in raw.items():
        xp_reward = int(entry.get("xp_reward", 0))
        if xp_reward != 0:
            raise ValueError(
                f"Stage 07 enforces Zero XP: enemy '{enemy_id}' has xp_reward={xp_reward}."
            )
        dialogue_id = entry.get("dialogue_id")
        if dialogue_id is not None and dialogue_id not in dialogues:
            raise ValueError(
                f"Enemy '{enemy_id}' references unknown dialogue_id '{dialogue_id}'."
            )
        parts = tuple(
            BodyPartTemplate(
                id=str(part["id"]),
                name=str(part["name"]),
                max_hp=int(part["max_hp"]),
                hit_chance=float(part["hit_chance"]),
                role=str(part["role"]),
                disables_attack_ids=tuple(str(a) for a in part.get("disables_attack_ids", [])),
                destroyed_label=str(part.get("destroyed_label", "Destruída")),
            )
            for part in entry.get("parts", [])
        )
        attacks = tuple(
            EnemyAttackData(
                id=str(atk["id"]),
                name=str(atk["name"]),
                damage=int(atk["damage"]),
                source_part_id=str(atk["source_part_id"]),
                is_coin_flip=bool(atk.get("is_coin_flip", False)),
                telegraph_text=str(atk.get("telegraph_text", "")),
                inflicts_bleeding=bool(atk.get("inflicts_bleeding", False)),
                inflicts_infection=bool(atk.get("inflicts_infection", False)),
                cripples_limb=atk.get("cripples_limb"),
                coin_flip_lethal=bool(atk.get("coin_flip_lethal", False)),
                coin_flip_damage=int(atk.get("coin_flip_damage", 0)),
            )
            for atk in entry.get("attacks", [])
        )
        enemies[enemy_id] = EnemyTemplate(
            id=enemy_id,
            name=str(entry["name"]),
            description=str(entry.get("description", "")),
            xp_reward=xp_reward,
            speed=float(entry.get("speed", 60.0)),
            aggro_radius=float(entry.get("aggro_radius", 110.0)),
            bait_vulnerable=bool(entry.get("bait_vulnerable", False)),
            trap_vulnerable=bool(entry.get("trap_vulnerable", False)),
            dialogue_id=dialogue_id,
            parts=parts,
            attacks=attacks,
            sprite_key=str(entry.get("sprite_key", enemy_id)),
        )
    return enemies


def _load_rooms(
    path: Path,
    enemies: dict[str, EnemyTemplate],
    items: dict[str, ItemData],
) -> tuple[str, dict[str, RoomData]]:
    raw = _read_json(path)
    start_room_id = str(raw["start_room_id"])
    raw_rooms = raw.get("rooms", {})
    rooms: dict[str, RoomData] = {}

    for room_id, entry in raw_rooms.items():
        walls = tuple(
            (int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3]))
            for rect in entry.get("walls", [])
        )
        exits = tuple(
            RoomExit(
                target_room_id=str(ex["target_room_id"]),
                rect=(
                    int(ex["rect"][0]),
                    int(ex["rect"][1]),
                    int(ex["rect"][2]),
                    int(ex["rect"][3]),
                ),
                spawn_x=float(ex["spawn_x"]),
                spawn_y=float(ex["spawn_y"]),
                label=str(ex.get("label", "")),
            )
            for ex in entry.get("exits", [])
        )
        enemy_spawns: list[RoomEnemySpawn] = []
        for spawn in entry.get("enemy_spawns", []):
            enemy_id = str(spawn["enemy_id"])
            if enemy_id not in enemies:
                raise ValueError(
                    f"Room '{room_id}' references unknown enemy_id '{enemy_id}'."
                )
            patrol_points = tuple(
                (float(pt[0]), float(pt[1])) for pt in spawn.get("patrol_points", [])
            )
            enemy_spawns.append(
                RoomEnemySpawn(
                    instance_id=str(spawn["instance_id"]),
                    enemy_id=enemy_id,
                    x=float(spawn["x"]),
                    y=float(spawn["y"]),
                    patrol_points=patrol_points,
                )
            )

        pickups: list[MapPickup] = []
        for pickup in entry.get("pickups", []):
            item_id = str(pickup["item_id"])
            if item_id not in items:
                raise ValueError(
                    f"Room '{room_id}' pickup references unknown item_id '{item_id}'."
                )
            pickups.append(
                MapPickup(
                    id=str(pickup["id"]),
                    room_id=room_id,
                    item_id=item_id,
                    quantity=int(pickup.get("quantity", 1)),
                    x=float(pickup["x"]),
                    y=float(pickup["y"]),
                )
            )

        risk_interactables: list[RiskInteractable] = []
        for risk in entry.get("risk_interactables", []):
            reward_items = {
                str(k): int(v) for k, v in risk.get("reward_items", {}).items()
            }
            for item_id in reward_items:
                if item_id not in items:
                    raise ValueError(
                        f"Risk interactable '{risk['id']}' references unknown item_id '{item_id}'."
                    )
            risk_interactables.append(
                RiskInteractable(
                    id=str(risk["id"]),
                    room_id=room_id,
                    name=str(risk["name"]),
                    description=str(risk.get("description", "")),
                    x=float(risk["x"]),
                    y=float(risk["y"]),
                    reward_items=reward_items,
                    fail_hp_damage=int(risk.get("fail_hp_damage", 22)),
                    fail_inflicts_bleeding=bool(risk.get("fail_inflicts_bleeding", False)),
                    fail_inflicts_infection=bool(risk.get("fail_inflicts_infection", False)),
                )
            )

        altar_raw = entry.get("seal_altar")
        seal_altar = None
        if altar_raw is not None:
            seal_altar = SealAltarData(
                id=str(altar_raw["id"]),
                name=str(altar_raw["name"]),
                description=str(altar_raw.get("description", "")),
                x=float(altar_raw["x"]),
                y=float(altar_raw["y"]),
            )

        spawn_raw = entry.get("player_spawn")
        player_spawn = (
            (float(spawn_raw[0]), float(spawn_raw[1])) if spawn_raw is not None else None
        )

        rooms[room_id] = RoomData(
            id=room_id,
            name=str(entry["name"]),
            description=str(entry.get("description", "")),
            width=int(entry.get("width", 640)),
            height=int(entry.get("height", 360)),
            ambient_darkness=float(entry.get("ambient_darkness", 0.75)),
            walls=walls,
            exits=exits,
            enemy_spawns=tuple(enemy_spawns),
            pickups=tuple(pickups),
            risk_interactables=tuple(risk_interactables),
            seal_altar=seal_altar,
            player_spawn=player_spawn,
        )

    if start_room_id not in rooms:
        raise ValueError(f"start_room_id '{start_room_id}' not found in rooms.json.")

    return start_room_id, rooms


def _load_media_manifest(path: Path) -> MediaManifest:
    raw = _read_json(path)
    return MediaManifest(
        sprites={str(k): str(v) for k, v in raw.get("sprites", {}).items()},
        tiles={str(k): str(v) for k, v in raw.get("tiles", {}).items()},
        portraits={str(k): str(v) for k, v in raw.get("portraits", {}).items()},
        sfx={str(k): str(v) for k, v in raw.get("sfx", {}).items()},
        music={str(k): str(v) for k, v in raw.get("music", {}).items()},
    )


def load_stage_07_catalog(data_dir: Path | str | None = None) -> Stage07Catalog:
    """Loads all Stage 07 declarative JSON files into a typed Stage07Catalog."""
    base_dir = Path(data_dir) if data_dir is not None else DEFAULT_STAGE_07_DATA_DIR
    items = _load_items(base_dir / "items.json")
    dialogues = _load_dialogues(base_dir / "dialogues.json")
    enemies = _load_enemies(base_dir / "enemies.json", dialogues)
    start_room_id, rooms = _load_rooms(base_dir / "rooms.json", enemies, items)
    media = _load_media_manifest(base_dir / "media_manifest.json")
    return Stage07Catalog(
        start_room_id=start_room_id,
        rooms=rooms,
        enemies=enemies,
        items=items,
        dialogues=dialogues,
        media=media,
    )
