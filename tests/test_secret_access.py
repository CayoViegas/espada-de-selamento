"""Spec 010: how each secret stage is found (lobby locks, stage 1 well, stage 3 dark trees)."""
import unittest

import pygame

from src.core.input_manager import InputManager
from src.core.scene_manager import SceneManager
from src.scenes.lobby.lobby_stage import LobbyStage
from src.scenes.stage_01_sword.stage_01_scene import Stage01Sword
from src.scenes.stage_03_bomber.stage_03_scene import Stage03Bomber
from src.states.game_state import GameState
from tests.helpers import (
    clear_frame_keys,
    init_headless_pygame,
    make_surface,
    press_keys,
    release_keys,
    step_stage,
)

SECRETS = ("secret_01", "secret_02", "secret_03")


def make_game(stage_id: str):
    """Real SceneManager with the lobby, stages 1 and 3 and stand-in secret stages."""
    init_headless_pygame()
    state = GameState()
    inp = InputManager()
    manager = SceneManager(state, inp)
    manager.register_stage("lobby", LobbyStage)
    manager.register_stage("stage_01", Stage01Sword)
    manager.register_stage("stage_03", Stage03Bomber)
    for secret in SECRETS:
        manager.register_stage(secret, LobbyStage)
    manager.switch_to(stage_id, immediate=True)
    return manager, state, inp


def tap(manager, inp, *keys):
    """One frame with the keys pressed, then released."""
    press_keys(inp, *keys)
    manager.update(1.0 / 60.0)
    release_keys(inp, *keys)
    clear_frame_keys(inp)


def finish_fade(manager):
    for _ in range(80):
        manager.update(1.0 / 60.0)


def portal(lobby, stage_id):
    return next(p for p in lobby.pedestals if p.stage_id == stage_id)


def unlocked(state):
    return {s for s in SECRETS if state.flags[f"{s}_unlocked"]}


def beside_well(stage):
    well = stage.current_room.well
    stage.player_x, stage.player_y = float(well.rect.centerx), float(well.rect.top - 4)


class TestPortalsStartLocked(unittest.TestCase):
    def test_new_game_has_the_three_secret_portals_locked(self):
        manager, state, inp = make_game("lobby")
        lobby = manager.current_stage
        self.assertEqual(unlocked(state), set())
        for secret in SECRETS:
            with self.subTest(secret=secret):
                pedestal = portal(lobby, secret)
                self.assertFalse(pedestal.is_ready)
                self.assertEqual(pedestal.locked_text, "[Trancado]")
                lobby.player_x, lobby.player_y = float(pedestal.x), float(pedestal.y - 28)
                tap(manager, inp, pygame.K_e, pygame.K_x)
                self.assertIs(lobby.active_pedestal, pedestal)
                self.assertIsNone(manager.target_stage_id)

    def test_each_flag_opens_only_its_own_portal(self):
        for secret in SECRETS:
            with self.subTest(secret=secret):
                manager, state, _ = make_game("stage_01")
                state.flags[f"{secret}_unlocked"] = True
                manager.switch_to("lobby", immediate=True)
                ready = {s for s in SECRETS if portal(manager.current_stage, s).is_ready}
                self.assertEqual(ready, {secret})


