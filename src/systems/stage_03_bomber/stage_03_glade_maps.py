"""
Forest Glade map configurations and route graph for Stage 3 (Forest of Echoes).
Defines branching forest paths inspired by GBA-era forest clearings:
- entrance: Starting clearing with two signposted routes (Easy Left vs Hard Right).
- easy_1 -> easy_2 -> altar: Longer, gentler 2-glade route with patrol enemies.
- hard_1 -> altar: Shorter, high-danger 1-glade route packed with Echo Stalkers.
- altar: Destination sanctuary clearing (ready for Third Cosmic Seal).
"""
from dataclasses import dataclass
import random


# Grid Dimensions & Tile Identifiers (shared across Stage 3)
GRID_COLS = 13
GRID_ROWS = 13

TILE_FLOOR = 0
TILE_WALL_PERIMETER = 1
TILE_WALL_PILLAR = 2
TILE_BLOCK_TRUNK = 3
TILE_BLOCK_BUSH = 4
TILE_PATH = 5         # Narrow dirt forest trail leading between glades
TILE_ALTAR = 6        # Ancient stone sanctuary altar centerpiece
TILE_SECRET_TREE = 7  # Distinct mystical tree concealing a destructible secret path


@dataclass(frozen=True)
class GladeExit:
    """Represents a narrow forest path connecting one glade perimeter to another."""
    tile_x: int
    tile_y: int
    direction: str          # "north", "south", "west", "east"
    target_glade_id: str
    target_spawn_x: int
    target_spawn_y: int
    requires_clear: bool = True
    label: str = ""
    label_color_key: str = "gold"  # "green", "red", "gold", "purple"
    is_secret: bool = False
    is_lobby_warp: bool = False


@dataclass(frozen=True)
class GladeConfig:
    """Static blueprint for a single forest glade."""
    glade_id: str
    title: str
    subtitle: str
    route_tag: str          # "INÍCIO", "FÁCIL 1/2", "FÁCIL 2/2", "DIFÍCIL 1/1", "ALTAR"
    map_seed: int
    block_density: float
    powerup_drop_chance: float
    default_spawn: tuple[int, int]
    exits: tuple[GladeExit, ...]
    patrol_spawns: tuple[tuple[int, int], ...]
    stalker_spawns: tuple[tuple[int, int], ...]
    has_pillars: bool = True
    is_altar: bool = False
    is_hub: bool = False


