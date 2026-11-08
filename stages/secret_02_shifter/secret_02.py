"""
SECRET STAGE 2: The Fractured Hypercube - Level Shifter 2x3.
Demonstrates 2x3 platform module manipulation combined with responsive 2D platforming physics.
"""
import math
import pygame
from core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_RED,
    COLOR_GREEN,
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_BLACK,
    COLOR_LIGHT_GRAY,
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ScreenShake, ParticleEmitter


class ShifterModule:
    """Individual 2x3 grid module holding an isolated layout of platform blocks."""
    MODULE_WIDTH = 180
    MODULE_HEIGHT = 135
    LERP_SPEED = 18.0

    def __init__(
        self,
        module_id: int,
        label: str,
        local_solids: list[pygame.Rect],
        has_spikes: bool = False,
        is_exit: bool = False,
    ):
        self.module_id = module_id
        self.label = label
        self.local_solids = local_solids
        self.has_spikes = has_spikes
        self.is_exit = is_exit
        self.width = self.MODULE_WIDTH
        self.height = self.MODULE_HEIGHT

        # Smooth position interpolation coordinates
        self.current_x = 0.0
        self.current_y = 0.0
        self.target_x = 0.0
        self.target_y = 0.0

    def set_target(self, tx: float, ty: float, snap: bool = False):
        self.target_x = tx
        self.target_y = ty
        if snap:
            self.current_x = tx
            self.current_y = ty

    def update(self, dt: float):
        factor = min(1.0, self.LERP_SPEED * dt)
        self.current_x += (self.target_x - self.current_x) * factor
        self.current_y += (self.target_y - self.current_y) * factor

    def get_world_solids(self) -> list[pygame.Rect]:
        ox = int(self.current_x)
        oy = int(self.current_y)
        return [r.move(ox, oy) for r in self.local_solids]

    def contains_point(self, px: float, py: float) -> bool:
        return (
            self.current_x <= px <= self.current_x + self.width
            and self.current_y <= py <= self.current_y + self.height
        )

    def draw(self, surface: pygame.Surface, is_selected: bool, is_cursor: bool):
        rx = int(self.current_x)
        ry = int(self.current_y)
        rect = pygame.Rect(rx, ry, self.width, self.height)

        # Background
        bg_col = (20, 24, 38) if not is_selected else (45, 35, 70)
        pygame.draw.rect(surface, bg_col, rect)

        # Solid platforms
        for solid in self.local_solids:
            world_solid = solid.move(rx, ry)
            pygame.draw.rect(surface, (60, 70, 95), world_solid)
            pygame.draw.rect(surface, (95, 110, 150), world_solid, width=1)
            pygame.draw.line(surface, COLOR_CYAN, (world_solid.left, world_solid.top), (world_solid.right - 1, world_solid.top), 2)

        # Hazards
        if self.has_spikes:
            spike_y = ry + self.height - 10
            for sx in range(rx + 20, rx + self.width - 20, 16):
                pts = [(sx, spike_y + 10), (sx + 8, spike_y), (sx + 16, spike_y + 10)]
                pygame.draw.polygon(surface, COLOR_RED, pts)

        # Exit portal
        if self.is_exit:
            portal_x = rx + self.width - 40
            portal_y = ry + 45
            pygame.draw.circle(surface, COLOR_GOLD, (portal_x, portal_y), 16, width=3)
            pygame.draw.circle(surface, COLOR_PURPLE, (portal_x, portal_y), 9)

        # Frame border
        border_col = COLOR_GOLD if is_selected else (COLOR_CYAN if is_cursor else (35, 42, 60))
        border_w = 3 if (is_selected or is_cursor) else 1
        pygame.draw.rect(surface, border_col, rect, width=border_w)

        # Corner label
        label_col = COLOR_GOLD if is_selected else COLOR_LIGHT_GRAY
        TextRenderer.draw_text(surface, f"[{self.label}]", rx + 8, ry + 6, size=15, color=label_col)


