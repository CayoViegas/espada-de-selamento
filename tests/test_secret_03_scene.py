"""Headless tests for the Secret 3 scene, drawing and lobby wiring (spec-009)."""
import unittest
from unittest import mock

import pygame

from tests.helpers import init_headless_pygame, key_down, key_up
from src.entities.secret_03_tower import Commands
from tests.test_secret_03_boss import FLOOR, arena, boss_bot, double_blow, lower, swing_at
from tests.test_secret_03_climb import bot as climb_bot

from src.core.input_manager import InputManager
from src.core.scene_manager import SceneManager
from src.entities.secret_03_tower.secret_03_boss import (
    DESTROYED, HAND_HOMES, HOMING, REVIVING, STRAIGHT, Shot,
)
from src.scenes.secret_03_tower import secret_03_boss_renderer as boss_art
from src.scenes.lobby.lobby_stage import LobbyStage
from src.scenes.secret_03_tower.secret_03_scene import Secret03Tower
from src.shared.render import Canvas
from src.shared.ui.text_renderer import TextRenderer
from src.states.game_state import GameState
from src.systems.secret_03_tower import DT
from src.systems.secret_03_tower.secret_03_boss_fight import (
    LASER_AIM, LASER_LOCK, REVIVE_WARNING, SHOT_WARNING,
)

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
        self.assertIn("Cabeça", texts(stage))
        self.assertNotIn("protegida", texts(stage))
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

    def test_dying_on_the_step_of_the_last_blow_collects_no_seal(self):
        stage, _, state, _ = make_stage()
        stage.session = arena()
        double_blow(stage.session)
        stage.react(stage.session.events)
        self.assertFalse(stage.session.victory)
        self.assertEqual(state.collected_seals, set())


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


def pixels(stage, color, rect):
    """Physical pixels of exactly `color` inside the logical `rect`."""
    canvas = Canvas((640, 360), 2)
    stage.draw(canvas)
    left, top, width, height = (int(v) * 2 for v in rect)
    return sum(
        tuple(canvas.surface.get_at((x, y)))[:3] == color
        for x in range(left, left + width)
        for y in range(top, top + height)
    )