def get_forest_glades() -> dict[str, GladeConfig]:
    """Returns the complete branching graph of glades for Stage 3."""
    return {
        "entrance": GladeConfig(
            glade_id="entrance",
            title="CLAREIRA DA ENTRADA",
            subtitle="Escolha sua rota pela Floresta dos Ecos",
            route_tag="BIFURCAÇÃO",
            map_seed=101,
            block_density=0.0,
            powerup_drop_chance=0.60,
            default_spawn=(6, 10),
            exits=(
                GladeExit(
                    tile_x=0,
                    tile_y=6,
                    direction="west",
                    target_glade_id="easy_1",
                    target_spawn_x=11,
                    target_spawn_y=6,
                    requires_clear=False,
                    label="◄ FÁCIL (2 Fases)",
                    label_color_key="green",
                ),
                GladeExit(
                    tile_x=12,
                    tile_y=6,
                    direction="east",
                    target_glade_id="hard_1",
                    target_spawn_x=1,
                    target_spawn_y=6,
                    requires_clear=False,
                    label="DIFÍCIL (1 Fase) ►",
                    label_color_key="red",
                ),
            ),
            patrol_spawns=(),
            stalker_spawns=(),
            has_pillars=False,
            is_hub=True,
        ),
        "easy_1": GladeConfig(
            glade_id="easy_1",
            title="TRILHA SERENA",
            subtitle="Rota Fácil (1/2) - Floresta Aberta",
            route_tag="FÁCIL 1/2",
            map_seed=201,
            block_density=0.42,
            powerup_drop_chance=0.50,
            default_spawn=(11, 6),
            exits=(
                GladeExit(
                    tile_x=12,
                    tile_y=6,
                    direction="east",
                    target_glade_id="entrance",
                    target_spawn_x=1,
                    target_spawn_y=6,
                    requires_clear=False,
                    label="Voltar ►",
                    label_color_key="gold",
                ),
                GladeExit(
                    tile_x=6,
                    tile_y=0,
                    direction="north",
                    target_glade_id="easy_2",
                    target_spawn_x=6,
                    target_spawn_y=11,
                    requires_clear=True,
                    label="▲ Bosque Antigo",
                    label_color_key="green",
                ),
            ),
            patrol_spawns=((1, 1), (1, 11), (5, 3)),
            stalker_spawns=(),
            has_pillars=True,
        ),
        "easy_2": GladeConfig(
            glade_id="easy_2",
            title="BOSQUE ANTIGO",
            subtitle="Rota Fácil (2/2) - Quase no Altar",
            route_tag="FÁCIL 2/2",
            map_seed=202,
            block_density=0.50,
            powerup_drop_chance=0.45,
            default_spawn=(6, 11),
            exits=(
                GladeExit(
                    tile_x=6,
                    tile_y=12,
                    direction="south",
                    target_glade_id="easy_1",
                    target_spawn_x=6,
                    target_spawn_y=1,
                    requires_clear=False,
                    label="▼ Voltar",
                    label_color_key="gold",
                ),
                GladeExit(
                    tile_x=6,
                    tile_y=0,
                    direction="north",
                    target_glade_id="altar",
                    target_spawn_x=6,
                    target_spawn_y=11,
                    requires_clear=True,
                    label="▲ Altar Final",
                    label_color_key="gold",
                ),
            ),
            patrol_spawns=((1, 1), (11, 1), (3, 5)),
            stalker_spawns=((9, 3),),
            has_pillars=True,
        ),
        "hard_1": GladeConfig(
            glade_id="hard_1",
            title="COVIL DOS ECOS",
            subtitle="Rota Difícil (1/1) - Alta Ameaça",
            route_tag="DIFÍCIL 1/1",
            map_seed=301,
            block_density=0.66,
            powerup_drop_chance=0.35,
            default_spawn=(1, 6),
            exits=(
                GladeExit(
                    tile_x=0,
                    tile_y=6,
                    direction="west",
                    target_glade_id="entrance",
                    target_spawn_x=11,
                    target_spawn_y=6,
                    requires_clear=False,
                    label="◄ Voltar",
                    label_color_key="gold",
                ),
                GladeExit(
                    tile_x=6,
                    tile_y=0,
                    direction="north",
                    target_glade_id="altar",
                    target_spawn_x=6,
                    target_spawn_y=11,
                    requires_clear=True,
                    label="▲ Altar Final",
                    label_color_key="gold",
                ),
                GladeExit(
                    tile_x=12,
                    tile_y=6,
                    direction="east",
                    target_glade_id="lobby",
                    target_spawn_x=0,
                    target_spawn_y=0,
                    requires_clear=False,
                    label="SECRETO ►",
                    label_color_key="purple",
                    is_secret=True,
                    is_lobby_warp=True,
                ),
            ),
            patrol_spawns=((7, 1),),
            stalker_spawns=((11, 1), (11, 11), (9, 5), (7, 9)),
            has_pillars=True,
        ),
        "altar": GladeConfig(
            glade_id="altar",
            title="ALTAR DA FLORESTA",
            subtitle="Santuário do Terceiro Selo Cósmico",
            route_tag="ALTAR FINAL",
            map_seed=401,
            block_density=0.0,
            powerup_drop_chance=0.0,
            default_spawn=(6, 11),
            exits=(
                GladeExit(
                    tile_x=6,
                    tile_y=12,
                    direction="south",
                    target_glade_id="entrance",
                    target_spawn_x=6,
                    target_spawn_y=10,
                    requires_clear=False,
                    label="▼ Início",
                    label_color_key="gold",
                ),
            ),
            patrol_spawns=(),
            stalker_spawns=(),
            has_pillars=False,
            is_altar=True,
        ),
    }


def _get_inward_tiles(ex: GladeExit) -> list[tuple[int, int]]:
    """Returns the two tiles immediately inside an exit doorway so corridors remain unobstructed."""
    if ex.direction == "north":
        return [(ex.tile_x, 1), (ex.tile_x, 2)]
    if ex.direction == "south":
        return [(ex.tile_x, GRID_ROWS - 2), (ex.tile_x, GRID_ROWS - 3)]
    if ex.direction == "west":
        return [(1, ex.tile_y), (2, ex.tile_y)]
    if ex.direction == "east":
        return [(GRID_COLS - 2, ex.tile_y), (GRID_COLS - 3, ex.tile_y)]
    return []


