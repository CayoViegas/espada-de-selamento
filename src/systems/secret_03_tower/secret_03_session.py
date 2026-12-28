"""One run of the Secret 3 tower: climb, camera, threats, health and checkpoints.

Deterministic for a given seed and command sequence; call `step` once per DT.
`events` holds what happened in the last step as (name, x, y) in world coordinates:
enemy_killed, player_hurt, player_fell, heart_dropped, heart_collected,
debris_warning, debris_fall, arena_entered, restart, and the boss fight ones.

The arena starts when the player lands on the arena floor (`in_arena`), which is
also the second checkpoint. From then on `boss` (secret_03_boss_fight) runs inside
`step`; a restart builds a new one. `victory` is True once it is beaten.
"""
import random

from src.entities.secret_03_tower import secret_03_layout as layout
from src.entities.secret_03_tower.secret_03_enemies import (
    DEBRIS_SIZE,
    SENTINEL_SIZE,
    Debris,
    Flyer,
    Heart,
    Sentinel,
)
from src.entities.secret_03_tower.secret_03_player import HEIGHT, WIDTH, Commands, Player
from src.systems.secret_03_tower.secret_03_boss_fight import BossFight
from src.systems.secret_03_tower.secret_03_physics import DT, step

MAX_HP = 6
HEART_CHANCE = 0.05  # per defeated enemy
INVULNERABLE_STEPS = 120
CAMERA_ANCHOR = 200  # screen y the player is kept at or below while climbing
CAMERA_PAN_SPEED = 240.0  # px/s, when the arena takes over the camera
DEBRIS_WARNING_STEPS = 120
DEBRIS_INTERVAL = (360, 240)  # steps between rocks: middle, top
DEBRIS_SPEED = 170.0
DEBRIS_AIM_SPREAD = 30.0
SAFE_MARGIN = 16  # a respawn platform is at least this far above the screen bottom


