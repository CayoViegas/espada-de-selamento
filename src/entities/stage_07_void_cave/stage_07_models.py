"""Data models for Stage 07 (Caverna do Vazio) — EarthBound Solo RPG rework."""
from dataclasses import dataclass, field

DIFFICULTY_TIERS: tuple[str, ...] = ("easy", "medium", "hard", "boss")
ITEM_CATEGORIES: tuple[str, ...] = (
    "heal",
    "status_cure",
    "burst_damage",
    "courage_relic",
)
ECCENTRIC_STATUS_ID = "vertigem_vazio"
ECCENTRIC_STATUS_NAME = "Vertigem do Vazio"
FORBIDDEN_LOCKOUT_STATUSES: frozenset[str] = frozenset(
    {"stun", "paralysis", "paralisia", "freeze", "sleep", "petrify"}
)
DEFAULT_BACKPACK_CAPACITY = 6
DEFAULT_NARRATIVE_COMMAND_LABEL = "Prece"


@dataclass(frozen=True)
class ItemData:
    """Static definition of a Stage 07 backpack item."""

    id: str
    name: str
    description: str
    category: str = "heal"
    hp_restore: int = 0
    burst_damage: int = 0
    cures_status: bool = False
    courage_bonus: int = 0
    usable_in_combat: bool = True
    usable_in_exploration: bool = False

    @property
    def is_passive(self) -> bool:
        return self.category == "courage_relic"


@dataclass(frozen=True)
class EnemyAttackData:
    """Static definition of an enemy combat action (never locks out player turns)."""

    id: str
    name: str
    damage: int
    message: str = ""
    inflicts_status: str | None = None
    status_chance: float = 0.0


@dataclass(frozen=True)
class EnemyTemplate:
    """Static catalog template for a Stage 07 enemy (no XP or level-up)."""

    id: str
    name: str
    description: str
    tier: str
    max_hp: int
    attack_power: int = 12
    defense: int = 2
    speed: float = 60.0
    aggro_radius: float = 110.0
    is_boss: bool = False
    auto_win_chance: float = 0.0
    drop_chance: float = 0.0
    drop_pool: tuple[str, ...] = ()
    attacks: tuple[EnemyAttackData, ...] = ()
    sprite_key: str = ""
    battle_sprite_key: str = ""
    prece_stages_required: int = 0
    prece_messages: tuple[str, ...] = ()
    normal_attack_barrier_message: str = ""


@dataclass
class EnemyState:
    """Mutable runtime state for a visible map enemy and its combat instance."""

    instance_id: str
    enemy_id: str
    name: str
    room_id: str
    tier: str
    is_boss: bool
    max_hp: int
    hp: int
    attack_power: int
    defense: int
    x: float
    y: float
    facing_x: float = 0.0
    facing_y: float = 1.0
    speed: float = 60.0
    aggro_radius: float = 110.0
    auto_win_chance: float = 0.0
    drop_chance: float = 0.0
    drop_pool: list[str] = field(default_factory=list)
    attacks: list[EnemyAttackData] = field(default_factory=list)
    alive: bool = True
    sprite_key: str = ""
    battle_sprite_key: str = ""
    patrol_points: list[tuple[float, float]] = field(default_factory=list)
    patrol_index: int = 0
    vision_cone_cos: float = 0.35
    turn_rate: float = 3.2
    alert_timer: float = 0.0
    alerted: bool = False
    prece_stages_required: int = 0
    prece_stages_completed: int = 0
    prece_messages: list[str] = field(default_factory=list)
    normal_attack_barrier_message: str = ""

    def take_damage(self, amount: int, min_hp: int = 0) -> int:
        """Applies damage down to min_hp and returns actual HP lost."""
        if amount <= 0 or not self.alive:
            return 0
        floor_hp = max(0, min_hp)
        before = self.hp
        self.hp = max(floor_hp, self.hp - amount)
        if self.hp <= 0:
            self.alive = False
        return before - self.hp

    def is_defeated(self) -> bool:
        return not self.alive or self.hp <= 0


