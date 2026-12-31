"""
SECRET STAGE 3: inside the tower - a climb with the sword and the colossus at the top.
Reads its own keys, feeds the fixed-step session and turns its events into effects.
"""
import random

import pygame

from src.core.base_stage import BaseStage
from src.entities.secret_03_tower import Commands
from src.scenes.secret_03_tower.secret_03_renderer import TowerRenderer
from src.shared.fx.effects import ParticleEmitter, ScreenShake
from src.systems.secret_03_tower import DT
from src.systems.secret_03_tower.secret_03_session import Session

LEFT_KEYS = {pygame.K_a, pygame.K_LEFT}
RIGHT_KEYS = {pygame.K_d, pygame.K_RIGHT}
UP_KEYS = {pygame.K_w, pygame.K_UP}
DOWN_KEYS = {pygame.K_s, pygame.K_DOWN}
JUMP_KEYS = {pygame.K_z, pygame.K_SPACE}
ATTACK_KEYS = {pygame.K_x, pygame.K_j}
CONFIRM_KEYS = {pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e} | JUMP_KEYS

# name -> (particle colour, count, speed, shake seconds, shake pixels)
EFFECTS = {
    "enemy_killed": ((235, 120, 110), 14, 100.0, 0.06, 1.0),
    "player_hurt": ((245, 80, 80), 16, 110.0, 0.2, 4.0),
    "player_fell": ((245, 80, 80), 0, 0.0, 0.2, 4.0),
    "heart_dropped": ((255, 150, 170), 6, 50.0, 0.0, 0.0),
    "heart_collected": ((255, 150, 170), 14, 80.0, 0.0, 0.0),
    "debris_fall": ((170, 160, 150), 5, 40.0, 0.0, 0.0),
    "boss_strike": ((255, 160, 80), 0, 0.0, 0.12, 2.0),
    "boss_hit": ((255, 240, 180), 14, 130.0, 0.1, 2.0),
    "hand_destroyed": ((200, 190, 175), 50, 170.0, 0.4, 5.0),
    "hand_reviving": ((176, 128, 255), 20, 90.0, 0.0, 0.0),
    "hand_revived": ((225, 205, 255), 30, 140.0, 0.15, 2.0),
    "boss_shot": ((255, 225, 200), 8, 70.0, 0.0, 0.0),
    "shot_destroyed": ((220, 250, 255), 18, 140.0, 0.05, 1.0),
    "shot_hit": ((255, 130, 90), 12, 110.0, 0.0, 0.0),
    "boss_defeated": ((255, 210, 110), 90, 220.0, 0.7, 6.0),
}


class Secret03Tower(BaseStage):
    """Secret Stage 3: climb the tower and defeat the colossus."""

    CONFIRM_DELAY = 0.8  # s before the final screen accepts a key
    BANNER_TIME = 2.0

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)
        self.renderer = TowerRenderer()
        self.particles = ParticleEmitter()
        self.shake = ScreenShake()
        self.enter()

    def enter(self, previous_stage_id: str | None = None):
        self.session = Session(seed=random.randrange(2**31))
        self.time = 0.0
        self.won_time = 0.0
        # A key still held from the lobby must not jump or swing.
        self.ignored = self.input_manager.current_keys & (JUMP_KEYS | ATTACK_KEYS)
        self._clear_motion()

    def _clear_motion(self) -> None:
        """Forgets pending input and the effects tied to the previous position."""
        self.accumulator = 0.0
        self.pressed: set[int] = set()
        self.banner = ""
        self.banner_time = 0.0
        self.particles.particles.clear()

    def handle_event(self, event: pygame.event.Event):
        # Kept until a simulation step consumes it, so short taps are never lost.
        if event.type == pygame.KEYDOWN:
            self.pressed.add(event.key)
            self.ignored.discard(event.key)

    def _commands(self) -> Commands:
        self.ignored &= self.input_manager.current_keys
        down = (self.input_manager.current_keys - self.ignored) | self.pressed
        return Commands(
            left=bool(down & LEFT_KEYS),
            right=bool(down & RIGHT_KEYS),
            up=bool(down & UP_KEYS),
            down=bool(down & DOWN_KEYS),
            jump=bool(down & JUMP_KEYS),
            attack=bool(down & ATTACK_KEYS),
        )

    def update(self, dt: float):
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return

        self.time += dt
        self.particles.update(dt)
        self.shake.update(dt)
        self.banner_time = max(0.0, self.banner_time - dt)

        if self.session.victory:
            self.won_time += dt
            if self.won_time >= self.CONFIRM_DELAY and self.pressed & CONFIRM_KEYS:
                self.scene_manager.switch_to("lobby")
            self.pressed.clear()
            return

        if self.input_manager.just_pressed("RESET"):
            self.session.restart()
            self._clear_motion()
            return

        self.accumulator += dt
        while self.accumulator >= DT - 1e-9 and not self.session.victory:
            self.accumulator -= DT
            shots = list(self.session.boss.shots)
            self.session.step(self._commands())
            self.pressed.clear()
            for shot in shots:  # walls, floor and fading end a shot without an event
                if shot not in self.session.boss.shots:
                    self.particles.burst(
                        shot.x, shot.y, count=6, color=(235, 190, 220), speed=60.0, size=3.0
                    )
            self.react(self.session.events)

    def react(self, events: list[tuple[str, float, float]]) -> None:
        """Turns what happened in a step into visual responses."""
        for name, x, y in events:
            if name == "player_fell":  # it happened below the screen
                y = self.session.camera_y + 350
                self.particles.burst(x, y, count=18, color=EFFECTS[name][0], speed=140.0, size=4.0)
            if name in EFFECTS:
                color, count, speed, seconds, pixels = EFFECTS[name]
                self.particles.burst(x, y, count=count, color=color, speed=speed, size=4.0)
                if seconds:
                    self.shake.trigger(seconds, pixels)
            if name == "arena_entered":
                self._announce("O Colosso da Torre desperta!")
            elif name == "hand_destroyed":
                left = len(self.session.boss.alive_hands)
                self._announce("Uma mão caiu!" if left else "As duas mãos caíram!")
            elif name == "hand_revived":
                self._announce("A mão voltou!")
            elif name == "restart":
                self.particles.particles.clear()
                self._announce("De volta ao último ponto de controle")
            elif name == "boss_defeated":
                self.game_state.collect_seal("secret_03")

    def _announce(self, text: str) -> None:
        self.banner = text
        self.banner_time = self.BANNER_TIME

    def draw(self, surface: pygame.Surface):
        self.renderer.draw(surface, self)
