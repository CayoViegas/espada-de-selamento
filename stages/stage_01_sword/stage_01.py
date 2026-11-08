"""
STAGE 1: The City of Whispers (A Cidade dos Murmúrios).
Top-Down Zelda-style sword combat prototype.
Features:
- Directional sword slashes with distinct hitboxes and swing recovery.
- Axis-separated AABB collision resolution (no wall clipping or corner sticking).
- Solid obstacles (stone pillars) and destructible obstacles (clay pots).
- Two distinct enemy types:
  1. ChaserEnemy (Melee stalker that charges directly at the player).
  2. SpitterEnemy (Tactical ranged occultist that kites and fires projectiles).
- Projectiles can be destroyed or deflected by sword swings.
- Graceful death state and restart loop without crashes.
"""
import math
import pygame
from core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PINK,
    COLOR_CYAN,
    COLOR_PURPLE,
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_LIGHT_GRAY,
    COLOR_BLACK,
    COLOR_GREEN,
    COLOR_BLUE,
    COLOR_ORANGE,
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ScreenShake, ParticleEmitter


class SolidObstacle:
    """Impassable stone pillar or wall."""
    def __init__(self, rect: pygame.Rect):
        self.rect = rect

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        draw_rect = self.rect.move(offset_x, offset_y)
        pygame.draw.rect(surface, (45, 52, 70), draw_rect)
        pygame.draw.rect(surface, (30, 35, 48), draw_rect, width=2)
        # Decorative ancient stone carving
        inner_rect = draw_rect.inflate(-6, -6)
        if inner_rect.width > 8 and inner_rect.height > 8:
            pygame.draw.rect(surface, (55, 64, 85), inner_rect, width=1)


class BreakablePot:
    """Destructible obstacle that blocks movement until struck by sword."""
    WIDTH = 22
    HEIGHT = 22

    def __init__(self, x: int, y: int):
        self.rect = pygame.Rect(x, y, self.WIDTH, self.HEIGHT)
        self.is_broken = False

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        if self.is_broken:
            return
        draw_rect = self.rect.move(offset_x, offset_y)
        pygame.draw.rect(surface, (170, 100, 50), draw_rect, border_radius=4)
        pygame.draw.rect(surface, (120, 65, 30), draw_rect, width=2, border_radius=4)
        # Top lip of the clay pot
        pygame.draw.rect(surface, (200, 130, 70), (draw_rect.x + 3, draw_rect.y - 2, 16, 4))


class DarkProjectile:
    """Ranged energy ball fired by SpitterEnemy. Can be slashed/destroyed by sword."""
    RADIUS = 6
    SPEED = 140.0
    DAMAGE = 1

    def __init__(self, x: float, y: float, target_x: float, target_y: float):
        self.x = x
        self.y = y
        self.is_destroyed = False

        dx = target_x - x
        dy = target_y - y
        dist = max(0.001, math.hypot(dx, dy))
        self.vx = (dx / dist) * self.SPEED
        self.vy = (dy / dist) * self.SPEED

    def update(self, dt: float, solids: list[pygame.Rect]) -> bool:
        if self.is_destroyed:
            return False

        self.x += self.vx * dt
        self.y += self.vy * dt

        proj_rect = self.get_rect()
        for solid in solids:
            if proj_rect.colliderect(solid):
                self.is_destroyed = True
                return False

        # Check screen bounds
        if not (0 <= self.x <= INTERNAL_WIDTH and 0 <= self.y <= INTERNAL_HEIGHT):
            self.is_destroyed = True
            return False

        return True

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.RADIUS),
            int(self.y - self.RADIUS),
            self.RADIUS * 2,
            self.RADIUS * 2,
        )

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        if self.is_destroyed:
            return
        draw_x = int(self.x + offset_x)
        draw_y = int(self.y + offset_y)
        pygame.draw.circle(surface, COLOR_PURPLE, (draw_x, draw_y), self.RADIUS)
        pygame.draw.circle(surface, COLOR_PINK, (draw_x, draw_y), max(2, self.RADIUS - 3))


