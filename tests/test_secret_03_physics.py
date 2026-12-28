"""Player movement, one-way platforms and sword of the Secret 3 tower stage (headless)."""
import unittest

import pygame

from src.entities.secret_03_tower import HEIGHT, WIDTH, Commands, Player
from src.systems.secret_03_tower import step

FLOOR = pygame.Rect(0, 300, 640, 40)
PLATFORM = pygame.Rect(80, 260, 120, 8)

IDLE = Commands()
RIGHT = Commands(right=True)
LEFT = Commands(left=True)
JUMP = Commands(jump=True)
ATTACK = Commands(attack=True)


def run(player, commands, steps=1, solids=(FLOOR,), platforms=()):
    for _ in range(steps):
        step(player, commands, solids, platforms)


def standing(x=100.0, top=FLOOR.top):
    player = Player(x, float(top - HEIGHT))
    run(player, IDLE, solids=(pygame.Rect(0, top, 640, 8),))
    return player


class TestMovement(unittest.TestCase):
    def test_falls_and_rests_on_the_floor(self):
        player = Player(100.0, 200.0)
        run(player, IDLE, 120)
        self.assertEqual(player.hitbox.bottom, FLOOR.top)
        self.assertTrue(player.on_ground)

    def test_walks_both_ways_and_faces_the_movement(self):
        player = standing()
        run(player, RIGHT, 60)
        self.assertGreater(player.x, 150)
        self.assertEqual(player.facing, 1)
        x = player.x
        run(player, LEFT, 30)
        self.assertLess(player.x, x)
        self.assertEqual(player.facing, -1)
        x = player.x
        run(player, IDLE, 30)
        self.assertEqual(player.x, x)

    def test_solid_walls_block(self):
        wall = pygame.Rect(150, 0, 20, 300)
        player = standing()
        run(player, RIGHT, 120, solids=(FLOOR, wall))
        self.assertEqual(player.hitbox.right, wall.left)
        player = standing(200.0)
        run(player, LEFT, 120, solids=(FLOOR, wall))
        self.assertEqual(player.hitbox.left, wall.right)

    def test_jump_rises_and_lands_and_holding_does_not_repeat(self):
        player = standing()
        start = player.y
        heights = []
        for _ in range(240):
            run(player, JUMP)
            heights.append(start - player.y)
        self.assertTrue(48 <= max(heights) <= 64, max(heights))
        self.assertEqual(heights[-1], 0)
        self.assertEqual(heights[120:], [0] * 120)

    def test_jump_pressed_just_before_landing_is_kept(self):
        player = Player(100.0, float(FLOOR.top - HEIGHT - 6))
        player.vy = 200.0
        run(player, JUMP, 12)
        self.assertLess(player.vy, 0)

    def test_can_jump_just_after_walking_off_a_ledge(self):
        player = standing(PLATFORM.right - WIDTH, PLATFORM.top)
        while player.on_ground:
            run(player, RIGHT, platforms=(PLATFORM,))
        run(player, Commands(right=True, jump=True), platforms=(PLATFORM,))
        self.assertLess(player.vy, 0)


class TestPlatforms(unittest.TestCase):
    def test_jumps_through_from_below_and_lands_on_top(self):
        player = standing()
        run(player, JUMP, 120, platforms=(PLATFORM,))
        self.assertEqual(player.hitbox.bottom, PLATFORM.top)
        self.assertTrue(player.on_ground)

    def test_down_and_jump_drops_through_a_platform(self):
        player = standing(100.0, PLATFORM.top)
        run(player, Commands(down=True, jump=True), platforms=(PLATFORM,))
        self.assertGreaterEqual(player.vy, 0)
        run(player, IDLE, 60, platforms=(PLATFORM,))
        self.assertEqual(player.hitbox.bottom, FLOOR.top)

    def test_solid_floor_is_not_crossable(self):
        player = standing()
        run(player, Commands(down=True, jump=True))
        self.assertLess(player.vy, 0)
        run(player, IDLE, 120)
        self.assertEqual(player.hitbox.bottom, FLOOR.top)

    def test_down_alone_does_not_drop(self):
        player = standing(100.0, PLATFORM.top)
        run(player, Commands(down=True), 30, platforms=(PLATFORM,))
        self.assertEqual(player.hitbox.bottom, PLATFORM.top)


class TestSword(unittest.TestCase):
    def test_no_hitbox_until_attack(self):
        self.assertIsNone(standing().sword_hitbox)

    def test_side_slash_follows_facing(self):
        player = standing()
        run(player, ATTACK)
        self.assertEqual(player.sword_hitbox.left, player.hitbox.right)
        player = standing()
        run(player, LEFT)
        run(player, ATTACK)
        self.assertEqual(player.sword_hitbox.right, player.hitbox.left)

    def test_up_slash_is_above(self):
        player = standing()
        run(player, Commands(up=True, attack=True))
        self.assertEqual(player.sword_hitbox.bottom, player.hitbox.top)

    def test_down_slash_only_in_the_air(self):
        player = standing()
        run(player, Commands(down=True, attack=True))
        self.assertEqual(player.sword_hitbox.left, player.hitbox.right)

        player = standing()
        run(player, JUMP, 20)
        run(player, Commands(down=True, attack=True))
        self.assertAlmostEqual(
            player.sword_hitbox.top, player.hitbox.bottom, places=3
        )

    def test_down_slash_ends_on_landing(self):
        player = Player(100.0, float(FLOOR.top - HEIGHT - 4))
        player.vy = 200.0
        run(player, Commands(down=True, attack=True))
        self.assertIsNotNone(player.sword_hitbox)
        run(player, IDLE, 5)
        self.assertIsNone(player.sword_hitbox)

    def test_slash_expires_and_needs_a_new_press(self):
        player = standing()
        run(player, ATTACK)
        self.assertIsNotNone(player.sword_hitbox)
        run(player, ATTACK, 60)
        self.assertIsNone(player.sword_hitbox)
        run(player, IDLE)
        run(player, ATTACK)
        self.assertIsNotNone(player.sword_hitbox)

    def test_each_target_is_hit_once_per_swing(self):
        player = standing()
        target = pygame.Rect(int(player.x) + WIDTH + 2, int(player.y), 10, HEIGHT)
        far = target.move(200, 0)
        self.assertFalse(player.strike("a", target))  # not attacking
        run(player, ATTACK)
        self.assertFalse(player.strike("far", far))
        self.assertTrue(player.strike("a", target))
        self.assertFalse(player.strike("a", target))
        self.assertTrue(player.strike("b", target))
        run(player, IDLE, 60)
        run(player, ATTACK)
        self.assertTrue(player.strike("a", target))

    def test_same_commands_give_same_result(self):
        script = [RIGHT] * 30 + [Commands(right=True, jump=True)] * 40 + [ATTACK] * 20
        states = []
        for _ in range(2):
            player = standing()
            for commands in script:
                run(player, commands, platforms=(PLATFORM,))
            states.append((player.x, player.y, player.vy, player.attack_steps))
        self.assertEqual(states[0], states[1])


if __name__ == "__main__":
    unittest.main()