class TestStage01Well(unittest.TestCase):
    def test_well_is_only_in_the_first_room_and_clear_of_everything(self):
        manager, _, _ = make_game("stage_01")
        stage = manager.current_stage
        first = stage.rooms[0]
        self.assertTrue(all(room.well is None for room in stage.rooms[1:]))
        rect = first.well.rect
        self.assertEqual(rect.bottom, stage.arena_rect.bottom)
        self.assertEqual(rect.centerx, stage.arena_rect.centerx)
        for solid in first.solids:
            self.assertFalse(rect.colliderect(solid))
        for thing in [p.rect for p in first.pots] + [e.get_rect() for e in first.enemies]:
            self.assertFalse(rect.inflate(40, 40).colliderect(thing))
        self.assertFalse(rect.inflate(80, 80).collidepoint(stage.player_x, stage.player_y))

    def test_walking_over_the_well_does_nothing(self):
        manager, state, inp = make_game("stage_01")
        stage = manager.current_stage
        stage.enemies.clear()
        rect = stage.current_room.well.rect
        stage.player_x, stage.player_y = float(rect.left - 30), float(rect.centery)
        press_keys(inp, pygame.K_d)
        for _ in range(45):
            manager.update(1.0 / 60.0)
        self.assertGreater(stage.player_x, rect.right)
        self.assertIsNone(manager.target_stage_id)
        self.assertEqual(unlocked(state), set())

    def test_attack_keys_beside_the_well_only_attack(self):
        for key in (pygame.K_SPACE, pygame.K_x, pygame.K_j):
            with self.subTest(key=pygame.key.name(key)):
                manager, state, inp = make_game("stage_01")
                beside_well(manager.current_stage)
                tap(manager, inp, key)
                self.assertTrue(manager.current_stage.is_attacking)
                self.assertIsNone(manager.target_stage_id)
                self.assertEqual(unlocked(state), set())

    def test_e_or_enter_takes_the_hero_to_the_open_secret_1_portal(self):
        for key in (pygame.K_e, pygame.K_RETURN):
            with self.subTest(key=pygame.key.name(key)):
                manager, state, inp = make_game("stage_01")
                beside_well(manager.current_stage)
                tap(manager, inp, key)
                finish_fade(manager)
                lobby = manager.current_stage
                self.assertEqual(manager.current_stage_id, "lobby")
                self.assertEqual(unlocked(state), {"secret_01"})
                self.assertNotIn("stage_01_secret_warp", state.flags)
                self.assertTrue(portal(lobby, "secret_01").is_near(lobby.player_x, lobby.player_y))
                self.assertTrue(portal(lobby, "secret_01").is_ready)
                tap(manager, inp, pygame.K_e)
                self.assertEqual(manager.target_stage_id, "secret_01")

    def test_the_hero_can_walk_from_the_spawn_to_the_well(self):
        manager, state, inp = make_game("stage_01")
        stage = manager.current_stage
        stage.enemies.clear()
        well = stage.current_room.well.rect
        press_keys(inp, pygame.K_s)
        for _ in range(60):
            manager.update(1.0 / 60.0)
        release_keys(inp, pygame.K_s)
        press_keys(inp, pygame.K_d)
        while stage.player_x < well.centerx:
            manager.update(1.0 / 60.0)
        release_keys(inp, pygame.K_d)
        tap(manager, inp, pygame.K_e)
        self.assertEqual(unlocked(state), {"secret_01"})

    def test_far_from_the_well_or_in_other_rooms_nothing_happens(self):
        manager, state, inp = make_game("stage_01")
        stage = manager.current_stage
        rect = stage.current_room.well.rect
        for x, y in ((stage.player_x, stage.player_y), (rect.left - 30, rect.centery),
                     (rect.centerx, rect.top - 40)):
            stage.player_x, stage.player_y = float(x), float(y)
            tap(manager, inp, pygame.K_e)
        for index in range(1, 5):
            stage._load_room(index)
            stage.player_x, stage.player_y = float(rect.centerx), float(rect.top - 4)
            tap(manager, inp, pygame.K_e)
        self.assertIsNone(manager.target_stage_id)
        self.assertEqual(unlocked(state), set())

    def test_works_while_hurt_or_attacking(self):
        manager, state, inp = make_game("stage_01")
        stage = manager.current_stage
        beside_well(stage)
        stage.invulnerable_timer = 0.5
        stage.is_attacking, stage.attack_timer = True, 0.2
        stage.hitstop = 2
        tap(manager, inp, pygame.K_e)
        self.assertEqual(unlocked(state), {"secret_01"})

    def test_dead_hero_escape_and_restart_do_not_unlock(self):
        manager, state, inp = make_game("stage_01")
        stage = manager.current_stage
        beside_well(stage)
        stage.is_dead = True
        tap(manager, inp, pygame.K_e)
        self.assertIsNone(manager.target_stage_id)

        stage.is_dead = False
        tap(manager, inp, pygame.K_r, pygame.K_e)
        self.assertIsNone(manager.target_stage_id)
        self.assertIsNotNone(stage.current_room.well)

        beside_well(stage)
        tap(manager, inp, pygame.K_ESCAPE, pygame.K_e)
        finish_fade(manager)
        self.assertEqual(manager.current_stage_id, "lobby")
        self.assertEqual(unlocked(state), set())
        self.assertFalse(portal(manager.current_stage, "secret_01").is_ready)

    def test_portal_stays_open_and_a_later_visit_returns_normally(self):
        manager, state, inp = make_game("stage_01")
        beside_well(manager.current_stage)
        tap(manager, inp, pygame.K_e)
        finish_fade(manager)
        manager.switch_to("stage_01", immediate=True)
        self.assertIsNotNone(manager.current_stage.current_room.well)
        tap(manager, inp, pygame.K_ESCAPE)
        finish_fade(manager)
        lobby = manager.current_stage
        self.assertEqual((lobby.player_x, lobby.player_y), (160.0, 200.0))
        self.assertTrue(portal(lobby, "secret_01").is_ready)

    def test_prompt_and_well_draw(self):
        manager, _, _ = make_game("stage_01")
        stage = manager.current_stage
        surface = make_surface()
        stage.draw(surface)
        beside_well(stage)
        stage.draw(surface)