class BaseEnemy:
    """Base class for all enemy archetypes."""
    KNOCKBACK_DECAY = 12.0
    FLASH_DURATION = 0.14

    def __init__(self, x: float, y: float, radius: int, max_hp: int, speed: float):
        self.x = x
        self.y = y
        self.radius = radius
        self.max_hp = max_hp
        self.hp = max_hp
        self.speed = speed

        self.knockback_vx = 0.0
        self.knockback_vy = 0.0
        self.flash_timer = 0.0
        self.is_dead = False

    def take_hit(self, damage: int, push_dir_x: float, push_dir_y: float, push_force: float):
        self.hp -= damage
        self.flash_timer = self.FLASH_DURATION
        self.knockback_vx = push_dir_x * push_force
        self.knockback_vy = push_dir_y * push_force
        if self.hp <= 0:
            self.is_dead = True

    def update_physics(self, dt: float) -> bool:
        """Updates knockback and flash timers. Returns True if actively in knockback."""
        if self.flash_timer > 0:
            self.flash_timer -= dt

        if abs(self.knockback_vx) > 5.0 or abs(self.knockback_vy) > 5.0:
            self.x += self.knockback_vx * dt
            self.y += self.knockback_vy * dt
            decay = math.exp(-self.KNOCKBACK_DECAY * dt)
            self.knockback_vx *= decay
            self.knockback_vy *= decay
            return True
        return False

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.radius),
            int(self.y - self.radius),
            self.radius * 2,
            self.radius * 2,
        )

    def draw_health_bar(self, surface: pygame.Surface, px: int, py: int):
        bar_w = 20
        bar_h = 3
        bar_x = px - bar_w // 2
        bar_y = py - self.radius - 6
        pygame.draw.rect(surface, COLOR_BLACK, (bar_x - 1, bar_y - 1, bar_w + 2, bar_h + 2))
        fill_w = max(0, int((self.hp / self.max_hp) * bar_w))
        pygame.draw.rect(surface, COLOR_RED, (bar_x, bar_y, fill_w, bar_h))


class ChaserEnemy(BaseEnemy):
    """Enemy Type 1: Melee Cultist Stalker. Pursues player directly when in range."""
    RADIUS = 12
    MAX_HP = 3
    SPEED = 68.0
    DETECTION_RADIUS = 240.0
    MIN_DISTANCE = 8.0

    def __init__(self, x: float, y: float):
        super().__init__(x, y, self.RADIUS, self.MAX_HP, self.SPEED)

    def update(self, dt: float, player_x: float, player_y: float, solids: list[pygame.Rect]):
        if self.is_dead:
            return

        if self.update_physics(dt):
            return

        dx = player_x - self.x
        dy = player_y - self.y
        dist = math.hypot(dx, dy)

        if self.MIN_DISTANCE < dist < self.DETECTION_RADIUS:
            dir_x = dx / dist
            dir_y = dy / dist

            # X-axis move & collide
            new_x = self.x + dir_x * self.speed * dt
            rect_x = pygame.Rect(int(new_x - self.radius), int(self.y - self.radius), self.radius * 2, self.radius * 2)
            if not any(rect_x.colliderect(s) for s in solids):
                self.x = new_x

            # Y-axis move & collide
            new_y = self.y + dir_y * self.speed * dt
            rect_y = pygame.Rect(int(self.x - self.radius), int(new_y - self.radius), self.radius * 2, self.radius * 2)
            if not any(rect_y.colliderect(s) for s in solids):
                self.y = new_y

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        if self.is_dead:
            return
        px = int(self.x + offset_x)
        py = int(self.y + offset_y)

        # Drop shadow
        shadow_surf = pygame.Surface((self.radius * 2, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 90), (0, 0, self.radius * 2, 8))
        surface.blit(shadow_surf, (px - self.radius, py + self.radius - 4))

        # Body with damage flash
        body_color = COLOR_WHITE if self.flash_timer > 0 else (190, 45, 80)
        pygame.draw.circle(surface, body_color, (px, py), self.radius)

        # Menacing yellow eyes
        pygame.draw.circle(surface, COLOR_GOLD, (px - 4, py - 3), 2)
        pygame.draw.circle(surface, COLOR_GOLD, (px + 4, py - 3), 2)

        self.draw_health_bar(surface, px, py)


