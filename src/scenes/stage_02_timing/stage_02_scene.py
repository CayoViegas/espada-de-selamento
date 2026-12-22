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
import random
import pygame
from src.core.base_stage import BaseStage
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_MID_GRAY,
    COLOR_GREEN,
)
from src.entities.stage_02_timing.stage_02_boss import BossDarkScythe
from src.scenes.stage_02_timing.stage_02_boss_renderer import draw_boss
from src.scenes.stage_02_timing.stage_02_hud import DuelHUD
from src.scenes.stage_02_timing.stage_02_renderer import (
    draw_background,
    draw_cosmic_seal,
    draw_cutscene_banner,
    draw_duel_player,
    draw_game_over_screen,
    draw_ground,
    draw_pillars,
    draw_victory_screen,
    draw_walk_hud,
    draw_walk_player,
)
from src.shared.fx.effects import ParticleEmitter, ScreenShake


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
            self.game_state.collect_seal("stage_02")
            self.shake.trigger(0.35, 6.0)
            self.particles.burst(seal_x, seal_y, count=40, color=COLOR_GOLD, speed=180.0, size=4.0)

    def draw(self, surface: pygame.Surface):
        off_x, off_y = self.shake.get_offset()

        # 1. Twilight sky and parallax background
        draw_background(surface, self.GROUND_Y, off_x, off_y)

        # 2. Ancient Sacred Ruins Pillars (Framing the full screen)
        draw_pillars(surface, self.GROUND_Y, off_x, off_y)

        # 3. Ground Stone Slabs
        draw_ground(surface, self.GROUND_Y, off_y)

        # 4. Particles
        self.particles.draw(surface, off_x, off_y)

        # 5. Boss Dark Scythe
        if self.state in (self.STATE_CUTSCENE, self.STATE_DUEL, self.STATE_GAME_OVER):
            draw_boss(surface, self.boss, off_x, off_y)

        # 6. Hero Player
        if self.state == self.STATE_WALK:
            draw_walk_player(surface, self, off_x, off_y)
        elif self.player_hp > 0:
            draw_duel_player(surface, self, off_x, off_y)

        # 7. Second Cosmic Seal (Victory)
        if self.state == self.STATE_VICTORY:
            draw_cosmic_seal(surface, self.GROUND_Y, self.seal_collected, off_x, off_y)

        # 8. Overlays & HUD
        if self.state == self.STATE_WALK:
            draw_walk_hud(surface)
        elif self.state == self.STATE_CUTSCENE:
            draw_cutscene_banner(surface)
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
            draw_victory_screen(surface, self.seal_collected)
        elif self.state == self.STATE_GAME_OVER:
            draw_game_over_screen(surface)
