"""
STAGE 6: Tower Pinnacle (Pináculo da Torre).
Genre-Shifter: Side-Scroll Action Tower Defense (Terraria's Old One's Army style).
Orchestrator scene delegating combat/economy/waves/secrets to `stage_06_combat`,
world visuals to `stage_06_renderer`, and HUD/banners to `stage_06_hud`.
"""
import random
import pygame
from src.core.base_stage import BaseStage
from src.core.constants import (
    INTERNAL_WIDTH,
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_LIGHT_GRAY,
    COLOR_ORANGE,
    COLOR_PINK,
    COLOR_PURPLE,
)
from src.entities.stage_06_tower_defense.stage_06_drones import FlyingSword
from src.entities.stage_06_tower_defense.stage_06_drops import FloatingCallout, FragmentDrop
from src.entities.stage_06_tower_defense.stage_06_enemies import EnemyBolt, TowerEnemy
from src.entities.stage_06_tower_defense.stage_06_turrets import FixedTurret, RunicSlot, TurretShot
from src.scenes.stage_06_tower_defense.stage_06_hud import (
    draw_game_over,
    draw_stage_06_hud,
    draw_victory_banner,
    draw_wave_banner,
)
from src.scenes.stage_06_tower_defense.stage_06_renderer import (
    draw_background,
    draw_battlement_and_slots,
    draw_central_tower,
    draw_player,
    draw_portal,
    draw_sixth_seal,
)
from src.shared.fx.effects import ParticleEmitter, ScreenShake
from src.shared.ui.text_renderer import TextRenderer
from src.systems.stage_06_tower_defense.stage_06_combat import (
    handle_defense_purchases,
    trigger_wave_banner,
    update_active_slot,
    update_defenses,
    update_drops,
    update_enemies,
    update_enemy_bolts,
    update_secret_tower_doors,
    update_sixth_seal,
    update_waves,
)
from src.systems.stage_06_tower_defense.stage_06_wave_director import WaveDirector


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
                trigger_wave_banner(self, banner, COLOR_ORANGE)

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
            update_active_slot(self)
            handle_defense_purchases(self)

        # 2. Update 5-Wave Dual-Flank Director
        update_waves(self, dt)

        # 3. Update Enemies, Hero Sword Hits, Contact & Arcane Bolts
        update_enemies(self, dt)
        update_enemy_bolts(self, dt)

        # 4. Update Fixed Turrets, Turret Shots & Autonomous Flying Sword Drones
        update_defenses(self, dt)

        # 5. Update Bouncing / Magnetic Fragment Drops
        update_drops(self, dt)

        # 6. Update Sixth Cosmic Seal Descent/Collection & Hidden Post-Victory Tower Doors Secret
        update_sixth_seal(self, dt)
        update_secret_tower_doors(self, dt)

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

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()
        cam_x = self.camera_x

        # 1. Twilight Sky, Stars & Parallax Distant Peaks
        draw_background(surface, self, cam_x, off_x, off_y)

        # 2. Central Pinnacle Tower & Massive Sealed Doors
        draw_central_tower(surface, self, cam_x, off_x, off_y)

        # 3. Left & Right Void Portals (vanish once all 5 waves are cleared!)
        if not self.wave_director.all_waves_cleared:
            draw_portal(surface, self, self.LEFT_PORTAL_X, cam_x, off_x, off_y)
            draw_portal(surface, self, self.RIGHT_PORTAL_X, cam_x, off_x, off_y)

        # 4. Stone Battlement Floor, 8 Runic Turret Slots & Deployed Fixed Turrets
        draw_battlement_and_slots(surface, self, cam_x, off_x, off_y)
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
            draw_sixth_seal(surface, self, cam_x, off_x, off_y)
        for drop in self.drops:
            drop.draw(surface, cam_x, off_x, off_y)

        # 6. Hero Defender (hidden while respawning) & Autonomous Flying Sword Drones
        if self.hero_respawn_timer <= 0:
            draw_player(surface, self, cam_x, off_x, off_y)
        for sword in self.flying_swords:
            sword.draw(surface, self.sword_drone_level, cam_x, off_x, off_y)

        # 7. World Particles (offset by camera) & Floating Callouts
        self.particles.draw(surface, int(-cam_x + off_x), off_y)
        for c in self.callouts:
            sx = int(c.x - cam_x + off_x)
            sy = int(c.y + off_y)
            TextRenderer.draw_text(surface, c.text, sx, sy, size=15, color=c.color, align="center")

        # 8. Top HUD, Free-Roam Victory Banner / Wave Banner & Controls Bar
        draw_stage_06_hud(surface, self)
        if self.seal_collected and not self.is_tower_destroyed:
            draw_victory_banner(surface, self)
        elif self.wave_banner_timer > 0 and not self.is_tower_destroyed:
            draw_wave_banner(surface, self)

        # 9. Tower Destroyed Game Over Overlay
        if self.is_tower_destroyed:
            draw_game_over(surface, self)
