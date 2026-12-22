"""
Shadow Dragon Boss Entity, AI Paddle, 3-Phase Escalation, and Attack Emission for Stage 05.
Unique Pong Boss Mechanics:
- The Dragon's moving horned HEAD acts as the opposing Pong paddle:
  - Normal reflected orb hitting the Head -> Dragon bats it back in a faster Pong rally.
  - SUPER SMASH orb hitting the Head -> CRITICAL HIT (-3 HP) shattering through its guard.
- Any reflected orb that slips past the Head into the looming Dragon BODY -> GOAL (-1 HP).
- 3 Escalating Boss Phases (40..28, 27..14, 13..1 HP).
"""
import math
import random
import pygame
from src.core.constants import (
    COLOR_ORANGE,
    COLOR_PURPLE,
    COLOR_RED,
)
from src.entities.stage_05_pong.stage_05_projectiles import DragonSpawn
from src.shared.fx.effects import ParticleEmitter


class ShadowDragon:
    """Colossal Shadow Dragon boss whose head serves as the opposing Pong paddle across 3 phases."""
    MAX_HP = 40
    HEAD_CRIT_DAMAGE = 3
    BODY_GOAL_DAMAGE = 1

    # Phase HP Thresholds (scaled cleanly to 40 HP: P1=40..28, P2=27..14, P3=13..1)
    PHASE_2_HP_THRESHOLD = 27
    PHASE_3_HP_THRESHOLD = 13
    PHASE_TITLES = {
        1: "FASE I — DESPERTAR DAS SOMBRAS",
        2: "FASE II — FÚRIA ALADA!",
        3: "FASE III — TEMPESTADE DRACÔNICA!",
    }
    PHASE_ROMAN = {1: "I", 2: "II", 3: "III"}

    # Positioning & Dimensions
    HEAD_X = 532.0
    BODY_GOAL_X = 592.0
    HEAD_WIDTH = 36
    HEAD_HEIGHT = 60
    PLAYER_AIM_X = 114.0

    # Per-Phase Tuning Tables (Phase 1, Phase 2, Phase 3)
    HEAD_TRACK_SPEED_BY_PHASE = {1: 162.0, 2: 196.0, 3: 228.0}
    HEAD_PATROL_SPEED_BY_PHASE = {1: 115.0, 2: 142.0, 3: 170.0}
    ORB_SPEED_BY_PHASE = {1: 240.0, 2: 266.0, 3: 292.0}
    BOLT_SPEED_BY_PHASE = {1: 235.0, 2: 258.0, 3: 282.0}
    CURVE_RATE_BY_PHASE = {1: 0.0, 2: 0.62, 3: 0.84}
    CURVE_CHANCE_BY_PHASE = {1: 0.0, 2: 0.45, 3: 0.68}
    VOLLEY_CHANCE_BY_PHASE = {1: 0.0, 2: 0.42, 3: 0.62}
    ORB_WINDUP_BY_PHASE = {1: 0.44, 2: 0.38, 3: 0.33}
    BOLT_WINDUP_BY_PHASE = {1: 0.48, 2: 0.42, 3: 0.36}
    VOLLEY_WINDUP_BY_PHASE = {1: 0.56, 2: 0.54, 3: 0.48}
    ORB_SERVE_COOLDOWN_BY_PHASE = {1: 0.92, 2: 0.76, 3: 0.62}
    BOLT_COOLDOWN_BY_PHASE = {1: 2.90, 2: 2.40, 3: 1.98}

    # Combat Constants
    HEAD_STUN_DURATION = 0.45
    PHASE_ROAR_DURATION = 0.75
    MAX_RETURN_ANGLE_RAD = math.radians(48.0)
    VOLLEY_BOLT_ANGLE_SEPARATION_RAD = math.radians(24.0)
    TWIN_BOLT_SPREAD_RAD = math.radians(17.0)

    # Charge Types
    CHARGE_NONE = 0
    CHARGE_ORB = 1
    CHARGE_BOLT = 2
    CHARGE_VOLLEY = 3  # Combined Volley: Deflectable Orb + Offset Shadow Bolt(s)!

    def __init__(self, arena_top: float, arena_bottom: float):
        self.arena_top = arena_top
        self.arena_bottom = arena_bottom

        self.hp = self.MAX_HP
        self.phase = 1
        self.pending_phase_announcement: int | None = None
        self.phase_roar_timer = 0.0

        self.head_y = (arena_top + arena_bottom) * 0.5
        self.patrol_target_y = self.head_y

        # Timers & Feedback
        self.is_defeated = False
        self.head_flash_timer = 0.0
        self.body_flash_timer = 0.0
        self.head_stun_timer = 0.0
        self.anim_time = 0.0

        # Firing State Machine
        self.charge_type = self.CHARGE_NONE
        self.charge_timer = 0.0
        self.orb_serve_timer = 0.70
        self.bolt_cooldown_timer = 2.20

    def reset(self):
        """Resets Shadow Dragon HP, phase, head position, and firing timers."""
        self.hp = self.MAX_HP
        self.phase = 1
        self.pending_phase_announcement = None
        self.phase_roar_timer = 0.0
        self.head_y = (self.arena_top + self.arena_bottom) * 0.5
        self.patrol_target_y = self.head_y
        self.is_defeated = False
        self.head_flash_timer = 0.0
        self.body_flash_timer = 0.0
        self.head_stun_timer = 0.0
        self.charge_type = self.CHARGE_NONE
        self.charge_timer = 0.0
        self.orb_serve_timer = 0.70
        self.bolt_cooldown_timer = 2.20

    def get_head_rect(self) -> pygame.Rect:
        """Returns the Dragon Head Pong paddle hitbox."""
        return pygame.Rect(
            int(self.HEAD_X - self.HEAD_WIDTH // 2),
            int(self.head_y - self.HEAD_HEIGHT // 2),
            self.HEAD_WIDTH,
            self.HEAD_HEIGHT,
        )

    def _compute_phase_for_hp(self) -> int:
        """Determines active difficulty phase (1, 2, or 3) from remaining HP."""
        if self.hp <= self.PHASE_3_HP_THRESHOLD:
            return 3
        if self.hp <= self.PHASE_2_HP_THRESHOLD:
            return 2
        return 1

    def _check_phase_transition(self):
        """Triggers a dramatic phase roar when HP crosses a phase threshold."""
        if self.is_defeated:
            return
        new_phase = self._compute_phase_for_hp()
        if new_phase > self.phase:
            self.phase = new_phase
            self.pending_phase_announcement = new_phase
            self.phase_roar_timer = self.PHASE_ROAR_DURATION
            self.charge_type = self.CHARGE_NONE
            self.orb_serve_timer = 0.35
            self.bolt_cooldown_timer = 1.40

    def consume_phase_announcement(self) -> int | None:
        """Pops the newly entered phase number once so the stage can display its banner & FX."""
        announced = self.pending_phase_announcement
        self.pending_phase_announcement = None
        return announced

    def take_head_critical(self) -> bool:
        """Applies critical damage when a Super Smashed orb slams into the Dragon's Head."""
        if self.is_defeated:
            return False
        self.hp = max(0, self.hp - self.HEAD_CRIT_DAMAGE)
        self.head_flash_timer = 0.24
        self.head_stun_timer = self.HEAD_STUN_DURATION
        self.charge_type = self.CHARGE_NONE
        if self.hp <= 0:
            self.is_defeated = True
            return True
        self._check_phase_transition()
        return False

    def take_body_goal(self) -> bool:
        """Applies body damage when a reflected orb gets past the Head and hits the Dragon's Body."""
        if self.is_defeated:
            return False
        self.hp = max(0, self.hp - self.BODY_GOAL_DAMAGE)
        self.body_flash_timer = 0.20
        if self.hp <= 0:
            self.is_defeated = True
            return True
        self._check_phase_transition()
        return False

    def compute_head_deflection(self, orb_y: float) -> tuple[float, float]:
        """
        Returns (angle_rad, curve_rate) when the Dragon's Head bats back a normal orb.
        In Phases 2 and 3, the Dragon can impart curve spin on head returns!
        """
        offset_norm = (orb_y - self.head_y) / (self.HEAD_HEIGHT * 0.5)
        offset_norm = max(-1.0, min(1.0, offset_norm))
        # Add subtle angle bias so returns are never boring dead-flat loops
        if abs(offset_norm) < 0.20:
            offset_norm = random.choice([-0.42, 0.42])
        angle_rad = math.pi - (offset_norm * self.MAX_RETURN_ANGLE_RAD)

        curve_rate = 0.0
        if self.phase >= 2 and random.random() < self.CURVE_CHANCE_BY_PHASE[self.phase] * 0.75:
            spin_dir = -1.0 if offset_norm >= 0 else 1.0
            curve_rate = spin_dir * self.CURVE_RATE_BY_PHASE[self.phase] * 0.85

        return (angle_rad, curve_rate)

    def compute_head_deflection_angle(self, orb_y: float) -> float:
        """Legacy helper returning only the head deflection angle in radians."""
        return self.compute_head_deflection(orb_y)[0]

    def update(
        self,
        dt: float,
        player_y: float,
        active_orbs: list,
        particles: ParticleEmitter,
    ) -> list[DragonSpawn]:
        """
        Updates Dragon Head Pong tracking, phase roar, and firing charge timers.
        Returns a list of DragonSpawn commands (empty, 1 orb/bolt, or combined volley).
        """
        self.anim_time += dt
        if self.head_flash_timer > 0:
            self.head_flash_timer -= dt
        if self.body_flash_timer > 0:
            self.body_flash_timer -= dt
        if self.head_stun_timer > 0:
            self.head_stun_timer -= dt
        if self.phase_roar_timer > 0:
            self.phase_roar_timer -= dt
            if int(self.anim_time * 30) % 2 == 0:
                roar_col = COLOR_RED if self.phase == 3 else COLOR_ORANGE
                particles.burst(self.HEAD_X - 18, self.head_y, count=2, color=roar_col, speed=125.0, size=2.5)

        if self.is_defeated:
            return []

        # 1. Head Pong Paddle AI Tracking (scales across phases 1 -> 2 -> 3)
        track_speed = self.HEAD_TRACK_SPEED_BY_PHASE[self.phase]
        patrol_speed = self.HEAD_PATROL_SPEED_BY_PHASE[self.phase]
        if self.head_stun_timer <= 0 and self.phase_roar_timer <= 0:
            incoming_orbs = [o for o in active_orbs if not o.is_destroyed and o.vx > 0]
            if incoming_orbs:
                # Track the closest orb heading right toward the Dragon!
                closest = max(incoming_orbs, key=lambda o: o.x)
                diff = closest.y - self.head_y
                max_step = track_speed * dt
                if abs(diff) <= max_step:
                    self.head_y = closest.y
                else:
                    self.head_y += max_step if diff > 0 else -max_step
            else:
                # Patrol smoothly across heights so shots come from varied lanes
                if abs(self.patrol_target_y - self.head_y) < 10.0:
                    margin = self.HEAD_HEIGHT * 0.5 + 16.0
                    self.patrol_target_y = random.uniform(self.arena_top + margin, self.arena_bottom - margin)
                diff = self.patrol_target_y - self.head_y
                step = patrol_speed * dt
                self.head_y += step if diff > 0 else -step

        # Clamp head inside top/bottom wind rails
        half_h = self.HEAD_HEIGHT * 0.5
        self.head_y = max(self.arena_top + half_h + 4.0, min(self.arena_bottom - half_h - 4.0, self.head_y))

        # Pause attacks during phase transition roar
        if self.phase_roar_timer > 0:
            return []

        # 2. Charging & Firing Telegraphed Projectiles
        if self.charge_type != self.CHARGE_NONE:
            self.charge_timer -= dt
            # Visual mouth charging sparks
            if int(self.anim_time * 24) % 2 == 0:
                if self.charge_type == self.CHARGE_ORB:
                    particles.burst(self.HEAD_X - 20, self.head_y + 4, count=1, color=COLOR_ORANGE, speed=45.0, size=2.0)
                elif self.charge_type == self.CHARGE_BOLT:
                    particles.burst(self.HEAD_X - 20, self.head_y + 4, count=1, color=COLOR_PURPLE, speed=45.0, size=2.0)
                else:
                    # Combined Volley telegraph emits both Orange & Purple sparks!
                    particles.burst(self.HEAD_X - 20, self.head_y + 4, count=1, color=COLOR_ORANGE, speed=58.0, size=2.2)
                    particles.burst(self.HEAD_X - 20, self.head_y + 4, count=1, color=COLOR_PURPLE, speed=58.0, size=2.2)

            if self.charge_timer <= 0:
                fired_type = self.charge_type
                self.charge_type = self.CHARGE_NONE
                return self._release_charged_attack(fired_type, player_y)
            return []

        # 3. Decide When to Start Charging Next Attack
        if self.head_stun_timer > 0:
            return []

        # Priority 1: Keep a deflectable Pong Orb in play!
        if len(active_orbs) == 0:
            self.orb_serve_timer -= dt
            if self.orb_serve_timer <= 0:
                if self.phase >= 2 and random.random() < self.VOLLEY_CHANCE_BY_PHASE[self.phase]:
                    self.charge_type = self.CHARGE_VOLLEY
                    self.charge_timer = self.VOLLEY_WINDUP_BY_PHASE[self.phase]
                else:
                    self.charge_type = self.CHARGE_ORB
                    self.charge_timer = self.ORB_WINDUP_BY_PHASE[self.phase]
                return []

        # Priority 2: Weave hazardous Shadow Bolts during rallies to pressure the player to dodge!
        self.bolt_cooldown_timer -= dt
        if self.bolt_cooldown_timer <= 0:
            self.charge_type = self.CHARGE_BOLT
            self.charge_timer = self.BOLT_WINDUP_BY_PHASE[self.phase]
            return []

        return []

    def _release_charged_attack(self, charge_type: int, player_y: float) -> list[DragonSpawn]:
        """Emits the projectile(s) for a completed mouth charge."""
        muzzle_x = self.HEAD_X - 22.0
        muzzle_y = self.head_y + 2.0
        orb_speed = self.ORB_SPEED_BY_PHASE[self.phase]
        bolt_speed = self.BOLT_SPEED_BY_PHASE[self.phase]

        if charge_type == self.CHARGE_ORB:
            self.orb_serve_timer = self.ORB_SERVE_COOLDOWN_BY_PHASE[self.phase]
            angle = self._choose_challenging_orb_angle()
            curve_rate = self._roll_curve_rate(angle)
            return [DragonSpawn("orb", muzzle_x, muzzle_y, angle, orb_speed, curve_rate)]

        if charge_type == self.CHARGE_BOLT:
            self.bolt_cooldown_timer = self.BOLT_COOLDOWN_BY_PHASE[self.phase]
            base_angle = self._aim_bolt_at_player(muzzle_x, muzzle_y, player_y)
            if self.phase == 3:
                # Phase 3 Twin Spread Shadow Bolts framing the player's current height (dodgeable center or edge!)
                return [
                    DragonSpawn("bolt", muzzle_x, muzzle_y - 4.0, base_angle - self.TWIN_BOLT_SPREAD_RAD, bolt_speed),
                    DragonSpawn("bolt", muzzle_x, muzzle_y + 4.0, base_angle + self.TWIN_BOLT_SPREAD_RAD, bolt_speed),
                ]
            return [DragonSpawn("bolt", muzzle_x, muzzle_y, base_angle, bolt_speed)]

        # CHARGE_VOLLEY: Combined Volley (1 Deflectable Orb + 1 or 2 Offset Shadow Bolts!)
        self.orb_serve_timer = self.ORB_SERVE_COOLDOWN_BY_PHASE[self.phase]
        self.bolt_cooldown_timer = self.BOLT_COOLDOWN_BY_PHASE[self.phase]
        orb_angle = self._choose_challenging_orb_angle()
        curve_rate = self._roll_curve_rate(orb_angle)

        # Ensure the Shadow Bolt travels on a clearly separated lane from the Orb for 100% fair play!
        sep = self.VOLLEY_BOLT_ANGLE_SEPARATION_RAD
        orb_rel = orb_angle - math.pi  # in roughly [-0.85, +0.85]
        bolt_rel = orb_rel - sep if orb_rel >= 0 else orb_rel + sep
        bolt_angle = math.pi + bolt_rel

        spawns = [
            DragonSpawn("orb", muzzle_x, muzzle_y, orb_angle, orb_speed, curve_rate),
            DragonSpawn("bolt", muzzle_x - 4.0, muzzle_y, bolt_angle, bolt_speed),
        ]
        if self.phase == 3:
            # Add a second outer Shadow Bolt on the opposite flank so the volley feels intense yet fair
            flank_rel = max(-math.radians(46.0), min(math.radians(46.0), orb_rel + (sep if orb_rel >= 0 else -sep)))
            if abs(flank_rel - orb_rel) >= math.radians(14.0):
                spawns.append(
                    DragonSpawn("bolt", muzzle_x - 6.0, muzzle_y, math.pi + flank_rel, bolt_speed * 0.96)
                )
        return spawns

    def _choose_challenging_orb_angle(self) -> float:
        """Selects sharp diagonal & bank-shot angles to test the player's Pong reflexes."""
        if self.phase == 1:
            deg = random.choice([-44.0, -34.0, -24.0, -14.0, 14.0, 24.0, 34.0, 44.0])
        elif self.phase == 2:
            deg = random.choice([-48.0, -38.0, -26.0, -16.0, 16.0, 26.0, 38.0, 48.0])
        else:
            deg = random.choice([-50.0, -42.0, -30.0, -18.0, 18.0, 30.0, 42.0, 50.0])
        return math.pi + math.radians(deg)

    def _roll_curve_rate(self, orb_angle: float) -> float:
        """Rolls banana-curve angular velocity (rad/s) for Phases 2 and 3."""
        if self.phase < 2:
            return 0.0
        if random.random() >= self.CURVE_CHANCE_BY_PHASE[self.phase]:
            return 0.0
        # Curve gently inward or outward for readable banana trajectories
        rel = orb_angle - math.pi
        spin_dir = -1.0 if rel > 0 else 1.0
        if random.random() < 0.30:
            spin_dir = -spin_dir
        return spin_dir * self.CURVE_RATE_BY_PHASE[self.phase]

    def _aim_bolt_at_player(self, muzzle_x: float, muzzle_y: float, player_y: float) -> float:
        """Aims a Shadow Bolt toward the player's current height with slight readable variance."""
        dx = self.PLAYER_AIM_X - muzzle_x
        dy = (player_y + random.uniform(-20.0, 20.0)) - muzzle_y
        return math.atan2(dy, dx)
