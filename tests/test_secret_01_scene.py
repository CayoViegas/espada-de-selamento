"""Headless tests for the Secret 1 scene, drawing and lobby wiring (spec-008)."""
import time
import unittest
from unittest import mock

import pygame

from tests.helpers import init_headless_pygame, key_down, key_up

from src.core.input_manager import InputManager
from src.core.scene_manager import SceneManager
from src.entities.secret_01_sewers.secret_01_rooms import ROOMS
from src.scenes.lobby.lobby_stage import LobbyStage
from src.scenes.secret_01_sewers.secret_01_scene import Secret01Sewers
from src.shared.render import Canvas
from src.shared.ui.text_renderer import TextRenderer
from src.states.game_state import GameState
from src.systems.secret_01_sewers.secret_01_physics import DT

FRAME = 1.0 / 60.0


def make_stage(stage_class=Secret01Sewers, game_state=None):
    init_headless_pygame()
    inp = InputManager()
    state = game_state or GameState()
    manager = mock.Mock()
    stage = stage_class(manager, state, inp)
    stage.enter("lobby")
    return stage, manager, state, inp


def frame(stage, inp, *events, dt=FRAME):
    """One engine frame: events reach the scene and the InputManager, then update."""
    for event in events:
        stage.handle_event(event)
    inp.process_events(list(events))
    stage.update(dt)


def settle(stage, inp):
    for _ in range(10):
        frame(stage, inp)


def record_commands(stage):
    seen = []
    original = stage.session.step

    def step(commands):
        seen.append(commands)
        return original(commands)

    stage.session.step = step
    return seen


def go_to_room(stage, index):
    stage.session.room_index = index
    stage.session.restart_room()


def finish(stage, inp, deaths=0):
    """Puts the player inside the last exit and runs one frame."""
    go_to_room(stage, len(ROOMS) - 1)
    stage.session.deaths = deaths
    exit_rect = stage.session.exits[-1]
    stage.session.player.x = exit_rect.x + 4.0
    stage.session.player.y = exit_rect.y + 2.0
    frame(stage, inp)


def texts(stage, surface=None):
    drawn = []
    original = TextRenderer.draw_text

    def capture(surf, text, *args, **kwargs):
        drawn.append(text)
        return original(surf, text, *args, **kwargs)

    with mock.patch.object(TextRenderer, "draw_text", capture):
        stage.draw(surface or Canvas((640, 360), 2))
    return " | ".join(drawn)


class TestLobbyAccess(unittest.TestCase):
    def enter_portal(self, unlocked):
        state = GameState()
        state.flags["secret_01_unlocked"] = unlocked
        lobby, manager, _, inp = make_stage(LobbyStage, state)
        lobby.player_x, lobby.player_y = 320.0, 235.0
        frame(lobby, inp, key_down(pygame.K_e))
        return lobby, manager

    def test_ac01_locked_portal_does_not_let_in(self):
        lobby, manager = self.enter_portal(False)
        self.assertFalse(lobby.active_pedestal.is_ready)
        manager.switch_to.assert_not_called()
        drawn = texts(lobby)
        self.assertIn("[Trancado]", drawn)
        self.assertNotIn("Em Desenvolvimento", drawn)

    def test_ac01_cracked_wall_flag_opens_the_portal(self):
        lobby, manager = self.enter_portal(True)
        self.assertTrue(lobby.active_pedestal.is_ready)
        manager.switch_to.assert_called_once_with("secret_01")

    def test_returning_places_the_hero_by_the_portal(self):
        lobby, *_ = make_stage(LobbyStage)
        lobby.enter("secret_01")
        portal = next(p for p in lobby.pedestals if p.stage_id == "secret_01")
        self.assertTrue(portal.is_near(lobby.player_x, lobby.player_y))


