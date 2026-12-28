"""
STAGE 3: Forest of Echoes (Floresta dos Ecos).
Genre-Shifter: Bomberman Maze / GBA Forest Glade Branching Routes.
Complete Stage Features:
- Five interconnected forest glades styled after GBA-era forest clearings:
  - entrance: Bifurcation hub (Easy Left 2-glade route vs Hard Right 1-glade route).
  - easy_1 -> easy_2 -> altar: Longer, gentler path with patrol enemies.
  - hard_1 -> altar: Shorter, high-threat path with Echo Stalkers & a hidden strange-tree secret path.
  - altar: Sanctuary clearing where the player claims the Third Cosmic Seal.
- Light Rune placement with cross-shaped explosions (+), destructible trunks/bushes, and power-ups.
- PatrolBeetle (corridor patrol) and EchoStalker (line-of-sight & BFS hunter) enemies.
- Persistent upgrades across glade transitions, route mini-map, and Third Cosmic Seal victory flow.
"""
import math
import random
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_CYAN,
    COLOR_MID_GRAY,
    COLOR_GREEN,
    COLOR_PINK,
    COLOR_PURPLE,
)
from src.core.base_stage import BaseStage
from src.shared.fx.effects import ParticleEmitter, ScreenShake
from src.entities.stage_03_bomber.stage_03_enemies import (
    GridEnemy,
    PatrolBeetle,
    EchoStalker,
)
from src.entities.stage_03_bomber.stage_03_items import (
    LightRune,
    ExplosionFlame,
    PowerUp,
)
from src.systems.stage_03_bomber.stage_03_glade_maps import (
    GRID_COLS,
    GRID_ROWS,
    TILE_FLOOR,
    TILE_WALL_PERIMETER,
    TILE_WALL_PILLAR,
    TILE_BLOCK_TRUNK,
    TILE_BLOCK_BUSH,
    TILE_PATH,
    TILE_ALTAR,
    TILE_SECRET_TREE,
    GladeExit,
    GladeConfig,
    get_forest_glades,
    build_glade_grid,
)
from src.systems.stage_03_bomber.stage_03_bomb_system import (
    check_rune_placement,
    update_runes,
    update_explosions,
)
from src.scenes.stage_03_bomber.stage_03_renderer import (
    build_canopy_backdrop,
    draw_stage_03_world,
)
from src.scenes.stage_03_bomber.stage_03_hud import draw_stage_03_overlays


