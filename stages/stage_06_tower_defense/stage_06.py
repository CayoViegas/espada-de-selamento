"""
STAGE 6: Tower Pinnacle (Pináculo da Torre).
Genre-Shifter: Side-Scroll Action Tower Defense (Terraria's Old One's Army style).
Step 1: Scrolling Tower Battlement, Central Tower & Sealed Doors, Hero Movement/Sword,
        8 Runic Turret Slots, Top Tactical Mini-Radar, and Magnetic Fragment Drops.
"""
from dataclasses import dataclass
import math
import random
import pygame
from core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_BLACK,
    COLOR_LIGHT_GRAY,
    COLOR_GREEN,
    COLOR_BLUE,
    COLOR_ORANGE,
    COLOR_PINK,
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ScreenShake, ParticleEmitter


@dataclass
class RunicSlot:
    """Preset turret foundation carved into the Tower Pinnacle parapet."""
    slot_id: int
    x: float
    y: float
    side: str  # "left" or "right"
    turret: object | None = None  # Populated in Step 2 (FixedTurret)


@dataclass
class FloatingCallout:
    """Temporary world-space combat or pickup text popup."""
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    timer: float


class FragmentDrop:
    """Glowing Etherian-style fragment dropped by foes; bounces on stone and magnetizes to the Hero."""
    GRAVITY = 720.0
    BOUNCE_DAMPING = 0.42
    FRICTION_GROUND = 0.84
    MAGNET_RADIUS = 72.0
    MAGNET_SPEED = 290.0
    PICKUP_RADIUS = 16.0
    LIFETIME = 22.0
    RADIUS = 4

    def __init__(self, x: float, y: float, value: int = 5):
        self.x = x
        self.y = y
        self.vx = random.uniform(-85.0, 85.0)
        self.vy = random.uniform(-220.0, -135.0)
        self.value = value
        self.age = 0.0
        self.is_collected = False
        self.is_expired = False

    def update(self, dt: float, ground_y: float, player_x: float, player_y: float) -> bool:
        """Advances bounce physics and magnetic pull; returns True on the frame the Hero collects it."""
        if self.is_collected or self.is_expired:
            return False

        self.age += dt
        if self.age >= self.LIFETIME:
            self.is_expired = True
            return False

        dist_x = player_x - self.x
        dist_y = (player_y - 14.0) - self.y
        dist = math.hypot(dist_x, dist_y)

        if dist <= self.PICKUP_RADIUS:
            self.is_collected = True
            return True

        if dist <= self.MAGNET_RADIUS and dist > 1e-3:
            # Smooth magnetic pull toward the Hero!
            pull = self.MAGNET_SPEED * (1.25 - (dist / self.MAGNET_RADIUS) * 0.45)
            self.vx = (dist_x / dist) * pull
            self.vy = (dist_y / dist) * pull
            self.x += self.vx * dt
            self.y += self.vy * dt
        else:
            self.vy += self.GRAVITY * dt
            self.x += self.vx * dt
            self.y += self.vy * dt
            if self.y >= ground_y - self.RADIUS:
                self.y = ground_y - self.RADIUS
                if abs(self.vy) > 45.0:
                    self.vy = -self.vy * self.BOUNCE_DAMPING
                else:
                    self.vy = 0.0
                self.vx *= self.FRICTION_GROUND

        return False

    def draw(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        if self.is_collected or self.is_expired:
            return
        # Blink gently in final 3 seconds before expiring
        if self.age > self.LIFETIME - 3.0 and int(self.age * 12) % 2 == 0:
            return

        bob = math.sin(self.age * 6.5) * 2.0 if abs(self.vy) < 1.0 else 0.0
        sx = int(self.x - cam_x + off_x)
        sy = int(self.y + bob + off_y)
        if sx < -16 or sx > INTERNAL_WIDTH + 16:
            return

        diamond = [(sx, sy - 6), (sx + 5, sy), (sx, sy + 6), (sx - 5, sy)]
        pygame.draw.polygon(surface, COLOR_CYAN, diamond)
        pygame.draw.polygon(surface, COLOR_WHITE, diamond, width=1)
        pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), 2)


