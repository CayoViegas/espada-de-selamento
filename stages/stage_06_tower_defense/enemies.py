"""
Enemy Archetypes, Ranged Enemy Bolts, and 5-Wave Dual-Flank Director for Stage 6 (Tower Pinnacle).
6 Progressive Enemy Archetypes:
1. Scout (Batedor Sombrio)         - Wave 1+: Fast ground runner attacking Turrets & Tower.
2. Shield (Escudeiro Blindado)     - Wave 2+: High-HP armored frontline tank.
3. Gargoyle (Gárgula do Vazio)     - Wave 2+: Flying unit swooping over Turrets toward the Tower!
4. Sapper (Demolidor Explosivo)    - Wave 3+: Fast bomber dealing heavy detonation damage to Turrets/Tower.
5. Caster (Atirador Arcano)        - Wave 4+: Ranged mage lobbing dark bolts from mid-range.
6. Siege Titan (Titã do Cerco)     - Wave 5 Climax: Colossal armored mini-boss juggernaut!
"""
from dataclasses import dataclass
import math
import random
import pygame
from core.constants import (
    INTERNAL_WIDTH,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_LIGHT_GRAY,
    COLOR_ORANGE,
    COLOR_PINK,
    COLOR_GREEN,
)
from shared.fx.effects import ParticleEmitter


