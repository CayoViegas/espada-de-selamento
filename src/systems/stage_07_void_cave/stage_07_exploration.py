"""Top-down 5-room exploration, contact advantage, auto-win, drops & backpack for Stage 07."""
import copy
import heapq
import math
import random
from dataclasses import dataclass

from src.entities.stage_07_void_cave.stage_07_models import (
    ECCENTRIC_STATUS_ID,
    ECCENTRIC_STATUS_NAME,
    CaveInscription,
    EnemyState,
    MapPickup,
    PlayerState,
    RoomData,
    Stage07Catalog,
)
from src.systems.stage_07_void_cave.stage_07_combat import roll_enemy_drop
from src.systems.stage_07_void_cave.stage_07_survival import (
    cure_eccentric_status,
    inflict_eccentric_status,
    is_movement_inverted,
)


@dataclass
class PendingItemOffer:
    """Represents a pickup or enemy drop awaiting swap/decline when backpack is full."""

    item_id: str
    source: str  # "pickup" | "drop"
    pickup: MapPickup | None = None


@dataclass(frozen=True)
class ExplorationEvent:
    """Structured event emitted by Stage07Exploration for scene/UI handling."""

    kind: str
    message: str = ""
    room_id: str = ""
    enemy: EnemyState | None = None
    advantage: str = "neutral"
    pickup: MapPickup | None = None
    inscription: CaveInscription | None = None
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


def _normalize(vx: float, vy: float, default: tuple[float, float] = (1.0, 0.0)) -> tuple[float, float]:
    mag = math.hypot(vx, vy)
    if mag <= 1e-6:
        return default
    return vx / mag, vy / mag


def _rotate_facing_toward(
    fx: float, fy: float, tx: float, ty: float, max_angle: float
) -> tuple[float, float]:
    """Rotates unit vector (fx, fy) toward (tx, ty) by at most max_angle radians."""
    cur_angle = math.atan2(fy, fx)
    tgt_angle = math.atan2(ty, tx)
    diff = (tgt_angle - cur_angle + math.pi) % (2.0 * math.pi) - math.pi
    if abs(diff) <= max_angle:
        return tx, ty
    new_angle = cur_angle + (max_angle if diff > 0.0 else -max_angle)
    return math.cos(new_angle), math.sin(new_angle)


def determine_strike_advantage(
    player_x: float,
    player_y: float,
    enemy: EnemyState,
    front_cone_cos: float = 0.45,
) -> str:
    """Persona-style strike initiative: side/back -> player_advantage; front or boss -> neutral."""
    if enemy.is_boss:
        return "neutral"
    ex, ey = _normalize(player_x - enemy.x, player_y - enemy.y, default=(0.0, 1.0))
    efx, efy = _normalize(enemy.facing_x, enemy.facing_y, default=(0.0, 1.0))
    enemy_dot = ex * efx + ey * efy
    if enemy_dot >= front_cone_cos:
        return "neutral"
    return "player_advantage"


def determine_contact_advantage(
    player_x: float,
    player_y: float,
    player_facing: tuple[float, float],
    enemy: EnemyState,
) -> str:
    """Determines player_advantage (back attack), enemy_advantage (ambush), or neutral."""
    if enemy.is_boss:
        return "neutral"
    ex, ey = _normalize(player_x - enemy.x, player_y - enemy.y, default=(0.0, 1.0))
    efx, efy = _normalize(enemy.facing_x, enemy.facing_y, default=(0.0, 1.0))
    enemy_dot = ex * efx + ey * efy
    if enemy_dot < -0.35:
        return "player_advantage"

    pfx, pfy = _normalize(player_facing[0], player_facing[1], default=(1.0, 0.0))
    player_dot = (-ex) * pfx + (-ey) * pfy
    if player_dot < -0.35:
        return "enemy_advantage"

    return "neutral"