class SpitterEnemy(BaseEnemy):
    """Enemy Type 2: Tactical Ranged Occultist. Kites backward if player approaches and fires energy balls."""
    RADIUS = 13
    MAX_HP = 2
    SPEED = 50.0
    IDEAL_MIN_DIST = 110.0
    IDEAL_MAX_DIST = 210.0
    ATTACK_INTERVAL = 2.2
    CHARGE_DURATION = 0.45

    def __init__(self, x: float, y: float):
        super().__init__(x, y, self.RADIUS, self.MAX_HP, self.SPEED)
        self.attack_timer = 1.0
        self.is_charging = False

    def update(
        self,
        dt: float,
        player_x: float,
        player_y: float,
        solids: list[pygame.Rect],
        projectiles_out: list[DarkProjectile],
    ):
        if self.is_dead:
            return

        if self.update_physics(dt):
            return

        dx = player_x - self.x
        dy = player_y - self.y
        dist = max(0.001, math.hypot(dx, dy))

        # Tactical Kiting: Retreat if player is too close, advance if too far
        move_dir = 0.0
        if dist < self.IDEAL_MIN_DIST:
            move_dir = -1.0  # Kite away
        elif dist > self.IDEAL_MAX_DIST:
            move_dir = 1.0   # Approach slightly

        if move_dir != 0.0:
            dir_x = (dx / dist) * move_dir
            dir_y = (dy / dist) * move_dir

            # X-axis move & collide
            new_x = self.x + dir_x * self.speed * dt
            rect_x = pygame.Rect(int(new_x - self.radius), int(self.y - self.radius), self.radius * 2, self.radius * 2)
            if not any(rect_x.colliderect(s) for s in solids):
                self.x = new_x

            # Y-axis move & collide
            new_y = self.y + dir_y * self.speed * dt
            rect_y = pygame.Rect(int(self.x - self.radius), int(new_y - self.radius), self.radius * 2, self.radius * 2)
            if not any(rect_y.colliderect(s) for s in solids):
                self.y = new_y

        # Shooting logic
        self.attack_timer -= dt
        self.is_charging = (self.attack_timer <= self.CHARGE_DURATION)

        if self.attack_timer <= 0.0:
            self.attack_timer = self.ATTACK_INTERVAL
            self.is_charging = False
            # Spawn dark projectile towards the player
            projectiles_out.append(DarkProjectile(self.x, self.y, player_x, player_y))

    def draw(self, surface: pygame.Surface, offset_x: int = 0, offset_y: int = 0):
        if self.is_dead:
            return
        px = int(self.x + offset_x)
        py = int(self.y + offset_y)

        # Drop shadow
        shadow_surf = pygame.Surface((self.radius * 2, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 90), (0, 0, self.radius * 2, 8))
        surface.blit(shadow_surf, (px - self.radius, py + self.radius - 4))

        # Diamond-shaped occultist silhouette
        body_color = COLOR_WHITE if self.flash_timer > 0 else (90, 40, 150)
        pts = [
            (px, py - self.radius),
            (px + self.radius, py),
            (px, py + self.radius),
            (px - self.radius, py),
        ]
        pygame.draw.polygon(surface, body_color, pts)
        border_col = COLOR_PINK if self.is_charging else COLOR_PURPLE
        pygame.draw.polygon(surface, border_col, pts, width=2)

        # Central mystic eye (glows bright when charging attack)
        eye_color = COLOR_GOLD if self.is_charging else COLOR_CYAN
        eye_radius = 4 if self.is_charging else 2
        pygame.draw.circle(surface, eye_color, (px, py), eye_radius)

        self.draw_health_bar(surface, px, py)


