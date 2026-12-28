"""Rules of the boss fight in the arena of the Secret 3 tower.

Only one part acts at a time, so every attack has a way out. Attacks: a hand slams
the player's column or sweeps the floor from the far wall (jump it); the head dives
on the player's column and stays lowered for a while. Only the strike phase hurts.
Openings are earned by dodging: a strike that touches the player retracts at once,
and the sword cannot reach that part until its next attack.
The head takes damage only when both hands are destroyed and it is lowered.

The session calls `update` once per step while in the arena, and builds a new fight
on restart. Events added to `session.events`: boss_warning, boss_strike, boss_hit,
boss_protected, hand_destroyed, boss_defeated.
"""
import random

from src.entities.secret_03_tower import secret_03_layout as layout
from src.entities.secret_03_tower.secret_03_boss import (
    DESTROYED,
    HAND_HOMES,
    HEAD_HOME,
    IDLE,
    REST,
    RETURN,
    STRIKE,
    WARN,
    BossPart,
    new_hands,
    new_head,
)

# Times in steps (120 per second), positions in logical px.
INTRO_STEPS = 120
GAP_STEPS = 72  # pause between attacks
SLAM_WARNING = 108
DIVE_WARNING = 132
SWEEP_WARNING = 120
SLAM_STEPS = 30
DIVE_STEPS = 48
SWEEP_SPEED = 260.0  # px/s
HAND_REST = 168
HEAD_REST_GUARDED = 120  # while a hand lives
HEAD_REST_OPEN = 216
RETURN_STEPS = 72
HEAD_LOW_Y = 266.0  # center of the diving head: bottom 14 px above the floor
LOWERED_FROM = 250.0  # the head is "lowered" once its bottom passes this line
FLASH_STEPS = 18


class BossFight:
    def __init__(self, rng: random.Random) -> None:
        self._rng = rng
        self.head = new_head()
        self.hands = new_hands()
        self.actor: BossPart | None = None  # the part that is attacking
        self._wait = INTRO_STEPS
        self._turn = 0

    @property
    def parts(self) -> list[BossPart]:
        return [self.head, *self.hands]

    @property
    def alive_hands(self) -> list[BossPart]:
        return [hand for hand in self.hands if hand.alive]

    @property
    def head_vulnerable(self) -> bool:
        return (
            self.head.alive
            and not self.alive_hands
            and self.head.rect.bottom >= LOWERED_FROM
        )

    @property
    def defeated(self) -> bool:
        return not self.head.alive

    def update(self, session) -> None:
        """One step: the attacking part moves, then sword and body contact count."""
        if self.defeated or session.camera_y:  # the camera is still arriving
            return
        for part in self.parts:
            part.flash_steps = max(part.flash_steps - 1, 0)
            part.blocked_steps = max(part.blocked_steps - 1, 0)
        self._act(session)
        self._take_hits(session)

    def _act(self, session) -> None:
        part = self.actor
        if part is None:
            self._wait -= 1
            if self._wait <= 0:
                self._start_attack(session)
            return
        done = part.advance()
        if part.phase == STRIKE and session.player.hitbox.colliderect(part.rect):
            session.hurt()  # while invulnerable it still counts as a connect
            part.connected = True
            part.begin(RETURN, RETURN_STEPS, self._home(part))
            return
        if not done:
            return
        if part.phase == WARN:
            self._strike(part)
            self._emit(session, "boss_strike", part)
        elif part.phase == STRIKE:
            if part.name != "head":
                part.begin(REST, HAND_REST)
            else:
                part.begin(REST, HEAD_REST_GUARDED if self.alive_hands else HEAD_REST_OPEN)
        elif part.phase == REST:
            part.begin(RETURN, RETURN_STEPS, self._home(part))
        else:
            part.begin(IDLE)
            self.actor = None
            self._wait = GAP_STEPS

    def _start_attack(self, session) -> None:
        # Turns: two for the hands, one for the head; only the head once they are gone.
        hands = self.alive_hands
        turns = [hands[0], hands[-1], self.head] if hands else [self.head]
        part = self.actor = turns[self._turn % len(turns)]
        self._turn += 1
        part.connected = False
        aim = session.player.hitbox.centerx
        left = layout.WALLS[0].right + part.width / 2
        right = layout.WALLS[1].left - part.width / 2
        part.attack = "dive" if part is self.head else self._rng.choice(("slam", "sweep"))
        if part.attack == "sweep":
            start, part.target = (left, right) if aim > layout.VIEW_WIDTH / 2 else (right, left)
            part.direction = 1 if part.target > start else -1
            floor_y = layout.ARENA_FLOOR.top - part.height / 2
            part.begin(WARN, SWEEP_WARNING, (start, floor_y))
        else:
            part.target = min(max(aim, left), right)
            warning = DIVE_WARNING if part is self.head else SLAM_WARNING
            part.begin(WARN, warning, (part.target, self._home(part)[1]))
        session.events.append(("boss_warning", part.target, layout.ARENA_FLOOR.top))

    def _strike(self, part: BossPart) -> None:
        if part.attack == "sweep":
            steps = round(abs(part.target - part.x) / SWEEP_SPEED * 120)
            part.begin(STRIKE, steps, (part.target, part.y))
        elif part.attack == "slam":
            floor_y = layout.ARENA_FLOOR.top - part.height / 2
            part.begin(STRIKE, SLAM_STEPS, (part.x, floor_y))
        else:
            part.begin(STRIKE, DIVE_STEPS, (part.x, HEAD_LOW_Y))

    def _home(self, part: BossPart) -> tuple[float, float]:
        if part is self.head:
            return HEAD_HOME
        return next((x, y) for name, x, y in HAND_HOMES if name == part.name)

    def _take_hits(self, session) -> None:
        for part in self.parts:
            if not part.alive or part.connected:
                continue
            if not session.player.strike(part, part.rect):
                continue
            if part is self.head and not self.head_vulnerable:
                if self.alive_hands:  # without them it is only too high: no signal
                    part.blocked_steps = FLASH_STEPS
                    self._emit(session, "boss_protected", part)
                continue
            part.hp -= 1
            part.flash_steps = FLASH_STEPS
            self._emit(session, "boss_hit", part)
            if part.alive:
                continue
            part.begin(DESTROYED)
            if part is self.actor or part is self.head:
                self.actor = None
                self._wait = GAP_STEPS
            if part is self.head:
                self._emit(session, "boss_defeated", part)
            else:
                self._emit(session, "hand_destroyed", part)

    @staticmethod
    def _emit(session, name: str, part: BossPart) -> None:
        session.events.append((name, part.x, part.y))
