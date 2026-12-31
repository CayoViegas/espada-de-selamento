"""The Secret 3 boss: two hands, then the head (headless)."""
import unittest
from dataclasses import replace

import pygame

from src.entities.secret_03_tower import HEIGHT, WIDTH, Commands
from src.entities.secret_03_tower import secret_03_layout as layout
from src.entities.secret_03_tower.secret_03_boss import (
    DESTROYED,
    HAND_HP,
    HEAD_HP,
    HOMING,
    REVIVING,
    STRAIGHT,
    Shot,
)
from src.systems.secret_03_tower.secret_03_boss_fight import (
    DIVE_STEPS,
    DIVE_WARNING,
    FIRE_STEPS,
    HEAD_LOW_Y,
    HOMING_STEPS,
    LASER_AIM,
    LASER_LOCK,
    LASER_WIDTH,
    LOWERED_FROM,
    REVIVE_STEPS,
    REVIVE_WARNING,
    SHOT_LIFE,
    SHOT_WARNING,
    SLAM_STEPS,
    SLAM_WARNING,
    SWEEP_SPEED,
    SWEEP_WARNING,
)
from src.systems.secret_03_tower.secret_03_physics import step as physics_step
from src.systems.secret_03_tower.secret_03_session import MAX_HP, Session
from tests.test_secret_03_climb import bot as climb_bot

IDLE = Commands()
FLOOR = layout.ARENA_FLOOR.top
LEFT_WALL, RIGHT_WALL = layout.WALLS[0].right, layout.WALLS[1].left
LOOKAHEAD = 130  # steps the bot thinks ahead


def arena(seed=0):
    """A session standing at the arena checkpoint, camera already there."""
    session = Session(seed=seed)
    session.player.x, session.player.y = layout.ARENA_START[0], FLOOR - HEIGHT
    session.step(IDLE)
    while session.camera_y:
        session.step(IDLE)
    return session


def run(session, commands=IDLE, steps=1):
    names = []
    for _ in range(steps):
        session.step(commands)
        names += [name for name, _, _ in session.events]
    return names


def swing_at(session, part):
    """One fresh side swing with the player right beside `part`."""
    player = session.player
    player.x = part.rect.left - WIDTH - 4
    player.y = float(FLOOR - HEIGHT)
    player.facing, player.on_ground = 1, True
    player.attack_steps, player.attack_was_held = 0, False
    session.invulnerable_steps = 10**6
    return run(session, Commands(attack=True))


def lower(part):
    """Puts a part on the floor, resting."""
    part.x, part.y = 300.0, FLOOR - part.height / 2 - (14 if part.name == "head" else 0)
    part.begin("rest", 1000)
    part.connected = False


def destroy_hands(session):
    for hand in session.boss.hands:
        hand.hp = 1
        lower(hand)
        swing_at(session, hand)
        hand.x = -200.0  # out of the way of the next swing


