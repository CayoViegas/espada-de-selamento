"""JSON content loader for Stage 07 (Caverna do Vazio) — EarthBound Solo rework."""
import json
from pathlib import Path
from typing import Any

from src.entities.stage_07_void_cave.stage_07_models import (
    DEFAULT_BACKPACK_CAPACITY,
    DEFAULT_NARRATIVE_COMMAND_LABEL,
    DIFFICULTY_TIERS,
    ECCENTRIC_STATUS_ID,
    FORBIDDEN_LOCKOUT_STATUSES,
    ITEM_CATEGORIES,
    CaveInscription,
    EnemyAttackData,
    EnemyTemplate,
    InscriptionText,
    ItemData,
    MapPickup,
    MediaManifest,
    PreceNarrativeData,
    RoomData,
    RoomEnemySpawn,
    RoomExit,
    SealAltarData,
    Stage07Catalog,
    StageNarrativeData,
    StatusHazard,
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
        category = str(entry.get("category", "heal"))
        if category not in ITEM_CATEGORIES:
            raise ValueError(
                f"Item '{item_id}' has unsupported category '{category}'."
            )
        description = str(entry.get("description", "")).strip()
        if not description:
            raise ValueError(f"Item '{item_id}' must define a non-empty description.")
        items[item_id] = ItemData(
            id=item_id,
            name=str(entry["name"]),
            description=description,
            category=category,
            hp_restore=int(entry.get("hp_restore", 0)),
            burst_damage=int(entry.get("burst_damage", 0)),
            cures_status=bool(entry.get("cures_status", False)),
            courage_bonus=int(entry.get("courage_bonus", 0)),
            usable_in_combat=bool(entry.get("usable_in_combat", category != "courage_relic")),
            usable_in_exploration=bool(
                entry.get("usable_in_exploration", category in ("heal", "status_cure"))
            ),
        )
    return items


def _load_narrative(path: Path) -> StageNarrativeData:
    raw = _read_json(path)
    prece_raw = raw.get("prece", {})
    prece = PreceNarrativeData(
        command_label=str(
            prece_raw.get("command_label", DEFAULT_NARRATIVE_COMMAND_LABEL)
        ),
        normal_battle_heal_amount=int(prece_raw.get("normal_battle_heal_amount", 14)),
        normal_battle_messages=tuple(
            str(line) for line in prece_raw.get("normal_battle_messages", [])
        ),
        boss_intro_message=str(prece_raw.get("boss_intro_message", "")),
        boss_victory_message=str(prece_raw.get("boss_victory_message", "")),
    )

    inscriptions: dict[str, InscriptionText] = {}
    for ins_id, ins_entry in raw.get("inscriptions", {}).items():
        inscriptions[ins_id] = InscriptionText(
            id=ins_id,
            title=str(ins_entry["title"]),
            lines=tuple(str(line) for line in ins_entry.get("lines", [])),
        )

    boss_intro_raw = raw.get("boss_intro_dialogue")
    if isinstance(boss_intro_raw, dict):
        inscriptions["boss_intro_dialogue"] = InscriptionText(
            id="boss_intro_dialogue",
            title=str(boss_intro_raw.get("title", "Soberano do Vazio")),
            lines=tuple(str(line) for line in boss_intro_raw.get("lines", [])),
        )

    return StageNarrativeData(
        stage_intro=tuple(str(line) for line in raw.get("stage_intro", [])),
        stage_victory=tuple(str(line) for line in raw.get("stage_victory", [])),
        defeat_message=str(raw.get("defeat_message", "")),
        prece=prece,
        inscriptions=inscriptions,
    )


def _load_enemies(
    path: Path, items: dict[str, ItemData]
) -> dict[str, EnemyTemplate]:
    raw = _read_json(path).get("enemies", {})
    enemies: dict[str, EnemyTemplate] = {}
    for enemy_id, entry in raw.items():
        if "xp_reward" in entry or "xp" in entry or "level" in entry:
            raise ValueError(
                f"Stage 07 has no XP/level-up: enemy '{enemy_id}' cannot define xp/level."
            )

        tier = str(entry["tier"])
        if tier not in DIFFICULTY_TIERS:
            raise ValueError(f"Enemy '{enemy_id}' has invalid tier '{tier}'.")

        is_boss = bool(entry.get("is_boss", tier == "boss"))
        auto_win_chance = float(entry.get("auto_win_chance", 0.0))
        if tier == "easy":
            if not (0.0 < auto_win_chance < 1.0):
                raise ValueError(
                    f"Easy enemy '{enemy_id}' must have 0 < auto_win_chance < 1.0, got {auto_win_chance}."
                )
        elif auto_win_chance != 0.0:
            raise ValueError(
                f"Non-easy enemy '{enemy_id}' (tier='{tier}') must have auto_win_chance=0.0."
            )

        drop_chance = float(entry.get("drop_chance", 0.0))
        if not (0.0 <= drop_chance <= 1.0):
            raise ValueError(
                f"Enemy '{enemy_id}' has invalid drop_chance={drop_chance}."
            )
        drop_pool = tuple(str(item_id) for item_id in entry.get("drop_pool", []))
        for item_id in drop_pool:
            if item_id not in items:
                raise ValueError(
                    f"Enemy '{enemy_id}' drop_pool references unknown item '{item_id}'."
                )

        attacks: list[EnemyAttackData] = []
        for atk in entry.get("attacks", []):
            inflicts_status = atk.get("inflicts_status")
            if inflicts_status is not None:
                inflicts_status = str(inflicts_status)
                if inflicts_status.lower() in FORBIDDEN_LOCKOUT_STATUSES:
                    raise ValueError(
                        f"Enemy '{enemy_id}' attack '{atk['id']}' uses forbidden lockout status '{inflicts_status}'."
                    )
            attacks.append(
                EnemyAttackData(
                    id=str(atk["id"]),
                    name=str(atk["name"]),
                    damage=int(atk["damage"]),
                    message=str(atk.get("message", "")),
                    inflicts_status=inflicts_status,
                    status_chance=float(atk.get("status_chance", 0.0)),
                )
            )

        enemies[enemy_id] = EnemyTemplate(
            id=enemy_id,
            name=str(entry["name"]),
            description=str(entry.get("description", "")),
            tier=tier,
            max_hp=int(entry["max_hp"]),
            attack_power=int(entry.get("attack_power", 12)),
            defense=int(entry.get("defense", 2)),
            speed=float(entry.get("speed", 60.0)),
            aggro_radius=float(entry.get("aggro_radius", 110.0)),
            is_boss=is_boss,
            auto_win_chance=auto_win_chance,
            drop_chance=drop_chance,
            drop_pool=drop_pool,
            attacks=tuple(attacks),
            sprite_key=str(entry.get("sprite_key", enemy_id)),
            battle_sprite_key=str(entry.get("battle_sprite_key", enemy_id)),
            prece_stages_required=int(entry.get("prece_stages_required", 0)),
            prece_messages=tuple(str(m) for m in entry.get("prece_messages", [])),
            normal_attack_barrier_message=str(
                entry.get("normal_attack_barrier_message", "")
            ),
        )
    return enemies


def _load_rooms(
    path: Path,
    enemies: dict[str, EnemyTemplate],
    items: dict[str, ItemData],
    narrative: StageNarrativeData,
) -> tuple[str, dict[str, RoomData], dict[str, Any]]:
    raw = _read_json(path)
    start_room_id = str(raw["start_room_id"])
    config = dict(raw.get("config", {}))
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
            facing_raw = spawn.get("facing", [0.0, 1.0])
            enemy_spawns.append(
                RoomEnemySpawn(
                    instance_id=str(spawn["instance_id"]),
                    enemy_id=enemy_id,
                    x=float(spawn["x"]),
                    y=float(spawn["y"]),
                    patrol_points=patrol_points,
                    facing=(float(facing_raw[0]), float(facing_raw[1])),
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
                    x=float(pickup["x"]),
                    y=float(pickup["y"]),
                )
            )

        inscriptions: list[CaveInscription] = []
        for ins in entry.get("inscriptions", []):
            dialogue_id = str(ins["dialogue_id"])
            if dialogue_id not in narrative.inscriptions:
                raise ValueError(
                    f"Room '{room_id}' inscription '{ins['id']}' references unknown dialogue_id '{dialogue_id}'."
                )
            inscriptions.append(
                CaveInscription(
                    id=str(ins["id"]),
                    room_id=room_id,
                    title=str(ins["title"]),
                    dialogue_id=dialogue_id,
                    x=float(ins["x"]),
                    y=float(ins["y"]),
                )
            )

        hazards: list[StatusHazard] = []
        for hz in entry.get("hazards", []):
            status_id = str(hz.get("status_id", ECCENTRIC_STATUS_ID))
            if status_id.lower() in FORBIDDEN_LOCKOUT_STATUSES:
                raise ValueError(
                    f"Room '{room_id}' hazard '{hz['id']}' uses forbidden lockout status '{status_id}'."
                )
            hazards.append(
                StatusHazard(
                    id=str(hz["id"]),
                    name=str(hz["name"]),
                    rect=(
                        int(hz["rect"][0]),
                        int(hz["rect"][1]),
                        int(hz["rect"][2]),
                        int(hz["rect"][3]),
                    ),
                    status_id=status_id,
                    message=str(hz.get("message", "")),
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
        tint_raw = entry.get("ambient_tint", [22, 18, 36])
        ambient_tint = (int(tint_raw[0]), int(tint_raw[1]), int(tint_raw[2]))

        rooms[room_id] = RoomData(
            id=room_id,
            name=str(entry["name"]),
            description=str(entry.get("description", "")),
            width=int(entry.get("width", 640)),
            height=int(entry.get("height", 360)),
            ambient_tint=ambient_tint,
            walls=walls,
            exits=exits,
            enemy_spawns=tuple(enemy_spawns),
            pickups=tuple(pickups),
            inscriptions=tuple(inscriptions),
            hazards=tuple(hazards),
            seal_altar=seal_altar,
            player_spawn=player_spawn,
        )

    if start_room_id not in rooms:
        raise ValueError(f"start_room_id '{start_room_id}' not found in rooms.json.")

    return start_room_id, rooms, config


def _load_media_manifest(path: Path) -> MediaManifest:
    raw = _read_json(path)
    return MediaManifest(
        sprites={str(k): str(v) for k, v in raw.get("sprites", {}).items()},
        battle_sprites={
            str(k): str(v) for k, v in raw.get("battle_sprites", {}).items()
        },
        tiles={str(k): str(v) for k, v in raw.get("tiles", {}).items()},
        sfx={str(k): str(v) for k, v in raw.get("sfx", {}).items()},
        music={str(k): str(v) for k, v in raw.get("music", {}).items()},
    )


def load_stage_07_catalog(data_dir: Path | str | None = None) -> Stage07Catalog:
    """Loads all Stage 07 declarative JSON files into a typed Stage07Catalog."""
    base_dir = Path(data_dir) if data_dir is not None else DEFAULT_STAGE_07_DATA_DIR
    items = _load_items(base_dir / "items.json")
    narrative = _load_narrative(base_dir / "dialogues.json")
    enemies = _load_enemies(base_dir / "enemies.json", items)
    start_room_id, rooms, config = _load_rooms(
        base_dir / "rooms.json", enemies, items, narrative
    )
    media = _load_media_manifest(base_dir / "media_manifest.json")

    starting_items = tuple(str(i) for i in config.get("starting_items", []))
    for item_id in starting_items:
        if item_id not in items:
            raise ValueError(f"Config starting_items references unknown item '{item_id}'.")

    return Stage07Catalog(
        start_room_id=start_room_id,
        rooms=rooms,
        enemies=enemies,
        items=items,
        narrative=narrative,
        media=media,
        backpack_capacity=int(config.get("backpack_capacity", DEFAULT_BACKPACK_CAPACITY)),
        player_max_hp=int(config.get("player_max_hp", 120)),
        player_base_courage=int(config.get("player_base_courage", 12)),
        rolling_hp_rate=float(config.get("rolling_hp_rate", 12.0)),
        starting_items=starting_items,
    )
