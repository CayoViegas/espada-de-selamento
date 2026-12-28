"""The Secret 3 climb: layout, camera, threats, health, checkpoints and hearts (headless)."""
import unittest

from src.entities.secret_03_tower import HEIGHT, WIDTH, Commands
from src.entities.secret_03_tower import secret_03_layout as layout
from src.entities.secret_03_tower.secret_03_enemies import Debris, Flyer, Heart, Sentinel
from src.systems.secret_03_tower.secret_03_session import (
    DEBRIS_WARNING_STEPS,
    INVULNERABLE_STEPS,
    MAX_HP,
    Session,
)

IDLE = Commands()
ATTACK = Commands(attack=True)


def run(session, commands=IDLE, steps=1):
    """Steps the session and returns the names of every event seen."""
    names = []
    for _ in range(steps):
        session.step(commands)
        names += [name for name, _, _ in session.events]
    return names


def calm(**kwargs):
    """A session without enemies, past the initial invulnerability."""
    session = Session(**kwargs)
    session.sentinels.clear()
    session.flyers.clear()
    session.invulnerable_steps = 0
    return session


def stand_on(session, rect):
    session.player.x = rect.centerx - WIDTH / 2
    session.player.y = float(rect.top - HEIGHT)
    run(session)


def in_front(session):
    body = session.player.hitbox
    return Sentinel(body.right + 14, body.centery)


def bot(session):
    """Commands of a simple player: next platform up, swing at whatever is close."""
    player = session.player
    body = player.hitbox
    above = [
        r
        for r in (*layout.PLATFORMS, layout.ARENA_FLOOR)
        if r.top < body.bottom - 1 and r.top >= body.bottom - 48
    ]
    if player.on_ground:
        bot.target = max(above, key=lambda r: r.top, default=None)
    target = bot.target
    goal = body.centerx
    if target:
        goal = min(max(body.centerx, target.left + 16), target.right - 16)
    move = (goal - body.centerx > 2) - (body.centerx - goal > 2)
    jump = bool(
        target
        and player.on_ground
        and abs(goal - body.centerx) <= 54
        and not player.jump_was_held
    )
    attack = up = False
    face = 0
    for enemy in session.enemies:
        dx, dy = enemy.x - body.centerx, enemy.y - body.centery
        if abs(dx) < 40 and -50 < dy < 20 and not player.attack_was_held:
            attack = True
            up = abs(dx) < 16 and dy < -12
            face = 0 if up else (1 if dx > 0 else -1)
    move = face or move  # tap toward the enemy on the step of the swing
    return Commands(
        left=move < 0, right=move > 0, up=up, jump=jump, attack=attack
    )


class TestLayout(unittest.TestCase):
    def test_the_climb_is_about_six_screens_and_ends_in_the_top_one(self):
        self.assertEqual(layout.WORLD_HEIGHT, 6 * layout.VIEW_HEIGHT)
        self.assertGreater(layout.FLOOR.top - layout.ARENA_FLOOR.top, 5 * layout.VIEW_HEIGHT - 40)
        self.assertLess(layout.ARENA_FLOOR.top, layout.VIEW_HEIGHT)

    def test_every_next_platform_is_close_and_already_on_screen(self):
        route = (layout.FLOOR, *layout.PLATFORMS, layout.ARENA_FLOOR)
        for below, above in zip(route, route[1:]):
            self.assertTrue(0 < below.top - above.top <= 44, above)
            self.assertLessEqual(max(above.left - below.right, below.left - above.right), 40, above)
            session = calm()
            session.camera_y = float(layout.WORLD_HEIGHT)
            stand_on(session, below)
            self.assertGreater(above.top - HEIGHT, session.camera_y, above)
        for rect in layout.PLATFORMS:
            self.assertGreaterEqual(rect.left, layout.WALLS[0].right)
            self.assertLessEqual(rect.right, layout.WALLS[1].left)


class TestCameraAndFalls(unittest.TestCase):
    def test_camera_follows_up_and_never_goes_down(self):
        session = calm()
        start = session.camera_y
        stand_on(session, layout.PLATFORMS[8])
        high = session.camera_y
        self.assertLess(high, start)
        stand_on(session, layout.PLATFORMS[6])
        self.assertEqual(session.camera_y, high)

    def test_falling_below_the_screen_costs_one_and_returns_to_a_platform_on_screen(self):
        session = calm()
        stand_on(session, layout.PLATFORMS[13])
        session.player.y = session.camera_y + layout.VIEW_HEIGHT + 1
        self.assertIn("player_fell", run(session))
        self.assertEqual(session.hp, MAX_HP - 1)
        self.assertEqual(session.player.hitbox.bottom, layout.PLATFORMS[13].top)
        self.assertGreater(session.invulnerable_steps, 0)

    def test_respawn_platform_is_visible_when_the_last_one_is_not(self):
        session = calm()
        stand_on(session, layout.PLATFORMS[1])
        session.camera_y = 1200.0
        session.player.y = 1600.0
        run(session)
        self.assertTrue(
            session.camera_y < session.player.hitbox.bottom < session.camera_y + layout.VIEW_HEIGHT
        )


