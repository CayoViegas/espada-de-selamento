"""
Top-Down Sanctuary Hub (Lobby Stage).
A playable sanctuary room where the player walks between pedestals to launch each stage demo.
"""
import math
import random
import pygame
from src.core.base_stage import BaseStage
from src.core.constants import (
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_ORANGE,
    COLOR_PURPLE,
    INTERNAL_HEIGHT,
    INTERNAL_WIDTH,
)
from src.entities.lobby.lobby_pedestal import Pedestal, create_default_pedestals
from src.scenes.lobby.lobby_renderer import draw_lobby
from src.shared.fx.effects import ParticleEmitter


class LobbyStage(BaseStage):
    PLAYER_SPEED = 150.0
    PLAYER_SIZE = 16
    TILE_SIZE = 32
    PARTICLE_SPAWN_INTERVAL = 0.08
    INV_SQRT_2 = 1.0 / math.sqrt(2)

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        # Room boundary
        margin_x = 40
        margin_y = 45
        self.room_rect = pygame.Rect(
            margin_x,
            margin_y,
            INTERNAL_WIDTH - margin_x * 2,
            INTERNAL_HEIGHT - margin_y * 2,
        )

        # Player spawn in lobby
        self.player_x = float(INTERNAL_WIDTH // 2)
        self.player_y = float(INTERNAL_HEIGHT // 2 + 50)
        self.facing = (0, -1)
        self.active_pedestal: Pedestal | None = None

        # Demo portals list
        self.pedestals = create_default_pedestals()
        # Secret portals open once their hidden passage has been used: the well of
        # stage 1, the dark trees of stage 3 and the tower doors of stage 6.
        for pedestal in self.pedestals:
            if pedestal.stage_id.startswith("secret_"):
                pedestal.is_ready = game_state.flags.get(f"{pedestal.stage_id}_unlocked", False)

        # Atmospheric particles
        self.particles = ParticleEmitter()
        self.spawn_timer = 0.0

    def enter(self, previous_stage_id: str | None = None):
        # Reposition player near the exited pedestal for continuity
        if previous_stage_id == "stage_01":
            if self.game_state.flags.pop("stage_01_secret_warp", False):
                # Arrived via the well -> place right beside Secret 1 pedestal
                self.player_x, self.player_y = 320.0, 230.0
                self.facing = (0, 1)
                self.particles.burst(self.player_x, self.player_y, count=24, color=COLOR_PURPLE, speed=90.0, size=3.0)
                self.particles.burst(self.player_x, self.player_y, count=14, color=COLOR_GOLD, speed=65.0, size=2.5)
            else:
                self.player_x, self.player_y = 160.0, 200.0
        elif previous_stage_id == "stage_02":
            self.player_x, self.player_y = 100.0, 135.0
        elif previous_stage_id == "stage_03":
            if self.game_state.flags.pop("stage_03_secret_warp", False):
                # Arrived via the hidden forest passage -> place right beside Secret 2 pedestal
                self.player_x, self.player_y = 480.0, 200.0
                self.facing = (0, 1)
                self.particles.burst(self.player_x, self.player_y, count=24, color=COLOR_PURPLE, speed=90.0, size=3.0)
                self.particles.burst(self.player_x, self.player_y, count=14, color=COLOR_GOLD, speed=65.0, size=2.5)
            else:
                self.player_x, self.player_y = 210.0, 135.0
        elif previous_stage_id == "stage_04":
            self.player_x, self.player_y = 320.0, 135.0
        elif previous_stage_id == "stage_05":
            self.player_x, self.player_y = 430.0, 135.0
            if self.game_state.flags.get("stage_05_cleared", False):
                self.particles.burst(self.player_x, self.player_y, count=22, color=COLOR_GOLD, speed=85.0, size=3.0)
                self.particles.burst(self.player_x, self.player_y, count=14, color=COLOR_CYAN, speed=65.0, size=2.5)
        elif previous_stage_id == "stage_06":
            if self.game_state.flags.pop("stage_06_secret_warp", False):
                # Arrived via the hidden opened Tower Doors -> place right beside Secret 3 pedestal!
                self.player_x, self.player_y = 460.0, 222.0
                self.facing = (0, 1)
                self.particles.burst(self.player_x, self.player_y, count=26, color=COLOR_ORANGE, speed=95.0, size=3.0)
                self.particles.burst(self.player_x, self.player_y, count=18, color=COLOR_PURPLE, speed=75.0, size=2.5)
            else:
                self.player_x, self.player_y = 540.0, 135.0
                if self.game_state.flags.get("stage_06_cleared", False):
                    self.particles.burst(self.player_x, self.player_y, count=22, color=COLOR_GOLD, speed=85.0, size=3.0)
                    self.particles.burst(self.player_x, self.player_y, count=14, color=COLOR_CYAN, speed=65.0, size=2.5)
        elif previous_stage_id == "stage_07":
            self.player_x, self.player_y = 180.0, 222.0
            self.facing = (0, -1)
            if self.game_state.flags.get("stage_07_cleared", False):
                self.particles.burst(self.player_x, self.player_y, count=22, color=COLOR_GOLD, speed=85.0, size=3.0)
                self.particles.burst(self.player_x, self.player_y, count=14, color=COLOR_CYAN, speed=65.0, size=2.5)
        elif previous_stage_id == "secret_01":
            self.player_x, self.player_y = 320.0, 230.0
            self.facing = (0, 1)
            if self.game_state.flags.get("secret_01_cleared", False):
                self.particles.burst(self.player_x, self.player_y, count=22, color=COLOR_GOLD, speed=85.0, size=3.0)
                self.particles.burst(self.player_x, self.player_y, count=14, color=COLOR_CYAN, speed=65.0, size=2.5)
        elif previous_stage_id == "secret_02":
            self.player_x, self.player_y = 480.0, 200.0
        elif previous_stage_id == "secret_03":
            self.player_x, self.player_y = 460.0, 222.0
            self.facing = (0, 1)
            if self.game_state.flags.get("secret_03_cleared", False):
                self.particles.burst(self.player_x, self.player_y, count=22, color=COLOR_GOLD, speed=85.0, size=3.0)
                self.particles.burst(self.player_x, self.player_y, count=14, color=COLOR_CYAN, speed=65.0, size=2.5)

    def handle_event(self, event: pygame.event.Event):
        pass

    def update(self, dt: float):
        # 1. Player movement with diagonal speed normalization
        dx, dy = self.input_manager.get_axis()
        if dx != 0 and dy != 0:
            move_x = dx * self.PLAYER_SPEED * self.INV_SQRT_2 * dt
            move_y = dy * self.PLAYER_SPEED * self.INV_SQRT_2 * dt
        else:
            move_x = dx * self.PLAYER_SPEED * dt
            move_y = dy * self.PLAYER_SPEED * dt

        if dx != 0 or dy != 0:
            self.facing = (dx, dy)

        # 2. Axis-separated collision resolution
        half_size = self.PLAYER_SIZE / 2

        # X-axis
        self.player_x += move_x
        player_rect_x = pygame.Rect(
            int(self.player_x - half_size),
            int(self.player_y - half_size),
            self.PLAYER_SIZE,
            self.PLAYER_SIZE,
        )
        if player_rect_x.left < self.room_rect.left:
            self.player_x = self.room_rect.left + half_size
        elif player_rect_x.right > self.room_rect.right:
            self.player_x = self.room_rect.right - half_size

        for p in self.pedestals:
            if player_rect_x.colliderect(p.rect):
                if move_x > 0:
                    self.player_x = p.rect.left - half_size
                elif move_x < 0:
                    self.player_x = p.rect.right + half_size

        # Y-axis
        self.player_y += move_y
        player_rect_y = pygame.Rect(
            int(self.player_x - half_size),
            int(self.player_y - half_size),
            self.PLAYER_SIZE,
            self.PLAYER_SIZE,
        )
        if player_rect_y.top < self.room_rect.top:
            self.player_y = self.room_rect.top + half_size
        elif player_rect_y.bottom > self.room_rect.bottom:
            self.player_y = self.room_rect.bottom - half_size

        for p in self.pedestals:
            if player_rect_y.colliderect(p.rect):
                if move_y > 0:
                    self.player_y = p.rect.top - half_size
                elif move_y < 0:
                    self.player_y = p.rect.bottom + half_size

        # 3. Pedestal proximity and pulse update
        self.active_pedestal = None
        for p in self.pedestals:
            p.update(dt)
            if p.is_near(self.player_x, self.player_y):
                self.active_pedestal = p

        # 4. Trigger portal interaction
        if self.active_pedestal and self.active_pedestal.is_ready:
            if self.input_manager.just_pressed("INTERACT") or self.input_manager.just_pressed("ATTACK"):
                self.scene_manager.switch_to(self.active_pedestal.stage_id)

        # 5. Ambient atmospheric particles
        self.spawn_timer += dt
        if self.spawn_timer > self.PARTICLE_SPAWN_INTERVAL:
            self.spawn_timer = 0.0
            px = random.randint(self.room_rect.left, self.room_rect.right)
            py = random.randint(self.room_rect.top, self.room_rect.bottom)
            self.particles.burst(px, py, count=1, color=(100, 140, 220), speed=15.0, size=2.0)

        self.particles.update(dt)

    def draw(self, surface: pygame.Surface):
        draw_lobby(
            surface=surface,
            room_rect=self.room_rect,
            tile_size=self.TILE_SIZE,
            particles=self.particles,
            pedestals=self.pedestals,
            active_pedestal=self.active_pedestal,
            player_x=self.player_x,
            player_y=self.player_y,
            facing=self.facing,
            game_state=self.game_state,
        )
