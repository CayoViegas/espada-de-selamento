"""
Tile-based labyrinth map definition and loader for Stage 4 (Citadel of the Forgotten).
Constructs a large multi-zone Castlevania / Mega Man style citadel (112x36 tiles = 2688x864 px):
- Zone 1: Entrance Courtyard (lower-left starting area)
- Zone 2: Bell Tower Shaft (vertical wall-jump & platform ascent)
- Zone 3: Village Rooftops (upper moonlit dash-jump route + Checkpoint 1)
- Zone 4: Hall of the Forgotten & Catacombs (mid/lower labyrinth route + Checkpoint 2)
- Zone 5: East Tower & Boss Antechamber (routes converge + Checkpoint 3)
- Zone 6: Locked 1v1 Boss Chamber (exact 640x360 framed arena for Step 4)

Merges contiguous horizontal solid tiles into optimized collision rectangles for crisp 60 FPS physics.
"""
from dataclasses import dataclass
import pygame


# Tile Constants
TILE_SIZE = 24
MAP_COLS = 112
MAP_ROWS = 36
WORLD_WIDTH = MAP_COLS * TILE_SIZE   # 2688 px
WORLD_HEIGHT = MAP_ROWS * TILE_SIZE  # 864 px

# Boss Chamber Interior Bounds (Cols 87..109, Floor Row 32)
BOSS_SPAWN_X = float(104 * TILE_SIZE)
BOSS_FLOOR_Y = float(32 * TILE_SIZE)
BOSS_ARENA_MIN_X = float(87 * TILE_SIZE + 22)
BOSS_ARENA_MAX_X = float(110 * TILE_SIZE - 22)

TILE_EMPTY = 0
TILE_SOLID = 1
TILE_ONE_WAY = 2
TILE_SPIKE = 3
TILE_BOSS_GATE = 4   # Open doorway until boss fight locks it
TILE_SECRET_WALL = 5 # Cracked Castlevania stone wall breakable by sword slashes


@dataclass
class Checkpoint:
    """Gothic sealing brazier that restores HP and saves respawn coordinates when touched."""
    checkpoint_id: int
    name: str
    tile_x: int
    tile_y: int
    is_active: bool = False

    @property
    def pixel_x(self) -> float:
        return float(self.tile_x * TILE_SIZE + TILE_SIZE // 2)

    @property
    def pixel_y(self) -> float:
        return float((self.tile_y + 1) * TILE_SIZE)

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            self.tile_x * TILE_SIZE - 4,
            self.tile_y * TILE_SIZE - 12,
            TILE_SIZE + 8,
            TILE_SIZE + 12,
        )


@dataclass
class ZoneLabel:
    """Diegetic area banner triggered as the player enters different Citadel regions."""
    name: str
    bounds: pygame.Rect


@dataclass
class CitadelLevelData:
    """Complete compiled geometry and metadata for Stage 4."""
    grid: list[list[int]]
    solids: list[pygame.Rect]
    one_way_platforms: list[pygame.Rect]
    spikes: list[pygame.Rect]
    checkpoints: list[Checkpoint]
    zones: list[ZoneLabel]
    spawn_pos: tuple[float, float]
    boss_trigger_rect: pygame.Rect
    boss_gate_rect: pygame.Rect
    boss_camera_origin: tuple[float, float]
    fourth_seal_pos: tuple[float, float]
    double_jump_relic_pos: tuple[float, float]
    secret_wall_rect: pygame.Rect
    secret_wall_tiles: list[tuple[int, int]]
    secret_alcove_bounds: tuple[int, int, int, int]  # (c1, r1, c2, r2) hidden on minimap until found
    secret_portal_rect: pygame.Rect
    dummy_spawns: list[tuple[float, float]]
    knight_spawns: list[tuple[float, float]]
    wisp_spawns: list[tuple[float, float, float, float]]
    turret_spawns: list[tuple[float, float]]
    candle_spawns: list[tuple[float, float]]


def _set_rect(grid: list[list[int]], c1: int, r1: int, c2: int, r2: int, tile_type: int):
    """Fills inclusive tile range [c1..c2] x [r1..r2] with tile_type."""
    for r in range(max(0, r1), min(MAP_ROWS, r2 + 1)):
        for c in range(max(0, c1), min(MAP_COLS, c2 + 1)):
            grid[r][c] = tile_type