class TestHealthAndCheckpoints(unittest.TestCase):
    def test_a_hit_is_followed_by_a_short_invulnerability(self):
        session = calm()
        body = session.player.hitbox
        session.sentinels.append(Sentinel(body.centerx, body.centery))
        run(session, steps=INVULNERABLE_STEPS)
        self.assertEqual(session.hp, MAX_HP - 1)
        run(session)
        self.assertEqual(session.hp, MAX_HP - 2)

    def test_no_health_left_restarts_the_climb_with_every_enemy(self):
        session = Session()
        total = len(session.enemies)
        session.sentinels.clear()
        stand_on(session, layout.PLATFORMS[13])
        session.hp = 1
        session.invulnerable_steps = 0
        session.hurt()
        self.assertIn("restart", run(session))
        self.assertEqual(session.hp, MAX_HP)
        self.assertEqual(session.player.hitbox.bottom, layout.FLOOR.top)
        self.assertEqual(session.camera_y, layout.WORLD_HEIGHT - layout.VIEW_HEIGHT)
        self.assertEqual(len(session.enemies), total)

    def test_the_arena_is_the_second_checkpoint_and_stops_the_camera(self):
        session = calm()
        self.assertFalse(session.in_arena)
        stand_on(session, layout.ARENA_FLOOR)
        self.assertTrue(session.in_arena)
        run(session, steps=900)
        self.assertEqual(session.camera_y, 0)
        run(session, Commands(down=True, jump=True), 60)  # the arena floor holds now
        self.assertLessEqual(session.player.hitbox.bottom, layout.ARENA_FLOOR.top)
        session.hp = 1
        session.invulnerable_steps = 0
        session.hurt()
        self.assertIn("restart", run(session))
        self.assertTrue(session.in_arena)
        self.assertEqual(session.camera_y, 0)
        self.assertEqual(session.player.hitbox.bottom, layout.ARENA_FLOOR.top)


    def test_a_heart_does_not_revive_a_dead_player(self):
        session = calm()
        body = session.player.hitbox
        session.sentinels.append(Sentinel(body.centerx, body.centery))
        session.hearts.append(Heart(body.centerx, body.centery))
        session.hp = 1
        seen = run(session)
        self.assertIn("restart", seen)
        self.assertNotIn("heart_collected", seen)


class TestThreats(unittest.TestCase):
    def test_the_climb_has_standing_and_flying_enemies(self):
        session = Session()
        self.assertGreaterEqual(len(session.sentinels), 5)
        self.assertGreaterEqual(len(session.flyers), 3)

    def test_the_sword_defeats_a_standing_and_a_flying_enemy(self):
        for kind in ("sentinels", "flyers"):
            session = calm()
            if kind == "sentinels":
                session.sentinels.append(in_front(session))
            else:
                at = in_front(session)
                flyer = Flyer(at.x, at.y, 0, 0.0)
                session.flyers.append(flyer)
            self.assertIn("enemy_killed", run(session, ATTACK))
            self.assertEqual(session.enemies, [])
            self.assertEqual(session.hp, MAX_HP)

    def test_an_enemy_on_top_of_the_player_can_still_be_killed(self):
        for facing in (1, -1):
            session = calm()
            session.player.facing = facing
            body = session.player.hitbox
            session.sentinels.append(Sentinel(body.centerx, body.centery))
            run(session, ATTACK)
            self.assertEqual(session.enemies, [])

    def test_flyers_move(self):
        session = Session()
        x = session.flyers[0].x
        run(session, steps=60)
        self.assertNotEqual(session.flyers[0].x, x)

    def test_debris_is_announced_before_it_falls_and_can_be_avoided(self):
        session = calm()
        stand_on(session, layout.PLATFORMS[18])
        seen = []
        while "debris_warning" not in seen:
            seen += run(session)
        rock = session.debris[0]
        self.assertGreaterEqual(rock.warning_steps, DEBRIS_WARNING_STEPS - 1)
        steps = 0
        while "debris_fall" not in run(session):
            steps += 1
        self.assertGreaterEqual(steps, DEBRIS_WARNING_STEPS - 2)
        rock.x = session.player.x + 40  # the player is out of its column
        run(session, steps=200)
        self.assertEqual(session.hp, MAX_HP)

    def test_debris_hurts_and_the_sword_does_not_stop_it(self):
        session = calm()
        body = session.player.hitbox
        session.debris.append(Debris(body.right + 10, 0, body.centery))
        run(session, ATTACK)
        self.assertEqual(len(session.debris), 1)
        session.debris[0].x = body.centerx
        run(session)
        self.assertEqual(session.hp, MAX_HP - 1)
        self.assertEqual(session.hearts, [])


class TestHearts(unittest.TestCase):
    def test_hearts_drop_about_one_time_in_twenty_and_follow_the_seed(self):
        def drops(seed):
            session = calm(seed=seed)
            found = []
            for _ in range(2000):
                session.sentinels.append(in_front(session))
                session.player.attack_steps = 0
                session.player.attack_was_held = False
                found.append("heart_dropped" in run(session, ATTACK))
                session.hearts.clear()
            return found

        first = drops(7)
        self.assertTrue(60 <= sum(first) <= 140, sum(first))
        self.assertEqual(first, drops(7))

    def test_a_dropped_heart_restores_one_health_up_to_the_maximum(self):
        session = calm(heart_chance=1.0)
        session.sentinels.append(in_front(session))
        run(session, ATTACK)
        heart = session.hearts[0]
        session.hp = 3
        session.player.x = heart.x - WIDTH / 2
        self.assertIn("heart_collected", run(session))
        self.assertEqual((session.hp, session.hearts), (4, []))
        session.hp = MAX_HP
        body = session.player.hitbox
        session.hearts.append(Heart(body.centerx, body.centery))
        run(session)
        self.assertEqual(session.hp, MAX_HP)


class TestCompletion(unittest.TestCase):
    def test_commands_alone_climb_the_tower(self):
        for seed in range(5):
            with self.subTest(seed=seed):
                session = Session(seed=seed)
                bot.target = None
                seen = []
                for _ in range(120 * 180):
                    seen += run(session, bot(session))
                    if session.in_arena:
                        break
                self.assertTrue(session.in_arena, session.player)
                self.assertNotIn("restart", seen)


if __name__ == "__main__":
    unittest.main()
