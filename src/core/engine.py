"""
Main engine loop for The Sealing Sword.
Manages window creation, 60 FPS tick control, pixel-perfect aspect ratio scaling,
and delegates updates to SceneManager.
"""
import sys
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    RENDER_SCALE,
    FPS,
    WINDOW_TITLE,
    COLOR_BLACK,
)
from src.core.input_manager import InputManager
from src.core.scene_manager import SceneManager
from src.states.game_state import GameState
from src.shared.render import Canvas

# Stage registrations
from src.scenes.lobby.lobby_stage import LobbyStage
from src.scenes.stage_01_sword.stage_01_scene import Stage01Sword
from src.scenes.stage_02_timing.stage_02_scene import Stage02Timing
from src.scenes.stage_03_bomber.stage_03_scene import Stage03Bomber
from src.scenes.stage_04_castlevania.stage_04_scene import Stage04Castlevania
from src.scenes.stage_05_pong.stage_05_scene import Stage05Pong
from src.scenes.stage_06_tower_defense.stage_06_scene import Stage06TowerDefense
from src.scenes.stage_07_void_cave.stage_07_scene import Stage07VoidCave
from src.scenes.secret_01_sewers.secret_01_scene import Secret01Sewers
from src.scenes.secret_02_shifter.secret_02_scene import Secret02Shifter
from src.scenes.secret_03_tower.secret_03_scene import Secret03Tower


class Engine:
    MAX_DELTA_TIME = 0.05  # Prevent spiral of death on lag spikes

    def __init__(self):
        pygame.init()
        pygame.font.init()

        # Create window
        self.window = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
        pygame.display.set_caption(WINDOW_TITLE)

        # Internal canvas: 640x360 logical coordinates rasterized at 1280x720
        self.internal_surface = Canvas((INTERNAL_WIDTH, INTERNAL_HEIGHT), RENDER_SCALE)

        self.clock = pygame.time.Clock()
        self.is_running = True

        # Core Services
        self.input_manager = InputManager()
        self.game_state = GameState()
        self.scene_manager = SceneManager(self.game_state, self.input_manager)

        # Register stages in the state machine
        self.scene_manager.register_stage("lobby", LobbyStage)
        self.scene_manager.register_stage("stage_01", Stage01Sword)
        self.scene_manager.register_stage("stage_02", Stage02Timing)
        self.scene_manager.register_stage("stage_03", Stage03Bomber)
        self.scene_manager.register_stage("stage_04", Stage04Castlevania)
        self.scene_manager.register_stage("stage_05", Stage05Pong)
        self.scene_manager.register_stage("stage_06", Stage06TowerDefense)
        self.scene_manager.register_stage("stage_07", Stage07VoidCave)
        self.scene_manager.register_stage("secret_01", Secret01Sewers)
        self.scene_manager.register_stage("secret_02", Secret02Shifter)
        self.scene_manager.register_stage("secret_03", Secret03Tower)

        # Start directly in the top-down lobby
        self.scene_manager.switch_to("lobby", immediate=True)

    def run(self):
        """Main game loop."""
        while self.is_running:
            raw_dt = self.clock.tick(FPS) / 1000.0
            dt = min(raw_dt, self.MAX_DELTA_TIME)

            events = pygame.event.get()
            for event in events:
                if event.type == pygame.QUIT:
                    self.is_running = False
                elif event.type == pygame.VIDEORESIZE:
                    self.window = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)

                self.scene_manager.handle_event(event)

            # Process input events
            self.input_manager.process_events(events)

            # Update active scene
            self.scene_manager.update(dt)

            # Render onto internal surface
            self.internal_surface.fill(COLOR_BLACK)
            self.scene_manager.draw(self.internal_surface)

            # Project internal surface to window maintaining aspect ratio
            self._render_to_window()

            pygame.display.flip()

        pygame.quit()
        sys.exit()

    def _render_to_window(self):
        """Scale internal surface to window preserving aspect ratio and centering with letterboxing."""
        win_w, win_h = self.window.get_size()
        scale = min(win_w / INTERNAL_WIDTH, win_h / INTERNAL_HEIGHT)
        scaled_w = int(INTERNAL_WIDTH * scale)
        scaled_h = int(INTERNAL_HEIGHT * scale)

        offset_x = (win_w - scaled_w) // 2
        offset_y = (win_h - scaled_h) // 2

        scaled_surf = pygame.transform.scale(self.internal_surface.surface, (scaled_w, scaled_h))

        self.window.fill(COLOR_BLACK)
        self.window.blit(scaled_surf, (offset_x, offset_y))
