"""Rules of the boss fight in the arena of the Secret 3 tower.

Only one body part attacks at a time: a hand slams the player's column or sweeps
the floor from the far wall (jump it); the head dives on the player's column and
stays lowered for a while. Only the strike phase hurts. Openings are earned by
dodging: a strike that touches the player retracts at once, and the sword cannot
reach that part until its next attack.
A hand left alone (the other one beaten) uses a laser every other time, instead of
slamming or sweeping. It rises and aims from LASER_Y for LASER_AIM steps, the ray
following the player (harmless); then the aim stands still for LASER_LOCK steps,
and the ray fires for FIRE_STEPS along that same line, down to the floor or a
wall. The sword does not cut it. A ray that misses leaves the hand resting on the
floor, open; one that touches sends it home. It is called off if the other hand
comes back before the ray ends.
The head takes damage whenever it is lowered, with or without hands alive. Beating
it ends the fight at once: the whole colossus, standing hands included, is destroyed.

The head also shoots, besides attacking, more often with no hand alive. A shot is
charged for SHOT_WARNING steps, then leaves the head toward the player: STRAIGHT
keeps that direction, HOMING turns after the player for HOMING_STEPS and then flies
straight. A shot hurts on contact and is gone; the sword destroys it; floor, walls
and SHOT_LIFE remove it. The shot clock stands still while the head strikes, rests
on the floor or climbs back (nothing leaves a lowered head) and while a sweep or a
laser is announced or striking; a charge caught by that starts its warning over
afterwards. A sweep also holds its warning, and a laser its aim, until no shot is
in the air: the way out they ask for never has to share the room with a shot.

A destroyed hand comes back by itself: REVIVE_STEPS later it starts REVIVE_WARNING
steps of "reviving" at home (harmless, cannot be hit), then it is alive with half the full health it had before, rounded up (6, 3, 2, 1,
1...), each hand on its own. This repeats for as long as the head lives.

State to draw:
- `shots`: list of Shot (`kind`, `rect`, `vx`, `vy`, `homing_steps` > 0 while it
  still follows the player).
- `charge`: "" or the kind about to be fired; `charge_steps` left of SHOT_WARNING.
  The shot will leave from `shot_origin`. A charge can be on hold, with
  `charge_steps` back at SHOT_WARNING.
- a hand with `alive` False has `phase` "destroyed" or "reviving"; while reviving,
  `steps_left` counts down from REVIVE_WARNING and `x`/`y` are its home.
  `max_hp` is its full health (already the new one while reviving).
- `beam()`: (start, end) of the laser while it is aimed or fired, else None; the
  actor's phase tells which: "warn" following, "lock" still, "strike" hurting.

The session calls `update` once per step while in the arena, and builds a new fight
on restart. Events added to `session.events`, as (name, x, y): boss_warning,
boss_strike, boss_hit, hand_destroyed, hand_reviving, hand_revived,
boss_shot_warning, boss_shot, shot_hit, shot_destroyed, boss_defeated.
"""
import math
import random

from src.entities.secret_03_tower import secret_03_layout as layout
from src.entities.secret_03_tower.secret_03_boss import (
    DESTROYED,
    DROP,
    HAND_HOMES,
    HEAD_HOME,
    HOMING,
    IDLE,
    LOCK,
    REST,
    RETURN,
    REVIVING,
    STRAIGHT,
    STRIKE,
    WARN,
    BossPart,
    Shot,
    new_hands,
    new_head,
)

# Times in steps (120 per second), positions in logical px.
INTRO_STEPS = 90
GAP_STEPS = 48  # pause between attacks
SLAM_WARNING = 76
DIVE_WARNING = 92
SWEEP_WARNING = 84
SLAM_STEPS = 22
DIVE_STEPS = 34
SWEEP_SPEED = 340.0  # px/s
HAND_REST = 120
HEAD_REST_WITH_HANDS = 84
HEAD_REST_ALONE = 150  # with no hand alive
RETURN_STEPS = 52
HEAD_LOW_Y = 266.0  # center of the diving head: bottom 14 px above the floor
LOWERED_FROM = 250.0  # the head is "lowered" once its bottom passes this line
FLASH_STEPS = 18

REVIVE_STEPS = 1440  # a destroyed hand stays down this long
REVIVE_WARNING = 120

LASER_AIM = 120
LASER_LOCK = 100  # even the widest line can be left after 0.5 s of reaction
FIRE_STEPS = 24
DROP_STEPS = 30
LASER_Y = 84.0  # center of the aiming hand: high, so the ray comes down steeply
LASER_WIDTH = 8

SHOT_WARNING = 78
FIRST_SHOT = 180  # steps before the first charge
SHOT_GAP_WITH_HANDS = 240  # from a shot to the next charge, while a hand lives
SHOT_GAP_ALONE = 40  # with no hand alive
STRAIGHT_SPEED = 170.0  # px/s
HOMING_SPEED = 105.0  # slower than the player runs
HOMING_STEPS = 180
HOMING_TURN = 1.6 / 120  # radians per step
SHOT_LIFE = 600


