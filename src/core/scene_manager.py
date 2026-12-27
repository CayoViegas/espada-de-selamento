"""
Scene Manager and Finite State Machine (FSM).
Controls transitions with smooth visual fades and strictly isolates stage modules.
"""
import pygame
from src.core.constants import INTERNAL_WIDTH, INTERNAL_HEIGHT
from src.shared.render import gfx

class SceneManager:
    STATE_ACTIVE = 0
    STATE_FADING_OUT = 1
    STATE_FADING_IN = 2

    FADE_SPEED = 600.0  # Alpha units per second
    MAX_ALPHA = 255.0
    MIN_ALPHA = 0.0

    def __init__(self, game_state, input_manager):
        self.game_state = game_state
        self.input_manager = input_manager
        self.stages = {}
        self.current_stage = None
        self.current_stage_id = None
        self.target_stage_id = None

        # Transition state
        self.transition_state = self.STATE_ACTIVE
        self.fade_alpha = self.MIN_ALPHA
        self.fade_surface = None  # built on demand to match the draw target

    def register_stage(self, stage_id: str, stage_class):
        """Registers a stage class under a unique identifier."""
        self.stages[stage_id] = stage_class

    def switch_to(self, stage_id: str, immediate: bool = False):
        """Initiates a smooth fade transition to the target stage."""
        if stage_id not in self.stages:
            print(f"[SceneManager] Warning: Stage '{stage_id}' is not registered.")
            return

        if immediate or self.current_stage is None:
            self._load_stage(stage_id)
            self.transition_state = self.STATE_ACTIVE
            self.fade_alpha = self.MIN_ALPHA
        else:
            self.target_stage_id = stage_id
            self.transition_state = self.STATE_FADING_OUT

    def _load_stage(self, stage_id: str):
        prev_id = self.current_stage_id
        if self.current_stage:
            self.current_stage.exit()

        stage_class = self.stages[stage_id]
        self.current_stage = stage_class(self, self.game_state, self.input_manager)
        self.current_stage_id = stage_id
        self.game_state.last_stage_id = stage_id
        self.current_stage.enter(prev_id)

    def handle_event(self, event: pygame.event.Event):
        if self.current_stage and self.transition_state != self.STATE_FADING_OUT:
            self.current_stage.handle_event(event)

    def update(self, dt: float):
        # Update active stage
        if self.current_stage and self.transition_state != self.STATE_FADING_OUT:
            self.current_stage.update(dt)

        # Handle fade transition logic
        if self.transition_state == self.STATE_FADING_OUT:
            self.fade_alpha += self.FADE_SPEED * dt
            if self.fade_alpha >= self.MAX_ALPHA:
                self.fade_alpha = self.MAX_ALPHA
                self._load_stage(self.target_stage_id)
                self.transition_state = self.STATE_FADING_IN

        elif self.transition_state == self.STATE_FADING_IN:
            self.fade_alpha -= self.FADE_SPEED * dt
            if self.fade_alpha <= self.MIN_ALPHA:
                self.fade_alpha = self.MIN_ALPHA
                self.transition_state = self.STATE_ACTIVE

    def draw(self, surface: pygame.Surface):
        if self.current_stage:
            self.current_stage.draw(surface)

        # Draw fade overlay if transitioning
        if self.fade_alpha > self.MIN_ALPHA:
            if self.fade_surface is None or gfx.scale_of(self.fade_surface) != gfx.scale_of(surface):
                self.fade_surface = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT))
                self.fade_surface.fill((0, 0, 0))
            self.fade_surface.set_alpha(int(self.fade_alpha))
            surface.blit(self.fade_surface, (0, 0))
