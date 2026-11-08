"""
SECRET STAGE 2: The Fractured Hypercube - Level Shifter 2x3.
Demonstrates 2x3 platform module manipulation combined with responsive 2D platforming physics.
Features:
- Solid containment frame boundaries (cannot jump around or bypass outside the 2x3 grid).
- Player module anchoring restriction (cannot move/swap the module currently occupied by the player).
- Hypercube Key quest (exit portal remains locked until the key in Module D is retrieved).
- Interactive Shifter Mode with cursor navigation and swapping.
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
    COLOR_PINK,
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ScreenShake, ParticleEmitter


class ShifterModule:
    """Individual 2x3 grid module holding an isolated layout of platform blocks."""
    MODULE_WIDTH = 180
    MODULE_HEIGHT = 135
    LERP_SPEED = 18.0

    KEY_LOCAL_X = 90
    KEY_LOCAL_Y = 48
    KEY_RADIUS = 7

    PORTAL_LOCAL_X = 140
    PORTAL_LOCAL_Y = 45
    PORTAL_RADIUS = 16

    def __init__(
        self,
        module_id: int,
        label: str,
        local_solids: list[pygame.Rect],
        has_spikes: bool = False,
        is_exit: bool = False,
        has_key: bool = False,
    ):
        self.module_id = module_id
        self.label = label
        self.local_solids = local_solids
        self.has_spikes = has_spikes
        self.is_exit = is_exit
        self.has_key = has_key
        self.key_collected = False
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

    def get_key_world_pos(self) -> tuple[float, float]:
        return self.current_x + self.KEY_LOCAL_X, self.current_y + self.KEY_LOCAL_Y

    def get_portal_world_pos(self) -> tuple[float, float]:
        return self.current_x + self.PORTAL_LOCAL_X, self.current_y + self.PORTAL_LOCAL_Y

    def draw(
        self,
        surface: pygame.Surface,
        is_selected: bool,
        is_cursor: bool,
        is_occupied_by_player: bool,
        has_hypercube_key: bool,
    ):
        rx = int(self.current_x)
        ry = int(self.current_y)
        rect = pygame.Rect(rx, ry, self.width, self.height)

        # Background
        if is_selected:
            bg_col = (50, 40, 75)
        elif is_occupied_by_player and is_cursor:
            bg_col = (45, 25, 30)  # Warning tint if hovered over occupied module
        else:
            bg_col = (20, 24, 38)
        pygame.draw.rect(surface, bg_col, rect)

        # Solid platforms
        for solid in self.local_solids:
            world_solid = solid.move(rx, ry)
            pygame.draw.rect(surface, (60, 70, 95), world_solid)
            pygame.draw.rect(surface, (95, 110, 150), world_solid, width=1)
            pygame.draw.line(
                surface,
                COLOR_CYAN,
                (world_solid.left, world_solid.top),
                (world_solid.right - 1, world_solid.top),
                2,
            )

        # Spikes
        if self.has_spikes:
            spike_y = ry + self.height - 10
            for sx in range(rx + 20, rx + self.width - 20, 16):
                pts = [(sx, spike_y + 10), (sx + 8, spike_y), (sx + 16, spike_y + 10)]
                pygame.draw.polygon(surface, COLOR_RED, pts)

        # Hypercube Key
        if self.has_key and not self.key_collected:
            kx, ky = self.get_key_world_pos()
            bob = math.sin(pygame.time.get_ticks() / 180.0) * 3
            draw_ky = int(ky + bob)
            draw_kx = int(kx)

            # Crystal key diamond silhouette
            key_pts = [
                (draw_kx, draw_ky - self.KEY_RADIUS),
                (draw_kx + self.KEY_RADIUS, draw_ky),
                (draw_kx, draw_ky + self.KEY_RADIUS),
                (draw_kx - self.KEY_RADIUS, draw_ky),
            ]
            pygame.draw.polygon(surface, COLOR_GOLD, key_pts)
            pygame.draw.polygon(surface, COLOR_WHITE, key_pts, width=1)
            pygame.draw.circle(surface, COLOR_CYAN, (draw_kx, draw_ky), 2)

        # Exit Portal
        if self.is_exit:
            px, py = self.get_portal_world_pos()
            int_px = int(px)
            int_py = int(py)

            if has_hypercube_key:
                # Active unlocked portal
                pulse = math.sin(pygame.time.get_ticks() / 200.0) * 3
                portal_radius = int(self.PORTAL_RADIUS + pulse)
                pygame.draw.circle(surface, COLOR_GOLD, (int_px, int_py), portal_radius, width=3)
                pygame.draw.circle(surface, COLOR_PURPLE, (int_px, int_py), 9)
                pygame.draw.circle(surface, COLOR_CYAN, (int_px, int_py), 4)
            else:
                # Locked portal with red lock indicator
                pygame.draw.circle(surface, (80, 50, 60), (int_px, int_py), self.PORTAL_RADIUS, width=2)
                pygame.draw.circle(surface, (30, 20, 25), (int_px, int_py), self.PORTAL_RADIUS - 3)
                # Lock padlock glyph
                lock_rect = pygame.Rect(int_px - 4, int_py - 2, 8, 7)
                pygame.draw.rect(surface, COLOR_RED, lock_rect)
                pygame.draw.circle(surface, COLOR_RED, (int_px, int_py - 4), 3, width=1)

        # Frame border highlighting
        if is_selected:
            border_col = COLOR_GOLD
            border_w = 3
        elif is_cursor:
            border_col = COLOR_RED if is_occupied_by_player else COLOR_CYAN
            border_w = 3
        else:
            border_col = (35, 42, 60)
            border_w = 1

        pygame.draw.rect(surface, border_col, rect, width=border_w)

        # Corner module identifier
        label_col = COLOR_GOLD if is_selected else COLOR_LIGHT_GRAY
        TextRenderer.draw_text(surface, f"[{self.label}]", rx + 8, ry + 6, size=15, color=label_col)

        # Tag if occupied
        if is_occupied_by_player:
            TextRenderer.draw_text(
                surface,
                "VOCÊ ESTÁ AQUI",
                rx + self.width - 8,
                ry + 6,
                size=12,
                color=COLOR_CYAN,
                align="topright",
            )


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

    CONTAINMENT_WALL_THICKNESS = 40

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        self.total_grid_w = self.GRID_COLS * self.MODULE_WIDTH + (self.GRID_COLS - 1) * self.MODULE_GAP
        self.total_grid_h = self.GRID_ROWS * self.MODULE_HEIGHT + (self.GRID_ROWS - 1) * self.MODULE_GAP
        self.grid_origin_x = (INTERNAL_WIDTH - self.total_grid_w) // 2
        self.grid_origin_y = 45

        # Create outer perimeter containment walls (prevent jumping outside the grid)
        self.boundary_solids = self._build_boundary_solids()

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

    def _build_boundary_solids(self) -> list[pygame.Rect]:
        """Builds solid barriers around the top, left, and right of the 2x3 frame."""
        thick = self.CONTAINMENT_WALL_THICKNESS

        # Top ceiling barrier
        top_ceiling = pygame.Rect(0, 0, INTERNAL_WIDTH, self.grid_origin_y)

        # Left containment wall
        left_wall = pygame.Rect(0, 0, self.grid_origin_x, INTERNAL_HEIGHT)

        # Right containment wall
        right_wall_x = self.grid_origin_x + self.total_grid_w
        right_wall = pygame.Rect(right_wall_x, 0, INTERNAL_WIDTH - right_wall_x, INTERNAL_HEIGHT)

        return [top_ceiling, left_wall, right_wall]

    def _create_modules(self) -> list[ShifterModule]:
        # Module 0 (A): Spawn module with elevated step
        m0 = ShifterModule(0, "A", [
            pygame.Rect(0, 115, 180, 20),
            pygame.Rect(80, 85, 60, 12),
        ])

        # Module 1 (B): Ascending floating platforms
        m1 = ShifterModule(1, "B", [
            pygame.Rect(15, 95, 50, 12),
            pygame.Rect(75, 65, 50, 12),
            pygame.Rect(130, 40, 45, 12),
        ])

        # Module 2 (C): High elevation walkway with center gap
        m2 = ShifterModule(2, "C", [
            pygame.Rect(0, 40, 60, 12),
            pygame.Rect(90, 80, 70, 12),
            pygame.Rect(120, 115, 60, 20),
        ])

        # Module 3 (D): Spiked pit with floating center platform holding the HYPERCUBE KEY
        m3 = ShifterModule(3, "D", [
            pygame.Rect(0, 115, 40, 20),
            pygame.Rect(140, 115, 40, 20),
            pygame.Rect(45, 70, 90, 12),
        ], has_spikes=True, has_key=True)

        # Module 4 (E): Dual vertical columns
        m4 = ShifterModule(4, "E", [
            pygame.Rect(20, 50, 40, 85),
            pygame.Rect(110, 50, 40, 85),
        ])

        # Module 5 (F): Exit portal chamber
        m5 = ShifterModule(5, "F", [
            pygame.Rect(0, 115, 80, 20),
            pygame.Rect(90, 75, 90, 60),
        ], is_exit=True)

        return [m0, m1, m2, m3, m4, m5]

    def _get_player_module(self) -> ShifterModule | None:
        """Finds the module currently containing the player's position."""
        for mod in self.modules:
            if mod.contains_point(self.player_x, self.player_y):
                return mod
        return None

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
        for r in range(self.GRID_ROWS):
            for c in range(self.GRID_COLS):
                module = self.grid[r][c]
                target_x = self.grid_origin_x + c * (self.MODULE_WIDTH + self.MODULE_GAP)
                target_y = self.grid_origin_y + r * (self.MODULE_HEIGHT + self.MODULE_GAP)
                module.set_target(target_x, target_y, snap=snap)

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
                self.particles.burst(self.player_x, self.player_y, count=10, color=COLOR_GOLD, speed=60.0)

        if self.is_shifter_mode:
            self._update_shifter_mode(dt)
        else:
            self._update_platformer_mode(dt)

    def _trigger_warning(self, message: str):
        self.warning_text = message
        self.warning_timer = 1.6
        self.shake.trigger(0.12, 2.5)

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
            player_module = self._get_player_module()

            # Rule: Disallow moving the module currently occupied by the player
            if clicked_module == player_module:
                self._trigger_warning("BLOQUEADO: NÃO É POSSÍVEL MOVER O MÓDULO EM QUE VOCÊ ESTÁ!")
                return

            if self.selected_module is None:
                # First click: select module
                self.selected_module = clicked_module
                self.selected_pos = (self.cursor_row, self.cursor_col)
                self.shake.trigger(0.08, 1.5)
            elif self.selected_module == clicked_module:
                # Deselect
                self.selected_module = None
                self.selected_pos = None
            else:
                # Second click: Attempt swap
                r1, c1 = self.selected_pos
                r2, c2 = self.cursor_row, self.cursor_col

                # Double check neither module is the player's current module
                if self.selected_module == player_module or clicked_module == player_module:
                    self._trigger_warning("BLOQUEADO: NÃO É POSSÍVEL MOVER O MÓDULO EM QUE VOCÊ ESTÁ!")
                    self.selected_module = None
                    self.selected_pos = None
                    return

                # Swap modules in logical matrix
                self.grid[r1][c1], self.grid[r2][c2] = self.grid[r2][c2], self.grid[r1][c1]
                self._update_module_target_positions(snap=False)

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
            self.particles.burst(
                self.player_x,
                self.player_y + self.PLAYER_HEIGHT / 2,
                count=6,
                color=COLOR_CYAN,
                speed=50.0,
            )

        # 4. Axis-separated collisions against module solids AND outer boundary barriers
        all_solids = list(self.boundary_solids)
        for mod in self.modules:
            all_solids.extend(mod.get_world_solids())

        half_w = self.PLAYER_WIDTH / 2
        half_h = self.PLAYER_HEIGHT / 2

        # X-axis move & collide
        self.player_x += self.vx * dt
        p_rect_x = pygame.Rect(
            int(self.player_x - half_w),
            int(self.player_y - half_h),
            self.PLAYER_WIDTH,
            self.PLAYER_HEIGHT,
        )
        for s in all_solids:
            if p_rect_x.colliderect(s):
                if self.vx > 0:
                    self.player_x = s.left - half_w
                elif self.vx < 0:
                    self.player_x = s.right + half_w
                self.vx = 0

        # Y-axis move & collide
        self.player_y += self.vy * dt
        self.is_grounded = False
        p_rect_y = pygame.Rect(
            int(self.player_x - half_w),
            int(self.player_y - half_h),
            self.PLAYER_WIDTH,
            self.PLAYER_HEIGHT,
        )
        for s in all_solids:
            if p_rect_y.colliderect(s):
                if self.vy > 0:
                    self.player_y = s.top - half_h
                    self.vy = 0
                    self.is_grounded = True
                elif self.vy < 0:
                    self.player_y = s.bottom + half_h
                    self.vy = 0

        # 5. Check Hypercube Key Collection
        for mod in self.modules:
            if mod.has_key and not mod.key_collected:
                kx, ky = mod.get_key_world_pos()
                if math.hypot(self.player_x - kx, self.player_y - ky) < 18.0:
                    mod.key_collected = True
                    self.has_key = True
                    self.shake.trigger(0.20, 3.5)
                    self.particles.burst(kx, ky, count=25, color=COLOR_GOLD, speed=140.0, size=3.5)
                    self._trigger_warning("CHAVE DO HIPERCUBO COLETADA! O PORTAL ESTÁ DESTRANCADO!")

        # 6. Fall out of bottom reset
        bottom_limit = self.grid_origin_y + self.total_grid_h + 30
        if self.player_y > bottom_limit:
            self.shake.trigger(0.2, 4.0)
            self._reset_player_position()

        # 7. Exit portal check
        exit_mod = self.modules[5]
        portal_x, portal_y = exit_mod.get_portal_world_pos()
        dist_to_portal = math.hypot(self.player_x - portal_x, self.player_y - portal_y)

        if dist_to_portal < 22.0:
            if self.has_key:
                # Key collected: level complete!
                self.is_level_cleared = True
                self.game_state.flags["secret_02_cleared"] = True
                self.shake.trigger(0.35, 5.0)
                self.particles.burst(portal_x, portal_y, count=36, color=COLOR_GOLD, speed=160.0, size=4.0)
            else:
                # Key missing: show locked message
                if self.warning_timer <= 0.0:
                    self._trigger_warning("PORTAL TRANCADO! ENCONTRE A CHAVE NO MÓDULO [D] PRIMEIRO!")

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()
        surface.fill((10, 12, 18))

        # Draw containment frame perimeter around 2x3 grid
        frame_rect = pygame.Rect(
            self.grid_origin_x - 3 + off_x,
            self.grid_origin_y - 3 + off_y,
            self.total_grid_w + 6,
            self.total_grid_h + 6,
        )
        pygame.draw.rect(surface, (45, 55, 75), frame_rect, width=3)
        pygame.draw.rect(surface, (25, 30, 45), frame_rect.inflate(6, 6), width=2)

        # Draw outer boundary solid fills
        for b in self.boundary_solids:
            draw_b = b.move(off_x, off_y)
            pygame.draw.rect(surface, (14, 16, 24), draw_b)
            # Hazard border stripes on outer boundaries
            pygame.draw.rect(surface, (28, 34, 48), draw_b, width=2)

        # Identify which module contains the player
        player_module = self._get_player_module()

        # Draw all 6 modules
        for r in range(self.GRID_ROWS):
            for c in range(self.GRID_COLS):
                mod = self.grid[r][c]
                is_selected = (self.selected_module == mod)
                is_cursor = (self.is_shifter_mode and self.cursor_row == r and self.cursor_col == c)
                is_occupied = (mod == player_module)
                mod.draw(surface, is_selected, is_cursor, is_occupied, self.has_key)

        self.particles.draw(surface, off_x, off_y)
        self._draw_player(surface, off_x, off_y)

        # Shifter mode overlay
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

        # Header Banner
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(10, 8, 380, 26),
            bg_color=(20, 24, 34),
            border_color=mode_color,
            border_width=1,
        )
        TextRenderer.draw_text(surface, f"SECRET 2: LEVEL SHIFTER - {mode_text}", 20, 14, size=16, color=mode_color)

        # Key Status indicator in top right
        key_color = COLOR_GOLD if self.has_key else COLOR_MID_GRAY
        key_label = "CHAVE: OBTIDA" if self.has_key else "CHAVE: NÃO ENCONTRADA"
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(INTERNAL_WIDTH - 220, 8, 210, 26),
            bg_color=(20, 24, 34),
            border_color=key_color,
            border_width=1,
        )
        TextRenderer.draw_text(surface, f"[{key_label}]", INTERNAL_WIDTH - 115, 14, size=14, color=key_color, align="center")

        # Warning / Alert tooltip banner
        if self.warning_text and self.warning_timer > 0:
            box_w = 460
            box_h = 30
            box_x = (INTERNAL_WIDTH - box_w) // 2
            box_y = self.grid_origin_y + self.total_grid_h - 35
            TextRenderer.draw_panel(
                surface,
                pygame.Rect(box_x, box_y, box_w, box_h),
                bg_color=(35, 18, 24),
                border_color=COLOR_RED if not self.has_key else COLOR_GOLD,
                border_width=2,
            )
            TextRenderer.draw_text(
                surface,
                self.warning_text,
                INTERNAL_WIDTH // 2,
                box_y + 8,
                size=14,
                color=COLOR_WHITE,
                align="center",
            )

        # Victory Banner
        if self.is_level_cleared:
            win_box = pygame.Rect((INTERNAL_WIDTH - 380) // 2, (INTERNAL_HEIGHT - 65) // 2, 380, 65)
            TextRenderer.draw_panel(surface, win_box, bg_color=(25, 30, 45), border_color=COLOR_GOLD, border_width=2)
            TextRenderer.draw_text(surface, "PORTAL DO HIPERCUBO ALCANÇADO!", INTERNAL_WIDTH // 2, win_box.y + 14, size=18, color=COLOR_GOLD, align="center")
            TextRenderer.draw_text(surface, "[ESC] Voltar ao Santuário  |  [R] Jogar Novamente", INTERNAL_WIDTH // 2, win_box.y + 38, size=15, color=COLOR_WHITE, align="center")

        # Controls Footer
        if self.is_shifter_mode:
            footer = "Setas/WASD: Mover Cursor  |  [ESPAÇO/E]: Selecionar & Trocar  |  [TAB]: Voltar à Ação"
        else:
            footer = "A/D: Correr  |  [ESPAÇO]: Pular  |  [TAB/SHIFT]: Modo Shifter  |  [ESC]: Menu"
        TextRenderer.draw_text(surface, footer, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 16, size=15, color=COLOR_LIGHT_GRAY, align="center")
