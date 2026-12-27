"""
Global game constants for The Sealing Sword.
Defines internal retro resolution, display settings, and the base color palette.
"""

# Logical resolution (16:9 widescreen) used by all game coordinates
INTERNAL_WIDTH = 640
INTERNAL_HEIGHT = 360
# Physical pixels per logical unit on the engine canvas (1280x720)
RENDER_SCALE = 2

# Default window settings
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
FPS = 60

# Window Title
WINDOW_TITLE = "The Sealing Sword - Tech Demo Suite"

# Base Palette
COLOR_BLACK = (10, 10, 15)
COLOR_WHITE = (245, 245, 250)
COLOR_DARK_GRAY = (35, 38, 50)
COLOR_MID_GRAY = (80, 85, 105)
COLOR_LIGHT_GRAY = (160, 165, 185)

# Accent Colors
COLOR_GOLD = (240, 195, 60)
COLOR_PURPLE = (130, 60, 210)
COLOR_DEEP_PURPLE = (50, 25, 85)
COLOR_CYAN = (60, 200, 220)
COLOR_RED = (230, 60, 70)
COLOR_PINK = (255, 150, 160)
COLOR_GREEN = (60, 210, 110)
COLOR_BLUE = (60, 120, 240)
COLOR_ORANGE = (240, 130, 40)
