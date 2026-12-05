"""
Top-Down Sanctuary Hub (Lobby Stage).
A playable sanctuary room where the player walks between pedestals to launch each stage demo.
"""
import math
import random
import pygame
from core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_CYAN,
    COLOR_PURPLE,
    COLOR_RED,
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_LIGHT_GRAY,
    COLOR_BLACK,
    COLOR_BLUE,
    COLOR_ORANGE,
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ParticleEmitter


class Pedestal:
    PEDESTAL_RADIUS = 20
    INTERACTION_RADIUS = 42
    PULSE_SPEED = 3.0
    BASE_WIDTH = 36
    BASE_HEIGHT = 24

    def __init__(
        self,
        stage_id: str,
        title: str,
        genre: str,
        x: int,
        y: int,
        color: tuple[int, int, int],
        is_ready: bool = True,
    ):
        self.stage_id = stage_id
        self.title = title
        self.genre = genre
        self.x = x
        self.y = y
        self.color = color
        self.is_ready = is_ready
        self.pulse = 0.0
        self.rect = pygame.Rect(
            x - self.BASE_WIDTH // 2,
            y - self.BASE_HEIGHT // 2,
            self.BASE_WIDTH,
            self.BASE_HEIGHT,
        )

    def update(self, dt: float):
        self.pulse = (self.pulse + dt * self.PULSE_SPEED) % (math.pi * 2)

    def is_near(self, player_x: float, player_y: float) -> bool:
        dist = math.hypot(self.x - player_x, self.y - player_y)
        return dist <= self.INTERACTION_RADIUS

    def draw(self, surface: pygame.Surface, is_cleared: bool = False):
        # Stone base
        pygame.draw.rect(
            surface,
            COLOR_DARK_GRAY,
            (self.x - 18, self.y - 12, self.BASE_WIDTH, self.BASE_HEIGHT),
            border_radius=4,
        )
        pygame.draw.rect(
            surface,
            (45, 50, 68),
            (self.x - 16, self.y - 10, self.BASE_WIDTH - 4, self.BASE_HEIGHT - 4),
            border_radius=3,
        )

        # Mystical portal aura
        pulse_offset = math.sin(self.pulse) * 3
        glow_size = int(self.PEDESTAL_RADIUS + pulse_offset) if self.is_ready else self.PEDESTAL_RADIUS - 4
        portal_color = self.color if self.is_ready else COLOR_MID_GRAY

        pygame.draw.circle(surface, portal_color, (self.x, self.y), glow_size, width=2)
        inner_color = (
            min(255, portal_color[0] + 50),
            min(255, portal_color[1] + 50),
            min(255, portal_color[2] + 50),
        ) if self.is_ready else (40, 40, 45)
        pygame.draw.circle(surface, inner_color, (self.x, self.y), 6)

        # Floating golden seal crest above cleared stages
        if is_cleared:
            bob = int(math.sin(self.pulse * 1.4) * 2)
            cy = self.y - 22 + bob
            crest = [(self.x, cy - 5), (self.x + 5, cy), (self.x, cy + 5), (self.x - 5, cy)]
            pygame.draw.polygon(surface, COLOR_GOLD, crest)
            pygame.draw.polygon(surface, COLOR_WHITE, crest, width=1)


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
        self.pedestals = [
            Pedestal("stage_01", "Stage 1: A Cidade dos Murmúrios", "Zelda Top-Down Sword Combat", 160, 160, COLOR_CYAN, True),
            Pedestal("stage_02", "Stage 2: Ruínas Sagradas", "Timing Hero / Reflex RPG", 100, 95, COLOR_GOLD, True),
            Pedestal("secret_02", "Secret 2: O Hipercubo Fraturado", "Plataforma + Grid 2x3 Shifter", 480, 160, COLOR_PURPLE, True),
            Pedestal("stage_03", "Stage 3: Floresta dos Ecos", "Bomberman Maze", 210, 95, COLOR_GOLD, True),
            Pedestal("stage_04", "Stage 4: Cidadela dos Esquecidos", "Castlevania / Mega Man Action", 320, 95, COLOR_GOLD, True),
            Pedestal("stage_05", "Stage 5: Colina da Floresta", "Pong Boss Battle", 430, 95, COLOR_GOLD, True),
            Pedestal("stage_06", "Stage 6: Pináculo da Torre", "Tower Defense (Old One's Army)", 540, 95, COLOR_GOLD, True),
            Pedestal("stage_07", "Stage 7: Caverna do Vazio", "Fear & Hunger Turn-Based", 180, 260, COLOR_RED, False),
            Pedestal("secret_01", "Secret 1: Os Esgotos", "Celeste Precision Platformer", 320, 268, COLOR_MID_GRAY, False),
            Pedestal("secret_03", "Secret 3: Interior da Torre", "Contra Boss Battle", 460, 260, COLOR_ORANGE, False),
        ]

        # Atmospheric particles
        self.particles = ParticleEmitter()
        self.spawn_timer = 0.0

    def enter(self, previous_stage_id: str | None = None):
        # Reposition player near the exited pedestal for continuity
        if previous_stage_id == "stage_01":
            self.player_x, self.player_y = 160.0, 200.0
        elif previous_stage_id == "stage_02":
            self.player_x, self.player_y = 100.0, 135.0
        elif previous_stage_id == "stage_03":
            if self.game_state.flags.pop("stage_03_secret_warp", False):
                # Arrived via the hidden forest passage -> place right beside Secret 3 pedestal
                self.player_x, self.player_y = 460.0, 222.0
                self.facing = (0, 1)
                self.particles.burst(self.player_x, self.player_y, count=24, color=COLOR_PURPLE, speed=90.0, size=3.0)
                self.particles.burst(self.player_x, self.player_y, count=14, color=COLOR_GOLD, speed=65.0, size=2.5)
            else:
                self.player_x, self.player_y = 210.0, 135.0
        elif previous_stage_id == "stage_04":
            if self.game_state.flags.pop("stage_04_secret_warp", False):
                # Arrived via the cracked wall secret rift -> place right beside Secret 1 pedestal
                self.player_x, self.player_y = 320.0, 230.0
                self.facing = (0, 1)
                self.particles.burst(self.player_x, self.player_y, count=24, color=COLOR_PURPLE, speed=90.0, size=3.0)
                self.particles.burst(self.player_x, self.player_y, count=14, color=COLOR_GOLD, speed=65.0, size=2.5)
            else:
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
        elif previous_stage_id == "secret_02":
            self.player_x, self.player_y = 480.0, 200.0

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
        # Room background
        surface.fill((12, 14, 20))

        # Checkered stone floor
        for ty in range(self.room_rect.top, self.room_rect.bottom, self.TILE_SIZE):
            for tx in range(self.room_rect.left, self.room_rect.right, self.TILE_SIZE):
                col_index = ((tx // self.TILE_SIZE) + (ty // self.TILE_SIZE)) % 2
                color = (22, 25, 34) if col_index == 0 else (18, 20, 28)
                rect_w = min(self.TILE_SIZE, self.room_rect.right - tx)
                rect_h = min(self.TILE_SIZE, self.room_rect.bottom - ty)
                pygame.draw.rect(surface, color, (tx, ty, rect_w, rect_h))

        # Perimeter walls
        pygame.draw.rect(surface, (55, 62, 85), self.room_rect, width=3)
        pygame.draw.rect(surface, (35, 40, 55), self.room_rect.inflate(6, 6), width=2)

        # Ambient particles
        self.particles.draw(surface)

        # Pedestals (with golden seal crest when cleared)
        for p in self.pedestals:
            is_cleared = bool(self.game_state.flags.get(f"{p.stage_id}_cleared", False))
            p.draw(surface, is_cleared=is_cleared)

        # Hero
        self._draw_hero(surface)

        # Top Bar: Header & Cosmic Seals Counter
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(42, 10, 406, 26),
            bg_color=(20, 22, 32),
            border_color=COLOR_GOLD,
            border_width=1,
        )
        TextRenderer.draw_text(
            surface,
            "SANTUÁRIO DOS PORTAIS (HUB DE DEMOS)",
            245,
            23,
            size=17,
            color=COLOR_GOLD,
            align="center",
        )

        seals_count = self.game_state.seals_collected
        total_seals = getattr(self.game_state, "TOTAL_SEALS", 7)
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(458, 10, 140, 26),
            bg_color=(20, 24, 36),
            border_color=COLOR_CYAN if seals_count > 0 else COLOR_MID_GRAY,
            border_width=1,
        )
        TextRenderer.draw_text(
            surface,
            f"★ SELOS: {seals_count}/{total_seals}",
            528,
            23,
            size=15,
            color=COLOR_GOLD if seals_count > 0 else COLOR_LIGHT_GRAY,
            align="center",
        )

        # Bottom Bar: Controls
        controls_text = "WASD / Setas: Mover  |  E / Espaço: Interagir  |  ESC: Menu"
        TextRenderer.draw_text(
            surface,
            controls_text,
            INTERNAL_WIDTH // 2,
            INTERNAL_HEIGHT - 18,
            size=16,
            color=COLOR_LIGHT_GRAY,
            align="center",
        )

        # Tooltip dialog when standing near a pedestal
        if self.active_pedestal:
            p = self.active_pedestal
            is_cleared = bool(self.game_state.flags.get(f"{p.stage_id}_cleared", False))
            box_w = 360
            box_h = 62
            box_x = (INTERNAL_WIDTH - box_w) // 2
            box_y = self.room_rect.bottom - box_h - 10

            border_col = p.color if p.is_ready else COLOR_MID_GRAY
            TextRenderer.draw_panel(
                surface,
                pygame.Rect(box_x, box_y, box_w, box_h),
                bg_color=(20, 22, 30),
                border_color=border_col,
                border_width=2,
            )

            TextRenderer.draw_text(surface, p.title, box_x + 12, box_y + 8, size=18, color=border_col)
            if is_cleared:
                TextRenderer.draw_text(surface, "★ CONCLUÍDO", box_x + box_w - 12, box_y + 10, size=13, color=COLOR_CYAN, align="topright")
            TextRenderer.draw_text(surface, f"Gênero: {p.genre}", box_x + 12, box_y + 27, size=15, color=COLOR_LIGHT_GRAY)

            if p.is_ready:
                action_text = "[E] ou [ESPAÇO] Entrar no Portal"
                TextRenderer.draw_text(surface, action_text, box_x + box_w - 12, box_y + 43, size=15, color=COLOR_GOLD, align="topright")
            else:
                TextRenderer.draw_text(surface, "[Em Desenvolvimento - Futuro]", box_x + box_w - 12, box_y + 43, size=14, color=COLOR_RED, align="topright")

    def _draw_hero(self, surface: pygame.Surface):
        px = int(self.player_x)
        py = int(self.player_y)

        # Drop shadow
        shadow_rect = pygame.Rect(px - 10, py + 4, 20, 8)
        shadow_surf = pygame.Surface((20, 8), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 110), (0, 0, 20, 8))
        surface.blit(shadow_surf, shadow_rect)

        # Body / Tunic
        pygame.draw.rect(surface, COLOR_BLUE, (px - 7, py - 12, 14, 16), border_radius=3)
        # Head / Hair
        pygame.draw.circle(surface, (230, 185, 140), (px, py - 14), 6)
        pygame.draw.circle(surface, (80, 50, 30), (px, py - 17), 5)

        # Sheathed sword on back
        pygame.draw.line(surface, COLOR_GOLD, (px - 5, py - 10), (px + 6, py - 18), 2)

        # Directional eyes
        fx, fy = self.facing
        eye_x = px + fx * 2
        eye_y = py - 14 + fy * 2
        pygame.draw.circle(surface, COLOR_WHITE, (eye_x, eye_y), 2)
        pygame.draw.circle(surface, COLOR_BLACK, (eye_x, eye_y), 1)
