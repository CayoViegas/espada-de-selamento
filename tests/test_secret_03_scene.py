"""Headless tests for the Secret 3 scene, drawing and lobby wiring (spec-009)."""
import unittest
from unittest import mock

import pygame

from tests.helpers import init_headless_pygame, key_down, key_up
from tests.test_secret_03_boss import boss_bot, lower
from tests.test_secret_03_climb import bot as climb_bot

from src.core.input_manager import InputManager
from src.core.scene_manager import SceneManager
from src.scenes.lobby.lobby_stage import LobbyStage
from src.scenes.secret_03_tower.secret_03_scene import Secret03Tower
from src.shared.render import Canvas
from src.shared.ui.text_renderer import TextRenderer
from src.states.game_state import GameState
from src.systems.secret_03_tower import DT

FRAME = 1.0 / 60.0
KEYS = {
    "left": pygame.K_a, "right": pygame.K_d, "up": pygame.K_w,
    "down": pygame.K_s, "jump": pygame.K_z, "attack": pygame.K_x,
}


def make_stage(stage_class=Secret03Tower, game_state=None):
    init_headless_pygame()
    inp = InputManager()
    state = game_state or GameState()
    manager = mock.Mock()
    with mock.patch("random.randrange", return_value=0):  # fixed session seed
        stage = stage_class(manager, state, inp)
    if stage_class is LobbyStage:
        stage.enter("lobby")
    return stage, manager, state, inp


def frame(stage, inp, *events, dt=FRAME):
    """One engine frame: events reach the scene and the InputManager, then update."""
    for event in events:
        stage.handle_event(event)
    inp.process_events(list(events))
    stage.update(dt)


def play(stage, inp, bot, until, limit=120 * 180):
    """Turns a bot's commands into key presses, one simulation step per frame."""
    for _ in range(limit):
        if until():
            return
        commands = bot(stage.session)
        events = []
        for name, key in KEYS.items():
            wanted = getattr(commands, name)
            if wanted != (key in inp.current_keys):
                events.append(key_down(key) if wanted else key_up(key))
        frame(stage, inp, *events, dt=DT)
    raise AssertionError("the bot did not finish")


def texts(stage):
    drawn = []
    original = TextRenderer.draw_text

    def capture(surface, text, *args, **kwargs):
        drawn.append(text)
        return original(surface, text, *args, **kwargs)

    with mock.patch.object(TextRenderer, "draw_text", capture):
        stage.draw(Canvas((640, 360), 2))
    return " | ".join(drawn)


class TestLobbyAccess(unittest.TestCase):
    def enter_portal(self, **flags):
        state = GameState()
        state.flags.update(flags)
        lobby, manager, _, inp = make_stage(LobbyStage, state)
        lobby.player_x, lobby.player_y = 460.0, 225.0
        frame(lobby, inp, key_down(pygame.K_e))
        return lobby, manager

    def test_ac01_locked_portal_does_not_let_in(self):
        for flags in ({}, {"stage_03_secret_warp": True, "secret_03_discovered": True}):
            lobby, manager = self.enter_portal(**flags)
            self.assertFalse(lobby.active_pedestal.is_ready)
            manager.switch_to.assert_not_called()
            self.assertIn("[Trancado]", texts(lobby))

    def test_ac01_tower_doors_open_the_portal(self):
        lobby, manager = self.enter_portal(secret_03_unlocked=True)
        self.assertTrue(lobby.active_pedestal.is_ready)
        manager.switch_to.assert_called_once_with("secret_03")

    def test_returning_places_the_hero_by_the_portal(self):
        lobby, *_ = make_stage(LobbyStage)
        lobby.enter("secret_03")
        portal = next(p for p in lobby.pedestals if p.stage_id == "secret_03")
        self.assertTrue(portal.is_near(lobby.player_x, lobby.player_y))


class TestFlow(unittest.TestCase):
    def test_ac02_esc_returns_and_reentering_starts_over(self):
        init_headless_pygame()
        inp = InputManager()
        manager = SceneManager(GameState(), inp)
        manager.register_stage("lobby", LobbyStage)
        manager.register_stage("secret_03", Secret03Tower)
        manager.switch_to("secret_03", immediate=True)
        session = manager.current_stage.session
        start = session.player.x
        session.hp = 2
        inp.process_events([key_down(pygame.K_ESCAPE)])
        manager.update(FRAME)
        for _ in range(60):
            inp.process_events([])
            manager.update(FRAME)
        self.assertEqual(manager.current_stage_id, "lobby")
        manager.switch_to("secret_03", immediate=True)
        session = manager.current_stage.session
        self.assertEqual((session.hp, session.player.x, session.in_arena), (6, start, False))

    def test_keys_climb_defeat_the_boss_and_seal_the_victory(self):
        stage, manager, state, inp = make_stage()
        climb_bot.target = None
        play(stage, inp, climb_bot, lambda: stage.session.in_arena)
        self.assertIn("Colosso", texts(stage))
        self.assertIn("Cabeça protegida", texts(stage))
        play(stage, inp, boss_bot, lambda: stage.session.victory)
        self.assertEqual(state.collected_seals, {"secret_03"})
        self.assertTrue(state.flags["secret_03_cleared"])
        self.assertIn("Selo da Torre conquistado!", texts(stage))
        self.assertIn("Selos: 1/10", texts(stage))

        # A jump pressed right at the end must not skip the screen.
        frame(stage, inp, key_down(pygame.K_SPACE), key_up(pygame.K_SPACE))
        manager.switch_to.assert_not_called()
        for _ in range(60):
            frame(stage, inp)
        frame(stage, inp, key_down(pygame.K_RETURN))
        manager.switch_to.assert_called_once_with("lobby")

        state.flags["secret_03_unlocked"] = True
        lobby, *_, lobby_inp = make_stage(LobbyStage, state)
        lobby.player_x, lobby.player_y = 460.0, 225.0
        frame(lobby, lobby_inp)
        drawn = texts(lobby)
        self.assertIn("SELOS: 1/10", drawn)
        self.assertIn("CONCLUÍDO", drawn)


