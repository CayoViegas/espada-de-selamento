"""
Boss AI and Combat Logic for Dark Scythe (A Foice Sombria).
Timing Hero close-up arcade duel mechanics with telegraphed attacks,
posture stagger gauge, and parry windows.
"""
import random
from src.core.constants import (
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_PURPLE,
    COLOR_RED,
)
from src.shared.fx.effects import ParticleEmitter, ScreenShake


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
                charge_col = self.get_attack_color()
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

    def get_attack_color(self) -> tuple[int, int, int]:
        """Returns the signature telegraph/blade accent color for the current attack."""
        if self.current_attack == self.ATTACK_TYPE_SWEEP:
            return COLOR_PURPLE
        elif self.current_attack == self.ATTACK_TYPE_SLAM:
            return COLOR_RED
        elif self.current_attack == self.ATTACK_TYPE_HIGH_SLASH:
            return COLOR_GOLD
        else:
            return COLOR_CYAN