def _merge_horizontal_rects(grid: list[list[int]], target_tile: int, height_px: int = TILE_SIZE, y_offset: int = 0) -> list[pygame.Rect]:
    """Merges contiguous horizontal runs of target_tile into optimized pygame.Rect instances."""
    rects: list[pygame.Rect] = []
    for r in range(MAP_ROWS):
        c = 0
        while c < MAP_COLS:
            if grid[r][c] == target_tile:
                start_c = c
                while c < MAP_COLS and grid[r][c] == target_tile:
                    c += 1
                width = (c - start_c) * TILE_SIZE
                rects.append(pygame.Rect(start_c * TILE_SIZE, r * TILE_SIZE + y_offset, width, height_px))
            else:
                c += 1
    return rects


def build_citadel_level() -> CitadelLevelData:
    """Constructs the sprawling multi-route Gothic Citadel labyrinth."""
    # Start filled with solid castle stone masonry
    grid: list[list[int]] = [[TILE_SOLID for _ in range(MAP_COLS)] for _ in range(MAP_ROWS)]

    # -------------------------------------------------------------------------
    # ZONE 1: ENTRANCE COURTYARD (Cols 2..25, Rows 23..33)
    # -------------------------------------------------------------------------
    _set_rect(grid, 2, 23, 25, 33, TILE_EMPTY)
    # Warm-up one-way platforms (spaced by 2 rows = 48 px for smooth jumps)
    _set_rect(grid, 7, 32, 10, 32, TILE_ONE_WAY)
    _set_rect(grid, 12, 30, 16, 30, TILE_ONE_WAY)
    _set_rect(grid, 18, 28, 22, 28, TILE_ONE_WAY)
    # Upper balcony on left side of courtyard
    _set_rect(grid, 4, 27, 9, 27, TILE_ONE_WAY)
    # Early ground spike pit (jumpable or bypassed via platform above)
    _set_rect(grid, 13, 33, 15, 33, TILE_SPIKE)

    # -------------------------------------------------------------------------
    # ZONE 2: BELL TOWER VERTICAL SHAFT (Cols 26..34, Rows 5..33)
    # -------------------------------------------------------------------------
    _set_rect(grid, 26, 5, 34, 33, TILE_EMPTY)
    # Wide doorway connecting Entrance Courtyard -> Bell Tower
    _set_rect(grid, 24, 28, 27, 33, TILE_EMPTY)

    # Alternating ascent platforms up the Bell Tower (strictly 2-tile / 48px vertical spacing)
    _set_rect(grid, 26, 32, 28, 32, TILE_ONE_WAY)
    _set_rect(grid, 31, 30, 34, 30, TILE_ONE_WAY)
    _set_rect(grid, 26, 28, 29, 28, TILE_ONE_WAY)
    _set_rect(grid, 31, 26, 34, 26, TILE_ONE_WAY)
    _set_rect(grid, 26, 24, 29, 24, TILE_ONE_WAY)
    _set_rect(grid, 31, 22, 34, 22, TILE_ONE_WAY)

    # Wall-Jump Chimney (cols 30..34 between stone pillar at col 29 and shaft wall at col 35)
    _set_rect(grid, 29, 13, 29, 20, TILE_SOLID)
    # Left-side platform bypass next to the chimney (2-tile spacing)
    _set_rect(grid, 26, 20, 28, 20, TILE_ONE_WAY)
    _set_rect(grid, 26, 18, 28, 18, TILE_ONE_WAY)
    _set_rect(grid, 26, 16, 28, 16, TILE_ONE_WAY)
    _set_rect(grid, 26, 14, 28, 14, TILE_ONE_WAY)
    # Landing deck at top of Bell Tower
    _set_rect(grid, 26, 12, 34, 12, TILE_ONE_WAY)
    _set_rect(grid, 28, 10, 32, 10, TILE_ONE_WAY)

    # Classic Castlevania Hidden Secret Chamber behind cracked left wall of Bell Tower top
    _set_rect(grid, 16, 7, 24, 11, TILE_EMPTY)
    _set_rect(grid, 25, 8, 25, 11, TILE_SECRET_WALL)

    # -------------------------------------------------------------------------
    # ZONE 3: VILLAGE ROOFTOPS — UPPER ROUTE (Cols 35..74, Rows 2..15)
    # -------------------------------------------------------------------------
    _set_rect(grid, 35, 2, 74, 15, TILE_EMPTY)
    # Connect Bell Tower top -> Rooftops
    _set_rect(grid, 34, 7, 36, 13, TILE_EMPTY)

    # Rooftop A (solid castle roof + Checkpoint 1)
    _set_rect(grid, 36, 14, 45, 16, TILE_SOLID)
    # Mid-air rescue ledge across gap (cols 46..49)
    _set_rect(grid, 47, 14, 48, 14, TILE_ONE_WAY)

    # Rooftop B (elevated cathedral gable + upper rafters)
    _set_rect(grid, 50, 12, 59, 16, TILE_SOLID)
    _set_rect(grid, 52, 10, 57, 10, TILE_ONE_WAY)
    # High floating secret rafters above the gap (accessible via Dash-Jump from rafters!)
    _set_rect(grid, 43, 8, 48, 8, TILE_ONE_WAY)

    # Dash-Jump Rooftop Chasm (cols 60..64) with stepping-stone spire at col 62
    _set_rect(grid, 62, 14, 62, 16, TILE_SOLID)
    _set_rect(grid, 61, 12, 63, 12, TILE_ONE_WAY)

    # Rooftop C leading into East Tower
    _set_rect(grid, 65, 13, 74, 16, TILE_SOLID)
    _set_rect(grid, 68, 11, 71, 11, TILE_ONE_WAY)
    # Rooftop spike trap on Roof C (jump over or use upper ledge)
    _set_rect(grid, 69, 12, 70, 12, TILE_SPIKE)

    # -------------------------------------------------------------------------
    # ZONE 4A: HALL OF THE FORGOTTEN — MID ROUTE (Cols 35..74, Rows 18..24)
    # -------------------------------------------------------------------------
    _set_rect(grid, 35, 18, 74, 24, TILE_EMPTY)
    # Connect Bell Tower -> Mid Hall
    _set_rect(grid, 34, 20, 36, 24, TILE_EMPTY)
    # Vertical drop shaft connecting Rooftop Gap (cols 46..49) down into Mid Hall
    _set_rect(grid, 46, 15, 49, 18, TILE_EMPTY)
    _set_rect(grid, 46, 17, 49, 17, TILE_ONE_WAY)

    # Mid Hall architecture: stone columns, walkways (2-row spacing), and spike trench
    _set_rect(grid, 44, 18, 44, 21, TILE_SOLID)
    _set_rect(grid, 54, 18, 54, 21, TILE_SOLID)
    _set_rect(grid, 64, 18, 64, 21, TILE_SOLID)

    _set_rect(grid, 38, 23, 42, 23, TILE_ONE_WAY)
    _set_rect(grid, 47, 23, 52, 23, TILE_ONE_WAY)
    _set_rect(grid, 56, 23, 61, 23, TILE_ONE_WAY)
    _set_rect(grid, 46, 21, 50, 21, TILE_ONE_WAY)
    _set_rect(grid, 46, 19, 49, 19, TILE_ONE_WAY)

    # Spike pit on Mid Hall floor (cols 48..51, row 24)
    _set_rect(grid, 48, 24, 51, 24, TILE_SPIKE)

    # -------------------------------------------------------------------------
    # ZONE 4B: LOWER CATACOMBS — LOWER ROUTE (Cols 35..74, Rows 27..33)
    # -------------------------------------------------------------------------
    _set_rect(grid, 35, 27, 74, 33, TILE_EMPTY)
    # Connect Bell Tower -> Lower Catacombs
    _set_rect(grid, 34, 29, 36, 33, TILE_EMPTY)

    # Two vertical stairwells linking Mid Hall <-> Lower Catacombs (2-row spacing)
    _set_rect(grid, 41, 25, 43, 27, TILE_EMPTY)
    _set_rect(grid, 41, 25, 43, 25, TILE_ONE_WAY)
    _set_rect(grid, 41, 28, 43, 28, TILE_ONE_WAY)
    _set_rect(grid, 41, 30, 43, 30, TILE_ONE_WAY)
    _set_rect(grid, 41, 32, 43, 32, TILE_ONE_WAY)

    _set_rect(grid, 66, 25, 68, 27, TILE_EMPTY)
    _set_rect(grid, 66, 25, 68, 25, TILE_ONE_WAY)
    _set_rect(grid, 66, 28, 68, 28, TILE_ONE_WAY)
    _set_rect(grid, 66, 30, 68, 30, TILE_ONE_WAY)
    _set_rect(grid, 66, 32, 68, 32, TILE_ONE_WAY)

    # Catacombs stone steps & spike trench
    _set_rect(grid, 47, 32, 50, 33, TILE_SOLID)
    _set_rect(grid, 58, 33, 61, 33, TILE_SPIKE)
    _set_rect(grid, 57, 32, 62, 32, TILE_ONE_WAY)
    _set_rect(grid, 52, 30, 55, 30, TILE_ONE_WAY)

    # -------------------------------------------------------------------------
    # ZONE 5: EAST TOWER & BOSS ANTECHAMBER (Cols 75..84, Rows 8..33)
    # -------------------------------------------------------------------------
    _set_rect(grid, 75, 8, 84, 33, TILE_EMPTY)
    # Connect Rooftop C, Mid Hall, and Catacombs into East Tower
    _set_rect(grid, 74, 9, 76, 12, TILE_EMPTY)
    _set_rect(grid, 74, 20, 76, 24, TILE_EMPTY)
    _set_rect(grid, 74, 29, 76, 33, TILE_EMPTY)

    # Solid floor deck for the Boss Antechamber (standing row 25, solid at row 26)
    _set_rect(grid, 78, 26, 84, 26, TILE_SOLID)
    # Climbing ledges up from Lower Catacombs (cols 75..77, 2-row spacing)
    _set_rect(grid, 75, 32, 77, 32, TILE_ONE_WAY)
    _set_rect(grid, 75, 30, 77, 30, TILE_ONE_WAY)
    _set_rect(grid, 75, 28, 77, 28, TILE_ONE_WAY)
    _set_rect(grid, 75, 26, 77, 26, TILE_ONE_WAY)
    # Descent ledges from Upper Rooftop C down to Antechamber
    _set_rect(grid, 78, 15, 81, 15, TILE_ONE_WAY)
    _set_rect(grid, 76, 18, 79, 18, TILE_ONE_WAY)
    _set_rect(grid, 79, 21, 82, 21, TILE_ONE_WAY)
    _set_rect(grid, 78, 23, 81, 23, TILE_ONE_WAY)

    # -------------------------------------------------------------------------
    # ZONE 6: BOSS CHAMBER — EXACT 640x360 ARENA (Cols 85..110, Rows 18..32)
    # -------------------------------------------------------------------------
    # Iconic Mega Man / Castlevania entrance doorway (cols 85..86, rows 21..25)
    _set_rect(grid, 85, 21, 86, 25, TILE_EMPTY)
    # Boss Gate tile column at col 85 (open preview in Step 2, locks behind player in Step 4)
    _set_rect(grid, 85, 21, 85, 25, TILE_BOSS_GATE)

    # Boss Chamber interior (rows 19..31 -> ceiling row 18, floor row 32 => 15 rows = 360 px)
    _set_rect(grid, 87, 19, 109, 31, TILE_EMPTY)
    # Entrance step-down platform & two tactical side platforms for the 1v1 duel
    _set_rect(grid, 87, 26, 89, 26, TILE_ONE_WAY)
    _set_rect(grid, 91, 29, 94, 29, TILE_ONE_WAY)
    _set_rect(grid, 102, 29, 105, 29, TILE_ONE_WAY)

    # -------------------------------------------------------------------------
    # COMPILE MERGED COLLISION GEOMETRY
    # -------------------------------------------------------------------------
    solids = _merge_horizontal_rects(grid, TILE_SOLID)
    one_way_platforms = _merge_horizontal_rects(grid, TILE_ONE_WAY, height_px=8)
    # Spikes occupy the lower half of their tile for fair visual hitboxes
    spikes = _merge_horizontal_rects(grid, TILE_SPIKE, height_px=12, y_offset=12)

    checkpoints = [
        Checkpoint(1, "TOCHA DOS TELHADOS", 38, 13),
        Checkpoint(2, "CRIPTA CENTRAL", 55, 33),
        Checkpoint(3, "ANTESSALA DO GUARDIÃO", 80, 25),
    ]

    zones = [
        ZoneLabel("PÁTIO DA ENTRADA", pygame.Rect(2 * TILE_SIZE, 23 * TILE_SIZE, 24 * TILE_SIZE, 11 * TILE_SIZE)),
        ZoneLabel("TORRE DO CAMPANÁRIO", pygame.Rect(26 * TILE_SIZE, 5 * TILE_SIZE, 9 * TILE_SIZE, 29 * TILE_SIZE)),
        ZoneLabel("CÂMARA SECRETA", pygame.Rect(16 * TILE_SIZE, 7 * TILE_SIZE, 9 * TILE_SIZE, 5 * TILE_SIZE)),
        ZoneLabel("TELHADOS DA VILA", pygame.Rect(35 * TILE_SIZE, 2 * TILE_SIZE, 40 * TILE_SIZE, 15 * TILE_SIZE)),
        ZoneLabel("SALÃO DOS ESQUECIDOS", pygame.Rect(35 * TILE_SIZE, 18 * TILE_SIZE, 40 * TILE_SIZE, 8 * TILE_SIZE)),
        ZoneLabel("CATACUMBAS", pygame.Rect(35 * TILE_SIZE, 27 * TILE_SIZE, 40 * TILE_SIZE, 7 * TILE_SIZE)),
        ZoneLabel("TORRE LESTE & ANTESSALA", pygame.Rect(75 * TILE_SIZE, 8 * TILE_SIZE, 10 * TILE_SIZE, 26 * TILE_SIZE)),
        ZoneLabel("CÂMARA DO GUARDIÃO", pygame.Rect(86 * TILE_SIZE, 17 * TILE_SIZE, 25 * TILE_SIZE, 16 * TILE_SIZE)),
    ]

    # Spawn feet resting on row 34 top (y = 34 * 24 = 816)
    spawn_pos = (4 * TILE_SIZE + TILE_SIZE / 2.0, float(34 * TILE_SIZE))

    # Boss trigger zone just past the gate inside the Boss Chamber
    boss_trigger_rect = pygame.Rect(88 * TILE_SIZE, 19 * TILE_SIZE, 3 * TILE_SIZE, 13 * TILE_SIZE)
    boss_gate_rect = pygame.Rect(85 * TILE_SIZE, 21 * TILE_SIZE, TILE_SIZE, 5 * TILE_SIZE)
    boss_camera_origin = (float(85 * TILE_SIZE), float(18 * TILE_SIZE))
    fourth_seal_pos = (float(98 * TILE_SIZE + TILE_SIZE // 2), float(32 * TILE_SIZE - 46))
    # Single unique Double Jump Relic perched on the high floating Rooftop Rafters (cols 43..48, row 8)
    double_jump_relic_pos = (float(46 * TILE_SIZE), float(8 * TILE_SIZE - 18))

    # Breakable Castlevania Secret Wall & Secret Rift Portal (Bell Tower top left wall)
    secret_wall_rect = pygame.Rect(25 * TILE_SIZE, 8 * TILE_SIZE, TILE_SIZE, 4 * TILE_SIZE)
    secret_wall_tiles = [(25, r) for r in range(8, 12)]
    secret_alcove_bounds = (16, 7, 25, 11)
    secret_portal_rect = pygame.Rect(18 * TILE_SIZE - 6, 9 * TILE_SIZE + 8, 36, 64)

    # Boss Chamber now hosts CitadelWarden directly (no training dummy needed)
    dummy_spawns: list[tuple[float, float]] = []

    # Ground Patrol Guards (SkeletonKnights) across Courtyard, Rooftops, Mid Hall, and Catacombs
    knight_spawns = [
        (19 * TILE_SIZE + 12.0, float(34 * TILE_SIZE)),  # Courtyard right
        (43 * TILE_SIZE + 12.0, float(14 * TILE_SIZE)),  # Rooftop A right
        (54 * TILE_SIZE + 12.0, float(12 * TILE_SIZE)),  # Rooftop B
        (66 * TILE_SIZE + 12.0, float(13 * TILE_SIZE)),  # Rooftop C left
        (40 * TILE_SIZE + 12.0, float(25 * TILE_SIZE)),  # Mid Hall west
        (59 * TILE_SIZE + 12.0, float(25 * TILE_SIZE)),  # Mid Hall east
        (40 * TILE_SIZE + 12.0, float(34 * TILE_SIZE)),  # Catacombs west
        (69 * TILE_SIZE + 12.0, float(34 * TILE_SIZE)),  # Catacombs east
    ]

    # Sine-Wave Flying Specters (MedusaWisps): (x, base_y, min_x, max_x)
    wisp_spawns = [
        (31 * TILE_SIZE, 19.5 * TILE_SIZE, 27 * TILE_SIZE, 33.5 * TILE_SIZE),   # Bell Tower shaft
        (62 * TILE_SIZE, 9.0 * TILE_SIZE, 57 * TILE_SIZE, 67 * TILE_SIZE),      # Rooftop chasm
        (54 * TILE_SIZE, 20.5 * TILE_SIZE, 45.5 * TILE_SIZE, 62.5 * TILE_SIZE), # Mid Hall upper air
        (61 * TILE_SIZE, 29.5 * TILE_SIZE, 55 * TILE_SIZE, 67 * TILE_SIZE),     # Catacombs air
    ]

    # Stationary Fireball Pillars (BoneTurrets) perched on tactical ledges
    turret_spawns = [
        (20 * TILE_SIZE + 12.0, float(28 * TILE_SIZE)),  # Courtyard high ledge
        (56 * TILE_SIZE + 12.0, float(10 * TILE_SIZE)),  # Rooftop B rafters
        (69 * TILE_SIZE + 12.0, float(25 * TILE_SIZE)),  # Mid Hall east gate
        (48 * TILE_SIZE + 12.0, float(32 * TILE_SIZE)),  # Catacombs stone dais
    ]

    # Breakable Castlevania Gothic Candles dropping healing HeartPickups
    candle_spawns = [
        (8 * TILE_SIZE + 12.0, float(32 * TILE_SIZE)),   # Courtyard platform
        (22 * TILE_SIZE + 12.0, float(34 * TILE_SIZE)),  # Bell Tower entry
        (32 * TILE_SIZE + 12.0, float(30 * TILE_SIZE)),  # Bell Tower mid ledge
        (43 * TILE_SIZE + 12.0, float(8 * TILE_SIZE)),   # Secret high rafters framing Double Jump Relic
        (72 * TILE_SIZE + 12.0, float(13 * TILE_SIZE)),  # Rooftop C exit
        (49 * TILE_SIZE + 12.0, float(23 * TILE_SIZE)),  # Mid Hall rafters
        (61 * TILE_SIZE + 12.0, float(23 * TILE_SIZE)),  # Mid Hall east ledge
        (53 * TILE_SIZE + 12.0, float(30 * TILE_SIZE)),  # Catacombs mid platform
        (71 * TILE_SIZE + 12.0, float(34 * TILE_SIZE)),  # Catacombs east floor
        (83 * TILE_SIZE + 12.0, float(26 * TILE_SIZE)),  # Boss Antechamber pre-boss candle
        (22 * TILE_SIZE + 12.0, float(12 * TILE_SIZE)),  # Secret Alcove healing candle
    ]

    return CitadelLevelData(
        grid=grid,
        solids=solids,
        one_way_platforms=one_way_platforms,
        spikes=spikes,
        checkpoints=checkpoints,
        zones=zones,
        spawn_pos=spawn_pos,
        boss_trigger_rect=boss_trigger_rect,
        boss_gate_rect=boss_gate_rect,
        boss_camera_origin=boss_camera_origin,
        fourth_seal_pos=fourth_seal_pos,
        double_jump_relic_pos=double_jump_relic_pos,
        secret_wall_rect=secret_wall_rect,
        secret_wall_tiles=secret_wall_tiles,
        secret_alcove_bounds=secret_alcove_bounds,
        secret_portal_rect=secret_portal_rect,
        dummy_spawns=dummy_spawns,
        knight_spawns=knight_spawns,
        wisp_spawns=wisp_spawns,
        turret_spawns=turret_spawns,
        candle_spawns=candle_spawns,
    )
