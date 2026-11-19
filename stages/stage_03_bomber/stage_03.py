"""
STAGE 3: Forest of Echoes (Floresta dos Ecos).
Genre-Shifter: Bomberman Maze / Pokémon-style discrete grid navigation.
Step 1: Light Rune (Runa de Luz) Placement & Cross Explosion (+) Mechanics:
- Discrete grid movement with perimeter walls.
- Placement of Light Runes on the player's current tile.
- Rune fuse timer with visual celestial pulsing and imminent detonation flash.
- 4-directional cross-shaped explosion (+) that stops at perimeter walls.
- Chain reactions (explosions detonating nearby active runes).
- Player damage when caught in active blast, hearts HUD, and Game Over loop.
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
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ParticleEmitter, ScreenShake


class LightRune:
    """An active Light Rune planted on a grid tile, pulsing until detonation."""
    FUSE_DURATION = 2.4
    IMMINENT_THRESHOLD = 0.75

    def __init__(self, tile_x: int, tile_y: int, blast_radius: int = 2):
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


class Stage03Bomber(BaseStage):
    """Stage 3: Forest of Echoes - Bomberman Light Rune prototype."""
    # Grid Specifications (13x13 square arena)
    GRID_COLS = 13
    GRID_ROWS = 13
    TILE_SIZE = 24

    GRID_PIXEL_WIDTH = GRID_COLS * TILE_SIZE   # 312 px
    GRID_PIXEL_HEIGHT = GRID_ROWS * TILE_SIZE  # 312 px

    GRID_OFFSET_X = (INTERNAL_WIDTH - GRID_PIXEL_WIDTH) // 2   # 164 px
    GRID_OFFSET_Y = (INTERNAL_HEIGHT - GRID_PIXEL_HEIGHT) // 2  # 24 px

    # Player Dimensions & Movement Dynamics
    PLAYER_SIZE = 16
    PLAYER_MAX_HP = 3
    PLAYER_INVULN_TIME = 1.2
    TILES_PER_SECOND = 5.0  # Time per tile: 0.20s

    # Rune Defaults
    DEFAULT_BLAST_RADIUS = 2
    DEFAULT_MAX_RUNES = 1

    # Tile Types
    TILE_FLOOR = 0
    TILE_WALL_PERIMETER = 1

    # Forest Theme Palette
    COLOR_FOREST_BG = (14, 20, 16)
    COLOR_GRASS_LIGHT = (32, 48, 36)
    COLOR_GRASS_DARK = (28, 42, 32)
    COLOR_GRID_LINE = (38, 56, 42)
    COLOR_WALL_STONE = (46, 54, 50)
    COLOR_WALL_BORDER = (26, 32, 30)
    COLOR_WALL_MOSS = (55, 80, 50)

    # Blast Palette
    COLOR_BLAST_CORE = (255, 255, 245)
    COLOR_BLAST_MID = (255, 220, 75)
    COLOR_BLAST_OUTER = (235, 120, 35)

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        # Player Grid Coordinates
        self.spawn_tile_x = 1
        self.spawn_tile_y = 1
        self.tile_x = self.spawn_tile_x
        self.tile_y = self.spawn_tile_y
        self.target_tile_x = self.spawn_tile_x
        self.target_tile_y = self.spawn_tile_y

        # Movement interpolation state
        self.is_moving = False
        self.move_progress = 0.0
        self.facing = (0, 1)  # Default facing Down

        # Screen coordinates
        self.pixel_x = float(self.GRID_OFFSET_X + self.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2)
        self.pixel_y = float(self.GRID_OFFSET_Y + self.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2)

        # Player Combat State
        self.player_hp = self.PLAYER_MAX_HP
        self.invulnerable_timer = 0.0
        self.is_dead = False

        # Rune Inventory & Capabilities
        self.max_runes = self.DEFAULT_MAX_RUNES
        self.blast_radius = self.DEFAULT_BLAST_RADIUS
        self.active_runes: list[LightRune] = []
        self.active_explosions: list[ExplosionFlame] = []

        # Visuals and Juice
        self.particles = ParticleEmitter()
        self.shake = ScreenShake()
        self.anim_timer = 0.0

        # Build grid map
        self.grid: list[list[int]] = []
        self._build_grid()

    def _build_grid(self):
        """Constructs square grid with outer perimeter solid boundary walls."""
        self.grid = []
        for r in range(self.GRID_ROWS):
            row = []
            for c in range(self.GRID_COLS):
                is_perimeter = (r == 0 or r == self.GRID_ROWS - 1 or c == 0 or c == self.GRID_COLS - 1)
                row.append(self.TILE_WALL_PERIMETER if is_perimeter else self.TILE_FLOOR)
            self.grid.append(row)

    def enter(self, previous_stage_id: str | None = None):
        """Reset player and clear all bombs/explosions when entering or restarting."""
        self.tile_x = self.spawn_tile_x
        self.tile_y = self.spawn_tile_y
        self.target_tile_x = self.spawn_tile_x
        self.target_tile_y = self.spawn_tile_y
        self.is_moving = False
        self.move_progress = 0.0
        self.facing = (0, 1)
        self.player_hp = self.PLAYER_MAX_HP
        self.invulnerable_timer = 0.0
        self.is_dead = False
        self.active_runes.clear()
        self.active_explosions.clear()
        self._update_pixel_position()

    def exit(self):
        pass

    def handle_event(self, event: pygame.event.Event):
        pass

    def update(self, dt: float):
        # Universal Menu & Reset shortcuts (RULES LEI 9)
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return

        if self.input_manager.just_pressed("RESET"):
            self.enter()
            return

        self.anim_timer += dt
        self.shake.update(dt)
        self.particles.update(dt)

        if self.invulnerable_timer > 0:
            self.invulnerable_timer -= dt

        if self.is_dead:
            return

        # 1. Light Rune Placement Input (SPACE, Z, X, or Action button)
        self._check_rune_placement()

        # 2. Update Grid Movement
        self._update_movement(dt)

        # 3. Update Active Runes & Detonations
        self._update_runes(dt)

        # 4. Update Explosions & Hazard Check
        self._update_explosions(dt)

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

            # Check if tile already contains a rune
            has_rune = any(r.tile_x == current_tx and r.tile_y == current_ty for r in self.active_runes)
            if not has_rune:
                new_rune = LightRune(current_tx, current_ty, self.blast_radius)
                self.active_runes.append(new_rune)

                # Placement celestial spark burst
                center_px = self.GRID_OFFSET_X + current_tx * self.TILE_SIZE + self.TILE_SIZE // 2
                center_py = self.GRID_OFFSET_Y + current_ty * self.TILE_SIZE + self.TILE_SIZE // 2
                self.particles.burst(center_px, center_py, count=8, color=COLOR_GOLD, speed=45.0)

    def _update_movement(self, dt: float):
        """Handles tile-to-tile discrete motion, input buffering, and rune solidifying."""
        if self.is_moving:
            self.move_progress += self.TILES_PER_SECOND * dt
            if self.move_progress >= 1.0:
                # Arrived at destination tile
                old_x, old_y = self.tile_x, self.tile_y
                self.tile_x = self.target_tile_x
                self.tile_y = self.target_tile_y
                self.is_moving = False
                self.move_progress = 0.0
                self._update_pixel_position()

                # If the player just vacated a tile with a rune, make that rune solid!
                for rune in self.active_runes:
                    if rune.tile_x == old_x and rune.tile_y == old_y and not rune.is_solid_for_player:
                        rune.is_solid_for_player = True

                # Step impact dust
                self.particles.burst(self.pixel_x, self.pixel_y + 6, count=2, color=COLOR_MID_GRAY, speed=15.0)

                # Seamless chaining if a direction key continues to be held
                self._check_and_start_step()
            else:
                # Interpolate smoothly between current and target tile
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

        # Prioritize one cardinal axis at a time for classic 4-directional grid feel
        step_dx, step_dy = 0, 0
        if dx != 0:
            step_dx = 1 if dx > 0 else -1
        elif dy != 0:
            step_dy = 1 if dy > 0 else -1

        self.facing = (step_dx, step_dy)

        next_tile_x = self.tile_x + step_dx
        next_tile_y = self.tile_y + step_dy

        if self._is_walkable(next_tile_x, next_tile_y):
            self.target_tile_x = next_tile_x
            self.target_tile_y = next_tile_y
            self.is_moving = True
            self.move_progress = 0.0

    def _is_walkable(self, tx: int, ty: int) -> bool:
        """Returns True if the target grid coordinates represent a clear floor tile."""
        if tx < 0 or tx >= self.GRID_COLS or ty < 0 or ty >= self.GRID_ROWS:
            return False

        # Perimeter wall check
        if self.grid[ty][tx] == self.TILE_WALL_PERIMETER:
            return False

        # Solid active rune check
        for rune in self.active_runes:
            if rune.tile_x == tx and rune.tile_y == ty and rune.is_solid_for_player:
                return False

        return True

    def _update_runes(self, dt: float):
        """Advances fuse timers and detonates completed runes with chain reactions."""
        detonating_runes: list[LightRune] = []

        for rune in self.active_runes:
            # Emit rising particle wisps when imminent
            if rune.is_imminent and random.random() < 0.25:
                r_px = self.GRID_OFFSET_X + rune.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2
                r_py = self.GRID_OFFSET_Y + rune.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2
                self.particles.burst(r_px, r_py, count=1, color=COLOR_GOLD, speed=25.0)

            if rune.update(dt):
                detonating_runes.append(rune)

        # Trigger detonations
        for rune in detonating_runes:
            if rune in self.active_runes:
                self._detonate_rune(rune)

    def _detonate_rune(self, rune: LightRune):
        """Detonates a rune, generating cross-shaped flames and triggering chain reactions."""
        if rune in self.active_runes:
            self.active_runes.remove(rune)

        affected_tiles: list[tuple[int, int]] = [(rune.tile_x, rune.tile_y)]
        cardinal_dirs = [(0, -1), (0, 1), (-1, 0), (1, 0)]  # Up, Down, Left, Right

        for dx, dy in cardinal_dirs:
            for step in range(1, rune.blast_radius + 1):
                tx = rune.tile_x + dx * step
                ty = rune.tile_y + dy * step

                # Out of bounds check
                if not (0 <= tx < self.GRID_COLS and 0 <= ty < self.GRID_ROWS):
                    break

                # Stop at solid perimeter walls
                if self.grid[ty][tx] == self.TILE_WALL_PERIMETER:
                    break

                affected_tiles.append((tx, ty))

        # Create active explosion flame
        flame = ExplosionFlame(rune.tile_x, rune.tile_y, affected_tiles)
        self.active_explosions.append(flame)

        # Visual and sensory impact
        self.shake.trigger(duration=0.20, magnitude=4.5)
        center_px = self.GRID_OFFSET_X + rune.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2
        center_py = self.GRID_OFFSET_Y + rune.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2
        self.particles.burst(center_px, center_py, count=24, color=COLOR_GOLD, speed=160.0, size=3.5)
        self.particles.burst(center_px, center_py, count=12, color=COLOR_WHITE, speed=120.0)

        # Chain reaction check: immediately detonate any other active runes caught in the blast
        runes_in_blast = [r for r in self.active_runes if (r.tile_x, r.tile_y) in affected_tiles]
        for chained_rune in runes_in_blast:
            self._detonate_rune(chained_rune)

    def _update_explosions(self, dt: float):
        """Updates explosion flame timers and checks hazards against the player."""
        remaining_flames: list[ExplosionFlame] = []

        for flame in self.active_explosions:
            flame.update(dt)
            if not flame.is_expired:
                remaining_flames.append(flame)

                # Check if player occupies any tile inside the flame
                player_occupied_tiles = [(self.tile_x, self.tile_y)]
                if self.is_moving:
                    player_occupied_tiles.append((self.target_tile_x, self.target_tile_y))

                is_player_hit = any(tile in flame.affected_tiles for tile in player_occupied_tiles)
                if is_player_hit and self.invulnerable_timer <= 0:
                    self._damage_player()

        self.active_explosions = remaining_flames

    def _damage_player(self):
        """Handles player damage upon being caught in a cross explosion."""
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

        # 1. Forest Twilight Background
        surface.fill(self.COLOR_FOREST_BG)

        # 2. Square Arena Grid & Border Walls
        self._draw_grid(surface, off_x, off_y)

        # 3. Active Light Runes on Floor
        self._draw_runes(surface, off_x, off_y)

        # 4. Cross Explosion Flames (+)
        self._draw_explosions(surface, off_x, off_y)

        # 5. Particles
        self.particles.draw(surface, off_x, off_y)

        # 6. Hero Player
        if not self.is_dead:
            self._draw_player(surface, off_x, off_y)

        # 7. HUD & Telemetry
        self._draw_hud(surface)

        # 8. Game Over Overlay
        if self.is_dead:
            self._draw_game_over(surface)

    def _draw_grid(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the square checkerboard tiles and surrounding stone perimeter walls."""
        for r in range(self.GRID_ROWS):
            for c in range(self.GRID_COLS):
                rect = pygame.Rect(
                    self.GRID_OFFSET_X + c * self.TILE_SIZE + off_x,
                    self.GRID_OFFSET_Y + r * self.TILE_SIZE + off_y,
                    self.TILE_SIZE,
                    self.TILE_SIZE,
                )

                tile_type = self.grid[r][c]
                if tile_type == self.TILE_WALL_PERIMETER:
                    # Solid Perimeter Wall
                    pygame.draw.rect(surface, self.COLOR_WALL_STONE, rect)
                    pygame.draw.rect(surface, self.COLOR_WALL_BORDER, rect, width=1)
                    # Mossy foliage accent on stone
                    pygame.draw.circle(surface, self.COLOR_WALL_MOSS, (rect.left + 5, rect.top + 5), 3)
                    pygame.draw.circle(surface, self.COLOR_WALL_MOSS, (rect.right - 5, rect.bottom - 5), 2)
                else:
                    # Walkable Floor (Subtle Checkerboard pattern)
                    is_alt = (r + c) % 2 == 0
                    floor_col = self.COLOR_GRASS_LIGHT if is_alt else self.COLOR_GRASS_DARK
                    pygame.draw.rect(surface, floor_col, rect)
                    pygame.draw.rect(surface, self.COLOR_GRID_LINE, rect, width=1)

        # Outer Frame Outline
        frame_rect = pygame.Rect(
            self.GRID_OFFSET_X + off_x,
            self.GRID_OFFSET_Y + off_y,
            self.GRID_PIXEL_WIDTH,
            self.GRID_PIXEL_HEIGHT,
        )
        pygame.draw.rect(surface, (65, 80, 70), frame_rect, width=2)

    def _draw_runes(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders planted Light Runes with celestial pulsing rhythms."""
        for rune in self.active_runes:
            cx = self.GRID_OFFSET_X + rune.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2 + off_x
            cy = self.GRID_OFFSET_Y + rune.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2 + off_y

            # Pulse scale
            freq = 24.0 if rune.is_imminent else 8.0
            pulse = math.sin(self.anim_timer * freq) * 1.8
            base_radius = 7.0 + pulse

            # Glowing Aura
            glow_surf = pygame.Surface((32, 32), pygame.SRCALPHA)
            glow_col = (255, 240, 150, 160 if rune.is_imminent else 90)
            pygame.draw.circle(glow_surf, glow_col, (16, 16), int(base_radius + 4))
            surface.blit(glow_surf, (cx - 16, cy - 16))

            # Outer Rune Ring
            rune_col = COLOR_WHITE if rune.is_imminent and int(self.anim_timer * 30) % 2 == 0 else COLOR_GOLD
            pygame.draw.circle(surface, rune_col, (cx, cy), int(base_radius), width=2)

            # 4 Cardinal Rune Diamond Points (+)
            d_dist = int(base_radius + 3)
            points = [(cx, cy - d_dist), (cx, cy + d_dist), (cx - d_dist, cy), (cx + d_dist, cy)]
            for px, py in points:
                pygame.draw.circle(surface, rune_col, (px, py), 2)

            # Central Glowing Crystal Core
            pygame.draw.circle(surface, COLOR_CYAN, (cx, cy), 3)

    def _draw_explosions(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders radiant cross explosions expanding along affected tiles."""
        for flame in self.active_explosions:
            # Alpha fade over lifetime
            progress = 1.0 - (flame.timer / flame.DURATION)
            alpha = int(max(0, (1.0 - progress) * 230))

            for tx, ty in flame.affected_tiles:
                rect = pygame.Rect(
                    self.GRID_OFFSET_X + tx * self.TILE_SIZE + off_x,
                    self.GRID_OFFSET_Y + ty * self.TILE_SIZE + off_y,
                    self.TILE_SIZE,
                    self.TILE_SIZE,
                )

                # 1. Outer Fiery Glow
                glow_surf = pygame.Surface((self.TILE_SIZE, self.TILE_SIZE), pygame.SRCALPHA)
                glow_surf.fill((*self.COLOR_BLAST_OUTER, alpha // 2))
                surface.blit(glow_surf, rect.topleft)

                # 2. Mid Celestial Yellow Beam
                inset = 3
                mid_rect = rect.inflate(-inset * 2, -inset * 2)
                mid_surf = pygame.Surface((mid_rect.width, mid_rect.height), pygame.SRCALPHA)
                mid_surf.fill((*self.COLOR_BLAST_MID, alpha))
                surface.blit(mid_surf, mid_rect.topleft)

                # 3. Blinding White Core Line
                cx, cy = rect.center
                is_center = (tx == flame.origin_x and ty == flame.origin_y)
                if is_center:
                    # Central Diamond Nova Burst
                    core_pts = [(cx, cy - 8), (cx + 8, cy), (cx, cy + 8), (cx - 8, cy)]
                    pygame.draw.polygon(surface, self.COLOR_BLAST_CORE, core_pts)
                else:
                    # Beam streak along orientation
                    if tx == flame.origin_x:
                        # Vertical streak
                        pygame.draw.line(surface, self.COLOR_BLAST_CORE, (cx, rect.top + 2), (cx, rect.bottom - 2), 3)
                    else:
                        # Horizontal streak
                        pygame.draw.line(surface, self.COLOR_BLAST_CORE, (rect.left + 2, cy), (rect.right - 2, cy), 3)

    def _draw_player(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the hero sprite aligned to the grid with directional eyes and walk bobbing."""
        # Invulnerability blinking
        if self.invulnerable_timer > 0 and int(pygame.time.get_ticks() / 70) % 2 == 0:
            return

        bob = math.sin(self.move_progress * math.pi) * 2.5 if self.is_moving else 0.0
        draw_x = int(self.pixel_x + off_x)
        draw_y = int(self.pixel_y - bob + off_y)

        # Ground Shadow
        shadow_rect = pygame.Rect(draw_x - 7, int(self.pixel_y + 4 + off_y), 14, 5)
        shadow_surf = pygame.Surface((14, 5), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 100), (0, 0, 14, 5))
        surface.blit(shadow_surf, shadow_rect.topleft)

        # Tunic Body
        half_size = self.PLAYER_SIZE // 2
        body_rect = pygame.Rect(draw_x - half_size, draw_y - half_size, self.PLAYER_SIZE, self.PLAYER_SIZE)
        pygame.draw.rect(surface, COLOR_BLUE, body_rect, border_radius=3)
        pygame.draw.rect(surface, COLOR_WHITE, body_rect, width=1, border_radius=3)

        # Head / Hair
        head_radius = 5
        head_center = (draw_x, draw_y - 3)
        pygame.draw.circle(surface, (235, 205, 175), head_center, head_radius)

        # Directional Eyes based on facing vector
        fx, fy = self.facing
        eye_x = head_center[0] + fx * 2
        eye_y = head_center[1] + fy * 2
        pygame.draw.circle(surface, COLOR_BLACK, (eye_x, eye_y), 1)

    def _draw_hud(self, surface: pygame.Surface):
        """Draws top title panel, grid coordinate telemetry, player hearts, and bottom instructions."""
        # Top Title Panel
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(16, 12, 380, 26),
            bg_color=(20, 28, 22),
            border_color=COLOR_GREEN,
            border_width=1,
        )
        TextRenderer.draw_text(
            surface,
            "STAGE 3: FLORESTA DOS ECOS (RUNAS DE LUZ)",
            26,
            17,
            size=15,
            color=COLOR_GREEN,
        )

        # Player Hearts (Top-Left under title)
        heart_start_x = 24
        heart_y = 48
        for i in range(self.PLAYER_MAX_HP):
            h_col = COLOR_RED if i < self.player_hp else COLOR_DARK_GRAY
            cx = heart_start_x + i * 18 + 6
            cy = heart_y + 4
            pygame.draw.circle(surface, h_col, (cx - 3, cy - 2), 4)
            pygame.draw.circle(surface, h_col, (cx + 3, cy - 2), 4)
            pts = [(cx - 7, cy), (cx + 7, cy), (cx, cy + 7)]
            pygame.draw.polygon(surface, h_col, pts)

        # Rune & Grid Telemetry (Right Side Panel)
        telemetry_x = self.GRID_OFFSET_X + self.GRID_PIXEL_WIDTH + 24
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(telemetry_x, 70, 128, 125),
            bg_color=(18, 25, 20),
            border_color=(45, 65, 50),
            border_width=1,
        )
        TextRenderer.draw_text(surface, "RUNAS DE LUZ", telemetry_x + 10, 78, size=13, color=COLOR_GOLD)
        TextRenderer.draw_text(surface, f"Ativas: {len(self.active_runes)} / {self.max_runes}", telemetry_x + 10, 98, size=14, color=COLOR_CYAN)
        TextRenderer.draw_text(surface, f"Raio (+): {self.blast_radius} blocos", telemetry_x + 10, 118, size=13, color=COLOR_WHITE)

        TextRenderer.draw_text(surface, "COORDENADAS", telemetry_x + 10, 142, size=12, color=COLOR_LIGHT_GRAY)
        TextRenderer.draw_text(surface, f"Col: {self.tile_x} | Lin: {self.tile_y}", telemetry_x + 10, 158, size=13, color=COLOR_WHITE)

        # Bottom Controls Hint
        hint = "[ESPAÇO / Z / X] Posicionar Runa   |   [SETAS] Mover   |   [R] Reiniciar   |   [ESC] Menu"
        TextRenderer.draw_text(
            surface,
            hint,
            INTERNAL_WIDTH // 2,
            INTERNAL_HEIGHT - 16,
            size=14,
            color=COLOR_LIGHT_GRAY,
            align="center",
        )

    def _draw_game_over(self, surface: pygame.Surface):
        """Renders Game Over overlay when player is caught in an explosion."""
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
        TextRenderer.draw_text(surface, "VOCÊ FOI CONSUMIDO PELA EXPLOSÃO", INTERNAL_WIDTH // 2, box_y + 18, size=19, color=COLOR_RED, align="center")
        TextRenderer.draw_text(surface, "[R] Tentar Novamente   |   [ESC] Santuário", INTERNAL_WIDTH // 2, box_y + 50, size=15, color=COLOR_WHITE, align="center")
