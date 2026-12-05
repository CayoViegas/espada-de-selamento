"""
STAGE 6: Tower Pinnacle (Pináculo da Torre).
Genre-Shifter: Side-Scroll Action Tower Defense (Terraria's Old One's Army style).
Step 4 (Complete): 6th Cosmic Seal, Free-Roam Pinnacle Victory & Hidden Tower Doors Secret:
- Defend the Central Tower from both Left & Right Void Portals across 5 escalating waves:
  Scout, Shieldbearer, Flying Gargoyle, Explosive Sapper, Arcane Caster, and Wave 5 Siege Titan!
- Active Hero + Fixed Turrets (Nv. 1-3) + Autonomous Flying Swords (Nv. 1-3) powered by Fragments.
- Clearing Wave 5 releases the Sixth Cosmic Seal; standing completely still post-victory opens
  the sealed Central Tower Doors leading to Secret Stage 3 (Interior da Torre)!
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
from stages.stage_06_tower_defense.defenses import FixedTurret, TurretShot, FlyingSword
from stages.stage_06_tower_defense.enemies import TowerEnemy, EnemyBolt, WaveDirector


@dataclass
class RunicSlot:
    """Preset turret foundation carved into the Tower Pinnacle parapet."""
    slot_id: int
    x: float
    y: float
    side: str  # "left" or "right"
    turret: FixedTurret | None = None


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
    HERO_RESPAWN_TIME = 2.40
    WAVE_CLEAR_HEAL = 2
    WAVE_BANNER_DURATION = 2.60

    SWORD_DURATION = 0.16
    SWORD_COOLDOWN = 0.24
    SWORD_REACH_W = 42
    SWORD_REACH_H = 30
    SWORD_DAMAGE = 2

    # Economy, Camera, 6th Seal & Hidden Tower Doors Secret Constants
    STARTING_FRAGMENTS = 30
    STARTING_TURRET_SLOT_INDEX = 3  # Inner-left slot (x = 470) starts with 1 Fixed Turret Nv. 1
    CAMERA_SMOOTH_SPEED = 8.5

    SEAL_DESCEND_SPEED = 68.0
    SEAL_REST_Y = GROUND_Y - 34.0
    SEAL_PICKUP_RADIUS = 28.0
    SEAL_ORBIT_COUNT = 6

    SECRET_IDLE_FORESHADOW_TIME = 14.5
    SECRET_IDLE_THRESHOLD = 18.0
    DOOR_OPEN_DURATION = 1.4
    DOOR_INTERACT_RADIUS = 28.0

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

        # Central Tower, 6th Cosmic Seal & Hidden Sealed Doors State
        self.tower_hp = self.TOWER_MAX_HP
        self.tower_flash_timer = 0.0
        self.seal_spawned = False
        self.seal_collected = False
        self.seal_y = self.GROUND_Y - 118.0
        self.post_victory_idle_timer = 0.0
        self.secret_foreshadowed = False
        self.doors_open = False
        self.door_open_progress = 0.0

        # Hero State
        self.player_x = self.TOWER_X
        self.player_y = self.GROUND_Y
        self.player_vx = 0.0
        self.player_vy = 0.0
        self.facing = 1  # 1 = right, -1 = left
        self.is_grounded = True
        self.hero_hp = self.HERO_MAX_HP
        self.hero_invuln_timer = 0.0
        self.hero_respawn_timer = 0.0
        self.is_tower_destroyed = False

        # Sword Swing State
        self.is_attacking = False
        self.attack_timer = 0.0
        self.attack_cooldown = 0.0
        self.hit_targets_this_swing: set[int] = set()

        # Economy, Runic Slots, Defenses, Waves & Enemies
        self.fragments = self.STARTING_FRAGMENTS
        self.slots: list[RunicSlot] = []
        self.active_slot: RunicSlot | None = None
        self.turret_shots: list[TurretShot] = []
        self.flying_swords: list[FlyingSword] = []
        self.sword_drone_level = 1
        self.drops: list[FragmentDrop] = []
        self.wave_director = WaveDirector()
        self.enemies: list[TowerEnemy] = []
        self.enemy_bolts: list[EnemyBolt] = []
        self.enemies_defeated = 0

        # Camera, Wave Banner & Visual Juice
        self.camera_x = self._compute_target_camera_x()
        self.shake = ScreenShake()
        self.particles = ParticleEmitter()
        self.callouts: list[FloatingCallout] = []
        self.wave_banner_text = ""
        self.wave_banner_timer = 0.0
        self.wave_banner_color = COLOR_GOLD
        self.hitstop = 0
        self.anim_time = 0.0

        rng = random.Random(601)
        self.stars = [(rng.randint(0, int(self.WORLD_WIDTH)), rng.randint(46, 178)) for _ in range(52)]

        self._reset_stage()

    def _reset_stage(self):
        """Resets Tower Pinnacle state, Hero position, Runic Slots, Defenses, and 5-Wave Director."""
        self.tower_hp = self.TOWER_MAX_HP
        self.tower_flash_timer = 0.0
        self.seal_spawned = False
        self.seal_collected = False
        self.seal_y = self.GROUND_Y - 118.0
        self.post_victory_idle_timer = 0.0
        self.secret_foreshadowed = False
        self.doors_open = False
        self.door_open_progress = 0.0

        self.player_x = self.TOWER_X
        self.player_y = self.GROUND_Y
        self.player_vx = 0.0
        self.player_vy = 0.0
        self.facing = 1
        self.is_grounded = True
        self.hero_hp = self.HERO_MAX_HP
        self.hero_invuln_timer = 0.0
        self.hero_respawn_timer = 0.0
        self.is_tower_destroyed = False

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
        # Starting Loadout: 1 Fixed Turret (Nv. 1) + 1 Flying Sword Drone (Nv. 1)
        start_slot = self.slots[self.STARTING_TURRET_SLOT_INDEX]
        start_slot.turret = FixedTurret(start_slot.x, self.GROUND_Y, start_slot.side, level=1)

        self.turret_shots.clear()
        self.sword_drone_level = 1
        self.flying_swords = [FlyingSword(self.TOWER_X + 20.0, self.GROUND_Y - 48.0, drone_index=0)]

        self.active_slot = None
        self.drops.clear()
        self.wave_director.reset()
        self.enemies.clear()
        self.enemy_bolts.clear()
        self.enemies_defeated = 0
        self.callouts.clear()
        self.wave_banner_text = "PREPARE AS DEFESAS! [ENTER] INICIAR ONDA 1"
        self.wave_banner_timer = 3.0
        self.wave_banner_color = COLOR_CYAN
        self.hitstop = 0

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
        if self.wave_banner_timer > 0:
            self.wave_banner_timer -= dt

        # Update floating world callouts
        alive_callouts: list[FloatingCallout] = []
        for c in self.callouts:
            c.timer -= dt
            c.y -= 26.0 * dt
            if c.timer > 0:
                alive_callouts.append(c)
        self.callouts = alive_callouts

        if self.is_tower_destroyed:
            return

        # 0. Allow [ENTER] to skip inter-wave prep countdown immediately!
        if pygame.K_RETURN in self.input_manager.just_pressed_keys and self.wave_director.in_prep:
            banner = self.wave_director.skip_prep()
            if banner:
                self._trigger_wave_banner(banner, COLOR_ORANGE)

        # 1. Update Hero movement/combat (or brief Tower respawn timer if knocked out)
        if self.hero_respawn_timer > 0:
            self.hero_respawn_timer -= dt
            if self.hero_respawn_timer <= 0:
                self.hero_hp = self.HERO_MAX_HP
                self.hero_invuln_timer = 1.4
                self.player_x = self.TOWER_X
                self.player_y = self.GROUND_Y
                self.particles.burst(self.player_x, self.player_y - 16, count=18, color=COLOR_CYAN, speed=110.0, size=2.5)
                self.callouts.append(FloatingCallout(self.player_x, self.player_y - 40, "HEROI RETORNOU!", COLOR_CYAN, 0.90))
        else:
            self._update_player(dt)
            self._update_active_slot()
            self._handle_defense_purchases()

        # 2. Update 5-Wave Dual-Flank Director
        self._update_waves(dt)

        # 3. Update Enemies, Hero Sword Hits, Contact & Arcane Bolts
        self._update_enemies(dt)
        self._update_enemy_bolts(dt)

        # 4. Update Fixed Turrets, Turret Shots & Autonomous Flying Sword Drones
        self._update_defenses(dt)

        # 5. Update Bouncing / Magnetic Fragment Drops
        self._update_drops(dt)

        # 6. Update Sixth Cosmic Seal Descent/Collection & Hidden Post-Victory Tower Doors Secret
        self._update_sixth_seal(dt)
        self._update_secret_tower_doors(dt)

        # 7. Ambient Void Portal Particles (stops once portals collapse after Wave 5!)
        if not self.wave_director.all_waves_cleared and random.random() < 0.28:
            px = random.choice([self.LEFT_PORTAL_X, self.RIGHT_PORTAL_X])
            self.particles.burst(
                px + random.uniform(-10, 10),
                self.GROUND_Y - random.uniform(12, 54),
                count=1,
                color=COLOR_PURPLE if random.random() < 0.7 else COLOR_PINK,
                speed=34.0,
                size=2.0,
            )

        # 8. Smooth Horizontal Camera Follow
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

    def _handle_defense_purchases(self):
        """Processes Fragment purchases for Fixed Turrets ([1]/[E]) and Flying Swords ([2]/[3])."""
        pressed = self.input_manager.just_pressed_keys

        # [1] or [E]: Build, Upgrade (Nv. 1 -> 2 -> 3), or Repair Fixed Turret on active Runic Slot
        if pygame.K_1 in pressed or pygame.K_e in pressed:
            if self.active_slot is None:
                self.callouts.append(FloatingCallout(self.player_x, self.player_y - 38, "VÁ ATÉ UM ENCAIXE!", COLOR_ORANGE, 0.75))
            else:
                self._interact_with_slot(self.active_slot)

        # [2]: Buy an additional Flying Sword Drone (up to MAX_SWORDS)
        if pygame.K_2 in pressed:
            if len(self.flying_swords) >= FlyingSword.MAX_SWORDS:
                self.callouts.append(FloatingCallout(self.player_x, self.player_y - 38, "MÁXIMO DE ESPADAS!", COLOR_GOLD, 0.75))
            elif self.fragments < FlyingSword.BUY_COST:
                self.callouts.append(FloatingCallout(self.player_x, self.player_y - 38, f"PRECISA {FlyingSword.BUY_COST}◆!", COLOR_RED, 0.75))
            else:
                self.fragments -= FlyingSword.BUY_COST
                idx = len(self.flying_swords)
                self.flying_swords.append(FlyingSword(self.player_x, self.player_y - 42.0, drone_index=idx))
                self.particles.burst(self.player_x, self.player_y - 38.0, count=18, color=COLOR_CYAN, speed=115.0, size=2.5)
                self.callouts.append(FloatingCallout(self.player_x, self.player_y - 44, f"+ESPADA VOADORA ({idx + 1})!", COLOR_CYAN, 0.90))

        # [3]: Upgrade global Flying Sword Speed Tier (Nv. 1 -> Nv. 2 -> Nv. 3)
        if pygame.K_3 in pressed:
            cost = FlyingSword.UPGRADE_COSTS.get(self.sword_drone_level)
            if cost is None:
                self.callouts.append(FloatingCallout(self.player_x, self.player_y - 38, "ESPADAS VELOCIDADE MÁX!", COLOR_GOLD, 0.75))
            elif self.fragments < cost:
                self.callouts.append(FloatingCallout(self.player_x, self.player_y - 38, f"PRECISA {cost}◆!", COLOR_RED, 0.75))
            else:
                self.fragments -= cost
                self.sword_drone_level += 1
                self.shake.trigger(duration=0.14, magnitude=3.0)
                for sword in self.flying_swords:
                    self.particles.burst(sword.x, sword.y, count=14, color=COLOR_GOLD, speed=120.0, size=2.5)
                self.callouts.append(
                    FloatingCallout(self.player_x, self.player_y - 44, f"★ ESPADAS NV.{self.sword_drone_level} (+VEL)! ★", COLOR_GOLD, 1.0)
                )

    def _interact_with_slot(self, slot: RunicSlot):
        """Builds, upgrades, or repairs a FixedTurret on the given RunicSlot using Fragments."""
        turret = slot.turret
        if turret is None or not turret.is_alive:
            cost = FixedTurret.BUILD_COST
            if self.fragments < cost:
                self.callouts.append(FloatingCallout(slot.x, self.GROUND_Y - 40, f"PRECISA {cost}◆!", COLOR_RED, 0.75))
                return
            self.fragments -= cost
            slot.turret = FixedTurret(slot.x, self.GROUND_Y, slot.side, level=1)
            self.particles.burst(slot.x, self.GROUND_Y - 16, count=18, color=COLOR_CYAN, speed=110.0, size=2.5)
            self.callouts.append(FloatingCallout(slot.x, self.GROUND_Y - 46, "TORRETA NV.1 CONSTRUÍDA!", COLOR_CYAN, 0.90))
            return

        upgrade_cost = turret.get_upgrade_cost()
        if upgrade_cost is not None:
            if self.fragments < upgrade_cost:
                self.callouts.append(FloatingCallout(slot.x, self.GROUND_Y - 44, f"PRECISA {upgrade_cost}◆!", COLOR_RED, 0.75))
                return
            self.fragments -= upgrade_cost
            turret.upgrade()
            self.shake.trigger(duration=0.14, magnitude=3.0)
            self.particles.burst(slot.x, self.GROUND_Y - 22, count=22, color=COLOR_GOLD, speed=130.0, size=3.0)
            self.callouts.append(FloatingCallout(slot.x, self.GROUND_Y - 50, f"★ TORRETA NV.{turret.level}! ★", COLOR_GOLD, 0.95))
            return

        if turret.hp < turret.max_hp:
            if self.fragments < FixedTurret.REPAIR_COST:
                self.callouts.append(FloatingCallout(slot.x, self.GROUND_Y - 44, f"PRECISA {FixedTurret.REPAIR_COST}◆!", COLOR_RED, 0.75))
                return
            self.fragments -= FixedTurret.REPAIR_COST
            turret.repair()
            self.particles.burst(slot.x, self.GROUND_Y - 22, count=14, color=COLOR_GREEN, speed=95.0, size=2.5)
            self.callouts.append(FloatingCallout(slot.x, self.GROUND_Y - 50, "TORRETA REPARADA!", COLOR_GREEN, 0.85))
        else:
            self.callouts.append(FloatingCallout(slot.x, self.GROUND_Y - 48, "TORRETA NV. MÁXIMO!", COLOR_GOLD, 0.70))

    def _trigger_wave_banner(self, text: str, color: tuple[int, int, int]):
        self.wave_banner_text = text
        self.wave_banner_color = color
        self.wave_banner_timer = self.WAVE_BANNER_DURATION

    def _get_active_targets(self) -> list:
        """Returns all active enemies for Turrets and Flying Swords."""
        return self.enemies

    def _on_target_shattered(self, enemy: TowerEnemy):
        """Handles Fragment drops and death burst when an enemy is defeated."""
        self.enemies_defeated += 1
        tx, ty = enemy.get_target_point()
        if enemy.is_boss:
            self.shake.trigger(duration=0.42, magnitude=6.5)
            self.particles.burst(tx, ty, count=38, color=COLOR_GOLD, speed=200.0, size=3.8)
            self.particles.burst(tx, ty, count=26, color=COLOR_RED, speed=175.0, size=3.5)
            self.callouts.append(FloatingCallout(tx, ty - 34, "TITA DO CERCO ABATIDO!", COLOR_GOLD, 1.3))
        else:
            burst_col = COLOR_ORANGE if enemy.kind == TowerEnemy.KIND_SAPPER else COLOR_PINK
            self.particles.burst(tx, ty, count=14, color=burst_col, speed=125.0, size=2.5)
        self.spawn_fragments(tx, ty, count=enemy.drop_count, value_each=enemy.drop_value)

    def _update_waves(self, dt: float):
        """Advances the 5-Wave Director, spawning foes from Left & Right Void Portals."""
        spawned, banner, wave_cleared = self.wave_director.update(
            dt,
            self.enemies,
            self.LEFT_PORTAL_X,
            self.RIGHT_PORTAL_X,
            self.GROUND_Y,
            self.TOWER_X,
        )
        for enemy in spawned:
            self.enemies.append(enemy)
            tx, ty = enemy.get_target_point()
            self.particles.burst(tx, ty, count=10, color=COLOR_PURPLE, speed=95.0, size=2.5)

        if wave_cleared:
            # Reward player with +2 Hero HP between waves
            self.hero_hp = min(self.HERO_MAX_HP, self.hero_hp + self.WAVE_CLEAR_HEAL)
            self.shake.trigger(duration=0.22, magnitude=4.0)
            if self.wave_director.all_waves_cleared:
                self.enemy_bolts.clear()
                self.seal_spawned = True
                self.seal_collected = False
                self.seal_y = self.GROUND_Y - 118.0
                self.particles.burst(self.LEFT_PORTAL_X, self.GROUND_Y - 36, count=24, color=COLOR_PURPLE, speed=165.0, size=3.0)
                self.particles.burst(self.RIGHT_PORTAL_X, self.GROUND_Y - 36, count=24, color=COLOR_PURPLE, speed=165.0, size=3.0)
                self.particles.burst(self.TOWER_X, self.GROUND_Y - 118, count=36, color=COLOR_GOLD, speed=180.0, size=3.5)
                self.particles.burst(self.TOWER_X, self.GROUND_Y - 118, count=24, color=COLOR_CYAN, speed=150.0, size=3.0)
                self._trigger_wave_banner("TODAS AS ONDAS VENCIDAS! COLETE O 6o SELO!", COLOR_GOLD)
            elif banner:
                self._trigger_wave_banner(banner, COLOR_GREEN)
        elif banner:
            b_col = COLOR_RED if self.wave_director.current_wave == WaveDirector.TOTAL_WAVES else COLOR_ORANGE
            self._trigger_wave_banner(banner, b_col)

    def _update_enemies(self, dt: float):
        """Updates all active enemies, Hero sword strikes, enemy-to-hero contact, and Tower/Turret hits."""
        sword_hb = self.get_sword_hitbox() if self.hero_respawn_timer <= 0 else None
        player_rect = self.get_player_rect()
        alive_enemies: list[TowerEnemy] = []

        for enemy in self.enemies:
            if not enemy.is_alive:
                continue

            # 1. Hero Sealing Sword Slash vs Enemy
            if sword_hb is not None:
                eid = id(enemy)
                if eid not in self.hit_targets_this_swing and sword_hb.colliderect(enemy.get_rect()):
                    self.hit_targets_this_swing.add(eid)
                    killed = enemy.take_damage(self.SWORD_DAMAGE)
                    # Light knockback away from the Hero on non-boss foes
                    if not enemy.is_boss:
                        enemy.x += self.facing * 12.0
                    self.hitstop = 2 if killed else 1
                    self.shake.trigger(duration=0.12 if killed else 0.06, magnitude=3.0 if killed else 1.5)
                    if killed:
                        self._on_target_shattered(enemy)
                        continue
                    tx, ty = enemy.get_target_point()
                    self.particles.burst(tx, ty, count=7, color=COLOR_CYAN, speed=105.0, size=2.2)

            # 2. Enemy Movement, Turret Attack, Tower Attack & Caster Bolt Firing
            tower_dmg, hit_turret, bolt = enemy.update(dt, self.slots, self.particles)
            if bolt is not None:
                self.enemy_bolts.append(bolt)
            if hit_turret is not None and not hit_turret.is_alive:
                self.shake.trigger(duration=0.24, magnitude=5.0)
                self.particles.burst(hit_turret.x, hit_turret.turret_y, count=22, color=COLOR_ORANGE, speed=145.0, size=3.0)
                self.callouts.append(FloatingCallout(hit_turret.x, hit_turret.turret_y - 24, "TORRETA DESTRUIDA!", COLOR_RED, 0.95))
            if tower_dmg > 0:
                self._damage_tower(tower_dmg)

            # If Sapper self-destructed on Turret/Tower, skip Hero contact & skip keeping alive
            if not enemy.is_alive:
                continue

            # 3. Enemy Contact Damage on Active Hero
            if self.hero_respawn_timer <= 0 and self.hero_invuln_timer <= 0:
                if player_rect.colliderect(enemy.get_rect()):
                    self._damage_hero(knock_dir=-enemy.direction if enemy.direction != 0 else -1)

            if enemy.is_alive:
                alive_enemies.append(enemy)

        self.enemies = alive_enemies

    def _update_enemy_bolts(self, dt: float):
        """Updates dark Caster bolts: sliceable by Hero sword, damages Turrets, Hero, or Central Tower."""
        sword_hb = self.get_sword_hitbox() if self.hero_respawn_timer <= 0 else None
        player_rect = self.get_player_rect()
        tower_rect = pygame.Rect(int(self.TOWER_X - self.TOWER_WIDTH // 2), int(self.GROUND_Y - 120), self.TOWER_WIDTH, 120)
        alive_bolts: list[EnemyBolt] = []

        for bolt in self.enemy_bolts:
            bolt.update(dt, self.WORLD_WIDTH)
            if bolt.is_destroyed:
                continue
            brect = bolt.get_rect()

            # Hero sword can cleanly slice enemy bolts out of the air!
            if sword_hb is not None and sword_hb.colliderect(brect):
                bolt.is_destroyed = True
                self.particles.burst(bolt.x, bolt.y, count=10, color=COLOR_CYAN, speed=110.0, size=2.2)
                self.callouts.append(FloatingCallout(bolt.x, bolt.y - 16, "CORTADO!", COLOR_CYAN, 0.50))
                continue

            # Check hit against deployed Fixed Turrets
            hit_something = False
            for slot in self.slots:
                t = slot.turret
                if t is not None and t.is_alive and brect.colliderect(t.get_rect()):
                    bolt.is_destroyed = True
                    destroyed = t.take_damage(EnemyBolt.TURRET_DAMAGE)
                    self.particles.burst(bolt.x, bolt.y, count=9, color=COLOR_PURPLE, speed=95.0, size=2.2)
                    if destroyed:
                        self.shake.trigger(duration=0.22, magnitude=4.5)
                        self.callouts.append(FloatingCallout(t.x, t.turret_y - 24, "TORRETA DESTRUIDA!", COLOR_RED, 0.95))
                    hit_something = True
                    break
            if hit_something:
                continue

            # Check hit against Active Hero
            if self.hero_respawn_timer <= 0 and self.hero_invuln_timer <= 0 and brect.colliderect(player_rect):
                bolt.is_destroyed = True
                self._damage_hero(knock_dir=1 if bolt.vx > 0 else -1)
                continue

            # Check hit against Central Pinnacle Tower
            if brect.colliderect(tower_rect):
                bolt.is_destroyed = True
                self._damage_tower(EnemyBolt.TOWER_DAMAGE)
                continue

            alive_bolts.append(bolt)

        self.enemy_bolts = alive_bolts

    def _damage_hero(self, knock_dir: int = -1):
        """Damages the active Hero; if knocked out, triggers brief Tower respawn (Old One's Army style)."""
        self.hero_hp = max(0, self.hero_hp - 1)
        self.hero_invuln_timer = self.HERO_INVULN_TIME
        self.shake.trigger(duration=0.18, magnitude=4.0)
        self.particles.burst(self.player_x, self.player_y - 14, count=14, color=COLOR_RED, speed=120.0, size=2.5)
        if self.hero_hp <= 0:
            self.hero_respawn_timer = self.HERO_RESPAWN_TIME
            self.is_attacking = False
            self.callouts.append(FloatingCallout(self.player_x, self.player_y - 36, "NOCAUTEADO! REVIVENDO...", COLOR_RED, 1.4))
        else:
            self.player_vy = -175.0
            self.is_grounded = False
            self.player_x = max(self.PLAYABLE_MIN_X, min(self.PLAYABLE_MAX_X, self.player_x + knock_dir * 16.0))

    def _damage_tower(self, amount: int):
        """Applies enemy assault damage to the Central Pinnacle Tower; 0 HP triggers Game Over."""
        if self.is_tower_destroyed:
            return
        self.tower_hp = max(0, self.tower_hp - amount)
        self.tower_flash_timer = 0.22
        self.shake.trigger(duration=0.22, magnitude=5.0)
        self.particles.burst(self.TOWER_X, self.GROUND_Y - 40, count=16, color=COLOR_RED, speed=135.0, size=2.8)
        self.callouts.append(FloatingCallout(self.TOWER_X, self.GROUND_Y - 72, f"-{amount} TORRE!", COLOR_RED, 0.75))
        if self.tower_hp <= 0:
            self.is_tower_destroyed = True
            self.shake.trigger(duration=0.48, magnitude=8.0)
            self.particles.burst(self.TOWER_X, self.GROUND_Y - 60, count=45, color=COLOR_RED, speed=210.0, size=4.0)
            self.particles.burst(self.TOWER_X, self.GROUND_Y - 60, count=30, color=COLOR_ORANGE, speed=175.0, size=3.5)

    def _update_defenses(self, dt: float):
        """Updates all Fixed Turrets, Turret Shots, and autonomous Flying Sword drones."""
        targets = self._get_active_targets()

        # 1. Fixed Turrets aim & fire level-scaled energy shots
        for slot in self.slots:
            if slot.turret is None:
                continue
            if not slot.turret.is_alive:
                slot.turret = None
                continue
            shot = slot.turret.update(dt, targets, self.particles)
            if shot is not None:
                self.turret_shots.append(shot)

        # 2. Update Turret Shots & check hits (including Nv. 3 piercing!)
        alive_shots: list[TurretShot] = []
        for shot in self.turret_shots:
            shot.update(dt, self.WORLD_WIDTH, self.GROUND_Y)
            if not shot.is_destroyed:
                shot_rect = shot.get_rect()
                for target in targets:
                    if not target.is_alive:
                        continue
                    if shot_rect.colliderect(target.get_rect()) and shot.register_hit(id(target)):
                        shattered = target.take_damage(shot.damage)
                        hit_col = COLOR_GOLD if shot.level == 3 else COLOR_CYAN
                        tx, ty = target.get_target_point()
                        self.particles.burst(tx, ty, count=7 + shot.level * 2, color=hit_col, speed=110.0, size=2.2)
                        if shattered:
                            self._on_target_shattered(target)
                        if shot.is_destroyed:
                            break
            if not shot.is_destroyed:
                alive_shots.append(shot)
        self.turret_shots = alive_shots

        # 3. Autonomous Flying Sword Drones zip across both flanks slashing foes!
        for sword in self.flying_swords:
            hit = sword.update(
                dt,
                self.sword_drone_level,
                self.player_x,
                self.player_y,
                self.TOWER_X,
                targets,
                self.particles,
            )
            if hit is not None:
                target, dmg = hit
                if target.is_alive:
                    shattered = target.take_damage(dmg)
                    if shattered:
                        self._on_target_shattered(target)

    def _update_drops(self, dt: float):
        """Updates all Fragment drops and adds collected values to the player's Fragment pool."""
        alive_drops: list[FragmentDrop] = []
        for drop in self.drops:
            collected = drop.update(dt, self.GROUND_Y, self.player_x, self.player_y)
            if collected:
                self.fragments += drop.value
                self.particles.burst(self.player_x, self.player_y - 16, count=6, color=COLOR_CYAN, speed=80.0, size=2.0)
                self.callouts.append(FloatingCallout(self.player_x, self.player_y - 34, f"+{drop.value}", COLOR_GOLD, 0.55))
            elif not drop.is_expired:
                alive_drops.append(drop)
        self.drops = alive_drops

    def _update_sixth_seal(self, dt: float):
        """Descends the Sixth Cosmic Seal in front of the Central Tower and handles collection."""
        if not self.seal_spawned or self.seal_collected:
            return

        if self.seal_y < self.SEAL_REST_Y:
            self.seal_y = min(self.SEAL_REST_Y, self.seal_y + self.SEAL_DESCEND_SPEED * dt)

        if random.random() < 0.30:
            col = random.choice([COLOR_GOLD, COLOR_CYAN, COLOR_PURPLE])
            self.particles.burst(
                self.TOWER_X + random.uniform(-12, 12),
                self.seal_y + random.uniform(-12, 12),
                count=1,
                color=col,
                speed=34.0,
                size=2.0,
            )

        if self.hero_respawn_timer <= 0:
            dist = math.hypot(self.player_x - self.TOWER_X, (self.player_y - 14.0) - self.seal_y)
            if dist <= self.SEAL_PICKUP_RADIUS:
                self.seal_collected = True
                self.game_state.seals_collected = max(self.game_state.seals_collected, 6)
                self.game_state.flags["stage_06_cleared"] = True
                self.game_state.unlocked_stages.add("stage_07")
                self.shake.trigger(duration=0.38, magnitude=5.5)
                self.particles.burst(self.TOWER_X, self.seal_y, count=40, color=COLOR_GOLD, speed=185.0, size=4.0)
                self.particles.burst(self.TOWER_X, self.seal_y, count=26, color=COLOR_CYAN, speed=155.0, size=3.5)
                self.particles.burst(self.TOWER_X, self.seal_y, count=18, color=COLOR_PURPLE, speed=130.0, size=3.0)

    def _update_secret_tower_doors(self, dt: float):
        """
        Hidden Post-Victory Secret: Standing completely still for SECRET_IDLE_THRESHOLD seconds
        after claiming the 6th Seal unseals the Central Tower Doors leading to Secret Stage 3!
        """
        if not self.seal_collected:
            return

        if not self.doors_open:
            held = self.input_manager.current_keys
            pressed = self.input_manager.just_pressed_keys
            any_movement = (
                abs(self.player_vx) > 0.1
                or not self.is_grounded
                or self.is_attacking
                or any(k in held for k in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d))
                or any(k in pressed for k in (pygame.K_z, pygame.K_w, pygame.K_UP, pygame.K_SPACE, pygame.K_x, pygame.K_j, pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_e))
            )
            if any_movement:
                self.post_victory_idle_timer = 0.0
                self.secret_foreshadowed = False
            else:
                self.post_victory_idle_timer += dt
                # Subtle, unannounced dust tremor foreshadowing near the threshold
                if not self.secret_foreshadowed and self.post_victory_idle_timer >= self.SECRET_IDLE_FORESHADOW_TIME:
                    self.secret_foreshadowed = True
                    self.shake.trigger(duration=0.14, magnitude=1.4)
                    self.particles.burst(self.TOWER_X, self.GROUND_Y - 54, count=5, color=COLOR_LIGHT_GRAY, speed=35.0, size=2.0)

                if self.post_victory_idle_timer >= self.SECRET_IDLE_THRESHOLD:
                    self.doors_open = True
                    self.door_open_progress = 0.0
                    self.shake.trigger(duration=0.65, magnitude=5.5)
                    self.particles.burst(self.TOWER_X, self.GROUND_Y - 28, count=30, color=COLOR_ORANGE, speed=150.0, size=3.2)
                    self.particles.burst(self.TOWER_X, self.GROUND_Y - 28, count=24, color=COLOR_PURPLE, speed=130.0, size=3.0)
                    self._trigger_wave_banner("AS PORTAS DA TORRE SE ABRIRAM...", COLOR_ORANGE)
        else:
            if self.door_open_progress < 1.0:
                self.door_open_progress = min(1.0, self.door_open_progress + dt / self.DOOR_OPEN_DURATION)

            # Ambient secret rift embers emerging from inside the open Tower Doors
            if random.random() < 0.24:
                self.particles.burst(
                    self.TOWER_X + random.uniform(-14, 14),
                    self.GROUND_Y - random.uniform(10, 48),
                    count=1,
                    color=COLOR_ORANGE if random.random() < 0.55 else COLOR_PURPLE,
                    speed=38.0,
                    size=2.2,
                )

            # Allow entering the secret Tower Interior when standing in front of the open doors!
            if self.door_open_progress >= 0.85 and abs(self.player_x - self.TOWER_X) <= self.DOOR_INTERACT_RADIUS:
                pressed = self.input_manager.just_pressed_keys
                enter_secret = (
                    pygame.K_UP in pressed
                    or pygame.K_w in pressed
                    or pygame.K_e in pressed
                    or pygame.K_RETURN in pressed
                )
                if enter_secret:
                    self.game_state.flags["stage_06_secret_warp"] = True
                    self.game_state.flags["secret_03_unlocked"] = True
                    if self.scene_manager is not None:
                        self.scene_manager.switch_to("lobby")

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()
        cam_x = self.camera_x

        # 1. Twilight Sky, Stars & Parallax Distant Peaks
        self._draw_background(surface, cam_x, off_x, off_y)

        # 2. Central Pinnacle Tower & Massive Sealed Doors (Secret Trigger in Step 4!)
        self._draw_central_tower(surface, cam_x, off_x, off_y)

        # 3. Left & Right Void Portals (vanish once all 5 waves are cleared!)
        if not self.wave_director.all_waves_cleared:
            self._draw_portal(surface, self.LEFT_PORTAL_X, cam_x, off_x, off_y)
            self._draw_portal(surface, self.RIGHT_PORTAL_X, cam_x, off_x, off_y)

        # 4. Stone Battlement Floor, 8 Runic Turret Slots & Deployed Fixed Turrets
        self._draw_battlement_and_slots(surface, cam_x, off_x, off_y)
        for slot in self.slots:
            if slot.turret is not None:
                slot.turret.draw(surface, cam_x, off_x, off_y)

        # 5. Wave Enemies, Turret Shots, Enemy Arcane Bolts, Sixth Cosmic Seal & Fragment Drops
        for enemy in self.enemies:
            enemy.draw(surface, cam_x, off_x, off_y)
        for shot in self.turret_shots:
            shot.draw(surface, cam_x, off_x, off_y)
        for bolt in self.enemy_bolts:
            bolt.draw(surface, cam_x, off_x, off_y)
        if self.seal_spawned and not self.seal_collected:
            self._draw_sixth_seal(surface, cam_x, off_x, off_y)
        for drop in self.drops:
            drop.draw(surface, cam_x, off_x, off_y)

        # 6. Hero Defender (hidden while respawning) & Autonomous Flying Sword Drones
        if self.hero_respawn_timer <= 0:
            self._draw_player(surface, cam_x, off_x, off_y)
        for sword in self.flying_swords:
            sword.draw(surface, self.sword_drone_level, cam_x, off_x, off_y)

        # 7. World Particles (offset by camera) & Floating Callouts
        self.particles.draw(surface, int(-cam_x + off_x), off_y)
        for c in self.callouts:
            sx = int(c.x - cam_x + off_x)
            sy = int(c.y + off_y)
            TextRenderer.draw_text(surface, c.text, sx, sy, size=15, color=c.color, align="center")

        # 8. Top HUD, Free-Roam Victory Banner / Wave Banner & Controls Bar
        self._draw_hud(surface)
        if self.seal_collected and not self.is_tower_destroyed:
            self._draw_victory_banner(surface)
        elif self.wave_banner_timer > 0 and not self.is_tower_destroyed:
            self._draw_wave_banner(surface)

        # 9. Tower Destroyed Game Over Overlay
        if self.is_tower_destroyed:
            self._draw_game_over(surface)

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

        # Massive Tower Doors at ground level (slide open during Hidden Post-Victory Secret!)
        door_w, door_h = 46, 58
        door_rect = pygame.Rect(tx - door_w // 2, gy - door_h, door_w, door_h)

        if self.doors_open:
            # Swirling secret orange-purple rift inside the opened Tower Interior!
            pygame.draw.rect(surface, (26, 12, 34), door_rect, border_top_left_radius=12, border_top_right_radius=12)
            pulse = int(math.sin(self.anim_time * 6.0) * 3)
            rift_w = max(4, int((door_w - 10) * self.door_open_progress))
            rift_rect = pygame.Rect(tx - rift_w // 2, door_rect.top + 8, rift_w, door_h - 10)
            pygame.draw.ellipse(surface, COLOR_PURPLE, rift_rect)
            pygame.draw.ellipse(surface, COLOR_ORANGE, rift_rect.inflate(-6, -8), width=2)
            if rift_w > 12:
                pygame.draw.ellipse(surface, COLOR_GOLD, (tx - 4 - pulse // 2, door_rect.centery - 6, 8 + pulse, 16))

            # Two sliding stone door leaves retracting outward
            leaf_w = max(0, int((door_w // 2) * (1.0 - self.door_open_progress)))
            if leaf_w > 0:
                pygame.draw.rect(surface, self.COLOR_TOWER_DOOR, (door_rect.left, door_rect.top, leaf_w, door_h))
                pygame.draw.rect(surface, self.COLOR_TOWER_DOOR, (door_rect.right - leaf_w, door_rect.top, leaf_w, door_h))

            pygame.draw.rect(surface, COLOR_ORANGE, door_rect, width=2, border_top_left_radius=12, border_top_right_radius=12)

            # Show entry prompt when Hero walks up to the opened Tower Doors
            if self.door_open_progress >= 0.85 and abs(self.player_x - self.TOWER_X) <= self.DOOR_INTERACT_RADIUS:
                pill_w = 216
                pill_x = max(8, min(INTERNAL_WIDTH - pill_w - 8, tx - pill_w // 2))
                TextRenderer.draw_panel(
                    surface,
                    pygame.Rect(pill_x, gy - 84, pill_w, 22),
                    bg_color=(20, 12, 28),
                    border_color=COLOR_ORANGE,
                    border_width=2,
                )
                TextRenderer.draw_text(
                    surface,
                    "[E / ENTER] Entrar na Torre",
                    pill_x + pill_w // 2,
                    gy - 79,
                    size=14,
                    color=COLOR_GOLD,
                    align="center",
                )
        else:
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

            # Contextual Build / Upgrade / Repair Prompt when the Hero stands near a Runic Slot
            if is_active:
                turret = slot.turret
                if turret is None or not turret.is_alive:
                    glow = pygame.Surface((34, 24), pygame.SRCALPHA)
                    alpha = int(75 + math.sin(self.anim_time * 7.0) * 30)
                    glow.fill((*COLOR_GOLD, alpha))
                    surface.blit(glow, (sx - 17, gy - 26))
                    can_afford = self.fragments >= FixedTurret.BUILD_COST
                    prompt = f"[1/E] Torreta Nv.1 ({FixedTurret.BUILD_COST})"
                    p_col = COLOR_GOLD if can_afford else COLOR_RED
                    py_box = gy - 54
                else:
                    upg_cost = turret.get_upgrade_cost()
                    if upg_cost is not None:
                        can_afford = self.fragments >= upg_cost
                        prompt = f"[1/E] Evoluir Nv.{turret.level + 1} ({upg_cost})"
                        p_col = COLOR_GOLD if can_afford else COLOR_RED
                    elif turret.hp < turret.max_hp:
                        can_afford = self.fragments >= FixedTurret.REPAIR_COST
                        prompt = f"[1/E] Reparar ({FixedTurret.REPAIR_COST})"
                        p_col = COLOR_GREEN if can_afford else COLOR_RED
                    else:
                        prompt = "Torreta Nv.3 (MÁX)"
                        p_col = COLOR_CYAN
                    py_box = gy - 64

                pill_w = 152
                pill_x = max(8, min(INTERNAL_WIDTH - pill_w - 8, sx - pill_w // 2))
                TextRenderer.draw_panel(
                    surface,
                    pygame.Rect(pill_x, py_box, pill_w, 20),
                    bg_color=(14, 18, 28),
                    border_color=p_col,
                    border_width=1,
                )
                TextRenderer.draw_text(surface, prompt, pill_x + pill_w // 2, py_box + 4, size=14, color=p_col, align="center")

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
        """Draws legible Hero HP & Fragments, Tactical Mini-Radar, Tower HP, and 2-line Controls."""
        # Top-Left Panel: Hero HP, Fragment Pool & Flying Sword Squad Status
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(8, 6, 206, 46),
            bg_color=(16, 20, 32),
            border_color=COLOR_CYAN,
            border_width=1,
        )
        TextRenderer.draw_text(surface, "HERÓI", 14, 10, size=14, color=COLOR_PINK)
        for i in range(self.HERO_MAX_HP):
            hx = 62 + i * 14
            filled = i < self.hero_hp
            pygame.draw.rect(surface, COLOR_RED if filled else (42, 26, 36), (hx, 11, 11, 9), border_radius=2)
            pygame.draw.rect(surface, COLOR_PINK if filled else COLOR_DARK_GRAY, (hx, 11, 11, 9), width=1, border_radius=2)
        TextRenderer.draw_text(surface, f"FRAG: {self.fragments}", 14, 29, size=15, color=COLOR_GOLD)
        TextRenderer.draw_text(
            surface,
            f"ESP: {len(self.flying_swords)}/{FlyingSword.MAX_SWORDS} Nv{self.sword_drone_level}",
            98,
            29,
            size=14,
            color=COLOR_CYAN,
        )

        # Top-Center Panel: Tactical Mini-Radar of the Full 1120px Battlement!
        radar_w = 216
        radar_h = 46
        radar_x = 222
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(radar_x, 6, radar_w, radar_h),
            bg_color=(14, 18, 28),
            border_color=(64, 80, 108),
            border_width=1,
        )
        TextRenderer.draw_text(surface, "RADAR (ESQ - TORRE - DIR)", radar_x + radar_w // 2, 10, size=13, color=COLOR_LIGHT_GRAY, align="center")

        track_x = radar_x + 12
        track_w = radar_w - 24
        track_y = 37
        pygame.draw.line(surface, COLOR_MID_GRAY, (track_x, track_y), (track_x + track_w, track_y), 2)

        def to_radar_x(wx: float) -> int:
            return track_x + int((wx / self.WORLD_WIDTH) * track_w)

        # Portals, Runic Slots / Turrets, Central Tower, Enemies, Flying Swords & Hero on Radar
        pygame.draw.circle(surface, COLOR_PURPLE, (to_radar_x(self.LEFT_PORTAL_X), track_y), 4)
        pygame.draw.circle(surface, COLOR_PURPLE, (to_radar_x(self.RIGHT_PORTAL_X), track_y), 4)
        for slot in self.slots:
            rx = to_radar_x(slot.x)
            if slot.turret is not None and slot.turret.is_alive:
                tcol = COLOR_GOLD if slot.turret.level == 3 else COLOR_CYAN
                pygame.draw.rect(surface, tcol, (rx - 2, track_y - 5, 4, 6))
            else:
                scol = COLOR_GOLD if slot is self.active_slot else (65, 85, 105)
                pygame.draw.rect(surface, scol, (rx - 1, track_y - 2, 2, 4))
        for enemy in self.enemies:
            if not enemy.is_alive:
                continue
            ex = to_radar_x(enemy.x)
            if enemy.is_boss:
                pygame.draw.rect(surface, COLOR_RED, (ex - 3, track_y - 8, 6, 8))
                pygame.draw.rect(surface, COLOR_GOLD, (ex - 3, track_y - 8, 6, 8), width=1)
            elif enemy.is_flying:
                pygame.draw.circle(surface, COLOR_ORANGE, (ex, track_y - 10), 2)
            else:
                pygame.draw.circle(surface, COLOR_RED, (ex, track_y - 4), 2)
        for sword in self.flying_swords:
            scol = COLOR_GOLD if self.sword_drone_level == 3 else COLOR_WHITE
            pygame.draw.circle(surface, scol, (to_radar_x(sword.x), track_y - 12), 2)
        pygame.draw.rect(surface, COLOR_GOLD, (to_radar_x(self.TOWER_X) - 4, track_y - 9, 8, 10))
        if self.hero_respawn_timer <= 0:
            pygame.draw.circle(surface, COLOR_CYAN, (to_radar_x(self.player_x), track_y - 4), 3)

        # Top-Right Panel: Central Tower Vitality Bar + Active Wave Counter
        bar_w = 170
        bar_x = INTERNAL_WIDTH - bar_w - 16
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(bar_x - 8, 6, bar_w + 16, 46),
            bg_color=(18, 16, 30),
            border_color=COLOR_GOLD,
            border_width=1,
        )
        if self.wave_director.all_waves_cleared:
            wave_label = "VITORIA 5/5!"
            w_col = COLOR_GREEN
        elif self.wave_director.in_prep:
            wave_label = f"PREP {int(math.ceil(self.wave_director.prep_timer))}s [ENT]"
            w_col = COLOR_CYAN
        else:
            wave_label = f"ONDA {self.wave_director.current_wave}/{WaveDirector.TOTAL_WAVES}"
            w_col = COLOR_ORANGE
        TextRenderer.draw_text(
            surface,
            f"TORRE {self.tower_hp} | {wave_label}",
            bar_x + bar_w // 2,
            10,
            size=13,
            color=w_col,
            align="center",
        )
        pygame.draw.rect(surface, (30, 24, 42), (bar_x, 30, bar_w, 11))
        fill_w = max(0, int(bar_w * (self.tower_hp / self.TOWER_MAX_HP)))
        if fill_w > 0:
            bar_col = COLOR_RED if self.tower_hp <= 30 else COLOR_CYAN
            pygame.draw.rect(surface, bar_col, (bar_x, 30, fill_w, 11))
        pygame.draw.rect(surface, COLOR_GOLD, (bar_x, 30, bar_w, 11), width=1)

        # Bottom 2-Line Controls & Defense Shop Bar (Large, Crisp Typography!)
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(10, INTERNAL_HEIGHT - 40, INTERNAL_WIDTH - 20, 36),
            bg_color=(12, 16, 26),
            border_color=(62, 82, 112),
            border_width=1,
        )
        line1 = "[Setas/AD] Mover  [Z/Espaco] Pular  [X/J] Espada  [ENTER] Pular Espera  [ESC] Menu"
        sw_upg = FlyingSword.UPGRADE_COSTS.get(self.sword_drone_level)
        sw_upg_str = f"[3] Vel.Espadas ({sw_upg})" if sw_upg is not None else "[3] Espadas MAX"
        line2 = f"[1/E] Torreta (no Encaixe)   |   [2] +Espada ({FlyingSword.BUY_COST})   |   {sw_upg_str}"
        TextRenderer.draw_text(surface, line1, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 36, size=14, color=COLOR_WHITE, align="center")
        TextRenderer.draw_text(surface, line2, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 19, size=14, color=COLOR_GOLD, align="center")

    def _draw_sixth_seal(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        """Renders the radiant Sixth Cosmic Seal floating in front of the Central Tower."""
        bob = math.sin(self.anim_time * 4.2) * 5.0
        sx = int(self.TOWER_X - cam_x + off_x)
        sy = int(self.seal_y + bob + off_y)
        if sx < -40 or sx > INTERNAL_WIDTH + 40:
            return

        halo = pygame.Surface((64, 64), pygame.SRCALPHA)
        alpha = int(115 + math.sin(self.anim_time * 5.5) * 40)
        pygame.draw.circle(halo, (165, 110, 255, alpha // 2), (32, 32), 28)
        pygame.draw.circle(halo, (255, 220, 95, alpha), (32, 32), 18)
        surface.blit(halo, (sx - 32, sy - 32))

        # 6 Orbiting cosmic light motes (signifying the Sixth Seal!)
        for i in range(self.SEAL_ORBIT_COUNT):
            ang = self.anim_time * 3.1 + i * (2.0 * math.pi / self.SEAL_ORBIT_COUNT)
            mx = sx + int(math.cos(ang) * 21)
            my = sy + int(math.sin(ang) * 11)
            pygame.draw.circle(surface, COLOR_GOLD if i % 2 == 0 else COLOR_CYAN, (mx, my), 2)

        pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), 13, width=2)
        pygame.draw.circle(surface, COLOR_PURPLE, (sx, sy), 9)
        hex_pts = [
            (sx, sy - 7),
            (sx + 6, sy - 3),
            (sx + 6, sy + 3),
            (sx, sy + 7),
            (sx - 6, sy + 3),
            (sx - 6, sy - 3),
        ]
        pygame.draw.polygon(surface, COLOR_CYAN, hex_pts)
        pygame.draw.circle(surface, COLOR_WHITE, (sx, sy), 3)

        pill_w = 216
        pill_x = max(8, min(INTERNAL_WIDTH - pill_w - 8, sx - pill_w // 2))
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(pill_x, sy - 42, pill_w, 20),
            bg_color=(16, 14, 28),
            border_color=COLOR_GOLD,
            border_width=1,
        )
        TextRenderer.draw_text(
            surface,
            "6o SELO COSMICO (TOQUE!)",
            pill_x + pill_w // 2,
            sy - 38,
            size=14,
            color=COLOR_GOLD,
            align="center",
        )

    def _draw_victory_banner(self, surface: pygame.Surface):
        """Non-blocking celebratory Victory Banner allowing free roaming on the victorious Pinnacle."""
        box_w = 460
        box_h = 56
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = 58
        border_col = COLOR_ORANGE if self.doors_open else COLOR_GOLD
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(16, 22, 34),
            border_color=border_col,
            border_width=2,
        )
        if self.doors_open:
            TextRenderer.draw_text(
                surface,
                "AS PORTAS DA TORRE SE ABRIRAM...",
                INTERNAL_WIDTH // 2,
                box_y + 8,
                size=17,
                color=COLOR_ORANGE,
                align="center",
            )
            TextRenderer.draw_text(
                surface,
                "Aproxime-se da porta central  |  [ESC] Santuario",
                INTERNAL_WIDTH // 2,
                box_y + 32,
                size=14,
                color=COLOR_GOLD,
                align="center",
            )
        else:
            TextRenderer.draw_text(
                surface,
                "SEXTO SELO COSMICO RESGATADO!",
                INTERNAL_WIDTH // 2,
                box_y + 8,
                size=18,
                color=COLOR_GOLD,
                align="center",
            )
            TextRenderer.draw_text(
                surface,
                "A Torre foi salva!   [ESC] Voltar ao Santuario   |   [R] Jogar Novamente",
                INTERNAL_WIDTH // 2,
                box_y + 32,
                size=14,
                color=COLOR_CYAN,
                align="center",
            )

    def _draw_wave_banner(self, surface: pygame.Surface):
        """Renders crisp Wave Start / Wave Clear announcement banner below the top HUD."""
        box_w = 420
        box_h = 30
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = 60
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(18, 14, 28),
            border_color=self.wave_banner_color,
            border_width=2,
        )
        TextRenderer.draw_text(
            surface,
            self.wave_banner_text,
            INTERNAL_WIDTH // 2,
            box_y + 7,
            size=16,
            color=self.wave_banner_color,
            align="center",
        )

    def _draw_game_over(self, surface: pygame.Surface):
        """Renders Game Over overlay if the Central Pinnacle Tower falls to 0 HP."""
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((16, 10, 22, 185))
        surface.blit(overlay, (0, 0))

        box_w = 440
        box_h = 104
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = (INTERNAL_HEIGHT - box_h) // 2
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(24, 14, 28),
            border_color=COLOR_RED,
            border_width=2,
        )
        TextRenderer.draw_text(surface, "A TORRE DO PINACULO CAIU!", INTERNAL_WIDTH // 2, box_y + 16, size=20, color=COLOR_RED, align="center")
        TextRenderer.draw_text(
            surface,
            f"Onda alcancada: {self.wave_director.current_wave}/{WaveDirector.TOTAL_WAVES}   |   Inimigos abatidos: {self.enemies_defeated}",
            INTERNAL_WIDTH // 2,
            box_y + 46,
            size=14,
            color=COLOR_GOLD,
            align="center",
        )
        TextRenderer.draw_text(
            surface,
            "[R] Tentar Novamente   |   [ESC] Voltar ao Santuario",
            INTERNAL_WIDTH // 2,
            box_y + 74,
            size=15,
            color=COLOR_WHITE,
            align="center",
        )
