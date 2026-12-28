"""Hand-made climb of the Secret 3 tower, as data (world coordinates, y grows down).

The view is 640x360; the world is six views tall and the boss arena is the top one.
`ROUTE` lists the one-way platforms from bottom to top as (left, top, width): each
is at most 44 px above and 40 px to the side of the one before.
"""
import pygame

VIEW_WIDTH = 640
VIEW_HEIGHT = 360
WORLD_HEIGHT = 6 * VIEW_HEIGHT
THICKNESS = 8

FLOOR = pygame.Rect(0, 2128, VIEW_WIDTH, WORLD_HEIGHT - 2128)
WALLS = (
    pygame.Rect(0, 0, 24, WORLD_HEIGHT),
    pygame.Rect(VIEW_WIDTH - 24, 0, 24, WORLD_HEIGHT),
)
# One-way until the player lands on it; the session then makes it solid.
ARENA_FLOOR = pygame.Rect(24, 320, VIEW_WIDTH - 48, THICKNESS)
START = (60.0, float(FLOOR.top))  # left, feet
ARENA_START = (90.0, float(ARENA_FLOOR.top))

ROUTE = (
    # Lower third: wide platforms, short steps.
    (100, 2088, 144), (240, 2048, 144), (390, 2008, 144), (440, 1968, 144),
    (300, 1928, 144), (150, 1888, 144), (40, 1848, 144), (170, 1808, 144),
    (320, 1768, 144), (450, 1728, 144),
    # Middle: narrower, first flyers and falling debris.
    (340, 1684, 104), (220, 1640, 104), (90, 1596, 104), (40, 1552, 104),
    (170, 1508, 104), (300, 1464, 104), (440, 1420, 104), (500, 1376, 104),
    (390, 1332, 104), (250, 1288, 104), (130, 1244, 104), (230, 1200, 104),
    # Top: small platforms, more of everything.
    (350, 1156, 80), (470, 1112, 80), (520, 1068, 80), (410, 1024, 80),
    (290, 980, 80), (180, 936, 80), (70, 892, 80), (30, 848, 80),
    (130, 804, 80), (250, 760, 80), (370, 716, 80), (490, 672, 80),
    (510, 628, 80), (400, 584, 80), (280, 540, 80), (170, 496, 80),
    (260, 452, 80), (370, 408, 80), (280, 364, 80),
)
PLATFORMS = tuple(pygame.Rect(x, top, width, THICKNESS) for x, top, width in ROUTE)

# Standing enemies: (index in ROUTE, center as a fraction of the platform width).
SENTINELS = (
    (4, 0.2), (8, 0.8),
    (12, 0.2), (16, 0.8), (19, 0.2),
    (25, 0.2), (29, 0.2), (33, 0.8), (37, 0.2),
)

# Flyers: (center x, center y, half range of the patrol, phase in radians).
FLYERS = (
    (320, 1530, 150, 0.0),
    (300, 1310, 170, 2.0),
    (320, 1045, 190, 4.0),
    (260, 870, 150, 1.0),
    (380, 690, 160, 3.0),
    (300, 475, 170, 5.0),
)

DEBRIS_FROM = 1400  # falling debris starts once the camera is above this
DEBRIS_HARDER_FROM = 800  # and comes faster above this
