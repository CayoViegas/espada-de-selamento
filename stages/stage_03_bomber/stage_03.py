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
from core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_BLACK,
    COLOR_LIGHT_GRAY,
    COLOR_GREEN,
    COLOR_BLUE,
    COLOR_PINK,
    COLOR_ORANGE,
    COLOR_PURPLE,
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ParticleEmitter, ScreenShake
from stages.stage_03_bomber.enemies import GridEnemy, PatrolBeetle, EchoStalker
from stages.stage_03_bomber.glade_maps import (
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


class LightRune:
    """An active Light Rune planted on a grid tile, pulsing until detonation."""
    FUSE_DURATION = 2.4
    IMMINENT_THRESHOLD = 0.75

    def __init__(self, tile_x: int, tile_y: int, blast_radius: int = 1):
        self.tile_x = tile_x
        self.tile_y = tile_y
        self.blast_radius = blast_radius
        self.fuse_timer = self.FUSE_DURATION
        self.is_detonated = False
        # Starts non-solid while player occupies the spawn tile; becomes solid once player exits
        self.is_solid_for_player = False

    @property
    def is_imminent(self) -> bool:
        return self.fuse_timer <= self.IMMINENT_THRESHOLD

    def update(self, dt: float) -> bool:
        """Decrements fuse timer. Returns True when ready to explode."""
        self.fuse_timer -= dt
        if self.fuse_timer <= 0:
            self.is_detonated = True
            return True
        return False


class ExplosionFlame:
    """An active cross-shaped radiant blast expanding across grid tiles."""
    DURATION = 0.42

    def __init__(self, origin_x: int, origin_y: int, affected_tiles: list[tuple[int, int]]):
        self.origin_x = origin_x
        self.origin_y = origin_y
        self.affected_tiles = affected_tiles
        self.timer = self.DURATION

    @property
    def is_expired(self) -> bool:
        return self.timer <= 0

    def update(self, dt: float):
        self.timer -= dt


class PowerUp:
    """Collectible item revealed beneath destroyed forest blocks."""
    TYPE_FIRE = "fire"
    TYPE_BOMB = "bomb"
    TYPE_SPEED = "speed"
    TYPE_HEART = "heart"
    INCINERATE_GRACE_TIME = 0.8

    def __init__(self, tile_x: int, tile_y: int, powerup_type: str):
        self.tile_x = tile_x
        self.tile_y = tile_y
        self.powerup_type = powerup_type
        self.anim_time = 0.0
        self.phase_offset = random.uniform(0.0, 5.0)

    def update(self, dt: float):
        self.anim_time += dt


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

    # Distinct Mystical Tree Palette (Secret Passage Hint)
    COLOR_SECRET_SHADOW = (38, 18, 48)
    COLOR_SECRET_DARK = (74, 34, 86)
    COLOR_SECRET_MID = (122, 56, 134)
    COLOR_SECRET_LIGHT = (195, 125, 185)
    COLOR_SECRET_TRUNK = (78, 52, 72)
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
        self.canopy_surface = self._build_canopy_backdrop()

        self._reset_run()

    def _build_canopy_backdrop(self) -> pygame.Surface:
        """Pre-renders a lush GBA-style layered forest tree canopy backdrop for fast blitting."""
        surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        surf.fill(self.COLOR_FOREST_BG)

        # Tile overlapping forest tree crowns across the entire screen
        step = 24
        for row in range(-1, INTERNAL_HEIGHT // step + 2):
            for col in range(-1, INTERNAL_WIDTH // step + 2):
                # Slight staggered offset per row for organic GBA woodland density
                ox = (row % 2) * 12
                cx = col * step + ox
                cy = row * step

                # Tree crown shadow -> dark canopy -> mid leaf -> sunlit highlight
                pygame.draw.circle(surf, self.COLOR_CANOPY_SHADOW, (cx, cy + 4), 16)
                pygame.draw.circle(surf, self.COLOR_CANOPY_DARK, (cx, cy), 14)
                pygame.draw.circle(surf, self.COLOR_CANOPY_MID, (cx - 2, cy - 3), 10)
                pygame.draw.circle(surf, self.COLOR_CANOPY_LIGHT, (cx - 4, cy - 6), 5)

        return surf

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
            self._check_rune_placement()

        # 2. Update Grid Movement, Power-Up Collection & Exit Checks
        self._update_movement(dt)

        # 3. Update Active Runes & Detonations
        self._update_runes(dt)

        # 4. Update Explosions & Hazard Check
        self._update_explosions(dt)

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
        self.game_state.seals_collected = max(self.game_state.seals_collected, 3)
        self.game_state.flags["stage_03_cleared"] = True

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
                        # Warp player to the Sanctuary Lobby right next to Secret Stage 3 portal
                        self.game_state.flags["stage_03_secret_warp"] = True
                        self.game_state.flags["secret_03_discovered"] = True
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

    def _check_rune_placement(self):
        """Places a Light Rune on the current tile if capacity permits."""
        action_pressed = (
            pygame.K_SPACE in self.input_manager.just_pressed_keys
            or pygame.K_z in self.input_manager.just_pressed_keys
            or pygame.K_x in self.input_manager.just_pressed_keys
            or self.input_manager.just_pressed("ATTACK")
            or self.input_manager.just_pressed("INTERACT")
            or self.input_manager.just_pressed("PARRY")
        )

        if action_pressed and len(self.active_runes) < self.max_runes:
            current_tx = self.tile_x
            current_ty = self.tile_y

            # Do not place runes directly inside perimeter exit doorways
            if self._find_exit_at(current_tx, current_ty) is not None:
                return

            has_rune = any(r.tile_x == current_tx and r.tile_y == current_ty for r in self.active_runes)
            if not has_rune:
                new_rune = LightRune(current_tx, current_ty, self.blast_radius)
                self.active_runes.append(new_rune)

                center_px = self.GRID_OFFSET_X + current_tx * self.TILE_SIZE + self.TILE_SIZE // 2
                center_py = self.GRID_OFFSET_Y + current_ty * self.TILE_SIZE + self.TILE_SIZE // 2
                self.particles.burst(center_px, center_py, count=8, color=COLOR_GOLD, speed=45.0)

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

    def _update_runes(self, dt: float):
        """Advances fuse timers and detonates completed runes with chain reactions."""
        detonating_runes: list[LightRune] = []

        for rune in self.active_runes:
            if rune.is_imminent and random.random() < 0.25:
                r_px = self.GRID_OFFSET_X + rune.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2
                r_py = self.GRID_OFFSET_Y + rune.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2
                self.particles.burst(r_px, r_py, count=1, color=COLOR_GOLD, speed=25.0)

            if rune.update(dt):
                detonating_runes.append(rune)

        for rune in detonating_runes:
            if rune in self.active_runes:
                self._detonate_rune(rune)

    def _detonate_rune(self, rune: LightRune):
        """Detonates a rune, generating cross flames, destroying blocks, and dropping power-ups."""
        if rune in self.active_runes:
            self.active_runes.remove(rune)

        # Snapshot power-ups already on the floor prior to this detonation
        existing_powerups = list(self.powerups)

        affected_tiles: list[tuple[int, int]] = [(rune.tile_x, rune.tile_y)]
        cardinal_dirs = [(0, -1), (0, 1), (-1, 0), (1, 0)]

        for dx, dy in cardinal_dirs:
            for step in range(1, rune.blast_radius + 1):
                tx = rune.tile_x + dx * step
                ty = rune.tile_y + dy * step

                if not (0 <= tx < self.GRID_COLS and 0 <= ty < self.GRID_ROWS):
                    break

                tile_type = self.grid[ty][tx]

                # Destructible mystical secret tree on the perimeter!
                if tile_type == self.TILE_SECRET_TREE:
                    affected_tiles.append((tx, ty))
                    self._open_secret_tree(tx, ty)
                    break

                # Keep flames inside the inner clearing (do not blast outside normal perimeter walls/exits)
                if not (1 <= tx < self.GRID_COLS - 1 and 1 <= ty < self.GRID_ROWS - 1):
                    break

                if tile_type in (self.TILE_WALL_PERIMETER, self.TILE_WALL_PILLAR, self.TILE_ALTAR):
                    break

                if tile_type in (self.TILE_BLOCK_TRUNK, self.TILE_BLOCK_BUSH):
                    affected_tiles.append((tx, ty))
                    self._destroy_block(tx, ty, tile_type)
                    break

                affected_tiles.append((tx, ty))

        flame = ExplosionFlame(rune.tile_x, rune.tile_y, affected_tiles)
        self.active_explosions.append(flame)

        # Incinerate only pre-existing exposed power-ups past their grace period
        incinerated_powerups = [
            p for p in existing_powerups
            if (p.tile_x, p.tile_y) in affected_tiles and p.anim_time > PowerUp.INCINERATE_GRACE_TIME
        ]
        for p in incinerated_powerups:
            if p in self.powerups:
                self.powerups.remove(p)
                p_px = self.GRID_OFFSET_X + p.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2
                p_py = self.GRID_OFFSET_Y + p.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2
                self.particles.burst(p_px, p_py, count=10, color=COLOR_MID_GRAY, speed=60.0)

        self.shake.trigger(duration=0.18, magnitude=4.0)
        center_px = self.GRID_OFFSET_X + rune.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2
        center_py = self.GRID_OFFSET_Y + rune.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2
        self.particles.burst(center_px, center_py, count=22, color=COLOR_GOLD, speed=150.0, size=3.5)
        self.particles.burst(center_px, center_py, count=10, color=COLOR_WHITE, speed=110.0)

        # Chain reaction check
        runes_in_blast = [r for r in self.active_runes if (r.tile_x, r.tile_y) in affected_tiles]
        for chained_rune in runes_in_blast:
            self._detonate_rune(chained_rune)

    def _open_secret_tree(self, tx: int, ty: int):
        """Shatters a mystical strange tree on the perimeter, revealing a hidden forest path."""
        self.grid[ty][tx] = self.TILE_PATH
        self.glade_states[self.current_glade_id]["secret_opened"] = True

        bx = self.GRID_OFFSET_X + tx * self.TILE_SIZE + self.TILE_SIZE // 2
        by = self.GRID_OFFSET_Y + ty * self.TILE_SIZE + self.TILE_SIZE // 2

        self.shake.trigger(duration=0.26, magnitude=5.0)
        self.particles.burst(bx, by, count=24, color=self.COLOR_SECRET_LIGHT, speed=110.0, size=3.5)
        self.particles.burst(bx, by, count=14, color=COLOR_GOLD, speed=85.0, size=3.0)
        self.trigger_feedback("★ CAMINHO SECRETO REVELADO! ★", COLOR_PURPLE, duration=2.4)

    def _destroy_block(self, tx: int, ty: int, block_type: int):
        """Converts block to floor, bursts debris particles, and rolls for power-up drops."""
        self.grid[ty][tx] = self.TILE_FLOOR

        bx = self.GRID_OFFSET_X + tx * self.TILE_SIZE + self.TILE_SIZE // 2
        by = self.GRID_OFFSET_Y + ty * self.TILE_SIZE + self.TILE_SIZE // 2

        if block_type == self.TILE_BLOCK_TRUNK:
            self.particles.burst(bx, by, count=14, color=self.COLOR_TRUNK_INNER, speed=85.0, size=3.0)
            self.particles.burst(bx, by, count=8, color=self.COLOR_TRUNK_BARK, speed=65.0, size=2.5)
        else:
            self.particles.burst(bx, by, count=16, color=self.COLOR_BUSH_LEAF, speed=90.0, size=3.0)
            self.particles.burst(bx, by, count=6, color=self.COLOR_BERRY, speed=60.0, size=2.0)

        # Roll for power-up drop using current glade's configured drop rate
        if random.random() < self.current_glade.powerup_drop_chance:
            ptype_pool = [
                PowerUp.TYPE_FIRE,
                PowerUp.TYPE_BOMB,
                PowerUp.TYPE_SPEED,
                PowerUp.TYPE_HEART,
            ]
            weights = [0.40, 0.35, 0.15, 0.10]
            chosen_type = random.choices(ptype_pool, weights=weights)[0]
            self.powerups.append(PowerUp(tx, ty, chosen_type))
            self.particles.burst(bx, by, count=12, color=COLOR_GOLD, speed=60.0)

    def _update_explosions(self, dt: float):
        """Updates explosion flame timers and checks hazards against player and enemies."""
        remaining_flames: list[ExplosionFlame] = []

        for flame in self.active_explosions:
            flame.update(dt)
            if not flame.is_expired:
                remaining_flames.append(flame)

                # 1. Check player hazard
                player_occupied_tiles = [(self.tile_x, self.tile_y)]
                if self.is_moving:
                    player_occupied_tiles.append((self.target_tile_x, self.target_tile_y))

                is_player_hit = any(tile in flame.affected_tiles for tile in player_occupied_tiles)
                if is_player_hit and self.invulnerable_timer <= 0:
                    self._damage_player()

                # 2. Check enemy elimination
                for enemy in self.enemies:
                    if not enemy.is_dead:
                        if any(tile in flame.affected_tiles for tile in enemy.get_occupied_tiles()):
                            self._kill_enemy(enemy)

        self.active_explosions = remaining_flames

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

        # 1. GBA-Style Layered Forest Tree Canopy Backdrop
        surface.blit(self.canopy_surface, (off_x, off_y))

        # 2. Narrow Dirt Trails extending outward from active glade exits into the trees
        self._draw_outer_trails(surface, off_x, off_y)

        # 3. Glade Grid, Tree Perimeter, Pillars, Blocks, Exits & Altar
        self._draw_grid(surface, off_x, off_y)

        # 4. In-world Fork Signposts (Entrance Hub) & Exit Labels
        self._draw_exit_indicators(surface, off_x, off_y)

        # 5. Collectible Power-Ups on Floor
        self._draw_powerups(surface, off_x, off_y)

        # 6. Active Light Runes on Floor
        self._draw_runes(surface, off_x, off_y)

        # 7. Cross Explosion Flames (+)
        self._draw_explosions(surface, off_x, off_y)

        # 8. Particles
        self.particles.draw(surface, off_x, off_y)

        # 9. Grid Enemies
        for enemy in self.enemies:
            if not enemy.is_dead:
                enemy.draw(surface, off_x, off_y)

        # 10. Hero Player
        if not self.is_dead:
            self._draw_player(surface, off_x, off_y)

        # 10.5. Floating Third Cosmic Seal (Altar Sanctuary Glade)
        if self.current_glade.is_altar and not self.seal_collected:
            self._draw_cosmic_seal(surface, off_x, off_y)

        # 11. HUD, Route Mini-Map & Telemetry
        self._draw_hud(surface)

        # 12. Victory & Game Over Overlays
        if self.seal_collected:
            self._draw_victory_screen(surface)
        elif self.is_dead:
            self._draw_game_over(surface)

        # 13. Smooth Forest Fade Transition Overlay
        if self.transition_phase != 0:
            self._draw_transition_overlay(surface)

    def _draw_secret_tree(self, surface: pygame.Surface, cx: int, cy: int, shimmer: bool = False):
        """Draws a distinct mystical violet-tinted tree hinting at a destructible secret path."""
        pygame.draw.circle(surface, self.COLOR_SECRET_SHADOW, (cx, cy + 3), 12)
        pygame.draw.rect(surface, self.COLOR_SECRET_TRUNK, (cx - 4, cy + 4, 8, 8))
        pygame.draw.circle(surface, self.COLOR_SECRET_DARK, (cx, cy - 1), 11)
        pygame.draw.circle(surface, self.COLOR_SECRET_MID, (cx - 1, cy - 3), 8)
        pygame.draw.circle(surface, self.COLOR_SECRET_LIGHT, (cx - 3, cy - 5), 4)
        if shimmer and int(self.anim_timer * 4.0) % 2 == 0:
            pygame.draw.circle(surface, COLOR_GOLD, (cx + 3, cy + 2), 1)

    def _draw_outer_trails(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Carves narrow forest trails (and subtle strange-tree secret paths) into the outer canopy."""
        for ex in self.current_glade.exits:
            ex_x = self.GRID_OFFSET_X + ex.tile_x * self.TILE_SIZE + off_x
            ex_y = self.GRID_OFFSET_Y + ex.tile_y * self.TILE_SIZE + off_y

            if ex.is_secret:
                is_open = self._is_exit_unlocked(ex)
                if ex.direction == "east":
                    if is_open:
                        # Mystical twilight dirt trail extending East flanked by strange trees
                        trail = pygame.Rect(ex_x, ex_y, INTERNAL_WIDTH - ex_x, self.TILE_SIZE)
                        pygame.draw.rect(surface, self.COLOR_SECRET_DIRT, trail)
                        pygame.draw.rect(surface, self.COLOR_SECRET_DIRT_EDGE, trail, width=2)
                        for tx_px in range(ex_x + self.TILE_SIZE, INTERNAL_WIDTH + self.TILE_SIZE, self.TILE_SIZE):
                            self._draw_secret_tree(surface, tx_px + self.TILE_SIZE // 2, ex_y - self.TILE_SIZE // 2)
                            self._draw_secret_tree(surface, tx_px + self.TILE_SIZE // 2, ex_y + self.TILE_SIZE + self.TILE_SIZE // 2)
                    else:
                        # Subtle narrow line of different violet-tinted trees hinting at the hidden path
                        for tx_px in range(ex_x + self.TILE_SIZE, INTERNAL_WIDTH + self.TILE_SIZE, self.TILE_SIZE):
                            self._draw_secret_tree(surface, tx_px + self.TILE_SIZE // 2, ex_y + self.TILE_SIZE // 2, shimmer=True)
                continue

            if ex.direction == "west":
                trail = pygame.Rect(0, ex_y, ex_x + self.TILE_SIZE, self.TILE_SIZE)
            elif ex.direction == "east":
                trail = pygame.Rect(ex_x, ex_y, INTERNAL_WIDTH - ex_x, self.TILE_SIZE)
            elif ex.direction == "north":
                trail = pygame.Rect(ex_x, 0, self.TILE_SIZE, ex_y + self.TILE_SIZE)
            else:  # south
                trail = pygame.Rect(ex_x, ex_y, self.TILE_SIZE, INTERNAL_HEIGHT - ex_y)

            pygame.draw.rect(surface, self.COLOR_DIRT_BASE, trail)
            pygame.draw.rect(surface, self.COLOR_DIRT_EDGE, trail, width=2)

    def _draw_grid(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders glade grass, dirt paths, forest tree borders, pillars, trunks, bushes, and altar."""
        for r in range(self.GRID_ROWS):
            for c in range(self.GRID_COLS):
                rect = pygame.Rect(
                    self.GRID_OFFSET_X + c * self.TILE_SIZE + off_x,
                    self.GRID_OFFSET_Y + r * self.TILE_SIZE + off_y,
                    self.TILE_SIZE,
                    self.TILE_SIZE,
                )
                tile_type = self.grid[r][c]

                # 1. Base Ground Layer
                if tile_type == self.TILE_PATH:
                    pygame.draw.rect(surface, self.COLOR_DIRT_BASE, rect)
                    pygame.draw.rect(surface, self.COLOR_DIRT_EDGE, rect, width=1)
                    # Subtle trail pebbles
                    pygame.draw.circle(surface, self.COLOR_DIRT_PEBBLE, (rect.left + 6, rect.top + 8), 2)
                    pygame.draw.circle(surface, self.COLOR_DIRT_PEBBLE, (rect.right - 7, rect.bottom - 7), 1)
                else:
                    is_alt = (r + c) % 2 == 0
                    floor_col = self.COLOR_GRASS_LIGHT if is_alt else self.COLOR_GRASS_DARK
                    pygame.draw.rect(surface, floor_col, rect)
                    pygame.draw.rect(surface, self.COLOR_GRID_LINE, rect, width=1)

                # 2. Obstacle / Prop Layer
                if tile_type == self.TILE_WALL_PERIMETER:
                    # GBA-Style Dense Forest Tree Tile
                    cx, cy = rect.center
                    pygame.draw.rect(surface, self.COLOR_CANOPY_SHADOW, rect)
                    # Trunk base peeking at bottom
                    pygame.draw.rect(surface, self.COLOR_TRUNK_BARK, (cx - 4, cy + 4, 8, 8))
                    # Layered emerald tree canopy
                    pygame.draw.circle(surface, self.COLOR_CANOPY_DARK, (cx, cy - 1), 11)
                    pygame.draw.circle(surface, self.COLOR_CANOPY_MID, (cx - 1, cy - 3), 8)
                    pygame.draw.circle(surface, self.COLOR_CANOPY_LIGHT, (cx - 3, cy - 5), 4)

                elif tile_type == self.TILE_WALL_PILLAR:
                    # Ancient Mossy Stone Pillar
                    pillar_rect = rect.inflate(-2, -2)
                    pygame.draw.rect(surface, self.COLOR_WALL_STONE, pillar_rect, border_radius=3)
                    pygame.draw.rect(surface, self.COLOR_WALL_BORDER, pillar_rect, width=2, border_radius=3)
                    cx, cy = pillar_rect.center
                    pygame.draw.line(surface, self.COLOR_WALL_MOSS, (cx - 5, cy), (cx + 5, cy), 2)
                    pygame.draw.line(surface, self.COLOR_WALL_MOSS, (cx, cy - 5), (cx, cy + 5), 2)

                elif tile_type == self.TILE_BLOCK_TRUNK:
                    # Destructible Tree Trunk
                    trunk_rect = rect.inflate(-2, -2)
                    pygame.draw.rect(surface, self.COLOR_TRUNK_BARK, trunk_rect, border_radius=4)
                    pygame.draw.ellipse(surface, self.COLOR_TRUNK_RING, trunk_rect.inflate(-4, -4))
                    pygame.draw.ellipse(surface, self.COLOR_TRUNK_INNER, trunk_rect.inflate(-8, -8))
                    cx, cy = trunk_rect.center
                    pygame.draw.circle(surface, self.COLOR_TRUNK_BARK, (cx, cy), 2)

                elif tile_type == self.TILE_BLOCK_BUSH:
                    # Destructible Foliage Bush
                    cx, cy = rect.center
                    pygame.draw.circle(surface, self.COLOR_BUSH_DARK, (cx, cy), 9)
                    pygame.draw.circle(surface, self.COLOR_BUSH_MID, (cx - 3, cy - 2), 6)
                    pygame.draw.circle(surface, self.COLOR_BUSH_LEAF, (cx + 3, cy - 1), 6)
                    pygame.draw.circle(surface, self.COLOR_BUSH_MID, (cx, cy + 3), 5)
                    pygame.draw.circle(surface, self.COLOR_BERRY, (cx - 4, cy + 2), 2)
                    pygame.draw.circle(surface, self.COLOR_BERRY, (cx + 4, cy + 1), 2)

                elif tile_type == self.TILE_SECRET_TREE:
                    # Destructible Mystical Strange Tree concealing the secret path
                    cx, cy = rect.center
                    pygame.draw.rect(surface, self.COLOR_SECRET_SHADOW, rect)
                    self._draw_secret_tree(surface, cx, cy, shimmer=True)

                elif tile_type == self.TILE_ALTAR:
                    # Sacred Forest Stone Altar Centerpiece
                    cx, cy = rect.center
                    pulse = int(math.sin(self.anim_timer * 4.0) * 2)
                    pygame.draw.rect(surface, (75, 82, 92), rect.inflate(-2, -2), border_radius=4)
                    pygame.draw.rect(surface, COLOR_GOLD, rect.inflate(-2, -2), width=2, border_radius=4)
                    pygame.draw.circle(surface, COLOR_CYAN, (cx, cy), 6 + pulse, width=2)
                    pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 3)

        # Draw thorny brambles over locked exits or glowing arrows over unlocked exits
        for ex in self.current_glade.exits:
            rect = pygame.Rect(
                self.GRID_OFFSET_X + ex.tile_x * self.TILE_SIZE + off_x,
                self.GRID_OFFSET_Y + ex.tile_y * self.TILE_SIZE + off_y,
                self.TILE_SIZE,
                self.TILE_SIZE,
            )
            cx, cy = rect.center
            if not self._is_exit_unlocked(ex):
                # Secret exits stay disguised as strange trees until blasted open
                if ex.is_secret:
                    continue
                # Locked thorny vine barricade
                pygame.draw.line(surface, self.COLOR_BRAMBLE_DARK, rect.topleft, rect.bottomright, 4)
                pygame.draw.line(surface, self.COLOR_BRAMBLE_DARK, rect.topright, rect.bottomleft, 4)
                pygame.draw.line(surface, self.COLOR_BRAMBLE_THORN, (rect.left + 3, cy), (rect.right - 3, cy), 3)
                pygame.draw.circle(surface, COLOR_RED, (cx, cy), 4)
            else:
                # Unlocked glowing directional chevron
                pulse = int(math.sin(self.anim_timer * 6.0) * 2)
                if ex.direction == "north":
                    pts = [(cx, cy - 6 - pulse), (cx - 6, cy + 3 - pulse), (cx + 6, cy + 3 - pulse)]
                elif ex.direction == "south":
                    pts = [(cx, cy + 6 + pulse), (cx - 6, cy - 3 + pulse), (cx + 6, cy - 3 + pulse)]
                elif ex.direction == "west":
                    pts = [(cx - 6 - pulse, cy), (cx + 3 - pulse, cy - 6), (cx + 3 - pulse, cy + 6)]
                else:
                    pts = [(cx + 6 + pulse, cy), (cx - 3 + pulse, cy - 6), (cx - 3 + pulse, cy + 6)]
                arrow_col = COLOR_PURPLE if ex.is_secret else COLOR_GOLD
                pygame.draw.polygon(surface, arrow_col, pts)
                if ex.is_secret:
                    pygame.draw.polygon(surface, COLOR_GOLD, pts, width=1)

    def _draw_exit_indicators(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Draws clear route signs inside the entrance fork and above open exits."""
        color_map = {"green": COLOR_GREEN, "red": COLOR_RED, "gold": COLOR_GOLD}

        if self.current_glade.is_hub:
            # Wooden signposts inside the hub clearing for the two routes
            left_x = self.GRID_OFFSET_X + 3 * self.TILE_SIZE + off_x
            right_x = self.GRID_OFFSET_X + 10 * self.TILE_SIZE + off_x
            sign_y = self.GRID_OFFSET_Y + 5 * self.TILE_SIZE + off_y - 4

            TextRenderer.draw_text(surface, "◄ FÁCIL", left_x, sign_y, size=13, color=COLOR_GREEN, align="center")
            TextRenderer.draw_text(surface, "(2 Clareiras)", left_x, sign_y + 13, size=11, color=COLOR_LIGHT_GRAY, align="center")

            TextRenderer.draw_text(surface, "DIFÍCIL ►", right_x, sign_y, size=13, color=COLOR_RED, align="center")
            TextRenderer.draw_text(surface, "(1 Clareira)", right_x, sign_y + 13, size=11, color=COLOR_PINK, align="center")

        # Show destination label near unlocked North exit when cleared
        for ex in self.current_glade.exits:
            if ex.direction == "north" and self._is_exit_unlocked(ex) and ex.label:
                lx = self.GRID_OFFSET_X + ex.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2 + off_x
                ly = self.GRID_OFFSET_Y + self.TILE_SIZE + 2 + off_y
                col = color_map.get(ex.label_color_key, COLOR_GOLD)
                TextRenderer.draw_text(surface, ex.label, lx, ly, size=12, color=col, align="center")

    def _draw_powerups(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders floating collectible power-up badges."""
        for p in self.powerups:
            bob = math.sin((p.anim_time + p.phase_offset) * 4.0) * 2.0
            cx = self.GRID_OFFSET_X + p.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2 + off_x
            cy = int(self.GRID_OFFSET_Y + p.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2 + bob + off_y)

            glow_surf = pygame.Surface((20, 20), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (255, 255, 200, 90), (10, 10), 9)
            surface.blit(glow_surf, (cx - 10, cy - 10))

            if p.powerup_type == PowerUp.TYPE_FIRE:
                pygame.draw.circle(surface, COLOR_ORANGE, (cx, cy), 7)
                pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 5)
                flame_pts = [(cx, cy - 4), (cx + 3, cy), (cx, cy + 4), (cx - 3, cy)]
                pygame.draw.polygon(surface, COLOR_WHITE, flame_pts)

            elif p.powerup_type == PowerUp.TYPE_BOMB:
                pygame.draw.circle(surface, COLOR_PURPLE, (cx, cy), 7)
                pygame.draw.circle(surface, COLOR_CYAN, (cx, cy), 5)
                rune_pts = [(cx, cy - 3), (cx + 3, cy), (cx, cy + 3), (cx - 3, cy)]
                pygame.draw.polygon(surface, COLOR_WHITE, rune_pts)

            elif p.powerup_type == PowerUp.TYPE_SPEED:
                pygame.draw.circle(surface, (40, 100, 60), (cx, cy), 7)
                pygame.draw.circle(surface, COLOR_GREEN, (cx, cy), 5)
                pygame.draw.line(surface, COLOR_WHITE, (cx - 3, cy + 2), (cx + 3, cy - 2), 2)
                pygame.draw.circle(surface, COLOR_WHITE, (cx + 2, cy - 2), 2)

            elif p.powerup_type == PowerUp.TYPE_HEART:
                pygame.draw.circle(surface, (80, 25, 35), (cx, cy), 7)
                pygame.draw.circle(surface, COLOR_RED, (cx - 2, cy - 1), 3)
                pygame.draw.circle(surface, COLOR_RED, (cx + 2, cy - 1), 3)
                pts = [(cx - 5, cy), (cx + 5, cy), (cx, cy + 5)]
                pygame.draw.polygon(surface, COLOR_RED, pts)

    def _draw_runes(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders planted Light Runes with celestial pulsing rhythms."""
        for rune in self.active_runes:
            cx = self.GRID_OFFSET_X + rune.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2 + off_x
            cy = self.GRID_OFFSET_Y + rune.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2 + off_y

            freq = 24.0 if rune.is_imminent else 8.0
            pulse = math.sin(self.anim_timer * freq) * 1.8
            base_radius = 7.0 + pulse

            glow_surf = pygame.Surface((32, 32), pygame.SRCALPHA)
            glow_col = (255, 240, 150, 160 if rune.is_imminent else 90)
            pygame.draw.circle(glow_surf, glow_col, (16, 16), int(base_radius + 4))
            surface.blit(glow_surf, (cx - 16, cy - 16))

            rune_col = COLOR_WHITE if rune.is_imminent and int(self.anim_timer * 30) % 2 == 0 else COLOR_GOLD
            pygame.draw.circle(surface, rune_col, (cx, cy), int(base_radius), width=2)

            d_dist = int(base_radius + 3)
            points = [(cx, cy - d_dist), (cx, cy + d_dist), (cx - d_dist, cy), (cx + d_dist, cy)]
            for px, py in points:
                pygame.draw.circle(surface, rune_col, (px, py), 2)

            pygame.draw.circle(surface, COLOR_CYAN, (cx, cy), 3)

    def _draw_explosions(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders radiant cross explosions expanding along affected tiles."""
        for flame in self.active_explosions:
            progress = 1.0 - (flame.timer / flame.DURATION)
            alpha = int(max(0, (1.0 - progress) * 230))

            for tx, ty in flame.affected_tiles:
                rect = pygame.Rect(
                    self.GRID_OFFSET_X + tx * self.TILE_SIZE + off_x,
                    self.GRID_OFFSET_Y + ty * self.TILE_SIZE + off_y,
                    self.TILE_SIZE,
                    self.TILE_SIZE,
                )

                glow_surf = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE), pygame.SRCALPHA)
                glow_surf.fill((*self.COLOR_BLAST_OUTER, alpha // 2))
                surface.blit(glow_surf, rect.topleft)

                inset = 3
                mid_rect = rect.inflate(-inset * 2, -inset * 2)
                mid_surf = pygame.Surface((mid_rect.width, mid_rect.height), pygame.SRCALPHA)
                mid_surf.fill((*self.COLOR_BLAST_MID, alpha))
                surface.blit(mid_surf, mid_rect.topleft)

                cx, cy = rect.center
                is_center = (tx == flame.origin_x and ty == flame.origin_y)
                if is_center:
                    core_pts = [(cx, cy - 8), (cx + 8, cy), (cx, cy + 8), (cx - 8, cy)]
                    pygame.draw.polygon(surface, self.COLOR_BLAST_CORE, core_pts)
                else:
                    if tx == flame.origin_x:
                        pygame.draw.line(surface, self.COLOR_BLAST_CORE, (cx, rect.top + 2), (cx, rect.bottom - 2), 3)
                    else:
                        pygame.draw.line(surface, self.COLOR_BLAST_CORE, (rect.left + 2, cy), (rect.right - 2, cy), 3)

    def _draw_player(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the hero sprite aligned to the grid with directional eyes and walk bobbing."""
        if self.invulnerable_timer > 0 and int(pygame.time.get_ticks() / 70) % 2 == 0:
            return

        bob = math.sin(self.move_progress * math.pi) * 2.5 if self.is_moving else 0.0
        draw_x = int(self.pixel_x + off_x)
        draw_y = int(self.pixel_y - bob + off_y)

        shadow_rect = pygame.Rect(draw_x - 7, int(self.pixel_y + 4 + off_y), 14, 5)
        shadow_surf = pygame.Surface((14, 5), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 100), (0, 0, 14, 5))
        surface.blit(shadow_surf, shadow_rect.topleft)

        half_size = self.PLAYER_SIZE // 2
        body_rect = pygame.Rect(draw_x - half_size, draw_y - half_size, self.PLAYER_SIZE, self.PLAYER_SIZE)
        pygame.draw.rect(surface, COLOR_BLUE, body_rect, border_radius=3)
        pygame.draw.rect(surface, COLOR_WHITE, body_rect, width=1, border_radius=3)

        head_radius = 5
        head_center = (draw_x, draw_y - 3)
        pygame.draw.circle(surface, (235, 205, 175), head_center, head_radius)

        fx, fy = self.facing
        eye_x = head_center[0] + fx * 2
        eye_y = head_center[1] + fy * 2
        pygame.draw.circle(surface, COLOR_BLACK, (eye_x, eye_y), 1)

    def _draw_route_minimap(self, surface: pygame.Surface):
        """Draws a compact forest branching route diagram on the left panel."""
        panel_rect = pygame.Rect(14, 68, 136, 136)
        TextRenderer.draw_panel(
            surface,
            panel_rect,
            bg_color=(16, 24, 18),
            border_color=(52, 80, 56),
            border_width=1,
        )
        TextRenderer.draw_text(surface, "MAPA DA FLORESTA", 82, 75, size=12, color=COLOR_GOLD, align="center")

        # Node positions inside the mini-map panel
        nodes = {
            "altar": (78, 102),
            "easy_2": (44, 126),
            "easy_1": (44, 154),
            "hard_1": (108, 140),
            "entrance": (78, 180),
        }
        edges = [
            ("entrance", "easy_1"),
            ("easy_1", "easy_2"),
            ("easy_2", "altar"),
            ("entrance", "hard_1"),
            ("hard_1", "altar"),
        ]

        # Draw connecting forest paths
        for a, b in edges:
            pygame.draw.line(surface, (75, 100, 78), nodes[a], nodes[b], 2)

        # Reveal secret exit node once discovered in hard_1
        secret_revealed = bool(self.glade_states.get("hard_1", {}).get("secret_opened", False))
        if secret_revealed:
            secret_node = (136, 140)
            pygame.draw.line(surface, COLOR_PURPLE, nodes["hard_1"], secret_node, 2)
            pygame.draw.circle(surface, COLOR_PURPLE, secret_node, 7)
            pygame.draw.circle(surface, COLOR_GOLD, secret_node, 7, width=1)
            TextRenderer.draw_text(surface, "?", secret_node[0], secret_node[1] - 5, size=10, color=COLOR_GOLD, align="center")

        # Draw glade nodes
        short_labels = {
            "altar": "A",
            "easy_2": "F2",
            "easy_1": "F1",
            "hard_1": "D",
            "entrance": "E",
        }
        for gid, (nx, ny) in nodes.items():
            is_current = (gid == self.current_glade_id)
            visited_state = self.glade_states.get(gid)
            is_cleared = bool(visited_state and visited_state["is_cleared"])

            if is_current:
                fill_col = COLOR_CYAN
                ring_col = COLOR_WHITE
            elif gid == "altar":
                fill_col = COLOR_GOLD
                ring_col = COLOR_WHITE
            elif is_cleared and gid != "entrance":
                fill_col = COLOR_GREEN
                ring_col = COLOR_WHITE
            elif gid == "hard_1":
                fill_col = (120, 35, 45)
                ring_col = COLOR_RED
            else:
                fill_col = (36, 52, 40)
                ring_col = COLOR_LIGHT_GRAY

            radius = 9 if is_current else 8
            pygame.draw.circle(surface, fill_col, (nx, ny), radius)
            pygame.draw.circle(surface, ring_col, (nx, ny), radius, width=1)
            TextRenderer.draw_text(
                surface,
                short_labels[gid],
                nx,
                ny - 5,
                size=10,
                color=COLOR_BLACK if is_current or gid == "altar" else COLOR_WHITE,
                align="center",
            )

    def _draw_hud(self, surface: pygame.Surface):
        """Draws current glade header, hearts, forest route mini-map, legend, telemetry, and hints."""
        # Top Glade Title Banner (Left-aligned above panel)
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(14, 10, 140, 26),
            bg_color=(16, 26, 18),
            border_color=COLOR_GREEN,
            border_width=1,
        )
        TextRenderer.draw_text(surface, self.current_glade.route_tag, 84, 16, size=13, color=COLOR_GOLD, align="center")

        # Player Hearts (Left side under route tag)
        heart_start_x = 24
        heart_y = 44
        for i in range(self.PLAYER_MAX_HP):
            h_col = COLOR_RED if i < self.player_hp else COLOR_DARK_GRAY
            cx = heart_start_x + i * 20 + 6
            cy = heart_y + 4
            pygame.draw.circle(surface, h_col, (cx - 3, cy - 2), 4)
            pygame.draw.circle(surface, h_col, (cx + 3, cy - 2), 4)
            pts = [(cx - 7, cy), (cx + 7, cy), (cx, cy + 7)]
            pygame.draw.polygon(surface, h_col, pts)

        # Forest Route Mini-Map (Left Panel)
        self._draw_route_minimap(surface)

        # Enemy Legend (Lower Left Panel)
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(14, 214, 136, 68),
            bg_color=(16, 24, 18),
            border_color=(52, 80, 56),
            border_width=1,
        )
        TextRenderer.draw_text(surface, "INIMIGOS", 24, 220, size=12, color=COLOR_GOLD)
        pygame.draw.circle(surface, PatrolBeetle.COLOR_SHELL, (26, 242), 4)
        TextRenderer.draw_text(surface, "Besouro (Patrulha)", 36, 237, size=11, color=COLOR_LIGHT_GRAY)
        pygame.draw.circle(surface, EchoStalker.COLOR_CLOAK_BORDER, (26, 262), 4)
        TextRenderer.draw_text(surface, "Predador (Persegue)", 36, 257, size=11, color=COLOR_PINK)

        # Glade Info & Upgrades Telemetry (Right Side Panel)
        telemetry_x = self.GRID_OFFSET_X + self.GRID_PIXEL_WIDTH + 16
        alive_enemies = sum(1 for e in self.enemies if not e.is_dead)
        total_enemies = len(self.enemies)

        TextRenderer.draw_panel(
            surface,
            pygame.Rect(telemetry_x, 38, 136, 196),
            bg_color=(16, 24, 18),
            border_color=(52, 80, 56),
            border_width=1,
        )
        TextRenderer.draw_text(surface, self.current_glade.title, telemetry_x + 68, 46, size=11, color=COLOR_GOLD, align="center")

        if total_enemies > 0:
            enemy_col = COLOR_GREEN if alive_enemies == 0 else COLOR_RED
            status_str = f"Inimigos: {alive_enemies}/{total_enemies}"
        elif self.current_glade.is_altar:
            enemy_col = COLOR_GOLD
            status_str = "Altar Sagrado"
        else:
            enemy_col = COLOR_CYAN
            status_str = "Área Segura"
        TextRenderer.draw_text(surface, status_str, telemetry_x + 10, 66, size=13, color=enemy_col)

        TextRenderer.draw_text(surface, "MELHORIAS", telemetry_x + 10, 94, size=12, color=COLOR_GOLD)
        TextRenderer.draw_text(surface, f"Raio: {self.blast_radius} blocos", telemetry_x + 10, 112, size=13, color=COLOR_ORANGE)
        TextRenderer.draw_text(surface, f"Runas: {len(self.active_runes)}/{self.max_runes}", telemetry_x + 10, 130, size=13, color=COLOR_CYAN)
        TextRenderer.draw_text(surface, f"Veloc.: {self.tiles_per_second:.1f}", telemetry_x + 10, 148, size=13, color=COLOR_GREEN)

        TextRenderer.draw_text(surface, "POSIÇÃO", telemetry_x + 10, 176, size=12, color=COLOR_LIGHT_GRAY)
        TextRenderer.draw_text(surface, f"Col: {self.tile_x} | Lin: {self.tile_y}", telemetry_x + 10, 194, size=13, color=COLOR_WHITE)

        # Floating Feedback Banner (Centered Top)
        if self.feedback_text and self.feedback_timer > 0:
            TextRenderer.draw_panel(
                surface,
                pygame.Rect((INTERNAL_WIDTH - 400) // 2, 2, 400, 20),
                bg_color=(15, 22, 16),
                border_color=self.feedback_color,
                border_width=1,
            )
            TextRenderer.draw_text(
                surface,
                self.feedback_text,
                INTERNAL_WIDTH // 2,
                6,
                size=13,
                color=self.feedback_color,
                align="center",
            )

        # Bottom Controls Bar
        TextRenderer.draw_panel(
            surface,
            pygame.Rect((INTERNAL_WIDTH - 520) // 2, INTERNAL_HEIGHT - 22, 520, 19),
            bg_color=(14, 22, 16),
            border_color=(45, 70, 50),
            border_width=1,
        )
        hint = "[ESPAÇO / Z / X] Runa de Luz   |   [SETAS] Mover   |   [R] Reiniciar   |   [ESC] Santuário"
        TextRenderer.draw_text(
            surface,
            hint,
            INTERNAL_WIDTH // 2,
            INTERNAL_HEIGHT - 17,
            size=13,
            color=COLOR_LIGHT_GRAY,
            align="center",
        )

    def _draw_cosmic_seal(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the floating Third Cosmic Seal hovering above the Forest Altar centerpiece."""
        bob = math.sin(self.anim_timer * 3.5) * 4.0
        cx = self.GRID_OFFSET_X + self.ALTAR_TILE_X * self.TILE_SIZE + self.TILE_SIZE // 2 + off_x
        cy = int(self.GRID_OFFSET_Y + self.ALTAR_TILE_Y * self.TILE_SIZE + self.TILE_SIZE // 2 - 14 + bob + off_y)

        # Radiant Emerald-Gold Halo
        halo_surf = pygame.Surface((48, 48), pygame.SRCALPHA)
        halo_alpha = int(85 + math.sin(self.anim_timer * 5.0) * 35)
        pygame.draw.circle(halo_surf, (80, 230, 140, halo_alpha), (24, 24), 20)
        pygame.draw.circle(halo_surf, (255, 220, 80, halo_alpha), (24, 24), 14)
        surface.blit(halo_surf, (cx - 24, cy - 24))

        # Orbiting Light Motes
        for i in range(3):
            angle = self.anim_timer * 2.8 + i * (2.0 * math.pi / 3.0)
            mx = cx + int(math.cos(angle) * 15)
            my = cy + int(math.sin(angle) * 8)
            pygame.draw.circle(surface, COLOR_GOLD, (mx, my), 2)

        # Third Cosmic Seal Emblem (Gold Ring + Emerald Core + Cyan Diamond)
        pygame.draw.circle(surface, COLOR_GOLD, (cx, cy), 11, width=2)
        pygame.draw.circle(surface, COLOR_GREEN, (cx, cy), 8)
        diamond_pts = [(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)]
        pygame.draw.polygon(surface, COLOR_CYAN, diamond_pts)
        pygame.draw.circle(surface, COLOR_WHITE, (cx, cy), 2)

        # Interactive Prompt
        if self._is_near_altar():
            prompt = "★ [ESPAÇO / Z / X] COLETAR 3º SELO CÓSMICO ★"
            TextRenderer.draw_text(surface, prompt, cx, cy - 30, size=14, color=COLOR_GOLD, align="center")
        else:
            TextRenderer.draw_text(surface, "TERCEIRO SELO CÓSMICO", cx, cy - 26, size=13, color=COLOR_GREEN, align="center")

    def _draw_victory_screen(self, surface: pygame.Surface):
        """Renders celebratory Victory panel upon claiming the Third Cosmic Seal."""
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((10, 22, 14, 175))
        surface.blit(overlay, (0, 0))

        box_w = 450
        box_h = 118
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = (INTERNAL_HEIGHT - box_h) // 2
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(16, 30, 22),
            border_color=COLOR_GOLD,
            border_width=2,
        )
        TextRenderer.draw_text(
            surface,
            "★ TERCEIRO SELO CÓSMICO RESGATADO! ★",
            INTERNAL_WIDTH // 2,
            box_y + 16,
            size=19,
            color=COLOR_GOLD,
            align="center",
        )
        TextRenderer.draw_text(
            surface,
            "A Floresta dos Ecos foi purificada pela Luz.",
            INTERNAL_WIDTH // 2,
            box_y + 42,
            size=15,
            color=COLOR_WHITE,
            align="center",
        )
        route_col = COLOR_PINK if "Difícil" in self.route_taken else COLOR_GREEN
        TextRenderer.draw_text(
            surface,
            f"Caminho: {self.route_taken}",
            INTERNAL_WIDTH // 2,
            box_y + 64,
            size=14,
            color=route_col,
            align="center",
        )
        TextRenderer.draw_text(
            surface,
            "[ESC] Voltar ao Santuário   |   [R] Jogar Novamente",
            INTERNAL_WIDTH // 2,
            box_y + 90,
            size=14,
            color=COLOR_CYAN,
            align="center",
        )

    def _draw_game_over(self, surface: pygame.Surface):
        """Renders Game Over overlay when player is defeated."""
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((15, 20, 15, 185))
        surface.blit(overlay, (0, 0))

        box_w = 400
        box_h = 88
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = (INTERNAL_HEIGHT - box_h) // 2
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(box_x, box_y, box_w, box_h),
            bg_color=(28, 18, 22),
            border_color=COLOR_RED,
            border_width=2,
        )
        TextRenderer.draw_text(surface, "VOCÊ FOI DERROTADO NA FLORESTA", INTERNAL_WIDTH // 2, box_y + 18, size=19, color=COLOR_RED, align="center")
        TextRenderer.draw_text(surface, "[R] Reiniciar Floresta   |   [ESC] Santuário", INTERNAL_WIDTH // 2, box_y + 50, size=15, color=COLOR_WHITE, align="center")

    def _draw_transition_overlay(self, surface: pygame.Surface):
        """Renders dark woodland fade overlay during glade-to-glade transitions."""
        ratio = min(1.0, self.transition_timer / self.TRANSITION_HALF_DURATION)
        alpha = int(255 * ratio) if self.transition_phase == 1 else int(255 * (1.0 - ratio))
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 18, 10, alpha))
        surface.blit(overlay, (0, 0))