class TestControls(unittest.TestCase):
    def setUp(self):
        self.stage, _, _, self.inp = make_stage()
        self.seen = []
        original = self.stage.session.step

        def step(commands):
            self.seen.append(commands)
            original(commands)

        self.stage.session.step = step

    def test_ac04_every_key_reaches_its_command(self):
        for name, keys in (
            ("left", (pygame.K_a, pygame.K_LEFT)), ("right", (pygame.K_d, pygame.K_RIGHT)),
            ("up", (pygame.K_w, pygame.K_UP)), ("down", (pygame.K_s, pygame.K_DOWN)),
            ("jump", (pygame.K_z, pygame.K_SPACE)), ("attack", (pygame.K_x, pygame.K_j)),
        ):
            for key in keys:
                self.seen.clear()
                frame(self.stage, self.inp, key_down(key))
                on = [n for n in KEYS if getattr(self.seen[-1], n)]
                self.assertEqual(on, [name], pygame.key.name(key))
                frame(self.stage, self.inp, key_up(key))

    def test_a_tap_between_steps_waits_for_the_next_step(self):
        frame(self.stage, self.inp, key_down(pygame.K_x), key_up(pygame.K_x), dt=DT / 2)
        self.assertEqual(self.seen, [])
        frame(self.stage, self.inp, dt=DT / 2)
        frame(self.stage, self.inp, dt=DT)
        self.assertEqual([c.attack for c in self.seen], [True, False])

    def test_a_key_held_from_the_lobby_does_not_jump(self):
        self.inp.process_events([key_down(pygame.K_SPACE)])
        self.stage.enter("lobby")
        for _ in range(5):
            frame(self.stage, self.inp)
        self.assertEqual(self.stage.session.player.vy, 0)

    def test_keys_held_through_r_or_death_do_not_press_again(self):
        for restart in ("r", "death"):
            stage, _, _, inp = make_stage()
            frame(stage, inp, key_down(pygame.K_z), key_down(pygame.K_x))
            for _ in range(90):  # the jump lands and the swing ends
                frame(stage, inp)
            if restart == "r":
                frame(stage, inp, key_down(pygame.K_r))
            else:
                stage.session.hp, stage.session.invulnerable_steps = 1, 0
                stage.session.hurt()
                stage.session.hp = 0
            for _ in range(3):
                frame(stage, inp)
            player = stage.session.player
            with self.subTest(restart=restart):
                self.assertEqual((player.vy, player.attack_steps), (0, 0))

    def test_the_controls_hint_lists_r(self):
        self.assertIn("R: reiniciar", texts(self.stage))

    def test_r_returns_to_the_checkpoint(self):
        self.stage.session.hp = 2
        frame(self.stage, self.inp, key_down(pygame.K_r))
        self.assertEqual(self.stage.session.hp, 6)


class TestPresentation(unittest.TestCase):
    def test_hud_shows_health_and_controls(self):
        stage, *_ = make_stage()
        drawn = texts(stage)
        for part in ("Vida", "espada", "ESC"):
            self.assertIn(part, drawn)

    def test_a_blocked_head_is_signalled(self):
        stage, _, _, inp = make_stage()
        climb_bot.target = None
        play(stage, inp, climb_bot, lambda: stage.session.in_arena)
        stage.react([("boss_protected", 320.0, 110.0)])
        self.assertIn("PROTEGIDA", texts(stage))

    def test_the_protected_message_stays_readable_for_about_a_second(self):
        stage, _, _, inp = make_stage()
        climb_bot.target = None
        play(stage, inp, climb_bot, lambda: stage.session.in_arena)
        inp.current_keys.clear()
        stage.react([("boss_protected", 300.0, 200.0)])
        for _ in range(48):  # 0.8 s
            frame(stage, inp)
        self.assertIn("PROTEGIDA", texts(stage))
        for _ in range(30):
            frame(stage, inp)
        self.assertNotIn("PROTEGIDA", texts(stage))

    def test_the_protected_message_goes_away_with_the_last_hand(self):
        stage, _, _, inp = make_stage()
        climb_bot.target = None
        play(stage, inp, climb_bot, lambda: stage.session.in_arena)
        stage.react([("boss_protected", 320.0, 110.0)])
        for hand in stage.session.boss.hands:
            hand.hp = 0
        self.assertNotIn("PROTEGIDA", texts(stage))

    def test_a_head_the_sword_cannot_reach_is_not_drawn_as_open(self):
        stage, _, _, inp = make_stage()
        climb_bot.target = None
        play(stage, inp, climb_bot, lambda: stage.session.in_arena)
        boss = stage.session.boss
        for hand in boss.hands:
            hand.hp = 0
        lower(boss.head)

        def gold_pixels():
            canvas = Canvas((640, 360), 2)
            stage.draw(canvas)
            left, top = int(boss.head.rect.left) * 2, int(boss.head.rect.top - stage.session.camera_y) * 2
            return sum(
                tuple(canvas.surface.get_at((x, y)))[:3] == (255, 216, 80)
                for x in range(left, left + boss.head.width * 2)
                for y in range(top, top + boss.head.height * 2)
            )

        self.assertGreater(gold_pixels(), 0)
        boss.head.connected = True  # its dive touched the player
        boss.head.begin("return", 60)
        self.assertEqual(gold_pixels(), 0)


if __name__ == "__main__":
    unittest.main()
