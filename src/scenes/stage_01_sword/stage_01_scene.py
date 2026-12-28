"""
STAGE 1: The City of Whispers (A Cidade dos Murmúrios).
Top-Down Zelda-style sword combat with procedural 5-room progressive dungeon.
Features:
- Directional sword slashes with distinct hitboxes and swing recovery.
- Axis-separated AABB collision resolution.
- Two distinct enemy types: Chasers (melee) and Spitters (ranged kiting).
- Destructible pots and solid stone pillars.
- Procedural 5-room progression:
  * Doors lock upon entering a room.
  * Defeating all enemies unlocks the door with particle feedback.
  * Room 5 holds the First Cosmic Seal Altar.
"""
import math
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_CYAN,
    COLOR_PURPLE,
)
from src.core.base_stage import BaseStage
from src.shared.fx.effects import ScreenShake, ParticleEmitter
from src.entities.stage_01_sword.stage_01_objects import BreakablePot, DarkProjectile
from src.entities.stage_01_sword.stage_01_enemies import BaseEnemy, SpitterEnemy
from src.systems.stage_01_sword.stage_01_room_generator import RoomData, RoomGenerator
from src.scenes.stage_01_sword.stage_01_renderer import draw_stage_01


class Stage01Sword(BaseStage):
    """Stage 1: The City of Whispers with 5-room progressive dungeon generator."""

    PLAYER_SPEED = 145.0
    PLAYER_SIZE = 16
    PLAYER_MAX_HP = 6
    PLAYER_INVULN_TIME = 0.85
    PLAYER_SWORD_COOLDOWN = 0.10
    PLAYER_SWORD_DURATION = 0.20
    PLAYER_SWORD_REACH = 28
    PLAYER_SWORD_WIDTH = 34
    KNOCKBACK_FORCE = 260.0
    HITSTOP_FRAMES = 2

    ARENA_MARGIN_X = 50
    ARENA_MARGIN_Y = 40
    TILE_SIZE = 32

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        self.arena_rect = pygame.Rect(
            self.ARENA_MARGIN_X,
            self.ARENA_MARGIN_Y,
            INTERNAL_WIDTH - self.ARENA_MARGIN_X * 2,
            INTERNAL_HEIGHT - self.ARENA_MARGIN_Y * 2,
        )

        # Procedural dungeon state
        self.rooms: list[RoomData] = []
        self.current_room_index = 0
        self.current_room: RoomData | None = None

        # Active room entities
        self.solids: list[pygame.Rect] = []
        self.pots: list[BreakablePot] = []
        self.enemies: list[BaseEnemy] = []
        self.projectiles: list[DarkProjectile] = []

        # Player attributes
        self.player_x = 100.0
        self.player_y = 200.0
        self.player_hp = self.PLAYER_MAX_HP
        self.facing = (1, 0)
        self.invulnerable_timer = 0.0
        self.is_dead = False
        self.is_stage_cleared = False

        # Sword state
        self.is_attacking = False
        self.attack_timer = 0.0
        self.attack_cooldown = 0.0
        self.sword_hitbox: pygame.Rect | None = None
        self.hit_enemies_this_swing: set[BaseEnemy] = set()

        # Juice systems
        self.shake = ScreenShake()
        self.particles = ParticleEmitter()
        self.hitstop = 0

        self._start_new_dungeon_run()

    def _start_new_dungeon_run(self):
        """Generates a fresh 5-room procedural dungeon."""
        self.rooms = RoomGenerator.generate_dungeon()
        self.current_room_index = 0
        self.player_hp = self.PLAYER_MAX_HP
        self.is_dead = False
        self.is_stage_cleared = False
        self._load_room(0, is_initial=True)

    def _load_room(self, index: int, is_initial: bool = False):
        """Loads a generated room by index."""
        self.current_room_index = index
        self.current_room = self.rooms[index]

        self.solids = list(self.current_room.solids)
        self.pots = self.current_room.pots
        self.enemies = self.current_room.enemies
        self.projectiles.clear()

        # Position player at the room entrance
        if is_initial:
            self.player_x = 100.0
            self.player_y = 200.0
            self.facing = (1, 0)
        else:
            # Entering from bottom/South door
            self.player_x = float(INTERNAL_WIDTH // 2)
            self.player_y = float(INTERNAL_HEIGHT - self.ARENA_MARGIN_Y - 30)
            self.facing = (0, -1)

        self.is_attacking = False
        self.attack_timer = 0.0
        self.sword_hitbox = None
        self.particles.burst(self.player_x, self.player_y, count=12, color=COLOR_CYAN, speed=70.0)

    def enter(self, previous_stage_id: str | None = None):
        self._start_new_dungeon_run()

    def handle_event(self, event: pygame.event.Event):
        pass

    def update(self, dt: float):
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return

        if self.input_manager.just_pressed("RESET"):
            self._start_new_dungeon_run()
            return

        if self.is_dead:
            self.particles.update(dt)
            self.shake.update(dt)
            return

        # Only E / Enter: INTERACT also covers Space, which swings the sword here.
        if self.is_near_well() and {pygame.K_e, pygame.K_RETURN} & self.input_manager.just_pressed_keys:
            self.game_state.flags["secret_01_unlocked"] = True
            self.game_state.flags["stage_01_secret_warp"] = True
            self.scene_manager.switch_to("lobby")
            return

        if self.hitstop > 0:
            self.hitstop -= 1
            return

        self.shake.update(dt)
        self.particles.update(dt)

        if self.invulnerable_timer > 0:
            self.invulnerable_timer -= dt
        if self.attack_cooldown > 0:
            self.attack_cooldown -= dt

        # 1. Sword Attack
        if not self.is_attacking and self.attack_cooldown <= 0:
            if self.input_manager.just_pressed("ATTACK"):
                self.is_attacking = True
                self.attack_timer = self.PLAYER_SWORD_DURATION
                self.hit_enemies_this_swing.clear()
                self._calculate_sword_hitbox()

                slash_x = self.player_x + self.facing[0] * 18
                slash_y = self.player_y + self.facing[1] * 18
                self.particles.burst(slash_x, slash_y, count=6, color=COLOR_CYAN, speed=80.0, size=2.5)

        if self.is_attacking:
            self.attack_timer -= dt
            if self.attack_timer <= 0:
                self.is_attacking = False
                self.sword_hitbox = None
                self.attack_cooldown = self.PLAYER_SWORD_COOLDOWN
            else:
                self._check_sword_collisions()

        # 2. Player Movement
        if not self.is_attacking:
            dx, dy = self.input_manager.get_axis()
            if dx != 0 or dy != 0:
                if abs(dx) >= abs(dy):
                    self.facing = (1 if dx > 0 else -1, 0)
                else:
                    self.facing = (0, 1 if dy > 0 else -1)

                norm = math.hypot(dx, dy)
                move_x = (dx / norm) * self.PLAYER_SPEED * dt
                move_y = (dy / norm) * self.PLAYER_SPEED * dt

                all_obstacles = self.solids + [p.rect for p in self.pots if not p.is_broken]
                half_size = self.PLAYER_SIZE / 2

                # X-axis move & collide
                self.player_x += move_x
                p_rect_x = pygame.Rect(
                    int(self.player_x - half_size),
                    int(self.player_y - half_size),
                    self.PLAYER_SIZE,
                    self.PLAYER_SIZE,
                )
                for s in all_obstacles:
                    if p_rect_x.colliderect(s):
                        if move_x > 0:
                            self.player_x = s.left - half_size
                        elif move_x < 0:
                            self.player_x = s.right + half_size

                # Y-axis move & collide
                self.player_y += move_y
                p_rect_y = pygame.Rect(
                    int(self.player_x - half_size),
                    int(self.player_y - half_size),
                    self.PLAYER_SIZE,
                    self.PLAYER_SIZE,
                )
                for s in all_obstacles:
                    if p_rect_y.colliderect(s):
                        if move_y > 0:
                            self.player_y = s.top - half_size
                        elif move_y < 0:
                            self.player_y = s.bottom + half_size

        # 3. Update Enemies
        solid_rects = self.solids + [p.rect for p in self.pots if not p.is_broken]
        player_rect = pygame.Rect(
            int(self.player_x - self.PLAYER_SIZE / 2),
            int(self.player_y - self.PLAYER_SIZE / 2),
            self.PLAYER_SIZE,
            self.PLAYER_SIZE,
        )

        for enemy in self.enemies:
            if not enemy.is_dead:
                if isinstance(enemy, SpitterEnemy):
                    enemy.update(dt, self.player_x, self.player_y, solid_rects, self.projectiles)
                else:
                    enemy.update(dt, self.player_x, self.player_y, solid_rects)

                if self.invulnerable_timer <= 0 and player_rect.colliderect(enemy.get_rect()):
                    self._damage_player(1)

        # 4. Update Projectiles
        active_projectiles = []
        for proj in self.projectiles:
            if proj.update(dt, solid_rects):
                if self.invulnerable_timer <= 0 and player_rect.colliderect(proj.get_rect()):
                    proj.is_destroyed = True
                    self._damage_player(proj.DAMAGE)
                else:
                    active_projectiles.append(proj)
        self.projectiles = active_projectiles

        # 5. Check Room Progression and Door Opening
        alive_count = sum(1 for e in self.enemies if not e.is_dead)
        if self.current_room:
            # Unlock door once all enemies in the room are defeated
            if alive_count == 0 and not self.current_room.is_door_open:
                self.current_room.is_door_open = True
                self.shake.trigger(0.20, 3.5)
                door = self.current_room.door_rect
                self.particles.burst(door.centerx, door.centery, count=24, color=COLOR_CYAN, speed=120.0, size=3.5)

            # Check if player enters open door to progress
            if self.current_room.is_door_open and not self.current_room.is_final_room:
                if player_rect.colliderect(self.current_room.door_rect):
                    if self.current_room_index < len(self.rooms) - 1:
                        self._load_room(self.current_room_index + 1)

            # Check Altar in Final Room (Room 5)
            if self.current_room.is_final_room and not self.is_stage_cleared:
                altar_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 24, 130, 48, 36)
                if player_rect.colliderect(altar_rect):
                    self.is_stage_cleared = True
                    self.game_state.collect_seal("stage_01")
                    self.shake.trigger(0.35, 5.0)
                    self.particles.burst(altar_rect.centerx, altar_rect.centery, count=40, color=COLOR_GOLD, speed=160.0, size=4.0)

    def is_near_well(self) -> bool:
        well = self.current_room.well if self.current_room else None
        if well is None:
            return False
        half_size = self.PLAYER_SIZE / 2
        return well.is_near(pygame.Rect(
            int(self.player_x - half_size),
            int(self.player_y - half_size),
            self.PLAYER_SIZE,
            self.PLAYER_SIZE,
        ))

    def _damage_player(self, amount: int):
        self.player_hp = max(0, self.player_hp - amount)
        self.invulnerable_timer = self.PLAYER_INVULN_TIME
        self.shake.trigger(duration=0.20, magnitude=5.0)
        self.particles.burst(self.player_x, self.player_y, count=12, color=COLOR_RED, speed=120.0)

        if self.player_hp <= 0:
            self.is_dead = True
            self.particles.burst(self.player_x, self.player_y, count=30, color=COLOR_PURPLE, speed=160.0, size=4.0)

    def _calculate_sword_hitbox(self):
        fx, fy = self.facing
        px, py = self.player_x, self.player_y
        reach = self.PLAYER_SWORD_REACH
        width = self.PLAYER_SWORD_WIDTH

        if fx == 1:
            self.sword_hitbox = pygame.Rect(int(px), int(py - width / 2), reach, width)
        elif fx == -1:
            self.sword_hitbox = pygame.Rect(int(px - reach), int(py - width / 2), reach, width)
        elif fy == 1:
            self.sword_hitbox = pygame.Rect(int(px - width / 2), int(py), width, reach)
        elif fy == -1:
            self.sword_hitbox = pygame.Rect(int(px - width / 2), int(py - reach), width, reach)

    def _check_sword_collisions(self):
        if not self.sword_hitbox:
            return

        for pot in self.pots:
            if not pot.is_broken and self.sword_hitbox.colliderect(pot.rect):
                pot.is_broken = True
                self.shake.trigger(0.08, 2.0)
                self.particles.burst(pot.rect.centerx, pot.rect.centery, count=10, color=(160, 95, 45), speed=100.0)

        for proj in self.projectiles:
            if not proj.is_destroyed and self.sword_hitbox.colliderect(proj.get_rect()):
                proj.is_destroyed = True
                self.shake.trigger(0.1, 3.0)
                self.particles.burst(proj.x, proj.y, count=10, color=COLOR_CYAN, speed=140.0)

        for enemy in self.enemies:
            if not enemy.is_dead and enemy not in self.hit_enemies_this_swing:
                if self.sword_hitbox.colliderect(enemy.get_rect()):
                    self.hit_enemies_this_swing.add(enemy)

                    push_x, push_y = self.facing
                    enemy.take_hit(damage=1, push_dir_x=push_x, push_dir_y=push_y, push_force=self.KNOCKBACK_FORCE)

                    self.hitstop = self.HITSTOP_FRAMES
                    self.shake.trigger(duration=0.12, magnitude=3.5)
                    self.particles.burst(enemy.x, enemy.y, count=8, color=COLOR_GOLD, speed=140.0)

                    if enemy.is_dead:
                        self.particles.burst(enemy.x, enemy.y, count=18, color=COLOR_PURPLE, speed=180.0, size=4.0)

    def draw(self, surface: pygame.Surface):
        draw_stage_01(self, surface)
