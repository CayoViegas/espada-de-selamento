"""
Boss Entity, AI Paddle, 3-Phase Escalation, and Shadow Projectiles for Stage 5 (Forest Hill Arena).
Boss: Shadow Dragon (Dragão das Sombras).
Unique Pong Boss Mechanics:
- The Dragon's moving horned HEAD acts as the opposing Pong paddle!
  - Normal reflected orb hitting the Head -> Dragon bats it back in a faster Pong rally!
  - SUPER SMASH orb hitting the Head -> CRITICAL HIT (-3 HP) shattering through its guard!
- Any reflected orb that slips past the Head into the looming Dragon BODY -> GOAL (-1 HP)!
- 3 Escalating Boss Phases (100-67%, 66-34%, 33-1% HP):
  - Phase 1 (Despertar das Sombras): Challenging bank-shot Pong orbs & occasional Shadow Bolts.
  - Phase 2 (Fúria Alada): Adds Curved Orbs (banana arc) & Combined Volleys (Orb + Shadow Bolt).
  - Phase 3 (Tempestade Dracônica): Faster rallies, sharp Curved Orbs, & Twin-Bolt Combined Volleys.
"""
from dataclasses import dataclass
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
    COLOR_ORANGE,
    COLOR_PINK,
)
from shared.fx.effects import ParticleEmitter
from shared.ui.text_renderer import TextRenderer


@dataclass
class DragonSpawn:
    """Projectile spawn descriptor emitted by the Shadow Dragon's firing state machine."""
    kind: str  # "orb" or "bolt"
    x: float
    y: float
    angle_rad: float
    speed: float
    curve_rate: float = 0.0


