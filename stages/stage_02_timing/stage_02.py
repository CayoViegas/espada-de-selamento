"""
STAGE 2: Sacred Ruins (Ruínas Sagradas).
Genre-Shifter: Atmospheric side-scrolling walk transitioning into a full-screen Timing Hero 1v1 boss duel.
Boss: Dark Scythe (A Foice Sombria).
Features:
- Full-screen retro arcade duel scale.
- Fixed player combat stance with directional dodge steps:
  - UP (Seta Cima): Jump dodge over low scythe sweeps.
  - DOWN (Seta Baixo): Duck dodge under high horizontal slashes.
  - BACK (Seta Esquerda): Step back to evade vertical slams.
- Parry on [Z]: Precise timing deflections against rhythm combo slashes, building boss posture stagger.
- Attack on [X]: Swift counter-strikes and massive critical hits against staggered boss.
- Second Cosmic Seal reward upon defeating Dark Scythe.
"""
import math
import random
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
    COLOR_BLUE,
    COLOR_PINK,
    COLOR_ORANGE,
)
from stages.base_stage import BaseStage
from shared.ui.text_renderer import TextRenderer
from shared.fx.effects import ScreenShake, ParticleEmitter
from stages.stage_02_timing.boss_dark_scythe import BossDarkScythe
from stages.stage_02_timing.duel_hud import DuelHUD


