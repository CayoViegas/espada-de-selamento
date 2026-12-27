"""Headless tests for the Secret 1 (Sewers) platformer player physics (spec-008, AC-05..09)."""
import unittest

import pygame

from src.entities.secret_01_sewers.secret_01_player import (
    HEIGHT,
    WIDTH,
    Commands,
    Player,
    command_steps,
)
from src.systems.secret_01_sewers.secret_01_physics import (
    DT,
    RUN_SPEED,
    step,
)

FLOOR_Y = 300
FLOOR = pygame.Rect(0, FLOOR_Y, 640, 20)


def run(player, solids, steps, **keys):
    for commands in command_steps(steps, **keys):
        step(player, commands, solids)


def standing(x=100.0):
    return Player(x, FLOOR_Y - HEIGHT)


def peak_height(script):
    player = standing()
    top = player.y
    for commands in script:
        step(player, commands, [FLOOR])
        top = min(top, player.y)
    return FLOOR_Y - HEIGHT - top


class TestBasics(unittest.TestCase):
    def test_step_is_one_hundred_twentieth_of_a_second(self):
        self.assertEqual(DT, 1 / 120)

    def test_resting_player_stays_on_floor(self):
        player = standing()
        run(player, [FLOOR], 60)
        self.assertEqual((player.x, player.y, player.on_ground), (100.0, FLOOR_Y - HEIGHT, True))

    def test_running_accelerates_quickly_and_stops(self):
        player = standing()
        run(player, [FLOOR], 12, move_x=1)
        top_speed = player.vx
        run(player, [FLOOR], 48, move_x=1)
        self.assertEqual(player.vx, top_speed)
        run(player, [FLOOR], 12)
        self.assertEqual(player.vx, 0)

    def test_same_script_gives_identical_state(self):
        def play():
            player = standing()
            run(player, [FLOOR], 30, move_x=1, jump=True)
            run(player, [FLOOR], 40, move_x=1, move_y=-1, dash=True)
            run(player, [FLOOR], 90, move_x=-1)
            return player

        self.assertEqual(play(), play())

    def test_command_steps_presses_only_on_first_step(self):
        first, second = command_steps(2, move_x=1, jump=True, dash=True)
        self.assertEqual(first, Commands(1, 0, True, True, True))
        self.assertEqual(second, Commands(1, 0, False, True, False))
        self.assertEqual(command_steps(1, hold_jump=True), [Commands(jump_held=True)])


class TestJump(unittest.TestCase):
    def test_ac05_releasing_early_jumps_lower_than_holding(self):
        held = peak_height(command_steps(120, jump=True))
        tapped = peak_height(command_steps(1, jump=True) + command_steps(119))
        self.assertTrue(40 <= held < 60, held)
        self.assertTrue(10 <= tapped <= held / 2, tapped)

    def test_falls_faster_than_it_rises_and_fall_speed_is_capped(self):
        player = standing()
        run(player, [FLOOR], 1, jump=True)
        rising = falling = 0
        while not player.on_ground:
            step(player, Commands(jump_held=True), [FLOOR])
            rising += player.vy < 0
            falling += player.vy > 0
        self.assertLess(falling, rising)
        player = Player(100, 0)
        run(player, [], 120)
        fast = player.vy
        run(player, [], 120)
        self.assertEqual(player.vy, fast)

    def test_ac08_coyote_jump_after_leaving_ledge(self):
        ledge = pygame.Rect(0, FLOOR_Y, 120, 20)
        for airborne_steps, expected in ((10, True), (24, False)):
            player = standing(100)
            while player.x < ledge.right:
                step(player, Commands(move_x=1), [ledge])
            # One step off the ledge has already happened inside the loop.
            run(player, [ledge], airborne_steps - 1, move_x=1)
            run(player, [ledge], 1, jump=True)
            self.assertEqual(player.vy < 0, expected, airborne_steps)

    def test_ac08_jump_pressed_before_landing_is_buffered(self):
        probe = Player(100, 200)
        landing = 0
        while not probe.on_ground:
            step(probe, Commands(), [FLOOR])
            landing += 1
        player = Player(100, 200)
        run(player, [FLOOR], landing - 10)
        run(player, [FLOOR], 11, jump=True)
        self.assertLess(player.vy, 0)


class TestWall(unittest.TestCase):
    WALL = pygame.Rect(200, 0, 20, 400)

    def falling_on_wall(self):
        return Player(self.WALL.left - WIDTH, 100)

    def test_ac06_slides_slower_than_free_fall(self):
        sliding, free = self.falling_on_wall(), self.falling_on_wall()
        run(sliding, [self.WALL], 60, move_x=1)
        run(free, [self.WALL], 60)
        self.assertLess(sliding.y, free.y - 30)
        self.assertEqual(sliding.wall_dir, 1)

    def test_ac06_wall_jump_goes_away_even_holding_towards_wall(self):
        for side, x in ((1, 200 - WIDTH), (-1, 220)):
            player = Player(x, 100)
            run(player, [self.WALL], 10, move_x=side)
            start_y = player.y
            run(player, [self.WALL], 12, move_x=side, jump=True)
            self.assertLess(player.y, start_y)
            self.assertGreater((x - player.x) * side, 10)

    def test_no_wall_jump_in_open_air(self):
        player = Player(100, 100)
        run(player, [], 10)
        run(player, [], 1, jump=True)
        self.assertGreater(player.vy, 0)