class ShadowBolt:
    """Hazardous dark-purple shadow spear fired by the Shadow Dragon; dodge or counter with Super Smash!"""
    WIDTH = 22
    HEIGHT = 10
    BASE_SPEED = 235.0
    SMASH_SPEED_MULT = 1.45
    MAX_SPEED = 510.0
    TRAIL_MAX_LEN = 7

    def __init__(self, x: float, y: float, angle_rad: float, speed: float | None = None):
        self.x = x
        self.y = y
        self.speed = self.BASE_SPEED if speed is None else speed
        self.vx = math.cos(angle_rad) * self.speed
        self.vy = math.sin(angle_rad) * self.speed
        self.is_reflected = False      # True when counter-deflected rightward via timed Super Smash!
        self.is_super_smashed = False  # Always True when reflected -> deals Head Crit (-3) or Body Goal (-1)
        self.is_destroyed = False
        self.anim_time = 0.0
        self.trail: list[tuple[float, float]] = []

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.WIDTH // 2),
            int(self.y - self.HEIGHT // 2),
            self.WIDTH,
            self.HEIGHT,
        )

    def deflect_right_smash(self, angle_rad: float):
        """Counter-deflects the Shadow Bolt rightward as a blazing golden Super Smash spear."""
        self.is_reflected = True
        self.is_super_smashed = True
        self.speed = min(self.MAX_SPEED, max(self.speed, self.BASE_SPEED) * self.SMASH_SPEED_MULT)
        self.vx = abs(math.cos(angle_rad) * self.speed)
        self.vy = math.sin(angle_rad) * self.speed

    def update(self, dt: float, top_y: float, bottom_y: float, particles: ParticleEmitter):
        """Advances shadow bolt and bounces cleanly off top/bottom wind rails."""
        if self.is_destroyed:
            return
        self.anim_time += dt
        if self.is_reflected:
            self.trail.append((self.x, self.y))
            if len(self.trail) > self.TRAIL_MAX_LEN:
                self.trail.pop(0)
        self.x += self.vx * dt
        self.y += self.vy * dt

        half_h = self.HEIGHT * 0.5
        bounce_col = COLOR_GOLD if self.is_reflected else COLOR_PURPLE
        if self.y - half_h <= top_y:
            self.y = top_y + half_h
            self.vy = abs(self.vy)
            particles.burst(self.x, top_y + 2, count=5, color=bounce_col, speed=65.0, size=2.0)
        elif self.y + half_h >= bottom_y:
            self.y = bottom_y - half_h
            self.vy = -abs(self.vy)
            particles.burst(self.x, bottom_y - 2, count=5, color=bounce_col, speed=65.0, size=2.0)

    def draw(self, surface: pygame.Surface):
        if self.is_destroyed:
            return

        cx, cy = int(self.x), int(self.y)
        flicker = int(math.sin(self.anim_time * 28.0) * 2)

        if self.is_reflected:
            # Blazing golden trail + right-pointing Super Smashed spear!
            for idx, (tx, ty) in enumerate(self.trail):
                ratio = (idx + 1) / max(1, len(self.trail))
                r = max(2, int(6 * ratio))
                t_surf = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(t_surf, (*COLOR_GOLD, int(140 * ratio)), (r + 1, r + 1), r)
                surface.blit(t_surf, (int(tx - r - 1), int(ty - r - 1)))

            aura = pygame.Surface((36, 22), pygame.SRCALPHA)
            pygame.draw.ellipse(aura, (255, 185, 45, 130), (0, 0, 36, 22))
            surface.blit(aura, (cx - 18, cy - 11))

            spear_pts = [
                (cx + 14, cy),               # Blazing front tip pointing RIGHT at the Dragon
                (cx + 2, cy - 6 - flicker),  # Upper barb
                (cx - 12, cy - 3),           # Upper tail
                (cx - 7, cy),                # Tail notch
                (cx - 12, cy + 3),           # Lower tail
                (cx + 2, cy + 6 + flicker),  # Lower barb
            ]
            pygame.draw.polygon(surface, COLOR_ORANGE, spear_pts)
            pygame.draw.polygon(surface, COLOR_GOLD, spear_pts, width=2)
            pygame.draw.line(surface, COLOR_WHITE, (cx + 10, cy), (cx - 5, cy), 2)
            return

        # Jagged dark-purple barbed spear pointing left (clear visual contrast vs round golden orbs!)
        aura = pygame.Surface((32, 20), pygame.SRCALPHA)
        pygame.draw.ellipse(aura, (160, 35, 195, 95), (0, 0, 32, 20))
        surface.blit(aura, (cx - 16, cy - 10))

        spear_pts = [
            (cx - 13, cy),              # Razor front tip
            (cx - 2, cy - 6 - flicker), # Upper barb
            (cx + 11, cy - 3),          # Upper tail
            (cx + 6, cy),               # Tail notch
            (cx + 11, cy + 3),          # Lower tail
            (cx - 2, cy + 6 + flicker), # Lower barb
        ]
        pygame.draw.polygon(surface, (58, 16, 86), spear_pts)
        pygame.draw.polygon(surface, COLOR_RED, spear_pts, width=2)
        # Inner crimson core streak
        pygame.draw.line(surface, COLOR_PINK, (cx - 9, cy), (cx + 4, cy), 2)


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
    WING_FLAP_FREQ_BY_PHASE = {1: 4.5, 2: 6.4, 3: 8.6}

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

    # Palette
    COLOR_SCALE_DARK = (26, 20, 38)
    COLOR_SCALE_MID = (48, 34, 68)
    COLOR_SCALE_HIGHLIGHT = (82, 54, 112)
    COLOR_WING_MEMBRANE = (64, 24, 58)
    COLOR_WING_PHASE_2 = (86, 26, 62)
    COLOR_WING_PHASE_3 = (116, 22, 46)
    COLOR_HORN = (175, 168, 192)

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

    def draw(self, surface: pygame.Surface, off_x: int, off_y: int):
        """Renders the colossal Shadow Dragon Body, beating wings, sinuous neck, and Head Paddle."""
        if self.is_defeated:
            return

        body_x = int(self.BODY_GOAL_X + off_x)
        top_y = int(self.arena_top + off_y)
        bot_y = int(self.arena_bottom + off_y)
        center_y = (top_y + bot_y) // 2

        # 1. Colossal Beating Dragon Wings & Looming Shadow Body (Goal Zone: x >= BODY_GOAL_X)
        flap_freq = self.WING_FLAP_FREQ_BY_PHASE[self.phase]
        wing_flap = int(math.sin(self.anim_time * flap_freq) * (14 + self.phase * 2))
        body_col = COLOR_WHITE if self.body_flash_timer > 0 else self.COLOR_SCALE_DARK
        scale_col = COLOR_PINK if self.body_flash_timer > 0 else self.COLOR_SCALE_MID

        if self.body_flash_timer > 0:
            wing_col = COLOR_RED
        elif self.phase == 3:
            wing_col = self.COLOR_WING_PHASE_3
        elif self.phase == 2:
            wing_col = self.COLOR_WING_PHASE_2
        else:
            wing_col = self.COLOR_WING_MEMBRANE

        # Phase 2/3 Enraged Shadow Aura behind Body Goal line
        if self.phase >= 2:
            aura_w = 24 if self.phase == 2 else 36
            aura_col = COLOR_ORANGE if self.phase == 2 else COLOR_RED
            pulse = int(42 + math.sin(self.anim_time * 9.0) * 20)
            aura_surf = pygame.Surface((aura_w, bot_y - top_y), pygame.SRCALPHA)
            aura_surf.fill((*aura_col, max(20, pulse)))
            surface.blit(aura_surf, (body_x - aura_w, top_y))

        # Upper & Lower giant wing silhouettes extending behind the goal line
        upper_wing = [
            (body_x + 8, center_y - 25),
            (body_x - 36, top_y + 12 + wing_flap),
            (INTERNAL_WIDTH, top_y + 4),
            (INTERNAL_WIDTH, center_y),
        ]
        lower_wing = [
            (body_x + 8, center_y + 25),
            (body_x - 36, bot_y - 12 - wing_flap),
            (INTERNAL_WIDTH, bot_y - 4),
            (INTERNAL_WIDTH, center_y),
        ]
        pygame.draw.polygon(surface, wing_col, upper_wing)
        pygame.draw.polygon(surface, wing_col, lower_wing)
        pygame.draw.polygon(surface, self.COLOR_SCALE_HIGHLIGHT, upper_wing, width=1)
        pygame.draw.polygon(surface, self.COLOR_SCALE_HIGHLIGHT, lower_wing, width=1)

        # Massive Shadow Dragon Torso Wall (Body Goal Zone!)
        body_rect = pygame.Rect(body_x, top_y + 2, INTERNAL_WIDTH - body_x, bot_y - top_y - 4)
        pygame.draw.rect(surface, body_col, body_rect)
        border_col = COLOR_WHITE if self.body_flash_timer > 0 else (COLOR_RED if self.phase == 3 else COLOR_PURPLE)
        pygame.draw.line(surface, border_col, (body_x, top_y + 2), (body_x, bot_y - 2), 3)

        # Glowing ribbed chest scales along the Body Goal line
        node_col = COLOR_GOLD if self.body_flash_timer > 0 else (COLOR_RED if self.phase == 3 else (COLOR_ORANGE if self.phase == 2 else (110, 42, 130)))
        for sy in range(top_y + 18, bot_y - 14, 24):
            pygame.draw.arc(surface, scale_col, (body_x + 4, sy - 8, 34, 18), math.pi * 0.6, math.pi * 1.4, 3)
            pygame.draw.circle(surface, node_col, (body_x + 22, sy), 3)

        # 2. Sinuous Segmented Dragon Neck connecting Torso -> Moving Head Paddle
        hx = int(self.HEAD_X + off_x)
        hy = int(self.head_y + off_y)
        neck_start = (body_x + 12, center_y)
        for i in range(1, 5):
            t = i / 5.0
            nx = int(neck_start[0] + (hx + 10 - neck_start[0]) * t)
            ny = int(neck_start[1] + (hy - neck_start[1]) * t + math.sin(self.anim_time * 5.0 + i) * 4.0)
            seg_r = int(14 - i * 1.2)
            pygame.draw.circle(surface, self.COLOR_SCALE_MID, (nx, ny), seg_r)
            pygame.draw.circle(surface, self.COLOR_SCALE_HIGHLIGHT, (nx, ny), seg_r, width=1)

        # 3. Horned Shadow Dragon HEAD (The Opposing Pong Paddle!)
        head_rect = self.get_head_rect().move(off_x, off_y)
        head_col = COLOR_WHITE if self.head_flash_timer > 0 else self.COLOR_SCALE_MID
        jaw_open = 8 if self.phase_roar_timer > 0 else (6 if self.charge_type != self.CHARGE_NONE else 2)

        # Subtle paddle boundary glow so player clearly sees the Head's Pong paddle reach
        paddle_glow = pygame.Surface((head_rect.width + 8, head_rect.height + 8), pygame.SRCALPHA)
        if self.head_flash_timer > 0:
            glow_col = COLOR_GOLD
        elif self.phase == 3:
            glow_col = COLOR_RED
        elif self.phase == 2:
            glow_col = COLOR_ORANGE
        else:
            glow_col = COLOR_PURPLE
        pygame.draw.rect(paddle_glow, (*glow_col, 72), (0, 0, head_rect.width + 8, head_rect.height + 8), border_radius=8)
        surface.blit(paddle_glow, (head_rect.left - 4, head_rect.top - 4))

        # Swept Back Horns (top & bottom of head paddle!)
        horn_col = COLOR_GOLD if self.phase == 3 else self.COLOR_HORN
        top_horn = [(hx + 2, head_rect.top + 8), (hx + 24, head_rect.top - 10), (hx + 12, head_rect.top + 18)]
        bot_horn = [(hx + 2, head_rect.bottom - 8), (hx + 24, head_rect.bottom + 10), (hx + 12, head_rect.bottom - 18)]
        pygame.draw.polygon(surface, horn_col, top_horn)
        pygame.draw.polygon(surface, horn_col, bot_horn)

        # Upper Cranium & Snout
        upper_snout = [
            (head_rect.left, hy - 2 - jaw_open),
            (head_rect.left + 8, head_rect.top + 4),
            (head_rect.right, head_rect.top + 6),
            (head_rect.right, hy - 1),
        ]
        pygame.draw.polygon(surface, head_col, upper_snout)
        outline_col = COLOR_GOLD if self.head_flash_timer > 0 else (COLOR_RED if self.phase == 3 else self.COLOR_SCALE_HIGHLIGHT)
        pygame.draw.polygon(surface, outline_col, upper_snout, width=2)

        # Lower Jaw
        lower_jaw = [
            (head_rect.left + 4, hy + 2 + jaw_open),
            (head_rect.right, hy + 2),
            (head_rect.right, head_rect.bottom - 6),
            (head_rect.left + 10, head_rect.bottom - 4),
        ]
        pygame.draw.polygon(surface, self.COLOR_SCALE_DARK if self.head_flash_timer <= 0 else COLOR_PINK, lower_jaw)
        pygame.draw.polygon(surface, outline_col, lower_jaw, width=2)

        # Fierce Glowing Dragon Eye
        eye_col = COLOR_GOLD if (self.head_stun_timer > 0 or self.phase >= 2) else COLOR_RED
        pygame.draw.polygon(surface, eye_col, [(hx - 6, hy - 12), (hx + 4, hy - 16), (hx + 2, hy - 9)])
        pygame.draw.circle(surface, COLOR_WHITE, (hx - 2, hy - 12), 1)

        # Telegraphed Mouth Charge Orb / Combined Volley Dual-Ring!
        if self.charge_type != self.CHARGE_NONE:
            mx, my = head_rect.left - 2, hy + 2
            charge_r = 5 + int(math.sin(self.anim_time * 32.0) * 2)
            if self.charge_type == self.CHARGE_ORB:
                pygame.draw.circle(surface, COLOR_ORANGE, (mx, my), charge_r + 2)
                pygame.draw.circle(surface, COLOR_GOLD, (mx, my), charge_r)
            elif self.charge_type == self.CHARGE_BOLT:
                pygame.draw.circle(surface, COLOR_PURPLE, (mx, my), charge_r + 2)
                pygame.draw.circle(surface, COLOR_RED, (mx, my), charge_r)
            else:
                # Combined Volley: Pulsing Purple outer ring + blazing Orange/Gold core!
                pygame.draw.circle(surface, COLOR_PURPLE, (mx, my), charge_r + 5, width=2)
                pygame.draw.circle(surface, COLOR_ORANGE, (mx, my), charge_r + 2)
                pygame.draw.circle(surface, COLOR_GOLD, (mx, my), max(2, charge_r - 1))

    def draw_boss_hud(self, surface: pygame.Surface):
        """Draws the Shadow Dragon's HP bar with Phase I/II/III badge and phase threshold ticks."""
        bar_w = 236
        bar_h = 11
        bar_x = INTERNAL_WIDTH - bar_w - 18
        bar_y = 26

        border_col = COLOR_RED if self.phase == 3 else (COLOR_ORANGE if self.phase == 2 else COLOR_PURPLE)
        TextRenderer.draw_panel(
            surface,
            pygame.Rect(bar_x - 8, 6, bar_w + 16, 40),
            bg_color=(20, 14, 28),
            border_color=border_col,
            border_width=1,
        )
        phase_tag = self.PHASE_ROMAN[self.phase]
        title_col = COLOR_RED if self.phase == 3 else (COLOR_ORANGE if self.phase == 2 else COLOR_GOLD)
        TextRenderer.draw_text(
            surface,
            f"DRAGÃO FASE {phase_tag} ({self.hp}/{self.MAX_HP} HP)",
            bar_x + bar_w // 2,
            10,
            size=11,
            color=title_col,
            align="center",
        )
        pygame.draw.rect(surface, (30, 18, 36), (bar_x, bar_y, bar_w, bar_h))
        fill_w = max(0, int(bar_w * (self.hp / self.MAX_HP)))
        if fill_w > 0:
            fill_col = COLOR_RED if self.phase == 3 else ((185, 58, 128) if self.phase == 2 else COLOR_PURPLE)
            pygame.draw.rect(surface, fill_col, (bar_x, bar_y, fill_w, bar_h))
            pygame.draw.line(surface, COLOR_PINK, (bar_x, bar_y + 1), (bar_x + fill_w, bar_y + 1), 1)

        # Phase threshold divider ticks at 1/3 (10 HP) and 2/3 (20 HP)
        tick_1 = bar_x + int(bar_w * (self.PHASE_3_HP_THRESHOLD / self.MAX_HP))
        tick_2 = bar_x + int(bar_w * (self.PHASE_2_HP_THRESHOLD / self.MAX_HP))
        pygame.draw.line(surface, COLOR_GOLD, (tick_1, bar_y), (tick_1, bar_y + bar_h), 1)
        pygame.draw.line(surface, COLOR_GOLD, (tick_2, bar_y), (tick_2, bar_y + bar_h), 1)

        pygame.draw.rect(surface, COLOR_GOLD, (bar_x, bar_y, bar_w, bar_h), width=1)