class PracticeCrystal:
    """Temporary Step 1 sparring target on each flank to test sword slashes and Fragment drops."""
    MAX_HP = 6
    RESPAWN_TIME = 3.2
    WIDTH = 22
    HEIGHT = 34

    def __init__(self, x: float, ground_y: float):
        self.x = x
        self.ground_y = ground_y
        self.hp = self.MAX_HP
        self.flash_timer = 0.0
        self.respawn_timer = 0.0
        self.anim_time = random.uniform(0.0, 6.28)

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.ground_y - self.HEIGHT - 6),
            self.WIDTH,
            self.HEIGHT,
        )

    def take_damage(self, amount: int) -> bool:
        """Applies sword damage; returns True if shattered on this hit."""
        if not self.is_alive:
            return False
        self.hp = max(0, self.hp - amount)
        self.flash_timer = 0.14
        if self.hp <= 0:
            self.respawn_timer = self.RESPAWN_TIME
            return True
        return False

    def update(self, dt: float):
        self.anim_time += dt
        if self.flash_timer > 0:
            self.flash_timer -= dt
        if not self.is_alive:
            self.respawn_timer -= dt
            if self.respawn_timer <= 0:
                self.hp = self.MAX_HP

    def draw(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        if not self.is_alive:
            return
        bob = int(math.sin(self.anim_time * 3.8) * 3)
        sx = int(self.x - cam_x + off_x)
        sy = int(self.ground_y - 24 + bob + off_y)
        if sx < -30 or sx > INTERNAL_WIDTH + 30:
            return

        body_col = COLOR_WHITE if self.flash_timer > 0 else COLOR_PURPLE
        edge_col = COLOR_GOLD if self.flash_timer > 0 else COLOR_PINK
        pts = [
            (sx, sy - 17),
            (sx + 10, sy - 4),
            (sx + 7, sy + 14),
            (sx, sy + 18),
            (sx - 7, sy + 14),
            (sx - 10, sy - 4),
        ]
        pygame.draw.polygon(surface, body_col, pts)
        pygame.draw.polygon(surface, edge_col, pts, width=2)
        pygame.draw.line(surface, COLOR_CYAN, (sx, sy - 10), (sx, sy + 10), 2)

        # Mini HP bar above crystal
        bw = 26
        fill = int(bw * (self.hp / self.MAX_HP))
        pygame.draw.rect(surface, COLOR_DARK_GRAY, (sx - bw // 2, sy - 24, bw, 4))
        pygame.draw.rect(surface, COLOR_PINK, (sx - bw // 2, sy - 24, fill, 4))


class Stage06TowerDefense(BaseStage):
    """Stage 6: Tower Pinnacle - Side-Scroll Action Tower Defense (Old One's Army style)."""
    # World & Arena Dimensions
    WORLD_WIDTH = 1120.0
    GROUND_Y = 296.0
    TOWER_X = 560.0
    TOWER_WIDTH = 92
    TOWER_MAX_HP = 100
    LEFT_PORTAL_X = 62.0
    RIGHT_PORTAL_X = 1058.0
    PLAYABLE_MIN_X = 36.0
    PLAYABLE_MAX_X = 1084.0

    # Runic Turret Slot X Coordinates (4 on Left Flank, 4 on Right Flank)
    RUNIC_SLOT_XS = (180.0, 280.0, 380.0, 470.0, 650.0, 740.0, 840.0, 940.0)
    SLOT_INTERACT_RADIUS = 28.0

    # Hero Physics & Combat Constants
    HERO_WIDTH = 16
    HERO_HEIGHT = 28
    HERO_SPEED = 215.0
    HERO_JUMP_VY = -345.0
    HERO_GRAVITY = 960.0
    HERO_MAX_HP = 6
    HERO_INVULN_TIME = 0.85

    SWORD_DURATION = 0.16
    SWORD_COOLDOWN = 0.24
    SWORD_REACH_W = 42
    SWORD_REACH_H = 30
    SWORD_DAMAGE = 2

    # Economy & Camera Constants
    STARTING_FRAGMENTS = 20
    CAMERA_SMOOTH_SPEED = 8.5

    # Palette (Stormy Twilight Tower Pinnacle)
    COLOR_SKY_TOP = (14, 16, 30)
    COLOR_SKY_HORIZON = (28, 24, 46)
    COLOR_MOUNTAIN_FAR = (22, 20, 38)
    COLOR_PARAPET_STONE = (52, 54, 72)
    COLOR_PARAPET_DARK = (34, 36, 50)
    COLOR_PARAPET_TRIM = (88, 92, 118)
    COLOR_TOWER_STONE = (58, 56, 78)
    COLOR_TOWER_SHADOW = (38, 36, 54)
    COLOR_TOWER_DOOR = (30, 24, 38)

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        # Central Tower & Sealed Doors State
        self.tower_hp = self.TOWER_MAX_HP
        self.tower_flash_timer = 0.0
        self.doors_open = False

        # Hero State
        self.player_x = self.TOWER_X
        self.player_y = self.GROUND_Y
        self.player_vx = 0.0
        self.player_vy = 0.0
        self.facing = 1  # 1 = right, -1 = left
        self.is_grounded = True
        self.hero_hp = self.HERO_MAX_HP
        self.hero_invuln_timer = 0.0
        self.is_dead = False

        # Sword Swing State
        self.is_attacking = False
        self.attack_timer = 0.0
        self.attack_cooldown = 0.0
        self.hit_targets_this_swing: set[int] = set()

        # Economy, Runic Slots & Drops
        self.fragments = self.STARTING_FRAGMENTS
        self.slots: list[RunicSlot] = []
        self.active_slot: RunicSlot | None = None
        self.drops: list[FragmentDrop] = []
        self.practice_crystals: list[PracticeCrystal] = []

        # Camera & Visual Juice
        self.camera_x = self._compute_target_camera_x()
        self.shake = ScreenShake()
        self.particles = ParticleEmitter()
        self.callouts: list[FloatingCallout] = []
        self.hitstop = 0
        self.anim_time = 0.0

        rng = random.Random(601)
        self.stars = [(rng.randint(0, int(self.WORLD_WIDTH)), rng.randint(46, 178)) for _ in range(52)]

        self._reset_stage()

    def _reset_stage(self):
        """Resets Tower Pinnacle state, Hero position, Runic Slots, and Step 1 sparring crystals."""
        self.tower_hp = self.TOWER_MAX_HP
        self.tower_flash_timer = 0.0
        self.doors_open = False

        self.player_x = self.TOWER_X
        self.player_y = self.GROUND_Y
        self.player_vx = 0.0
        self.player_vy = 0.0
        self.facing = 1
        self.is_grounded = True
        self.hero_hp = self.HERO_MAX_HP
        self.hero_invuln_timer = 0.0
        self.is_dead = False

        self.is_attacking = False
        self.attack_timer = 0.0
        self.attack_cooldown = 0.0
        self.hit_targets_this_swing.clear()

        self.fragments = self.STARTING_FRAGMENTS
        self.slots = [
            RunicSlot(
                slot_id=idx,
                x=sx,
                y=self.GROUND_Y,
                side="left" if sx < self.TOWER_X else "right",
            )
            for idx, sx in enumerate(self.RUNIC_SLOT_XS)
        ]
        self.active_slot = None
        self.drops.clear()
        self.callouts.clear()
        self.hitstop = 0

        # Step 1 Practice Void Crystals on both flanks (replaced by 5-Wave Enemies in Step 3)
        self.practice_crystals = [
            PracticeCrystal(330.0, self.GROUND_Y),
            PracticeCrystal(790.0, self.GROUND_Y),
        ]

        self.camera_x = self._compute_target_camera_x()

    def enter(self, previous_stage_id: str | None = None):
        self._reset_stage()

    def exit(self):
        pass

    def handle_event(self, event: pygame.event.Event):
        pass

    def _compute_target_camera_x(self) -> float:
        """Clamps horizontal camera centered on the Hero inside the 1120px battlement."""
        target = self.player_x - INTERNAL_WIDTH * 0.5
        return max(0.0, min(self.WORLD_WIDTH - INTERNAL_WIDTH, target))

    def get_player_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.player_x - self.HERO_WIDTH // 2),
            int(self.player_y - self.HERO_HEIGHT),
            self.HERO_WIDTH,
            self.HERO_HEIGHT,
        )

    def get_sword_hitbox(self) -> pygame.Rect | None:
        """Returns active directional Sealing Sword slash hitbox in world coordinates."""
        if not self.is_attacking:
            return None
        if self.facing >= 0:
            left = int(self.player_x + 4)
        else:
            left = int(self.player_x - 4 - self.SWORD_REACH_W)
        top = int(self.player_y - self.HERO_HEIGHT - 2)
        return pygame.Rect(left, top, self.SWORD_REACH_W, self.SWORD_REACH_H)

    def spawn_fragments(self, x: float, y: float, count: int = 3, value_each: int = 5):
        """Spawns bouncing magnetic Fragment drops at the given world coordinates."""
        for _ in range(count):
            self.drops.append(FragmentDrop(x, y, value=value_each))

    def update(self, dt: float):
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return

        if self.input_manager.just_pressed("RESET"):
            self._reset_stage()
            return

        self.anim_time += dt

        if self.hitstop > 0:
            self.hitstop -= 1
            return

        self.shake.update(dt)
        self.particles.update(dt)

        if self.tower_flash_timer > 0:
            self.tower_flash_timer -= dt
        if self.hero_invuln_timer > 0:
            self.hero_invuln_timer -= dt

        # Update floating world callouts
        alive_callouts: list[FloatingCallout] = []
        for c in self.callouts:
            c.timer -= dt
            c.y -= 26.0 * dt
            if c.timer > 0:
                alive_callouts.append(c)
        self.callouts = alive_callouts

        if self.is_dead:
            return

        # 1. Update Hero movement, jump, sword slash, and nearby Runic Slot detection
        self._update_player(dt)
        self._update_active_slot()

        # 2. Update Step 1 Practice Void Crystals & Sword Hits
        self._update_practice_crystals(dt)

        # 3. Update Bouncing / Magnetic Fragment Drops
        self._update_drops(dt)

        # 4. Ambient Void Portal Particles
        if random.random() < 0.25:
            px = random.choice([self.LEFT_PORTAL_X, self.RIGHT_PORTAL_X])
            self.particles.burst(
                px + random.uniform(-10, 10),
                self.GROUND_Y - random.uniform(12, 54),
                count=1,
                color=COLOR_PURPLE if random.random() < 0.7 else COLOR_PINK,
                speed=34.0,
                size=2.0,
            )

        # 5. Smooth Horizontal Camera Follow
        target_cam = self._compute_target_camera_x()
        self.camera_x += (target_cam - self.camera_x) * min(1.0, self.CAMERA_SMOOTH_SPEED * dt)

    def _update_player(self, dt: float):
        """Processes side-scroll Hero movement, jump gravity, and directional sword attack."""
        held = self.input_manager.current_keys
        pressed = self.input_manager.just_pressed_keys

        move_x = 0
        if pygame.K_LEFT in held or pygame.K_a in held:
            move_x -= 1
        if pygame.K_RIGHT in held or pygame.K_d in held:
            move_x += 1

        if move_x != 0:
            self.facing = move_x
        self.player_vx = move_x * self.HERO_SPEED

        jump_pressed = (
            pygame.K_z in pressed
            or pygame.K_w in pressed
            or pygame.K_UP in pressed
            or pygame.K_SPACE in pressed
        )
        if jump_pressed and self.is_grounded:
            self.player_vy = self.HERO_JUMP_VY
            self.is_grounded = False
            self.particles.burst(self.player_x, self.GROUND_Y - 2, count=6, color=COLOR_LIGHT_GRAY, speed=65.0, size=2.0)

        # Gravity & Ground Collision
        self.player_vy += self.HERO_GRAVITY * dt
        self.player_x += self.player_vx * dt
        self.player_y += self.player_vy * dt

        self.player_x = max(self.PLAYABLE_MIN_X, min(self.PLAYABLE_MAX_X, self.player_x))
        if self.player_y >= self.GROUND_Y:
            self.player_y = self.GROUND_Y
            self.player_vy = 0.0
            self.is_grounded = True

        # Sword Swing Timer & Cooldown
        if self.attack_cooldown > 0:
            self.attack_cooldown -= dt

        attack_pressed = pygame.K_x in pressed or pygame.K_j in pressed
        if attack_pressed and not self.is_attacking and self.attack_cooldown <= 0:
            self.is_attacking = True
            self.attack_timer = self.SWORD_DURATION
            self.attack_cooldown = self.SWORD_COOLDOWN
            self.hit_targets_this_swing.clear()

        if self.is_attacking:
            self.attack_timer -= dt
            if self.attack_timer <= 0:
                self.is_attacking = False

    def _update_active_slot(self):
        """Identifies the closest Runic Turret Slot within interaction range of the Hero."""
        best_slot: RunicSlot | None = None
        best_dist = self.SLOT_INTERACT_RADIUS
        for slot in self.slots:
            dist = abs(self.player_x - slot.x)
            if dist <= best_dist:
                best_dist = dist
                best_slot = slot
        self.active_slot = best_slot

    def _update_practice_crystals(self, dt: float):
        """Resolves Hero sword hits on Step 1 Practice Crystals to drop test Fragments."""
        sword_hb = self.get_sword_hitbox()
        for crystal in self.practice_crystals:
            crystal.update(dt)
            if not crystal.is_alive or sword_hb is None:
                continue
            cid = id(crystal)
            if cid not in self.hit_targets_this_swing and sword_hb.colliderect(crystal.get_rect()):
                self.hit_targets_this_swing.add(cid)
                shattered = crystal.take_damage(self.SWORD_DAMAGE)
                self.hitstop = 2 if shattered else 1
                self.shake.trigger(duration=0.14 if shattered else 0.07, magnitude=3.5 if shattered else 1.8)
                self.particles.burst(crystal.x, self.GROUND_Y - 22, count=16 if shattered else 8, color=COLOR_PINK, speed=130.0, size=2.5)
                if shattered:
                    self.spawn_fragments(crystal.x, self.GROUND_Y - 20, count=3, value_each=5)
                    self.callouts.append(FloatingCallout(crystal.x, self.GROUND_Y - 46, "+FRAGMENTOS!", COLOR_CYAN, 0.75))

    def _update_drops(self, dt: float):
        """Updates all Fragment drops and adds collected values to the player's Fragment pool."""
        alive_drops: list[FragmentDrop] = []
        for drop in self.drops:
            collected = drop.update(dt, self.GROUND_Y, self.player_x, self.player_y)
            if collected:
                self.fragments += drop.value
                self.particles.burst(self.player_x, self.player_y - 16, count=6, color=COLOR_CYAN, speed=80.0, size=2.0)
                self.callouts.append(FloatingCallout(self.player_x, self.player_y - 34, f"+{drop.value}◆", COLOR_GOLD, 0.55))
            elif not drop.is_expired:
                alive_drops.append(drop)
        self.drops = alive_drops

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()
        cam_x = self.camera_x

        # 1. Twilight Sky, Stars & Parallax Distant Peaks
        self._draw_background(surface, cam_x, off_x, off_y)

        # 2. Central Pinnacle Tower & Massive Sealed Doors (Secret Trigger in Step 4!)
        self._draw_central_tower(surface, cam_x, off_x, off_y)

        # 3. Left & Right Void Portals
        self._draw_portal(surface, self.LEFT_PORTAL_X, cam_x, off_x, off_y)
        self._draw_portal(surface, self.RIGHT_PORTAL_X, cam_x, off_x, off_y)

        # 4. Stone Battlement Floor & 8 Glowing Runic Turret Slots
        self._draw_battlement_and_slots(surface, cam_x, off_x, off_y)

        # 5. Practice Void Crystals & Magnetic Fragment Drops
        for crystal in self.practice_crystals:
            crystal.draw(surface, cam_x, off_x, off_y)
        for drop in self.drops:
            drop.draw(surface, cam_x, off_x, off_y)

        # 6. Hero Defender & Sword Slash Arc
        self._draw_player(surface, cam_x, off_x, off_y)

        # 7. World Particles (offset by camera) & Floating Callouts
        self.particles.draw(surface, int(-cam_x + off_x), off_y)
        for c in self.callouts:
            sx = int(c.x - cam_x + off_x)
            sy = int(c.y + off_y)
            TextRenderer.draw_text(surface, c.text, sx, sy, size=12, color=c.color, align="center")

        # 8. Top HUD: Hero Vitality + Fragments, Tactical Mini-Radar, Tower HP & Controls Bar
        self._draw_hud(surface)

    def _draw_background(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        """Renders starry twilight sky and parallax mountain silhouettes behind the Tower Pinnacle."""
        surface.fill(self.COLOR_SKY_TOP)
        pygame.draw.rect(surface, self.COLOR_SKY_HORIZON, (0, 170, INTERNAL_WIDTH, INTERNAL_HEIGHT - 170))

        # Parallax twinkling stars (0.2x scroll)
        for idx, (sx, sy) in enumerate(self.stars):
            px = int((sx - cam_x * 0.20) % INTERNAL_WIDTH)
            col = COLOR_WHITE if (idx + int(self.anim_time * 3)) % 6 == 0 else (120, 130, 165)
            surface.set_at((px, sy), col)

        # Distant jagged peaks (0.35x scroll)
        peak_shift = int(cam_x * 0.35)
        peak_pts = [
            (0, INTERNAL_HEIGHT),
            (0 - peak_shift, 255),
            (160 - peak_shift, 196),
            (310 - peak_shift, 240),
            (490 - peak_shift, 182),
            (690 - peak_shift, 232),
            (890 - peak_shift, 190),
            (1140 - peak_shift, 246),
            (1260 - peak_shift, INTERNAL_HEIGHT),
        ]
        pygame.draw.polygon(surface, self.COLOR_MOUNTAIN_FAR, peak_pts)

    def _draw_central_tower(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        """Renders the Central Pinnacle Spire, Sealing Crystal core, and Sealed Stone Doors."""
        tx = int(self.TOWER_X - cam_x + off_x)
        gy = int(self.GROUND_Y + off_y)
        half_w = self.TOWER_WIDTH // 2

        if tx + half_w < -20 or tx - half_w > INTERNAL_WIDTH + 20:
            return

        body_col = COLOR_WHITE if self.tower_flash_timer > 0 else self.COLOR_TOWER_STONE
        # Main stone tower shaft rising toward the sky
        tower_rect = pygame.Rect(tx - half_w, 42 + off_y, self.TOWER_WIDTH, gy - (42 + off_y))
        pygame.draw.rect(surface, body_col, tower_rect)
        pygame.draw.rect(surface, self.COLOR_TOWER_SHADOW, (tx - half_w, 42 + off_y, 14, tower_rect.height))
        pygame.draw.rect(surface, self.COLOR_TOWER_SHADOW, (tx + half_w - 14, 42 + off_y, 14, tower_rect.height))
        pygame.draw.rect(surface, self.COLOR_PARAPET_TRIM, tower_rect, width=2)

        # Upper stone cornice & battlements
        pygame.draw.rect(surface, self.COLOR_PARAPET_TRIM, (tx - half_w - 6, 134 + off_y, self.TOWER_WIDTH + 12, 8))
        for cx in range(tx - half_w - 4, tx + half_w + 4, 16):
            pygame.draw.rect(surface, self.COLOR_TOWER_STONE, (cx, 124 + off_y, 10, 10))
            pygame.draw.rect(surface, self.COLOR_PARAPET_TRIM, (cx, 124 + off_y, 10, 10), width=1)

        # Glowing Sealing Crystal Shrine hovering in the upper arch
        arch_y = 178 + off_y
        pygame.draw.ellipse(surface, (18, 20, 34), (tx - 20, arch_y - 26, 40, 52))
        pygame.draw.ellipse(surface, COLOR_GOLD, (tx - 20, arch_y - 26, 40, 52), width=2)
        bob = int(math.sin(self.anim_time * 3.6) * 4)
        crystal_pts = [
            (tx, arch_y - 16 + bob),
            (tx + 9, arch_y + bob),
            (tx, arch_y + 16 + bob),
            (tx - 9, arch_y + bob),
        ]
        pygame.draw.polygon(surface, COLOR_CYAN, crystal_pts)
        pygame.draw.polygon(surface, COLOR_WHITE, crystal_pts, width=2)

        # Massive Sealed Tower Doors at ground level (opens in Step 4 secret!)
        door_w, door_h = 46, 58
        door_rect = pygame.Rect(tx - door_w // 2, gy - door_h, door_w, door_h)
        pygame.draw.rect(surface, self.COLOR_TOWER_DOOR, door_rect, border_top_left_radius=12, border_top_right_radius=12)
        pygame.draw.rect(surface, self.COLOR_PARAPET_TRIM, door_rect, width=2, border_top_left_radius=12, border_top_right_radius=12)
        # Vertical center seam & subtle ancient rune seal on locked doors
        pygame.draw.line(surface, (62, 58, 80), (tx, door_rect.top + 4), (tx, door_rect.bottom), 2)
        pygame.draw.circle(surface, (82, 72, 106), (tx, door_rect.centery + 2), 8, width=1)

    def _draw_portal(self, surface: pygame.Surface, world_x: float, cam_x: float, off_x: int, off_y: int):
        """Renders a swirling Etherian-style Void Portal on the left or right flank."""
        px = int(world_x - cam_x + off_x)
        gy = int(self.GROUND_Y + off_y)
        if px < -40 or px > INTERNAL_WIDTH + 40:
            return

        cy = gy - 36
        pulse = int(math.sin(self.anim_time * 4.5) * 3)
        aura = pygame.Surface((52, 76), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (150, 40, 210, 95), (2, 2, 48, 72))
        surface.blit(aura, (px - 26, cy - 38))

        pygame.draw.ellipse(surface, (46, 16, 74), (px - 16, cy - 30 - pulse // 2, 32, 60 + pulse))
        pygame.draw.ellipse(surface, COLOR_PURPLE, (px - 16, cy - 30 - pulse // 2, 32, 60 + pulse), width=3)
        pygame.draw.ellipse(surface, COLOR_PINK, (px - 9, cy - 20, 18, 40), width=2)
        pygame.draw.ellipse(surface, COLOR_WHITE, (px - 4, cy - 10, 8, 20))

    def _draw_battlement_and_slots(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        """Renders the stone battlement walkway and all 8 Runic Turret Slots."""
        gy = int(self.GROUND_Y + off_y)
        # Main floor slab
        pygame.draw.rect(surface, self.COLOR_PARAPET_STONE, (0, gy, INTERNAL_WIDTH, INTERNAL_HEIGHT - gy))
        pygame.draw.line(surface, self.COLOR_PARAPET_TRIM, (0, gy), (INTERNAL_WIDTH, gy), 3)

        # Repeating stone brick seams & low parapet crenellations
        brick_step = 40
        start_x = -(int(cam_x) % brick_step)
        for bx in range(start_x - brick_step, INTERNAL_WIDTH + brick_step, brick_step):
            pygame.draw.line(surface, self.COLOR_PARAPET_DARK, (bx + off_x, gy + 3), (bx + off_x, INTERNAL_HEIGHT), 2)
            pygame.draw.rect(surface, self.COLOR_PARAPET_DARK, (bx + 6 + off_x, gy + 12, 26, 14), width=1)

        # Draw 8 Runic Turret Slots carved into the walkway
        for slot in self.slots:
            sx = int(slot.x - cam_x + off_x)
            if sx < -32 or sx > INTERNAL_WIDTH + 32:
                continue
            is_active = (slot is self.active_slot)
            pad_col = COLOR_GOLD if is_active else COLOR_CYAN
            pygame.draw.rect(surface, (28, 34, 52), (sx - 18, gy - 3, 36, 7), border_radius=2)
            pygame.draw.rect(surface, pad_col, (sx - 18, gy - 3, 36, 7), width=2 if is_active else 1, border_radius=2)

            # Subtle upward runic shimmer when the Hero stands near an empty slot
            if is_active and slot.turret is None:
                glow = pygame.Surface((34, 24), pygame.SRCALPHA)
                alpha = int(75 + math.sin(self.anim_time * 7.0) * 30)
                glow.fill((*COLOR_GOLD, alpha))
                surface.blit(glow, (sx - 17, gy - 26))
                TextRenderer.draw_text(
                    surface,
                    "ENCAIXE RÚNICO (PASSO 2: TORRETA)",
                    sx,
                    gy - 42,
                    size=10,
                    color=COLOR_GOLD,
                    align="center",
                )

    def _draw_player(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        """Renders the Hero defender and directional Sealing Sword slash arc."""
        if self.hero_invuln_timer > 0 and int(pygame.time.get_ticks() / 65) % 2 == 1:
            return

        px = int(self.player_x - cam_x + off_x)
        py = int(self.player_y + off_y)

        # Ground shadow
        shadow = pygame.Surface((22, 6), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 110), (0, 0, 22, 6))
        surface.blit(shadow, (px - 11, int(self.GROUND_Y + off_y) - 2))

        # Hero body, cloak & head
        pygame.draw.rect(surface, COLOR_BLUE, (px - 6, py - 18, 12, 16), border_radius=3)
        pygame.draw.rect(surface, COLOR_CYAN, (px - 6, py - 18, 12, 5), border_radius=2)
        pygame.draw.circle(surface, (235, 200, 165), (px, py - 23), 5)
        pygame.draw.circle(surface, COLOR_WHITE, (px + self.facing * 2, py - 23), 1)

        # Held Sealing Sword or Active Slash Arc
        if self.is_attacking:
            hb = self.get_sword_hitbox()
            if hb is not None:
                sx = int(hb.left - cam_x + off_x)
                sy = int(hb.top + off_y)
                arc_surf = pygame.Surface((hb.width, hb.height), pygame.SRCALPHA)
                if self.facing >= 0:
                    pygame.draw.arc(arc_surf, (*COLOR_CYAN, 220), (-hb.width // 2, 0, int(hb.width * 1.45), hb.height), -1.1, 1.1, 7)
                    pygame.draw.arc(arc_surf, (*COLOR_WHITE, 245), (-hb.width // 2 + 2, 2, int(hb.width * 1.4), hb.height - 4), -0.95, 0.95, 3)
                else:
                    pygame.draw.arc(arc_surf, (*COLOR_CYAN, 220), (0, 0, int(hb.width * 1.45), hb.height), math.pi - 1.1, math.pi + 1.1, 7)
                    pygame.draw.arc(arc_surf, (*COLOR_WHITE, 245), (2, 2, int(hb.width * 1.4), hb.height - 4), math.pi - 0.95, math.pi + 0.95, 3)
                surface.blit(arc_surf, (sx, sy))
        else:
            sword_tip_x = px + self.facing * 14
            pygame.draw.line(surface, COLOR_GOLD, (px + self.facing * 4, py - 12), (sword_tip_x, py - 22), 2)

    def _draw_hud(self, surface: pygame.Surface):
        """Draws Hero HP & Fragments, Tactical Mini-Radar, Central Tower HP, and Controls Bar."""
        # Top-Left Panel: Hero HP + Fragment Pool
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(10, 6, 178, 40),
            bg_color=(16, 20, 32),
            border_color=COLOR_CYAN,
            border_width=1,
        )
        TextRenderer.draw_text(surface, "HERÓI", 16, 10, size=10, color=COLOR_PINK)
        for i in range(self.HERO_MAX_HP):
            hx = 58 + i * 14
            filled = i < self.hero_hp
            pygame.draw.rect(surface, COLOR_RED if filled else (42, 26, 36), (hx, 10, 10, 8), border_radius=2)
            pygame.draw.rect(surface, COLOR_PINK if filled else COLOR_DARK_GRAY, (hx, 10, 10, 8), width=1, border_radius=2)
        TextRenderer.draw_text(surface, f"◆ FRAGMENTOS: {self.fragments}", 16, 26, size=11, color=COLOR_GOLD)

        # Top-Center Panel: Tactical Mini-Radar of the Full 1120px Battlement!
        radar_w = 244
        radar_h = 40
        radar_x = (INTERNAL_WIDTH - radar_w) // 2
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(radar_x, 6, radar_w, radar_h),
            bg_color=(14, 18, 28),
            border_color=(64, 80, 108),
            border_width=1,
        )
        TextRenderer.draw_text(surface, "RADAR DO PINÁCULO (ESQ ◄ TORRE ► DIR)", radar_x + radar_w // 2, 9, size=9, color=COLOR_LIGHT_GRAY, align="center")

        track_x = radar_x + 12
        track_w = radar_w - 24
        track_y = 31
        pygame.draw.line(surface, COLOR_MID_GRAY, (track_x, track_y), (track_x + track_w, track_y), 2)

        def to_radar_x(wx: float) -> int:
            return track_x + int((wx / self.WORLD_WIDTH) * track_w)

        # Portals, Runic Slots, Central Tower, Practice Targets & Hero on Radar
        pygame.draw.circle(surface, COLOR_PURPLE, (to_radar_x(self.LEFT_PORTAL_X), track_y), 4)
        pygame.draw.circle(surface, COLOR_PURPLE, (to_radar_x(self.RIGHT_PORTAL_X), track_y), 4)
        for slot in self.slots:
            scol = COLOR_GOLD if slot is self.active_slot else (75, 110, 130)
            pygame.draw.rect(surface, scol, (to_radar_x(slot.x) - 1, track_y - 2, 3, 4))
        for crystal in self.practice_crystals:
            if crystal.is_alive:
                pygame.draw.circle(surface, COLOR_PINK, (to_radar_x(crystal.x), track_y - 5), 2)
        pygame.draw.rect(surface, COLOR_GOLD, (to_radar_x(self.TOWER_X) - 4, track_y - 9, 8, 10))
        pygame.draw.circle(surface, COLOR_CYAN, (to_radar_x(self.player_x), track_y - 4), 3)

        # Top-Right Panel: Central Tower Vitality Bar
        bar_w = 166
        bar_x = INTERNAL_WIDTH - bar_w - 18
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(bar_x - 8, 6, bar_w + 16, 40),
            bg_color=(18, 16, 30),
            border_color=COLOR_GOLD,
            border_width=1,
        )
        TextRenderer.draw_text(
            surface,
            f"TORRE ({self.tower_hp}/{self.TOWER_MAX_HP} HP)",
            bar_x + bar_w // 2,
            10,
            size=10,
            color=COLOR_GOLD,
            align="center",
        )
        pygame.draw.rect(surface, (30, 24, 42), (bar_x, 26, bar_w, 10))
        fill_w = max(0, int(bar_w * (self.tower_hp / self.TOWER_MAX_HP)))
        if fill_w > 0:
            pygame.draw.rect(surface, COLOR_CYAN, (bar_x, 26, fill_w, 10))
        pygame.draw.rect(surface, COLOR_GOLD, (bar_x, 26, bar_w, 10), width=1)

        # Bottom Controls Bar
        TextRenderer.draw_panel(
            surface,
            pygame.Rect((INTERNAL_WIDTH - 590) // 2, INTERNAL_HEIGHT - 22, 590, 19),
            bg_color=(14, 18, 28),
            border_color=(52, 68, 92),
            border_width=1,
        )
        hint = "[◄/►] Mover   [Z/ESPAÇO] Pular   [X/J] Espada (Quebre Cristais para Fragmentos!)   [R] Reset   [ESC] Santuário"
        TextRenderer.draw_text(surface, hint, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 17, size=10, color=COLOR_LIGHT_GRAY, align="center")
