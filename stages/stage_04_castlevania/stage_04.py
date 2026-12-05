"""
STAGE 4: Citadel of the Forgotten (Cidadela dos Esquecidos).
Genre-Shifter: Mega Man X/Zero Mobility + Castlevania Gothic Action Platformer.
Complete Stage Features:
- Sprawling 112x36 tile Gothic Citadel (2688x864 px) with 2D camera, 3 checkpoints & mini-map.
- Mega Man X/Zero mobility (Dash, Dash-Jump, Wall-Slide, Wall-Jump) + 3-Hit Sword Combo + Sonic Air Spin.
- Classic Castlevania/Mega Man enemies (SkeletonKnight, MedusaWisp, BoneTurret) & breakable candles.
- Locked 1v1 Boss Chamber duel against The Crimson Warden (Phase 2 Enrage + 3 telegraphed patterns).
- Fourth Cosmic Seal reward, Victory Screen, and classic Castlevania breakable secret wall leading to Secret 1.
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
    COLOR_ORANGE,
    COLOR_PINK,
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ScreenShake, ParticleEmitter
from stages.stage_04_castlevania.player_controller import CitadelPlayer
from stages.stage_04_castlevania.citadel_map import (
    TILE_SIZE,
    MAP_COLS,
    MAP_ROWS,
    WORLD_WIDTH,
    WORLD_HEIGHT,
    BOSS_SPAWN_X,
    BOSS_FLOOR_Y,
    BOSS_ARENA_MIN_X,
    BOSS_ARENA_MAX_X,
    TILE_EMPTY,
    TILE_SOLID,
    TILE_ONE_WAY,
    TILE_SPIKE,
    TILE_BOSS_GATE,
    TILE_SECRET_WALL,
    Checkpoint,
    CitadelLevelData,
    build_citadel_level,
)
from stages.stage_04_castlevania.enemies import (
    BaseCitadelEnemy,
    SkeletonKnight,
    MedusaWisp,
    BoneTurret,
    CitadelProjectile,
    GothicCandle,
    HeartPickup,
    DoubleJumpPickup,
)
from stages.stage_04_castlevania.boss_citadel import CitadelWarden


@dataclass
class FloatingPopup:
    """Floating combat number or callout rising above struck targets."""
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    timer: float
    max_timer: float


class TrainingDummy:
    """Reactive Gothic training scarecrow for testing the 3-hit sword combo across the map."""
    WIDTH = 20
    HEIGHT = 34
    FLASH_DURATION = 0.14
    RECOIL_DECAY = 12.0

    def __init__(self, x: float, ground_y: float):
        self.x = x
        self.ground_y = ground_y
        self.flash_timer = 0.0
        self.recoil_x = 0.0
        self.total_hits_in_chain = 0
        self.total_damage_in_chain = 0
        self.chain_reset_timer = 0.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.ground_y - self.HEIGHT),
            self.WIDTH,
            self.HEIGHT,
        )

    def on_hit(self, damage: int, facing: int, is_finisher: bool):
        """Triggers hit flash, recoil impulse, and updates the live combo chain counter."""
        self.flash_timer = self.FLASH_DURATION
        self.recoil_x = facing * (10.0 if is_finisher else 5.0)
        self.total_hits_in_chain += 1
        self.total_damage_in_chain += damage
        self.chain_reset_timer = 1.6

    def update(self, dt: float):
        if self.flash_timer > 0:
            self.flash_timer -= dt
        if abs(self.recoil_x) > 0.1:
            self.recoil_x *= max(0.0, 1.0 - self.RECOIL_DECAY * dt)
        else:
            self.recoil_x = 0.0
        if self.chain_reset_timer > 0:
            self.chain_reset_timer -= dt
            if self.chain_reset_timer <= 0:
                self.total_hits_in_chain = 0
                self.total_damage_in_chain = 0

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        dx = int(self.x + self.recoil_x - cam_x)
        dy = int(self.ground_y - cam_y)
        if dx < -30 or dx > INTERNAL_WIDTH + 30 or dy < -40 or dy > INTERNAL_HEIGHT + 40:
            return

        # Wooden post & crossbar
        pygame.draw.rect(surface, (85, 58, 40), (dx - 3, dy - self.HEIGHT, 6, self.HEIGHT))
        pygame.draw.rect(surface, (85, 58, 40), (dx - 12, dy - 24, 24, 4))

        # Armored torso dummy
        body_col = COLOR_WHITE if self.flash_timer > 0 else (110, 95, 85)
        border_col = COLOR_GOLD if self.flash_timer > 0 else (55, 45, 40)
        torso = pygame.Rect(dx - 8, dy - 26, 16, 16)
        pygame.draw.rect(surface, body_col, torso, border_radius=3)
        pygame.draw.rect(surface, border_col, torso, width=1, border_radius=3)

        # Helmet head
        head_col = COLOR_WHITE if self.flash_timer > 0 else (130, 120, 125)
        pygame.draw.circle(surface, head_col, (dx, dy - 31), 6)
        pygame.draw.circle(surface, border_col, (dx, dy - 31), 6, width=1)
        pygame.draw.line(surface, COLOR_BLACK, (dx - 4, dy - 31), (dx + 4, dy - 31), 2)

        if self.total_hits_in_chain > 0:
            label = f"{self.total_hits_in_chain} HITS ({self.total_damage_in_chain} DANO)"
            col = COLOR_GOLD if self.total_hits_in_chain >= 3 else COLOR_CYAN
            TextRenderer.draw_text(surface, label, dx, dy - self.HEIGHT - 16, size=12, color=col, align="center")


class Stage04Castlevania(BaseStage):
    """Stage 4: Citadel of the Forgotten - Sprawling Labyrinth, 2D Camera & Checkpoints."""
    WORLD_WIDTH = WORLD_WIDTH
    WORLD_HEIGHT = WORLD_HEIGHT
    TILE_SIZE = TILE_SIZE

    PLAYER_MAX_HP = 6
    PLAYER_INVULN_TIME = 1.15
    SPIKE_KNOCKBACK_VY = -245.0

    CAMERA_SMOOTH_X = 8.5
    CAMERA_SMOOTH_Y = 7.0
    CAMERA_LOOKAHEAD_X = 34.0
    HITSTOP_NORMAL = 2
    HITSTOP_FINISHER = 4

    SECRET_WALL_MAX_HP = 3
    SEAL_PICKUP_RADIUS = 26.0

    # Gothic Citadel Palette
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
        self.player_hp = self.PLAYER_MAX_HP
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
        self.minimap_base: pygame.Surface = self._build_minimap_surface()

        self._reset_full_stage()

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

    def _roll_random_relic_host(self):
        """Randomly hides the single unique Double Jump Relic inside one Citadel candle or enemy."""
        sc1, sr1, sc2, sr2 = self.level.secret_alcove_bounds
        candidates: list[tuple[str, int]] = []

        # Include all main-map breakable candles (excluding the secret-wall alcove candle)
        for idx, (cx, cy) in enumerate(self.level.candle_spawns):
            tc, tr = int(cx // TILE_SIZE), int((cy - 1) // TILE_SIZE)
            if not (sc1 <= tc <= sc2 and sr1 <= tr <= sr2):
                candidates.append(("candle", idx))

        # Include all Citadel enemies (SkeletonKnights, MedusaWisps, BoneTurrets)
        total_enemies = (
            len(self.level.knight_spawns)
            + len(self.level.wisp_spawns)
            + len(self.level.turret_spawns)
        )
        for idx in range(total_enemies):
            candidates.append(("enemy", idx))

        self.relic_host_kind, self.relic_host_index = random.choice(candidates)

    def _build_minimap_surface(self) -> pygame.Surface:
        """Pre-renders a 1px-per-tile architectural silhouette (hiding secret chamber until broken)."""
        surf = pygame.Surface((MAP_COLS, MAP_ROWS))
        surf.fill((14, 12, 22))
        sc1, sr1, sc2, sr2 = self.level.secret_alcove_bounds

        for r in range(MAP_ROWS):
            for c in range(MAP_COLS):
                # Keep secret chamber disguised as solid stone on mini-map until discovered!
                in_secret_alcove = (sc1 <= c <= sc2 and sr1 <= r <= sr2)
                if in_secret_alcove:
                    if not self.secret_wall_broken:
                        surf.set_at((c, r), (48, 42, 64))
                    else:
                        surf.set_at((c, r), (118, 48, 165))
                    continue

                tile = self.level.grid[r][c]
                if tile in (TILE_SOLID, TILE_SECRET_WALL):
                    surf.set_at((c, r), (48, 42, 64))
                elif tile == TILE_ONE_WAY:
                    surf.set_at((c, r), (110, 80, 62))
                elif tile == TILE_SPIKE:
                    surf.set_at((c, r), COLOR_RED)
                elif tile == TILE_BOSS_GATE:
                    surf.set_at((c, r), COLOR_GOLD)
                else:
                    # Subtle crimson tint inside Boss Chamber interior
                    if c >= 86 and 18 <= r <= 32:
                        surf.set_at((c, r), (52, 22, 34))
                    else:
                        surf.set_at((c, r), (24, 24, 42))
        return surf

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
        self._roll_random_relic_host()
        self.secret_wall_hp = self.SECRET_WALL_MAX_HP
        self.secret_wall_broken = False
        self.secret_wall_flash = 0.0
        self.minimap_base = self._build_minimap_surface()
        self.boss.reset()
        self._respawn_at_checkpoint(announce=False)
        self.trigger_banner("CIDADELA DOS ESQUECIDOS — PÁTIO DA ENTRADA", COLOR_GOLD, duration=2.2)

    def _respawn_at_checkpoint(self, announce: bool = True):
        """Respawns the hero at the latest activated Checkpoint with full HP and preserved upgrades."""
        self.player.reset(*self.respawn_pos, keep_upgrades=True)
        self.player_hp = self.PLAYER_MAX_HP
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
        self._update_double_jump_relic(dt)
        self._update_hazards()
        self._update_zones()
        self._check_boss_trigger()

        # 3. Update World Enemies, Candles, Projectiles, Hearts, Secret Wall & Boss Combat
        self._update_combat_targets(dt)
        self._update_secret_wall_and_portal(dt)
        self._update_boss_combat(dt)
        self._update_fourth_seal(dt)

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

    def _check_boss_trigger(self):
        """Slams the iron portcullis gate shut and launches the 1v1 Boss intro upon entering the chamber."""
        if self.boss_defeated or self.boss.state != CitadelWarden.STATE_DORMANT:
            return

        if self.player.get_rect().colliderect(self.level.boss_trigger_rect):
            self.boss_gate_locked = True
            self.in_boss_chamber = True
            self.projectiles.clear()
            self.player.vx = 0.0
            self.player.is_dashing = False

            # Portcullis slam impact FX
            self.shake.trigger(duration=0.28, magnitude=6.0)
            gate = self.level.boss_gate_rect
            for gy in range(gate.top + 12, gate.bottom, 24):
                self.particles.burst(gate.centerx, gy, count=6, color=COLOR_RED, speed=85.0, size=2.5)
                self.particles.burst(gate.centerx, gy, count=4, color=COLOR_GOLD, speed=65.0, size=2.0)

            self.boss.start_intro()
            self.trigger_banner("A CÂMARA SE TRANCOU — GUARDIÃO DA CIDADELA!", COLOR_RED, duration=2.2)

    def _update_boss_combat(self, dt: float):
        """Updates the Crimson Warden AI and resolves sword strikes, wave slicing, and damage."""
        if not self.boss.is_active_fight:
            return

        self.boss.update(dt, self.player.x, self.player.y, self.shake, self.particles)

        player_rect = self.player.get_rect()
        sword_hb = self.player.sword_hitbox if self.player.is_attacking else None
        is_finisher = (self.player.combo_step == CitadelPlayer.COMBO_CUT_3)

        # 1. Hero Sword vs Crimson Warden
        boss_rect = self.boss.get_rect()
        if sword_hb is not None:
            boss_id = id(self.boss)
            if boss_id not in self.player.hit_targets_this_swing and sword_hb.colliderect(boss_rect):
                self.player.hit_targets_this_swing.add(boss_id)
                damage = self.player.current_attack_damage
                is_lethal = self.boss.take_damage(damage)

                self.hitstop = self.HITSTOP_FINISHER if (is_finisher or is_lethal) else self.HITSTOP_NORMAL
                self.shake.trigger(
                    duration=0.45 if is_lethal else (0.16 if is_finisher else 0.09),
                    magnitude=7.0 if is_lethal else (4.5 if is_finisher else 2.5),
                )
                hit_col = COLOR_GOLD if is_finisher else COLOR_CYAN
                self.particles.burst(boss_rect.centerx, boss_rect.centery, count=16 if is_finisher else 9, color=hit_col, speed=150.0, size=3.0)
                pop_text = f"-{damage} FINALIZADOR!" if is_finisher else f"-{damage}"
                self.popups.append(FloatingPopup(boss_rect.centerx, boss_rect.top - 10, pop_text, hit_col, 0.65, 0.65))

                if is_lethal:
                    self._on_boss_defeated(boss_rect.centerx, boss_rect.centery)
                    return

        # 2. Hero Sword vs Boss Crescent Energy Blades (and Hazard Wave Contact on Hero)
        for wave in self.boss.waves:
            if wave.is_destroyed:
                continue
            wave_rect = wave.get_rect()

            if sword_hb is not None and wave.can_be_sliced and sword_hb.colliderect(wave_rect):
                wave.is_destroyed = True
                self.particles.burst(wave.x, wave.y, count=12, color=COLOR_CYAN, speed=120.0, size=2.5)
                self.popups.append(FloatingPopup(wave.x, wave.y - 14, "CORTADO!", COLOR_CYAN, 0.45, 0.45))
                continue

            if self.invulnerable_timer <= 0 and player_rect.colliderect(wave_rect):
                wave.is_destroyed = True
                self._damage_player(1)
                if not self.is_dead:
                    self.player.vy = -195.0
                    self.player.is_grounded = False
                    self.player.is_dashing = False
                return

        # 3. Boss Body & Active Greatsword Cleave Contact on Hero
        boss_hit = player_rect.colliderect(boss_rect)
        if not boss_hit and self.boss.active_sword_hitbox is not None:
            boss_hit = player_rect.colliderect(self.boss.active_sword_hitbox)

        if boss_hit and self.invulnerable_timer <= 0:
            self._damage_player(1)
            if not self.is_dead:
                self.player.vy = -210.0
                self.player.is_grounded = False
                self.player.is_dashing = False

    def _on_boss_defeated(self, bx: float, by: float):
        """Handles Boss defeat: explodes crimson/gold particles, unlocks gate, and reveals Fourth Seal."""
        self.boss_defeated = True
        self.boss_gate_locked = False
        self.particles.burst(bx, by, count=42, color=COLOR_RED, speed=210.0, size=4.0)
        self.particles.burst(bx, by, count=30, color=COLOR_GOLD, speed=175.0, size=3.5)
        self.particles.burst(bx, by, count=18, color=COLOR_WHITE, speed=140.0, size=3.0)
        self.trigger_banner("★ GUARDIÃO VENCIDO! COLETE O 4º SELO CÓSMICO! ★", COLOR_GOLD, duration=3.0)

    def _update_secret_wall_and_portal(self, dt: float):
        """Handles sword damage against the cracked Castlevania wall and Secret 1 Lobby warp portal."""
        if not self.secret_wall_broken:
            if self.player.is_attacking and self.player.sword_hitbox:
                wall_id = id(self.level.secret_wall_rect)
                if wall_id not in self.player.hit_targets_this_swing:
                    if self.player.sword_hitbox.colliderect(self.level.secret_wall_rect):
                        self.player.hit_targets_this_swing.add(wall_id)
                        damage = self.player.current_attack_damage
                        self.secret_wall_hp = max(0, self.secret_wall_hp - damage)
                        self.secret_wall_flash = 0.14
                        self.hitstop = self.HITSTOP_NORMAL
                        self.shake.trigger(duration=0.14, magnitude=3.5)

                        wx = float(self.level.secret_wall_rect.centerx)
                        wy = float(self.level.secret_wall_rect.centery)
                        self.particles.burst(wx, wy, count=14, color=COLOR_LIGHT_GRAY, speed=110.0, size=3.0)
                        self.particles.burst(wx, wy, count=6, color=COLOR_PURPLE, speed=80.0, size=2.5)

                        if self.secret_wall_hp <= 0:
                            self._shatter_secret_wall()
                        else:
                            self.popups.append(FloatingPopup(wx, wy - 16, "RACHADURA!", COLOR_PURPLE, 0.55, 0.55))
        else:
            # Ambient mystical particles from the revealed Secret Rift Portal
            portal = self.level.secret_portal_rect
            if random.random() < 0.20:
                self.particles.burst(
                    portal.centerx + random.uniform(-10, 10),
                    portal.centery + random.uniform(-18, 18),
                    count=1,
                    color=COLOR_PURPLE if random.random() < 0.6 else COLOR_GOLD,
                    speed=28.0,
                    size=2.0,
                )

            if self.player.get_rect().colliderect(portal):
                pressed = self.input_manager.just_pressed_keys
                enter_portal = (
                    pygame.K_UP in pressed
                    or pygame.K_e in pressed
                    or pygame.K_RETURN in pressed
                )
                if enter_portal:
                    self.game_state.flags["stage_04_secret_warp"] = True
                    self.game_state.flags["secret_01_unlocked"] = True
                    if self.scene_manager is not None:
                        self.scene_manager.switch_to("lobby")

    def _shatter_secret_wall(self):
        """Destroys the cracked stone tiles, reveals the secret alcove on the mini-map, and celebrates."""
        self.secret_wall_broken = True
        for tc, tr in self.level.secret_wall_tiles:
            self.level.grid[tr][tc] = TILE_EMPTY

        # Rebuild mini-map so the newly uncovered secret chamber lights up in purple!
        self.minimap_base = self._build_minimap_surface()

        wall = self.level.secret_wall_rect
        self.shake.trigger(duration=0.28, magnitude=5.5)
        for wy in range(wall.top + 10, wall.bottom, 22):
            self.particles.burst(wall.centerx, wy, count=10, color=COLOR_LIGHT_GRAY, speed=135.0, size=3.5)
            self.particles.burst(wall.centerx, wy, count=6, color=COLOR_PURPLE, speed=110.0, size=3.0)
        self.trigger_banner("★ PAREDE SECRETA QUEBRADA! CÂMARA OCULTA REVELADA! ★", COLOR_PURPLE, duration=2.6)

    def _update_fourth_seal(self, dt: float):
        """Animates the floating Fourth Cosmic Seal and handles victory collection after Boss defeat."""
        if not self.boss_defeated or self.seal_collected:
            return

        sx, sy = self.level.fourth_seal_pos
        if random.random() < 0.22:
            col = random.choice([COLOR_GOLD, COLOR_RED, COLOR_CYAN])
            self.particles.burst(sx + random.uniform(-10, 10), sy + random.uniform(-10, 10), count=1, color=col, speed=32.0, size=2.0)

        dist = math.hypot(self.player.x - sx, (self.player.y - 13.0) - sy)
        if dist < self.SEAL_PICKUP_RADIUS:
            self.seal_collected = True
            self.game_state.seals_collected = max(self.game_state.seals_collected, 4)
            self.game_state.flags["stage_04_cleared"] = True
            self.shake.trigger(duration=0.36, magnitude=5.5)
            self.particles.burst(sx, sy, count=36, color=COLOR_GOLD, speed=175.0, size=4.0)
            self.particles.burst(sx, sy, count=24, color=COLOR_RED, speed=145.0, size=3.5)
            self.particles.burst(sx, sy, count=18, color=COLOR_CYAN, speed=120.0, size=3.0)

    def _update_double_jump_relic(self, dt: float):
        """Updates the dropped Double Jump Relic pickup and unlocks Double Jump upon touch."""
        if self.double_jump_collected or self.double_jump_pickup is None:
            return

        pickup = self.double_jump_pickup
        pickup.update(dt, self.level.solids, self.level.one_way_platforms, self.level.spikes)

        if random.random() < 0.28:
            col = COLOR_CYAN if random.random() < 0.65 else COLOR_GOLD
            self.particles.burst(pickup.x + random.uniform(-8, 8), pickup.y - 10 + random.uniform(-8, 8), count=1, color=col, speed=30.0, size=2.0)

        if self.player.get_rect().colliderect(pickup.get_rect()):
            pickup.is_collected = True
            self.double_jump_pickup = None
            self.double_jump_collected = True
            self.player.has_double_jump = True
            self.player.air_jumps_remaining = 1
            self.player.jump_buffer_timer = 0.0
            self.hitstop = self.HITSTOP_FINISHER
            self.shake.trigger(duration=0.28, magnitude=4.5)
            self.particles.burst(pickup.x, pickup.y - 10, count=28, color=COLOR_CYAN, speed=165.0, size=3.5)
            self.particles.burst(pickup.x, pickup.y - 10, count=18, color=COLOR_GOLD, speed=135.0, size=3.0)
            self.popups.append(FloatingPopup(pickup.x, pickup.y - 24, "★ PULO DUPLO! ★", COLOR_CYAN, 1.1, 1.1))
            self.trigger_banner("★ UPGRADE OBTIDO: PULO DUPLO! (APERTE Z NO AR) ★", COLOR_CYAN, duration=3.0)

    def _update_checkpoints(self):
        """Activates Sealing Brazier checkpoints on contact, healing and saving respawn position."""
        player_rect = self.player.get_rect()
        for cp in self.level.checkpoints:
            # Emit gentle embers from lit braziers
            if cp.is_active and random.random() < 0.14:
                self.particles.burst(cp.pixel_x, cp.pixel_y - 22, count=1, color=COLOR_CYAN, speed=22.0, size=2.0)

            if not cp.is_active and player_rect.colliderect(cp.get_rect()):
                cp.is_active = True
                self.respawn_pos = (cp.pixel_x, cp.pixel_y)
                self.active_checkpoint_name = cp.name
                self.player_hp = self.PLAYER_MAX_HP
                self.shake.trigger(duration=0.16, magnitude=3.0)
                self.particles.burst(cp.pixel_x, cp.pixel_y - 18, count=22, color=COLOR_GOLD, speed=110.0, size=3.0)
                self.particles.burst(cp.pixel_x, cp.pixel_y - 18, count=14, color=COLOR_CYAN, speed=85.0, size=2.5)
                self.trigger_banner(f"★ CHECKPOINT ATIVADO: {cp.name} (VIDA RESTAURADA) ★", COLOR_CYAN, duration=2.2)

    def _update_hazards(self):
        """Checks collision against castle spikes and applies damage + recovery hop."""
        if self.invulnerable_timer > 0:
            return

        player_rect = self.player.get_rect()
        for spike in self.level.spikes:
            if player_rect.colliderect(spike):
                self._damage_player(1)
                if not self.is_dead:
                    self.player.vy = self.SPIKE_KNOCKBACK_VY
                    self.player.is_grounded = False
                    self.player.is_dashing = False
                break

    def _damage_player(self, amount: int):
        """Applies damage to the hero with invulnerability frames and Game Over check."""
        self.player_hp = max(0, self.player_hp - amount)
        self.invulnerable_timer = self.PLAYER_INVULN_TIME
        self.shake.trigger(duration=0.22, magnitude=5.0)
        self.particles.burst(self.player.x, self.player.y - 14, count=16, color=COLOR_RED, speed=130.0, size=3.0)
        self.popups.append(FloatingPopup(self.player.x, self.player.y - 32, f"-{amount}", COLOR_RED, 0.6, 0.6))

        if self.player_hp <= 0:
            self.is_dead = True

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

    def _update_combat_targets(self, dt: float):
        """Updates enemies, candles, projectiles, hearts, and resolves sword & contact collisions."""
        player_rect = self.player.get_rect()
        sword_hb = self.player.sword_hitbox if self.player.is_attacking else None
        is_finisher = (self.player.combo_step == CitadelPlayer.COMBO_CUT_3)

        # 1. Training Dummies (Boss Chamber placeholder)
        for dummy in self.dummies:
            dummy.update(dt)
            if sword_hb is not None:
                dummy_id = id(dummy)
                if dummy_id not in self.player.hit_targets_this_swing and sword_hb.colliderect(dummy.get_rect()):
                    self.player.hit_targets_this_swing.add(dummy_id)
                    damage = self.player.current_attack_damage
                    dummy.on_hit(damage, self.player.facing, is_finisher)
                    self.hitstop = self.HITSTOP_FINISHER if is_finisher else self.HITSTOP_NORMAL
                    self.shake.trigger(duration=0.16 if is_finisher else 0.08, magnitude=4.5 if is_finisher else 2.2)
                    hit_col = COLOR_GOLD if is_finisher else COLOR_CYAN
                    self.particles.burst(dummy.x, dummy.ground_y - 20, count=18 if is_finisher else 9, color=hit_col, speed=150.0, size=3.0)
                    pop_text = f"-{damage} FINALIZADOR!" if is_finisher else f"-{damage}"
                    self.popups.append(FloatingPopup(dummy.x, dummy.ground_y - 38, pop_text, hit_col, 0.65, 0.65))

        # 2. Breakable Castlevania Gothic Candles -> Drop HeartPickups (or the hidden Double Jump Relic!)
        for c_idx, candle in enumerate(self.candles):
            if candle.is_broken:
                continue
            candle.update(dt)
            if sword_hb is not None and sword_hb.colliderect(candle.get_rect()):
                candle.is_broken = True
                self.particles.burst(candle.x, candle.y - 16, count=12, color=COLOR_ORANGE, speed=95.0, size=2.5)
                self.particles.burst(candle.x, candle.y - 16, count=8, color=COLOR_GOLD, speed=75.0, size=2.0)
                if (
                    not self.double_jump_collected
                    and self.double_jump_pickup is None
                    and self.relic_host_kind == "candle"
                    and c_idx == self.relic_host_index
                ):
                    self.double_jump_pickup = DoubleJumpPickup(candle.x, candle.y - 10)
                    self.particles.burst(candle.x, candle.y - 16, count=18, color=COLOR_CYAN, speed=130.0, size=3.0)
                    self.popups.append(FloatingPopup(candle.x, candle.y - 32, "★ RELÍQUIA! ★", COLOR_CYAN, 0.95, 0.95))
                else:
                    self.hearts.append(HeartPickup(candle.x, candle.y - 10))

        # 3. Citadel Enemies (SkeletonKnight, MedusaWisp, BoneTurret)
        for e_idx, enemy in enumerate(self.enemies):
            if enemy.is_dead:
                continue

            enemy.update(
                dt,
                self.player.x,
                self.player.y,
                self.level.solids,
                self.level.one_way_platforms,
                self.level.spikes,
                self.projectiles,
                self.particles,
            )

            enemy_rect = enemy.get_rect()

            # Check Player Sword Strike on Enemy
            if sword_hb is not None:
                enemy_id = id(enemy)
                if enemy_id not in self.player.hit_targets_this_swing and sword_hb.colliderect(enemy_rect):
                    self.player.hit_targets_this_swing.add(enemy_id)
                    damage = self.player.current_attack_damage
                    hit_dir = 1 if enemy.x >= self.player.x else -1
                    is_lethal = enemy.take_damage(damage, hit_dir, is_finisher)

                    self.hitstop = self.HITSTOP_FINISHER if (is_finisher or is_lethal) else self.HITSTOP_NORMAL
                    self.shake.trigger(
                        duration=0.16 if (is_finisher or is_lethal) else 0.08,
                        magnitude=4.2 if (is_finisher or is_lethal) else 2.2,
                    )
                    hit_col = COLOR_GOLD if is_finisher else COLOR_CYAN
                    self.particles.burst(
                        enemy_rect.centerx,
                        enemy_rect.centery,
                        count=20 if is_lethal else (14 if is_finisher else 8),
                        color=COLOR_ORANGE if is_lethal else hit_col,
                        speed=155.0 if is_lethal else 120.0,
                        size=3.0,
                    )
                    pop_text = f"-{damage}!" if is_finisher else f"-{damage}"
                    self.popups.append(FloatingPopup(enemy_rect.centerx, enemy_rect.top - 8, pop_text, hit_col, 0.60, 0.60))

                    if is_lethal:
                        if (
                            not self.double_jump_collected
                            and self.double_jump_pickup is None
                            and self.relic_host_kind == "enemy"
                            and e_idx == self.relic_host_index
                        ):
                            self.double_jump_pickup = DoubleJumpPickup(float(enemy_rect.centerx), float(enemy_rect.centery))
                            self.particles.burst(enemy_rect.centerx, enemy_rect.centery, count=20, color=COLOR_CYAN, speed=140.0, size=3.0)
                            self.popups.append(FloatingPopup(enemy_rect.centerx, enemy_rect.top - 22, "★ RELÍQUIA! ★", COLOR_CYAN, 0.95, 0.95))
                        elif random.random() < BaseCitadelEnemy.HEART_DROP_CHANCE:
                            self.hearts.append(HeartPickup(float(enemy_rect.centerx), float(enemy_rect.centery)))
                        continue

            # Check Enemy Contact Damage on Player
            if self.invulnerable_timer <= 0 and player_rect.colliderect(enemy_rect):
                self._damage_player(1)
                if not self.is_dead:
                    self.player.vy = -190.0
                    self.player.is_grounded = False
                    self.player.is_dashing = False

        # 4. Enemy Projectiles (Can be sliced away with the sword!)
        active_projectiles: list[CitadelProjectile] = []
        for proj in self.projectiles:
            if not proj.update(dt, self.level.solids):
                continue

            proj_rect = proj.get_rect()
            if sword_hb is not None and sword_hb.colliderect(proj_rect):
                # Cleaved projectile out of mid-air!
                proj.is_destroyed = True
                self.particles.burst(proj.x, proj.y, count=10, color=COLOR_CYAN, speed=110.0, size=2.5)
                self.popups.append(FloatingPopup(proj.x, proj.y - 12, "CORTADO!", COLOR_CYAN, 0.45, 0.45))
                continue

            if self.invulnerable_timer <= 0 and player_rect.colliderect(proj_rect):
                proj.is_destroyed = True
                self._damage_player(1)
                continue

            active_projectiles.append(proj)
        self.projectiles = active_projectiles

        # 5. Collectible Healing HeartPickups
        active_hearts: list[HeartPickup] = []
        for heart in self.hearts:
            if not heart.update(dt, self.level.solids, self.level.one_way_platforms):
                continue

            if player_rect.colliderect(heart.get_rect()):
                heart.is_collected = True
                if self.player_hp < self.PLAYER_MAX_HP:
                    self.player_hp = min(self.PLAYER_MAX_HP, self.player_hp + 1)
                    self.popups.append(FloatingPopup(heart.x, heart.y - 16, "+1 HP", COLOR_GREEN, 0.70, 0.70))
                else:
                    self.popups.append(FloatingPopup(heart.x, heart.y - 16, "HP CHEIO", COLOR_PINK, 0.55, 0.55))
                self.particles.burst(heart.x, heart.y - 8, count=10, color=COLOR_PINK, speed=75.0, size=2.5)
                continue

            active_hearts.append(heart)
        self.hearts = active_hearts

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

        # 1. Moonlit Gothic Sky & Multi-Layer Parallax Castle Skyline
        self._draw_background(surface, cam_x, cam_y)

        # 2. Visible Tile Grid (Solids, One-Way Platforms, Spikes & Boss Gate)
        self._draw_visible_tiles(surface, cam_x, cam_y)

        # 3. Sealing Brazier Checkpoints, Breakable Gothic Candles & Secret Rift Portal
        self._draw_checkpoints(surface, cam_x, cam_y)
        for candle in self.candles:
            candle.draw(surface, cam_x, cam_y)
        if self.secret_wall_broken:
            self._draw_secret_portal(surface, cam_x, cam_y)

        # 4. Collectible Heart Pickups, Dropped Double Jump Relic & Floating Fourth Cosmic Seal
        for heart in self.hearts:
            heart.draw(surface, cam_x, cam_y)
        if self.double_jump_pickup is not None:
            self.double_jump_pickup.draw(surface, cam_x, cam_y)
            px = int(self.double_jump_pickup.x - cam_x)
            py = int(self.double_jump_pickup.y - 34 - cam_y)
            TextRenderer.draw_text(surface, "★ PULO DUPLO ★", px, py, size=11, color=COLOR_CYAN, align="center")
        if self.boss_defeated and not self.seal_collected:
            self._draw_fourth_seal(surface, cam_x, cam_y)

        # 5. Citadel Enemies, Boss Crimson Warden & Training Dummies
        for enemy in self.enemies:
            enemy.draw(surface, cam_x, cam_y)
        self.boss.draw(surface, cam_x, cam_y)
        for dummy in self.dummies:
            dummy.draw(surface, cam_x, cam_y)

        # 6. Hero Player (blinks during invulnerability)
        if not self.is_dead:
            if self.invulnerable_timer <= 0 or int(pygame.time.get_ticks() / 65) % 2 == 0:
                self.player.draw(surface, cam_x, cam_y)

        # 7. Enemy Fireball Projectiles
        for proj in self.projectiles:
            proj.draw(surface, cam_x, cam_y)

        # 8. World Particles
        self.particles.draw(surface, -cam_x, -cam_y)

        # 9. Floating Combat Popups
        for pop in self.popups:
            TextRenderer.draw_text(surface, pop.text, int(pop.x - cam_x), int(pop.y - cam_y), size=14, color=pop.color, align="center")

        # 10. HUD: Vitality, Mobility, Combo Gauge, Architectural Mini-Map & Banners
        self._draw_hud(surface)

        # 11. Victory & Game Over Overlays
        if self.seal_collected:
            self._draw_victory_screen(surface)
        elif self.is_dead:
            self._draw_game_over(surface)

    def _draw_background(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        """Renders Gothic night sky, full moon, and parallax silhouettes adapting to elevation."""
        surface.fill(self.COLOR_SKY_TOP)
        horizon_y = max(40, int(INTERNAL_HEIGHT * 0.55 - cam_y * 0.15))
        pygame.draw.rect(surface, self.COLOR_SKY_MID, (0, horizon_y, INTERNAL_WIDTH, INTERNAL_HEIGHT - horizon_y))

        # Giant Gothic Full Moon
        moon_x = 500 - int(cam_x * 0.05)
        moon_y = 72 - int(cam_y * 0.06)
        halo = pygame.Surface((96, 96), pygame.SRCALPHA)
        pygame.draw.circle(halo, (220, 200, 180, 32), (48, 48), 44)
        surface.blit(halo, (moon_x - 48, moon_y - 48))
        pygame.draw.circle(surface, self.COLOR_MOON, (moon_x, moon_y), 26)

        # Far parallax cathedral spires (factor 0.15)
        far_x = int(cam_x * 0.15)
        far_y = int(cam_y * 0.12)
        for tx in range(0, 1600, 140):
            sx = tx - far_x
            if -70 <= sx <= INTERNAL_WIDTH + 70:
                base_y = 210 - far_y
                pygame.draw.rect(surface, self.COLOR_SILHOUETTE_FAR, (sx, base_y, 50, 260))
                pygame.draw.polygon(surface, self.COLOR_SILHOUETTE_FAR, [(sx - 4, base_y), (sx + 25, base_y - 54), (sx + 54, base_y)])

        # Near parallax castle windows & arches (factor 0.35)
        near_x = int(cam_x * 0.35)
        near_y = int(cam_y * 0.25)
        for bx in range(0, 2200, 112):
            sx = bx - near_x
            if -80 <= sx <= INTERNAL_WIDTH + 80:
                top_y = 240 - near_y
                pygame.draw.rect(surface, self.COLOR_SILHOUETTE_NEAR, (sx, top_y, 76, 260))
                pygame.draw.rect(surface, (105, 42, 68), (sx + 32, top_y + 22, 12, 28), border_radius=5)

    def _draw_visible_tiles(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        """Viewport-culled renderer for solid masonry, one-way ledges, spikes, and the Boss Gate."""
        start_c = max(0, cam_x // TILE_SIZE - 1)
        end_c = min(MAP_COLS - 1, (cam_x + INTERNAL_WIDTH) // TILE_SIZE + 1)
        start_r = max(0, cam_y // TILE_SIZE - 1)
        end_r = min(MAP_ROWS - 1, (cam_y + INTERNAL_HEIGHT) // TILE_SIZE + 1)

        grid = self.level.grid
        for r in range(start_r, end_r + 1):
            row = grid[r]
            sy = r * TILE_SIZE - cam_y
            for c in range(start_c, end_c + 1):
                tile = row[c]
                if tile == TILE_EMPTY:
                    continue

                sx = c * TILE_SIZE - cam_x
                rect = pygame.Rect(sx, sy, TILE_SIZE, TILE_SIZE)

                if tile == TILE_SOLID:
                    pygame.draw.rect(surface, self.COLOR_STONE_FILL, rect)
                    # Highlighted top edge when exposed to open air above
                    if r > 0 and grid[r - 1][c] != TILE_SOLID:
                        pygame.draw.rect(surface, self.COLOR_STONE_TOP, (sx, sy, TILE_SIZE, 4))
                    pygame.draw.rect(surface, self.COLOR_STONE_BORDER, rect, width=1)
                    # Subtle stone mortar detail
                    mortar_x = sx + (12 if (r + c) % 2 == 0 else 6)
                    pygame.draw.line(surface, self.COLOR_STONE_BORDER, (mortar_x, sy + 5), (mortar_x, sy + TILE_SIZE - 2), 1)

                elif tile == TILE_ONE_WAY:
                    ledge = pygame.Rect(sx, sy, TILE_SIZE, 8)
                    pygame.draw.rect(surface, self.COLOR_PLATFORM_WOOD, ledge)
                    pygame.draw.line(surface, self.COLOR_PLATFORM_HIGHLIGHT, (sx, sy + 1), (sx + TILE_SIZE - 1, sy + 1), 2)
                    pygame.draw.rect(surface, COLOR_BLACK, ledge, width=1)

                elif tile == TILE_SPIKE:
                    # Pair of razor-sharp gothic iron spikes resting on the lower half
                    for ox in (0, 12):
                        pts = [(sx + ox + 1, sy + TILE_SIZE), (sx + ox + 6, sy + 9), (sx + ox + 11, sy + TILE_SIZE)]
                        pygame.draw.polygon(surface, self.COLOR_SPIKE_STEEL, pts)
                        pygame.draw.polygon(surface, COLOR_BLACK, pts, width=1)
                        # Crimson warning tip
                        tip_pts = [(sx + ox + 4, sy + 14), (sx + ox + 6, sy + 9), (sx + ox + 8, sy + 14)]
                        pygame.draw.polygon(surface, self.COLOR_SPIKE_TIP, tip_pts)

                elif tile == TILE_BOSS_GATE:
                    if self.boss_gate_locked:
                        # Sealed solid iron portcullis with glowing crimson lock bars
                        pygame.draw.rect(surface, (36, 28, 42), rect)
                        for bx in (sx + 4, sx + 11, sx + 18):
                            pygame.draw.line(surface, (115, 118, 138), (bx, sy), (bx, sy + TILE_SIZE), 3)
                        pygame.draw.line(surface, COLOR_RED, (sx, sy + 12), (sx + TILE_SIZE, sy + 12), 2)
                        pygame.draw.rect(surface, COLOR_GOLD, rect, width=1)
                    else:
                        # Shimmering open Gothic Boss Threshold Archway
                        pulse = int(45 + math.sin(self.anim_time * 5.0) * 25)
                        gate_surf = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
                        gate_surf.fill((220, 60, 80, pulse))
                        surface.blit(gate_surf, (sx, sy))
                        pygame.draw.line(surface, COLOR_GOLD, (sx + 2, sy), (sx + 2, sy + TILE_SIZE), 2)
                        pygame.draw.line(surface, COLOR_GOLD, (sx + TILE_SIZE - 3, sy), (sx + TILE_SIZE - 3, sy + TILE_SIZE), 2)

                elif tile == TILE_SECRET_WALL:
                    # Disguised stone masonry with subtle Castlevania cracks (glows violet once struck!)
                    fill_col = COLOR_WHITE if self.secret_wall_flash > 0 else (58, 52, 74)
                    pygame.draw.rect(surface, fill_col, rect)
                    pygame.draw.rect(surface, self.COLOR_STONE_BORDER, rect, width=1)
                    damaged = self.secret_wall_hp < self.SECRET_WALL_MAX_HP
                    crack_col = COLOR_PURPLE if damaged else (22, 16, 30)
                    pygame.draw.lines(
                        surface,
                        crack_col,
                        False,
                        [(sx + 18, sy + 2), (sx + 12, sy + 9), (sx + 16, sy + 15), (sx + 8, sy + 22)],
                        2 if damaged else 1,
                    )
                    if damaged:
                        pygame.draw.line(surface, COLOR_GOLD, (sx + 12, sy + 9), (sx + 21, sy + 13), 1)

    def _draw_checkpoints(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        """Renders Gothic Sealing Braziers (dim when unlit, glowing cyan-gold when active)."""
        for cp in self.level.checkpoints:
            cx = int(cp.pixel_x - cam_x)
            cy = int(cp.pixel_y - cam_y)
            if cx < -30 or cx > INTERNAL_WIDTH + 30 or cy < -40 or cy > INTERNAL_HEIGHT + 40:
                continue

            # Iron brazier pedestal
            pygame.draw.rect(surface, (62, 66, 80), (cx - 4, cy - 16, 8, 16))
            pygame.draw.polygon(surface, (85, 90, 108), [(cx - 9, cy - 20), (cx + 9, cy - 20), (cx + 5, cy - 13), (cx - 5, cy - 13)])
            pygame.draw.line(surface, COLOR_BLACK, (cx - 9, cy - 20), (cx + 9, cy - 20), 1)

            if cp.is_active:
                flicker = math.sin(self.anim_time * 16.0) * 2.5
                # Glowing radial halo
                halo = pygame.Surface((36, 36), pygame.SRCALPHA)
                pygame.draw.circle(halo, (60, 210, 230, 75), (18, 18), 16)
                surface.blit(halo, (cx - 18, cy - 42))
                # Flame tongue
                flame_pts = [(cx - 6, cy - 20), (cx, cy - 34 - int(flicker)), (cx + 6, cy - 20)]
                pygame.draw.polygon(surface, COLOR_CYAN, flame_pts)
                inner_pts = [(cx - 3, cy - 20), (cx, cy - 29 - int(flicker * 0.6)), (cx + 3, cy - 20)]
                pygame.draw.polygon(surface, COLOR_GOLD, inner_pts)
            else:
                TextRenderer.draw_text(surface, "CHECKPOINT", cx, cy - 34, size=10, color=COLOR_LIGHT_GRAY, align="center")

    def _draw_minimap(self, surface: pygame.Surface):
        """Draws the Castlevania-style architectural mini-map in the top-right corner."""
        map_x = INTERNAL_WIDTH - MAP_COLS - 14
        map_y = 60
        frame = pygame.Rect(map_x - 3, map_y - 3, MAP_COLS + 6, MAP_ROWS + 6)
        TextRenderer.draw_panel(surface, frame, bg_color=(12, 10, 18), border_color=COLOR_PURPLE, border_width=1)
        surface.blit(self.minimap_base, (map_x, map_y))

        # Draw Checkpoints on Mini-Map
        for cp in self.level.checkpoints:
            col = COLOR_CYAN if cp.is_active else COLOR_GOLD
            pygame.draw.circle(surface, col, (map_x + cp.tile_x, map_y + cp.tile_y), 2)

        # Draw pulsing Player Marker
        ptx = max(0, min(MAP_COLS - 1, int(self.player.x // TILE_SIZE)))
        pty = max(0, min(MAP_ROWS - 1, int((self.player.y - 12) // TILE_SIZE)))
        marker_col = COLOR_WHITE if int(self.anim_time * 6.0) % 2 == 0 else COLOR_CYAN
        pygame.draw.circle(surface, marker_col, (map_x + ptx, map_y + pty), 2)

    def _draw_hud(self, surface: pygame.Surface):
        """Draws Vitality gauge, current Zone, Combo Gauge, Mini-Map, and controls bar."""
        # 1. Top-Left Vitality & Zone Panel
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(12, 10, 214, 46),
            bg_color=(18, 14, 28),
            border_color=COLOR_PURPLE,
            border_width=1,
        )
        zone_title = self.current_zone_name if self.current_zone_name else "CIDADELA DOS ESQUECIDOS"
        TextRenderer.draw_text(surface, zone_title, 20, 15, size=12, color=COLOR_GOLD)

        # 6-Segment Mega Man / Castlevania Vitality Bar
        TextRenderer.draw_text(surface, "HP", 20, 34, size=12, color=COLOR_LIGHT_GRAY)
        for i in range(self.PLAYER_MAX_HP):
            seg_x = 42 + i * 16
            seg_y = 33
            filled = i < self.player_hp
            seg_col = COLOR_RED if filled else (38, 28, 44)
            pygame.draw.rect(surface, seg_col, (seg_x, seg_y, 13, 12), border_radius=2)
            pygame.draw.rect(surface, COLOR_PINK if filled else COLOR_DARK_GRAY, (seg_x, seg_y, 13, 12), width=1, border_radius=2)

        # State tag beside HP bar (+ Double Jump Relic badge once unlocked!)
        state_col = COLOR_CYAN if (self.player.is_dashing or self.player.is_dash_jumping) else COLOR_LIGHT_GRAY
        TextRenderer.draw_text(surface, self.player.state_label, 145, 34, size=11, color=state_col)
        if self.double_jump_collected:
            TextRenderer.draw_panel(
                surface,
                pygame.Rect(232, 10, 96, 22),
                bg_color=(14, 24, 34),
                border_color=COLOR_CYAN,
                border_width=1,
            )
            TextRenderer.draw_text(surface, "★ PULO DUPLO", 280, 15, size=11, color=COLOR_CYAN, align="center")

        # 2. Top-Right Live 3-Hit Combo Gauge
        combo_x = INTERNAL_WIDTH - 196
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(combo_x, 10, 184, 42),
            bg_color=(18, 14, 28),
            border_color=COLOR_GOLD if self.player.combo_step == CitadelPlayer.COMBO_CUT_3 else COLOR_MID_GRAY,
            border_width=1,
        )
        TextRenderer.draw_text(surface, "COMBO DE ESPADA", combo_x + 92, 14, size=11, color=COLOR_LIGHT_GRAY, align="center")

        active_step = self.player.combo_step
        chained_step = self.player.last_ground_cut if self.player.combo_window_timer > 0 else 0
        for idx, (label, step_id, col) in enumerate([
            ("1", CitadelPlayer.COMBO_CUT_1, COLOR_CYAN),
            ("2", CitadelPlayer.COMBO_CUT_2, CitadelPlayer.COLOR_CUT_2),
            ("3!", CitadelPlayer.COMBO_CUT_3, COLOR_GOLD),
        ]):
            bx = combo_x + 14 + idx * 55
            by = 28
            is_lit = (active_step == step_id) or (chained_step >= step_id and active_step == 0)
            fill = col if is_lit else (32, 28, 44)
            txt_col = COLOR_BLACK if is_lit else COLOR_MID_GRAY
            pygame.draw.rect(surface, fill, (bx, by, 44, 17), border_radius=3)
            pygame.draw.rect(surface, col if is_lit else COLOR_DARK_GRAY, (bx, by, 44, 17), width=1, border_radius=3)
            TextRenderer.draw_text(surface, label, bx + 22, by + 2, size=11, color=txt_col, align="center")

        # 3. Architectural Mini-Map (hidden during active Boss Duel) or Boss HP Bar
        boss_hud_visible = self.boss.state not in (CitadelWarden.STATE_DORMANT, CitadelWarden.STATE_DEFEATED)
        if boss_hud_visible:
            self.boss.draw_boss_hud(surface)
        else:
            self._draw_minimap(surface)

        # 4. Top-Center Diegetic Banner (Zone transition / Checkpoint / Boss Callout)
        if self.banner_text and self.banner_timer > 0:
            banner_y = 98 if boss_hud_visible else 60
            bw = min(440, max(230, len(self.banner_text) * 7 + 28))
            TextRenderer.draw_panel(
                surface,
                pygame.Rect((INTERNAL_WIDTH - bw) // 2, banner_y, bw, 24),
                bg_color=(16, 12, 24),
                border_color=self.banner_color,
                border_width=1,
            )
            TextRenderer.draw_text(surface, self.banner_text, INTERNAL_WIDTH // 2, banner_y + 6, size=13, color=self.banner_color, align="center")

        # 5. Bottom Controls Bar
        TextRenderer.draw_panel(
            surface,
            pygame.Rect((INTERNAL_WIDTH - 610) // 2, INTERNAL_HEIGHT - 22, 610, 19),
            bg_color=(16, 12, 24),
            border_color=(60, 48, 82),
            border_width=1,
        )
        hint = "[SETAS] Mover  [Z] Pulo/Wall-Jump  [▼+Z] Descer  [X] Combo/Giro  [A] Dash  [R] Checkpoint  [ESC] Menu"
        TextRenderer.draw_text(surface, hint, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 17, size=11, color=COLOR_LIGHT_GRAY, align="center")

    def _draw_secret_portal(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        """Renders the swirling purple Rift Portal inside the Bell Tower hidden chamber."""
        portal = self.level.secret_portal_rect.move(-cam_x, -cam_y)
        if portal.right < -20 or portal.left > INTERNAL_WIDTH + 20 or portal.bottom < -20 or portal.top > INTERNAL_HEIGHT + 20:
            return

        cx, cy = portal.center
        pulse = int(math.sin(self.anim_time * 5.0) * 3)

        # Outer mystical purple aura
        aura = pygame.Surface((portal.width + 24, portal.height + 24), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (150, 60, 230, 85), (0, 0, portal.width + 24, portal.height + 24))
        surface.blit(aura, (portal.left - 12, portal.top - 12))

        # Swirling rift core
        pygame.draw.ellipse(surface, (42, 16, 68), portal)
        pygame.draw.ellipse(surface, COLOR_PURPLE, portal, width=3)
        inner = portal.inflate(-10 + pulse, -14 + pulse)
        if inner.width > 4 and inner.height > 4:
            pygame.draw.ellipse(surface, COLOR_CYAN, inner, width=2)
        pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 4)

        # Prompt when hero stands in front of the rift
        if self.player.get_rect().colliderect(self.level.secret_portal_rect):
            TextRenderer.draw_text(surface, "★ [▲ / E] PORTAL SECRETO (LOBBY) ★", cx, portal.top - 18, size=12, color=COLOR_GOLD, align="center")
        else:
            TextRenderer.draw_text(surface, "FENDA SECRETA", cx, portal.top - 16, size=11, color=COLOR_PURPLE, align="center")

    def _draw_fourth_seal(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        """Renders the floating Fourth Cosmic Seal hovering in the Boss Chamber after victory."""
        bob = math.sin(self.anim_time * 3.8) * 4.5
        sx = int(self.level.fourth_seal_pos[0] - cam_x)
        sy = int(self.level.fourth_seal_pos[1] + bob - cam_y)

        # Radiant crimson-gold halo
        halo = pygame.Surface((56, 56), pygame.SRCALPHA)
        alpha = int(95 + math.sin(self.anim_time * 5.5) * 35)
        pygame.draw.circle(halo, (235, 70, 95, alpha), (28, 28), 24)
        pygame.draw.circle(halo, (255, 215, 80, alpha), (28, 28), 16)
        surface.blit(halo, (sx - 28, sy - 28))

        # 4 Orbiting cosmic light motes
        for i in range(4):
            ang = self.anim_time * 3.0 + i * (math.pi * 0.5)
            mx = sx + int(math.cos(ang) * 18)
            my = sy + int(math.sin(ang) * 9)
            pygame.draw.circle(surface, COLOR_GOLD, (mx, my), 2)

        # Fourth Cosmic Seal Emblem
        pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), 12, width=2)
        pygame.draw.circle(surface, COLOR_RED, (sx, sy), 9)
        diamond = [(sx, sy - 6), (sx + 6, sy), (sx, sy + 6), (sx - 6, sy)]
        pygame.draw.polygon(surface, COLOR_CYAN, diamond)
        pygame.draw.circle(surface, COLOR_WHITE, (sx, sy), 2)

        TextRenderer.draw_text(
            surface,
            "★ QUARTO SELO CÓSMICO (TOQUE PARA COLETAR) ★",
            sx,
            sy - 30,
            size=13,
            color=COLOR_GOLD,
            align="center",
        )

    def _draw_victory_screen(self, surface: pygame.Surface):
        """Renders celebratory Gothic Victory overlay upon claiming the Fourth Cosmic Seal."""
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((14, 10, 22, 180))
        surface.blit(overlay, (0, 0))

        box_w = 456
        box_h = 110
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = (INTERNAL_HEIGHT - box_h) // 2
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(24, 16, 34),
            border_color=COLOR_GOLD,
            border_width=2,
        )
        TextRenderer.draw_text(
            surface,
            "★ QUARTO SELO CÓSMICO RESGATADO! ★",
            INTERNAL_WIDTH // 2,
            box_y + 18,
            size=19,
            color=COLOR_GOLD,
            align="center",
        )
        TextRenderer.draw_text(
            surface,
            "O Guardião foi vencido e a Cidadela repousa em silêncio.",
            INTERNAL_WIDTH // 2,
            box_y + 46,
            size=14,
            color=COLOR_WHITE,
            align="center",
        )
        TextRenderer.draw_text(
            surface,
            "[ESC] Voltar ao Santuário   |   [R] Jogar Novamente",
            INTERNAL_WIDTH // 2,
            box_y + 76,
            size=14,
            color=COLOR_CYAN,
            align="center",
        )

    def _draw_game_over(self, surface: pygame.Surface):
        """Renders Game Over overlay offering instant respawn at the last Checkpoint."""
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((16, 10, 22, 185))
        surface.blit(overlay, (0, 0))

        box_w = 430
        box_h = 98
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = (INTERNAL_HEIGHT - box_h) // 2
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(26, 16, 30),
            border_color=COLOR_RED,
            border_width=2,
        )
        TextRenderer.draw_text(surface, "VOCÊ CAIU NA CIDADELA", INTERNAL_WIDTH // 2, box_y + 16, size=19, color=COLOR_RED, align="center")
        TextRenderer.draw_text(surface, f"Último Checkpoint: {self.active_checkpoint_name}", INTERNAL_WIDTH // 2, box_y + 42, size=13, color=COLOR_GOLD, align="center")
        TextRenderer.draw_text(surface, "[R] Renascer no Checkpoint   |   [ESC] Santuário", INTERNAL_WIDTH // 2, box_y + 66, size=14, color=COLOR_WHITE, align="center")