class BossFight:
    def __init__(self, rng: random.Random) -> None:
        self._rng = rng
        self.head = new_head()
        self.hands = new_hands()
        self.actor: BossPart | None = None  # the part that is attacking
        self._wait = INTRO_STEPS
        self._turn = 0
        self.shots: list[Shot] = []
        self.charge = ""  # kind of the shot being announced
        self.charge_steps = 0
        self._shot_timer = FIRST_SHOT
        self._aim = (0.0, 0.0)  # where the laser points

    @property
    def parts(self) -> list[BossPart]:
        return [self.head, *self.hands]

    @property
    def alive_hands(self) -> list[BossPart]:
        return [hand for hand in self.hands if hand.alive]

    @property
    def head_vulnerable(self) -> bool:
        return self.head.alive and self.head.rect.bottom >= LOWERED_FROM

    @property
    def defeated(self) -> bool:
        return not self.head.alive

    @property
    def shot_origin(self) -> tuple[float, float]:
        return self.head.x, self.head.rect.bottom - 14

    def beam(self) -> tuple[tuple[float, float], tuple[float, float]] | None:
        """The line of the laser, from the hand through the aim to floor or wall."""
        part = self.actor
        if not part or part.attack != "laser" or part.phase not in (WARN, LOCK, STRIKE):
            return None
        dx, dy = self._aim[0] - part.x, self._aim[1] - part.y
        reach = (layout.ARENA_FLOOR.top - part.y) / dy  # the player is always below
        if dx:
            wall = layout.WALLS[1].left if dx > 0 else layout.WALLS[0].right
            reach = min(reach, (wall - part.x) / dx)
        return (part.x, part.y), (part.x + dx * reach, part.y + dy * reach)

    def update(self, session) -> None:
        """One step: parts and shots move, then sword and body contact count."""
        if self.defeated or session.camera_y:  # the camera is still arriving
            return
        for part in self.parts:
            part.flash_steps = max(part.flash_steps - 1, 0)
        self._revive(session)
        self._act(session)
        self._move_shots(session)
        self._shoot(session)
        if session.hp:  # a blow dealt on the step the player dies does not count
            self._take_hits(session)

    def _revive(self, session) -> None:
        for hand in self.hands:
            if hand.alive or not hand.advance():
                continue
            if hand.phase == DESTROYED:
                hand.max_hp = (hand.max_hp + 1) // 2
                hand.x, hand.y = self._home(hand)
                hand.begin(REVIVING, REVIVE_WARNING)
                self._emit(session, "hand_reviving", hand)
            else:
                hand.hp = hand.max_hp
                hand.connected = False
                hand.begin(IDLE)
                self._emit(session, "hand_revived", hand)
                other = self.actor
                if self.beam():  # the hand is not alone anymore
                    other.begin(RETURN, RETURN_STEPS, self._home(other))

    def _act(self, session) -> None:
        part = self.actor
        if part is None:
            self._wait -= 1
            if self._wait <= 0:
                self._start_attack(session)
            return
        if part.attack == "laser" and part.phase == WARN:
            self._aim = session.player.hitbox.center
        done = part.advance()
        if part.phase == STRIKE and part.attack == "laser":
            self._burn(session, part)
        elif part.phase == STRIKE and session.player.hitbox.colliderect(part.rect):
            session.hurt()  # while invulnerable it still counts as a connect
            part.connected = True
            part.begin(RETURN, RETURN_STEPS, self._home(part))
            return
        if not done:
            return
        if part.phase == WARN and part.attack in ("sweep", "laser") and self.shots:
            part.begin(WARN, 1)  # holds still until the air is clear
            return
        if part.phase == WARN and part.attack == "laser":
            part.begin(LOCK, LASER_LOCK)
        elif part.phase in (WARN, LOCK):
            self._strike(part)
            self._emit(session, "boss_strike", part)
        elif part.phase == STRIKE and part.attack == "laser":
            if part.connected:  # no opening for who was hit
                part.begin(RETURN, RETURN_STEPS, self._home(part))
            else:
                floor_y = layout.ARENA_FLOOR.top - part.height / 2
                part.begin(DROP, DROP_STEPS, (part.x, floor_y))
        elif part.phase == DROP:
            part.begin(REST, HAND_REST)
        elif part.phase == STRIKE:
            if part.name != "head":
                part.begin(REST, HAND_REST)
            else:
                part.begin(REST, HEAD_REST_WITH_HANDS if self.alive_hands else HEAD_REST_ALONE)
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
        if part is self.head:
            part.attack = "dive"
        elif len(hands) == 1 and part.attack != "laser":
            part.attack = "laser"
        else:
            part.attack = self._rng.choice(("slam", "sweep"))
        if part.attack == "laser":
            self._aim = session.player.hitbox.center
            part.target = aim
            part.begin(WARN, LASER_AIM, (self._home(part)[0], LASER_Y))
        elif part.attack == "sweep":
            start, part.target = (left, right) if aim > layout.VIEW_WIDTH / 2 else (right, left)
            part.direction = 1 if part.target > start else -1
            floor_y = layout.ARENA_FLOOR.top - part.height / 2
            part.begin(WARN, SWEEP_WARNING, (start, floor_y))
        else:
            part.target = min(max(aim, left), right)
            warning = DIVE_WARNING if part is self.head else SLAM_WARNING
            part.begin(WARN, warning, (part.target, self._home(part)[1]))
        session.events.append(("boss_warning", part.target, layout.ARENA_FLOOR.top))

    def _burn(self, session, part: BossPart) -> None:
        body = session.player.hitbox.inflate(LASER_WIDTH, LASER_WIDTH)
        if body.clipline(*self.beam()):
            session.hurt()  # while invulnerable it still counts as a connect
            part.connected = True

    def _strike(self, part: BossPart) -> None:
        if part.attack == "laser":
            part.begin(STRIKE, FIRE_STEPS)
        elif part.attack == "sweep":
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

    def _shoot(self, session) -> None:
        busy = (  # these ask the player for room to get out of the way
            self.actor
            and self.actor.attack in ("sweep", "laser")
            and self.actor.phase in (WARN, LOCK, STRIKE)
        )
        if busy or self.head.phase in (STRIKE, REST, RETURN):
            if self.charge:  # held: the whole warning plays again once it is free
                self.charge_steps = SHOT_WARNING
            return
        if not self.alive_hands:
            self._shot_timer = min(self._shot_timer, SHOT_GAP_ALONE)
        if not self.charge:
            self._shot_timer -= 1
            if self._shot_timer <= 0:
                self.charge = self._rng.choice((STRAIGHT, HOMING))
                self.charge_steps = SHOT_WARNING
                self._emit_at_origin(session, "boss_shot_warning")
            return
        self.charge_steps -= 1
        if self.charge_steps:
            return
        x, y = self.shot_origin
        body = session.player.hitbox
        heading = math.atan2(body.centery - y, body.centerx - x)
        homing = self.charge == HOMING
        speed = (HOMING_SPEED if homing else STRAIGHT_SPEED) / 120
        self.shots.append(
            Shot(
                self.charge, x, y,
                math.cos(heading) * speed, math.sin(heading) * speed,
                HOMING_STEPS if homing else 0, SHOT_LIFE,
            )
        )
        self._emit_at_origin(session, "boss_shot")
        self.charge = ""
        self._shot_timer = SHOT_GAP_WITH_HANDS if self.alive_hands else SHOT_GAP_ALONE

    def _emit_at_origin(self, session, name: str) -> None:
        session.events.append((name, *self.shot_origin))

    def _move_shots(self, session) -> None:
        body = session.player.hitbox
        left, right = layout.WALLS[0].right, layout.WALLS[1].left
        for shot in list(self.shots):
            if shot.homing_steps:
                shot.homing_steps -= 1
                heading = math.atan2(shot.vy, shot.vx)
                wanted = math.atan2(body.centery - shot.y, body.centerx - shot.x)
                turn = (wanted - heading + math.pi) % math.tau - math.pi
                heading += min(max(turn, -HOMING_TURN), HOMING_TURN)
                speed = math.hypot(shot.vx, shot.vy)
                shot.vx, shot.vy = math.cos(heading) * speed, math.sin(heading) * speed
            shot.x += shot.vx
            shot.y += shot.vy
            shot.life_steps -= 1
            rect = shot.rect
            if session.player.strike(shot, rect):
                session.events.append(("shot_destroyed", shot.x, shot.y))
            elif body.colliderect(rect):
                session.events.append(("shot_hit", shot.x, shot.y))
                session.hurt()
            elif not (
                shot.life_steps <= 0
                or rect.bottom >= layout.ARENA_FLOOR.top
                or rect.left <= left
                or rect.right >= right
                or rect.top <= 0
            ):
                continue
            self.shots.remove(shot)

    def _take_hits(self, session) -> None:
        for part in self.parts:
            if not part.alive or part.connected:
                continue
            if not session.player.strike(part, part.rect):
                continue
            if part is self.head and not self.head_vulnerable:  # too high
                continue
            part.hp -= 1
            part.flash_steps = FLASH_STEPS
            self._emit(session, "boss_hit", part)
            if part.alive:
                continue
            part.begin(DESTROYED, 0 if part is self.head else REVIVE_STEPS)
            if part is self.actor or part is self.head:
                self.actor = None
                self._wait = GAP_STEPS
            if part is self.head:
                for hand in self.hands:  # they fall with it
                    hand.hp = 0
                    hand.begin(DESTROYED)
                self.shots.clear()
                self.charge = ""
                self._emit(session, "boss_defeated", part)
            else:
                self._emit(session, "hand_destroyed", part)

    @staticmethod
    def _emit(session, name: str, part: BossPart) -> None:
        session.events.append((name, part.x, part.y))