def foreseen(boss, ahead):
    """Rects that will hurt `ahead` steps from now, judged only from what is drawn:
    the telegraphed attack and the shots already flying."""
    rects = []
    part = boss.actor
    if part and part.attack == "laser":
        # The aim is harmless; once it stops, the drawn line is where the ray goes.
        first = part.steps_left + 1 if part.phase == "lock" else 1
        last = part.steps_left + (FIRE_STEPS if part.phase == "lock" else 0)
        if part.phase in ("lock", "strike") and first <= ahead <= last:
            (x0, y0), (x1, y1) = boss.beam()
            count = int(max(abs(x1 - x0), abs(y1 - y0)) // 3) + 1
            for index in range(count + 1):
                rect = pygame.FRect(0, 0, LASER_WIDTH, LASER_WIDTH)
                rect.center = x0 + (x1 - x0) * index / count, y0 + (y1 - y0) * index / count
                rects.append(rect)
    elif part and part.phase == "strike" and ahead <= part.steps_left:
        rects.append(part.rect.move(part.velocity[0] * ahead, part.velocity[1] * ahead))
    elif part and part.phase == "warn" and ahead > part.steps_left:
        x = part.x + part.velocity[0] * part.steps_left
        y = part.y + part.velocity[1] * part.steps_left
        end_x, end_y = x, FLOOR - part.height / 2
        if part.attack == "sweep":
            end_x, y = part.target, end_y
            duration = round(abs(end_x - x) / SWEEP_SPEED * 120)
        elif part.attack == "slam":
            duration = SLAM_STEPS
        else:
            end_y, duration = HEAD_LOW_Y, DIVE_STEPS
        done = (ahead - part.steps_left) / duration
        if done <= 1:
            rect = part.rect
            rect.center = x + (end_x - x) * done, y + (end_y - y) * done
            rects.append(rect)
    for shot in boss.shots:
        rect = shot.rect.move(shot.vx * ahead, shot.vy * ahead)
        if rect.bottom - shot.vy < FLOOR:  # it still hurts on the step it lands
            rects.append(rect)
    return rects


def survives(session, futures, move, jump):
    """Steps this choice stays unharmed: the player physics against `futures`."""
    player = replace(session.player, struck=set())
    for ahead, rects in enumerate(futures, 1):
        physics_step(
            player,
            Commands(left=move < 0, right=move > 0, jump=jump and ahead == 1),
            session.solids,
        )
        body = player.hitbox.inflate(2, 2)
        if any(body.colliderect(rect) for rect in rects):
            return ahead
    return len(futures) + 1


def boss_bot(session, attack=True, parry=True, hands=True):
    """Commands of a fighter that reacts to what is on screen: get out of the way of
    what is announced or flying, cut shots down (`parry`), swing at what rests (the
    head only, without `hands`)."""
    player, boss = session.player, session.boss
    x = player.hitbox.centerx
    goal, face, swing = x, 0, False
    part = boss.actor
    threatened = part and part.phase in ("warn", "lock", "strike")
    resting = part and part.phase == "rest" and not part.connected
    if attack and resting and (hands or part.name == "head"):
        reach = part.width / 2 + 16
        options = [
            g for g in (part.x - reach, part.x + reach)
            if LEFT_WALL + WIDTH / 2 <= g <= RIGHT_WALL - WIDTH / 2
        ]
        goal = min(options, key=lambda g: abs(g - x))
        if abs(goal - x) <= 6:
            face = 1 if part.x > x else -1
            swing = not player.attack_was_held
    elif not threatened:
        goal = layout.VIEW_WIDTH / 2  # room to run both ways
    move = face or (goal - x > 2) - (x - goal > 2)

    jump = False
    if threatened or boss.shots:
        futures = [foreseen(boss, ahead) for ahead in range(1, LOOKAHEAD + 1)]
        jumps = (False, True) if player.on_ground and not player.jump_was_held else (False,)
        choices = sorted(
            ((m, j) for j in jumps for m in (-1, 0, 1)),
            key=lambda c: (c[1], abs(c[0] - move)),
        )
        best = -1
        for candidate in choices:
            safe_for = survives(session, futures, *candidate)
            if safe_for > best:
                best, chosen = safe_for, candidate
            if safe_for > LOOKAHEAD:
                break
        if chosen != (move, False):
            swing = False
        move, jump = chosen

    up = False
    if parry and not player.attack_was_held:
        body = player.hitbox
        for shot in boss.shots:
            dx, dy = shot.x - body.centerx, shot.y - body.centery
            if abs(dx) < 16 and -36 < dy < -8:
                swing, up = True, True
            elif abs(dx) < 34 and abs(dy) < 18:
                swing, move = True, 1 if dx > 0 else -1
    return Commands(
        left=move < 0, right=move > 0, up=up, jump=jump, attack=swing
    )


def paced(seed, half, period, up=False, jump_every=0, gap=0):
    """True if a player that only follows a clock beats the boss: `half` steps right,
    `gap` standing, `half` left, `gap` standing."""
    session = arena(seed)
    session.player.x = 300.0
    for tick in range(120 * 240):
        cycle = tick % (2 * (half + gap))
        session.step(
            Commands(
                left=half + gap <= cycle < 2 * half + gap,
                right=cycle < half,
                up=up,
                jump=bool(jump_every) and tick % jump_every == 0,
                attack=bool(period) and tick % period == 0,
            )
        )
        if session.victory:
            return True
        if any(name == "restart" for name, _, _ in session.events):
            break
    return False


def keep_down(session, count):
    """Holds the first `count` hands destroyed for good."""
    for hand in session.boss.hands[:count]:
        hand.hp = 0
        hand.begin(DESTROYED, 10**9)


def shoot_from(session, kind, x, y, vx, vy, homing_steps=0):
    """Puts a shot in the air, with the boss otherwise quiet."""
    session.boss._wait = session.boss._shot_timer = 10**9
    shot = Shot(kind, x, y, vx, vy, homing_steps, SHOT_LIFE)
    session.boss.shots.append(shot)
    return shot


def double_blow(session):
    """One step in which the sword lands the last blow and a shot takes the last health."""
    keep_down(session, 2)
    head, player = session.boss.head, session.player
    lower(head)
    head.hp = 1
    player.x = head.rect.left - WIDTH - 4
    player.facing, player.attack_steps, player.attack_was_held = 1, 0, False
    body = player.hitbox
    # From behind, out of the sword's way.
    shoot_from(session, STRAIGHT, body.left - 6, body.centery, 1.4, 0.0)
    session.hp, session.invulnerable_steps = 1, 0
    return run(session, Commands(attack=True))


class TestArena(unittest.TestCase):
    def test_the_boss_waits_for_the_camera(self):
        session = Session()
        run(session, steps=600)
        self.assertIsNone(session.boss.actor)
        boss = arena().boss
        self.assertEqual(len(boss.hands), 2)
        self.assertEqual([h.hp for h in boss.hands], [HAND_HP, HAND_HP])
        self.assertEqual(boss.head.hp, HEAD_HP)
        self.assertGreater(boss.head.width, 4 * WIDTH)

    def test_every_attack_is_announced_before_it_hurts(self):
        for seed in range(5):
            session = arena(seed)
            warned_steps, seen = 0, 0
            for _ in range(120 * 60):
                hp = session.hp
                session.step(IDLE)
                actor = session.boss.actor
                if actor and actor.phase == "warn":
                    warned_steps += 1
                if any(n == "boss_strike" for n, _, _ in session.events):
                    self.assertGreaterEqual(warned_steps, 72)
                    warned_steps, seen = 0, seen + 1
                if session.hp < hp and not any(n == "shot_hit" for n, _, _ in session.events):
                    self.assertTrue(actor.connected)  # set by the strike only
            self.assertGreater(seen, 5)

    def test_the_pace_is_about_a_third_faster_and_still_announced(self):
        for new, old in ((SLAM_WARNING, 108), (DIVE_WARNING, 132), (SWEEP_WARNING, 120)):
            self.assertTrue(0.65 * old <= new <= 0.75 * old, (new, old))
        self.assertGreaterEqual(min(SLAM_WARNING, SHOT_WARNING, REVIVE_WARNING), 72)

    def test_every_attack_and_shot_can_be_avoided(self):
        # A fighter that only dodges, for minutes, with two, one and no hands.
        runs = ((0, LEFT_WALL), (3, 300), (11, 300), (5, RIGHT_WALL - WIDTH))
        for down in (0, 1, 2):
            for seed, start in runs:
                with self.subTest(down=down, seed=seed, start=start):
                    session = arena(seed)
                    keep_down(session, down)
                    session.player.x = float(start)
                    seen = []
                    for _ in range(120 * 120):
                        session.boss.head.hp = HEAD_HP  # a stray parry must not end it
                        seen += run(session, boss_bot(session, attack=False))
                    self.assertNotIn("player_hurt", seen)
                    self.assertGreater(seen.count("boss_strike"), 20)
                    self.assertGreater(seen.count("boss_shot"), 15)


class TestShots(unittest.TestCase):
    def fire(self, down=0, seed=0, seconds=60):
        """(shots fired, events) with the player out of harm."""
        session = arena(seed)
        keep_down(session, down)
        fired, seen, announced = [], [], 0
        for _ in range(120 * seconds):
            session.invulnerable_steps = 10
            announced += bool(session.boss.charge)
            names = run(session)
            seen += names
            if "boss_shot" in names:
                self.assertGreaterEqual(announced, 72)
                announced = 0
                fired.append(session.boss.shots[-1])
            for shot in session.boss.shots:
                self.assertLessEqual(shot.life_steps, SHOT_LIFE)
        return fired, seen

    def test_the_head_shoots_all_fight_long_and_more_without_hands(self):
        counts = {}
        for down in (0, 2):
            fired, seen = self.fire(down)
            counts[down] = len(fired)
            self.assertEqual({shot.kind for shot in fired}, {STRAIGHT, HOMING})
            self.assertGreaterEqual(seen.count("boss_shot_warning"), len(fired))
        self.assertGreaterEqual(counts[0], 10)
        self.assertGreater(counts[2], 1.3 * counts[0])

    def test_nothing_leaves_a_lowered_head(self):
        session = arena()
        keep_down(session, 2)
        for _ in range(120 * 60):
            session.invulnerable_steps = 10
            if "boss_shot" in run(session):
                self.assertNotIn(session.boss.head.phase, ("strike", "rest", "return"))
                self.assertLess(session.boss.head.rect.bottom, LOWERED_FROM)

    def test_a_charge_held_by_the_dive_is_announced_again_once_the_head_is_up(self):
        for distance in (0, 30, 50, 72):
            with self.subTest(distance=distance):
                session = arena()
                keep_down(session, 2)
                boss, head = session.boss, session.boss.head
                lower(head)
                head.begin("rest", 2)
                boss.actor = head
                boss.charge, boss.charge_steps = STRAIGHT, 1
                session.player.x = head.x + distance - WIDTH / 2
                session.invulnerable_steps = 10**6
                up = 0  # steps since the head got home
                for _ in range(600):
                    seen = run(session)
                    up += head.phase not in ("rest", "return")
                    if "boss_shot" in seen:
                        break
                self.assertIn("boss_shot", seen)
                self.assertGreaterEqual(up, SHOT_WARNING)

    def test_a_shot_that_kills_on_the_step_of_the_last_blow_wins_nothing(self):
        session = arena()
        seen = double_blow(session)
        self.assertIn("restart", seen)
        self.assertNotIn("boss_defeated", seen)
        self.assertFalse(session.victory)
        self.assertEqual((session.hp, session.boss.head.hp), (MAX_HP, HEAD_HP))

    def test_a_sweep_never_shares_the_floor_with_a_shot(self):
        swept = 0
        for seed in range(4):
            session = arena(seed)
            for _ in range(120 * 60):
                session.invulnerable_steps = 10
                run(session)
                actor = session.boss.actor
                if actor and actor.attack == "sweep" and actor.phase == "strike":
                    swept += 1
                    self.assertEqual(session.boss.shots, [])
                    self.assertAlmostEqual(actor.y, FLOOR - actor.height / 2)
                    self.assertTrue(LEFT_WALL < actor.x < RIGHT_WALL, actor.x)
        self.assertGreater(swept, 0)

    def test_a_sweep_held_by_a_shot_waits_still_and_then_crosses_the_arena(self):
        for side, start_x in (("left", 580.0), ("right", 40.0)):
            with self.subTest(hand_from=side):
                session = arena()
                boss = session.boss
                session.player.x = start_x  # the sweep starts at the far wall
                session.invulnerable_steps = 10**6
                boss._shot_timer = 10**9
                boss._wait, boss._turn = 1, 0
                boss._rng.choice = lambda options: "sweep"
                run(session)
                hand = boss.actor
                self.assertEqual(hand.attack, "sweep")
                # A shot that stays in the air for three seconds.
                shot = Shot(STRAIGHT, 320.0, 60.0, 0.0, 0.0, 0, 360)
                boss.shots.append(shot)
                run(session, steps=SWEEP_WARNING)
                half = hand.width / 2
                wall = LEFT_WALL + half if side == "left" else RIGHT_WALL - half
                floor_y = FLOOR - hand.height / 2
                while shot in boss.shots:
                    self.assertEqual(hand.phase, "warn")
                    self.assertAlmostEqual(hand.x, wall)
                    self.assertAlmostEqual(hand.y, floor_y)
                    run(session)
                path = []
                for _ in range(600):
                    session.player.y, session.player.vy = 100.0, 0.0  # above the sweep
                    run(session)
                    if hand.phase == "rest":
                        break
                    if hand.phase == "strike":
                        path.append((hand.x, hand.y))
                self.assertEqual(hand.phase, "rest")
                for _, y in path:
                    self.assertAlmostEqual(y, floor_y)
                far = RIGHT_WALL - half if side == "left" else LEFT_WALL + half
                self.assertAlmostEqual(path[0][0], wall, delta=4)
                self.assertAlmostEqual(hand.x, far)

    def test_a_straight_shot_keeps_its_direction_and_leaves(self):
        session = arena()
        shot = shoot_from(session, STRAIGHT, 320.0, 140.0, 1.0, 0.5)
        session.player.x = 40.0
        for _ in range(SHOT_LIFE):
            run(session)
            if shot not in session.boss.shots:
                break
            self.assertEqual((shot.vx, shot.vy), (1.0, 0.5))
        self.assertEqual(session.boss.shots, [])
        self.assertEqual(session.hp, MAX_HP)

    def test_a_homing_shot_follows_for_a_while_and_then_flies_straight(self):
        session = arena()
        shot = shoot_from(session, HOMING, 320.0, 140.0, 0.0, 105 / 120, HOMING_STEPS)
        session.player.x = 40.0  # far to the left
        session.invulnerable_steps = 10**6
        run(session, steps=HOMING_STEPS // 2)
        self.assertLess(shot.vx, -0.5)
        for _ in range(HOMING_STEPS):
            run(session)
        velocity = (shot.vx, shot.vy)
        self.assertEqual(shot.homing_steps, 0)
        session.player.x = 580.0
        run(session, steps=20)
        self.assertEqual((shot.vx, shot.vy), velocity)
        run(session, steps=SHOT_LIFE)
        self.assertEqual(session.boss.shots, [])

    def test_a_shot_that_hits_takes_one_health(self):
        session = arena()
        body = session.player.hitbox
        shoot_from(session, STRAIGHT, body.centerx + 20, body.centery, -1.4, 0.0)
        session.invulnerable_steps = 0
        seen = run(session, steps=30)
        self.assertIn("shot_hit", seen)
        self.assertEqual((session.hp, session.boss.shots), (MAX_HP - 1, []))

    def test_the_sword_destroys_a_shot(self):
        session = arena()
        body = session.player.hitbox
        session.player.facing = 1
        shoot_from(session, HOMING, body.right + 20, body.centery, -0.9, 0.0, HOMING_STEPS)
        session.invulnerable_steps = 0
        seen = run(session, Commands(attack=True), 18)
        self.assertIn("shot_destroyed", seen)
        self.assertNotIn("shot_hit", seen)
        self.assertEqual((session.hp, session.boss.shots), (MAX_HP, []))

    def test_restart_removes_shots_and_charge(self):
        session = arena()
        shoot_from(session, STRAIGHT, 300.0, 100.0, 0.1, 0.0)
        session.boss.charge, session.boss.charge_steps = HOMING, 40
        session.restart()
        self.assertEqual((session.boss.shots, session.boss.charge), ([], ""))


class TestRevival(unittest.TestCase):
    def fell(self, session, hand):
        hand.hp = 1
        lower(hand)
        self.assertIn("hand_destroyed", swing_at(session, hand))
        session.boss._wait = session.boss._shot_timer = 10**9
        session.boss.actor = None

    def test_one_hand_comes_back_announced_and_weaker_while_the_other_lives(self):
        session = arena()
        hand, other = session.boss.hands
        head = session.boss.head
        head.hp = 4
        for full in (3, 2, 1, 1, 1):  # no limit, never below 1
            self.fell(session, hand)
            hand.x = 300.0
            seen = run(session, steps=REVIVE_STEPS - 1)
            self.assertNotIn("hand_reviving", seen)
            self.assertIn("hand_reviving", run(session))
            self.assertEqual((hand.phase, hand.alive, hand.x), (REVIVING, False, 150.0))
            self.assertNotIn("boss_hit", swing_at(session, hand))
            self.assertNotIn("hand_revived", run(session, steps=REVIVE_WARNING - 2))
            self.assertIn("hand_revived", run(session))
            self.assertEqual((hand.hp, hand.max_hp, hand.phase), (full, full, "idle"))
            self.assertEqual((other.hp, other.max_hp), (HAND_HP, HAND_HP))
            self.assertEqual(head.hp, 4)

    def test_each_hand_counts_its_own_revivals_and_restart_forgets_them(self):
        session = arena()
        for index, expected in ((0, (3, 6)), (1, (3, 3)), (0, (2, 3))):
            self.fell(session, session.boss.hands[index])
            session.boss.hands[index].x = 300.0
            run(session, steps=REVIVE_STEPS)
            self.assertEqual(session.boss.hands[index].max_hp, expected[index])
            run(session, steps=REVIVE_WARNING)
            self.assertEqual(tuple(h.hp for h in session.boss.hands), expected)
        session.restart()
        self.assertEqual([(h.hp, h.max_hp) for h in session.boss.hands], [(6, 6)] * 2)

    def test_a_revived_hand_attacks_again_and_does_not_guard_the_head(self):
        session = arena()
        for hand in session.boss.hands:
            self.fell(session, hand)
        run(session, steps=REVIVE_STEPS + REVIVE_WARNING)
        self.assertEqual(len(session.boss.alive_hands), 2)
        lower(session.boss.head)
        self.assertTrue(session.boss.head_vulnerable)
        self.assertIn("boss_hit", swing_at(session, session.boss.head))
        session.boss.head.begin("idle")
        session.boss._wait, session.boss._turn = 1, 0
        run(session)
        self.assertIn(session.boss.actor, session.boss.hands)

    def test_no_hand_comes_back_after_the_head_is_beaten(self):
        session = arena()
        for hand in session.boss.hands:
            self.fell(session, hand)
        session.boss.head.hp = 1
        lower(session.boss.head)
        self.assertIn("boss_defeated", swing_at(session, session.boss.head))
        self.assertEqual(run(session, steps=REVIVE_STEPS + REVIVE_WARNING), [])
        self.assertEqual(session.boss.alive_hands, [])


def start_laser(seed=0, hand=0, x=300.0):
    """A session whose only living hand has just started aiming at the player."""
    session = arena(seed)
    boss = session.boss
    other = boss.hands[1 - hand]
    other.hp = 0
    other.begin(DESTROYED, 10**9)
    session.player.x = float(x)
    boss._shot_timer = 10**9
    boss._wait, boss._turn = 1, 0
    run(session)
    session.invulnerable_steps = 0
    return session, boss.actor


def until(session, phase, commands=IDLE):
    seen = []
    for _ in range(1200):
        if session.boss.actor and session.boss.actor.phase == phase:
            return seen
        seen += run(session, commands)
    raise AssertionError(phase)


def hurt_by_laser(hand, x, move, delay=60, jump_before=None):
    """Whether a player who starts running `delay` steps after the aim stops is hit."""
    session, part = start_laser(hand=hand, x=x)
    if jump_before is not None:  # in the air when the aim stops
        run(session, steps=LASER_AIM - jump_before - 1)
        run(session, Commands(jump=True), jump_before)
    until(session, "lock", Commands(jump=jump_before is not None))
    seen = run(session, steps=delay)
    keys = Commands(left=move < 0, right=move > 0)
    seen += run(session, keys, LASER_LOCK - delay + FIRE_STEPS)
    assert session.boss.actor is part and part.phase not in ("lock", "strike")
    return "player_hurt" in seen


class TestLaser(unittest.TestCase):
    SPOTS = [float(x) for x in range(LEFT_WALL, int(RIGHT_WALL - WIDTH), 9)] + [
        float(RIGHT_WALL - WIDTH)
    ]

    def test_only_a_lone_hand_uses_it_in_turns_with_its_other_attacks(self):
        def attacks(down):
            session = arena(1)
            keep_down(session, down)
            made = []
            for _ in range(120 * 90):
                session.invulnerable_steps = 10
                actor = session.boss.actor
                run(session)
                if session.boss.actor and session.boss.actor is not actor:
                    made.append((session.boss.actor.name, session.boss.actor.attack))
            return made

        self.assertNotIn("laser", [attack for _, attack in attacks(0)])
        self.assertNotIn("laser", [attack for _, attack in attacks(2)])
        made = attacks(1)
        mine = [attack == "laser" for name, attack in made if name == "right_hand"]
        self.assertGreater(len(mine), 6)
        self.assertEqual(mine, [index % 2 == 0 for index in range(len(mine))])
        # Same turns as before: two for the hand, one for the head.
        self.assertEqual(
            [name == "head" for name, _ in made],
            [index % 3 == 2 for index in range(len(made))],
        )

    def test_the_aim_follows_and_then_stops_before_the_ray(self):
        session, part = start_laser(x=100.0)
        self.assertEqual((part.attack, part.phase), ("laser", "warn"))
        ends = []
        for x in (100.0, 500.0):
            session.player.x = x
            run(session, steps=20)
            ends.append(session.boss.beam()[1][0])
        self.assertGreater(ends[1] - ends[0], 300)
        self.assertNotIn("boss_strike", until(session, "lock"))
        self.assertGreaterEqual(LASER_LOCK, 60)  # half a second to react
        locked = session.boss.beam()
        session.player.x = 100.0
        for _ in range(LASER_LOCK - 1):
            run(session)
            self.assertEqual((part.phase, session.boss.beam()), ("lock", locked))
        self.assertIn("boss_strike", run(session))
        self.assertEqual((part.phase, session.boss.beam()), ("strike", locked))
        self.assertLessEqual(FIRE_STEPS, 36)
        run(session, steps=FIRE_STEPS)
        self.assertIsNone(session.boss.beam())
        self.assertEqual(session.hp, MAX_HP)

    def test_standing_in_the_ray_costs_one_health_from_anywhere(self):
        for hand in (0, 1):
            for x in self.SPOTS:
                with self.subTest(hand=hand, x=x):
                    session, part = start_laser(hand=hand, x=x)
                    until(session, "lock")
                    seen = run(session, steps=LASER_LOCK + FIRE_STEPS)
                    self.assertEqual(seen.count("player_hurt"), 1)
                    self.assertEqual(session.hp, MAX_HP - 1)
                    self.assertTrue(part.connected)
                    self.assertEqual(part.phase, "return")  # no opening

    def test_running_alone_always_escapes_it(self):
        for hand in (0, 1):
            for x in self.SPOTS:
                with self.subTest(hand=hand, x=x):
                    self.assertFalse(
                        hurt_by_laser(hand, x, -1) and hurt_by_laser(hand, x, 1)
                    )

    def test_running_escapes_it_even_when_the_aim_stops_in_mid_air(self):
        for hand in (0, 1):
            for x in self.SPOTS[::3] + self.SPOTS[-1:]:
                for before in (4, 16, 30, 50, 70):
                    with self.subTest(hand=hand, x=x, before=before):
                        self.assertFalse(
                            hurt_by_laser(hand, x, -1, jump_before=before)
                            and hurt_by_laser(hand, x, 1, jump_before=before)
                        )

    def test_the_sword_does_not_cut_the_ray(self):
        session, _ = start_laser()
        until(session, "strike")
        session.player.attack_steps, session.player.attack_was_held = 0, False
        session.invulnerable_steps = 0
        self.assertIn("player_hurt", run(session, Commands(up=True, attack=True), 2))

    def test_after_a_dodged_ray_the_hand_rests_within_reach(self):
        session, part = start_laser(x=300.0)
        until(session, "lock")
        session.invulnerable_steps = 10**6
        session.player.x = 40.0
        part.connected = False
        session.invulnerable_steps = 0
        until(session, "rest")
        self.assertFalse(part.connected)
        self.assertAlmostEqual(part.y, FLOOR - part.height / 2)
        self.assertIn("boss_hit", swing_at(session, part))

    def test_no_shot_is_in_the_air_once_the_aim_stops(self):
        locked = 0
        for seed in range(4):
            session = arena(seed)
            keep_down(session, 1)
            for _ in range(120 * 60):
                session.invulnerable_steps = 10
                run(session)
                part = session.boss.actor
                if part and part.attack == "laser" and part.phase in ("lock", "strike"):
                    locked += 1
                    self.assertEqual(session.boss.shots, [])
        self.assertGreater(locked, 0)

    def test_it_is_called_off_when_the_other_hand_comes_back(self):
        for phase in ("warn", "lock", "strike"):
            with self.subTest(phase=phase):
                session, part = start_laser()
                until(session, phase)
                other = session.boss.hands[1]
                other.begin(REVIVING, 1)
                session.invulnerable_steps = 0
                self.assertIn("hand_revived", run(session))
                self.assertEqual((part.phase, session.boss.beam()), ("return", None))
                self.assertIn("boss_warning", run(session, steps=600))  # it goes on

    def test_beating_the_hand_in_the_middle_of_it_ends_it(self):
        session, part = start_laser()
        until(session, "lock")
        part.hp, part.y = 1, FLOOR - part.height / 2
        self.assertIn("hand_destroyed", swing_at(session, part))
        self.assertIsNone(session.boss.actor)
        self.assertIsNone(session.boss.beam())
        session.invulnerable_steps = 0
        self.assertIn("boss_warning", run(session, steps=600))


class TestParts(unittest.TestCase):
    def test_a_resting_hand_takes_one_hit_per_swing(self):
        session = arena()
        hand = session.boss.hands[0]
        lower(hand)
        self.assertIn("boss_hit", swing_at(session, hand))
        run(session, Commands(attack=True), 10)
        self.assertEqual(hand.hp, HAND_HP - 1)
        self.assertGreater(hand.flash_steps, 0)

    def test_a_lowered_head_takes_damage_with_two_one_or_no_hands(self):
        for down in (0, 1, 2):
            with self.subTest(down=down):
                session = arena()
                keep_down(session, down)
                head = session.boss.head
                lower(head)
                self.assertTrue(session.boss.head_vulnerable)
                self.assertIn("boss_hit", swing_at(session, head))
                self.assertEqual(head.hp, HEAD_HP - 1)

    def test_beating_the_head_wins_with_the_hands_still_standing(self):
        def aim(session):  # a lone hand aiming its laser
            keep_down(session, 1)
            session.boss._wait, session.boss._turn = 1, 0
            run(session)

        def fire(session):
            aim(session)
            until(session, "strike")

        def slam(session):
            session.boss._wait, session.boss._turn = 1, 0
            session.boss._rng.choice = lambda options: "slam"
            run(session)

        def shooting(session):
            shot = shoot_from(session, HOMING, 100.0, 100.0, 0.5, 0.0, HOMING_STEPS)
            session.boss.charge, session.boss.charge_steps = STRAIGHT, 1
            self.assertIn(shot, session.boss.shots)

        def reviving(session):
            session.boss.hands[0].hp = 0
            session.boss.hands[0].begin(REVIVING, 30)

        def down(session):
            session.boss.hands[0].hp = 0
            session.boss.hands[0].begin(DESTROYED, 30)

        for setup in (aim, fire, slam, shooting, reviving, down):
            with self.subTest(setup=setup.__name__):
                session = arena()
                session.boss._shot_timer = 10**9
                setup(session)
                head = session.boss.head
                head.hp = 1
                lower(head)
                self.assertIn("boss_defeated", swing_at(session, head))
                boss = session.boss
                self.assertTrue(session.victory)
                self.assertEqual((boss.actor, boss.beam(), boss.shots, boss.charge), (None, None, [], ""))
                self.assertEqual(boss.alive_hands, [])
                self.assertEqual([h.phase for h in boss.hands], [DESTROYED] * 2)
                session.invulnerable_steps = 0
                hp = session.hp
                self.assertEqual(run(session, steps=REVIVE_STEPS + REVIVE_WARNING), [])
                self.assertEqual((session.hp, boss.alive_hands), (hp, []))

    def test_a_hit_on_a_head_that_is_not_lowered_does_nothing(self):
        session = arena()
        head = session.boss.head
        head.x, head.y = 300.0, 230.0 - head.height / 2  # low enough to reach, not lowered
        head.begin("rest", 1000)
        head.connected = False
        session.player.x, session.player.y = head.x - WIDTH / 2, 240.0
        session.player.vy, session.player.on_ground = 0.0, False
        session.player.attack_steps, session.player.attack_was_held = 0, False
        seen = run(session, Commands(up=True, attack=True))
        self.assertTrue(session.player.sword_hitbox.colliderect(head.rect))
        self.assertNotIn("boss_hit", seen)
        self.assertEqual(head.hp, HEAD_HP)

    def test_a_destroyed_hand_does_not_attack_and_the_head_lowers_more_often(self):
        def attackers(session):
            names = []
            for _ in range(120 * 60):
                session.invulnerable_steps = 10
                if "boss_strike" in run(session):
                    names.append(session.boss.actor.name)
            return names

        session = arena()
        before = attackers(session)
        self.assertEqual(set(before), {"left_hand", "right_hand", "head"})
        session.boss.hands[0].hp = 1
        lower(session.boss.hands[0])
        session.boss.actor = None
        swing_at(session, session.boss.hands[0])
        keep_down(session, 1)  # revival has its own tests
        self.assertNotIn("left_hand", attackers(session))
        session = arena()
        destroy_hands(session)
        keep_down(session, 2)
        session.boss.actor = None
        after = attackers(session)
        self.assertEqual(set(after), {"head"})
        self.assertGreater(len(after), 2 * before.count("head"))

    def test_the_head_only_takes_damage_when_lowered_and_killing_it_wins(self):
        session = arena()
        destroy_hands(session)
        head = session.boss.head
        self.assertFalse(session.boss.head_vulnerable)
        lower(head)
        self.assertTrue(session.boss.head_vulnerable)
        head.hp = 2
        self.assertNotIn("boss_defeated", swing_at(session, head))
        self.assertFalse(session.victory)
        self.assertIn("boss_defeated", swing_at(session, head))
        self.assertTrue(session.victory)
        session.invulnerable_steps = 0
        after = run(session, steps=1200)
        self.assertEqual(after, [])

    def test_no_health_left_restores_the_whole_boss(self):
        session = arena()
        destroy_hands(session)
        session.boss.head.hp = 1
        session.boss.actor = None
        session.invulnerable_steps = 0
        session.hp = 1
        for _ in range(120 * 20):
            seen = run(session)
            if "restart" in seen:
                break
        self.assertIn("restart", seen)
        self.assertNotIn("heart_collected", seen)
        self.assertEqual(session.hp, MAX_HP)
        self.assertTrue(session.in_arena)
        self.assertIsNone(session.boss.actor)
        self.assertEqual([h.hp for h in session.boss.hands], [HAND_HP, HAND_HP])
        self.assertEqual(session.boss.head.hp, HEAD_HP)
        self.assertEqual(run(session, steps=60), [])


class TestDodgingIsRequired(unittest.TestCase):
    def test_standing_still_and_attacking_never_wins(self):
        for start in (LEFT_WALL, 90, 180, 250, 313, 400, 470, 540, RIGHT_WALL - WIDTH):
            for up in (False, True):
                for seed in range(10):
                    session = arena(seed)
                    session.player.x = float(start)
                    period = 35 + seed % 3
                    for step in range(120 * 90):
                        session.step(Commands(up=up, attack=step % period == 0))
                        if session.victory or any(
                            n == "restart" for n, _, _ in session.events
                        ):
                            break
                    self.assertFalse(session.victory, (start, up, seed))

    def test_pacing_at_a_fixed_rhythm_never_wins(self):
        # AC-10: left and right on a clock, swinging (or not) and jumping (or not)
        # on a clock, without ever looking at the boss.
        for half in (60, 120, 180, 240, 420):
            for period in (35, 36, 45):
                for up in (False, True):
                    for seed in range(6):
                        with self.subTest(half=half, period=period, up=up, seed=seed):
                            self.assertFalse(paced(seed, half, period, up))

    def test_pacing_while_jumping_on_a_clock_never_wins(self):
        for half in (60, 120, 240):
            for jump_every in (50, 90, 140):
                for period in (0, 36, 45):
                    for seed in range(3):
                        with self.subTest(half=half, jump=jump_every, period=period, seed=seed):
                            self.assertFalse(paced(seed, half, period, False, jump_every))

    def test_the_clocks_that_beat_an_exposed_head_of_ten_health_never_win(self):
        # (seed, half, period, up, jump_every, gap): each won when the head, open
        # on every dive, had 10 health.
        clocks = [
            (0, 120, 35, True, 0, 0), (7, 150, 36, True, 0, 0), (3, 150, 37, True, 0, 0),
            (7, 150, 45, False, 0, 0), (2, 120, 36, True, 0, 0), (0, 60, 35, True, 0, 60),
            (2, 90, 35, True, 0, 60), (3, 90, 35, True, 0, 30), (3, 240, 35, False, 0, 60),
            (1, 120, 36, True, 70, 0), (2, 120, 36, False, 70, 0), (3, 180, 36, True, 140, 0),
        ]
        for clock in clocks:
            with self.subTest(clock=clock):
                self.assertFalse(paced(*clock))

    def test_standing_and_jumping_on_a_clock_never_wins(self):
        for start in (LEFT_WALL, 180, 313, 470, RIGHT_WALL - WIDTH):
            for jump_every in (50, 90, 200):
                for up in (False, True):
                    with self.subTest(start=start, jump=jump_every, up=up):
                        session = arena(start % 7)
                        session.player.x = float(start)
                        for tick in range(120 * 90):
                            session.step(
                                Commands(
                                    up=up,
                                    jump=tick % jump_every == 0,
                                    attack=tick % 36 == 0,
                                )
                            )
                            if session.victory or any(
                                n == "restart" for n, _, _ in session.events
                            ):
                                break
                        self.assertFalse(session.victory)

    def test_commands_alone_win_ignoring_the_hands(self):
        for seed in range(3):
            with self.subTest(seed=seed):
                session = arena(seed)
                seen = []
                for _ in range(120 * 180):
                    seen += run(session, boss_bot(session, hands=False))
                    if session.victory:
                        break
                self.assertTrue(session.victory, session.boss)
                self.assertNotIn("restart", seen)

    def test_an_attack_that_connects_retracts_out_of_the_swords_reach(self):
        for seed in range(6):
            session = arena(seed)
            while not (session.boss.actor and session.boss.actor.connected):
                session.boss._shot_timer = 10**9  # only the strikes here
                run(session)
            part = session.boss.actor
            self.assertEqual(part.phase, "return")
            hp = part.hp
            session.invulnerable_steps = 10**6
            while session.boss.actor is part:
                session.player.x = part.x - WIDTH / 2  # chase it with the sword
                session.player.attack_steps, session.player.attack_was_held = 0, False
                run(session, Commands(up=True, attack=True))
                self.assertEqual(part.hp, hp)


class TestCompletion(unittest.TestCase):
    def test_commands_alone_climb_the_tower_and_defeat_the_boss(self):
        revivals = 0
        for seed in range(5):
            with self.subTest(seed=seed):
                session = Session(seed=seed)
                climb_bot.target = None
                seen = []
                for _ in range(120 * 180):
                    seen += run(session, climb_bot(session))
                    if session.in_arena:
                        break
                for _ in range(120 * 180):
                    seen += run(session, boss_bot(session))
                    if session.victory:
                        break
                self.assertTrue(session.victory, session.boss)
                self.assertNotIn("restart", seen)
                self.assertGreaterEqual(seen.count("hand_destroyed"), 2)
                self.assertGreater(seen.count("boss_shot"), 0)
                self.assertEqual(seen.count("boss_defeated"), 1)
                revivals += seen.count("hand_revived")
        self.assertGreater(revivals, 0)  # the fight is won with hands coming back


if __name__ == "__main__":
    unittest.main()
