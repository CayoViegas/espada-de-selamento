"""
STAGE 4: Citadel of the Forgotten (Cidadela dos Esquecidos).
Genre-Shifter: Mega Man X/Zero Mobility + Castlevania Gothic Action Platformer.
Orchestrates Stage 04 lifecycle, checkpoints/respawn, 2D camera, and delegates
combat systems and rendering/HUD to dedicated modular components.
"""
import random
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_GOLD,
    COLOR_CYAN,
)
from src.core.base_stage import BaseStage
from src.shared.fx.effects import ScreenShake, ParticleEmitter
from src.entities.stage_04_castlevania.stage_04_boss import CitadelWarden
from src.entities.stage_04_castlevania.stage_04_enemies import (
    BaseCitadelEnemy,
    BoneTurret,
    MedusaWisp,
    SkeletonKnight,
)
from src.entities.stage_04_castlevania.stage_04_pickups import (
    CitadelProjectile,
    DoubleJumpPickup,
    FloatingPopup,
    GothicCandle,
    HeartPickup,
    TrainingDummy,
)
from src.entities.stage_04_castlevania.stage_04_player import CitadelPlayer
from src.systems.stage_04_castlevania.stage_04_citadel_map import (
    BOSS_ARENA_MAX_X,
    BOSS_ARENA_MIN_X,
    BOSS_FLOOR_Y,
    BOSS_SPAWN_X,
    TILE_SIZE,
    WORLD_HEIGHT,
    WORLD_WIDTH,
    CitadelLevelData,
    build_citadel_level,
)
from src.systems.stage_04_castlevania.stage_04_combat import (
    check_boss_trigger,
    roll_random_relic_host,
    update_boss_combat,
    update_combat_targets,
    update_double_jump_relic,
    update_fourth_seal,
    update_hazards,
    update_secret_wall_and_item,
)
from src.scenes.stage_04_castlevania.stage_04_hud import (
    build_minimap_surface,
    draw_game_over,
    draw_hud,
    draw_victory_screen,
)
from src.scenes.stage_04_castlevania.stage_04_renderer import draw_stage_world


