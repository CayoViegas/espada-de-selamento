"""
STAGE 3: Forest of Echoes (Floresta dos Ecos).
Genre-Shifter: Bomberman Maze / Pokémon-style discrete grid navigation.
Foundation Prototype:
- Square tile-based arena with perimeter walls.
- Smooth tile-to-tile grid movement with continuous walk buffering.
- Directional facing and step animation bobbing.
"""
import math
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
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ParticleEmitter


class Stage03Bomber(BaseStage):
    """Stage 3: Forest of Echoes - Discrete grid walking prototype."""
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
    TILES_PER_SECOND = 5.0  # Time per tile: 0.20s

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

        # Visuals
        self.particles = ParticleEmitter()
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
        """Reset player to top-left starting tile when entering."""
        self.tile_x = self.spawn_tile_x
        self.tile_y = self.spawn_tile_y
        self.target_tile_x = self.spawn_tile_x
        self.target_tile_y = self.spawn_tile_y
        self.is_moving = False
        self.move_progress = 0.0
        self.facing = (0, 1)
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
        self.particles.update(dt)

        # Update Grid Movement State Machine
        self._update_movement(dt)

    def _update_movement(self, dt: float):
        """Handles tile-to-tile discrete motion and input buffering."""
        if self.is_moving:
            self.move_progress += self.TILES_PER_SECOND * dt
            if self.move_progress >= 1.0:
                # Arrived at destination tile
                self.tile_x = self.target_tile_x
                self.tile_y = self.target_tile_y
                self.is_moving = False
                self.move_progress = 0.0
                self._update_pixel_position()

                # Step impact particle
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

        # Check walkability (inside map boundaries and not a solid wall)
        if self._is_walkable(next_tile_x, next_tile_y):
            self.target_tile_x = next_tile_x
            self.target_tile_y = next_tile_y
            self.is_moving = True
            self.move_progress = 0.0

    def _is_walkable(self, tx: int, ty: int) -> bool:
        """Returns True if the target grid coordinates represent a clear floor tile."""
        if tx < 0 or tx >= self.GRID_COLS or ty < 0 or ty >= self.GRID_ROWS:
            return False
        return self.grid[ty][tx] == self.TILE_FLOOR

    def _update_pixel_position(self):
        """Snaps pixel coordinates to the center of the current tile."""
        self.pixel_x = float(self.GRID_OFFSET_X + self.tile_x * self.TILE_SIZE + self.TILE_SIZE // 2)
        self.pixel_y = float(self.GRID_OFFSET_Y + self.tile_y * self.TILE_SIZE + self.TILE_SIZE // 2)

    def draw(self, surface: pygame.Surface):
        # 1. Forest Twilight Background
        surface.fill(self.COLOR_FOREST_BG)

        # 2. Square Arena Grid & Border Walls
        self._draw_grid(surface)

        # 3. Step particles
        self.particles.draw(surface, 0, 0)

        # 4. Hero Player
        self._draw_player(surface)

        # 5. HUD & Instructions
        self._draw_hud(surface)

    def _draw_grid(self, surface: pygame.Surface):
        """Renders the square checkerboard tiles and surrounding stone perimeter walls."""
        for r in range(self.GRID_ROWS):
            for c in range(self.GRID_COLS):
                rect = pygame.Rect(
                    self.GRID_OFFSET_X + c * self.TILE_SIZE,
                    self.GRID_OFFSET_Y + r * self.TILE_SIZE,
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
            self.GRID_OFFSET_X,
            self.GRID_OFFSET_Y,
            self.GRID_PIXEL_WIDTH,
            self.GRID_PIXEL_HEIGHT,
        )
        pygame.draw.rect(surface, (65, 80, 70), frame_rect, width=2)

    def _draw_player(self, surface: pygame.Surface):
        """Renders the hero sprite aligned to the grid with directional eyes and walk bobbing."""
        # Vertical step bounce when moving
        bob = math.sin(self.move_progress * math.pi) * 2.5 if self.is_moving else 0.0

        draw_x = int(self.pixel_x)
        draw_y = int(self.pixel_y - bob)

        # Ground Shadow
        shadow_rect = pygame.Rect(draw_x - 7, int(self.pixel_y + 4), 14, 5)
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
        """Draws top title panel, grid coordinate telemetry, and bottom instructions."""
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
            "STAGE 3: FLORESTA DOS ECOS (GRID 13x13)",
            26,
            17,
            size=15,
            color=COLOR_GREEN,
        )

        # Grid Coordinates Telemetry (Side Panel)
        telemetry_x = self.GRID_OFFSET_X + self.GRID_PIXEL_WIDTH + 24
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(telemetry_x, 80, 124, 75),
            bg_color=(18, 25, 20),
            border_color=(45, 65, 50),
            border_width=1,
        )
        TextRenderer.draw_text(surface, "COORDENADAS", telemetry_x + 10, 88, size=13, color=COLOR_GOLD)
        TextRenderer.draw_text(surface, f"Coluna: {self.tile_x}", telemetry_x + 10, 108, size=14, color=COLOR_WHITE)
        TextRenderer.draw_text(surface, f"Linha:   {self.tile_y}", telemetry_x + 10, 128, size=14, color=COLOR_WHITE)

        # Status
        status_text = "Em movimento..." if self.is_moving else "Parado na célula"
        status_col = COLOR_CYAN if self.is_moving else COLOR_LIGHT_GRAY
        TextRenderer.draw_text(surface, status_text, telemetry_x + 10, 165, size=13, color=status_col)

        # Bottom Controls Hint
        hint = "[SETAS / WASD] Caminhar no Grid (Tile a Tile)   |   [R] Reiniciar   |   [ESC] Santuário"
        TextRenderer.draw_text(
            surface,
            hint,
            INTERNAL_WIDTH // 2,
            INTERNAL_HEIGHT - 16,
            size=14,
            color=COLOR_LIGHT_GRAY,
            align="center",
        )