class Secret02Shifter(BaseStage):
    """Secret Stage 2: 2x3 Level Shifter platform puzzle."""
    GRID_ROWS = 2
    GRID_COLS = 3
    MODULE_WIDTH = 180
    MODULE_HEIGHT = 135
    MODULE_GAP = 8

    PLAYER_SPEED = 140.0
    PLAYER_GRAVITY = 820.0
    PLAYER_JUMP_FORCE = -310.0
    PLAYER_WIDTH = 14
    PLAYER_HEIGHT = 20
    COYOTE_DURATION = 0.12
    JUMP_BUFFER_DURATION = 0.12

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        total_grid_w = self.GRID_COLS * self.MODULE_WIDTH + (self.GRID_COLS - 1) * self.MODULE_GAP
        self.grid_origin_x = (INTERNAL_WIDTH - total_grid_w) // 2
        self.grid_origin_y = 45

        self.modules = self._create_modules()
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

    def _create_modules(self) -> list[ShifterModule]:
        m0 = ShifterModule(0, "A", [
            pygame.Rect(0, 115, 180, 20),
            pygame.Rect(80, 85, 60, 12),
        ])
        m1 = ShifterModule(1, "B", [
            pygame.Rect(15, 95, 50, 12),
            pygame.Rect(75, 65, 50, 12),
            pygame.Rect(130, 40, 45, 12),
        ])
        m2 = ShifterModule(2, "C", [
            pygame.Rect(0, 40, 60, 12),
            pygame.Rect(90, 80, 70, 12),
            pygame.Rect(120, 115, 60, 20),
        ])
        m3 = ShifterModule(3, "D", [
            pygame.Rect(0, 115, 40, 20),
            pygame.Rect(140, 115, 40, 20),
            pygame.Rect(45, 70, 90, 12),
        ], has_spikes=True)
        m4 = ShifterModule(4, "E", [
            pygame.Rect(20, 50, 40, 85),
            pygame.Rect(110, 50, 40, 85),
        ])
        m5 = ShifterModule(5, "F", [
            pygame.Rect(0, 115, 80, 20),
            pygame.Rect(90, 75, 90, 60),
        ], is_exit=True)

        return [m0, m1, m2, m3, m4, m5]

    def _reset_player_position(self):
        m0 = self.modules[0]
        self.player_x = m0.current_x + 35.0
        self.player_y = m0.current_y + 90.0
        self.vx = 0.0
        self.vy = 0.0
        self.is_level_cleared = False

    def _update_module_target_positions(self, snap: bool = False):
        for r in range(self.GRID_ROWS):
            for c in range(self.GRID_COLS):
                module = self.grid[r][c]
                target_x = self.grid_origin_x + c * (self.MODULE_WIDTH + self.MODULE_GAP)
                target_y = self.grid_origin_y + r * (self.MODULE_HEIGHT + self.MODULE_GAP)
                module.set_target(target_x, target_y, snap=snap)

    def enter(self, previous_stage_id: str | None = None):
        self._reset_player_position()
        self.is_shifter_mode = False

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
            return

        self.shake.update(dt)
        self.particles.update(dt)

        for mod in self.modules:
            mod.update(dt)

        # Toggle between platformer and shifter modes
        if self.input_manager.just_pressed("SHIFT_MODE"):
            self.is_shifter_mode = not self.is_shifter_mode
            self.selected_module = None
            self.selected_pos = None
            self.shake.trigger(0.1, 2.0)
            if self.is_shifter_mode:
                self.particles.burst(self.player_x, self.player_y, count=10, color=COLOR_GOLD, speed=60.0)

        if self.is_shifter_mode:
            self._update_shifter_mode(dt)
        else:
            self._update_platformer_mode(dt)

    def _update_shifter_mode(self, dt: float):
        if self.input_manager.just_pressed("UP"):
            self.cursor_row = max(0, self.cursor_row - 1)
        if self.input_manager.just_pressed("DOWN"):
            self.cursor_row = min(self.GRID_ROWS - 1, self.cursor_row + 1)
        if self.input_manager.just_pressed("LEFT"):
            self.cursor_col = max(0, self.cursor_col - 1)
        if self.input_manager.just_pressed("RIGHT"):
            self.cursor_col = min(self.GRID_COLS - 1, self.cursor_col + 1)

        if self.input_manager.just_pressed("INTERACT") or self.input_manager.just_pressed("ATTACK"):
            clicked_module = self.grid[self.cursor_row][self.cursor_col]

            if self.selected_module is None:
                self.selected_module = clicked_module
                self.selected_pos = (self.cursor_row, self.cursor_col)
                self.shake.trigger(0.08, 1.5)
            elif self.selected_module == clicked_module:
                self.selected_module = None
                self.selected_pos = None
            else:
                r1, c1 = self.selected_pos
                r2, c2 = self.cursor_row, self.cursor_col

                player_in_mod1 = self.selected_module.contains_point(self.player_x, self.player_y)
                player_in_mod2 = clicked_module.contains_point(self.player_x, self.player_y)

                # Swap modules in logical matrix
                self.grid[r1][c1], self.grid[r2][c2] = self.grid[r2][c2], self.grid[r1][c1]
                self._update_module_target_positions(snap=False)

                # Translate player along with moved module
                dx = (c2 - c1) * (self.MODULE_WIDTH + self.MODULE_GAP)
                dy = (r2 - r1) * (self.MODULE_HEIGHT + self.MODULE_GAP)
                if player_in_mod1:
                    self.player_x += dx
                    self.player_y += dy
                elif player_in_mod2:
                    self.player_x -= dx
                    self.player_y -= dy

                self.shake.trigger(0.18, 4.0)
                self.particles.burst(
                    self.grid_origin_x + c2 * (self.MODULE_WIDTH + self.MODULE_GAP) + self.MODULE_WIDTH // 2,
                    self.grid_origin_y + r2 * (self.MODULE_HEIGHT + self.MODULE_GAP) + self.MODULE_HEIGHT // 2,
                    count=16,
                    color=COLOR_GOLD,
                    speed=130.0,
                )

                self.selected_module = None
                self.selected_pos = None

    def _update_platformer_mode(self, dt: float):
        if self.is_level_cleared:
            return

        # 1. Horizontal movement
        dx, _ = self.input_manager.get_axis()
        self.vx = dx * self.PLAYER_SPEED

        # 2. Gravity
        self.vy += self.PLAYER_GRAVITY * dt

        # 3. Jumping with coyote time and jump buffering
        if self.is_grounded:
            self.coyote_timer = self.COYOTE_DURATION
        else:
            self.coyote_timer -= dt

        if self.input_manager.just_pressed("JUMP"):
            self.jump_buffer = self.JUMP_BUFFER_DURATION
        else:
            self.jump_buffer -= dt

        if self.jump_buffer > 0 and self.coyote_timer > 0:
            self.vy = self.PLAYER_JUMP_FORCE
            self.jump_buffer = 0.0
            self.coyote_timer = 0.0
            self.is_grounded = False
            self.particles.burst(self.player_x, self.player_y + self.PLAYER_HEIGHT / 2, count=6, color=COLOR_CYAN, speed=50.0)

        # 4. Axis-separated platformer collisions
        all_solids = []
        for mod in self.modules:
            all_solids.extend(mod.get_world_solids())

        half_w = self.PLAYER_WIDTH / 2
        half_h = self.PLAYER_HEIGHT / 2

        # X-axis
        self.player_x += self.vx * dt
        p_rect_x = pygame.Rect(int(self.player_x - half_w), int(self.player_y - half_h), self.PLAYER_WIDTH, self.PLAYER_HEIGHT)
        for s in all_solids:
            if p_rect_x.colliderect(s):
                if self.vx > 0:
                    self.player_x = s.left - half_w
                elif self.vx < 0:
                    self.player_x = s.right + half_w
                self.vx = 0

        # Y-axis
        self.player_y += self.vy * dt
        self.is_grounded = False
        p_rect_y = pygame.Rect(int(self.player_x - half_w), int(self.player_y - half_h), self.PLAYER_WIDTH, self.PLAYER_HEIGHT)
        for s in all_solids:
            if p_rect_y.colliderect(s):
                if self.vy > 0:
                    self.player_y = s.top - half_h
                    self.vy = 0
                    self.is_grounded = True
                elif self.vy < 0:
                    self.player_y = s.bottom + half_h
                    self.vy = 0

        # Fall out of map reset
        if self.player_y > INTERNAL_HEIGHT + 20:
            self.shake.trigger(0.2, 4.0)
            self._reset_player_position()

        # Exit portal check
        exit_mod = self.modules[5]
        portal_x = exit_mod.current_x + exit_mod.width - 40
        portal_y = exit_mod.current_y + 45
        if math.hypot(self.player_x - portal_x, self.player_y - portal_y) < 22:
            self.is_level_cleared = True
            self.shake.trigger(0.3, 5.0)
            self.particles.burst(portal_x, portal_y, count=30, color=COLOR_GOLD, speed=160.0, size=4.0)

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()
        surface.fill((10, 12, 18))

        for r in range(self.GRID_ROWS):
            for c in range(self.GRID_COLS):
                mod = self.grid[r][c]
                is_selected = (self.selected_module == mod)
                is_cursor = (self.is_shifter_mode and self.cursor_row == r and self.cursor_col == c)
                mod.draw(surface, is_selected, is_cursor)

        self.particles.draw(surface, off_x, off_y)
        self._draw_player(surface, off_x, off_y)

        if self.is_shifter_mode:
            overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
            overlay.fill((40, 20, 70, 45))
            surface.blit(overlay, (0, 0))

        self._draw_hud(surface)

    def _draw_player(self, surface: pygame.Surface, off_x: int, off_y: int):
        px = int(self.player_x + off_x)
        py = int(self.player_y + off_y)

        shadow_surf = pygame.Surface((16, 6), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 110), (0, 0, 16, 6))
        surface.blit(shadow_surf, (px - 8, py + self.PLAYER_HEIGHT // 2 - 2))

        player_col = (130, 70, 230) if not self.is_shifter_mode else COLOR_GOLD
        rect = pygame.Rect(px - self.PLAYER_WIDTH // 2, py - self.PLAYER_HEIGHT // 2, self.PLAYER_WIDTH, self.PLAYER_HEIGHT)
        pygame.draw.rect(surface, player_col, rect, border_radius=3)
        pygame.draw.rect(surface, COLOR_WHITE, rect, width=1, border_radius=3)

        eye_y = py - self.PLAYER_HEIGHT // 2 + 5
        pygame.draw.circle(surface, COLOR_WHITE, (px + 2, eye_y), 2)
        pygame.draw.circle(surface, COLOR_BLACK, (px + 2, eye_y), 1)

    def _draw_hud(self, surface: pygame.Surface):
        mode_text = "[MODO MANIPULAÇÃO DO GRID 2x3]" if self.is_shifter_mode else "[MODO PLATAFORMA 2D]"
        mode_color = COLOR_GOLD if self.is_shifter_mode else COLOR_CYAN

        TextRenderer.draw_panel(surface, pygame.Rect(10, 8, 380, 26), bg_color=(20, 24, 34), border_color=mode_color, border_width=1)
        TextRenderer.draw_text(surface, f"SECRET 2: LEVEL SHIFTER - {mode_text}", 20, 14, size=16, color=mode_color)

        toggle_hint = "Pressione [TAB / SHIFT] para Alternar Modos"
        TextRenderer.draw_text(surface, toggle_hint, INTERNAL_WIDTH - 20, 14, size=15, color=COLOR_GOLD, align="topright")

        if self.is_level_cleared:
            win_box = pygame.Rect((INTERNAL_WIDTH - 360) // 2, (INTERNAL_HEIGHT - 60) // 2, 360, 60)
            TextRenderer.draw_panel(surface, win_box, bg_color=(25, 30, 45), border_color=COLOR_GOLD, border_width=2)
            TextRenderer.draw_text(surface, "PORTAL DE SAÍDA ALCANÇADO!", INTERNAL_WIDTH // 2, win_box.y + 12, size=18, color=COLOR_GOLD, align="center")
            TextRenderer.draw_text(surface, "[ESC] Voltar ao Santuário  |  [R] Jogar Novamente", INTERNAL_WIDTH // 2, win_box.y + 34, size=15, color=COLOR_WHITE, align="center")

        if self.is_shifter_mode:
            footer = "Setas/WASD: Mover Cursor  |  [ESPAÇO/E]: Selecionar & Trocar  |  [TAB]: Voltar à Ação"
        else:
            footer = "A/D: Correr  |  [ESPAÇO]: Pular  |  [TAB/SHIFT]: Modo Shifter  |  [ESC]: Menu"
        TextRenderer.draw_text(surface, footer, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 16, size=15, color=COLOR_LIGHT_GRAY, align="center")
