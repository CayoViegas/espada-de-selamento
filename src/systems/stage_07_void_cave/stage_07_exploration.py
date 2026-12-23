"""Top-down exploration simulation for Stage 07 (Caverna do Vazio)."""
import copy
import math
from dataclasses import dataclass

from src.entities.stage_07_void_cave.stage_07_models import (
    DroppedBait,
    EnemyState,
    MapPickup,
    PlacedTrap,
    PlayerSurvivalState,
    RiskInteractable,
    RoomData,
    Stage07Catalog,
)


@dataclass(frozen=True)
class ExplorationEvent:
    """Structured event emitted by Stage07Exploration for scene/UI handling."""

    kind: str
    message: str = ""
    room_id: str = ""
    enemy: EnemyState | None = None
    pickup: MapPickup | None = None
    risk_interactable: RiskInteractable | None = None
    dialogue_id: str | None = None
    item_id: str | None = None


def _rects_overlap(
    ax: float,
    ay: float,
    aw: float,
    ah: float,
    bx: float,
    by: float,
    bw: float,
    bh: float,
) -> bool:
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by


def _distance(ax: float, ay: float, bx: float, by: float) -> float:
    return math.hypot(bx - ax, by - ay)


class Stage07Exploration:
    """Pure simulation of top-down movement, room transitions, traps, bait, and map interactions."""

    PLAYER_RADIUS: float = 10.0
    ENEMY_RADIUS: float = 12.0
    BASE_PLAYER_SPEED: float = 120.0
    LEGS_CRIPPLED_SPEED_MULT: float = 0.55
    INTERACT_RADIUS: float = 42.0
    DIALOGUE_INTERACT_RADIUS: float = 64.0
    DIALOGUE_PROXIMITY_RADIUS: float = 44.0
    TRAP_TORSO_DAMAGE: int = 15
    TRAP_SPEED_MULT: float = 0.25
    TRAP_MIN_SPEED: float = 12.0
    TRAP_STUN_DURATION: float = 4.0
    BAIT_DISTRACT_DURATION: float = 18.0
    RISK_FAIL_MIND_LOSS: float = 8.0

    def __init__(self, catalog: Stage07Catalog) -> None:
        self.catalog = catalog
        self.current_room_id: str = catalog.start_room_id
        self.player_x: float = 96.0
        self.player_y: float = 180.0
        self.player_facing: tuple[float, float] = (1.0, 0.0)
        self.seal_claimed: bool = False

        self.enemies_by_room: dict[str, list[EnemyState]] = {}
        self.pickups_by_room: dict[str, list[MapPickup]] = {}
        self.risk_interactables_by_room: dict[str, list[RiskInteractable]] = {}
        self.placed_traps: list[PlacedTrap] = []
        self.dropped_baits: list[DroppedBait] = []
        self._distracted_timers: dict[str, float] = {}
        self._dialogue_cooldowns: dict[str, float] = {}
        self._trap_stun_timers: dict[str, float] = {}

        self.reset()

    def reset(self) -> None:
        """Initializes or resets an exploration run without mutating Stage07Catalog."""
        self.current_room_id = self.catalog.start_room_id
        start_room = self.catalog.rooms[self.current_room_id]
        spawn = start_room.player_spawn or (96.0, 180.0)
        self.player_x = float(spawn[0])
        self.player_y = float(spawn[1])
        self.player_facing = (1.0, 0.0)
        self.seal_claimed = False

        self.enemies_by_room = {}
        self.pickups_by_room = {}
        self.risk_interactables_by_room = {}
        for room_id, room in self.catalog.rooms.items():
            self.enemies_by_room[room_id] = [
                self.catalog.create_enemy_state(sp, room_id)
                for sp in room.enemy_spawns
            ]
            self.pickups_by_room[room_id] = [
                copy.deepcopy(pickup) for pickup in room.pickups
            ]
            self.risk_interactables_by_room[room_id] = [
                copy.deepcopy(risk) for risk in room.risk_interactables
            ]

        self.placed_traps = []
        self.dropped_baits = []
        self._distracted_timers = {}
        self._dialogue_cooldowns = {}
        self._trap_stun_timers = {}

    @property
    def current_room(self) -> RoomData:
        return self.catalog.rooms[self.current_room_id]

    @property
    def current_enemies(self) -> list[EnemyState]:
        return self.enemies_by_room.get(self.current_room_id, [])

    @property
    def current_pickups(self) -> list[MapPickup]:
        return self.pickups_by_room.get(self.current_room_id, [])

    @property
    def current_risk_interactables(self) -> list[RiskInteractable]:
        return self.risk_interactables_by_room.get(self.current_room_id, [])

    @property
    def current_traps(self) -> list[PlacedTrap]:
        return [t for t in self.placed_traps if t.room_id == self.current_room_id]

    @property
    def current_baits(self) -> list[DroppedBait]:
        return [
            b
            for b in self.dropped_baits
            if b.room_id == self.current_room_id and b.active
        ]

    def transition_to_room(
        self, room_id: str, spawn_x: float, spawn_y: float
    ) -> ExplorationEvent:
        """Moves the player to another room at the specified spawn coordinates."""
        if room_id not in self.catalog.rooms:
            raise KeyError(f"Unknown room_id '{room_id}'.")
        self.current_room_id = room_id
        self.player_x = float(spawn_x)
        self.player_y = float(spawn_y)
        room = self.catalog.rooms[room_id]
        return ExplorationEvent(
            kind="room_changed",
            room_id=room_id,
            message=f"Você entrou em: {room.name}.",
        )

    def set_dialogue_cooldown(self, enemy_instance_id: str, seconds: float = 1.5) -> None:
        """Prevents immediate dialogue re-trigger right after retreating."""
        self._dialogue_cooldowns[enemy_instance_id] = max(0.0, seconds)

    def mark_enemy_defeated(self, enemy: EnemyState) -> None:
        """Marks an enemy defeated on the exploration map."""
        enemy.alive = False

    def _collides_with_walls(
        self, x: float, y: float, radius: float, room: RoomData
    ) -> bool:
        if x - radius < 0 or x + radius > room.width:
            return True
        if y - radius < 0 or y + radius > room.height:
            return True
        size = radius * 2.0
        left = x - radius
        top = y - radius
        for wx, wy, ww, wh in room.walls:
            if _rects_overlap(left, top, size, size, wx, wy, ww, wh):
                return True
        return False

    def _move_with_collision(
        self,
        x: float,
        y: float,
        dx: float,
        dy: float,
        radius: float,
        room: RoomData,
    ) -> tuple[float, float]:
        new_x = x
        new_y = y
        if dx != 0.0:
            candidate_x = x + dx
            if not self._collides_with_walls(candidate_x, y, radius, room):
                new_x = candidate_x
        if dy != 0.0:
            candidate_y = y + dy
            if not self._collides_with_walls(new_x, candidate_y, radius, room):
                new_y = candidate_y
        return new_x, new_y

    def _find_clear_floor_point(
        self, target_x: float, target_y: float, radius: float
    ) -> tuple[float, float]:
        room = self.current_room
        clamped_x = max(radius, min(room.width - radius, target_x))
        clamped_y = max(radius, min(room.height - radius, target_y))
        if not self._collides_with_walls(clamped_x, clamped_y, radius, room):
            return clamped_x, clamped_y

        for factor in (0.75, 0.5, 0.25):
            cand_x = self.player_x + (clamped_x - self.player_x) * factor
            cand_y = self.player_y + (clamped_y - self.player_y) * factor
            if not self._collides_with_walls(cand_x, cand_y, radius, room):
                return cand_x, cand_y
        return self.player_x, self.player_y

    def place_bear_trap(
        self,
        player: PlayerSurvivalState,
        x: float | None = None,
        y: float | None = None,
    ) -> ExplorationEvent:
        """Consumes 1 bear_trap and arms it on the floor of the current room."""
        if not player.has_item("bear_trap"):
            return ExplorationEvent(
                kind="info",
                room_id=self.current_room_id,
                message="Você não possui uma Armadilha de Garra.",
            )

        player.consume_item("bear_trap", 1)
        if x is None or y is None:
            tx = self.player_x + self.player_facing[0] * 22.0
            ty = self.player_y + self.player_facing[1] * 22.0
            tx, ty = self._find_clear_floor_point(tx, ty, 8.0)
        else:
            tx, ty = self._find_clear_floor_point(float(x), float(y), 8.0)

        self.placed_traps.append(
            PlacedTrap(room_id=self.current_room_id, x=tx, y=ty, armed=True)
        )
        return ExplorationEvent(
            kind="trap_placed",
            room_id=self.current_room_id,
            item_id="bear_trap",
            message="Armadilha de Garra armada no chão da caverna.",
        )

    def drop_bait(
        self,
        player: PlayerSurvivalState,
        item_id: str = "ration",
        x: float | None = None,
        y: float | None = None,
    ) -> ExplorationEvent:
        """Consumes 1 bait item and throws/drops it in the current room to lure beasts."""
        item = self.catalog.items.get(item_id)
        if item is None or not item.is_bait:
            return ExplorationEvent(
                kind="info",
                room_id=self.current_room_id,
                message="Este item não pode ser usado como isca.",
            )
        if not player.has_item(item_id):
            return ExplorationEvent(
                kind="info",
                room_id=self.current_room_id,
                message=f"Você não possui {item.name} para usar como isca.",
            )

        player.consume_item(item_id, 1)
        if x is None or y is None:
            bx = self.player_x + self.player_facing[0] * 56.0
            by = self.player_y + self.player_facing[1] * 56.0
            bx, by = self._find_clear_floor_point(bx, by, 6.0)
        else:
            bx, by = self._find_clear_floor_point(float(x), float(y), 6.0)

        self.dropped_baits.append(
            DroppedBait(
                room_id=self.current_room_id,
                x=bx,
                y=by,
                item_id=item_id,
                active=True,
            )
        )
        return ExplorationEvent(
            kind="bait_dropped",
            room_id=self.current_room_id,
            item_id=item_id,
            message=f"Você arremessou {item.name} como isca.",
        )

    def interact(self, player: PlayerSurvivalState) -> list[ExplorationEvent]:
        """Interacts with the nearest pickup, seal altar, risk chest, or dialogue NPC."""
        events: list[ExplorationEvent] = []

        # 1. Pickups
        nearest_pickup: MapPickup | None = None
        nearest_dist = self.INTERACT_RADIUS
        for pickup in self.current_pickups:
            if pickup.collected:
                continue
            dist = _distance(self.player_x, self.player_y, pickup.x, pickup.y)
            if dist <= nearest_dist:
                nearest_dist = dist
                nearest_pickup = pickup

        if nearest_pickup is not None:
            nearest_pickup.collected = True
            player.add_item(nearest_pickup.item_id, nearest_pickup.quantity)
            item_data = self.catalog.items.get(nearest_pickup.item_id)
            item_name = item_data.name if item_data is not None else nearest_pickup.item_id
            events.append(
                ExplorationEvent(
                    kind="pickup_collected",
                    room_id=self.current_room_id,
                    pickup=nearest_pickup,
                    item_id=nearest_pickup.item_id,
                    message=f"Coletado: {item_name} (x{nearest_pickup.quantity}).",
                )
            )
            return events

        # 2. Seal Altar
        altar = self.current_room.seal_altar
        if altar is not None:
            if _distance(self.player_x, self.player_y, altar.x, altar.y) <= self.INTERACT_RADIUS:
                self.seal_claimed = True
                events.append(
                    ExplorationEvent(
                        kind="seal_claimed",
                        room_id=self.current_room_id,
                        message="A Espada de Selamento absorveu o 7º Selo Cósmico!",
                    )
                )
                return events

        # 3. Risk Interactable (Coin Flip)
        for risk in self.current_risk_interactables:
            if risk.resolved:
                continue
            if _distance(self.player_x, self.player_y, risk.x, risk.y) <= self.INTERACT_RADIUS:
                events.append(
                    ExplorationEvent(
                        kind="risk_coin_flip_requested",
                        room_id=self.current_room_id,
                        risk_interactable=risk,
                        message=f"{risk.name}: arrisque um Cara ou Coroa!",
                    )
                )
                return events

        # 4. Intelligent NPC / Dialogue Enemy
        for enemy in self.current_enemies:
            if not enemy.alive or enemy.pacified or enemy.dialogue_id is None:
                continue
            if (
                _distance(self.player_x, self.player_y, enemy.x, enemy.y)
                <= self.DIALOGUE_INTERACT_RADIUS
            ):
                events.append(
                    ExplorationEvent(
                        kind="dialogue_requested",
                        room_id=self.current_room_id,
                        enemy=enemy,
                        dialogue_id=enemy.dialogue_id,
                        message=f"{enemy.name} observa você em silêncio.",
                    )
                )
                return events

        return events

    def resolve_risk_interactable(
        self,
        risk: RiskInteractable,
        won: bool,
        player: PlayerSurvivalState,
    ) -> ExplorationEvent:
        """Applies the reward or penalty of a Risk Altar/Chest Coin Flip."""
        if risk.resolved:
            return ExplorationEvent(
                kind="info",
                room_id=self.current_room_id,
                risk_interactable=risk,
                message=f"{risk.name} já foi aberto.",
            )

        risk.resolved = True
        if won:
            granted_names: list[str] = []
            for item_id, qty in risk.reward_items.items():
                player.add_item(item_id, qty)
                item_data = self.catalog.items.get(item_id)
                name = item_data.name if item_data is not None else item_id
                granted_names.append(f"{name} x{qty}")
            loot_str = ", ".join(granted_names) if granted_names else "suprimentos"
            return ExplorationEvent(
                kind="risk_resolved",
                room_id=self.current_room_id,
                risk_interactable=risk,
                message=f"Sorte! Você obteve: {loot_str}.",
            )

        player.hp = max(0.0, player.hp - float(risk.fail_hp_damage))
        player.mind = max(0.0, player.mind - self.RISK_FAIL_MIND_LOSS)
        afflictions: list[str] = [f"-{risk.fail_hp_damage} HP"]
        if risk.fail_inflicts_bleeding:
            player.bleeding = True
            afflictions.append("Sangramento")
        if risk.fail_inflicts_infection:
            player.infected = True
            player.infection_stage = max(1, player.infection_stage)
            afflictions.append("Corrupção do Vazio")
        return ExplorationEvent(
            kind="risk_resolved",
            room_id=self.current_room_id,
            risk_interactable=risk,
            message=f"Armadilha rúnica disparou! ({', '.join(afflictions)})",
        )

    def get_nearby_prompt(self, player: PlayerSurvivalState) -> str | None:
        """Returns a short Portuguese interaction prompt for the HUD when near an object."""
        del player  # Reserved for item-conditional prompts in future expansion.
        for pickup in self.current_pickups:
            if not pickup.collected and (
                _distance(self.player_x, self.player_y, pickup.x, pickup.y)
                <= self.INTERACT_RADIUS
            ):
                item = self.catalog.items.get(pickup.item_id)
                name = item.name if item is not None else pickup.item_id
                return f"[E] Pegar {name} (x{pickup.quantity})"

        altar = self.current_room.seal_altar
        if altar is not None and (
            _distance(self.player_x, self.player_y, altar.x, altar.y)
            <= self.INTERACT_RADIUS
        ):
            return f"[E] Reivindicar {altar.name}"

        for risk in self.current_risk_interactables:
            if not risk.resolved and (
                _distance(self.player_x, self.player_y, risk.x, risk.y)
                <= self.INTERACT_RADIUS
            ):
                return f"[E] Examinar {risk.name} (Cara ou Coroa)"

        for enemy in self.current_enemies:
            if (
                enemy.alive
                and not enemy.pacified
                and enemy.dialogue_id is not None
                and _distance(self.player_x, self.player_y, enemy.x, enemy.y)
                <= self.DIALOGUE_INTERACT_RADIUS
            ):
                return f"[E] Falar com {enemy.name}"

        return None

    def _trigger_trap_on_enemy(
        self, trap: PlacedTrap, enemy: EnemyState
    ) -> ExplorationEvent:
        trap.armed = False
        enemy.legs_severed_pre_combat = True

        legs_part = enemy.get_part("legs")
        if legs_part is None:
            legs_part = next((p for p in enemy.parts if p.role == "legs"), None)
        if legs_part is not None:
            legs_part.hp = 0

        torso_part = enemy.get_part("torso")
        if torso_part is None:
            torso_part = next((p for p in enemy.parts if p.role == "torso"), None)
        if torso_part is not None:
            torso_part.take_damage(self.TRAP_TORSO_DAMAGE)

        enemy.speed = max(self.TRAP_MIN_SPEED, enemy.speed * self.TRAP_SPEED_MULT)
        self._trap_stun_timers[enemy.instance_id] = self.TRAP_STUN_DURATION
        return ExplorationEvent(
            kind="trap_triggered",
            room_id=self.current_room_id,
            enemy=enemy,
            message=f"CRACK! A Armadilha de Garra decepou as pernas de {enemy.name}!",
        )

    def _step_enemy_toward(
        self,
        enemy: EnemyState,
        target_x: float,
        target_y: float,
        speed: float,
        dt: float,
        room: RoomData,
    ) -> None:
        dx = target_x - enemy.x
        dy = target_y - enemy.y
        dist = math.hypot(dx, dy)
        if dist <= 1e-3:
            return
        step = min(dist, speed * dt)
        vx = (dx / dist) * step
        vy = (dy / dist) * step
        enemy.x, enemy.y = self._move_with_collision(
            enemy.x, enemy.y, vx, vy, self.ENEMY_RADIUS, room
        )

    def _update_enemies(
        self, dt: float, room: RoomData
    ) -> list[ExplorationEvent]:
        events: list[ExplorationEvent] = []
        active_baits = self.current_baits
        armed_traps = [t for t in self.current_traps if t.armed]

        for instance_id in list(self._dialogue_cooldowns.keys()):
            remaining = self._dialogue_cooldowns[instance_id] - dt
            if remaining <= 0.0:
                del self._dialogue_cooldowns[instance_id]
            else:
                self._dialogue_cooldowns[instance_id] = remaining

        for enemy in self.current_enemies:
            if not enemy.alive or enemy.pacified:
                continue

            # 1. Check bait attraction for bait-vulnerable enemies
            if enemy.bait_vulnerable and active_baits:
                nearest_bait: DroppedBait | None = None
                nearest_dist = float("inf")
                for bait in active_baits:
                    d = _distance(enemy.x, enemy.y, bait.x, bait.y)
                    if d <= bait.attract_radius and d < nearest_dist:
                        nearest_dist = d
                        nearest_bait = bait

                if nearest_bait is not None:
                    bait_pos = (nearest_bait.x, nearest_bait.y)
                    if enemy.distracted_pos != bait_pos:
                        enemy.distracted_pos = bait_pos
                        self._distracted_timers[enemy.instance_id] = (
                            self.BAIT_DISTRACT_DURATION
                        )
                        events.append(
                            ExplorationEvent(
                                kind="enemy_distracted",
                                room_id=self.current_room_id,
                                enemy=enemy,
                                message=f"{enemy.name} farejou a isca e se afastou da passagem!",
                            )
                        )

            # 2. If currently distracted, move to bait and feed instead of chasing player
            if enemy.distracted_pos is not None:
                bx, by = enemy.distracted_pos
                if _distance(enemy.x, enemy.y, bx, by) > 8.0:
                    self._step_enemy_toward(enemy, bx, by, enemy.speed, dt, room)
                remaining = self._distracted_timers.get(enemy.instance_id, 0.0) - dt
                if remaining <= 0.0:
                    enemy.distracted_pos = None
                    self._distracted_timers.pop(enemy.instance_id, None)
                    for bait in active_baits:
                        if (bait.x, bait.y) == (bx, by):
                            bait.active = False
                else:
                    self._distracted_timers[enemy.instance_id] = remaining
                continue

            # 3. Intelligent dialogue enemy does not auto-chase into combat
            dist_to_player = _distance(enemy.x, enemy.y, self.player_x, self.player_y)
            if enemy.dialogue_id is not None:
                if (
                    dist_to_player <= self.DIALOGUE_PROXIMITY_RADIUS
                    and enemy.instance_id not in self._dialogue_cooldowns
                ):
                    self.set_dialogue_cooldown(enemy.instance_id, 1.5)
                    events.append(
                        ExplorationEvent(
                            kind="dialogue_requested",
                            room_id=self.current_room_id,
                            enemy=enemy,
                            dialogue_id=enemy.dialogue_id,
                            message=f"{enemy.name} bloqueia a passagem.",
                        )
                    )
                continue

            # 4. Aggressive enemy pursuit or patrol (unless briefly stunned by trap)
            stun_remaining = self._trap_stun_timers.get(enemy.instance_id, 0.0)
            if stun_remaining > 0.0:
                stun_remaining -= dt
                if stun_remaining <= 0.0:
                    self._trap_stun_timers.pop(enemy.instance_id, None)
                else:
                    self._trap_stun_timers[enemy.instance_id] = stun_remaining
            elif dist_to_player <= enemy.aggro_radius:
                self._step_enemy_toward(
                    enemy, self.player_x, self.player_y, enemy.speed, dt, room
                )
            elif enemy.patrol_points:
                tx, ty = enemy.patrol_points[enemy.patrol_index]
                self._step_enemy_toward(enemy, tx, ty, enemy.speed * 0.65, dt, room)
                if _distance(enemy.x, enemy.y, tx, ty) <= 6.0:
                    enemy.patrol_index = (enemy.patrol_index + 1) % len(
                        enemy.patrol_points
                    )

            # 5. Check armed Bear Traps
            if enemy.trap_vulnerable:
                for trap in armed_traps:
                    if not trap.armed:
                        continue
                    if (
                        _distance(enemy.x, enemy.y, trap.x, trap.y)
                        <= trap.radius + self.ENEMY_RADIUS
                    ):
                        events.append(self._trigger_trap_on_enemy(trap, enemy))
                        break

            # 6. Check combat contact with player
            if (
                _distance(enemy.x, enemy.y, self.player_x, self.player_y)
                <= self.PLAYER_RADIUS + self.ENEMY_RADIUS
            ):
                events.append(
                    ExplorationEvent(
                        kind="combat_triggered",
                        room_id=self.current_room_id,
                        enemy=enemy,
                        message=f"{enemy.name} interceptou você!",
                    )
                )

        return events

    def update(
        self,
        dt: float,
        move_x: float,
        move_y: float,
        player: PlayerSurvivalState,
    ) -> list[ExplorationEvent]:
        """Advances player movement, room transitions, enemy AI, traps, and baits."""
        if dt <= 0.0:
            return []

        events: list[ExplorationEvent] = []
        room = self.current_room

        mag = math.hypot(move_x, move_y)
        if mag > 0.0:
            nx = move_x / mag
            ny = move_y / mag
            self.player_facing = (nx, ny)
            speed = self.BASE_PLAYER_SPEED
            if player.legs_crippled:
                speed *= self.LEGS_CRIPPLED_SPEED_MULT
            self.player_x, self.player_y = self._move_with_collision(
                self.player_x,
                self.player_y,
                nx * speed * dt,
                ny * speed * dt,
                self.PLAYER_RADIUS,
                room,
            )

        # Check room exits
        p_size = self.PLAYER_RADIUS * 2.0
        p_left = self.player_x - self.PLAYER_RADIUS
        p_top = self.player_y - self.PLAYER_RADIUS
        for room_exit in room.exits:
            ex, ey, ew, eh = room_exit.rect
            if _rects_overlap(p_left, p_top, p_size, p_size, ex, ey, ew, eh):
                events.append(
                    self.transition_to_room(
                        room_exit.target_room_id,
                        room_exit.spawn_x,
                        room_exit.spawn_y,
                    )
                )
                return events

        events.extend(self._update_enemies(dt, room))
        return events
