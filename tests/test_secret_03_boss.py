"""The Secret 3 boss: two hands, then the head (headless)."""
import unittest

from src.entities.secret_03_tower import HEIGHT, WIDTH, Commands
from src.entities.secret_03_tower import secret_03_layout as layout
from src.entities.secret_03_tower.secret_03_boss import HAND_HP, HEAD_HP
from src.systems.secret_03_tower.secret_03_session import MAX_HP, Session
from tests.test_secret_03_climb import bot as climb_bot

IDLE = Commands()
FLOOR = layout.ARENA_FLOOR.top
LEFT_WALL, RIGHT_WALL = layout.WALLS[0].right, layout.WALLS[1].left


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


def boss_bot(session, attack=True):
    """Commands of a simple fighter: dodge what is announced, swing at what rests."""
    player, boss = session.player, session.boss
    body = player.hitbox
    x = body.centerx
    goal, face, jump, swing = x, 0, False, False
    part = boss.actor
    if part and part.phase in ("warn", "strike"):
        if part.attack == "sweep":
            gap = (x - part.x) * part.direction
            jump = part.phase == "strike" and 0 < gap < 75
        else:
            clear = part.width / 2 + WIDTH / 2 + 8
            if abs(x - part.target) < clear:
                left, right = part.target - clear - 2, part.target + clear + 2
                options = [
                    g for g in (left, right)
                    if LEFT_WALL + WIDTH / 2 <= g <= RIGHT_WALL - WIDTH / 2
                ]
                goal = min(options, key=lambda g: abs(g - x))
    elif part and part.phase == "rest" and attack and (part.name != "head" or not boss.alive_hands):
        reach = part.width / 2 + 16
        options = [
            g for g in (part.x - reach, part.x + reach)
            if LEFT_WALL + WIDTH / 2 <= g <= RIGHT_WALL - WIDTH / 2
        ]
        goal = min(options, key=lambda g: abs(g - x))
        if abs(goal - x) <= 6:
            face = 1 if part.x > x else -1
            swing = not player.attack_was_held
    move = face or (goal - x > 2) - (x - goal > 2)
    return Commands(
        left=move < 0,
        right=move > 0,
        jump=jump and not player.jump_was_held,
        attack=swing,
    )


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
                    self.assertGreaterEqual(warned_steps, 90)
                    warned_steps, seen = 0, seen + 1
                if session.hp < hp:
                    self.assertTrue(actor.connected)  # set by the strike only
            self.assertGreater(seen, 5)

    def test_every_attack_can_be_avoided(self):
        for seed in range(8):
            for start in (LEFT_WALL, 300, RIGHT_WALL - WIDTH):
                with self.subTest(seed=seed, start=start):
                    session = arena(seed)
                    session.player.x = float(start)
                    seen = []
                    for _ in range(120 * 60):
                        seen += run(session, boss_bot(session, attack=False))
                    self.assertNotIn("player_hurt", seen)
                    self.assertGreater(seen.count("boss_strike"), 10)


class TestParts(unittest.TestCase):
    def test_a_resting_hand_takes_one_hit_per_swing(self):
        session = arena()
        hand = session.boss.hands[0]
        lower(hand)
        self.assertIn("boss_hit", swing_at(session, hand))
        run(session, Commands(attack=True), 10)
        self.assertEqual(hand.hp, HAND_HP - 1)
        self.assertGreater(hand.flash_steps, 0)

    def test_the_head_is_protected_while_any_hand_lives(self):
        session = arena()
        first, second = session.boss.hands
        head = session.boss.head
        first.hp = 1
        lower(first)
        self.assertIn("hand_destroyed", swing_at(session, first))
        first.x = -200.0
        lower(head)
        self.assertIn("boss_protected", swing_at(session, head))
        self.assertEqual(head.hp, HEAD_HP)
        self.assertGreater(head.blocked_steps, 0)

    def test_without_hands_a_hit_on_a_high_head_does_not_say_protected(self):
        session = arena()
        destroy_hands(session)
        head = session.boss.head
        head.x, head.y = 300.0, 230.0 - head.height / 2  # low enough to reach, not lowered
        head.begin("rest", 1000)
        head.connected = False
        session.player.x, session.player.y = head.x - WIDTH / 2, 240.0
        session.player.vy, session.player.on_ground = 0.0, False
        session.player.attack_steps, session.player.attack_was_held = 0, False
        seen = run(session, Commands(up=True, attack=True))
        self.assertTrue(session.player.sword_hitbox.colliderect(head.rect))
        self.assertNotIn("boss_protected", seen)
        self.assertEqual((head.hp, head.blocked_steps), (HEAD_HP, 0))

    def test_a_destroyed_hand_never_attacks_again_and_the_head_lowers_more_often(self):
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
        self.assertNotIn("left_hand", attackers(session))
        session = arena()
        destroy_hands(session)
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

    def test_an_attack_that_connects_retracts_out_of_the_swords_reach(self):
        for seed in range(6):
            session = arena(seed)
            while "player_hurt" not in run(session):
                pass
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
                self.assertEqual(seen.count("hand_destroyed"), 2)
                self.assertEqual(seen.count("boss_defeated"), 1)


if __name__ == "__main__":
    unittest.main()
