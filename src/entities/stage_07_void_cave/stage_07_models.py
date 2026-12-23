"""Data models for Stage 07 (Caverna do Vazio) — Fear & Hunger inspired survival RPG."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ItemData:
    """Static definition of a finite survival or tactical item."""

    id: str
    name: str
    description: str
    category: str = "consumable"
    hunger_restore: float = 0.0
    hp_restore: float = 0.0
    mind_restore: float = 0.0
    torch_duration: float = 0.0
    cures_bleeding: bool = False
    cures_infection: bool = False
    is_bait: bool = False
    is_trap: bool = False
    is_lucky_coin: bool = False
    usable_in_combat: bool = False
    usable_in_exploration: bool = True


@dataclass(frozen=True)
class EnemyAttackData:
    """Static definition of an enemy combat action tied to a body part."""

    id: str
    name: str
    damage: int
    source_part_id: str
    is_coin_flip: bool = False
    telegraph_text: str = ""
    inflicts_bleeding: bool = False
    inflicts_infection: bool = False
    cripples_limb: str | None = None
    coin_flip_lethal: bool = False
    coin_flip_damage: int = 0


@dataclass(frozen=True)
class BodyPartTemplate:
    """Static template for a targetable enemy body part."""

    id: str
    name: str
    max_hp: int
    hit_chance: float
    role: str
    disables_attack_ids: tuple[str, ...] = ()
    destroyed_label: str = "Destruída"


@dataclass
class BodyPartState:
    """Mutable runtime state for one targetable enemy body part."""

    id: str
    name: str
    max_hp: int
    hp: int
    hit_chance: float
    role: str
    disables_attack_ids: tuple[str, ...] = ()
    destroyed_label: str = "Destruída"

    @property
    def destroyed(self) -> bool:
        return self.hp <= 0

    def take_damage(self, amount: int) -> int:
        if amount <= 0 or self.destroyed:
            return 0
        before = self.hp
        self.hp = max(0, self.hp - amount)
        return before - self.hp


@dataclass(frozen=True)
class EnemyTemplate:
    """Static catalog template for a Stage 07 enemy."""

    id: str
    name: str
    description: str
    xp_reward: int
    speed: float
    aggro_radius: float
    bait_vulnerable: bool = False
    trap_vulnerable: bool = False
    dialogue_id: str | None = None
    parts: tuple[BodyPartTemplate, ...] = ()
    attacks: tuple[EnemyAttackData, ...] = ()
    sprite_key: str = ""


@dataclass
class EnemyState:
    """Mutable runtime state for an enemy instance on the map and in combat."""

    instance_id: str
    enemy_id: str
    name: str
    room_id: str
    x: float
    y: float
    speed: float
    parts: list[BodyPartState]
    attacks: list[EnemyAttackData] = field(default_factory=list)
    alive: bool = True
    pacified: bool = False
    distracted_pos: tuple[float, float] | None = None
    legs_severed_pre_combat: bool = False
    dialogue_id: str | None = None
    bait_vulnerable: bool = False
    trap_vulnerable: bool = False
    aggro_radius: float = 110.0
    sprite_key: str = ""
    patrol_points: list[tuple[float, float]] = field(default_factory=list)
    patrol_index: int = 0

    def get_part(self, part_id: str) -> BodyPartState | None:
        for part in self.parts:
            if part.id == part_id:
                return part
        return None

    def active_attacks(self) -> list[EnemyAttackData]:
        destroyed_part_ids = {part.id for part in self.parts if part.destroyed}
        disabled_attack_ids: set[str] = set()
        for part in self.parts:
            if part.destroyed:
                disabled_attack_ids.update(part.disables_attack_ids)

        return [
            attack
            for attack in self.attacks
            if attack.source_part_id not in destroyed_part_ids
            and attack.id not in disabled_attack_ids
        ]

    def is_defeated(self) -> bool:
        if not self.alive:
            return True
        for part in self.parts:
            if part.role in ("torso", "head") and part.destroyed:
                return True
        return all(part.destroyed for part in self.parts)


@dataclass
class PlayerSurvivalState:
    """Mutable survival, functional injury, and inventory state for Stage 07."""

    hp: float = 100.0
    max_hp: float = 100.0
    hunger: float = 100.0
    mind: float = 100.0
    torch_timer: float = 0.0
    bleeding: bool = False
    infected: bool = False
    infection_stage: int = 0
    right_arm_crippled: bool = False
    legs_crippled: bool = False
    inventory: dict[str, int] = field(default_factory=dict)
    xp: int = 0

    @property
    def torch_lit(self) -> bool:
        return self.torch_timer > 0.0

    @property
    def effective_max_hp(self) -> float:
        if self.hunger <= 25.0:
            return max(40.0, self.max_hp * 0.75)
        return self.max_hp

    def has_item(self, item_id: str, qty: int = 1) -> bool:
        return self.inventory.get(item_id, 0) >= qty

    def add_item(self, item_id: str, qty: int = 1) -> None:
        if qty <= 0:
            return
        self.inventory[item_id] = self.inventory.get(item_id, 0) + qty

    def consume_item(self, item_id: str, qty: int = 1) -> bool:
        if qty <= 0 or not self.has_item(item_id, qty):
            return False
        remaining = self.inventory[item_id] - qty
        if remaining <= 0:
            del self.inventory[item_id]
        else:
            self.inventory[item_id] = remaining
        return True


@dataclass
class PlacedTrap:
    """A Bear Trap (Armadilha de Garra) placed on the cave floor."""

    room_id: str
    x: float
    y: float
    armed: bool = True
    radius: float = 18.0


@dataclass
class DroppedBait:
    """A piece of food/bait dropped on the cave floor to distract beasts."""

    room_id: str
    x: float
    y: float
    item_id: str = "ration"
    active: bool = True
    attract_radius: float = 180.0


@dataclass
class MapPickup:
    """A finite item pickup placed on the floor of a room."""

    id: str
    room_id: str
    item_id: str
    quantity: int
    x: float
    y: float
    collected: bool = False


@dataclass
class RiskInteractable:
    """A high-risk map interactable (chest/altar) resolved via Coin Flip."""

    id: str
    room_id: str
    name: str
    description: str
    x: float
    y: float
    reward_items: dict[str, int] = field(default_factory=dict)
    fail_hp_damage: int = 22
    fail_inflicts_bleeding: bool = False
    fail_inflicts_infection: bool = False
    resolved: bool = False


@dataclass(frozen=True)
class RoomExit:
    """Doorway/corridor transition leading to another room."""

    target_room_id: str
    rect: tuple[int, int, int, int]
    spawn_x: float
    spawn_y: float
    label: str = ""


@dataclass(frozen=True)
class RoomEnemySpawn:
    """Declarative enemy spawn location inside a room."""

    instance_id: str
    enemy_id: str
    x: float
    y: float
    patrol_points: tuple[tuple[float, float], ...] = ()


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
    ambient_darkness: float = 0.75
    walls: tuple[tuple[int, int, int, int], ...] = ()
    exits: tuple[RoomExit, ...] = ()
    enemy_spawns: tuple[RoomEnemySpawn, ...] = ()
    pickups: tuple[MapPickup, ...] = ()
    risk_interactables: tuple[RiskInteractable, ...] = ()
    seal_altar: SealAltarData | None = None
    player_spawn: tuple[float, float] | None = None


@dataclass(frozen=True)
class DialogueChoice:
    """One player reply in a branching dialogue node."""

    id: str
    label: str
    next_node_id: str | None = None
    required_item_id: str | None = None
    consume_item: bool = False
    outcome: str = "continue"
    response_text: str = ""


@dataclass(frozen=True)
class DialogueNode:
    """One speaker turn in a branching dialogue tree."""

    id: str
    speaker: str
    text: str
    choices: tuple[DialogueChoice, ...] = ()


@dataclass(frozen=True)
class DialogueTree:
    """Branching dialogue encounter definition."""

    id: str
    start_node_id: str
    nodes: dict[str, DialogueNode]


@dataclass(frozen=True)
class MediaManifest:
    """Declarative mapping of logical asset keys to relative paths under assets/."""

    sprites: dict[str, str] = field(default_factory=dict)
    tiles: dict[str, str] = field(default_factory=dict)
    portraits: dict[str, str] = field(default_factory=dict)
    sfx: dict[str, str] = field(default_factory=dict)
    music: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Stage07Catalog:
    """Complete data-driven content catalog for Stage 07 (Caverna do Vazio)."""

    start_room_id: str
    rooms: dict[str, RoomData]
    enemies: dict[str, EnemyTemplate]
    items: dict[str, ItemData]
    dialogues: dict[str, DialogueTree]
    media: MediaManifest

    def create_enemy_state(self, spawn: RoomEnemySpawn, room_id: str) -> EnemyState:
        """Instantiates a mutable EnemyState from a declarative room spawn."""
        template = self.enemies[spawn.enemy_id]
        parts = [
            BodyPartState(
                id=part.id,
                name=part.name,
                max_hp=part.max_hp,
                hp=part.max_hp,
                hit_chance=part.hit_chance,
                role=part.role,
                disables_attack_ids=part.disables_attack_ids,
                destroyed_label=part.destroyed_label,
            )
            for part in template.parts
        ]
        return EnemyState(
            instance_id=spawn.instance_id,
            enemy_id=template.id,
            name=template.name,
            room_id=room_id,
            x=spawn.x,
            y=spawn.y,
            speed=template.speed,
            parts=parts,
            attacks=list(template.attacks),
            dialogue_id=template.dialogue_id,
            bait_vulnerable=template.bait_vulnerable,
            trap_vulnerable=template.trap_vulnerable,
            aggro_radius=template.aggro_radius,
            sprite_key=template.sprite_key,
            patrol_points=list(spawn.patrol_points),
        )
