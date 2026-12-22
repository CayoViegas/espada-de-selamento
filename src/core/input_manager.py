"""
Unified Input Manager for keyboard and gamepad inputs.
Allows querying abstract logical actions (pressed, held, released) and axis vectors.
"""
import pygame

class InputManager:
    def __init__(self):
        # Mapping logical actions to pygame key codes
        self.key_bindings: dict[str, list[int]] = {
            "UP": [pygame.K_w, pygame.K_UP],
            "DOWN": [pygame.K_s, pygame.K_DOWN],
            "LEFT": [pygame.K_a, pygame.K_LEFT],
            "RIGHT": [pygame.K_d, pygame.K_RIGHT],
            "ATTACK": [pygame.K_x, pygame.K_j, pygame.K_SPACE],
            "PARRY": [pygame.K_z, pygame.K_e, pygame.K_LSHIFT, pygame.K_k],
            "INTERACT": [pygame.K_e, pygame.K_RETURN, pygame.K_SPACE],
            "JUMP": [pygame.K_SPACE, pygame.K_w, pygame.K_k, pygame.K_UP],
            "SHIFT_MODE": [pygame.K_TAB, pygame.K_LSHIFT, pygame.K_RSHIFT],
            "MENU": [pygame.K_ESCAPE],
            "RESET": [pygame.K_r],
        }

        self.current_keys: set[int] = set()
        self.previous_keys: set[int] = set()
        self.just_pressed_keys: set[int] = set()
        self.just_released_keys: set[int] = set()

    def process_events(self, events: list[pygame.event.Event]):
        """Updates key state sets for the current frame."""
        self.just_pressed_keys.clear()
        self.just_released_keys.clear()

        for event in events:
            if event.type == pygame.KEYDOWN:
                self.just_pressed_keys.add(event.key)
                self.current_keys.add(event.key)
            elif event.type == pygame.KEYUP:
                self.just_released_keys.add(event.key)
                self.current_keys.discard(event.key)

    def is_held(self, action: str) -> bool:
        """Returns True if any key bound to the action is currently pressed down."""
        keys = self.key_bindings.get(action, [])
        return any(k in self.current_keys for k in keys)

    def just_pressed(self, action: str) -> bool:
        """Returns True only on the frame the key was initially pressed."""
        keys = self.key_bindings.get(action, [])
        return any(k in self.just_pressed_keys for k in keys)

    def just_released(self, action: str) -> bool:
        """Returns True only on the frame the key was released."""
        keys = self.key_bindings.get(action, [])
        return any(k in self.just_released_keys for k in keys)

    def get_axis(self) -> tuple[int, int]:
        """Returns digital axis (dx, dy) in range [-1, 0, 1]."""
        dx = 0
        dy = 0
        if self.is_held("LEFT"):
            dx -= 1
        if self.is_held("RIGHT"):
            dx += 1
        if self.is_held("UP"):
            dy -= 1
        if self.is_held("DOWN"):
            dy += 1
        return dx, dy