class Stage07Exploration:
    """Pure simulation of 5-room top-down exploration, visible enemies, auto-win, and backpack."""

    PLAYER_RADIUS: float = 10.0
    ENEMY_RADIUS: float = 12.0
    BASE_PLAYER_SPEED: float = 125.0
    INTERACT_RADIUS: float = 42.0
    STATUS_DISSIPATION_SECONDS: float = 12.0
    STRIKE_DURATION: float = 0.18
    STRIKE_COOLDOWN: float = 0.38
    STRIKE_RANGE: float = 34.0
    STRIKE_HALF_CONE_COS: float = 0.35
    ENEMY_ALERT_DELAY: float = 0.35
    DETOUR_CLEARANCE: float = 1.0

    def __init__(
        self,
        catalog: Stage07Catalog,
        rng: random.Random | None = None,
    ) -> None:
        self.catalog = catalog
        self.rng = rng if rng is not None else random.Random()
        self.current_room_id: str = catalog.start_room_id
        self.player_x: float = 96.0
        self.player_y: float = 180.0
        self.player_facing: tuple[float, float] = (1.0, 0.0)
        self.strike_timer: float = 0.0
        self.strike_cooldown: float = 0.0
        self.strike_facing: tuple[float, float] = (1.0, 0.0)
        self.seal_claimed: bool = False
        self.pending_item_offer: PendingItemOffer | None = None

        self.enemies_by_room: dict[str, list[EnemyState]] = {}
        self.pickups_by_room: dict[str, list[MapPickup]] = {}
        self.inscriptions_by_room: dict[str, list[CaveInscription]] = {}
        self._status_dissipation_timer: float = 0.0

        self.reset()

    def reset(self) -> None:
        """Initializes or resets an exploration run without mutating Stage07Catalog."""
        self.current_room_id = self.catalog.start_room_id
        start_room = self.catalog.rooms[self.current_room_id]
        spawn = start_room.player_spawn or (96.0, 180.0)
        self.player_x = float(spawn[0])
        self.player_y = float(spawn[1])
        self.player_facing = (1.0, 0.0)
        self.strike_timer = 0.0
        self.strike_cooldown = 0.0
        self.strike_facing = (1.0, 0.0)
        self.seal_claimed = False
        self.pending_item_offer = None
        self._status_dissipation_timer = 0.0

        self.enemies_by_room = {}
        self.pickups_by_room = {}
        self.inscriptions_by_room = {}
        for room_id, room in self.catalog.rooms.items():
            self.enemies_by_room[room_id] = [
                self.catalog.create_enemy_state(sp, room_id)
                for sp in room.enemy_spawns
            ]
            self.pickups_by_room[room_id] = [
                copy.deepcopy(pickup) for pickup in room.pickups
            ]
            self.inscriptions_by_room[room_id] = [
                copy.deepcopy(ins) for ins in room.inscriptions
            ]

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
    def current_inscriptions(self) -> list[CaveInscription]:
        return self.inscriptions_by_room.get(self.current_room_id, [])

    @property
    def is_striking(self) -> bool:
        return self.strike_timer > 0.0

    def trigger_player_strike(self, player: PlayerState) -> list[ExplorationEvent]:
        """Performs a short Persona-style overworld sword arc in front of the player."""
        if self.strike_cooldown > 0.0 or self.strike_timer > 0.0:
            return []

        self.strike_timer = self.STRIKE_DURATION
        self.strike_cooldown = self.STRIKE_COOLDOWN
        self.strike_facing = _normalize(
            self.player_facing[0], self.player_facing[1], default=(1.0, 0.0)
        )
        events = [
            ExplorationEvent(
                kind="player_strike",
                room_id=self.current_room_id,
            )
        ]
        events.extend(self._check_strike_hits(player))
        return events

    def _is_enemy_in_strike_arc(self, enemy: EnemyState) -> bool:
        dx = enemy.x - self.player_x
        dy = enemy.y - self.player_y
        dist = math.hypot(dx, dy)
        if dist > self.STRIKE_RANGE + self.ENEMY_RADIUS:
            return False
        if dist <= self.ENEMY_RADIUS:
            return True
        nx, ny = dx / dist, dy / dist
        sfx, sfy = self.strike_facing
        return (nx * sfx + ny * sfy) >= self.STRIKE_HALF_CONE_COS

    def _check_strike_hits(self, player: PlayerState) -> list[ExplorationEvent]:
        events: list[ExplorationEvent] = []
        for enemy in self.current_enemies:
            if not enemy.alive:
                continue
            if self._is_enemy_in_strike_arc(enemy):
                advantage = determine_strike_advantage(
                    self.player_x, self.player_y, enemy
                )
                events.extend(
                    self._resolve_enemy_encounter(
                        enemy, player, advantage=advantage, from_strike=True
                    )
                )
                if any(e.kind == "combat_triggered" for e in events):
                    return events
        return events

    def transition_to_room(
        self, room_id: str, spawn_x: float, spawn_y: float
    ) -> ExplorationEvent:
        """Moves the player to another connected room at the specified spawn coordinates."""
        if room_id not in self.catalog.rooms:
            raise KeyError(f"Unknown room_id '{room_id}'.")
        self.current_room_id = room_id
        self.player_x = float(spawn_x)
        self.player_y = float(spawn_y)
        self.strike_timer = 0.0
        room = self.catalog.rooms[room_id]
        return ExplorationEvent(
            kind="room_changed",
            room_id=room_id,
            message=f"Você entrou em: {room.name}.",
        )

    def mark_enemy_defeated(self, enemy: EnemyState) -> None:
        """Marks an enemy defeated on the overworld map."""
        enemy.alive = False
        enemy.hp = 0

    def is_boss_alive_in_current_room(self) -> bool:
        return any(e.is_boss and e.alive for e in self.current_enemies)

    def _check_boss_room_entry(self) -> ExplorationEvent | None:
        """Emits boss_intro_triggered when entering a room with a living boss."""
        for enemy in self.current_enemies:
            if enemy.is_boss and enemy.alive:
                return ExplorationEvent(
                    kind="boss_intro_triggered",
                    room_id=self.current_room_id,
                    enemy=enemy,
                    advantage="neutral",
                    dialogue_id="boss_intro_dialogue",
                    message=f"{enemy.name} bloqueia a Câmara do Selo!",
                )
        return None

    def offer_item(
        self,
        player: PlayerState,
        item_id: str,
        source: str = "pickup",
        pickup: MapPickup | None = None,
    ) -> ExplorationEvent:
        """Adds an item to the 6-slot backpack or opens a full-bag swap/decline offer."""
        item = self.catalog.items.get(item_id)
        item_name = item.name if item is not None else item_id

        if not player.is_backpack_full():
            player.add_item(item_id)
            if pickup is not None:
                pickup.collected = True
            kind = "pickup_collected" if source == "pickup" else "item_dropped"
            verb = "Coletado" if source == "pickup" else "Drop recebido"
            return ExplorationEvent(
                kind=kind,
                room_id=self.current_room_id,
                pickup=pickup,
                item_id=item_id,
                message=f"{verb}: {item_name}.",
            )

        self.pending_item_offer = PendingItemOffer(
            item_id=item_id,
            source=source,
            pickup=pickup,
        )
        return ExplorationEvent(
            kind="backpack_full",
            room_id=self.current_room_id,
            pickup=pickup,
            item_id=item_id,
            message=(
                f"Mochila cheia ({player.backpack_capacity}/{player.backpack_capacity})! "
                f"Escolha um item para trocar por {item_name} ou recuse."
            ),
        )

    def resolve_pending_item_swap(
        self, player: PlayerState, slot_index: int
    ) -> ExplorationEvent:
        """Swaps the pending item into the chosen backpack slot."""
        offer = self.pending_item_offer
        if offer is None:
            return ExplorationEvent(
                kind="info",
                room_id=self.current_room_id,
                message="Nenhum item pendente para troca.",
            )

        discarded_id = player.replace_item_at(slot_index, offer.item_id)
        if discarded_id is None:
            return ExplorationEvent(
                kind="info",
                room_id=self.current_room_id,
                message="Espaço de mochila inválido.",
            )

        if offer.pickup is not None:
            offer.pickup.collected = True
        self.pending_item_offer = None

        new_item = self.catalog.items.get(offer.item_id)
        old_item = self.catalog.items.get(discarded_id)
        new_name = new_item.name if new_item is not None else offer.item_id
        old_name = old_item.name if old_item is not None else discarded_id
        kind = "pickup_collected" if offer.source == "pickup" else "item_dropped"
        return ExplorationEvent(
            kind=kind,
            room_id=self.current_room_id,
            pickup=offer.pickup,
            item_id=offer.item_id,
            message=f"Trocou {old_name} por {new_name}.",
        )

    def decline_pending_item(self) -> ExplorationEvent:
        """Declines the pending item without silently losing anything in the backpack."""
        offer = self.pending_item_offer
        self.pending_item_offer = None
        if offer is None:
            return ExplorationEvent(
                kind="info",
                room_id=self.current_room_id,
                message="Nenhum item pendente.",
            )
        item = self.catalog.items.get(offer.item_id)
        item_name = item.name if item is not None else offer.item_id
        return ExplorationEvent(
            kind="info",
            room_id=self.current_room_id,
            item_id=offer.item_id,
            message=f"Você deixou {item_name} para trás.",
        )

    def discard_backpack_item(
        self, player: PlayerState, slot_index: int
    ) -> ExplorationEvent:
        """Discards one item from the player's backpack to free a slot."""
        removed_id = player.remove_item_at(slot_index)
        if removed_id is None:
            return ExplorationEvent(
                kind="info",
                room_id=self.current_room_id,
                message="Espaço da mochila vazio.",
            )
        item = self.catalog.items.get(removed_id)
        item_name = item.name if item is not None else removed_id
        return ExplorationEvent(
            kind="info",
            room_id=self.current_room_id,
            item_id=removed_id,
            message=f"Descartado da mochila: {item_name}.",
        )

    def interact(self, player: PlayerState) -> list[ExplorationEvent]:
        """Interacts with the nearest pickup, cave inscription, or Seal Altar."""
        # 1. Floor pickups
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
            return [
                self.offer_item(
                    player,
                    nearest_pickup.item_id,
                    source="pickup",
                    pickup=nearest_pickup,
                )
            ]

        # 2. Interactive cave inscriptions (e.g., Sala 4 Prece hint)
        for ins in self.current_inscriptions:
            if _distance(self.player_x, self.player_y, ins.x, ins.y) <= self.INTERACT_RADIUS:
                ins.read = True
                return [
                    ExplorationEvent(
                        kind="inscription_read",
                        room_id=self.current_room_id,
                        inscription=ins,
                        dialogue_id=ins.dialogue_id,
                        message=f"Você examina: {ins.title}.",
                    )
                ]

        # 3. Final Seal Altar (requires boss defeated)
        altar = self.current_room.seal_altar
        if altar is not None and (
            _distance(self.player_x, self.player_y, altar.x, altar.y)
            <= self.INTERACT_RADIUS
        ):
            if self.is_boss_alive_in_current_room():
                return [
                    ExplorationEvent(
                        kind="info",
                        room_id=self.current_room_id,
                        message="O Soberano do Vazio ainda guarda o Altar do 7º Selo!",
                    )
                ]
            self.seal_claimed = True
            return [
                ExplorationEvent(
                    kind="seal_claimed",
                    room_id=self.current_room_id,
                    message="A Espada de Selamento absorveu o 7º Selo Cósmico!",
                )
            ]

        return []

    def get_nearby_prompt(self, player: PlayerState) -> str | None:
        """Returns a short Portuguese [E] interaction prompt when near an object."""
        del player
        for pickup in self.current_pickups:
            if not pickup.collected and (
                _distance(self.player_x, self.player_y, pickup.x, pickup.y)
                <= self.INTERACT_RADIUS
            ):
                item = self.catalog.items.get(pickup.item_id)
                name = item.name if item is not None else pickup.item_id
                return f"[E] Pegar {name}"

        for ins in self.current_inscriptions:
            if _distance(self.player_x, self.player_y, ins.x, ins.y) <= self.INTERACT_RADIUS:
                return f"[E] Ler {ins.title}"

        altar = self.current_room.seal_altar
        if altar is not None and (
            _distance(self.player_x, self.player_y, altar.x, altar.y)
            <= self.INTERACT_RADIUS
        ):
            if self.is_boss_alive_in_current_room():
                return "Derrote o Soberano do Vazio para liberar o Altar"
            return f"[E] Reivindicar {altar.name}"

        return None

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
        nx, ny = dx / dist, dy / dist
        enemy.facing_x = nx
        enemy.facing_y = ny
        step = min(dist, speed * dt)
        # Facing (and so vision) keeps pointing at the target during a detour.
        waypoint = self._next_waypoint(enemy, (target_x, target_y), room)
        if waypoint is not None:
            wx, wy = waypoint[0] - enemy.x, waypoint[1] - enemy.y
            nx, ny = _normalize(wx, wy)
            step = min(step, math.hypot(wx, wy))
        enemy.x, enemy.y = self._move_with_collision(
            enemy.x, enemy.y, nx * step, ny * step, self.ENEMY_RADIUS, room
        )

    def _is_path_clear(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        radius: float,
        room: RoomData,
    ) -> bool:
        """True if a body of `radius` can slide in a straight line from start to end."""
        x, y = start
        dx, dy = end[0] - x, end[1] - y
        for wx, wy, ww, wh in room.walls:
            # Slab test against the wall grown by the radius; grazing an edge is free.
            enter, leave = 0.0, 1.0
            for pos, delta, low, high in (
                (x, dx, wx - radius, wx + ww + radius),
                (y, dy, wy - radius, wy + wh + radius),
            ):
                if delta == 0.0:
                    if not low < pos < high:
                        break
                    continue
                near, far = sorted(((low - pos) / delta, (high - pos) / delta))
                enter, leave = max(enter, near), min(leave, far)
            else:
                if enter < leave:
                    return False
        return True

    def _next_waypoint(
        self, enemy: EnemyState, target: tuple[float, float], room: RoomData
    ) -> tuple[float, float] | None:
        """First corner of the shortest way around the walls; None if no detour applies."""
        radius = self.ENEMY_RADIUS
        start = (enemy.x, enemy.y)
        goal = target
        # The player is smaller than enemies and may stand closer to a wall than they can.
        for wx, wy, ww, wh in room.walls:
            left, right = wx - radius, wx + ww + radius
            top, bottom = wy - radius, wy + wh + radius
            gx, gy = goal
            if left < gx < right and top < gy < bottom:
                goal = min(
                    ((left, gy), (right, gy), (gx, top), (gx, bottom)),
                    key=lambda p: _distance(gx, gy, *p),
                )
        if self._is_path_clear(start, goal, radius, room):
            return None

        grow = radius + self.DETOUR_CLEARANCE
        nodes = [goal] + [
            (cx, cy)
            for wx, wy, ww, wh in room.walls
            for cx in (wx - grow, wx + ww + grow)
            for cy in (wy - grow, wy + wh + grow)
            if not self._collides_with_walls(cx, cy, radius, room)
        ]
        # Dijkstra over the visibility graph: (distance, position, first waypoint).
        queue: list[tuple[float, tuple[float, float], tuple[float, float] | None]] = [
            (0.0, start, None)
        ]
        visited: set[tuple[float, float]] = set()
        while queue:
            travelled, node, first = heapq.heappop(queue)
            if node == goal:
                return first
            if node in visited:
                continue
            visited.add(node)
            for other in nodes:
                if other in visited or not self._is_path_clear(node, other, radius, room):
                    continue
                # A corner the enemy is already standing on is not a waypoint.
                waypoint = first
                if waypoint is None and _distance(*start, *other) > 0.5:
                    waypoint = other
                heapq.heappush(
                    queue, (travelled + _distance(*node, *other), other, waypoint)
                )
        return None

    def _update_hazards(
        self, dt: float, room: RoomData, player: PlayerState
    ) -> list[ExplorationEvent]:
        events: list[ExplorationEvent] = []
        p_size = self.PLAYER_RADIUS * 2.0
        p_left = self.player_x - self.PLAYER_RADIUS
        p_top = self.player_y - self.PLAYER_RADIUS

        inside_hazard = False
        for hazard in room.hazards:
            hx, hy, hw, hh = hazard.rect
            if _rects_overlap(p_left, p_top, p_size, p_size, hx, hy, hw, hh):
                inside_hazard = True
                self._status_dissipation_timer = self.STATUS_DISSIPATION_SECONDS
                msg = inflict_eccentric_status(player, hazard.status_id)
                if msg is not None:
                    events.append(
                        ExplorationEvent(
                            kind="status_inflicted",
                            room_id=self.current_room_id,
                            message=hazard.message or msg,
                        )
                    )

        if player.status == ECCENTRIC_STATUS_ID and not inside_hazard:
            if self._status_dissipation_timer <= 0.0:
                self._status_dissipation_timer = self.STATUS_DISSIPATION_SECONDS
            self._status_dissipation_timer -= dt
            if self._status_dissipation_timer <= 0.0:
                self._status_dissipation_timer = 0.0
                cure_eccentric_status(player)
                events.append(
                    ExplorationEvent(
                        kind="status_cured",
                        room_id=self.current_room_id,
                        message=f"A {ECCENTRIC_STATUS_NAME} se dissipa.",
                    )
                )

        return events

    def _resolve_enemy_encounter(
        self,
        enemy: EnemyState,
        player: PlayerState,
        advantage: str,
        from_strike: bool = False,
    ) -> list[ExplorationEvent]:
        if enemy.is_boss:
            advantage = "neutral"

        # Probabilistic (< 100%) Auto-Win for 'easy' enemies ONLY
        if (
            enemy.tier == "easy"
            and not enemy.is_boss
            and 0.0 < enemy.auto_win_chance < 1.0
            and self.rng.random() < enemy.auto_win_chance
        ):
            self.mark_enemy_defeated(enemy)
            events = [
                ExplorationEvent(
                    kind="auto_win",
                    room_id=self.current_room_id,
                    enemy=enemy,
                    advantage=advantage,
                    message=f"Vitória Automática! {enemy.name} foi derrotado instantaneamente!",
                )
            ]
            dropped_id = roll_enemy_drop(enemy, self.rng)
            if dropped_id is not None:
                events.append(self.offer_item(player, dropped_id, source="drop"))
            return events

        if advantage == "player_advantage":
            msg = f"Vantagem! Seu golpe surpreendeu {enemy.name}!"
        elif advantage == "enemy_advantage":
            msg = f"Desvantagem! {enemy.name} atacou você primeiro!"
        elif from_strike:
            msg = f"Golpe frontal! {enemy.name} entra em combate!"
        else:
            msg = f"{enemy.name} bloqueia o caminho!"

        return [
            ExplorationEvent(
                kind="combat_triggered",
                room_id=self.current_room_id,
                enemy=enemy,
                advantage=advantage,
                message=msg,
            )
        ]

    def _resolve_enemy_contact(
        self, enemy: EnemyState, player: PlayerState
    ) -> list[ExplorationEvent]:
        # AC-12: Enemy touching player first (without player strike hitting first) -> enemy_advantage
        return self._resolve_enemy_encounter(
            enemy, player, advantage="enemy_advantage", from_strike=False
        )

    def _update_enemies(
        self, dt: float, room: RoomData, player: PlayerState
    ) -> list[ExplorationEvent]:
        events: list[ExplorationEvent] = []
        for enemy in self.current_enemies:
            if not enemy.alive:
                continue

            dist_to_player = _distance(enemy.x, enemy.y, self.player_x, self.player_y)
            if dist_to_player <= self.PLAYER_RADIUS + self.ENEMY_RADIUS:
                events.extend(self._resolve_enemy_contact(enemy, player))
                if any(e.kind == "combat_triggered" for e in events):
                    return events
                continue

            to_px, to_py = _normalize(
                self.player_x - enemy.x, self.player_y - enemy.y, default=(0.0, 1.0)
            )
            efx, efy = _normalize(enemy.facing_x, enemy.facing_y, default=(0.0, 1.0))
            in_vision_cone = (
                dist_to_player <= enemy.aggro_radius
                and (to_px * efx + to_py * efy) >= enemy.vision_cone_cos
            )

            if enemy.alerted:
                if dist_to_player > enemy.aggro_radius * 1.35:
                    enemy.alerted = False
                    enemy.alert_timer = 0.0
                else:
                    nfx, nfy = _rotate_facing_toward(
                        efx, efy, to_px, to_py, enemy.turn_rate * dt
                    )
                    enemy.facing_x, enemy.facing_y = nfx, nfy
                    move_x, move_y = nfx, nfy
                    step = min(dist_to_player, enemy.speed * dt)
                    # Facing (and so vision and advantage) is unaffected by the detour.
                    waypoint = self._next_waypoint(
                        enemy, (self.player_x, self.player_y), room
                    )
                    if waypoint is not None:
                        wx, wy = waypoint[0] - enemy.x, waypoint[1] - enemy.y
                        move_x, move_y = _normalize(wx, wy)
                        step = min(step, math.hypot(wx, wy))
                    enemy.x, enemy.y = self._move_with_collision(
                        enemy.x,
                        enemy.y,
                        move_x * step,
                        move_y * step,
                        self.ENEMY_RADIUS,
                        room,
                    )
            elif in_vision_cone:
                enemy.alert_timer += dt
                nfx, nfy = _rotate_facing_toward(
                    efx, efy, to_px, to_py, enemy.turn_rate * 0.5 * dt
                )
                enemy.facing_x, enemy.facing_y = nfx, nfy
                if enemy.alert_timer >= self.ENEMY_ALERT_DELAY:
                    enemy.alerted = True
            else:
                enemy.alert_timer = max(0.0, enemy.alert_timer - dt * 1.5)
                if enemy.patrol_points:
                    tx, ty = enemy.patrol_points[enemy.patrol_index]
                    if _distance(enemy.x, enemy.y, tx, ty) <= 6.0 and len(enemy.patrol_points) > 1:
                        enemy.patrol_index = (enemy.patrol_index + 1) % len(
                            enemy.patrol_points
                        )
                        tx, ty = enemy.patrol_points[enemy.patrol_index]
                    self._step_enemy_toward(enemy, tx, ty, enemy.speed * 0.65, dt, room)
                    if _distance(enemy.x, enemy.y, tx, ty) <= 6.0:
                        enemy.patrol_index = (enemy.patrol_index + 1) % len(
                            enemy.patrol_points
                        )

            if (
                _distance(enemy.x, enemy.y, self.player_x, self.player_y)
                <= self.PLAYER_RADIUS + self.ENEMY_RADIUS
            ):
                events.extend(self._resolve_enemy_contact(enemy, player))
                if any(e.kind == "combat_triggered" for e in events):
                    return events

        return events

    def update(
        self,
        dt: float,
        move_x: float,
        move_y: float,
        player: PlayerState,
    ) -> list[ExplorationEvent]:
        """Advances player movement (inverted under Vertigem), strike arc, exits, hazards, and enemies."""
        if dt <= 0.0:
            return []

        events: list[ExplorationEvent] = []
        room = self.current_room

        if self.strike_cooldown > 0.0:
            self.strike_cooldown = max(0.0, self.strike_cooldown - dt)
        if self.strike_timer > 0.0:
            self.strike_timer = max(0.0, self.strike_timer - dt)

        eff_x, eff_y = (-move_x, -move_y) if is_movement_inverted(player) else (move_x, move_y)
        mag = math.hypot(eff_x, eff_y)
        if mag > 0.0:
            nx = eff_x / mag
            ny = eff_y / mag
            self.player_facing = (nx, ny)
            self.player_x, self.player_y = self._move_with_collision(
                self.player_x,
                self.player_y,
                nx * self.BASE_PLAYER_SPEED * dt,
                ny * self.BASE_PLAYER_SPEED * dt,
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
                boss_ev = self._check_boss_room_entry()
                if boss_ev is not None:
                    events.append(boss_ev)
                return events

        events.extend(self._update_hazards(dt, room, player))
        if self.strike_timer > 0.0:
            strike_events = self._check_strike_hits(player)
            events.extend(strike_events)
            if any(e.kind == "combat_triggered" for e in strike_events):
                return events
        events.extend(self._update_enemies(dt, room, player))
        return events
