"""
Grid items and combat effects for Stage 3 (Forest of Echoes - Bomberman Maze).
Provides LightRune (timed rune bomb), ExplosionFlame (cross blast), and PowerUp pickups.
"""
import random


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
