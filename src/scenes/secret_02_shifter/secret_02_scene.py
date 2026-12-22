"""
SECRET STAGE 2: The Fractured Hypercube - Level Shifter 2x3.
Orchestrates lifecycle, mode toggling, resets, and delegates mechanics and rendering
to cohesive Secret 02 entity, system, and renderer modules.
"""
import pygame

from src.core.base_stage import BaseStage
from src.core.constants import COLOR_GOLD, INTERNAL_WIDTH
from src.entities.secret_02_shifter.secret_02_module import (
    ShifterModule,
    build_boundary_solids,
    create_hypercube_modules,
)
from src.scenes.secret_02_shifter.secret_02_renderer import draw_secret_02_scene
from src.shared.fx.effects import ParticleEmitter, ScreenShake
from src.systems.secret_02_shifter.secret_02_shifter_system import (
    find_player_module,
    update_module_targets,
    update_platformer_mode,
    update_shifter_mode,
)


class Secret02Shifter(BaseStage):
    """Secret Stage 2: 2x3 Level Shifter platform puzzle."""

    GRID_ROWS = 2
    GRID_COLS = 3
    MODULE_WIDTH = ShifterModule.MODULE_WIDTH
    MODULE_HEIGHT = ShifterModule.MODULE_HEIGHT
    MODULE_GAP = 8

    PLAYER_SPEED = 140.0
    PLAYER_GRAVITY = 820.0
    PLAYER_JUMP_FORCE = -310.0
    PLAYER_WIDTH = 14
    PLAYER_HEIGHT = 20
    COYOTE_DURATION = 0.12
    JUMP_BUFFER_DURATION = 0.12

    CONTAINMENT_WALL_THICKNESS = 40

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        self.total_grid_w = (
            self.GRID_COLS * self.MODULE_WIDTH + (self.GRID_COLS - 1) * self.MODULE_GAP
        )
        self.total_grid_h = (
            self.GRID_ROWS * self.MODULE_HEIGHT + (self.GRID_ROWS - 1) * self.MODULE_GAP
        )
        self.grid_origin_x = (INTERNAL_WIDTH - self.total_grid_w) // 2
        self.grid_origin_y = 45

        self.boundary_solids = build_boundary_solids(
            self.grid_origin_x,
            self.grid_origin_y,
            self.total_grid_w,
        )

        self.modules = create_hypercube_modules()
        self.grid = [
            [self.modules[0], self.modules[1], self.modules[2]],
            [self.modules[3], self.modules[4], self.modules[5]],
        ]
        self._update_module_target_positions(snap=True)

        self.is_shifter_mode = False
        self.cursor_row = 0
        self.cursor_col = 0
        self.selected_module: ShifterModule | None = None
        self.selected_pos: tuple[int, int] | None = None

        # Key and level progression state
        self.has_key = False
        self.warning_text = ""
        self.warning_timer = 0.0

        # Platformer physics state
        self.player_x = 0.0
        self.player_y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.is_grounded = False
        self.coyote_timer = 0.0
        self.jump_buffer = 0.0
        self.is_level_cleared = False

        self.shake = ScreenShake()
        self.particles = ParticleEmitter()

        self._reset_player_position()

    def _get_player_module(self) -> ShifterModule | None:
        return find_player_module(self.modules, self.player_x, self.player_y)

    def _reset_player_position(self):
        m0 = self.modules[0]
        self.player_x = m0.current_x + 35.0
        self.player_y = m0.current_y + 90.0
        self.vx = 0.0
        self.vy = 0.0
        self.is_level_cleared = False
        self.has_key = False
        for mod in self.modules:
            mod.key_collected = False

    def _update_module_target_positions(self, snap: bool = False):
        update_module_targets(
            self.grid,
            self.grid_origin_x,
            self.grid_origin_y,
            self.MODULE_WIDTH,
            self.MODULE_HEIGHT,
            self.MODULE_GAP,
            snap=snap,
        )

    def enter(self, previous_stage_id: str | None = None):
        self._reset_player_position()
        self.is_shifter_mode = False
        self.warning_text = ""
        self.warning_timer = 0.0

    def handle_event(self, event: pygame.event.Event):
        pass

    def update(self, dt: float):
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return
        if self.input_manager.just_pressed("RESET"):
            self._reset_player_position()
            self.selected_module = None
            self.selected_pos = None
            self.warning_text = ""
            return

        self.shake.update(dt)
        self.particles.update(dt)

        if self.warning_timer > 0:
            self.warning_timer -= dt
            if self.warning_timer <= 0:
                self.warning_text = ""

        for mod in self.modules:
            mod.update(dt)

        # Toggle between platformer and shifter modes
        if self.input_manager.just_pressed("SHIFT_MODE"):
            self.is_shifter_mode = not self.is_shifter_mode
            self.selected_module = None
            self.selected_pos = None
            self.warning_text = ""
            self.shake.trigger(0.1, 2.0)
            if self.is_shifter_mode:
                self.particles.burst(
                    self.player_x,
                    self.player_y,
                    count=10,
                    color=COLOR_GOLD,
                    speed=60.0,
                )

        if self.is_shifter_mode:
            update_shifter_mode(self)
        else:
            update_platformer_mode(self, dt)

    def draw(self, surface: pygame.Surface):
        draw_secret_02_scene(surface, self, self._get_player_module())
