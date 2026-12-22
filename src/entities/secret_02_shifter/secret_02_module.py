"""
Secret Stage 2 entity module: 2x3 hypercube shifter modules and outer containment boundaries.
"""
import pygame

from src.core.constants import INTERNAL_HEIGHT, INTERNAL_WIDTH


class ShifterModule:
    """Individual 2x3 grid module holding an isolated layout of platform blocks."""

    MODULE_WIDTH = 180
    MODULE_HEIGHT = 135
    LERP_SPEED = 18.0

    KEY_LOCAL_X = 90
    KEY_LOCAL_Y = 48
    KEY_RADIUS = 7

    PORTAL_LOCAL_X = 140
    PORTAL_LOCAL_Y = 45
    PORTAL_RADIUS = 16

    def __init__(
        self,
        module_id: int,
        label: str,
        local_solids: list[pygame.Rect],
        has_spikes: bool = False,
        is_exit: bool = False,
        has_key: bool = False,
    ):
        self.module_id = module_id
        self.label = label
        self.local_solids = local_solids
        self.has_spikes = has_spikes
        self.is_exit = is_exit
        self.has_key = has_key
        self.key_collected = False
        self.width = self.MODULE_WIDTH
        self.height = self.MODULE_HEIGHT

        # Smooth position interpolation coordinates
        self.current_x = 0.0
        self.current_y = 0.0
        self.target_x = 0.0
        self.target_y = 0.0

    def set_target(self, tx: float, ty: float, snap: bool = False):
        self.target_x = tx
        self.target_y = ty
        if snap:
            self.current_x = tx
            self.current_y = ty

    def update(self, dt: float):
        factor = min(1.0, self.LERP_SPEED * dt)
        self.current_x += (self.target_x - self.current_x) * factor
        self.current_y += (self.target_y - self.current_y) * factor

    def get_world_solids(self) -> list[pygame.Rect]:
        ox = int(self.current_x)
        oy = int(self.current_y)
        return [r.move(ox, oy) for r in self.local_solids]

    def contains_point(self, px: float, py: float) -> bool:
        return (
            self.current_x <= px <= self.current_x + self.width
            and self.current_y <= py <= self.current_y + self.height
        )

    def get_key_world_pos(self) -> tuple[float, float]:
        return self.current_x + self.KEY_LOCAL_X, self.current_y + self.KEY_LOCAL_Y

    def get_portal_world_pos(self) -> tuple[float, float]:
        return self.current_x + self.PORTAL_LOCAL_X, self.current_y + self.PORTAL_LOCAL_Y


def create_hypercube_modules() -> list[ShifterModule]:
    """Builds the six hypercube modules (A through F) in their initial layout."""
    # Module 0 (A): Spawn module with elevated step
    m0 = ShifterModule(
        0,
        "A",
        [
            pygame.Rect(0, 115, 180, 20),
            pygame.Rect(80, 85, 60, 12),
        ],
    )

    # Module 1 (B): Ascending floating platforms
    m1 = ShifterModule(
        1,
        "B",
        [
            pygame.Rect(15, 95, 50, 12),
            pygame.Rect(75, 65, 50, 12),
            pygame.Rect(130, 40, 45, 12),
        ],
    )

    # Module 2 (C): High elevation walkway with center gap
    m2 = ShifterModule(
        2,
        "C",
        [
            pygame.Rect(0, 40, 60, 12),
            pygame.Rect(90, 80, 70, 12),
            pygame.Rect(120, 115, 60, 20),
        ],
    )

    # Module 3 (D): Spiked pit with floating center platform holding the HYPERCUBE KEY
    m3 = ShifterModule(
        3,
        "D",
        [
            pygame.Rect(0, 115, 40, 20),
            pygame.Rect(140, 115, 40, 20),
            pygame.Rect(45, 70, 90, 12),
        ],
        has_spikes=True,
        has_key=True,
    )

    # Module 4 (E): Dual vertical columns
    m4 = ShifterModule(
        4,
        "E",
        [
            pygame.Rect(20, 50, 40, 85),
            pygame.Rect(110, 50, 40, 85),
        ],
    )

    # Module 5 (F): Exit portal chamber
    m5 = ShifterModule(
        5,
        "F",
        [
            pygame.Rect(0, 115, 80, 20),
            pygame.Rect(90, 75, 90, 60),
        ],
        is_exit=True,
    )

    return [m0, m1, m2, m3, m4, m5]


def build_boundary_solids(
    grid_origin_x: int,
    grid_origin_y: int,
    total_grid_w: int,
) -> list[pygame.Rect]:
    """Builds solid barriers around the top, left, and right of the 2x3 frame."""
    top_ceiling = pygame.Rect(0, 0, INTERNAL_WIDTH, grid_origin_y)
    left_wall = pygame.Rect(0, 0, grid_origin_x, INTERNAL_HEIGHT)
    right_wall_x = grid_origin_x + total_grid_w
    right_wall = pygame.Rect(
        right_wall_x,
        0,
        INTERNAL_WIDTH - right_wall_x,
        INTERNAL_HEIGHT,
    )
    return [top_ceiling, left_wall, right_wall]