class Stage01Sword(BaseStage):
    """Stage 1: The City of Whispers (Zelda Sword Combat prototype)."""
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

        self.solids: list[pygame.Rect] = []
        self._build_arena_obstacles()

        self.pots: list[BreakablePot] = []
        self.enemies: list[BaseEnemy] = []
        self.projectiles: list[DarkProjectile] = []

        # Player attributes
        self.player_x = 100.0
        self.player_y = 180.0
        self.player_hp = self.PLAYER_MAX_HP
        self.facing = (1, 0)
        self.invulnerable_timer = 0.0
        self.is_dead = False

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

        self._reset_room()

    def _build_arena_obstacles(self):
        # Perimeter solid boundaries
        top_wall = pygame.Rect(0, 0, INTERNAL_WIDTH, self.ARENA_MARGIN_Y)
        bottom_wall = pygame.Rect(0, INTERNAL_HEIGHT - self.ARENA_MARGIN_Y, INTERNAL_WIDTH, self.ARENA_MARGIN_Y)
        left_wall = pygame.Rect(0, 0, self.ARENA_MARGIN_X, INTERNAL_HEIGHT)
        right_wall = pygame.Rect(INTERNAL_WIDTH - self.ARENA_MARGIN_X, 0, self.ARENA_MARGIN_X, INTERNAL_HEIGHT)
        self.solids = [top_wall, bottom_wall, left_wall, right_wall]

        # Stone pillars
        pillar_w, pillar_h = 36, 44
        p1 = pygame.Rect(210, 105, pillar_w, pillar_h)
        p2 = pygame.Rect(390, 105, pillar_w, pillar_h)
        p3 = pygame.Rect(300, 205, 42, 36)
        self.solids.extend([p1, p2, p3])

    def _reset_room(self):
        """Resets room entities, player position, and health for testing."""
        self.player_x = 100.0
        self.player_y = 180.0
        self.player_hp = self.PLAYER_MAX_HP
        self.invulnerable_timer = 0.0
        self.is_dead = False
        self.is_attacking = False
        self.attack_timer = 0.0
        self.attack_cooldown = 0.0
        self.sword_hitbox = None
        self.projectiles.clear()

        # Destructible pots
        self.pots = [
            BreakablePot(120, 95),
            BreakablePot(150, 95),
            BreakablePot(120, 125),
            BreakablePot(480, 215),
            BreakablePot(510, 215),
        ]

        # Two distinct enemy types: Chasers and Spitters
        self.enemies = [
            ChaserEnemy(310, 90),
            ChaserEnemy(440, 225),
            ChaserEnemy(200, 235),
            SpitterEnemy(490, 100),
            SpitterEnemy(500, 180),
        ]

    def enter(self, previous_stage_id: str | None = None):
        self._reset_room()

    def handle_event(self, event: pygame.event.Event):
        pass

    def update(self, dt: float):
        # Global demo shortcuts
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return

        if self.input_manager.just_pressed("RESET"):
            self._reset_room()
            return

        # If player is dead, skip normal gameplay updates
        if self.is_dead:
            self.particles.update(dt)
            self.shake.update(dt)
            return

        # Freeze frame on hit (Hitstop)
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

                # Sword whoosh particles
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

        # 2. Player Movement (Locked in place during swing for commitment)
        if not self.is_attacking:
            dx, dy = self.input_manager.get_axis()
            if dx != 0 or dy != 0:
                # Cardinal facing direction for Zelda feel
                if abs(dx) >= abs(dy):
                    self.facing = (1 if dx > 0 else -1, 0)
                else:
                    self.facing = (0, 1 if dy > 0 else -1)

                norm = math.hypot(dx, dy)
                move_x = (dx / norm) * self.PLAYER_SPEED * dt
                move_y = (dy / norm) * self.PLAYER_SPEED * dt

                # Axis-separated collision against solid walls and intact pots
                all_obstacles = self.solids + [p.rect for p in self.pots if not p.is_broken]
                half_size = self.PLAYER_SIZE / 2

                # X-axis
                self.player_x += move_x
                p_rect_x = pygame.Rect(int(self.player_x - half_size), int(self.player_y - half_size), self.PLAYER_SIZE, self.PLAYER_SIZE)
                for s in all_obstacles:
                    if p_rect_x.colliderect(s):
                        if move_x > 0:
                            self.player_x = s.left - half_size
                        elif move_x < 0:
                            self.player_x = s.right + half_size

                # Y-axis
                self.player_y += move_y
                p_rect_y = pygame.Rect(int(self.player_x - half_size), int(self.player_y - half_size), self.PLAYER_SIZE, self.PLAYER_SIZE)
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

                # Melee contact damage
                if self.invulnerable_timer <= 0 and player_rect.colliderect(enemy.get_rect()):
                    self._damage_player(1)

        # 4. Update Projectiles
        active_projectiles = []
        for proj in self.projectiles:
            if proj.update(dt, solid_rects):
                # Damage player on projectile impact
                if self.invulnerable_timer <= 0 and player_rect.colliderect(proj.get_rect()):
                    proj.is_destroyed = True
                    self._damage_player(proj.DAMAGE)
                else:
                    active_projectiles.append(proj)
        self.projectiles = active_projectiles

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

        if fx == 1:    # Right
            self.sword_hitbox = pygame.Rect(int(px), int(py - width / 2), reach, width)
        elif fx == -1:  # Left
            self.sword_hitbox = pygame.Rect(int(px - reach), int(py - width / 2), reach, width)
        elif fy == 1:   # Down
            self.sword_hitbox = pygame.Rect(int(px - width / 2), int(py), width, reach)
        elif fy == -1:  # Up
            self.sword_hitbox = pygame.Rect(int(px - width / 2), int(py - reach), width, reach)

    def _check_sword_collisions(self):
        if not self.sword_hitbox:
            return

        # 1. Shatter clay pots
        for pot in self.pots:
            if not pot.is_broken and self.sword_hitbox.colliderect(pot.rect):
                pot.is_broken = True
                self.shake.trigger(0.08, 2.0)
                self.particles.burst(pot.rect.centerx, pot.rect.centery, count=10, color=(160, 95, 45), speed=100.0)

        # 2. Deflect or destroy enemy projectiles
        for proj in self.projectiles:
            if not proj.is_destroyed and self.sword_hitbox.colliderect(proj.get_rect()):
                proj.is_destroyed = True
                self.shake.trigger(0.1, 3.0)
                self.particles.burst(proj.x, proj.y, count=10, color=COLOR_CYAN, speed=140.0)

        # 3. Strike enemies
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
        off_x, off_y = self.shake.get_offset()

        # Cobblestone ground
        surface.fill((16, 18, 24))

        for y in range(self.ARENA_MARGIN_Y, INTERNAL_HEIGHT - self.ARENA_MARGIN_Y, self.TILE_SIZE):
            for x in range(self.ARENA_MARGIN_X, INTERNAL_WIDTH - self.ARENA_MARGIN_X, self.TILE_SIZE):
                pygame.draw.rect(surface, (22, 26, 36), (x + off_x, y + off_y, self.TILE_SIZE, self.TILE_SIZE), width=1)

        # Solid stone obstacles
        for s in self.solids:
            draw_s = s.move(off_x, off_y)
            pygame.draw.rect(surface, (45, 52, 70), draw_s)
            pygame.draw.rect(surface, (30, 35, 48), draw_s, width=2)

        # Breakable pots
        for pot in self.pots:
            pot.draw(surface, off_x, off_y)

        # Projectiles
        for proj in self.projectiles:
            proj.draw(surface, off_x, off_y)

        # Enemies
        for enemy in self.enemies:
            enemy.draw(surface, off_x, off_y)

        # Particles
        self.particles.draw(surface, off_x, off_y)

        # Player
        if not self.is_dead:
            self._draw_player(surface, off_x, off_y)

            # Sword slash visual arc
            if self.is_attacking and self.sword_hitbox:
                self._draw_sword_slash(surface, off_x, off_y)

        # HUD and Overlays
        self._draw_hud(surface)

        # Game Over Overlay if player is dead
        if self.is_dead:
            self._draw_game_over(surface)

    def _draw_player(self, surface: pygame.Surface, off_x: int, off_y: int):
        px = int(self.player_x + off_x)
        py = int(self.player_y + off_y)

        # Invulnerability blinking
        if self.invulnerable_timer > 0 and int(pygame.time.get_ticks() / 60) % 2 == 0:
            return

        # Shadow
        shadow_surf = pygame.Surface((18, 6), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 100), (0, 0, 18, 6))
        surface.blit(shadow_surf, (px - 9, py + 4))

        # Tunic
        pygame.draw.rect(surface, COLOR_BLUE, (px - 7, py - 12, 14, 16), border_radius=3)
        # Head
        pygame.draw.circle(surface, (230, 185, 140), (px, py - 14), 6)

        # Directional Eyes
        fx, fy = self.facing
        eye_x = px + fx * 3
        eye_y = py - 14 + fy * 3
        pygame.draw.circle(surface, COLOR_WHITE, (eye_x, eye_y), 2)
        pygame.draw.circle(surface, COLOR_BLACK, (eye_x, eye_y), 1)

    def _draw_sword_slash(self, surface: pygame.Surface, off_x: int, off_y: int):
        hitbox = self.sword_hitbox.move(off_x, off_y)
        slash_surf = pygame.Surface((hitbox.width, hitbox.height), pygame.SRCALPHA)
        color_arc = (120, 230, 255, 200)

        fx, fy = self.facing
        if fx == 1:    # Right
            pygame.draw.arc(slash_surf, color_arc, (0, 0, hitbox.width, hitbox.height), -math.pi / 2, math.pi / 2, 4)
            pygame.draw.line(slash_surf, COLOR_WHITE, (0, hitbox.height // 2), (hitbox.width - 4, hitbox.height // 2), 2)
        elif fx == -1:  # Left
            pygame.draw.arc(slash_surf, color_arc, (0, 0, hitbox.width, hitbox.height), math.pi / 2, 3 * math.pi / 2, 4)
            pygame.draw.line(slash_surf, COLOR_WHITE, (hitbox.width, hitbox.height // 2), (4, hitbox.height // 2), 2)
        elif fy == 1:   # Down
            pygame.draw.arc(slash_surf, color_arc, (0, 0, hitbox.width, hitbox.height), math.pi, 2 * math.pi, 4)
            pygame.draw.line(slash_surf, COLOR_WHITE, (hitbox.width // 2, 0), (hitbox.width // 2, hitbox.height - 4), 2)
        elif fy == -1:  # Up
            pygame.draw.arc(slash_surf, color_arc, (0, 0, hitbox.width, hitbox.height), 0, math.pi, 4)
            pygame.draw.line(slash_surf, COLOR_WHITE, (hitbox.width // 2, hitbox.height), (hitbox.width // 2, 4), 2)

        surface.blit(slash_surf, hitbox.topleft)

    def _draw_hud(self, surface: pygame.Surface):
        # Header banner
        TextRenderer.draw_panel(surface, pygame.Rect(10, 8, 300, 26), bg_color=(20, 24, 34), border_color=COLOR_CYAN, border_width=1)
        TextRenderer.draw_text(surface, "STAGE 1: ZELDA SWORD COMBAT DEMO", 20, 14, size=16, color=COLOR_CYAN)

        # Hearts display (3 hearts total, 2 HP per heart)
        heart_x = 330
        for i in range(3):
            hp_for_heart = self.player_hp - (i * 2)
            if hp_for_heart >= 2:
                heart_color = COLOR_RED
            elif hp_for_heart == 1:
                heart_color = COLOR_PINK
            else:
                heart_color = COLOR_MID_GRAY

            pygame.draw.circle(surface, heart_color, (heart_x + i * 16, 20), 5)

        # Living enemies counter
        alive_count = sum(1 for e in self.enemies if not e.is_dead)
        status_color = COLOR_GREEN if alive_count == 0 else COLOR_GOLD
        enemy_text = "TODOS OS INIMIGOS DERROTADOS!" if alive_count == 0 else f"Inimigos Restantes: {alive_count}"
        TextRenderer.draw_text(surface, enemy_text, INTERNAL_WIDTH - 20, 14, size=16, color=status_color, align="topright")

        # Bottom controls banner
        footer = "[ESPAÇO / J] Cortar com a Espada  |  [ESC] Voltar ao Santuário  |  [R] Reiniciar Sala"
        TextRenderer.draw_text(surface, footer, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 16, size=15, color=COLOR_LIGHT_GRAY, align="center")

    def _draw_game_over(self, surface: pygame.Surface):
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((15, 10, 20, 180))
        surface.blit(overlay, (0, 0))

        box_w = 340
        box_h = 80
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = (INTERNAL_HEIGHT - box_h) // 2
        TextRenderer.draw_panel(surface, pygame.Rect(box_x, box_y, box_w, box_h), bg_color=(25, 20, 32), border_color=COLOR_RED, border_width=2)

        TextRenderer.draw_text(surface, "O HERÓI FOI DERROTADO", INTERNAL_WIDTH // 2, box_y + 16, size=20, color=COLOR_RED, align="center")
        TextRenderer.draw_text(surface, "[R] Tentar Novamente   |   [ESC] Voltar ao Santuário", INTERNAL_WIDTH // 2, box_y + 46, size=16, color=COLOR_WHITE, align="center")
