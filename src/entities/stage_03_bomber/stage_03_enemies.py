"""
Grid-based enemies for Stage 3 (Forest of Echoes - Bomberman Maze).
Provides two distinct AI archetypes:
- PatrolBeetle: Basic forest enemy that walks straight and turns on obstacles.
- EchoStalker: Aggressive hunter that detects line-of-sight and actively pursues via BFS.
"""
from collections import deque
import math
import random
import pygame
from src.core.constants import (
    COLOR_WHITE,
    COLOR_BLACK,
    COLOR_RED,
    COLOR_GOLD,
    COLOR_PURPLE,
)
from src.shared.ui.text_renderer import TextRenderer


class GridEnemy:
    """Base class for discrete tile-to-tile grid enemies."""
    CARDINAL_DIRS = [(0, -1), (0, 1), (-1, 0), (1, 0)]
    HITBOX_RADIUS = 7
    OCCUPY_TARGET_THRESHOLD = 0.35

    def __init__(
        self,
        tile_x: int,
        tile_y: int,
        grid_offset_x: int,
        grid_offset_y: int,
        tile_size: int,
        speed: float,
    ):
        self.tile_x = tile_x
        self.tile_y = tile_y
        self.target_tile_x = tile_x
        self.target_tile_y = tile_y

        self.grid_offset_x = grid_offset_x
        self.grid_offset_y = grid_offset_y
        self.tile_size = tile_size

        self.base_speed = speed
        self.current_speed = speed
        self.is_moving = False
        self.move_progress = 0.0
        self.facing = random.choice(self.CARDINAL_DIRS)

        self.pixel_x = 0.0
        self.pixel_y = 0.0
        self._snap_pixel_position()

        self.is_dead = False
        self.anim_time = random.uniform(0.0, 6.0)

    def _snap_pixel_position(self):
        """Centers pixel coordinates on the current tile."""
        self.pixel_x = float(self.grid_offset_x + self.tile_x * self.tile_size + self.tile_size // 2)
        self.pixel_y = float(self.grid_offset_y + self.tile_y * self.tile_size + self.tile_size // 2)

    def get_occupied_tiles(self) -> list[tuple[int, int]]:
        """Returns grid tiles currently occupied by this enemy for blast detection."""
        tiles = [(self.tile_x, self.tile_y)]
        if self.is_moving and self.move_progress >= self.OCCUPY_TARGET_THRESHOLD:
            tiles.append((self.target_tile_x, self.target_tile_y))
        return tiles

    def update(self, dt: float, player_tile: tuple[int, int], is_walkable_fn):
        """Advances discrete tile movement and delegates decision-making upon tile arrival."""
        if self.is_dead:
            return

        self.anim_time += dt

        if self.is_moving:
            self.move_progress += self.current_speed * dt
            if self.move_progress >= 1.0:
                self.tile_x = self.target_tile_x
                self.tile_y = self.target_tile_y
                self.is_moving = False
                self.move_progress = 0.0
                self._snap_pixel_position()

                # Immediately choose the next step for seamless continuous motion
                self._choose_next_step(player_tile, is_walkable_fn)
            else:
                start_x = self.grid_offset_x + self.tile_x * self.tile_size + self.tile_size // 2
                start_y = self.grid_offset_y + self.tile_y * self.tile_size + self.tile_size // 2
                dest_x = self.grid_offset_x + self.target_tile_x * self.tile_size + self.tile_size // 2
                dest_y = self.grid_offset_y + self.target_tile_y * self.tile_size + self.tile_size // 2

                self.pixel_x = start_x + (dest_x - start_x) * self.move_progress
                self.pixel_y = start_y + (dest_y - start_y) * self.move_progress
        else:
            self._choose_next_step(player_tile, is_walkable_fn)

    def _start_step(self, direction: tuple[int, int]):
        """Initiates movement into the adjacent tile along the given cardinal direction."""
        self.facing = direction
        self.target_tile_x = self.tile_x + direction[0]
        self.target_tile_y = self.tile_y + direction[1]
        self.is_moving = True
        self.move_progress = 0.0

    def _choose_patrol_direction(self, is_walkable_fn, turn_chance: float) -> tuple[int, int] | None:
        """Selects a classic walk-and-turn patrol direction avoiding immediate reversal when possible."""
        valid_dirs = [
            d for d in self.CARDINAL_DIRS
            if is_walkable_fn(self.tile_x + d[0], self.tile_y + d[1])
        ]
        if not valid_dirs:
            return None

        reverse_dir = (-self.facing[0], -self.facing[1])

        # Keep going straight unless blocked or randomly turning at an intersection
        if self.facing in valid_dirs:
            is_intersection = len(valid_dirs) >= 3
            if not is_intersection or random.random() >= turn_chance:
                return self.facing

        # Prefer perpendicular turns over reversing
        non_reverse = [d for d in valid_dirs if d != reverse_dir]
        if non_reverse:
            return random.choice(non_reverse)

        # Dead end: reverse back
        return valid_dirs[0]

    def _choose_next_step(self, player_tile: tuple[int, int], is_walkable_fn):
        raise NotImplementedError

    def draw(self, surface: pygame.Surface, off_x: int, off_y: int):
        raise NotImplementedError


class PatrolBeetle(GridEnemy):
    """Basic Enemy: Forest Moss Beetle that walks straight and turns at walls/intersections."""
    PATROL_SPEED = 2.4
    INTERSECTION_TURN_CHANCE = 0.22
    BODY_RADIUS = 8

    COLOR_SHELL = (95, 180, 70)
    COLOR_SHELL_DARK = (50, 105, 38)
    COLOR_SHELL_SPOT = (185, 235, 95)

    def __init__(self, tile_x: int, tile_y: int, grid_offset_x: int, grid_offset_y: int, tile_size: int):
        super().__init__(tile_x, tile_y, grid_offset_x, grid_offset_y, tile_size, self.PATROL_SPEED)

    def _choose_next_step(self, player_tile: tuple[int, int], is_walkable_fn):
        self.current_speed = self.PATROL_SPEED
        chosen = self._choose_patrol_direction(is_walkable_fn, self.INTERSECTION_TURN_CHANCE)
        if chosen is not None:
            self._start_step(chosen)

    def draw(self, surface: pygame.Surface, off_x: int, off_y: int):
        if self.is_dead:
            return

        bob = math.sin(self.anim_time * 8.0) * 1.6 if self.is_moving else 0.0
        cx = int(self.pixel_x + off_x)
        cy = int(self.pixel_y - bob + off_y)

        # Ground Shadow
        shadow_surf = pygame.Surface((14, 5), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 95), (0, 0, 14, 5))
        surface.blit(shadow_surf, (cx - 7, int(self.pixel_y + 4 + off_y)))

        # Rounded Beetle Shell
        pygame.draw.circle(surface, self.COLOR_SHELL, (cx, cy), self.BODY_RADIUS)
        pygame.draw.circle(surface, self.COLOR_SHELL_DARK, (cx, cy), self.BODY_RADIUS, width=2)

        # Back Highlight Spots
        fx, fy = self.facing
        pygame.draw.circle(surface, self.COLOR_SHELL_SPOT, (cx - fx * 3, cy - fy * 3 - 1), 2)

        # Directional Eyes
        perp_x, perp_y = -fy, fx
        eye_center_x = cx + fx * 4
        eye_center_y = cy + fy * 4
        left_eye = (int(eye_center_x + perp_x * 3), int(eye_center_y + perp_y * 3))
        right_eye = (int(eye_center_x - perp_x * 3), int(eye_center_y - perp_y * 3))

        pygame.draw.circle(surface, COLOR_WHITE, left_eye, 2)
        pygame.draw.circle(surface, COLOR_WHITE, right_eye, 2)
        pygame.draw.circle(surface, COLOR_BLACK, left_eye, 1)
        pygame.draw.circle(surface, COLOR_BLACK, right_eye, 1)


class EchoStalker(GridEnemy):
    """Aggressive Enemy: Forest Shadow Hunter that spots line-of-sight and actively chases via BFS."""
    PATROL_SPEED = 3.0
    CHASE_SPEED = 4.4
    LINE_OF_SIGHT_RANGE = 7
    PURSUIT_PATH_RANGE = 7
    INTERSECTION_TURN_CHANCE = 0.30

    COLOR_CLOAK = (68, 26, 98)
    COLOR_CLOAK_BORDER = (165, 65, 220)
    COLOR_EYE_PATROL = (240, 200, 70)
    COLOR_EYE_CHASE = (255, 55, 65)

    def __init__(self, tile_x: int, tile_y: int, grid_offset_x: int, grid_offset_y: int, tile_size: int):
        super().__init__(tile_x, tile_y, grid_offset_x, grid_offset_y, tile_size, self.PATROL_SPEED)
        self.is_chasing = False

    def _choose_next_step(self, player_tile: tuple[int, int], is_walkable_fn):
        # 1. Check direct line-of-sight charge down a clear corridor
        los_dir = self._check_line_of_sight(player_tile, is_walkable_fn)
        if los_dir is not None:
            self.is_chasing = True
            self.current_speed = self.CHASE_SPEED
            self._start_step(los_dir)
            return

        # 2. Check short-range BFS shortest path toward player
        bfs_dir = self._find_bfs_step(player_tile, is_walkable_fn)
        if bfs_dir is not None:
            self.is_chasing = True
            self.current_speed = self.CHASE_SPEED
            self._start_step(bfs_dir)
            return

        # 3. Patrol fallback when player is blocked off or out of range
        self.is_chasing = False
        self.current_speed = self.PATROL_SPEED
        chosen = self._choose_patrol_direction(is_walkable_fn, self.INTERSECTION_TURN_CHANCE)
        if chosen is not None:
            self._start_step(chosen)

    def _check_line_of_sight(self, player_tile: tuple[int, int], is_walkable_fn) -> tuple[int, int] | None:
        """Returns cardinal direction toward player if unobstructed in same row or column."""
        px, py = player_tile
        if px == self.tile_x and py == self.tile_y:
            return None

        if px == self.tile_x:
            dist = abs(py - self.tile_y)
            if dist <= self.LINE_OF_SIGHT_RANGE:
                dy = 1 if py > self.tile_y else -1
                for step in range(1, dist + 1):
                    if not is_walkable_fn(self.tile_x, self.tile_y + dy * step):
                        return None
                return (0, dy)

        elif py == self.tile_y:
            dist = abs(px - self.tile_x)
            if dist <= self.LINE_OF_SIGHT_RANGE:
                dx = 1 if px > self.tile_x else -1
                for step in range(1, dist + 1):
                    if not is_walkable_fn(self.tile_x + dx * step, self.tile_y):
                        return None
                return (dx, 0)

        return None

    def _find_bfs_step(self, player_tile: tuple[int, int], is_walkable_fn) -> tuple[int, int] | None:
        """Runs bounded BFS on the grid to find the first step toward the player."""
        start = (self.tile_x, self.tile_y)
        if start == player_tile:
            return None

        # Quick Manhattan prune before running BFS
        manhattan = abs(player_tile[0] - start[0]) + abs(player_tile[1] - start[1])
        if manhattan > self.PURSUIT_PATH_RANGE:
            return None

        queue: deque[tuple[tuple[int, int], tuple[int, int] | None, int]] = deque([(start, None, 0)])
        visited: set[tuple[int, int]] = {start}

        while queue:
            (cx, cy), first_dir, depth = queue.popleft()
            if depth >= self.PURSUIT_PATH_RANGE:
                continue

            for d in self.CARDINAL_DIRS:
                nx, ny = cx + d[0], cy + d[1]
                if (nx, ny) in visited:
                    continue
                if not is_walkable_fn(nx, ny):
                    continue

                step_dir = first_dir if first_dir is not None else d
                if (nx, ny) == player_tile:
                    return step_dir

                visited.add((nx, ny))
                queue.append(((nx, ny), step_dir, depth + 1))

        return None

    def draw(self, surface: pygame.Surface, off_x: int, off_y: int):
        if self.is_dead:
            return

        hover = math.sin(self.anim_time * 9.0) * 2.0
        cx = int(self.pixel_x + off_x)
        cy = int(self.pixel_y - hover + off_y)

        # Ground Shadow
        shadow_surf = pygame.Surface((14, 5), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 110), (0, 0, 14, 5))
        surface.blit(shadow_surf, (cx - 7, int(self.pixel_y + 5 + off_y)))

        # Chase Crimson Aura Ring
        if self.is_chasing:
            aura_surf = pygame.Surface((24, 24), pygame.SRCALPHA)
            pygame.draw.circle(aura_surf, (230, 50, 70, 95), (12, 12), 11)
            surface.blit(aura_surf, (cx - 12, cy - 12))

        # Jagged Shadow Hood Diamond Body
        pts = [
            (cx, cy - 9),      # Hood tip
            (cx + 8, cy),      # Right shoulder
            (cx + 5, cy + 8),  # Right cloak hem
            (cx, cy + 5),      # Center notch
            (cx - 5, cy + 8),  # Left cloak hem
            (cx - 8, cy),      # Left shoulder
        ]
        border_col = COLOR_RED if self.is_chasing else self.COLOR_CLOAK_BORDER
        pygame.draw.polygon(surface, self.COLOR_CLOAK, pts)
        pygame.draw.polygon(surface, border_col, pts, width=2)

        # Piercing Glowing Eyes
        fx, fy = self.facing
        eye_col = self.COLOR_EYE_CHASE if self.is_chasing else self.COLOR_EYE_PATROL
        eye_y = cy - 1 + fy * 2
        pygame.draw.circle(surface, eye_col, (cx - 3 + fx * 2, eye_y), 2)
        pygame.draw.circle(surface, eye_col, (cx + 3 + fx * 2, eye_y), 2)

        # Alert "!" indicator when actively pursuing player
        if self.is_chasing:
            TextRenderer.draw_text(surface, "!", cx, cy - 22, size=14, color=COLOR_RED, align="center")