class Stage04Castlevania(BaseStage):
    """Stage 4: Citadel of the Forgotten - Sprawling Labyrinth, 2D Camera & Checkpoints."""
    WORLD_WIDTH = WORLD_WIDTH
    WORLD_HEIGHT = WORLD_HEIGHT
    TILE_SIZE = TILE_SIZE

    PLAYER_MAX_HP = 6
    LIFE_ITEM_BONUS_HP = 2
    PLAYER_INVULN_TIME = 1.15
    SPIKE_KNOCKBACK_VY = -245.0

    CAMERA_SMOOTH_X = 8.5
    CAMERA_SMOOTH_Y = 7.0
    CAMERA_LOOKAHEAD_X = 34.0
    HITSTOP_NORMAL = 2
    HITSTOP_FINISHER = 4

    SECRET_WALL_MAX_HP = 3
    SEAL_PICKUP_RADIUS = 26.0

    # Gothic Citadel Palette (referenced by stage_04_renderer)
    COLOR_SKY_TOP = (14, 10, 24)
    COLOR_SKY_MID = (28, 16, 40)
    COLOR_MOON = (238, 226, 205)
    COLOR_SILHOUETTE_FAR = (22, 14, 34)
    COLOR_SILHOUETTE_NEAR = (32, 22, 46)
    COLOR_INTERIOR_WALL = (22, 18, 32)
    COLOR_STONE_FILL = (54, 50, 68)
    COLOR_STONE_TOP = (94, 88, 116)
    COLOR_STONE_BORDER = (26, 22, 36)
    COLOR_PLATFORM_WOOD = (116, 76, 52)
    COLOR_PLATFORM_HIGHLIGHT = (164, 118, 82)
    COLOR_SPIKE_STEEL = (170, 175, 195)
    COLOR_SPIKE_TIP = (230, 65, 78)

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        # Level Data
        self.level: CitadelLevelData = build_citadel_level()
        self.player = CitadelPlayer(*self.level.spawn_pos)

        # Combat Vitality & Checkpoint State
        self.player_hp = self.player_max_hp
        self.invulnerable_timer = 0.0
        self.is_dead = False
        self.respawn_pos: tuple[float, float] = self.level.spawn_pos
        self.active_checkpoint_name = "ENTRADA"

        # 2D Camera State
        self.camera_x = 0.0
        self.camera_y = float(self.WORLD_HEIGHT - INTERNAL_HEIGHT)
        self.in_boss_chamber = False

        # Zone Banner & Feedback Notifications
        self.current_zone_name = ""
        self.banner_text = ""
        self.banner_color = COLOR_GOLD
        self.banner_timer = 0.0

        # Entities, Boss & Juice
        self.dummies: list[TrainingDummy] = []
        self.enemies: list[BaseCitadelEnemy] = []
        self.candles: list[GothicCandle] = []
        self.projectiles: list[CitadelProjectile] = []
        self.hearts: list[HeartPickup] = []
        self.popups: list[FloatingPopup] = []
        self.boss = CitadelWarden(BOSS_SPAWN_X, BOSS_FLOOR_Y, BOSS_ARENA_MIN_X, BOSS_ARENA_MAX_X)
        self.boss_gate_locked = False
        self.boss_defeated = False
        self.seal_collected = False
        self.double_jump_collected = False
        self.double_jump_pickup: DoubleJumpPickup | None = None
        self.relic_host_kind = "candle"
        self.relic_host_index = 0
        self.secret_wall_hp = self.SECRET_WALL_MAX_HP
        self.secret_wall_broken = False
        self.secret_wall_flash = 0.0
        self.shake = ScreenShake()
        self.particles = ParticleEmitter()
        self.hitstop = 0
        self.anim_time = 0.0

        # Pre-rendered Castlevania Architectural Mini-Map
        self.minimap_base: pygame.Surface = build_minimap_surface(self.level, self.secret_wall_broken)

        self._reset_full_stage()

    @property
    def life_item_available(self) -> bool:
        """The max HP item stays in the alcove until collected once per game session."""
        return not self.game_state.flags.get("stage_04_life_item_collected", False)

    @property
    def player_max_hp(self) -> int:
        bonus = 0 if self.life_item_available else self.LIFE_ITEM_BONUS_HP
        return self.PLAYER_MAX_HP + bonus

    def rebuild_minimap(self) -> None:
        """Rebuilds the pre-rendered architectural mini-map (e.g. after breaking the secret wall)."""
        self.minimap_base = build_minimap_surface(self.level, self.secret_wall_broken)

    def _spawn_world_entities(self):
        """Populates all Citadel enemies, breakable candles, and resets boss & transient entities."""
        self.dummies = [TrainingDummy(dx, dy) for dx, dy in self.level.dummy_spawns]
        self.enemies = []
        for kx, ky in self.level.knight_spawns:
            self.enemies.append(SkeletonKnight(kx, ky))
        for wx, wy, wmin, wmax in self.level.wisp_spawns:
            self.enemies.append(MedusaWisp(wx, wy, wmin, wmax))
        for tx, ty in self.level.turret_spawns:
            self.enemies.append(BoneTurret(tx, ty))

        self.candles = [GothicCandle(cx, cy) for cx, cy in self.level.candle_spawns]
        self.projectiles.clear()
        self.hearts.clear()
        self.double_jump_pickup = None
        self.boss_gate_locked = False
        if not self.boss_defeated:
            self.boss.reset()

    def _reset_full_stage(self):
        """Resets entire Stage 4 including checkpoints, double jump relic, boss, seal, and secret wall."""
        self.level = build_citadel_level()
        self.respawn_pos = self.level.spawn_pos
        self.active_checkpoint_name = "ENTRADA"
        self.boss_defeated = False
        self.seal_collected = False
        self.double_jump_collected = False
        self.double_jump_pickup = None
        self.player.has_double_jump = False
        self.relic_host_kind, self.relic_host_index = roll_random_relic_host(self.level)
        self.secret_wall_hp = self.SECRET_WALL_MAX_HP
        self.secret_wall_broken = False
        self.secret_wall_flash = 0.0
        self.rebuild_minimap()
        self.boss.reset()
        self._respawn_at_checkpoint(announce=False)
        self.trigger_banner("CIDADELA DOS ESQUECIDOS — PÁTIO DA ENTRADA", COLOR_GOLD, duration=2.2)

    def _respawn_at_checkpoint(self, announce: bool = True):
        """Respawns the hero at the latest activated Checkpoint with full HP and preserved upgrades."""
        self.player.reset(*self.respawn_pos, keep_upgrades=True)
        self.player_hp = self.player_max_hp
        self.invulnerable_timer = 0.0
        self.is_dead = False
        self.in_boss_chamber = False
        self.hitstop = 0
        self.popups.clear()
        self._spawn_world_entities()

        # Snap camera cleanly onto respawn point
        self.camera_x = self._clamp_cam_x(self.player.x - INTERNAL_WIDTH * 0.45)
        self.camera_y = self._clamp_cam_y(self.player.y - INTERNAL_HEIGHT * 0.58)

        if announce:
            self.trigger_banner(f"RENASCIDO EM: {self.active_checkpoint_name}", COLOR_CYAN, duration=1.6)

    def _clamp_cam_x(self, val: float) -> float:
        return max(0.0, min(float(self.WORLD_WIDTH - INTERNAL_WIDTH), val))

    def _clamp_cam_y(self, val: float) -> float:
        return max(0.0, min(float(self.WORLD_HEIGHT - INTERNAL_HEIGHT), val))

    def trigger_banner(self, text: str, color: tuple[int, int, int] = COLOR_GOLD, duration: float = 1.8):
        """Displays a temporary atmospheric notification banner at the top center."""
        self.banner_text = text
        self.banner_color = color
        self.banner_timer = duration

    def enter(self, previous_stage_id: str | None = None):
        self._reset_full_stage()

    def exit(self):
        pass

    def handle_event(self, event: pygame.event.Event):
        pass

    def update(self, dt: float):
        # Universal Menu & Reset shortcuts
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return

        if self.input_manager.just_pressed("RESET"):
            # Shift+R or Reset from Victory restarts the full Citadel; plain R respawns at Checkpoint
            shift_held = (
                pygame.K_LSHIFT in self.input_manager.current_keys
                or pygame.K_RSHIFT in self.input_manager.current_keys
            )
            if shift_held or self.seal_collected:
                self._reset_full_stage()
            else:
                self._respawn_at_checkpoint(announce=True)
            return

        self.anim_time += dt

        if self.banner_timer > 0:
            self.banner_timer -= dt
            if self.banner_timer <= 0:
                self.banner_text = ""

        if self.secret_wall_flash > 0:
            self.secret_wall_flash -= dt

        # Hitstop frame freeze for crisp sword impact feel
        if self.hitstop > 0:
            self.hitstop -= 1
            return

        self.shake.update(dt)
        self.particles.update(dt)

        if self.invulnerable_timer > 0:
            self.invulnerable_timer -= dt

        if self.is_dead or self.seal_collected:
            return

        # Freeze player briefly during the Boss's dramatic aerial drop-in intro
        if self.boss.state == CitadelWarden.STATE_INTRO:
            self.boss.update(dt, self.player.x, self.player.y, self.shake, self.particles)
            self._update_camera(dt)
            return

        # 1. Update Mega Man X/Zero Player Controller (include sealed Boss Gate & unbroken Secret Wall)
        active_solids = list(self.level.solids)
        if self.boss_gate_locked:
            active_solids.append(self.level.boss_gate_rect)
        if not self.secret_wall_broken:
            active_solids.append(self.level.secret_wall_rect)

        self.player.update(
            dt,
            self.input_manager,
            active_solids,
            self.level.one_way_platforms,
            self.particles,
        )

        # 2. Check Checkpoints, Double Jump Relic, Spikes, Zone Transitions & Boss Lock-In Trigger
        self._update_checkpoints()
        update_double_jump_relic(self, dt)
        update_hazards(self)
        self._update_zones()
        check_boss_trigger(self)

        # 3. Update World Enemies, Candles, Projectiles, Hearts, Secret Wall & Boss Combat
        update_combat_targets(self, dt)
        update_secret_wall_and_item(self, dt)
        update_boss_combat(self, dt)
        update_fourth_seal(self, dt)

        # 4. Update Floating Damage Popups
        alive_popups: list[FloatingPopup] = []
        for pop in self.popups:
            pop.timer -= dt
            pop.y -= 28.0 * dt
            if pop.timer > 0:
                alive_popups.append(pop)
        self.popups = alive_popups

        # 5. Update 2D Camera (Horizontal + Vertical Tracking or Locked Boss Chamber)
        self._update_camera(dt)

    def _update_checkpoints(self):
        """Activates Sealing Brazier checkpoints on contact, healing and saving respawn position."""
        player_rect = self.player.get_rect()
        for cp in self.level.checkpoints:
            if cp.is_active and random.random() < 0.14:
                self.particles.burst(cp.pixel_x, cp.pixel_y - 22, count=1, color=COLOR_CYAN, speed=22.0, size=2.0)

            if not cp.is_active and player_rect.colliderect(cp.get_rect()):
                cp.is_active = True
                self.respawn_pos = (cp.pixel_x, cp.pixel_y)
                self.active_checkpoint_name = cp.name
                self.player_hp = self.player_max_hp
                self.shake.trigger(duration=0.16, magnitude=3.0)
                self.particles.burst(cp.pixel_x, cp.pixel_y - 18, count=22, color=COLOR_GOLD, speed=110.0, size=3.0)
                self.particles.burst(cp.pixel_x, cp.pixel_y - 18, count=14, color=COLOR_CYAN, speed=85.0, size=2.5)
                self.trigger_banner(f"★ CHECKPOINT ATIVADO: {cp.name} (VIDA RESTAURADA) ★", COLOR_CYAN, duration=2.2)

    def _update_zones(self):
        """Detects which Citadel region the player occupies and updates Boss Chamber camera flag."""
        player_pt = (int(self.player.x), int(self.player.y - 12))
        self.in_boss_chamber = self.boss_gate_locked or (self.player.x >= self.level.boss_gate_rect.right + 8)

        for zone in self.level.zones:
            if zone.bounds.collidepoint(player_pt):
                if zone.name != self.current_zone_name:
                    self.current_zone_name = zone.name
                    if zone.name != "CÂMARA DO GUARDIÃO" and self.banner_timer <= 0:
                        self.trigger_banner(zone.name, COLOR_GOLD, duration=1.5)
                break

    def _update_camera(self, dt: float):
        """Smoothly tracks the player in 2D or locks cleanly onto the Boss Chamber frame."""
        if self.in_boss_chamber:
            target_x, target_y = self.level.boss_camera_origin
        else:
            look_x = self.player.facing * self.CAMERA_LOOKAHEAD_X
            target_x = self._clamp_cam_x(self.player.x + look_x - INTERNAL_WIDTH * 0.5)
            target_y = self._clamp_cam_y(self.player.y - INTERNAL_HEIGHT * 0.56)

        self.camera_x += (target_x - self.camera_x) * min(1.0, self.CAMERA_SMOOTH_X * dt)
        self.camera_y += (target_y - self.camera_y) * min(1.0, self.CAMERA_SMOOTH_Y * dt)

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()
        cam_x = int(self.camera_x) - off_x
        cam_y = int(self.camera_y) - off_y

        # 1-9. Complete World Layer (Sky, Tiles, Checkpoints, Entities, Hero, Boss, Projectiles, FX)
        draw_stage_world(surface, self, cam_x, cam_y)

        # 10. HUD: Vitality, Mobility, Combo Gauge, Architectural Mini-Map / Boss HP Bar & Banners
        draw_hud(surface, self)

        # 11. Victory & Game Over Overlays
        if self.seal_collected:
            draw_victory_screen(surface)
        elif self.is_dead:
            draw_game_over(surface, self.active_checkpoint_name)
