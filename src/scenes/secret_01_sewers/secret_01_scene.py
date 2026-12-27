"""
SECRET STAGE 1: The Sewers - precision platformer.
Reads its own keys, feeds the fixed-step session and turns its events into effects.
"""
import pygame

from src.core.base_stage import BaseStage
from src.entities.secret_01_sewers.secret_01_player import HEIGHT, WIDTH, Commands
from src.scenes.secret_01_sewers.secret_01_renderer import SewerRenderer
from src.shared.fx.effects import ParticleEmitter, ScreenShake
from src.systems.secret_01_sewers.secret_01_physics import DT
from src.systems.secret_01_sewers.secret_01_session import Session

LEFT_KEYS = {pygame.K_a, pygame.K_LEFT}
RIGHT_KEYS = {pygame.K_d, pygame.K_RIGHT}
UP_KEYS = {pygame.K_w, pygame.K_UP}
DOWN_KEYS = {pygame.K_s, pygame.K_DOWN}
JUMP_KEYS = {pygame.K_z, pygame.K_SPACE}
DASH_KEYS = {pygame.K_x, pygame.K_LSHIFT, pygame.K_RSHIFT}
CONFIRM_KEYS = {pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e} | JUMP_KEYS


class Secret01Sewers(BaseStage):
    """Secret Stage 1: ten fixed screens of jumping, wall jumping and dashing."""

    CONFIRM_DELAY = 0.8  # s before the final screen accepts a key
    TRAIL_TIME = 0.18
    LAND_TIME = 0.1

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)
        self.renderer = SewerRenderer()
        self.particles = ParticleEmitter()
        self.shake = ScreenShake()
        self.enter()

    def enter(self, previous_stage_id: str | None = None):
        self.session = Session()
        self.time = 0.0
        self.won_time = 0.0
        self._clear_motion()

    def _clear_motion(self) -> None:
        """Forgets pending input and the effects tied to the previous position."""
        self.accumulator = 0.0
        self.pressed: set[int] = set()
        self.trail: list[tuple[float, float, float]] = []  # x, y, time left
        self.land_time = 0.0
        self.death_time = 0.0
        self.spawn_time = 0.0
        self.particles.particles.clear()

    def handle_event(self, event: pygame.event.Event):
        # Kept until a physics step consumes it, so short taps are never lost.
        if event.type == pygame.KEYDOWN:
            self.pressed.add(event.key)

    def _commands(self) -> Commands:
        held = self.input_manager.current_keys
        down = held | self.pressed
        return Commands(
            move_x=bool(down & RIGHT_KEYS) - bool(down & LEFT_KEYS),
            move_y=bool(down & DOWN_KEYS) - bool(down & UP_KEYS),
            jump_pressed=bool(self.pressed & JUMP_KEYS),
            jump_held=bool(held & JUMP_KEYS),
            dash_pressed=bool(self.pressed & DASH_KEYS),
        )

    def update(self, dt: float):
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return

        self.time += dt
        self.particles.update(dt)
        self.shake.update(dt)
        self.land_time = max(0.0, self.land_time - dt)
        self.spawn_time = max(0.0, self.spawn_time - dt)
        self.trail = [(x, y, left - dt) for x, y, left in self.trail if left > dt]

        if self.session.completed:
            self.won_time += dt
            if self.won_time >= self.CONFIRM_DELAY and self.pressed & CONFIRM_KEYS:
                self.scene_manager.switch_to("lobby")
            self.pressed.clear()
            return

        if self.input_manager.just_pressed("RESET"):
            self.session.restart_room()
            self._clear_motion()
            return

        if self.session.dead:
            self.death_time += dt

        self.accumulator += dt
        while self.accumulator >= DT - 1e-9 and not self.session.completed:
            self.accumulator -= DT
            events = self.session.step(self._commands())
            self.pressed.clear()
            self.react(events)

        player = self.session.player
        if player.dash_steps and not self.session.dead:
            self.trail.append((player.x, player.y, self.TRAIL_TIME))

    def react(self, events: list[str]) -> None:
        """Turns what happened in a step into visual responses."""
        player = self.session.player
        x, y = player.x + WIDTH / 2, player.y + HEIGHT / 2
        for event in events:
            if event == "dash":
                self.particles.burst(x, y, count=10, color=(255, 190, 120), speed=80.0)
                self.shake.trigger(0.08, 2.0)
            elif event == "land":
                self.land_time = self.LAND_TIME
                self.particles.burst(x, player.y + HEIGHT - 2, count=6, color=(130, 150, 130), speed=45.0, size=2.5)
            elif event == "crystal":
                self.particles.burst(x, y, count=14, color=(140, 240, 255), speed=90.0)
            elif event == "crumbled":
                for crumble in self.session.crumbles:
                    if crumble.gone:
                        self.particles.burst(*crumble.rect.center, count=3, color=(170, 130, 70), speed=60.0)
            elif event == "died":
                self.death_time = 0.0
                self.trail.clear()
                self.particles.burst(x, min(y, 350), count=28, color=(240, 90, 80), speed=130.0, size=4.0)
                self.shake.trigger(0.2, 4.0)
            elif event in ("respawned", "room"):
                self._clear_motion()
                self.spawn_time = 0.25
            elif event == "completed":
                self.game_state.collect_seal("secret_01")

    def draw(self, surface: pygame.Surface):
        self.renderer.draw(surface, self)