class TestFlow(unittest.TestCase):
    def test_ac02_esc_returns_and_reentering_starts_over(self):
        init_headless_pygame()
        inp = InputManager()
        manager = SceneManager(GameState(), inp)
        manager.register_stage("lobby", LobbyStage)
        manager.register_stage("secret_01", Secret01Sewers)
        manager.switch_to("secret_01", immediate=True)
        stage = manager.current_stage
        go_to_room(stage, 4)
        stage.session.deaths = 7
        inp.process_events([key_down(pygame.K_ESCAPE)])
        manager.update(FRAME)
        for _ in range(60):
            inp.process_events([])
            manager.update(FRAME)
        self.assertEqual(manager.current_stage_id, "lobby")
        manager.switch_to("secret_01", immediate=True)
        session = manager.current_stage.session
        self.assertEqual((session.room_index, session.deaths), (0, 0))

    def test_ac11_r_restarts_the_room_without_counting_a_death(self):
        stage, _, _, inp = make_stage()
        go_to_room(stage, 2)
        start = stage.session.player.x
        frame(stage, inp, key_down(pygame.K_d))
        settle(stage, inp)
        self.assertGreater(stage.session.player.x, start)
        frame(stage, inp, key_up(pygame.K_d), key_down(pygame.K_r))
        session = stage.session
        self.assertEqual((session.room_index, session.deaths, session.player.x), (2, 0, start))

    def test_ac03_completion_grants_the_ninth_seal_once(self):
        state = GameState()
        self.assertEqual(state.TOTAL_SEALS, 9)
        for _ in range(2):
            stage, _, _, inp = make_stage(game_state=state)
            finish(stage, inp)
            settle(stage, inp)
            self.assertTrue(stage.session.completed)
        self.assertEqual(state.collected_seals, {"secret_01"})
        self.assertTrue(state.flags["secret_01_cleared"])
        state.flags["secret_01_unlocked"] = True
        lobby, *_ = make_stage(LobbyStage, state)
        lobby.player_x, lobby.player_y = 320.0, 235.0
        lobby.update(FRAME)
        drawn = texts(lobby)
        self.assertIn("SELOS: 1/9", drawn)
        self.assertIn("CONCLUÍDO", drawn)

    def test_ac18_final_screen_waits_for_confirmation(self):
        stage, manager, _, inp = make_stage()
        finish(stage, inp, deaths=13)
        self.assertIn("Mortes: 13", texts(stage))
        self.assertIn("ESGOTOS", texts(stage))
        # A jump pressed right at the end must not skip the screen.
        frame(stage, inp, key_down(pygame.K_z), key_up(pygame.K_z))
        for _ in range(120):
            frame(stage, inp, key_down(pygame.K_r), key_up(pygame.K_r))
        manager.switch_to.assert_not_called()
        self.assertTrue(stage.session.completed)
        frame(stage, inp, key_down(pygame.K_RETURN))
        manager.switch_to.assert_called_once_with("lobby")


class TestControls(unittest.TestCase):
    def setUp(self):
        self.stage, _, _, self.inp = make_stage()
        settle(self.stage, self.inp)
        self.seen = record_commands(self.stage)

    def press(self, *keys, **options):
        self.seen.clear()
        frame(self.stage, self.inp, *map(key_down, keys), **options)
        return self.seen

    def release(self, *keys):
        frame(self.stage, self.inp, *map(key_up, keys))

    def test_ac04_move_and_aim_keys(self):
        for key, move in (
            (pygame.K_a, (-1, 0)), (pygame.K_LEFT, (-1, 0)), (pygame.K_d, (1, 0)),
            (pygame.K_RIGHT, (1, 0)), (pygame.K_w, (0, -1)), (pygame.K_UP, (0, -1)),
            (pygame.K_s, (0, 1)), (pygame.K_DOWN, (0, 1)),
        ):
            command = self.press(key)[-1]
            self.assertEqual((command.move_x, command.move_y), move, pygame.key.name(key))
            self.assertFalse(command.jump_pressed or command.jump_held or command.dash_pressed)
            self.release(key)

    def test_ac04_jump_and_dash_keys_press_once(self):
        for key in (pygame.K_z, pygame.K_SPACE):
            first, second = self.press(key)
            self.assertEqual((first.jump_pressed, first.jump_held, first.dash_pressed), (True, True, False))
            self.assertEqual((second.jump_pressed, second.jump_held), (False, True))
            self.release(key)
        for key in (pygame.K_x, pygame.K_LSHIFT, pygame.K_RSHIFT):
            first, second = self.press(key)
            self.assertEqual((first.dash_pressed, second.dash_pressed, first.jump_pressed), (True, False, False))
            self.release(key)

    def test_a_tap_inside_one_frame_is_not_lost(self):
        self.seen.clear()
        frame(self.stage, self.inp, key_down(pygame.K_z), key_up(pygame.K_z))
        self.assertEqual([c.jump_pressed for c in self.seen], [True, False])
        self.assertEqual([c.jump_held for c in self.seen], [False, False])
        self.assertLess(self.stage.session.player.vy, 0)

    def test_a_tap_between_steps_waits_for_the_next_step(self):
        self.seen.clear()
        frame(self.stage, self.inp, key_down(pygame.K_x), key_up(pygame.K_x), dt=DT / 2)
        self.assertEqual(self.seen, [])
        frame(self.stage, self.inp, dt=DT / 2)
        frame(self.stage, self.inp, dt=DT)
        self.assertEqual([c.dash_pressed for c in self.seen], [True, False])

    def test_fixed_step_accumulates_frame_time(self):
        for dt, frames, steps in ((FRAME, 60, 120), (1 / 144, 144, 120), (0.05, 1, 6)):
            self.seen.clear()
            for _ in range(frames):
                frame(self.stage, self.inp, dt=dt)
            self.assertAlmostEqual(len(self.seen), steps, delta=1)


