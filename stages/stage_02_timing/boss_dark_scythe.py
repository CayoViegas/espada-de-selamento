"""
Boss AI and Combat Logic for Dark Scythe (A Foice Sombria).
Timing Hero close-up arcade duel mechanics with large sprites, telegraphed attacks,
posture stagger gauge, and parry windows.
"""
import math
import random
import pygame
from core.constants import (
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_BLACK,
    COLOR_PINK,
    COLOR_LIGHT_GRAY,
    COLOR_GREEN,
    COLOR_ORANGE,
)
from shared.fx.effects import ParticleEmitter, ScreenShake
from shared.ui.text_renderer import TextRenderer


class BossDarkScythe:
    """Boss: Dark Scythe. Wields a colossal curved scythe with telegraphed combat patterns."""
    MAX_HP = 120
    MAX_POSTURE = 100
    POSTURE_PARRY_DAMAGE = 35
    POSTURE_RECOVERY_RATE = 5.0
    STAGGER_DURATION = 3.2

    # Boss Dimensions (Zoomed screen-filling arcade scale)
    BOSS_WIDTH = 70
    BOSS_HEIGHT = 135
    SCYTHE_SHAFT_LEN = 175
    SCYTHE_BLADE_LEN = 90

    # Attack timings (seconds)
    SWEEP_WINDUP = 0.85
    SWEEP_ACTIVE = 0.22
    SWEEP_RECOVERY = 0.70

    SLAM_WINDUP = 0.85
    SLAM_ACTIVE = 0.25
    SLAM_RECOVERY = 0.75

    HIGH_SLASH_WINDUP = 0.80
    HIGH_SLASH_ACTIVE = 0.20
    HIGH_SLASH_RECOVERY = 0.65

    COMBO_WINDUP = 0.70
    COMBO_STRIKE_INTERVAL = 0.48
    COMBO_STRIKE_COUNT = 3

    # States
    STATE_IDLE = 0
    STATE_WINDUP = 1
    STATE_ACTIVE = 2
    STATE_RECOVERY = 3
    STATE_STAGGERED = 4
    STATE_DEFEATED = 5

    # Attack Types
    ATTACK_TYPE_SWEEP = 1       # Low ground sweep: Counter by Dodging UP (Pular)
    ATTACK_TYPE_SLAM = 2        # Overhead vertical slam: Counter by Dodging BACK (Recuar)
    ATTACK_TYPE_HIGH_SLASH = 3  # High chest-level slash: Counter by Dodging DOWN (Abaixar)
    ATTACK_TYPE_COMBO = 4       # 3 rhythmic slashes: Counter with PARRY [Z]

    def __init__(self, x: float, ground_y: float):
        self.x = x
        self.ground_y = ground_y
        self.base_y = ground_y
        self.hp = self.MAX_HP
        self.posture = self.MAX_POSTURE

        self.state = self.STATE_IDLE
        self.current_attack = self.ATTACK_TYPE_SWEEP
        self.state_timer = 1.2

        # Combo tracking
        self.combo_step = 0
        self.combo_timer = 0.0

        # Visual feedback
        self.flash_timer = 0.0
        self.is_deflected = False
        self.strike_has_hit = False

        # Floating / breathing animation
        self.anim_time = 0.0

    @property
    def is_staggered(self) -> bool:
        return self.state == self.STATE_STAGGERED

    @property
    def is_dead(self) -> bool:
        return self.state == self.STATE_DEFEATED

    def take_player_hit(self, damage: int) -> bool:
        """Applies damage to boss. Returns True if lethal."""
        if self.is_dead:
            return False

        self.hp = max(0, self.hp - damage)
        self.flash_timer = 0.15

        if self.hp <= 0:
            self.state = self.STATE_DEFEATED
            return True
        return False

    def on_parried(self, shake: ScreenShake, particles: ParticleEmitter):
        """Called when player lands a successful Parry against an active strike."""
        self.is_deflected = True
        self.posture = max(0, self.posture - self.POSTURE_PARRY_DAMAGE)

        shake.trigger(duration=0.20, magnitude=5.0)
        particles.burst(self.x - 120, self.ground_y - 65, count=22, color=COLOR_GOLD, speed=190.0, size=3.5)
        particles.burst(self.x - 120, self.ground_y - 65, count=12, color=COLOR_CYAN, speed=140.0)

        if self.posture <= 0:
            self.state = self.STATE_STAGGERED
            self.state_timer = self.STAGGER_DURATION
            shake.trigger(duration=0.30, magnitude=7.0)
            particles.burst(self.x - 20, self.ground_y - 50, count=35, color=COLOR_CYAN, speed=210.0, size=4.0)
        else:
            self.state = self.STATE_RECOVERY
            self.state_timer = 0.55

    def update(self, dt: float, particles: ParticleEmitter):
        if self.is_dead:
            return

        self.anim_time += dt

        if self.flash_timer > 0:
            self.flash_timer -= dt

        # Gradual posture recovery when not staggered
        if self.state != self.STATE_STAGGERED and self.posture < self.MAX_POSTURE:
            self.posture = min(self.MAX_POSTURE, self.posture + self.POSTURE_RECOVERY_RATE * dt)

        # State Machine
        if self.state == self.STATE_IDLE:
            self.state_timer -= dt
            if self.state_timer <= 0:
                self._choose_next_attack()

        elif self.state == self.STATE_WINDUP:
            self.state_timer -= dt
            # Charge particle effects
            if int(self.anim_time * 25) % 2 == 0:
                charge_col = self._get_attack_color()
                particles.burst(self.x - 40, self.ground_y - 80, count=2, color=charge_col, speed=50.0)

            if self.state_timer <= 0:
                self.state = self.STATE_ACTIVE
                self.strike_has_hit = False
                self.is_deflected = False
                if self.current_attack == self.ATTACK_TYPE_SWEEP:
                    self.state_timer = self.SWEEP_ACTIVE
                elif self.current_attack == self.ATTACK_TYPE_SLAM:
                    self.state_timer = self.SLAM_ACTIVE
                elif self.current_attack == self.ATTACK_TYPE_HIGH_SLASH:
                    self.state_timer = self.HIGH_SLASH_ACTIVE
                elif self.current_attack == self.ATTACK_TYPE_COMBO:
                    self.combo_step = 1
                    self.combo_timer = self.COMBO_STRIKE_INTERVAL
                    self.state_timer = self.COMBO_STRIKE_INTERVAL * self.COMBO_STRIKE_COUNT

        elif self.state == self.STATE_ACTIVE:
            self.state_timer -= dt

            if self.current_attack == self.ATTACK_TYPE_COMBO:
                self.combo_timer -= dt
                if self.combo_timer <= 0 and self.combo_step < self.COMBO_STRIKE_COUNT:
                    self.combo_step += 1
                    self.combo_timer = self.COMBO_STRIKE_INTERVAL
                    self.strike_has_hit = False
                    self.is_deflected = False

            if self.state_timer <= 0:
                self.state = self.STATE_RECOVERY
                if self.current_attack == self.ATTACK_TYPE_SWEEP:
                    self.state_timer = self.SWEEP_RECOVERY
                elif self.current_attack == self.ATTACK_TYPE_SLAM:
                    self.state_timer = self.SLAM_RECOVERY
                elif self.current_attack == self.ATTACK_TYPE_HIGH_SLASH:
                    self.state_timer = self.HIGH_SLASH_RECOVERY
                else:
                    self.state_timer = 0.65

        elif self.state == self.STATE_RECOVERY:
            self.state_timer -= dt
            if self.state_timer <= 0:
                self.state = self.STATE_IDLE
                self.state_timer = random.uniform(0.7, 1.2)

        elif self.state == self.STATE_STAGGERED:
            self.state_timer -= dt
            if self.state_timer <= 0:
                # Recover from stagger
                self.posture = self.MAX_POSTURE
                self.state = self.STATE_IDLE
                self.state_timer = 1.0

    def _choose_next_attack(self):
        """Selects the next telegraphed attack pattern."""
        pool = [
            self.ATTACK_TYPE_SWEEP,
            self.ATTACK_TYPE_SLAM,
            self.ATTACK_TYPE_HIGH_SLASH,
            self.ATTACK_TYPE_COMBO,
        ]
        # Avoid repeating the exact same attack twice in a row
        choices = [a for a in pool if a != self.current_attack]
        self.current_attack = random.choice(choices)

        self.state = self.STATE_WINDUP
        if self.current_attack == self.ATTACK_TYPE_SWEEP:
            self.state_timer = self.SWEEP_WINDUP
        elif self.current_attack == self.ATTACK_TYPE_SLAM:
            self.state_timer = self.SLAM_WINDUP
        elif self.current_attack == self.ATTACK_TYPE_HIGH_SLASH:
            self.state_timer = self.HIGH_SLASH_WINDUP
        elif self.current_attack == self.ATTACK_TYPE_COMBO:
            self.state_timer = self.COMBO_WINDUP

    def _get_attack_color(self) -> tuple[int, int, int]:
        if self.current_attack == self.ATTACK_TYPE_SWEEP:
            return COLOR_PURPLE
        elif self.current_attack == self.ATTACK_TYPE_SLAM:
            return COLOR_RED
        elif self.current_attack == self.ATTACK_TYPE_HIGH_SLASH:
            return COLOR_GOLD
        else:
            return COLOR_CYAN

    def draw(self, surface: pygame.Surface, off_x: int, off_y: int):
        if self.is_dead:
            return

        # Floating bobbing motion when hovering in neutral/windup
        bob = math.sin(self.anim_time * 3.5) * 6.0 if self.state != self.STATE_STAGGERED else 0.0
        stagger_drop = 30.0 if self.is_staggered else 0.0

        bx = int(self.x + off_x)
        by = int(self.ground_y + bob + stagger_drop + off_y)

        # 1. Shadow underneath
        shadow_w = 90 if not self.is_staggered else 110
        shadow_surf = pygame.Surface((shadow_w, 18), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow_surf, (0, 0, 0, 120), (0, 0, shadow_w, 18))
        surface.blit(shadow_surf, (bx - shadow_w // 2, int(self.ground_y + off_y - 8)))

        # 2. Boss Body & Robes
        self._draw_body(surface, bx, by)

        # 3. Colossal Scythe
        self._draw_scythe(surface, bx, by)

        # 4. Telegraphed Warnings (Visible during windup or rhythm combo)
        if self.state == self.STATE_WINDUP or (self.state == self.STATE_ACTIVE and self.current_attack == self.ATTACK_TYPE_COMBO):
            self._draw_telegraph_warning(surface, bx, by)

    def _draw_body(self, surface: pygame.Surface, bx: int, by: int):
        body_h = self.BOSS_HEIGHT if not self.is_staggered else self.BOSS_HEIGHT - 32
        body_w = self.BOSS_WIDTH
        top_y = by - body_h

        # Damage flash or standard dark robe colors
        robe_col = COLOR_WHITE if self.flash_timer > 0 else (26, 20, 36)
        robe_inner = (45, 32, 60) if self.flash_timer <= 0 else COLOR_PINK

        # Cloak silhouette polygon
        pts = [
            (bx, top_y),                          # Hood top
            (bx + body_w // 2 + 10, top_y + 35),  # Right shoulder
            (bx + body_w // 2 + 20, by),          # Right bottom flare
            (bx - body_w // 2 - 20, by),          # Left bottom flare
            (bx - body_w // 2 - 10, top_y + 35),  # Left shoulder
        ]
        pygame.draw.polygon(surface, robe_col, pts)
        pygame.draw.polygon(surface, robe_inner, pts, width=2)

        # Dark Hood Void
        hood_rect = pygame.Rect(bx - 20, top_y + 12, 40, 32)
        pygame.draw.ellipse(surface, COLOR_BLACK, hood_rect)

        # Glowing Piercing Eyes
        if not self.is_staggered:
            eye_col = COLOR_RED if self.state == self.STATE_ACTIVE else (COLOR_CYAN if self.state == self.STATE_WINDUP else COLOR_PURPLE)
            eye_y = top_y + 24
            pygame.draw.circle(surface, eye_col, (bx - 9, eye_y), 4)
            pygame.draw.circle(surface, eye_col, (bx + 7, eye_y), 4)
            pygame.draw.circle(surface, COLOR_WHITE, (bx - 10, eye_y - 1), 2)
            pygame.draw.circle(surface, COLOR_WHITE, (bx + 6, eye_y - 1), 2)
        else:
            # Dizzy stars when staggered
            star_angle = self.anim_time * 8.0
            for i in range(3):
                ang = star_angle + i * (2.0 * math.pi / 3.0)
                sx = bx + int(math.cos(ang) * 26)
                sy = top_y + 8 + int(math.sin(ang) * 10)
                pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), 3)

    def _draw_scythe(self, surface: pygame.Surface, bx: int, by: int):
        body_top = by - self.BOSS_HEIGHT

        if self.state == self.STATE_WINDUP:
            if self.current_attack == self.ATTACK_TYPE_SWEEP:
                # Scythe held back low near floor
                shaft_start = (bx + 30, by - 15)
                shaft_end = (bx - 40, by + 10)
            elif self.current_attack == self.ATTACK_TYPE_SLAM:
                # Scythe raised high over head
                shaft_start = (bx + 15, by - 30)
                shaft_end = (bx - 50, body_top - 65)
            elif self.current_attack == self.ATTACK_TYPE_HIGH_SLASH:
                # Scythe held at chest level
                shaft_start = (bx + 40, by - 65)
                shaft_end = (bx - 60, by - 65)
            else:
                # Combo stance
                shaft_start = (bx + 25, by - 40)
                shaft_end = (bx - 65, body_top - 30)

        elif self.state == self.STATE_ACTIVE:
            if self.current_attack == self.ATTACK_TYPE_SWEEP:
                # Horizontal low floor sweep cutting across left
                shaft_start = (bx + 10, by - 20)
                shaft_end = (bx - 260, by - 8)
            elif self.current_attack == self.ATTACK_TYPE_SLAM:
                # Vertical guillotine slamming into the stone floor
                shaft_start = (bx - 20, body_top - 20)
                shaft_end = (bx - 230, by - 4)
            elif self.current_attack == self.ATTACK_TYPE_HIGH_SLASH:
                # High horizontal cut
                shaft_start = (bx + 20, by - 60)
                shaft_end = (bx - 250, by - 60)
            else:
                # Combo strike thrust/slash
                shaft_start = (bx, by - 50)
                shaft_end = (bx - 240, by - 40 + (self.combo_step % 2) * 25)

        elif self.is_staggered:
            # Dropped scythe on the floor
            shaft_start = (bx + 60, by - 6)
            shaft_end = (bx - 120, by - 6)
        else:
            # Idle ready stance
            shaft_start = (bx + 20, by - 20)
            shaft_end = (bx - 45, body_top - 35)

        # Scythe Dark Wooden Shaft
        pygame.draw.line(surface, (60, 40, 30), shaft_start, shaft_end, 5)

        # Giant Curved Crescent Blade
        blade_col = COLOR_WHITE if self.state == self.STATE_ACTIVE else (200, 205, 225)
        edge_col = self._get_attack_color() if self.state == self.STATE_ACTIVE else COLOR_PURPLE

        blade_tip = (shaft_end[0] - 45, shaft_end[1] + 35)
        blade_mid = (shaft_end[0] - 25, shaft_end[1] - 12)
        blade_back = (shaft_end[0] - 8, shaft_end[1] + 12)

        blade_pts = [shaft_end, blade_mid, blade_tip, blade_back]
        pygame.draw.polygon(surface, blade_col, blade_pts)
        pygame.draw.polygon(surface, edge_col, blade_pts, width=2)

    def _draw_telegraph_warning(self, surface: pygame.Surface, bx: int, by: int):
        """Draws visual telegraph zone and prompt instructing player how to react."""
        flash_alpha = int(140 + math.sin(self.anim_time * 26.0) * 90)

        if self.current_attack == self.ATTACK_TYPE_SWEEP:
            # Ground wave danger zone (JUMP OVER IT!)
            warn_w = 340
            warn_h = 32
            warn_surf = pygame.Surface((warn_w, warn_h), pygame.SRCALPHA)
            warn_surf.fill((160, 40, 200, flash_alpha // 3))
            pygame.draw.rect(warn_surf, (220, 80, 255, flash_alpha), (0, 0, warn_w, warn_h), width=2)
            surface.blit(warn_surf, (bx - warn_w, by - warn_h))

            TextRenderer.draw_text(
                surface,
                "▲ PULAR! [SETA CIMA] ▲",
                bx - warn_w // 2,
                by - warn_h - 22,
                size=18,
                color=COLOR_PURPLE,
                align="center",
            )

        elif self.current_attack == self.ATTACK_TYPE_SLAM:
            # Vertical crash zone on player's base (STEP BACK / DODGE!)
            warn_w = 120
            warn_h = 130
            warn_surf = pygame.Surface((warn_w, warn_h), pygame.SRCALPHA)
            warn_surf.fill((230, 40, 50, flash_alpha // 3))
            pygame.draw.rect(warn_surf, (255, 90, 100, flash_alpha), (0, 0, warn_w, warn_h), width=2)
            surface.blit(warn_surf, (bx - 320, by - warn_h))

            TextRenderer.draw_text(
                surface,
                "◄ RECUAR! [SETA ESQUERDA] ◄",
                bx - 260,
                by - warn_h - 22,
                size=18,
                color=COLOR_RED,
                align="center",
            )

        elif self.current_attack == self.ATTACK_TYPE_HIGH_SLASH:
            # High chest-level danger beam (DUCK / DODGE DOWN!)
            warn_w = 340
            warn_h = 34
            warn_surf = pygame.Surface((warn_w, warn_h), pygame.SRCALPHA)
            warn_surf.fill((240, 190, 50, flash_alpha // 3))
            pygame.draw.rect(warn_surf, (255, 230, 80, flash_alpha), (0, 0, warn_w, warn_h), width=2)
            surface.blit(warn_surf, (bx - warn_w, by - 80))

            TextRenderer.draw_text(
                surface,
                "▼ ABAIXAR! [SETA BAIXO] ▼",
                bx - warn_w // 2,
                by - 104,
                size=18,
                color=COLOR_GOLD,
                align="center",
            )

        elif self.current_attack == self.ATTACK_TYPE_COMBO:
            # Rhythm combo pulse (PARRY ON Z!)
            warn_w = 300
            warn_h = 60
            warn_surf = pygame.Surface((warn_w, warn_h), pygame.SRCALPHA)
            warn_surf.fill((40, 180, 220, flash_alpha // 3))
            pygame.draw.rect(warn_surf, (80, 220, 255, flash_alpha), (0, 0, warn_w, warn_h), width=2)
            surface.blit(warn_surf, (bx - warn_w, by - 70))

            prompt = f"★ PARRY NO [Z]! ({self.combo_step}/3) ★" if self.state == self.STATE_ACTIVE else "★ PREPARE O PARRY [Z]! ★"
            TextRenderer.draw_text(
                surface,
                prompt,
                bx - warn_w // 2,
                by - 94,
                size=18,
                color=COLOR_CYAN,
                align="center",
            )