class TestStage03DarkTrees(unittest.TestCase):
    def _open_passage(self):
        manager, state, inp = make_game("stage_03")
        stage = manager.current_stage
        stage._load_glade("hard_1")
        stage.enemies.clear()
        stage.grid[6][11] = stage.TILE_FLOOR
        stage.tile_x, stage.tile_y = 11, 6
        stage._update_pixel_position()
        tap(manager, inp, pygame.K_SPACE)
        stage.tile_x, stage.tile_y = 1, 6
        stage._update_pixel_position()
        stage.active_runes[0].fuse_timer = 0.01
        step_stage(stage, dt=0.02, ticks=40)
        self.assertEqual(stage.grid[6][12], stage.TILE_PATH)
        stage.tile_x, stage.tile_y = 11, 6
        stage._update_pixel_position()
        press_keys(inp, pygame.K_d)
        for _ in range(20):
            manager.update(1.0 / 60.0)
        release_keys(inp, pygame.K_d)
        clear_frame_keys(inp)
        self.assertEqual(stage.transition_phase, 1)
        return manager, state, inp

    def test_bombed_passage_leads_to_the_open_secret_2_portal(self):
        manager, state, inp = self._open_passage()
        finish_fade(manager)
        lobby = manager.current_stage
        self.assertEqual(manager.current_stage_id, "lobby")
        self.assertEqual(unlocked(state), {"secret_02"})
        self.assertNotIn("stage_03_secret_warp", state.flags)
        self.assertNotIn("secret_03_discovered", state.flags)
        self.assertTrue(portal(lobby, "secret_02").is_near(lobby.player_x, lobby.player_y))
        self.assertTrue(portal(lobby, "secret_02").is_ready)
        self.assertFalse(portal(lobby, "secret_03").is_ready)
        tap(manager, inp, pygame.K_e)
        self.assertEqual(manager.target_stage_id, "secret_02")

    def test_escaping_during_the_passage_fade_does_not_unlock(self):
        manager, state, inp = self._open_passage()
        tap(manager, inp, pygame.K_ESCAPE)
        finish_fade(manager)
        self.assertEqual(manager.current_stage_id, "lobby")
        self.assertEqual(unlocked(state), set())

    def test_passage_trees_are_much_darker_than_the_other_trees(self):
        manager, _, _ = make_game("stage_03")
        stage = manager.current_stage
        stage._load_glade("hard_1")
        stage.enemies.clear()
        stage.grid[5][5] = stage.TILE_BLOCK_BUSH
        stage.grid[5][7] = stage.TILE_BLOCK_TRUNK
        surface = make_surface()
        stage.draw(surface)

        def brightness(x, y, size):
            r, g, b, _ = pygame.transform.average_color(surface, pygame.Rect(x, y, size, size))
            return 0.299 * r + 0.587 * g + 0.114 * b

        def tile(c, r):
            size = stage.TILE_SIZE
            return brightness(stage.GRID_OFFSET_X + c * size, stage.GRID_OFFSET_Y + r * size, size)

        secret = tile(12, 6)
        for other in ((12, 4), (12, 8), (5, 5), (7, 5)):
            with self.subTest(other=other):
                self.assertLess(secret, tile(*other) * 0.6)


if __name__ == "__main__":
    unittest.main()
