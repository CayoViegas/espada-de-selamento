"""
Base Stage interface for all game levels and scenes.
Enforces modularity and complete decoupling across distinct game modes.
"""
from abc import ABC, abstractmethod
import pygame

class BaseStage(ABC):
    def __init__(self, scene_manager, game_state, input_manager):
        self.scene_manager = scene_manager
        self.game_state = game_state
        self.input_manager = input_manager

    def enter(self, previous_stage_id: str | None = None):
        """Called when this stage becomes active."""
        pass

    def exit(self):
        """Called when this stage is being exited or unloaded."""
        pass

    @abstractmethod
    def handle_event(self, event: pygame.event.Event):
        """Processes raw pygame events when needed."""
        pass

    @abstractmethod
    def update(self, dt: float):
        """Updates game stage logic. dt is delta time in seconds."""
        pass

    @abstractmethod
    def draw(self, surface: pygame.Surface):
        """Renders the stage onto the virtual surface using logical 640x360 coordinates."""
        pass