@dataclass
class CombatVisualEvent:
    """Transient combat feedback popup (floating damage, SMAAAASH!!, ERROU!, 1 HP!, etc.)."""

    target: str  # "enemy" | "player" | "center"
    text: str
    kind: str = "damage"  # "damage" | "crit" | "heal" | "miss" | "guts" | "prece" | "status" | "info"
    ttl: float = 1.05
    max_ttl: float = 1.05


@dataclass
class PlayerState:
    """Mutable solo protagonist state with rolling HP odometer, backpack, and Courage."""

    name: str = "Portador da Espada"
    max_hp: int = 120
    target_hp: int = 120
    displayed_hp: float = 120.0
    base_attack: int = 18
    base_defense: int = 4
    base_courage: int = 12
    backpack_capacity: int = DEFAULT_BACKPACK_CAPACITY
    backpack: list[str] = field(default_factory=list)
    status: str | None = None
    narrative_command_label: str = DEFAULT_NARRATIVE_COMMAND_LABEL

    def effective_courage(self, items_catalog: dict[str, ItemData]) -> int:
        """Base Courage plus passive Courage bonuses from relics held in the backpack."""
        bonus = 0
        for item_id in self.backpack:
            item = items_catalog.get(item_id)
            if item is not None and item.courage_bonus > 0:
                bonus += item.courage_bonus
        return self.base_courage + bonus

    def is_backpack_full(self) -> bool:
        return len(self.backpack) >= self.backpack_capacity

    def backpack_free_slots(self) -> int:
        return max(0, self.backpack_capacity - len(self.backpack))

    def add_item(self, item_id: str) -> bool:
        if self.is_backpack_full():
            return False
        self.backpack.append(item_id)
        return True

    def remove_item_at(self, slot_index: int) -> str | None:
        if 0 <= slot_index < len(self.backpack):
            return self.backpack.pop(slot_index)
        return None

    def replace_item_at(self, slot_index: int, new_item_id: str) -> str | None:
        if 0 <= slot_index < len(self.backpack):
            previous = self.backpack[slot_index]
            self.backpack[slot_index] = new_item_id
            return previous
        return None

    def has_item(self, item_id: str) -> bool:
        return item_id in self.backpack

    def count_item(self, item_id: str) -> int:
        return self.backpack.count(item_id)

    def is_defeated(self) -> bool:
        """Defeat occurs only when the rolling displayed HP odometer reaches 0."""
        return self.displayed_hp <= 0.0


@dataclass
class MapPickup:
    """A finite item pickup placed on the floor of a room."""

    id: str
    room_id: str
    item_id: str
    x: float
    y: float
    collected: bool = False


@dataclass
class CaveInscription:
    """Interactive environmental rune/message in the cave (e.g., linking Prece to boss)."""

    id: str
    room_id: str
    title: str
    dialogue_id: str
    x: float
    y: float
    read: bool = False


@dataclass(frozen=True)
class StatusHazard:
    """An environmental hazard zone that inflicts the safe eccentric status."""

    id: str
    name: str
    rect: tuple[int, int, int, int]
    status_id: str = ECCENTRIC_STATUS_ID
    message: str = ""


@dataclass(frozen=True)
class RoomExit:
    """Doorway/corridor transition leading to another connected room."""

    target_room_id: str
    rect: tuple[int, int, int, int]
    spawn_x: float
    spawn_y: float
    label: str = ""


@dataclass(frozen=True)
class RoomEnemySpawn:
    """Declarative enemy spawn location and facing inside a room."""

    instance_id: str
    enemy_id: str
    x: float
    y: float
    patrol_points: tuple[tuple[float, float], ...] = ()
    facing: tuple[float, float] = (0.0, 1.0)


@dataclass(frozen=True)
class SealAltarData:
    """Final objective altar granting the 7th Cosmic Seal."""

    id: str
    name: str
    description: str
    x: float
    y: float