class TestDash(unittest.TestCase):
    def test_ac07_dashes_in_eight_directions(self):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if not dx and not dy:
                    continue
                player = Player(300, 100)
                run(player, [], 12, move_x=dx, move_y=dy, dash=True)
                moved = (player.x - 300, player.y - 100)
                for delta, axis in zip(moved, (dx, dy)):
                    if axis:
                        self.assertGreater(delta * axis, 20, (dx, dy))
                    else:
                        self.assertEqual(delta, 0, (dx, dy))

    def test_ac07_without_direction_dashes_where_facing(self):
        player = Player(300, 100)
        run(player, [], 1, move_x=-1)
        x = player.x
        run(player, [], 12, dash=True)
        self.assertLess(player.x, x - 20)

    def test_ac07_one_dash_per_air_time_recharged_on_floor(self):
        player = Player(100, 100)
        run(player, [FLOOR], 30, move_x=1, dash=True)
        self.assertFalse(player.can_dash)
        x = player.x
        run(player, [FLOOR], 12, dash=True)
        self.assertEqual(player.dash_steps, 0)
        self.assertLess(player.x - x, 20)
        run(player, [FLOOR], 120)
        self.assertTrue(player.on_ground and player.can_dash)

    def test_upward_dash_from_floor_consumes_dash_and_gives_no_air_jump(self):
        player = standing()
        run(player, [FLOOR], 1)
        run(player, [FLOOR], 8, move_y=-1, dash=True)
        self.assertFalse(player.can_dash)
        run(player, [FLOOR], 20, jump=True)
        self.assertFalse(player.jumping)

    def test_dash_height_does_not_depend_on_jump_key(self):
        held, released = Player(100, 200), Player(100, 200)
        run(held, [], 60, move_y=-1, dash=True, hold_jump=True)
        run(released, [], 60, move_y=-1, dash=True)
        self.assertEqual(held.y, released.y)

    def test_dash_does_not_cross_thin_solids(self):
        wall = pygame.Rect(130, 0, 1, 400)
        player = Player(100, 100)
        run(player, [wall], 18, move_x=1, dash=True)
        self.assertEqual(player.x, wall.left - WIDTH)
        ceiling = pygame.Rect(0, 80, 640, 1)
        player = Player(100, 100)
        run(player, [ceiling], 18, move_y=-1, dash=True)
        self.assertEqual(player.y, ceiling.bottom)


class TestJumpDuringDash(unittest.TestCase):
    LEDGE = pygame.Rect(0, FLOOR_Y, 120, 20)

    def assert_jumped(self, player, context):
        self.assertTrue(player.jumping, context)
        self.assertLess(player.vy, 0, context)
        self.assertEqual(player.dash_steps, 0, context)
        self.assertLessEqual(abs(player.vx), RUN_SPEED, context)

    def test_ac08_buffered_jump_when_diagonal_dash_lands(self):
        dash = dict(move_x=1, move_y=1, dash=True)
        probe = Player(100, 270)
        landing = 0
        while not probe.on_ground:
            step(probe, command_steps(landing + 1, **dash)[landing], [FLOOR])
            landing += 1
        for early in range(6):
            player = Player(100, 270)
            script = command_steps(landing + 1, **dash)
            press = landing - early
            script[press] = Commands(1, 1, True, True, press == 0)
            for commands in script:
                step(player, commands, [FLOOR])
            self.assert_jumped(player, early)
            self.assertTrue(player.can_dash, early)

    def test_ac08_coyote_jump_when_horizontal_dash_leaves_ledge(self):
        for late, expected in ((0, True), (2, True), (6, True), (9, True), (14, False)):
            player = standing(100)
            run(player, [self.LEDGE], 1, move_x=1, dash=True)
            while player.x < self.LEDGE.right:
                run(player, [self.LEDGE], 1, move_x=1)
            run(player, [self.LEDGE], late, move_x=1)
            run(player, [self.LEDGE], 1, move_x=1, jump=True)
            if expected:
                self.assert_jumped(player, late)
                self.assertFalse(player.can_dash, late)
            else:
                self.assertFalse(player.jumping, late)

    def test_jump_cancels_ground_dash_without_extra_speed(self):
        for pressed_at in (1, 3, 6):
            player = standing()
            run(player, [FLOOR], pressed_at, move_x=1, dash=True)
            run(player, [FLOOR], 1, move_x=1, jump=True)
            self.assert_jumped(player, pressed_at)
            self.assertTrue(player.can_dash, pressed_at)

    def test_jump_does_not_cancel_a_dash_in_open_air(self):
        player = Player(100, 100)
        run(player, [], 3, move_x=1, dash=True)
        run(player, [], 1, move_x=1, jump=True)
        self.assertGreater(player.dash_steps, 0)


class TestCornerCorrection(unittest.TestCase):
    def jump_under(self, overlap):
        block = pygame.Rect(200, FLOOR_Y - HEIGHT - 30, 40, 10)
        player = standing(block.left - WIDTH + overlap)
        top = player.y
        for commands in command_steps(40, jump=True):
            step(player, commands, [FLOOR, block])
            top = min(top, player.y)
        return player, block, top

    def test_ac09_small_overlap_slides_past_the_corner(self):
        player, block, top = self.jump_under(4)
        self.assertLess(top, block.top)
        self.assertLessEqual(player.x + WIDTH, block.left)

    def test_ac09_right_side_corner(self):
        block = pygame.Rect(200, FLOOR_Y - HEIGHT - 30, 40, 10)
        player = standing(block.right - 4)
        run(player, [FLOOR, block], 30, jump=True)
        self.assertGreaterEqual(player.x, block.right)
        self.assertLess(player.y, block.bottom)

    def test_ac09_large_overlap_bonks(self):
        player, block, top = self.jump_under(6)
        self.assertEqual(top, block.bottom)
        self.assertEqual(player.x, block.left - WIDTH + 6)


if __name__ == "__main__":
    unittest.main()
