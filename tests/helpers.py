"""Reusable headless pygame helpers for automated stage and engine tests."""
import os
import pygame


def init_headless_pygame(width: int = 640, height: int = 360) -> pygame.Surface:
    """Initializes pygame-ce with dummy video/audio drivers for headless testing."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

    if not pygame.get_init():
        pygame.init()
    if not pygame.font.get_init():
        pygame.font.init()

    display = pygame.display.get_surface()
    if display is None:
        display = pygame.display.set_mode((width, height))
    return display


def make_surface(width: int = 640, height: int = 360) -> pygame.Surface:
    """Creates an offscreen surface matching the internal retro resolution."""
    init_headless_pygame(width, height)
    return pygame.Surface((width, height))


def key_down(key: int) -> pygame.event.Event:
    """Builds a synthetic KEYDOWN pygame event."""
    return pygame.event.Event(pygame.KEYDOWN, {"key": key})


def key_up(key: int) -> pygame.event.Event:
    """Builds a synthetic KEYUP pygame event."""
    return pygame.event.Event(pygame.KEYUP, {"key": key})


def press_keys(input_manager, *keys: int) -> list[pygame.event.Event]:
    """Feeds KEYDOWN events for one or more keys into InputManager."""
    events = [key_down(key) for key in keys]
    input_manager.process_events(events)
    return events


def release_keys(input_manager, *keys: int) -> list[pygame.event.Event]:
    """Feeds KEYUP events for one or more keys into InputManager."""
    events = [key_up(key) for key in keys]
    input_manager.process_events(events)
    return events


def clear_frame_keys(input_manager) -> None:
    """Advances InputManager by an empty frame, clearing edge-triggered states."""
    input_manager.process_events([])


def step_stage(stage, dt: float = 1.0 / 60.0, ticks: int = 1) -> None:
    """Updates a stage for a fixed number of ticks."""
    for _ in range(ticks):
        stage.update(dt)