class TestBossFightArt(unittest.TestCase):
    def setUp(self):
        self.stage, _, _, self.inp = make_stage()
        self.stage.session = arena()
        self.boss = self.stage.session.boss

    def fell(self, index, phase, steps):
        hand = self.boss.hands[index]
        hand.hp = 0
        hand.x, hand.y = HAND_HOMES[index][1:]
        hand.begin(phase, steps)
        return hand

    def test_each_shot_kind_has_its_own_look_on_its_rect(self):
        for kind, own, other in (
            (STRAIGHT, boss_art.STRAIGHT_SHOT, boss_art.HOMING_SHOT),
            (HOMING, boss_art.HOMING_SHOT, boss_art.STRAIGHT_SHOT),
        ):
            shot = Shot(kind, 250.0, 220.0, 0.8, 0.4, 0, 100)
            self.boss.shots[:] = [shot]
            with self.subTest(kind=kind):
                # Most of the 12x12 rect is painted, and not with the other colour.
                self.assertGreater(pixels(self.stage, own, shot.rect), 150)
                self.assertEqual(pixels(self.stage, other, shot.rect), 0)

    def test_the_charge_shows_its_kind_and_homing_marks_the_player(self):
        body = self.stage.session.player.hitbox
        around = body.inflate(36, 20)
        mouth = pygame.FRect(0, 0, 40, 40)
        mouth.center = self.boss.shot_origin
        for kind, color in ((STRAIGHT, boss_art.STRAIGHT_SHOT), (HOMING, boss_art.HOMING_SHOT)):
            self.boss.charge, self.boss.charge_steps = kind, SHOT_WARNING // 3
            with self.subTest(kind=kind):
                self.assertGreater(pixels(self.stage, color, mouth), 40)
                self.assertEqual(pixels(self.stage, color, around) > 0, kind == HOMING)
        self.boss.charge_steps = SHOT_WARNING  # on hold: nothing is about to fire
        self.assertEqual(pixels(self.stage, boss_art.HOMING_SHOT, around), 0)
        self.assertLess(pixels(self.stage, boss_art.HOMING_SHOT, mouth), 200)

    def test_a_reviving_hand_is_announced_and_its_bar_fills(self):
        bar = (183, 5, 42, 10)  # the left hand, in the HUD
        hand = self.fell(0, DESTROYED, 500)
        rubble = (hand.x - 30, FLOOR - 12, 60, 12)
        self.assertGreater(pixels(self.stage, boss_art.RUBBLE, rubble), 0)
        self.assertNotIn("VOLTANDO", texts(self.stage))
        self.assertEqual(pixels(self.stage, boss_art.REVIVE, bar), 0)
        hand.begin(REVIVING, REVIVE_WARNING // 2)
        self.assertIn("VOLTANDO", texts(self.stage))
        self.assertEqual(pixels(self.stage, boss_art.RUBBLE, rubble), 0)
        self.assertEqual(pixels(self.stage, boss_art.REVIVE, bar), 3 * 12 * 20)
        self.stage.react([("hand_revived", hand.x, hand.y)])
        self.assertIn("A mão voltou", texts(self.stage))

    def test_nothing_says_the_head_is_guarded_by_the_hands(self):
        head = self.boss.head
        self.assertEqual(pixels(self.stage, (100, 225, 255), head.rect.inflate(30, 30)), 0)
        lower(head)
        self.boss._wait = 10**9
        swing_at(self.stage.session, head)
        self.stage.react(self.stage.session.events)
        drawn = texts(self.stage).lower()
        for index in (0, 1):
            hand = self.fell(index, DESTROYED, 500)
            self.stage.react([("hand_destroyed", hand.x, hand.y)])
            drawn += texts(self.stage).lower()
        self.stage.react([("hand_revived", 150.0, 160.0)])
        drawn += texts(self.stage).lower()
        for word in ("protegida", "exposta", "derrote", "falta"):
            self.assertNotIn(word, drawn)

    def test_a_victory_with_hands_standing_brings_the_whole_colossus_down(self):
        head = self.boss.head
        head.hp = 1
        lower(head)
        swing_at(self.stage.session, head)
        self.stage.react(self.stage.session.events)
        self.assertTrue(self.stage.session.victory)
        self.assertEqual(self.stage.game_state.collected_seals, {"secret_03"})
        with mock.patch.object(boss_art, "draw_rubble") as rubble, mock.patch.object(
            boss_art, "draw_hand"
        ) as fist:
            self.assertIn("O COLOSSO DA TORRE CAIU!", texts(self.stage))
        self.assertEqual(rubble.call_count, 3)  # the head and both fists
        fist.assert_not_called()

    def test_the_laser_aim_lock_and_ray_look_different(self):
        hand = self.fell(1, DESTROYED, 10**9)
        hand = self.boss.hands[0]
        session = self.stage.session
        session.player.x = 420.0
        self.boss._shot_timer = 10**9
        self.boss._wait, self.boss._turn = 1, 0
        session.step(Commands())
        self.assertEqual(hand.attack, "laser")
        painted, words = {}, {}
        for phase, steps in (("warn", LASER_AIM - 1), ("lock", 2), ("strike", LASER_LOCK)):
            for _ in range(steps):
                session.invulnerable_steps = 10
                session.step(Commands())
            self.assertEqual(hand.phase, phase)
            (x0, y0), (x1, y1) = self.boss.beam()
            stretch = pygame.FRect(0, 0, 40, 40)
            stretch.center = x0 + (x1 - x0) * 0.6, y0 + (y1 - y0) * 0.6
            painted[phase] = pixels(self.stage, boss_art.LASER, stretch)
            words[phase] = texts(self.stage)
        self.assertGreater(painted["warn"], 0)
        self.assertGreater(painted["lock"], 2 * painted["warn"])
        self.assertGreater(painted["strike"], 2 * painted["lock"])
        self.assertEqual([("TRAVOU!" in words[p]) for p in words], [False, True, False])
        self.assertNotIn("PULE!", words["warn"])

    def test_the_hand_bar_has_as_many_cells_as_the_hand_has_health(self):
        bar = (183, 5, 42, 10)  # the left hand, in the HUD
        hand = self.boss.hands[0]
        for full in (6, 3, 1):
            hand.hp = hand.max_hp = full
            with self.subTest(full=full):
                self.assertEqual(pixels(self.stage, (175, 190, 205), bar), full * 12 * 20)
                self.assertEqual(pixels(self.stage, (52, 46, 62), bar), 0)
        self.fell(0, REVIVING, REVIVE_WARNING // 3)
        hand.max_hp = 3
        self.assertEqual(pixels(self.stage, boss_art.REVIVE, bar), 2 * 12 * 20)
        self.assertEqual(pixels(self.stage, (52, 46, 62), bar), 12 * 20)

    def test_a_shot_that_ends_leaves_a_burst(self):
        session = self.stage.session
        destroyed = [("shot_destroyed", 100.0, 100.0)]
        self.stage.react(destroyed)
        self.assertTrue(self.stage.particles.particles)
        self.stage.particles.particles.clear()
        self.boss.shots[:] = [Shot(STRAIGHT, 400.0, FLOOR - 7.0, 0.0, 1.4, 0, 100)]
        frame(self.stage, self.inp, dt=DT)
        self.assertEqual(session.boss.shots, [])
        self.assertTrue(self.stage.particles.particles)


if __name__ == "__main__":
    unittest.main()
