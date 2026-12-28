"""
Procedural Room Generator for Stage 1 (The City of Whispers).
Uses pre-authored modular templates with procedural obstacle variations
and scaled enemy budgets across 5 progressive dungeon rooms.
"""
import pygame
from src.core.constants import INTERNAL_WIDTH, INTERNAL_HEIGHT
from src.entities.stage_01_sword.stage_01_objects import BreakablePot, SecretWell
from src.entities.stage_01_sword.stage_01_enemies import (
    BaseEnemy,
    ChaserEnemy,
    SpitterEnemy,
)


class RoomData:
    """Represents a generated dungeon room with obstacles, enemies, and an exit door."""

    def __init__(
        self,
        room_index: int,
        solids: list[pygame.Rect],
        pots: list[BreakablePot],
        enemies: list[BaseEnemy],
        door_rect: pygame.Rect,
        is_final_room: bool = False,
        well: SecretWell | None = None,
    ):
        self.room_index = room_index
        self.solids = solids
        self.pots = pots
        self.enemies = enemies
        self.door_rect = door_rect
        self.is_final_room = is_final_room
        self.well = well
        self.is_door_open = is_final_room  # Final room door/altar is open immediately


class RoomGenerator:
    """Generates a 5-room progressive dungeon run."""

    TOTAL_ROOMS = 5
    ARENA_MARGIN_X = 50
    ARENA_MARGIN_Y = 40
    DOOR_WIDTH = 48
    DOOR_HEIGHT = 16

    @classmethod
    def get_perimeter_walls(cls) -> list[pygame.Rect]:
        """Creates the 4 outer boundary walls enclosing the room."""
        top_wall = pygame.Rect(0, 0, INTERNAL_WIDTH, cls.ARENA_MARGIN_Y)
        bottom_wall = pygame.Rect(0, INTERNAL_HEIGHT - cls.ARENA_MARGIN_Y, INTERNAL_WIDTH, cls.ARENA_MARGIN_Y)
        left_wall = pygame.Rect(0, 0, cls.ARENA_MARGIN_X, INTERNAL_HEIGHT)
        right_wall = pygame.Rect(INTERNAL_WIDTH - cls.ARENA_MARGIN_X, 0, cls.ARENA_MARGIN_X, INTERNAL_HEIGHT)
        return [top_wall, bottom_wall, left_wall, right_wall]

    @classmethod
    def get_north_door_rect(cls) -> pygame.Rect:
        """Exit door located at the center of the top (North) wall."""
        door_x = (INTERNAL_WIDTH - cls.DOOR_WIDTH) // 2
        door_y = cls.ARENA_MARGIN_Y - cls.DOOR_HEIGHT + 4
        return pygame.Rect(door_x, door_y, cls.DOOR_WIDTH, cls.DOOR_HEIGHT + 6)

    @classmethod
    def generate_dungeon(cls) -> list[RoomData]:
        """Generates all 5 rooms for a full dungeon run."""
        rooms: list[RoomData] = []
        for i in range(cls.TOTAL_ROOMS):
            rooms.append(cls._generate_room(i))
        return rooms

    @classmethod
    def _generate_room(cls, index: int) -> RoomData:
        perimeter = cls.get_perimeter_walls()
        door_rect = cls.get_north_door_rect()

        if index == 0:
            # Room 1: Entrance / Warmup
            pillars = [
                pygame.Rect(200, 120, 32, 32),
                pygame.Rect(408, 120, 32, 32),
            ]
            pots = [
                BreakablePot(120, 100),
                BreakablePot(145, 100),
                BreakablePot(480, 220),
                BreakablePot(505, 220),
            ]
            enemies: list[BaseEnemy] = [
                ChaserEnemy(320, 130),
                ChaserEnemy(450, 200),
            ]
            # Southernmost spot of the room, against the wall.
            well = SecretWell(INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - cls.ARENA_MARGIN_Y)
            return RoomData(index, perimeter + pillars, pots, enemies, door_rect, is_final_room=False, well=well)

        elif index == 1:
            # Room 2: Four-Pillar Tactical Arena
            # Pillars at: (180, 95), (424, 95), (180, 215), (424, 215)
            # Enemies spawned in upper/side lanes with large clearance from player entrance
            pillars = [
                pygame.Rect(180, 95, 36, 40),
                pygame.Rect(424, 95, 36, 40),
                pygame.Rect(180, 215, 36, 40),
                pygame.Rect(424, 215, 36, 40),
            ]
            pots = [
                BreakablePot(310, 160),
                BreakablePot(310, 190),
            ]
            enemies = [
                ChaserEnemy(310, 105),  # Centered between top pillars (dist > 180px)
                ChaserEnemy(130, 160),  # Far left lane (dist > 220px)
                SpitterEnemy(495, 120),  # Upper right side clear of pillars (dist > 240px)
            ]
            return RoomData(index, perimeter + pillars, pots, enemies, door_rect, is_final_room=False)

        elif index == 2:
            # Room 3: Center Blockade & Sniper Den
            # Central stone wall separating the room; 2 Spitters + 1 Chaser
            # All enemies positioned on northern side (y <= 100), giving player full reaction buffer
            pillars = [
                pygame.Rect(280, 130, 80, 40),
                pygame.Rect(140, 160, 30, 30),
                pygame.Rect(470, 160, 30, 30),
            ]
            pots = [
                BreakablePot(250, 135),
                BreakablePot(365, 135),
                BreakablePot(140, 200),
                BreakablePot(470, 200),
            ]
            enemies = [
                ChaserEnemy(320, 85),   # Deep top center behind central wall (dist > 200px)
                SpitterEnemy(190, 100),  # Top left flank (dist > 220px)
                SpitterEnemy(450, 100),  # Top right flank (dist > 220px)
            ]
            return RoomData(index, perimeter + pillars, pots, enemies, door_rect, is_final_room=False)

        elif index == 3:
            # Room 4: The Gauntlet / Ambush
            # 4 Vertical barrier pillars forming a cross arena
            # All enemies placed in northern half (y <= 140), safe entrance zone at south
            pillars = [
                pygame.Rect(210, 90, 30, 60),
                pygame.Rect(400, 90, 30, 60),
                pygame.Rect(210, 200, 30, 60),
                pygame.Rect(400, 200, 30, 60),
            ]
            pots = [
                BreakablePot(305, 95),
                BreakablePot(330, 95),
                BreakablePot(305, 230),
                BreakablePot(330, 230),
            ]
            enemies = [
                ChaserEnemy(140, 140),  # Left open lane (dist > 230px)
                ChaserEnemy(320, 130),  # Upper center arena ring (dist > 160px)
                ChaserEnemy(490, 140),  # Right open lane (dist > 225px)
                SpitterEnemy(230, 75),  # Upper-left alcove (dist > 230px)
                SpitterEnemy(410, 75),  # Upper-right alcove (dist > 230px)
            ]
            return RoomData(index, perimeter + pillars, pots, enemies, door_rect, is_final_room=False)

        else:
            # Room 5: The Sanctuary of the First Seal
            pillars = [
                pygame.Rect(160, 110, 32, 60),
                pygame.Rect(448, 110, 32, 60),
                pygame.Rect(200, 210, 32, 40),
                pygame.Rect(408, 210, 32, 40),
            ]
            pots = [
                BreakablePot(160, 80),
                BreakablePot(458, 80),
            ]
            enemies = []
            return RoomData(index, perimeter + pillars, pots, enemies, door_rect, is_final_room=True)