class EnemyBolt:
    """Dark arcane bolt fired by an Arcane Caster toward Turrets, Hero, or Central Tower."""
    RADIUS = 5
    SPEED = 205.0
    TURRET_DAMAGE = 8
    TOWER_DAMAGE = 6
    MAX_LIFETIME = 2.6

    def __init__(self, x: float, y: float, vx: float, vy: float):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.lifetime = self.MAX_LIFETIME
        self.is_destroyed = False
        self.anim_time = 0.0

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.x - self.RADIUS),
            int(self.y - self.RADIUS),
            self.RADIUS * 2,
            self.RADIUS * 2,
        )

    def update(self, dt: float, world_width: float):
        if self.is_destroyed:
            return
        self.anim_time += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.lifetime -= dt
        if self.lifetime <= 0 or self.x < -20 or self.x > world_width + 20:
            self.is_destroyed = True

    def draw(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        if self.is_destroyed:
            return
        sx = int(self.x - cam_x + off_x)
        sy = int(self.y + off_y)
        if sx < -20 or sx > INTERNAL_WIDTH + 20:
            return
        pulse = 1 if int(self.anim_time * 18) % 2 == 0 else 0
        pygame.draw.circle(surface, COLOR_PURPLE, (sx, sy), self.RADIUS + 2 + pulse)
        pygame.draw.circle(surface, COLOR_RED, (sx, sy), self.RADIUS)
        pygame.draw.circle(surface, COLOR_PINK, (sx, sy), 2)


class TowerEnemy:
    """Base enemy marching or flying from Left/Right Void Portals toward the Central Tower."""
    KIND_SCOUT = "scout"
    KIND_SHIELD = "shield"
    KIND_GARGOYLE = "gargoyle"
    KIND_SAPPER = "sapper"
    KIND_CASTER = "caster"
    KIND_TITAN = "titan"

    # Stat Tables (hp, speed, width, height, dmg_turret, dmg_tower, attack_cd, drop_count, drop_val, is_flying, is_boss)
    STATS = {
        KIND_SCOUT:    (6,  78.0, 18, 24,  6,  5, 0.85, 2, 5, False, False),
        KIND_SHIELD:   (20, 42.0, 24, 32, 10,  8, 1.15, 3, 5, False, False),
        KIND_GARGOYLE: (9,  68.0, 24, 20,  6,  7, 1.00, 2, 6, True,  False),
        KIND_SAPPER:   (7,  98.0, 20, 22, 22, 16, 0.40, 3, 5, False, False),
        KIND_CASTER:   (12, 48.0, 20, 30,  8,  6, 1.85, 3, 6, False, False),
        KIND_TITAN:    (85, 28.0, 42, 56, 20, 16, 1.35, 8, 5, False, True),
    }

    CASTER_RANGE = 175.0
    FLYING_ALTITUDE_MIN = 70.0
    FLYING_ALTITUDE_MAX = 98.0
    TOWER_STOP_MARGIN = 48.0

    def __init__(self, kind: str, spawn_x: float, ground_y: float, tower_x: float):
        self.kind = kind
        (
            max_hp,
            speed,
            width,
            height,
            dmg_turret,
            dmg_tower,
            attack_cd,
            drop_count,
            drop_val,
            is_flying,
            is_boss,
        ) = self.STATS[kind]

        self.x = spawn_x
        self.ground_y = ground_y
        self.tower_x = tower_x
        self.direction = 1 if spawn_x < tower_x else -1

        self.max_hp = max_hp
        self.hp = max_hp
        self.speed = speed
        self.width = width
        self.height = height
        self.dmg_turret = dmg_turret
        self.dmg_tower = dmg_tower
        self.attack_cd = attack_cd
        self.drop_count = drop_count
        self.drop_value = drop_val
        self.is_flying = is_flying
        self.is_boss = is_boss

        self.base_altitude = random.uniform(self.FLYING_ALTITUDE_MIN, self.FLYING_ALTITUDE_MAX) if is_flying else 0.0
        self.y = (ground_y - self.base_altitude) if is_flying else ground_y

        self.attack_timer = 0.25
        self.flash_timer = 0.0
        self.anim_time = random.uniform(0.0, 6.28)
        self.detonated = False  # True if Sapper self-destructed (no Fragment drop!)

    @property
    def is_alive(self) -> bool:
        return self.hp > 0

    def get_target_point(self) -> tuple[float, float]:
        if self.is_flying:
            return (self.x, self.y)
        return (self.x, self.y - self.height * 0.5)

    def get_rect(self) -> pygame.Rect:
        if self.is_flying:
            return pygame.Rect(
                int(self.x - self.width // 2),
                int(self.y - self.height // 2),
                self.width,
                self.height,
            )
        return pygame.Rect(
            int(self.x - self.width // 2),
            int(self.y - self.height),
            self.width,
            self.height,
        )

    def take_damage(self, amount: int) -> bool:
        """Applies damage; returns True if defeated on this hit."""
        if not self.is_alive:
            return False
        self.hp = max(0, self.hp - amount)
        self.flash_timer = 0.12
        return self.hp <= 0

    def update(
        self,
        dt: float,
        slots: list,
        particles: ParticleEmitter,
    ) -> tuple[int, object | None, EnemyBolt | None]:
        """
        Advances movement and attacks against blocking Turrets or the Central Tower.
        Returns (tower_damage, attacked_turret_or_None, spawned_bolt_or_None).
        """
        if not self.is_alive:
            return (0, None, None)

        self.anim_time += dt
        if self.flash_timer > 0:
            self.flash_timer -= dt
        if self.attack_timer > 0:
            self.attack_timer -= dt

        if self.is_flying:
            self.y = self.ground_y - self.base_altitude + math.sin(self.anim_time * 5.0) * 10.0

        # 1. Determine nearest blocking FixedTurret ahead on the path to the Tower (ignored by Flying Gargoyles!)
        blocking_turret = None
        if not self.is_flying:
            best_dist = 9999.0
            for slot in slots:
                t = slot.turret
                if t is None or not t.is_alive:
                    continue
                # Only consider turrets ahead of us between our position and the Tower
                if self.direction > 0 and self.x - 10 <= t.x <= self.tower_x:
                    d = t.x - self.x
                elif self.direction < 0 and self.tower_x <= t.x <= self.x + 10:
                    d = self.x - t.x
                else:
                    continue
                if d < best_dist:
                    best_dist = d
                    blocking_turret = t

        dist_to_tower = abs(self.tower_x - self.x)

        # 2. Arcane Caster stops at mid-range to fire dark bolts!
        if self.kind == self.KIND_CASTER:
            target_x = None
            target_y = self.ground_y - 22.0
            if blocking_turret is not None and abs(blocking_turret.x - self.x) <= self.CASTER_RANGE:
                target_x = blocking_turret.x
                target_y = blocking_turret.turret_y
            elif dist_to_tower <= self.CASTER_RANGE + 20.0:
                target_x = self.tower_x
                target_y = self.ground_y - 26.0

            if target_x is not None:
                if self.attack_timer <= 0:
                    self.attack_timer = self.attack_cd
                    origin_y = self.y - 18.0
                    ang = math.atan2(target_y - origin_y, target_x - self.x)
                    vx = math.cos(ang) * EnemyBolt.SPEED
                    vy = math.sin(ang) * EnemyBolt.SPEED
                    particles.burst(self.x + self.direction * 10, origin_y, count=6, color=COLOR_PURPLE, speed=70.0, size=2.0)
                    return (0, None, EnemyBolt(self.x + self.direction * 10, origin_y, vx, vy))
                return (0, None, None)

        # 3. Melee contact with blocking FixedTurret
        if blocking_turret is not None and abs(blocking_turret.x - self.x) <= (self.width * 0.5 + 18.0):
            if self.kind == self.KIND_SAPPER:
                # Sapper detonates violently against the Turret!
                self.hp = 0
                self.detonated = True
                particles.burst(self.x, self.y - 12, count=26, color=COLOR_ORANGE, speed=175.0, size=3.5)
                particles.burst(self.x, self.y - 12, count=16, color=COLOR_RED, speed=145.0, size=3.0)
                blocking_turret.take_damage(self.dmg_turret)
                return (0, blocking_turret, None)

            if self.attack_timer <= 0:
                self.attack_timer = self.attack_cd
                blocking_turret.take_damage(self.dmg_turret)
                particles.burst(blocking_turret.x, blocking_turret.turret_y, count=7, color=COLOR_RED, speed=90.0, size=2.0)
                return (0, blocking_turret, None)
            return (0, None, None)

        # 4. Melee contact with Central Pinnacle Tower
        stop_dist = self.TOWER_STOP_MARGIN + (self.width * 0.4)
        if dist_to_tower <= stop_dist:
            if self.kind == self.KIND_SAPPER:
                self.hp = 0
                self.detonated = True
                particles.burst(self.x, self.y - 14, count=28, color=COLOR_ORANGE, speed=180.0, size=3.5)
                particles.burst(self.x, self.y - 14, count=16, color=COLOR_RED, speed=150.0, size=3.0)
                return (self.dmg_tower, None, None)

            if self.attack_timer <= 0:
                self.attack_timer = self.attack_cd
                particles.burst(self.x + self.direction * 10, self.y - 16, count=8, color=COLOR_RED, speed=95.0, size=2.2)
                return (self.dmg_tower, None, None)
            return (0, None, None)

        # 5. March / Fly forward toward the Central Tower
        self.x += self.direction * self.speed * dt
        return (0, None, None)

    def draw(self, surface: pygame.Surface, cam_x: float, off_x: int, off_y: int):
        if not self.is_alive:
            return
        sx = int(self.x - cam_x + off_x)
        sy = int(self.y + off_y)
        if sx < -50 or sx > INTERNAL_WIDTH + 50:
            return

        flash = self.flash_timer > 0
        step_bob = int(abs(math.sin(self.anim_time * 9.0)) * 3) if not self.is_flying else 0

        if self.kind == self.KIND_SCOUT:
            body_col = COLOR_WHITE if flash else (120, 38, 150)
            pygame.draw.rect(surface, body_col, (sx - 7, sy - 18 - step_bob, 14, 16), border_radius=3)
            pygame.draw.circle(surface, COLOR_PINK if not flash else COLOR_WHITE, (sx + self.direction * 3, sy - 13 - step_bob), 2)
            pygame.draw.line(surface, COLOR_RED, (sx + self.direction * 5, sy - 10 - step_bob), (sx + self.direction * 12, sy - 15 - step_bob), 2)

        elif self.kind == self.KIND_SHIELD:
            body_col = COLOR_WHITE if flash else (72, 64, 96)
            pygame.draw.rect(surface, body_col, (sx - 10, sy - 30 - step_bob, 20, 28), border_radius=4)
            pygame.draw.rect(surface, COLOR_LIGHT_GRAY, (sx - 10, sy - 30 - step_bob, 20, 28), width=2, border_radius=4)
            # Heavy tower shield held in front
            sh_x = sx + (6 if self.direction > 0 else -14)
            pygame.draw.rect(surface, COLOR_PURPLE if not flash else COLOR_GOLD, (sh_x, sy - 28 - step_bob, 8, 24), border_radius=2)
            pygame.draw.rect(surface, COLOR_GOLD, (sh_x, sy - 28 - step_bob, 8, 24), width=1, border_radius=2)
            pygame.draw.circle(surface, COLOR_RED, (sx + self.direction * 2, sy - 22 - step_bob), 2)

        elif self.kind == self.KIND_GARGOYLE:
            wing_flap = int(math.sin(self.anim_time * 14.0) * 9)
            body_col = COLOR_WHITE if flash else (92, 34, 128)
            wing_col = COLOR_PINK if flash else (142, 42, 168)
            # Flapping wings
            pygame.draw.polygon(surface, wing_col, [(sx, sy - 2), (sx - 15, sy - 10 + wing_flap), (sx - 6, sy + 5)])
            pygame.draw.polygon(surface, wing_col, [(sx, sy - 2), (sx + 15, sy - 10 + wing_flap), (sx + 6, sy + 5)])
            pygame.draw.ellipse(surface, body_col, (sx - 8, sy - 7, 16, 14))
            pygame.draw.circle(surface, COLOR_GOLD, (sx + self.direction * 4, sy - 2), 2)

        elif self.kind == self.KIND_SAPPER:
            pulse = int(math.sin(self.anim_time * 22.0) * 2)
            body_col = COLOR_WHITE if flash else (195, 48, 34)
            pygame.draw.circle(surface, COLOR_ORANGE, (sx, sy - 12 - step_bob), 11 + pulse)
            pygame.draw.circle(surface, body_col, (sx, sy - 12 - step_bob), 9)
            pygame.draw.circle(surface, COLOR_GOLD, (sx, sy - 12 - step_bob), 4)
            pygame.draw.line(surface, COLOR_WHITE, (sx, sy - 21 - step_bob), (sx - self.direction * 4, sy - 26 - step_bob), 2)

        elif self.kind == self.KIND_CASTER:
            robe_col = COLOR_WHITE if flash else (54, 24, 88)
            robe_pts = [(sx, sy - 30 - step_bob), (sx + 10, sy - 2), (sx - 10, sy - 2)]
            pygame.draw.polygon(surface, robe_col, robe_pts)
            pygame.draw.polygon(surface, COLOR_PURPLE, robe_pts, width=2)
            pygame.draw.circle(surface, COLOR_RED, (sx + self.direction * 3, sy - 21 - step_bob), 2)
            # Floating arcane staff orb
            staff_x = sx + self.direction * 11
            pygame.draw.line(surface, COLOR_GOLD, (staff_x, sy - 4), (staff_x, sy - 26), 2)
            pygame.draw.circle(surface, COLOR_PINK, (staff_x, sy - 28), 4)

        elif self.kind == self.KIND_TITAN:
            body_col = COLOR_WHITE if flash else (62, 24, 48)
            armor_col = COLOR_GOLD if flash else (112, 34, 58)
            # Colossal Siege Titan Silhouette
            pygame.draw.rect(surface, body_col, (sx - 18, sy - 50 - step_bob, 36, 48), border_radius=6)
            pygame.draw.rect(surface, armor_col, (sx - 20, sy - 46 - step_bob, 40, 18), border_radius=4)
            pygame.draw.rect(surface, COLOR_GOLD, (sx - 18, sy - 50 - step_bob, 36, 48), width=2, border_radius=6)
            # Crown Horns & Glowing Eyes
            pygame.draw.polygon(surface, COLOR_GOLD, [(sx - 14, sy - 48 - step_bob), (sx - 22, sy - 62 - step_bob), (sx - 6, sy - 50 - step_bob)])
            pygame.draw.polygon(surface, COLOR_GOLD, [(sx + 14, sy - 48 - step_bob), (sx + 22, sy - 62 - step_bob), (sx + 6, sy - 50 - step_bob)])
            pygame.draw.circle(surface, COLOR_RED, (sx + self.direction * 6, sy - 39 - step_bob), 4)
            pygame.draw.circle(surface, COLOR_GOLD, (sx + self.direction * 6, sy - 39 - step_bob), 2)

        # Mini HP Bar (always visible on Boss Titan, or when damaged on standard foes)
        if self.is_boss or self.hp < self.max_hp:
            bw = 46 if self.is_boss else 24
            bh = 5 if self.is_boss else 3
            bar_y = (sy - self.height // 2 - 10) if self.is_flying else (sy - self.height - 10)
            fill = max(0, int(bw * (self.hp / self.max_hp)))
            pygame.draw.rect(surface, COLOR_DARK_GRAY, (sx - bw // 2, bar_y, bw, bh))
            pygame.draw.rect(surface, COLOR_GOLD if self.is_boss else COLOR_RED, (sx - bw // 2, bar_y, fill, bh))


@dataclass
class SpawnEvent:
    """Single scheduled enemy spawn from either the Left or Right Void Portal."""
    delay: float
    kind: str
    side: str  # "left" or "right"


class WaveDirector:
    """Orchestrates 5 escalating dual-flank Tower Defense waves with inter-wave prep breathers."""
    TOTAL_WAVES = 5
    PREP_DURATION = 5.5

    WAVE_NAMES = {
        1: "ONDA 1/5 - VANGUARDA SOMBRIA",
        2: "ONDA 2/5 - ESCUDOS E ASAS",
        3: "ONDA 3/5 - BRECHA DOS DEMOLIDORES",
        4: "ONDA 4/5 - FOGO ARCANO",
        5: "ONDA 5/5 - O CERCO DO TITA!",
    }

    def __init__(self):
        self.current_wave = 0
        self.in_prep = True
        self.prep_timer = 3.2
        self.spawn_queue: list[SpawnEvent] = []
        self.spawn_timer = 0.0
        self.all_waves_cleared = False

    def reset(self):
        self.current_wave = 0
        self.in_prep = True
        self.prep_timer = 3.2
        self.spawn_queue.clear()
        self.spawn_timer = 0.0
        self.all_waves_cleared = False

    def skip_prep(self) -> str | None:
        """Immediately starts the next wave if currently in a prep phase; returns banner title."""
        if self.in_prep and not self.all_waves_cleared:
            return self._start_next_wave()
        return None

    def _start_next_wave(self) -> str:
        self.current_wave += 1
        self.in_prep = False
        self.spawn_queue = self._build_wave_schedule(self.current_wave)
        self.spawn_timer = 0.25
        return self.WAVE_NAMES.get(self.current_wave, f"ONDA {self.current_wave}/{self.TOTAL_WAVES}")

    def _build_wave_schedule(self, wave: int) -> list[SpawnEvent]:
        """Builds balanced, exciting Left+Right Portal schedules for Waves 1 through 5."""
        S = TowerEnemy.KIND_SCOUT
        H = TowerEnemy.KIND_SHIELD
        G = TowerEnemy.KIND_GARGOYLE
        B = TowerEnemy.KIND_SAPPER
        C = TowerEnemy.KIND_CASTER
        T = TowerEnemy.KIND_TITAN

        if wave == 1:
            seq = [
                (0.4, S, "left"), (1.2, S, "right"),
                (1.6, S, "left"), (1.2, S, "right"),
                (1.5, S, "left"), (0.8, S, "right"),
                (1.4, S, "left"), (0.9, S, "right"),
            ]
        elif wave == 2:
            seq = [
                (0.4, H, "left"), (1.0, S, "right"),
                (1.5, G, "right"), (1.2, S, "left"),
                (1.6, H, "right"), (1.0, G, "left"),
                (1.4, S, "left"), (0.9, S, "right"),
                (1.3, G, "right"), (0.9, G, "left"),
                (1.2, S, "left"), (0.8, H, "right"),
            ]
        elif wave == 3:
            seq = [
                (0.4, B, "left"), (1.2, H, "right"),
                (1.4, G, "left"), (0.9, S, "right"),
                (1.5, B, "right"), (1.0, S, "left"),
                (1.4, H, "left"), (0.9, G, "right"),
                (1.3, B, "left"), (0.8, B, "right"),
                (1.4, G, "left"), (0.9, H, "right"),
                (1.1, S, "left"), (0.8, S, "right"),
                (1.0, G, "right"),
            ]
        elif wave == 4:
            seq = [
                (0.4, H, "left"), (0.9, C, "left"),
                (1.4, H, "right"), (0.9, C, "right"),
                (1.3, G, "left"), (0.8, B, "right"),
                (1.4, S, "left"), (0.8, G, "right"),
                (1.3, C, "left"), (0.9, B, "left"),
                (1.3, H, "right"), (0.9, C, "right"),
                (1.2, G, "left"), (0.8, G, "right"),
                (1.1, B, "right"), (0.8, S, "left"),
                (1.0, S, "right"), (0.8, G, "left"),
            ]
        else:
            # Wave 5 Climax: Colossal Siege Titan + Dual-Flank Full Assault!
            seq = [
                (0.4, T, "left"), (0.9, C, "left"),
                (1.2, H, "right"), (0.9, G, "right"),
                (1.3, B, "right"), (1.0, G, "left"),
                (1.4, S, "right"), (0.8, B, "left"),
                (1.4, C, "right"), (0.9, G, "left"),
                (1.3, H, "left"), (0.9, B, "right"),
                (1.2, G, "right"), (0.8, S, "left"),
                (1.2, C, "left"), (0.8, G, "right"),
                (1.1, B, "left"), (0.9, S, "right"),
            ]

        return [SpawnEvent(delay, kind, side) for delay, kind, side in seq]

    def update(
        self,
        dt: float,
        active_enemies: list[TowerEnemy],
        left_portal_x: float,
        right_portal_x: float,
        ground_y: float,
        tower_x: float,
    ) -> tuple[list[TowerEnemy], str | None, bool]:
        """
        Advances wave timers and spawns due foes.
        Returns (newly_spawned_enemies, banner_event_or_None, wave_just_cleared_flag).
        """
        if self.all_waves_cleared:
            return ([], None, False)

        # 1. Prep breather countdown before starting the next wave
        if self.in_prep:
            self.prep_timer -= dt
            if self.prep_timer <= 0:
                banner = self._start_next_wave()
                return ([], banner, False)
            return ([], None, False)

        # 2. Emit scheduled enemies from Left & Right Void Portals
        spawned: list[TowerEnemy] = []
        if self.spawn_queue:
            self.spawn_timer -= dt
            while self.spawn_queue and self.spawn_timer <= 0:
                ev = self.spawn_queue.pop(0)
                sx = left_portal_x if ev.side == "left" else right_portal_x
                spawned.append(TowerEnemy(ev.kind, sx, ground_y, tower_x))
                if self.spawn_queue:
                    self.spawn_timer += self.spawn_queue[0].delay

        # 3. Check Wave Clear when queue is empty and all spawned enemies are defeated
        if not self.spawn_queue and not any(e.is_alive for e in active_enemies) and not spawned:
            if self.current_wave >= self.TOTAL_WAVES:
                self.all_waves_cleared = True
                return ([], "TODAS AS 5 ONDAS VENCIDAS!", True)
            self.in_prep = True
            self.prep_timer = self.PREP_DURATION
            return ([], f"ONDA {self.current_wave} CONCLUIDA! [ENTER] PROXIMA", True)

        return (spawned, None, False)