class Stage03Bomber(BaseStage):
    """Stage 3: Forest of Echoes - Multi-glade Bomberman adventure with branching routes."""
    # Grid Specifications (13x13 square glade)
    GRID_COLS = GRID_COLS
    GRID_ROWS = GRID_ROWS
    TILE_SIZE = 24

    GRID_PIXEL_WIDTH = GRID_COLS * TILE_SIZE   # 312 px
    GRID_PIXEL_HEIGHT = GRID_ROWS * TILE_SIZE  # 312 px

    GRID_OFFSET_X = (INTERNAL_WIDTH - GRID_PIXEL_WIDTH) // 2   # 164 px
    GRID_OFFSET_Y = (INTERNAL_HEIGHT - GRID_PIXEL_HEIGHT) // 2  # 24 px

    # Tile Type Aliases (for external compatibility and readability)
    TILE_FLOOR = TILE_FLOOR
    TILE_WALL_PERIMETER = TILE_WALL_PERIMETER
    TILE_WALL_PILLAR = TILE_WALL_PILLAR
    TILE_BLOCK_TRUNK = TILE_BLOCK_TRUNK
    TILE_BLOCK_BUSH = TILE_BLOCK_BUSH
    TILE_PATH = TILE_PATH
    TILE_ALTAR = TILE_ALTAR
    TILE_SECRET_TREE = TILE_SECRET_TREE

    # Player Dimensions & Baseline Dynamics
    PLAYER_SIZE = 16
    PLAYER_MAX_HP = 3
    PLAYER_INVULN_TIME = 1.2
    DEFAULT_SPEED = 5.0  # Tiles per second (0.20s per step)
    MAX_SPEED = 7.5

    # Initial Rune Capabilities
    DEFAULT_BLAST_RADIUS = 1
    MAX_BLAST_RADIUS = 5
    DEFAULT_MAX_RUNES = 1
    MAX_SIMULTANEOUS_RUNES = 4

    # Enemy Collision, Altar & Glade Transition Timings
    ENEMY_CONTACT_RADIUS = 13.0
    TRANSITION_HALF_DURATION = 0.16  # 0.32s total fade out + fade in
    ALTAR_TILE_X = 6
    ALTAR_TILE_Y = 5
    ALTAR_INTERACT_MANHATTAN = 1

    # GBA Forest Theme Palette
    COLOR_FOREST_BG = (12, 24, 15)
    COLOR_CANOPY_SHADOW = (16, 36, 22)
    COLOR_CANOPY_DARK = (24, 58, 32)
    COLOR_CANOPY_MID = (36, 86, 44)
    COLOR_CANOPY_LIGHT = (56, 122, 60)

    # Secret passage trees: clearly darker than every other tree of the forest
    COLOR_SECRET_SHADOW = (4, 9, 7)
    COLOR_SECRET_DARK = (8, 18, 13)
    COLOR_SECRET_MID = (12, 27, 18)
    COLOR_SECRET_LIGHT = (20, 40, 26)
    COLOR_SECRET_TRUNK = (30, 21, 15)
    COLOR_SECRET_DIRT = (96, 72, 102)
    COLOR_SECRET_DIRT_EDGE = (68, 46, 76)

    COLOR_GRASS_LIGHT = (40, 68, 44)
    COLOR_GRASS_DARK = (35, 60, 39)
    COLOR_GRID_LINE = (46, 76, 50)

    COLOR_DIRT_BASE = (118, 92, 62)
    COLOR_DIRT_EDGE = (88, 68, 44)
    COLOR_DIRT_PEBBLE = (142, 115, 82)
    COLOR_BRAMBLE_DARK = (48, 28, 36)
    COLOR_BRAMBLE_THORN = (125, 48, 68)

    COLOR_WALL_STONE = (58, 66, 62)
    COLOR_WALL_BORDER = (30, 36, 34)
    COLOR_WALL_MOSS = (62, 102, 56)

    # Trunk & Bush Palette
    COLOR_TRUNK_BARK = (65, 44, 28)
    COLOR_TRUNK_RING = (102, 72, 46)
    COLOR_TRUNK_INNER = (138, 100, 66)
    COLOR_BUSH_DARK = (26, 78, 36)
    COLOR_BUSH_MID = (44, 118, 52)
    COLOR_BUSH_LEAF = (74, 165, 76)
    COLOR_BERRY = (230, 60, 70)

    # Blast Palette
    COLOR_BLAST_CORE = (255, 255, 245)
    COLOR_BLAST_MID = (255, 220, 75)
    COLOR_BLAST_OUTER = (235, 120, 35)

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        # Forest Route Graph & Persistent Per-Glade Runtime State
        self.glades: dict[str, GladeConfig] = get_forest_glades()
        self.glade_states: dict[str, dict] = {}
        self.current_glade_id = "entrance"
        self.current_glade: GladeConfig = self.glades[self.current_glade_id]

        # Active Glade References
        self.grid: list[list[int]] = []
        self.enemies: list[GridEnemy] = []
        self.powerups: list[PowerUp] = []
        self.active_runes: list[LightRune] = []
        self.active_explosions: list[ExplosionFlame] = []
        self.all_enemies_cleared = False

        # Player Grid Coordinates
        self.tile_x = 6
        self.tile_y = 10
        self.target_tile_x = 6
        self.target_tile_y = 10
        self.is_moving = False
        self.move_progress = 0.0
        self.facing = (0, -1)
        self.tiles_per_second = self.DEFAULT_SPEED

        self.pixel_x = 0.0
        self.pixel_y = 0.0

        # Player Combat & Upgrade State (Persists across glades during a run)
        self.player_hp = self.PLAYER_MAX_HP
        self.invulnerable_timer = 0.0
        self.is_dead = False
        self.max_runes = self.DEFAULT_MAX_RUNES
        self.blast_radius = self.DEFAULT_BLAST_RADIUS

        # Smooth Glade Transition Fade State
        self.transition_phase = 0  # 0: none, 1: fading out, 2: fading in
        self.transition_timer = 0.0
        self.pending_exit: GladeExit | None = None

        # Floating HUD Feedback & Third Seal Victory State
        self.feedback_text = ""
        self.feedback_color = COLOR_GOLD
        self.feedback_timer = 0.0
        self.seal_collected = False
        self.route_taken = "Rota Fácil (Trilha Serena → Bosque Antigo)"

        # Visuals, Juice & Pre-rendered GBA Canopy Backdrop
        self.particles = ParticleEmitter()
        self.shake = ScreenShake()
        self.anim_timer = 0.0
        self.canopy_surface = build_canopy_backdrop(self)

        self._reset_run()

    def _reset_run(self):
        """Resets the entire Forest of Echoes run back to the entrance bifurcation glade."""
        self.glade_states.clear()
        self.player_hp = self.PLAYER_MAX_HP
        self.invulnerable_timer = 0.0
        self.is_dead = False

        self.max_runes = self.DEFAULT_MAX_RUNES
        self.blast_radius = self.DEFAULT_BLAST_RADIUS
        self.tiles_per_second = self.DEFAULT_SPEED

        self.transition_phase = 0
        self.transition_timer = 0.0
        self.pending_exit = None
        self.feedback_text = ""
        self.feedback_timer = 0.0
        self.seal_collected = False
        self.route_taken = "Rota Fácil (Trilha Serena → Bosque Antigo)"

        self._load_glade("entrance")
        self.trigger_feedback("ESCOLHA SUA ROTA: FÁCIL (◄) OU DIFÍCIL (►)", COLOR_GOLD, duration=2.2)

    def _get_or_create_glade_state(self, glade_id: str) -> dict:
        """Retrieves persisted state for a glade or initializes it on first visit."""
        if glade_id not in self.glade_states:
            cfg = self.glades[glade_id]
            grid = build_glade_grid(cfg)
            enemies: list[GridEnemy] = []

            for ex, ey in cfg.patrol_spawns:
                enemies.append(PatrolBeetle(ex, ey, self.GRID_OFFSET_X, self.GRID_OFFSET_Y, self.TILE_SIZE))
            for ex, ey in cfg.stalker_spawns:
                enemies.append(EchoStalker(ex, ey, self.GRID_OFFSET_X, self.GRID_OFFSET_Y, self.TILE_SIZE))

            self.glade_states[glade_id] = {
                "grid": grid,
                "enemies": enemies,
                "powerups": [],
                "is_cleared": len(enemies) == 0,
                "secret_opened": False,
            }
        return self.glade_states[glade_id]

    def _load_glade(self, glade_id: str, spawn_pos: tuple[int, int] | None = None):
        """Switches active glade references and positions the player at the matching entrance."""
        self.current_glade_id = glade_id
        self.current_glade = self.glades[glade_id]
        state = self._get_or_create_glade_state(glade_id)

        self.grid = state["grid"]
        self.enemies = state["enemies"]
        self.powerups = state["powerups"]
        self.all_enemies_cleared = state["is_cleared"]

        # Clear transient combat hazards when changing glades
        self.active_runes.clear()
        self.active_explosions.clear()

        sx, sy = spawn_pos if spawn_pos is not None else self.current_glade.default_spawn
        self.tile_x = sx
        self.tile_y = sy
        self.target_tile_x = sx
        self.target_tile_y = sy
        self.is_moving = False
        self.move_progress = 0.0
        self._update_pixel_position()

        # Announce arrival in special glades
        if self.current_glade.is_altar:
            self.trigger_feedback("★ VOCÊ ALCANÇOU O ALTAR DA FLORESTA! ★", COLOR_GOLD, duration=2.4)
        elif not self.all_enemies_cleared and not self.current_glade.is_hub:
            self.trigger_feedback(f"{self.current_glade.title} — {self.current_glade.route_tag}", COLOR_CYAN, duration=1.6)

    def enter(self, previous_stage_id: str | None = None):
        """Reset run when entering Stage 3 from the Sanctuary Lobby."""
        self._reset_run()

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
            self._reset_run()
            return

        self.anim_timer += dt
        self.shake.update(dt)
        self.particles.update(dt)

        if self.invulnerable_timer > 0:
            self.invulnerable_timer -= dt

        if self.feedback_timer > 0:
            self.feedback_timer -= dt
            if self.feedback_timer <= 0:
                self.feedback_text = ""

        # Handle glade fade transition if active
        if self.transition_phase != 0:
            self._update_transition(dt)
            return

        # Update power-up bobbing
        for p in self.powerups:
            p.update(dt)

        if self.is_dead or self.seal_collected:
            return

        # 0. Third Cosmic Seal Altar Interaction (when in the Altar glade)
        if self.current_glade.is_altar:
            self._update_altar_seal()
            if self.seal_collected:
                return

        # 1. Light Rune Placement Input (disabled inside the peaceful Altar Sanctuary)
        if not self.current_glade.is_altar:
            check_rune_placement(self)

        # 2. Update Grid Movement, Power-Up Collection & Exit Checks
        self._update_movement(dt)

        # 3. Update Active Runes & Detonations
        update_runes(self, dt)

        # 4. Update Explosions & Hazard Check
        update_explosions(self, dt)

        # 5. Update Grid Enemies & Player Contact Check
        self._update_enemies(dt)

    def _is_near_altar(self) -> bool:
        """Returns True if the player is directly adjacent to the Forest Altar centerpiece."""
        return (abs(self.tile_x - self.ALTAR_TILE_X) + abs(self.tile_y - self.ALTAR_TILE_Y)) <= self.ALTAR_INTERACT_MANHATTAN

    def _update_altar_seal(self):
        """Emits ambient seal sparkles and collects the Third Cosmic Seal when interacted with."""
        seal_px = self.GRID_OFFSET_X + self.ALTAR_TILE_X * self.TILE_SIZE + self.TILE_SIZE // 2
        seal_py = self.GRID_OFFSET_Y + self.ALTAR_TILE_Y * self.TILE_SIZE + self.TILE_SIZE // 2 - 10

        if random.random() < 0.16:
            spark_col = COLOR_GOLD if random.random() < 0.5 else COLOR_GREEN
            self.particles.burst(seal_px, seal_py, count=1, color=spark_col, speed=22.0, size=2.0)

        if self._is_near_altar():
            interact_pressed = (
                pygame.K_SPACE in self.input_manager.just_pressed_keys
                or pygame.K_z in self.input_manager.just_pressed_keys
                or pygame.K_x in self.input_manager.just_pressed_keys
                or pygame.K_e in self.input_manager.just_pressed_keys
                or pygame.K_RETURN in self.input_manager.just_pressed_keys
                or self.input_manager.just_pressed("ATTACK")
                or self.input_manager.just_pressed("INTERACT")
                or self.input_manager.just_pressed("PARRY")
            )
            if interact_pressed:
                self._collect_third_seal(seal_px, seal_py)

    def _collect_third_seal(self, seal_px: float, seal_py: float):
        """Awards the Third Cosmic Seal, updates global GameState, and triggers victory celebration."""
        self.seal_collected = True
        self.game_state.collect_seal("stage_03")

        self.shake.trigger(duration=0.38, magnitude=5.5)
        self.particles.burst(seal_px, seal_py, count=36, color=COLOR_GOLD, speed=165.0, size=4.0)
        self.particles.burst(seal_px, seal_py, count=24, color=COLOR_GREEN, speed=130.0, size=3.5)
        self.particles.burst(seal_px, seal_py, count=16, color=COLOR_CYAN, speed=110.0, size=3.0)

    def _update_transition(self, dt: float):
        """Smoothly fades out, swaps the glade (or warps to Lobby secret) at midpoint, and fades in."""
        self.transition_timer += dt
        if self.transition_phase == 1:
            if self.transition_timer >= self.TRANSITION_HALF_DURATION:
                if self.pending_exit is not None:
                    ex = self.pending_exit
                    self.pending_exit = None
                    if ex.is_lobby_warp:
                        # Warp player to the Sanctuary Lobby right next to the now open Secret 2 portal
                        self.game_state.flags["stage_03_secret_warp"] = True
                        self.game_state.flags["secret_02_unlocked"] = True
                        self.transition_phase = 0
                        self.transition_timer = 0.0
                        if self.scene_manager is not None:
                            self.scene_manager.switch_to("lobby")
                        return

                    # Record which route brought the player to the Final Altar
                    if ex.target_glade_id == "altar":
                        if self.current_glade_id == "hard_1":
                            self.route_taken = "Rota Difícil (Covil dos Ecos)"
                        else:
                            self.route_taken = "Rota Fácil (Trilha Serena → Bosque Antigo)"

                    self._load_glade(ex.target_glade_id, (ex.target_spawn_x, ex.target_spawn_y))
                self.transition_phase = 2
                self.transition_timer = 0.0
        elif self.transition_phase == 2:
            if self.transition_timer >= self.TRANSITION_HALF_DURATION:
                self.transition_phase = 0
                self.transition_timer = 0.0

    def trigger_feedback(self, text: str, color: tuple[int, int, int] = COLOR_GOLD, duration: float = 1.2):
        """Displays temporary floating notification above the glade."""
        self.feedback_text = text
        self.feedback_color = color
        self.feedback_timer = duration

    def _find_exit_at(self, tx: int, ty: int) -> GladeExit | None:
        """Returns the GladeExit located at perimeter tile (tx, ty), if any."""
        for ex in self.current_glade.exits:
            if ex.tile_x == tx and ex.tile_y == ty:
                return ex
        return None

    def _is_exit_unlocked(self, ex: GladeExit) -> bool:
        """Returns True if the narrow forest path exit is open to walk through."""
        if ex.is_secret:
            # Secret passages only open once their strange tree has been shattered by a Light Rune
            return self.grid[ex.tile_y][ex.tile_x] == self.TILE_PATH
        return (not ex.requires_clear) or self.all_enemies_cleared

    def _update_movement(self, dt: float):
        """Handles tile-to-tile discrete motion, power-up pickups, and glade exit transitions."""
        if self.is_moving:
            self.move_progress += self.tiles_per_second * dt
            if self.move_progress >= 1.0:
                old_x, old_y = self.tile_x, self.tile_y
                self.tile_x = self.target_tile_x
                self.tile_y = self.target_tile_y
                self.is_moving = False
                self.move_progress = 0.0
                self._update_pixel_position()

                # Make any vacated rune solid
                for rune in self.active_runes:
                    if rune.tile_x == old_x and rune.tile_y == old_y and not rune.is_solid_for_player:
                        rune.is_solid_for_player = True

                self.particles.burst(self.pixel_x, self.pixel_y + 6, count=2, color=COLOR_MID_GRAY, speed=15.0)

                # Check power-up pickup
                self._check_powerup_pickup()

                # Check if player stepped onto an unlocked narrow forest path exit
                exit_obj = self._find_exit_at(self.tile_x, self.tile_y)
                if exit_obj is not None and self._is_exit_unlocked(exit_obj):
                    self.pending_exit = exit_obj
                    self.transition_phase = 1
                    self.transition_timer = 0.0
                    return

                # Seamless chaining if directional key stays held
                self._check_and_start_step()
            else:
                start_x = self.GRID_OFFSET_X + self.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2
                start_y = self.GRID_OFFSET_Y + self.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2
                dest_x = self.GRID_OFFSET_X + self.target_tile_x * self.TILE_SIZE + self.TILE_SIZE // 2
                dest_y = self.GRID_OFFSET_Y + self.target_tile_y * self.TILE_SIZE + self.TILE_SIZE // 2

                self.pixel_x = start_x + (dest_x - start_x) * self.move_progress
                self.pixel_y = start_y + (dest_y - start_y) * self.move_progress
        else:
            self._check_and_start_step()

    def _check_and_start_step(self):
        """Evaluates directional input to initiate the next tile step."""
        dx, dy = self.input_manager.get_axis()
        if dx == 0 and dy == 0:
            return

        step_dx, step_dy = 0, 0
        if dx != 0:
            step_dx = 1 if dx > 0 else -1
        elif dy != 0:
            step_dy = 1 if dy > 0 else -1

        self.facing = (step_dx, step_dy)

        next_tile_x = self.tile_x + step_dx
        next_tile_y = self.tile_y + step_dy

        # Check if bumping into a locked exit bramble gate (secret trees remain silent until blasted)
        locked_exit = self._find_exit_at(next_tile_x, next_tile_y)
        if locked_exit is not None and not self._is_exit_unlocked(locked_exit):
            if not locked_exit.is_secret and self.feedback_timer <= 0:
                self.trigger_feedback("DERROTE OS INIMIGOS PARA ABRIR A TRILHA!", COLOR_RED, duration=1.2)
            return

        if self._is_walkable(next_tile_x, next_tile_y):
            self.target_tile_x = next_tile_x
            self.target_tile_y = next_tile_y
            self.is_moving = True
            self.move_progress = 0.0

    def _is_walkable(self, tx: int, ty: int) -> bool:
        """Returns True if the player can step onto tile (tx, ty)."""
        if tx < 0 or tx >= self.GRID_COLS or ty < 0 or ty >= self.GRID_ROWS:
            return False

        # Check perimeter exit doorway
        exit_obj = self._find_exit_at(tx, ty)
        if exit_obj is not None:
            return self._is_exit_unlocked(exit_obj)

        tile_type = self.grid[ty][tx]
        if tile_type not in (self.TILE_FLOOR, self.TILE_PATH):
            return False

        for rune in self.active_runes:
            if rune.tile_x == tx and rune.tile_y == ty and rune.is_solid_for_player:
                return False

        return True

    def _check_powerup_pickup(self):
        """Consumes a power-up if the player steps onto its tile."""
        collected: list[PowerUp] = []
        for p in self.powerups:
            if p.tile_x == self.tile_x and p.tile_y == self.tile_y:
                collected.append(p)
                self._apply_powerup(p.powerup_type)

        for p in collected:
            self.powerups.remove(p)

    def _apply_powerup(self, ptype: str):
        """Applies upgrade benefits to the player and triggers feedback."""
        center_px = self.GRID_OFFSET_X + self.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2
        center_py = self.GRID_OFFSET_Y + self.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2

        if ptype == PowerUp.TYPE_FIRE:
            self.blast_radius = min(self.MAX_BLAST_RADIUS, self.blast_radius + 1)
            self.trigger_feedback("★ RAIO DE EXPLOSÃO (+1) ★", COLOR_GOLD)
            self.particles.burst(center_px, center_py, count=16, color=COLOR_GOLD, speed=70.0)

        elif ptype == PowerUp.TYPE_BOMB:
            self.max_runes = min(self.MAX_SIMULTANEOUS_RUNES, self.max_runes + 1)
            self.trigger_feedback("★ RUNA EXTRA (+1) ★", COLOR_CYAN)
            self.particles.burst(center_px, center_py, count=16, color=COLOR_CYAN, speed=70.0)

        elif ptype == PowerUp.TYPE_SPEED:
            self.tiles_per_second = min(self.MAX_SPEED, self.tiles_per_second + 0.8)
            self.trigger_feedback("★ BOTAS DE VENTO (+VELOCIDADE) ★", COLOR_GREEN)
            self.particles.burst(center_px, center_py, count=16, color=COLOR_GREEN, speed=80.0)

        elif ptype == PowerUp.TYPE_HEART:
            self.player_hp = min(self.PLAYER_MAX_HP, self.player_hp + 1)
            self.trigger_feedback("★ CORAÇÃO RESTAURADO! ★", COLOR_PINK)
            self.particles.burst(center_px, center_py, count=16, color=COLOR_RED, speed=75.0)

    def _is_enemy_walkable(self, tx: int, ty: int) -> bool:
        """Returns True if an enemy can step onto interior tile (tx, ty)."""
        if not (1 <= tx < self.GRID_COLS - 1 and 1 <= ty < self.GRID_ROWS - 1):
            return False

        if self.grid[ty][tx] not in (self.TILE_FLOOR, self.TILE_PATH):
            return False

        for rune in self.active_runes:
            if rune.tile_x == tx and rune.tile_y == ty:
                return False

        return True

    def _update_enemies(self, dt: float):
        """Updates all alive grid enemies and checks contact damage against the player."""
        player_tile = (self.tile_x, self.tile_y)
        for enemy in self.enemies:
            if enemy.is_dead:
                continue

            enemy.update(dt, player_tile, self._is_enemy_walkable)

            dist = math.hypot(enemy.pixel_x - self.pixel_x, enemy.pixel_y - self.pixel_y)
            if dist < self.ENEMY_CONTACT_RADIUS and self.invulnerable_timer <= 0:
                self._damage_player()

    def _kill_enemy(self, enemy: GridEnemy):
        """Eliminates an enemy caught in a rune blast and unlocks glade exits when cleared."""
        enemy.is_dead = True
        self.shake.trigger(duration=0.14, magnitude=3.0)

        burst_col = COLOR_PURPLE if isinstance(enemy, EchoStalker) else COLOR_GREEN
        self.particles.burst(enemy.pixel_x, enemy.pixel_y, count=18, color=burst_col, speed=110.0, size=3.5)
        self.particles.burst(enemy.pixel_x, enemy.pixel_y, count=8, color=COLOR_GOLD, speed=80.0, size=2.5)

        alive_count = sum(1 for e in self.enemies if not e.is_dead)
        if alive_count == 0 and not self.all_enemies_cleared:
            self.all_enemies_cleared = True
            self.glade_states[self.current_glade_id]["is_cleared"] = True
            self.trigger_feedback("★ CLAREIRA LIMPA! TRILHA DESBLOQUEADA! ★", COLOR_GOLD, duration=2.2)

            # Burst bramble leaves on newly unlocked exits
            for ex in self.current_glade.exits:
                if ex.requires_clear:
                    ex_px = self.GRID_OFFSET_X + ex.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2
                    ex_py = self.GRID_OFFSET_Y + ex.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2
                    self.particles.burst(ex_px, ex_py, count=20, color=COLOR_GREEN, speed=95.0, size=3.0)
                    self.particles.burst(ex_px, ex_py, count=10, color=COLOR_GOLD, speed=75.0, size=2.5)

    def _damage_player(self):
        """Handles player damage upon being hit by an explosion or enemy contact."""
        self.player_hp = max(0, self.player_hp - 1)
        self.invulnerable_timer = self.PLAYER_INVULN_TIME
        self.shake.trigger(duration=0.28, magnitude=6.0)
        self.particles.burst(self.pixel_x, self.pixel_y, count=20, color=COLOR_RED, speed=140.0, size=3.5)

        if self.player_hp <= 0:
            self.is_dead = True

    def _update_pixel_position(self):
        """Snaps pixel coordinates to the center of the current tile."""
        self.pixel_x = float(self.GRID_OFFSET_X + self.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2)
        self.pixel_y = float(self.GRID_OFFSET_Y + self.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2)

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()
        draw_stage_03_world(self, surface, off_x, off_y)
        draw_stage_03_overlays(self, surface)
