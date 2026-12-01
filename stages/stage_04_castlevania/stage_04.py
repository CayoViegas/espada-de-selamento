"""
STAGE 4: Citadel of the Forgotten (Cidadela dos Esquecidos).
Genre-Shifter: Mega Man X/Zero Mobility + Castlevania Gothic Action Platformer.
Step 1: Platforming Physics & 3-Hit Sword Combo Prototype:
- Conflict-free controls: Arrows (move), Z (jump / wall-jump), X (3-hit sword combo), A (dash).
- Variable jump height, coyote time, jump buffering, one-way platform drop-through (Down + Z).
- Ground Dash with afterimages, Dash-Jump momentum, Wall-Slide, and Wall-Jump / Wall Dash-Jump.
- 3-step chained sword combo (Cut 1 -> Cut 2 -> Cut 3 Finisher) + Air Slash with hitstop & feedback.
- Gothic training courtyard with wall-jump shaft, one-way platforms, and reactive training dummies.
"""
from dataclasses import dataclass
import math
import pygame
from core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_BLACK,
    COLOR_LIGHT_GRAY,
    COLOR_GREEN,
    COLOR_ORANGE,
    COLOR_PINK,
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ScreenShake, ParticleEmitter
from stages.stage_04_castlevania.player_controller import CitadelPlayer


@dataclass
class FloatingPopup:
    """Floating combat number or callout rising above struck targets."""
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    timer: float
    max_timer: float