class Stage02Timing(BaseStage):
    """Stage 2: Sacred Ruins - Timing Hero duel against Dark Scythe."""
    # Arena & Floor Geometry
    GROUND_Y = 285.0
    ARENA_WIDTH = INTERNAL_WIDTH
    ARENA_HEIGHT = INTERNAL_HEIGHT

    # Player Dimensions & Base Combat Stance
    PLAYER_WIDTH = 34
    PLAYER_HEIGHT = 64
    PLAYER_BASE_X = 150.0
    PLAYER_BASE_Y = 285.0
    PLAYER_MAX_HP = 6
    PLAYER_INVULN_TIME = 0.90

    # Dodge Dynamics
    DODGE_NONE = 0
    DODGE_UP = 1       # Jump evasion
    DODGE_DOWN = 2     # Duck evasion
    DODGE_BACK = 3     # Backward step evasion

    DODGE_UP_OFFSET = -65.0
    DODGE_DOWN_OFFSET = 14.0
    DODGE_BACK_OFFSET = -70.0

    DODGE_PEAK_TIME = 0.22
    DODGE_RETURN_TIME = 0.14
    DODGE_TOTAL_TIME = DODGE_PEAK_TIME + DODGE_RETURN_TIME

    # Combat Timings
    PARRY_WINDOW = 0.22
    PARRY_COOLDOWN = 0.26
    SWORD_ATTACK_DURATION = 0.20
    SWORD_REACH = 160

    # Stage States
    STATE_WALK = 0
    STATE_CUTSCENE = 1
    STATE_DUEL = 2
    STATE_VICTORY = 3
    STATE_GAME_OVER = 4

    def __init__(self, scene_manager, game_state, input_manager):
        super().__init__(scene_manager, game_state, input_manager)

        self.state = self.STATE_WALK
        self.camera_x = 0.0

        # Player Walk State
        self.walk_x = 60.0
        self.walk_speed = 130.0

        # Player Duel Combat State
        self.player_hp = self.PLAYER_MAX_HP
        self.invulnerable_timer = 0.0

        # Dodge State Machine
        self.dodge_state = self.DODGE_NONE
        self.dodge_timer = 0.0

        # Parry & Attack States
        self.is_parrying = False
        self.parry_timer = 0.0
        self.parry_cooldown = 0.0

        self.is_attacking = False
        self.attack_timer = 0.0

        # Boss & HUD
        self.boss = BossDarkScythe(490.0, self.GROUND_Y)
        self.hud = DuelHUD()

        # Visual juice
        self.shake = ScreenShake()
        self.particles = ParticleEmitter()
        self.hitstop = 0

        # Cutscene & Seal
        self.cutscene_timer = 0.0
        self.seal_collected = False

        self._reset_to_walk()

    def _reset_to_walk(self):
        """Resets stage to the start of the walking introduction."""
        self.state = self.STATE_WALK
        self.camera_x = 0.0
        self.walk_x = 60.0
        self.player_hp = self.PLAYER_MAX_HP
        self.invulnerable_timer = 0.0

        self.dodge_state = self.DODGE_NONE
        self.dodge_timer = 0.0

        self.is_parrying = False
        self.parry_timer = 0.0
        self.parry_cooldown = 0.0

        self.is_attacking = False
        self.attack_timer = 0.0

        self.boss = BossDarkScythe(490.0, self.GROUND_Y)
        self.seal_collected = False
        self.cutscene_timer = 0.0

    def _start_duel_instant(self):
        """Resets combat state directly into the duel arena (used for quick restart upon death)."""
        self.state = self.STATE_DUEL
        self.camera_x = 0.0
        self.player_hp = self.PLAYER_MAX_HP
        self.invulnerable_timer = 0.0

        self.dodge_state = self.DODGE_NONE
        self.dodge_timer = 0.0

        self.is_parrying = False
        self.parry_timer = 0.0
        self.parry_cooldown = 0.0

        self.is_attacking = False
        self.attack_timer = 0.0

        self.boss = BossDarkScythe(490.0, self.GROUND_Y)
        self.seal_collected = False
        self.hud.trigger_feedback("DUELO REINICIADO!", COLOR_RED, duration=0.8)

    def enter(self, previous_stage_id: str | None = None):
        self._reset_to_walk()

    def handle_event(self, event: pygame.event.Event):
        pass

    def update(self, dt: float):
        # Universal Menu & Reset shortcuts (RULES LEI 9)
        if self.input_manager.just_pressed("MENU"):
            self.scene_manager.switch_to("lobby")
            return

        if self.input_manager.just_pressed("RESET"):
            if self.state in (self.STATE_DUEL, self.STATE_GAME_OVER):
                self._start_duel_instant()
            else:
                self._reset_to_walk()
            return

        # Hitstop frame freeze
        if self.hitstop > 0:
            self.hitstop -= 1
            return

        self.shake.update(dt)
        self.particles.update(dt)
        self.hud.update(dt)

        if self.invulnerable_timer > 0:
            self.invulnerable_timer -= dt
        if self.parry_cooldown > 0:
            self.parry_cooldown -= dt

        # State Machine Dispatch
        if self.state == self.STATE_WALK:
            self._update_walk_phase(dt)
        elif self.state == self.STATE_CUTSCENE:
            self._update_cutscene_phase(dt)
        elif self.state == self.STATE_DUEL:
            self._update_duel_phase(dt)
        elif self.state == self.STATE_VICTORY:
            self._update_victory_phase(dt)
        elif self.state == self.STATE_GAME_OVER:
            pass

    def _update_walk_phase(self, dt: float):
        # Walk forward across the ruins towards the altar
        dx, _ = self.input_manager.get_axis()
        if dx > 0:
            self.walk_x += self.walk_speed * dt
            if random.random() < 0.2:
                self.particles.burst(self.walk_x, self.GROUND_Y, count=1, color=COLOR_MID_GRAY, speed=20.0)

        # Trigger duel entrance when reaching x >= 360
        if self.walk_x >= 360.0:
            self.state = self.STATE_CUTSCENE
            self.cutscene_timer = 2.0
            self.shake.trigger(0.35, 6.0)
            self.particles.burst(490.0, self.GROUND_Y - 50, count=40, color=COLOR_PURPLE, speed=220.0, size=4.0)

    def _update_cutscene_phase(self, dt: float):
        self.cutscene_timer -= dt
        if self.cutscene_timer <= 0:
            self.state = self.STATE_DUEL
            self.hud.trigger_feedback("DUELO INICIADO!", COLOR_RED, duration=1.0)

    def _update_duel_phase(self, dt: float):
        # 1. Update Dodge State Machine
        self._update_dodge(dt)

        # 2. Update Parry Mechanics [Z]
        parry_pressed = (
            pygame.K_z in self.input_manager.just_pressed_keys
            or self.input_manager.just_pressed("PARRY")
        )
        if parry_pressed and not self.is_parrying and self.parry_cooldown <= 0 and self.dodge_state == self.DODGE_NONE:
            self.is_parrying = True
            self.parry_timer = self.PARRY_WINDOW
            self.particles.burst(self.PLAYER_BASE_X + 22, self.PLAYER_BASE_Y - 35, count=10, color=COLOR_CYAN, speed=90.0)

        if self.is_parrying:
            self.parry_timer -= dt
            if self.parry_timer <= 0:
                self.is_parrying = False
                self.parry_cooldown = self.PARRY_COOLDOWN

        # 3. Update Sword Attack Mechanics [X]
        attack_pressed = (
            pygame.K_x in self.input_manager.just_pressed_keys
            or pygame.K_j in self.input_manager.just_pressed_keys
            or self.input_manager.just_pressed("ATTACK")
        )
        if attack_pressed and not self.is_attacking and not self.is_parrying:
            self.is_attacking = True
            self.attack_timer = self.SWORD_ATTACK_DURATION

            slash_x = self.PLAYER_BASE_X + 45
            slash_y = self.PLAYER_BASE_Y - 35
            self.particles.burst(slash_x, slash_y, count=12, color=COLOR_WHITE, speed=120.0)

            # Hit check against boss
            if self.boss.is_staggered:
                # CRITICAL HIT ON STAGGERED BOSS!
                is_fatal = self.boss.take_player_hit(20)
                self.shake.trigger(0.20, 6.0)
                self.hitstop = 3
                self.particles.burst(self.boss.x - 30, self.GROUND_Y - 50, count=25, color=COLOR_GOLD, speed=200.0, size=4.5)
                self.hud.trigger_feedback("★ GOLPE CRÍTICO! -20 HP ★", COLOR_GOLD, duration=0.85)

                if is_fatal:
                    self._on_boss_defeated()
                    return

            elif self.boss.state in (self.boss.STATE_IDLE, self.boss.STATE_RECOVERY):
                # Chip strike against recovering boss
                is_fatal = self.boss.take_player_hit(4)
                self.boss.posture = max(0, self.boss.posture - 12)
                self.shake.trigger(0.10, 3.0)
                self.particles.burst(self.boss.x - 30, self.GROUND_Y - 50, count=10, color=COLOR_CYAN, speed=120.0)
                self.hud.trigger_feedback("GOLPE DIRETO! -4 HP", COLOR_CYAN, duration=0.6)

                if is_fatal:
                    self._on_boss_defeated()
                    return

        if self.is_attacking:
            self.attack_timer -= dt
            if self.attack_timer <= 0:
                self.is_attacking = False

        # 4. Update Boss AI & Attack Interactions
        self.boss.update(dt, self.particles)

        # Check Boss Active Strike against Player
        if self.boss.state == self.boss.STATE_ACTIVE and not self.boss.strike_has_hit and not self.boss.is_deflected:
            self._resolve_boss_strike()

    def _update_dodge(self, dt: float):
        """Processes directional dodge inputs and updates current evasion state."""
        # Check dodge inputs if currently in neutral stance
        if self.dodge_state == self.DODGE_NONE and not self.is_parrying:
            up_pressed = (
                pygame.K_UP in self.input_manager.just_pressed_keys
                or pygame.K_w in self.input_manager.just_pressed_keys
            )
            down_pressed = (
                pygame.K_DOWN in self.input_manager.just_pressed_keys
                or pygame.K_s in self.input_manager.just_pressed_keys
            )
            left_pressed = (
                pygame.K_LEFT in self.input_manager.just_pressed_keys
                or pygame.K_a in self.input_manager.just_pressed_keys
            )

            if up_pressed:
                self.dodge_state = self.DODGE_UP
                self.dodge_timer = self.DODGE_TOTAL_TIME
                self.particles.burst(self.PLAYER_BASE_X, self.PLAYER_BASE_Y, count=6, color=COLOR_CYAN, speed=50.0)
            elif down_pressed:
                self.dodge_state = self.DODGE_DOWN
                self.dodge_timer = self.DODGE_TOTAL_TIME
            elif left_pressed:
                self.dodge_state = self.DODGE_BACK
                self.dodge_timer = self.DODGE_TOTAL_TIME
                self.particles.burst(self.PLAYER_BASE_X + 10, self.PLAYER_BASE_Y, count=6, color=COLOR_MID_GRAY, speed=60.0)

        # Advance active dodge timer
        if self.dodge_state != self.DODGE_NONE:
            self.dodge_timer -= dt
            if self.dodge_timer <= 0:
                self.dodge_state = self.DODGE_NONE

    def _resolve_boss_strike(self):
        """Resolves collision and defense interactions between the Boss's active attack and player."""
        atk = self.boss.current_attack

        # 1. Check Parry First
        if self.is_parrying:
            # PERFECT PARRY!
            self.boss.on_parried(self.shake, self.particles)
            self.boss.strike_has_hit = True
            self.hitstop = 3
            self.hud.trigger_feedback("★ PARRY PERFEITO! ★", COLOR_GOLD, duration=0.85)
            return

        # 2. Check Directional Dodge Evasion
        is_evaded = False
        if atk == self.boss.ATTACK_TYPE_SWEEP and self.dodge_state == self.DODGE_UP:
            is_evaded = True
        elif atk == self.boss.ATTACK_TYPE_SLAM and self.dodge_state == self.DODGE_BACK:
            is_evaded = True
        elif atk == self.boss.ATTACK_TYPE_HIGH_SLASH and self.dodge_state == self.DODGE_DOWN:
            is_evaded = True

        if is_evaded:
            # Successfully dodged
            self.boss.strike_has_hit = True
            self.hud.trigger_feedback("DESVIO PERFEITO!", COLOR_GREEN, duration=0.7)
            self.particles.burst(self.PLAYER_BASE_X, self.PLAYER_BASE_Y - 25, count=8, color=COLOR_GREEN, speed=80.0)
            return

        # 3. Strike Connects (Player Takes Damage)
        if self.invulnerable_timer <= 0:
            self.boss.strike_has_hit = True
            self.player_hp = max(0, self.player_hp - 1)
            self.invulnerable_timer = self.PLAYER_INVULN_TIME
            self.shake.trigger(duration=0.25, magnitude=6.0)
            self.particles.burst(self.PLAYER_BASE_X, self.PLAYER_BASE_Y - 30, count=16, color=COLOR_RED, speed=160.0)
            self.hud.trigger_feedback("GOLPE SOFRIDO!", COLOR_RED, duration=0.6)

            if self.player_hp <= 0:
                self.state = self.STATE_GAME_OVER

    def _on_boss_defeated(self):
        """Handles Boss Dark Scythe defeat and victory sequence."""
        self.state = self.STATE_VICTORY
        self.shake.trigger(0.45, 8.0)
        self.particles.burst(self.boss.x, self.GROUND_Y - 50, count=50, color=COLOR_PURPLE, speed=240.0, size=5.0)
        self.particles.burst(self.boss.x, self.GROUND_Y - 50, count=30, color=COLOR_GOLD, speed=180.0, size=4.0)

    def _update_victory_phase(self, dt: float):
        # Player can step towards the floating Cosmic Seal
        seal_x = 420.0
        seal_y = self.GROUND_Y - 50.0

        # Press X or touch seal to collect
        interact_pressed = (
            pygame.K_x in self.input_manager.just_pressed_keys
            or self.input_manager.just_pressed("ATTACK")
            or self.input_manager.just_pressed("INTERACT")
        )
        if interact_pressed and not self.seal_collected:
            self.seal_collected = True
            self.game_state.seals_collected = max(self.game_state.seals_collected, 2)
            self.game_state.flags["stage_02_cleared"] = True
            self.shake.trigger(0.35, 6.0)
            self.particles.burst(seal_x, seal_y, count=40, color=COLOR_GOLD, speed=180.0, size=4.0)

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()

        # 1. Twilight sky and parallax background
        self._draw_background(surface, off_x, off_y)

        # 2. Ancient Sacred Ruins Pillars (Framing the full screen)
        self._draw_pillars(surface, off_x, off_y)

        # 3. Ground Stone Slabs
        ground_screen_y = int(self.GROUND_Y + off_y)
        pygame.draw.rect(
            surface,
            (22, 25, 35),
            (0, ground_screen_y, INTERNAL_WIDTH, INTERNAL_HEIGHT - ground_screen_y),
        )
        pygame.draw.line(surface, (70, 80, 110), (0, ground_screen_y), (INTERNAL_WIDTH, ground_screen_y), 3)

        # 4. Particles
        self.particles.draw(surface, off_x, off_y)

        # 5. Boss Dark Scythe
        if self.state in (self.STATE_CUTSCENE, self.STATE_DUEL, self.STATE_GAME_OVER):
            self.boss.draw(surface, off_x, off_y)

        # 6. Hero Player
        if self.state == self.STATE_WALK:
            self._draw_walk_player(surface, off_x, off_y)
        elif self.player_hp > 0:
            self._draw_duel_player(surface, off_x, off_y)

        # 7. Second Cosmic Seal (Victory)
        if self.state == self.STATE_VICTORY:
            self._draw_cosmic_seal(surface, off_x, off_y)

        # 8. Overlays & HUD
        if self.state == self.STATE_WALK:
            self._draw_walk_hud(surface)
        elif self.state == self.STATE_CUTSCENE:
            TextRenderer.draw_panel(surface, pygame.Rect((INTERNAL_WIDTH - 440) // 2, 45, 440, 36), bg_color=(25, 18, 30), border_color=COLOR_RED, border_width=2)
            TextRenderer.draw_text(surface, "A FOICE SOMBRIA SE MANIFESTA NAS RUÍNAS!", INTERNAL_WIDTH // 2, 63, size=18, color=COLOR_RED, align="center")
        elif self.state == self.STATE_DUEL:
            self.hud.draw(
                surface,
                self.player_hp,
                self.boss.hp,
                self.boss.MAX_HP,
                self.boss.posture,
                self.boss.MAX_POSTURE,
                self.boss.is_staggered,
            )
        elif self.state == self.STATE_VICTORY:
            self._draw_victory_screen(surface)
        elif self.state == self.STATE_GAME_OVER:
            self._draw_game_over_screen(surface)

    def _draw_background(self, surface: pygame.Surface, off_x: int, off_y: int):
        surface.fill((12, 14, 24))

        # Crescent Moon
        pygame.draw.circle(surface, (230, 225, 205), (510 + off_x, 65 + off_y), 26)
        pygame.draw.circle(surface, (12, 14, 24), (501 + off_x, 60 + off_y), 24)

        # Distant mountain silhouettes
        pts = [
            (0, self.GROUND_Y),
            (90 + off_x, 170),
            (240 + off_x, 210),
            (390 + off_x, 155),
            (530 + off_x, 200),
            (INTERNAL_WIDTH, self.GROUND_Y),
        ]
        pygame.draw.polygon(surface, (24, 28, 42), pts)

    def _draw_pillars(self, surface: pygame.Surface, off_x: int, off_y: int):
        pillars = [
            pygame.Rect(18, int(self.GROUND_Y - 210), 38, 210),
            pygame.Rect(585, int(self.GROUND_Y - 210), 38, 210),
        ]
        for p in pillars:
            draw_p = p.move(off_x, off_y)
            pygame.draw.rect(surface, (45, 50, 70), draw_p)
            pygame.draw.rect(surface, (30, 35, 50), draw_p, width=2)
            # Carved runes on stone pillar
            for y_r in range(draw_p.top + 25, draw_p.bottom - 20, 30):
                pygame.draw.line(surface, (60, 95, 130), (draw_p.left + 8, y_r), (draw_p.right - 8, y_r), 2)

    def _draw_walk_player(self, surface: pygame.Surface, off_x: int, off_y: int):
        px = int(self.walk_x + off_x)
        py = int(self.GROUND_Y + off_y)
        self._render_hero_sprite(surface, px, py, crouch_ratio=0.0)

    def _draw_duel_player(self, surface: pygame.Surface, off_x: int, off_y: int):
        # Invulnerability blinking
        if self.invulnerable_timer > 0 and int(pygame.time.get_ticks() / 60) % 2 == 0:
            return

        # Calculate current position based on dodge state
        offset_x = 0.0
        offset_y = 0.0
        crouch_ratio = 0.0

        if self.dodge_state != self.DODGE_NONE:
            # Trajectory progress: peak during first part, then return
            if self.dodge_timer > self.DODGE_RETURN_TIME:
                progress = 1.0 - (self.dodge_timer - self.DODGE_RETURN_TIME) / self.DODGE_PEAK_TIME
            else:
                progress = self.dodge_timer / self.DODGE_RETURN_TIME

            if self.dodge_state == self.DODGE_UP:
                offset_y = self.DODGE_UP_OFFSET * progress
            elif self.dodge_state == self.DODGE_DOWN:
                offset_y = self.DODGE_DOWN_OFFSET * progress
                crouch_ratio = progress
            elif self.dodge_state == self.DODGE_BACK:
                offset_x = self.DODGE_BACK_OFFSET * progress

        px = int(self.PLAYER_BASE_X + offset_x + off_x)
        py = int(self.PLAYER_BASE_Y + offset_y + off_y)

        self._render_hero_sprite(surface, px, py, crouch_ratio)

    def _render_hero_sprite(self, surface: pygame.Surface, px: int, py: int, crouch_ratio: float):
        # Shadow
        shadow_w = 36 if crouch_ratio < 0.5 else 44
        shadow_surf = pygame.Surface((shadow_w, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 110), (0, 0, shadow_w, 10))
        surface.blit(shadow_surf, (px - shadow_w // 2, int(self.GROUND_Y - 4)))

        # Height adjusting for crouching/ducking
        curr_h = int(self.PLAYER_HEIGHT * (1.0 - crouch_ratio * 0.45))
        top_y = py - curr_h

        # Cape & Tunic
        tunic_color = COLOR_CYAN if self.is_parrying else COLOR_BLUE
        tunic_rect = pygame.Rect(px - self.PLAYER_WIDTH // 2, top_y + 16, self.PLAYER_WIDTH, curr_h - 16)
        pygame.draw.rect(surface, tunic_color, tunic_rect, border_radius=4)
        pygame.draw.rect(surface, COLOR_WHITE, tunic_rect, width=2, border_radius=4)

        # Hero Cape
        cape_pts = [
            (px - self.PLAYER_WIDTH // 2, top_y + 18),
            (px - self.PLAYER_WIDTH // 2 - 14, py - 4),
            (px - 4, py - 2),
            (px - 2, top_y + 20),
        ]
        pygame.draw.polygon(surface, (30, 45, 90), cape_pts)

        # Head & Eyes
        head_radius = 11
        head_center = (px, top_y + 11)
        pygame.draw.circle(surface, (235, 205, 175), head_center, head_radius)
        # Eye facing right
        pygame.draw.circle(surface, COLOR_WHITE, (px + 4, top_y + 10), 3)
        pygame.draw.circle(surface, COLOR_BLACK, (px + 5, top_y + 10), 1)

        # Parry Guard Stance
        if self.is_parrying:
            guard_rect = pygame.Rect(px + 10, top_y + 4, 18, curr_h)
            glow_surf = pygame.Surface((guard_rect.width + 16, guard_rect.height + 16), pygame.SRCALPHA)
            pygame.draw.rect(glow_surf, (60, 200, 220, 160), (0, 0, guard_rect.width + 16, guard_rect.height + 16), border_radius=6)
            surface.blit(glow_surf, (guard_rect.left - 8, guard_rect.top - 8))
            pygame.draw.rect(surface, COLOR_WHITE, guard_rect, width=2, border_radius=4)

        # Sword Attack Arc
        if self.is_attacking:
            arc_w = self.SWORD_REACH
            arc_h = 70
            arc_surf = pygame.Surface((arc_w, arc_h), pygame.SRCALPHA)
            arc_col = (255, 220, 80, 230) if self.boss.is_staggered else (150, 230, 255, 230)
            pygame.draw.arc(arc_surf, arc_col, (0, 0, arc_w, arc_h), -math.pi / 2, math.pi / 2, 4)
            surface.blit(arc_surf, (px + 10, top_y))

    def _draw_walk_hud(self, surface: pygame.Surface):
        TextRenderer.draw_panel(surface, pygame.Rect(16, 12, 340, 28), bg_color=(20, 24, 34), border_color=COLOR_CYAN, border_width=1)
        TextRenderer.draw_text(surface, "STAGE 2: RUÍNAS SAGRADAS (TRAVESSIA)", 26, 18, size=16, color=COLOR_CYAN)

        hint = "[SETA DIREITA / D] Avançar pelas Ruínas Sagradas"
        TextRenderer.draw_text(surface, hint, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 18, size=15, color=COLOR_LIGHT_GRAY, align="center")

    def _draw_cosmic_seal(self, surface: pygame.Surface, off_x: int, off_y: int):
        seal_x = int(420 + off_x)
        bob = math.sin(pygame.time.get_ticks() / 200.0) * 5
        seal_y = int(self.GROUND_Y - 50 + bob + off_y)

        pygame.draw.circle(surface, COLOR_GOLD, (seal_x, seal_y), 16, width=3)
        pygame.draw.circle(surface, COLOR_PURPLE, (seal_x, seal_y), 10)
        pygame.draw.circle(surface, COLOR_CYAN, (seal_x, seal_y), 5)

        if not self.seal_collected:
            TextRenderer.draw_text(
                surface,
                "★ SEGUNDO SELO CÓSMICO ★ (PRESSIONE [X] PARA COLETAR)",
                seal_x,
                seal_y - 28,
                size=16,
                color=COLOR_GOLD,
                align="center",
            )

    def _draw_victory_screen(self, surface: pygame.Surface):
        if self.seal_collected:
            box_w = 440
            box_h = 105
            box_x = (INTERNAL_WIDTH - box_w) // 2
            box_y = (INTERNAL_HEIGHT - box_h) // 2
            TextRenderer.draw_panel(surface, pygame.Rect(box_x, box_y, box_w, box_h), bg_color=(20, 30, 48), border_color=COLOR_GOLD, border_width=2)
            TextRenderer.draw_text(surface, "SEGUNDO SELO CÓSMICO RESGATADO!", INTERNAL_WIDTH // 2, box_y + 18, size=20, color=COLOR_GOLD, align="center")
            TextRenderer.draw_text(surface, "Dark Scythe foi selado e as ruínas repousam em paz.", INTERNAL_WIDTH // 2, box_y + 44, size=15, color=COLOR_WHITE, align="center")
            TextRenderer.draw_text(surface, "[ESC] Voltar ao Santuário   |   [R] Jogar o Duelo Novamente", INTERNAL_WIDTH // 2, box_y + 74, size=15, color=COLOR_CYAN, align="center")

    def _draw_game_over_screen(self, surface: pygame.Surface):
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((15, 10, 22, 190))
        surface.blit(overlay, (0, 0))

        box_w = 400
        box_h = 88
        box_x = (INTERNAL_WIDTH - box_w) // 2
        box_y = (INTERNAL_HEIGHT - box_h) // 2
        TextRenderer.draw_panel(surface, pygame.Rect(box_x, box_y, box_w, box_h), bg_color=(28, 18, 30), border_color=COLOR_RED, border_width=2)
        TextRenderer.draw_text(surface, "VOCÊ SUCUMBIU À FOICE SOMBRIA", INTERNAL_WIDTH // 2, box_y + 18, size=20, color=COLOR_RED, align="center")
        TextRenderer.draw_text(surface, "[R] Reiniciar Duelo Instantaneamente   |   [ESC] Santuário", INTERNAL_WIDTH // 2, box_y + 50, size=15, color=COLOR_WHITE, align="center")