def build_glade_grid(config: GladeConfig) -> list[list[int]]:
    """Generates the 13x13 tile grid for the given GladeConfig using isolated RNG."""
    rng = random.Random(config.map_seed)

    # Collect tiles that must remain open (doorway corridors & spawn pockets)
    protected_floor: set[tuple[int, int]] = set()
    doorway_tiles: set[tuple[int, int]] = set()
    secret_tree_tiles: set[tuple[int, int]] = set()

    for ex in config.exits:
        if ex.is_secret:
            secret_tree_tiles.add((ex.tile_x, ex.tile_y))
            continue

        doorway_tiles.add((ex.tile_x, ex.tile_y))
        for tx, ty in _get_inward_tiles(ex):
            protected_floor.add((tx, ty))
            # Also open perpendicular flank at the first step inside for smooth movement
            if ex.direction in ("north", "south"):
                protected_floor.add((tx - 1, ty))
                protected_floor.add((tx + 1, ty))
            else:
                protected_floor.add((tx, ty - 1))
                protected_floor.add((tx, ty + 1))

    sx, sy = config.default_spawn
    protected_floor.add((sx, sy))
    for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        nx, ny = sx + dx, sy + dy
        if 1 <= nx < GRID_COLS - 1 and 1 <= ny < GRID_ROWS - 1:
            protected_floor.add((nx, ny))

    # Build base grid
    grid: list[list[int]] = []
    for r in range(GRID_ROWS):
        row: list[int] = []
        for c in range(GRID_COLS):
            is_perimeter = (r == 0 or r == GRID_ROWS - 1 or c == 0 or c == GRID_COLS - 1)

            if (c, r) in secret_tree_tiles:
                row.append(TILE_SECRET_TREE)
            elif (c, r) in doorway_tiles:
                row.append(TILE_PATH)
            elif is_perimeter:
                row.append(TILE_WALL_PERIMETER)
            elif config.has_pillars and (r % 2 == 0 and c % 2 == 0) and (c, r) not in protected_floor:
                row.append(TILE_WALL_PILLAR)
            elif (c, r) in protected_floor:
                row.append(TILE_FLOOR)
            else:
                if config.block_density > 0.0 and rng.random() < config.block_density:
                    block_type = TILE_BLOCK_TRUNK if rng.random() < 0.50 else TILE_BLOCK_BUSH
                    row.append(block_type)
                else:
                    row.append(TILE_FLOOR)
        grid.append(row)

    # Special handcrafted decorations for Hub and Altar glades
    if config.is_hub:
        # Place a small cluster of practice trunks/bushes near the top center so player can warm up
        practice_blocks = [
            (4, 3, TILE_BLOCK_BUSH),
            (5, 2, TILE_BLOCK_TRUNK),
            (6, 2, TILE_BLOCK_BUSH),
            (7, 2, TILE_BLOCK_TRUNK),
            (8, 3, TILE_BLOCK_BUSH),
        ]
        for bx, by, btype in practice_blocks:
            grid[by][bx] = btype

        # Carve dirt trail across the horizontal fork (y = 6) and vertical entrance spine (x = 6)
        for c in range(1, GRID_COLS - 1):
            if grid[6][c] == TILE_FLOOR:
                grid[6][c] = TILE_PATH
        for r in range(6, GRID_ROWS - 1):
            if grid[r][6] == TILE_FLOOR:
                grid[r][6] = TILE_PATH

    elif config.is_altar:
        # Sacred forest stone altar centerpiece and ceremonial pillars
        grid[5][6] = TILE_ALTAR
        for pr, pc in [(3, 4), (3, 8), (7, 4), (7, 8)]:
            grid[pr][pc] = TILE_WALL_PILLAR
        for r in range(6, GRID_ROWS - 1):
            grid[r][6] = TILE_PATH

    # Guarantee open movement pockets for every enemy spawn
    all_enemy_spawns = list(config.patrol_spawns) + list(config.stalker_spawns)
    for ex, ey in all_enemy_spawns:
        grid[ey][ex] = TILE_FLOOR
        for dx, dy in [(-1, 0), (0, -1), (1, 0), (0, 1)]:
            nx, ny = ex + dx, ey + dy
            if 1 <= nx < GRID_COLS - 1 and 1 <= ny < GRID_ROWS - 1:
                if grid[ny][nx] not in (TILE_WALL_PERIMETER, TILE_WALL_PILLAR, TILE_ALTAR):
                    grid[ny][nx] = TILE_FLOOR
                    break

    return grid