class TrainingDummy:
    """Reactive Gothic training scarecrow for calibrating the 3-hit sword combo."""
    WIDTH = 20
    HEIGHT = 34
    FLASH_DURATION = 0.14
    RECOIL_DECAY = 12.0

    def __init__(self, x: float, ground_y: float):
        self.x = x
        self.ground_y = ground_y
        self.flash_timer = 0.0
        self.recoil_x = 0.0
        self.total_hits_in_chain = 0
        self.total_damage_in_chain = 0
        self.chain_reset_timer = 0.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.ground_y - self.HEIGHT),
            self.WIDTH,
            self.HEIGHT,
        )

    def on_hit(self, damage: int, facing: int, is_finisher: bool):
        """Triggers hit flash, recoil impulse, and updates the live combo chain counter."""
        self.flash_timer = self.FLASH_DURATION
        self.recoil_x = facing * (10.0 if is_finisher else 5.0)
        self.total_hits_in_chain += 1
        self.total_damage_in_chain += damage
        self.chain_reset_timer = 1.6

    def update(self, dt: float):
        if self.flash_timer > 0:
            self.flash_timer -= dt
        if abs(self.recoil_x) > 0.1:
            self.recoil_x *= max(0.0, 1.0 - self.RECOIL_DECAY * dt)
        else:
            self.recoil_x = 0.0
        if self.chain_reset_timer > 0:
            self.chain_reset_timer -= dt
            if self.chain_reset_timer <= 0:
                self.total_hits_in_chain = 0
                self.total_damage_in_chain = 0

    def draw(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        dx = int(self.x + self.recoil_x - cam_x)
        dy = int(self.ground_y - cam_y)

        # Wooden post
        pygame.draw.rect(surface, (85, 58, 40), (dx - 3, dy - self.HEIGHT, 6, self.HEIGHT))
        # Crossbar arms
        pygame.draw.rect(surface, (85, 58, 40), (dx - 12, dy - 24, 24, 4))

        # Armored torso dummy
        body_col = COLOR_WHITE if self.flash_timer > 0 else (110, 95, 85)
        border_col = COLOR_GOLD if self.flash_timer > 0 else (55, 45, 40)
        torso = pygame.Rect(dx - 8, dy - 26, 16, 16)
        pygame.draw.rect(surface, body_col, torso, border_radius=3)
        pygame.draw.rect(surface, border_col, torso, width=1, border_radius=3)

        # Helmet head
        head_col = COLOR_WHITE if self.flash_timer > 0 else (130, 120, 125)
        pygame.draw.circle(surface, head_col, (dx, dy - 31), 6)
        pygame.draw.circle(surface, border_col, (dx, dy - 31), 6, width=1)
        # Visor slit
        pygame.draw.line(surface, COLOR_BLACK, (dx - 4, dy - 31), (dx + 4, dy - 31), 2)

        # Live Combo Chain Readout above dummy
        if self.total_hits_in_chain > 0:
            label = f"{self.total_hits_in_chain} HITS ({self.total_damage_in_chain} DANO)"
            col = COLOR_GOLD if self.total_hits_in_chain >= 3 else COLOR_CYAN
            TextRenderer.draw_text(surface, label, dx, dy - self.HEIGHT - 16, size=12, color=col, align="center")


class Stage04Castlevania(BaseStage):
    """Stage 4: Citadel of the Forgotten - Step 1 Platforming & 3-Hit Sword Combo Courtyard."""
    WORLD_WIDTH = 960
    WORLD_HEIGHT = INTERNAL_HEIGHT
    GROUND_Y = 304

    CAMERA_SMOOTH_SPEED = 10.0
    HITSTOP_NORMAL = 2
    HITSTOP_FINISHER = 4

    # Gothic Citadel Palette
    COLOR_SKY_TOP = (16, 12, 26)
    COLOR_SKY_MID = (32, 18, 42)
    COLOR_MOON = (238, 226, 205)
    COLOR_SILHOUETTE_FAR = (24, 16, 36)
    COLOR_SILHOUETTE_NEAR = (34, 24, 48)
    COLOR_STONE_FILL = (56, 52, 68)
    COLOR_STONE_TOP = (92, 86, 112)
    COLOR_STONE_BORDER = (28, 24, 38)
    COLOR_PLATFORM_WOOD = (112, 74, 52)
    COLOR_PLATFORM_HIGHLIGHT = (158, 112, 78)

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        self.player = CitadelPlayer(90.0, float(self.GROUND_Y))
        self.camera_x = 0.0
        self.camera_y = 0.0

        # World Geometry
        self.solids: list[pygame.Rect] = []
        self.one_way_platforms: list[pygame.Rect] = []
        self.dummies: list[TrainingDummy] = []
        self.popups: list[FloatingPopup] = []

        # Visual Juice
        self.shake = ScreenShake()
        self.particles = ParticleEmitter()
        self.hitstop = 0

        self._build_training_courtyard()

    def _build_training_courtyard(self):
        """Constructs the Step 1 test arena with wall-jump shafts, one-way ledges, and dummies."""
        self.solids = [
            # Main ground floor
            pygame.Rect(0, self.GROUND_Y, self.WORLD_WIDTH, self.WORLD_HEIGHT - self.GROUND_Y),
            # Left & Right perimeter fortress walls
            pygame.Rect(0, 0, 20, self.WORLD_HEIGHT),
            pygame.Rect(self.WORLD_WIDTH - 20, 0, 20, self.WORLD_HEIGHT),
            # Wall-jump twin pillars (shaft width = 84 px, ideal for alternating wall-jumps!)
            pygame.Rect(380, 126, 24, self.GROUND_Y - 126),
            pygame.Rect(488, 96, 24, self.GROUND_Y - 96),
            # Elevated stone bastion on the right
            pygame.Rect(610, 210, 180, self.GROUND_Y - 210),
        ]

        self.one_way_platforms = [
            # Step-up platforms near spawn (test variable jump + Down+Z drop-through)
            pygame.Rect(140, 244, 88, 10),
            pygame.Rect(256, 192, 92, 10),
            # Upper bridge connecting right wall-jump pillar to the right bastion
            pygame.Rect(512, 136, 98, 10),
            # High aerial balcony (test Dash-Jump & Air Slash!)
            pygame.Rect(740, 148, 110, 10),
        ]

        self.dummies = [
            TrainingDummy(260.0, float(self.GROUND_Y)),
            TrainingDummy(700.0, 210.0),
        ]

    def enter(self, previous_stage_id: str | None = None):
        """Resets player, camera, and training dummies when entering Stage 4."""
        self.player.reset(90.0, float(self.GROUND_Y))
        self.camera_x = 0.0
        self.camera_y = 0.0
        self.hitstop = 0
        self.popups.clear()
        self._build_training_courtyard()

    def exit(self):
        pass

    def handle_event(self, event: pygame.event.Event):
        pass

    def update(self, dt: float):
        # Universal Menu & Reset shortcuts
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return

        if self.input_manager.just_pressed("RESET"):
            self.enter()
            return

        # Hitstop frame freeze for crisp sword impact feel
        if self.hitstop > 0:
            self.hitstop -= 1
            return

        self.shake.update(dt)
        self.particles.update(dt)

        # 1. Update Mega Man X/Zero Player Controller & 3-Hit Sword Combo
        self.player.update(dt, self.input_manager, self.solids, self.one_way_platforms, self.particles)

        # 2. Update Training Dummies & Sword Hit Detection
        self._update_combat_targets(dt)

        # 3. Update Floating Damage Popups
        alive_popups: list[FloatingPopup] = []
        for pop in self.popups:
            pop.timer -= dt
            pop.y -= 28.0 * dt
            if pop.timer > 0:
                alive_popups.append(pop)
        self.popups = alive_popups

        # 4. Smooth Camera Tracking (clamped to world bounds)
        target_cam_x = max(0.0, min(float(self.WORLD_WIDTH - INTERNAL_WIDTH), self.player.x - INTERNAL_WIDTH * 0.42))
        self.camera_x += (target_cam_x - self.camera_x) * min(1.0, self.CAMERA_SMOOTH_SPEED * dt)

    def _update_combat_targets(self, dt: float):
        """Checks active sword hitboxes against dummies and applies feedback."""
        for dummy in self.dummies:
            dummy.update(dt)

            if self.player.is_attacking and self.player.sword_hitbox:
                dummy_id = id(dummy)
                if dummy_id not in self.player.hit_targets_this_swing:
                    if self.player.sword_hitbox.colliderect(dummy.get_rect()):
                        self.player.hit_targets_this_swing.add(dummy_id)
                        damage = self.player.current_attack_damage
                        is_finisher = (self.player.combo_step == CitadelPlayer.COMBO_CUT_3)

                        dummy.on_hit(damage, self.player.facing, is_finisher)
                        self.hitstop = self.HITSTOP_FINISHER if is_finisher else self.HITSTOP_NORMAL
                        self.shake.trigger(duration=0.16 if is_finisher else 0.08, magnitude=4.5 if is_finisher else 2.2)

                        hit_col = COLOR_GOLD if is_finisher else COLOR_CYAN
                        self.particles.burst(dummy.x, dummy.ground_y - 20, count=18 if is_finisher else 9, color=hit_col, speed=150.0, size=3.0)

                        pop_text = f"-{damage} FINALIZADOR!" if is_finisher else f"-{damage}"
                        self.popups.append(
                            FloatingPopup(dummy.x, dummy.ground_y - 38, pop_text, hit_col, 0.65, 0.65)
                        )

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()
        cam_x = int(self.camera_x) - off_x
        cam_y = int(self.camera_y) - off_y

        # 1. Gothic Moonlit Sky & Parallax Castle Silhouettes
        self._draw_background(surface, cam_x, off_y)

        # 2. Solid Stone Architecture
        self._draw_solids(surface, cam_x, cam_y)

        # 3. One-Way Platforms
        self._draw_one_way_platforms(surface, cam_x, cam_y)

        # 4. World Hints (Wall-Jump Shaft & Platform labels)
        self._draw_world_hints(surface, cam_x, cam_y)

        # 5. Training Dummies
        for dummy in self.dummies:
            dummy.draw(surface, cam_x, cam_y)

        # 6. Hero Player + Sword Slash Arcs
        self.player.draw(surface, cam_x, cam_y)

        # 7. Particles
        self.particles.draw(surface, -cam_x, -cam_y)

        # 8. Floating Damage Numbers
        for pop in self.popups:
            TextRenderer.draw_text(surface, pop.text, int(pop.x - cam_x), int(pop.y - cam_y), size=14, color=pop.color, align="center")

        # 9. HUD & Combo Gauge
        self._draw_hud(surface)

    def _draw_background(self, surface: pygame.Surface, cam_x: int, off_y: int):
        """Renders Castlevania-inspired moonlit twilight sky and parallax cathedral spires."""
        surface.fill(self.COLOR_SKY_TOP)
        pygame.draw.rect(surface, self.COLOR_SKY_MID, (0, INTERNAL_HEIGHT // 2, INTERNAL_WIDTH, INTERNAL_HEIGHT // 2))

        # Giant Gothic Full Moon
        moon_x = 510 - int(cam_x * 0.08)
        moon_y = 72 + off_y
        halo = pygame.Surface((96, 96), pygame.SRCALPHA)
        pygame.draw.circle(halo, (220, 200, 180, 35), (48, 48), 44)
        surface.blit(halo, (moon_x - 48, moon_y - 48))
        pygame.draw.circle(surface, self.COLOR_MOON, (moon_x, moon_y), 28)

        # Far parallax cathedral towers (factor 0.2)
        far_x = int(cam_x * 0.2)
        for tx in range(40, 960, 140):
            sx = tx - far_x
            pygame.draw.rect(surface, self.COLOR_SILHOUETTE_FAR, (sx, 140, 48, 170))
            pygame.draw.polygon(surface, self.COLOR_SILHOUETTE_FAR, [(sx - 4, 140), (sx + 24, 92), (sx + 52, 140)])

        # Near parallax battlements (factor 0.45)
        near_x = int(cam_x * 0.45)
        for bx in range(0, 1100, 96):
            sx = bx - near_x
            pygame.draw.rect(surface, self.COLOR_SILHOUETTE_NEAR, (sx, 215, 68, 95))
            # Glowing gothic stained-glass window slit
            pygame.draw.rect(surface, (110, 45, 70), (sx + 28, 232, 10, 24), border_radius=4)

    def _draw_solids(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        """Renders solid stone floors, walls, and castle masonry pillars."""
        for s in self.solids:
            draw_r = s.move(-cam_x, -cam_y)
            pygame.draw.rect(surface, self.COLOR_STONE_FILL, draw_r)
            # Top stone trim
            pygame.draw.rect(surface, self.COLOR_STONE_TOP, (draw_r.left, draw_r.top, draw_r.width, min(5, draw_r.height)))
            pygame.draw.rect(surface, self.COLOR_STONE_BORDER, draw_r, width=2)

            # Subtle brick courses on wider surfaces
            for by in range(draw_r.top + 16, draw_r.bottom, 16):
                pygame.draw.line(surface, self.COLOR_STONE_BORDER, (draw_r.left + 2, by), (draw_r.right - 2, by), 1)

    def _draw_one_way_platforms(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        """Renders drop-through wooden/stone scaffold ledges."""
        for plat in self.one_way_platforms:
            draw_p = plat.move(-cam_x, -cam_y)
            pygame.draw.rect(surface, self.COLOR_PLATFORM_WOOD, draw_p, border_radius=2)
            pygame.draw.line(surface, self.COLOR_PLATFORM_HIGHLIGHT, (draw_p.left + 1, draw_p.top + 1), (draw_p.right - 1, draw_p.top + 1), 2)
            pygame.draw.rect(surface, COLOR_BLACK, draw_p, width=1, border_radius=2)

    def _draw_world_hints(self, surface: pygame.Surface, cam_x: int, cam_y: int):
        """Draws subtle diegetic practice hints inside the courtyard."""
        TextRenderer.draw_text(surface, "TESTE COMBO [X-X-X]", 260 - cam_x, 236 - cam_y, size=12, color=COLOR_LIGHT_GRAY, align="center")
        TextRenderer.draw_text(surface, "WALL-JUMP [Z]", 446 - cam_x, 180 - cam_y, size=12, color=COLOR_CYAN, align="center")
        TextRenderer.draw_text(surface, "DASH-JUMP [A + Z]", 560 - cam_x, 114 - cam_y, size=12, color=COLOR_GOLD, align="center")

    def _draw_hud(self, surface: pygame.Surface):
        """Draws top title, mobility state badge, live 3-cut combo gauge, and controls bar."""
        # Top-Left Title & Mobility Telemetry
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(14, 10, 290, 44),
            bg_color=(20, 16, 30),
            border_color=COLOR_PURPLE,
            border_width=1,
        )
        TextRenderer.draw_text(surface, "STAGE 4: CIDADELA DOS ESQUECIDOS", 24, 16, size=14, color=COLOR_GOLD)
        state_col = COLOR_CYAN if self.player.is_dashing or self.player.is_dash_jumping else COLOR_LIGHT_GRAY
        TextRenderer.draw_text(surface, f"Estado: {self.player.state_label}", 24, 34, size=13, color=state_col)

        # Top-Right Live 3-Hit Combo Gauge
        combo_x = INTERNAL_WIDTH - 204
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(combo_x, 10, 190, 44),
            bg_color=(20, 16, 30),
            border_color=COLOR_GOLD if self.player.combo_step == CitadelPlayer.COMBO_CUT_3 else COLOR_MID_GRAY,
            border_width=1,
        )
        TextRenderer.draw_text(surface, "COMBO DE ESPADA", combo_x + 95, 15, size=12, color=COLOR_LIGHT_GRAY, align="center")

        active_step = self.player.combo_step
        chained_step = self.player.last_ground_cut if self.player.combo_window_timer > 0 else 0
        for idx, (label, step_id, col) in enumerate([
            ("1", CitadelPlayer.COMBO_CUT_1, COLOR_CYAN),
            ("2", CitadelPlayer.COMBO_CUT_2, CitadelPlayer.COLOR_CUT_2),
            ("3!", CitadelPlayer.COMBO_CUT_3, COLOR_GOLD),
        ]):
            bx = combo_x + 18 + idx * 56
            by = 30
            is_lit = (active_step == step_id) or (chained_step >= step_id and active_step == 0)
            fill = col if is_lit else (32, 28, 44)
            txt_col = COLOR_BLACK if is_lit else COLOR_MID_GRAY
            pygame.draw.rect(surface, fill, (bx, by, 44, 18), border_radius=3)
            pygame.draw.rect(surface, col if is_lit else COLOR_DARK_GRAY, (bx, by, 44, 18), width=1, border_radius=3)
            TextRenderer.draw_text(surface, label, bx + 22, by + 3, size=12, color=txt_col, align="center")

        # Bottom Controls Bar
        TextRenderer.draw_panel(
            surface,
            pygame.Rect((INTERNAL_WIDTH - 590) // 2, INTERNAL_HEIGHT - 22, 590, 19),
            bg_color=(18, 14, 26),
            border_color=(60, 48, 82),
            border_width=1,
        )
        hint = "[SETAS] Mover   [Z] Pular/Wall-Jump   [▼+Z] Descer   [X] Combo 1-2-3   [A] Dash   [R] Reset   [ESC] Menu"
        TextRenderer.draw_text(surface, hint, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 17, size=12, color=COLOR_LIGHT_GRAY, align="center")
