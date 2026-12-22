"""
5-Wave Dual-Flank Wave Director for Stage 6 (Tower Pinnacle — Action Tower Defense).
Schedules progressive Left & Right Void Portal spawns across Waves 1-5 with prep breathers.
"""
from dataclasses import dataclass
from src.entities.stage_06_tower_defense.stage_06_enemies import TowerEnemy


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