class TestPresentation(unittest.TestCase):
    def setUp(self):
        self.stage, _, _, self.inp = make_stage()
        self.canvas = Canvas((640, 360), 2)

    def brightness(self, rect):
        """Brightest channel sum inside a logical rect."""
        return max(
            sum(self.canvas.get_at((x, y))[:3])
            for x in range(rect.left, rect.right)
            for y in range(rect.top, rect.bottom)
        )

    def test_ac16_dark_far_away_but_dangers_stay_visible(self):
        dark_limit = 90
        for index in range(len(ROOMS)):
            go_to_room(self.stage, index)
            self.stage.draw(self.canvas)
            session = self.stage.session
            things = [r for r, _ in session.spikes] + session.water + session.exits
            things += [c.rect for c in session.crystals] + [c.rect for c in session.crumbles]
            for rect in things:
                with self.subTest(room=index + 1, rect=rect):
                    self.assertGreater(self.brightness(rect.clip(self.canvas.get_rect())), 250)
        # Empty air far from the player is dark.
        go_to_room(self.stage, 0)
        self.stage.draw(self.canvas)
        self.assertLess(self.brightness(pygame.Rect(400, 60, 8, 8)), dark_limit)

    def test_ac17_look_tells_whether_the_dash_is_available(self):
        settle(self.stage, self.inp)
        area = self.stage.session.player.hitbox
        looks = []
        for can_dash in (True, False):
            self.stage.session.player.can_dash = can_dash
            self.stage.draw(self.canvas)
            looks.append(tuple(self.canvas.get_at((area.centerx, area.bottom - 4))))
        self.assertNotEqual(*looks)

    def test_ac17_dash_landing_and_death_have_effects(self):
        for name in ("dash", "land", "died"):
            self.stage.particles.particles.clear()
            self.stage.react([name])
            self.assertTrue(self.stage.particles.particles, name)
            self.stage.draw(self.canvas)

    def test_ac19_hud_has_room_deaths_and_controls_above_the_first_row(self):
        calls = []
        original = TextRenderer.draw_text

        def capture(surface, text, *args, **kwargs):
            rect = original(surface, text, *args, **kwargs)
            calls.append((text, rect))
            return rect

        for index, room in enumerate(ROOMS):
            go_to_room(self.stage, index)
            calls.clear()
            with mock.patch.object(TextRenderer, "draw_text", capture):
                self.stage.draw(self.canvas)
            drawn = " ".join(text for text, _ in calls)
            for part in (room.name, "Mortes: 0", "pular", "dash", "reiniciar", "ESC"):
                self.assertIn(part, drawn)
            rects = [rect for _, rect in calls]
            for i, rect in enumerate(rects):
                # The first tile row is solid ceiling in every room.
                self.assertTrue(pygame.Rect(0, 0, 640, 20).contains(rect), (room.name, rect))
                self.assertEqual(rect.collidelist(rects[i + 1:]), -1, room.name)

    def test_average_draw_time_of_every_room_is_within_10_ms(self):
        for index in range(len(ROOMS)):
            go_to_room(self.stage, index)
            if self.stage.session.sewage_y is not None:
                self.stage.session.sewage_y = 200.0
            self.stage.draw(self.canvas)
            start = time.perf_counter()
            for _ in range(20):
                self.stage.draw(self.canvas)
            with self.subTest(room=index + 1):
                self.assertLessEqual((time.perf_counter() - start) * 1000 / 20, 10.0)


if __name__ == "__main__":
    unittest.main()