class Session:
    def __init__(self, seed: int = 0, heart_chance: float = HEART_CHANCE) -> None:
        self.heart_chance = heart_chance
        self._heart_rng = random.Random(seed)
        self._debris_rng = random.Random(seed + 1)
        self._boss_rng = random.Random(seed + 2)
        self.in_arena = False
        self.player: Player | None = None
        self.events: list[tuple[str, float, float]] = []
        self.restart()

    def restart(self) -> None:
        """Back to the last checkpoint with full health and every enemy alive."""
        self.hp = MAX_HP
        self.steps = 0
        self.boss = BossFight(self._boss_rng)
        self.sentinels = [
            Sentinel(
                p.left + p.width * at, p.top - SENTINEL_SIZE[1] / 2
            )
            for p, at in ((layout.PLATFORMS[i], at) for i, at in layout.SENTINELS)
        ]
        self.flyers = [Flyer(*data) for data in layout.FLYERS]
        self.hearts: list[Heart] = []
        self.camera_y = 0.0 if self.in_arena else float(
            layout.WORLD_HEIGHT - layout.VIEW_HEIGHT
        )
        self._last_safe = layout.ARENA_FLOOR if self.in_arena else layout.FLOOR
        self._place(*(layout.ARENA_START if self.in_arena else layout.START))

    @property
    def victory(self) -> bool:
        return self.boss.defeated

    @property
    def enemies(self) -> list[Sentinel | Flyer]:
        return [*self.sentinels, *self.flyers]

    @property
    def solids(self) -> tuple:
        floor = (layout.ARENA_FLOOR,) if self.in_arena else ()
        return (layout.FLOOR, *layout.WALLS, *floor)

    @property
    def platforms(self) -> tuple:
        ledge = () if self.in_arena else (layout.ARENA_FLOOR,)
        return (*layout.PLATFORMS, *ledge)

    def step(self, commands: Commands) -> None:
        """Advances the whole session by DT seconds."""
        self.events = []
        self.steps += 1
        self.invulnerable_steps = max(self.invulnerable_steps - 1, 0)
        step(self.player, commands, self.solids, self.platforms)
        self._update_support()
        self._update_camera()
        self._update_enemies()
        self._collect_hearts()
        self._update_debris()
        if self.hp and self.in_arena:
            self.boss.update(self)
        if self.hp and self.player.y > self.camera_y + layout.VIEW_HEIGHT:
            self._fall()
        if not self.hp:
            self.restart()
            self._emit("restart", self.player)

    def hurt(self) -> bool:
        """Takes 1 health unless invulnerable; True if it did."""
        if self.invulnerable_steps or not self.hp:
            return False
        self.hp -= 1
        self.invulnerable_steps = INVULNERABLE_STEPS
        self._emit("player_hurt", self.player)
        return True

    def _emit(self, name: str, at) -> None:
        self.events.append((name, at.x, at.y))

    def _place(self, left: float, feet: float) -> None:
        old = self.player
        self.player = Player(left, feet - HEIGHT, on_ground=True)
        if old:  # a key still held must not count as a new press
            self.player.jump_was_held = old.jump_was_held
            self.player.attack_was_held = old.attack_was_held
        self.invulnerable_steps = INVULNERABLE_STEPS
        self.debris: list[Debris] = []
        self._debris_timer = DEBRIS_INTERVAL[0]

    def _update_support(self) -> None:
        player = self.player
        if not player.on_ground:
            return
        body = player.hitbox
        if not self.in_arena:
            if body.bottom == layout.ARENA_FLOOR.top:
                self.in_arena = True
                self._last_safe = layout.ARENA_FLOOR
                self.debris = []
                self._emit("arena_entered", player)
                return
            guarded = {index for index, _ in layout.SENTINELS}
            for index, rect in enumerate(layout.PLATFORMS):
                if (
                    index not in guarded
                    and body.bottom == rect.top
                    and body.left < rect.right
                    and body.right > rect.left
                ):
                    self._last_safe = rect

    def _update_camera(self) -> None:
        if self.in_arena:
            self.camera_y = max(self.camera_y - CAMERA_PAN_SPEED * DT, 0.0)
        else:
            follow = self.player.y + HEIGHT / 2 - CAMERA_ANCHOR
            self.camera_y = max(min(self.camera_y, follow), 0.0)

    def _update_enemies(self) -> None:
        for flyer in self.flyers:
            flyer.move(self.steps * DT)
        for group in (self.sentinels, self.flyers):
            for enemy in list(group):
                if self.player.strike(enemy, enemy.rect):
                    group.remove(enemy)
                    self._emit("enemy_killed", enemy)
                    if self._heart_rng.random() < self.heart_chance:
                        self.hearts.append(Heart(enemy.x, enemy.y))
                        self._emit("heart_dropped", enemy)
                elif self.player.hitbox.colliderect(enemy.rect):
                    self.hurt()

    def _collect_hearts(self) -> None:
        if not self.hp:  # dead: the restart comes, no revival
            return
        for heart in list(self.hearts):
            if self.player.hitbox.colliderect(heart.rect):
                self.hearts.remove(heart)
                self.hp = min(self.hp + 1, MAX_HP)
                self._emit("heart_collected", heart)

    def _update_debris(self) -> None:
        if not self.in_arena and self.camera_y < layout.DEBRIS_FROM:
            self._debris_timer -= 1
            if self._debris_timer <= 0:
                harder = self.camera_y < layout.DEBRIS_HARDER_FROM
                self._debris_timer = DEBRIS_INTERVAL[harder]
                aim = self.player.x + WIDTH / 2 + self._debris_rng.uniform(
                    -DEBRIS_AIM_SPREAD, DEBRIS_AIM_SPREAD
                )
                left, right = layout.WALLS[0].right, layout.WALLS[1].left
                half = DEBRIS_SIZE[0] / 2
                rock = Debris(min(max(aim, left + half), right - half), DEBRIS_WARNING_STEPS)
                self.debris.append(rock)
                self.events.append(("debris_warning", rock.x, self.camera_y))
        for rock in list(self.debris):
            if rock.warning_steps:
                rock.warning_steps -= 1
                if not rock.warning_steps:
                    rock.y = self.camera_y - DEBRIS_SIZE[1] / 2
                    self._emit("debris_fall", rock)
                continue
            rock.y += DEBRIS_SPEED * DT
            if self.player.hitbox.colliderect(rock.rect):
                self.hurt()
            if rock.rect.top > self.camera_y + layout.VIEW_HEIGHT:
                self.debris.remove(rock)

    def _fall(self) -> None:
        self.hp -= 1
        self._emit("player_fell", self.player)
        if not self.hp:
            return
        lowest = self.camera_y + layout.VIEW_HEIGHT - SAFE_MARGIN
        rect = self._last_safe
        if rect.top > lowest:
            guarded = {index for index, _ in layout.SENTINELS}
            rect = max(
                (
                    p
                    for i, p in enumerate(layout.PLATFORMS)
                    if i not in guarded and p.top <= lowest
                ),
                key=lambda p: p.top,
            )
        self._place(rect.centerx - WIDTH / 2, rect.top)