@dataclass(frozen=True)
class RoomData:
    """Declarative layout and contents for one Void Cave room."""

    id: str
    name: str
    description: str
    width: int = 640
    height: int = 360
    ambient_tint: tuple[int, int, int] = (22, 18, 36)
    walls: tuple[tuple[int, int, int, int], ...] = ()
    exits: tuple[RoomExit, ...] = ()
    enemy_spawns: tuple[RoomEnemySpawn, ...] = ()
    pickups: tuple[MapPickup, ...] = ()
    inscriptions: tuple[CaveInscription, ...] = ()
    hazards: tuple[StatusHazard, ...] = ()
    seal_altar: SealAltarData | None = None
    player_spawn: tuple[float, float] | None = None


@dataclass(frozen=True)
class InscriptionText:
    """Text content for an interactive cave inscription."""

    id: str
    title: str
    lines: tuple[str, ...]


@dataclass(frozen=True)
class PreceNarrativeData:
    """Data-driven configuration for the exclusive narrative command ('Prece')."""

    command_label: str = DEFAULT_NARRATIVE_COMMAND_LABEL
    normal_battle_heal_amount: int = 14
    normal_battle_messages: tuple[str, ...] = ()
    boss_intro_message: str = ""
    boss_victory_message: str = ""


@dataclass(frozen=True)
class StageNarrativeData:
    """Portuguese narrative texts, Prece messages, and cave inscriptions."""

    stage_intro: tuple[str, ...]
    stage_victory: tuple[str, ...]
    defeat_message: str
    prece: PreceNarrativeData
    inscriptions: dict[str, InscriptionText]


@dataclass(frozen=True)
class MediaManifest:
    """Declarative mapping of logical asset keys to relative paths under assets/."""

    sprites: dict[str, str] = field(default_factory=dict)
    battle_sprites: dict[str, str] = field(default_factory=dict)
    tiles: dict[str, str] = field(default_factory=dict)
    sfx: dict[str, str] = field(default_factory=dict)
    music: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Stage07Catalog:
    """Complete data-driven content catalog for Stage 07 (Caverna do Vazio)."""

    start_room_id: str
    rooms: dict[str, RoomData]
    enemies: dict[str, EnemyTemplate]
    items: dict[str, ItemData]
    narrative: StageNarrativeData
    media: MediaManifest
    backpack_capacity: int = DEFAULT_BACKPACK_CAPACITY
    player_max_hp: int = 120
    player_base_courage: int = 12
    rolling_hp_rate: float = 4.5
    starting_items: tuple[str, ...] = ()

    def create_enemy_state(self, spawn: RoomEnemySpawn, room_id: str) -> EnemyState:
        """Instantiates a mutable EnemyState from a declarative room spawn."""
        template = self.enemies[spawn.enemy_id]
        return EnemyState(
            instance_id=spawn.instance_id,
            enemy_id=template.id,
            name=template.name,
            room_id=room_id,
            tier=template.tier,
            is_boss=template.is_boss,
            max_hp=template.max_hp,
            hp=template.max_hp,
            attack_power=template.attack_power,
            defense=template.defense,
            x=spawn.x,
            y=spawn.y,
            facing_x=spawn.facing[0],
            facing_y=spawn.facing[1],
            speed=template.speed,
            aggro_radius=template.aggro_radius,
            auto_win_chance=template.auto_win_chance,
            drop_chance=template.drop_chance,
            drop_pool=list(template.drop_pool),
            attacks=list(template.attacks),
            sprite_key=template.sprite_key,
            battle_sprite_key=template.battle_sprite_key or template.sprite_key,
            patrol_points=list(spawn.patrol_points),
            prece_stages_required=template.prece_stages_required,
            prece_messages=list(template.prece_messages),
            normal_attack_barrier_message=template.normal_attack_barrier_message,
        )

    def create_player_state(self) -> PlayerState:
        """Instantiates a fresh solo PlayerState from catalog configuration."""
        player = PlayerState(
            max_hp=self.player_max_hp,
            target_hp=self.player_max_hp,
            displayed_hp=float(self.player_max_hp),
            base_courage=self.player_base_courage,
            backpack_capacity=self.backpack_capacity,
            narrative_command_label=self.narrative.prece.command_label,
        )
        for item_id in self.starting_items:
            if item_id in self.items:
                player.add_item(item_id)
        return player
