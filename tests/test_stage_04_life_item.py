"""Stage 4 life item behind the cracked wall (spec-010, task 010-02)."""
import random
import unittest
from unittest import mock
import pygame

from src.core.input_manager import InputManager
from src.states.game_state import GameState
from src.scenes.stage_04_castlevania.stage_04_scene import Stage04Castlevania
from src.scenes.stage_04_castlevania import stage_04_hud
from src.entities.stage_04_castlevania.stage_04_pickups import HeartPickup
from src.systems.stage_04_castlevania.stage_04_combat import shatter_secret_wall
from tests.helpers import init_headless_pygame, make_surface, press_keys

FLAG = "stage_04_life_item_collected"
DT = 1.0 / 60.0


class _SpySceneManager:
    def __init__(self):
        self.switches: list[str] = []

    def switch_to(self, stage_id: str, immediate: bool = False):
        self.switches.append(stage_id)


class TestStage04LifeItem(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        random.seed(7)
        self.state = GameState()
        self.manager = _SpySceneManager()
        self.inp = InputManager()
        self.stage = Stage04Castlevania(self.manager, self.state, self.inp)

    def _touch_item(self, stage=None):
        stage = stage or self.stage
        item = stage.level.life_item_rect
        stage.hitstop = 0
        stage.player.x = float(item.centerx)
        stage.player.y = float(item.bottom)
        stage.player.vx = stage.player.vy = 0.0
        stage.update(DT)

    def _collect(self):
        shatter_secret_wall(self.stage)
        self._touch_item()

    def test_new_game_has_six_hp_and_item_not_collected(self):
        self.assertFalse(self.state.flags[FLAG])
        self.assertEqual(self.stage.player_max_hp, 6)
        self.assertEqual(self.stage.player_hp, 6)

    def test_item_cannot_be_taken_through_the_unbroken_wall(self):
        self._touch_item()
        self.assertFalse(self.state.flags[FLAG])

    def test_collecting_raises_max_to_eight_heals_and_warns(self):
        shatter_secret_wall(self.stage)
        self.stage.player_hp = 2
        self._touch_item()
        self.assertTrue(self.state.flags[FLAG])
        self.assertEqual(self.stage.player_max_hp, 8)
        self.assertEqual(self.stage.player_hp, 8)
        self.assertIn("VIDA MÁXIMA", self.stage.banner_text)
        self.assertEqual(self.state.player_max_hp, GameState.DEFAULT_MAX_HP)

    def test_collects_only_once(self):
        self._collect()
        self.stage.player_hp = 3
        self.stage.banner_text = ""
        self._touch_item()
        self.assertEqual(self.stage.player_hp, 3)
        self.assertEqual(self.stage.player_max_hp, 8)
        self.assertEqual(self.stage.banner_text, "")

    def test_dead_player_does_not_collect(self):
        shatter_secret_wall(self.stage)
        self.stage.is_dead = True
        self.stage.player_hp = 0
        self._touch_item()
        self.assertFalse(self.state.flags[FLAG])
        self.assertEqual(self.stage.player_hp, 0)

    def test_leaving_on_the_same_frame_does_not_collect(self):
        shatter_secret_wall(self.stage)
        press_keys(self.inp, pygame.K_ESCAPE)
        self._touch_item()
        self.assertEqual(self.manager.switches, ["lobby"])
        self.assertFalse(self.state.flags[FLAG])

    def test_bonus_survives_respawn_full_restart_and_reentry(self):
        self._collect()
        self.stage.is_dead = True
        self.stage.player_hp = 0
        self.stage._respawn_at_checkpoint()
        self.assertEqual(self.stage.player_hp, 8)
        self.assertTrue(self.stage.secret_wall_broken)

        self.stage._reset_full_stage()
        self.assertEqual(self.stage.player_hp, 8)

        again = Stage04Castlevania(self.manager, self.state, self.inp)
        again.enter("lobby")
        self.assertEqual((again.player_hp, again.player_max_hp), (8, 8))
        # The wall breaks as before, but nothing is left behind it
        self.assertFalse(again.secret_wall_broken)
        shatter_secret_wall(again)
        again.banner_text = ""
        again.player_hp = 5
        self._touch_item(again)
        self.assertEqual(again.player_hp, 5)
        self.assertNotIn("VIDA MÁXIMA", again.banner_text)

    def test_wall_broken_without_collecting_keeps_item_available_after_restart(self):
        shatter_secret_wall(self.stage)
        self.stage._reset_full_stage()
        self.assertEqual(self.stage.player_hp, 6)
        self._collect()
        self.assertEqual(self.stage.player_hp, 8)

    def test_hearts_and_checkpoints_use_the_new_maximum(self):
        self._collect()
        for start, expected in ((7, 8), (8, 8)):
            self.stage.player_hp = start
            self.stage.hitstop = 0
            self.stage.hearts = [HeartPickup(self.stage.player.x, self.stage.player.y)]
            self.stage.update(DT)
            self.assertEqual(self.stage.player_hp, expected)

        checkpoint = self.stage.level.checkpoints[0]
        self.stage.player_hp = 1
        self.stage.hitstop = 0
        self.stage.player.x, self.stage.player.y = float(checkpoint.pixel_x), float(checkpoint.pixel_y)
        self.stage.update(DT)
        self.assertEqual(self.stage.player_hp, 8)

    def test_item_is_drawn_only_while_available(self):
        surface = make_surface()
        with mock.patch(
            "src.scenes.stage_04_castlevania.stage_04_renderer.draw_life_item"
        ) as draw_item:
            self.stage.draw(surface)
            draw_item.assert_not_called()
            shatter_secret_wall(self.stage)
            self.stage.draw(surface)
            draw_item.assert_called_once()
            draw_item.reset_mock()
            self.state.flags[FLAG] = True
            self.stage.draw(surface)
            draw_item.assert_not_called()

    def test_hud_shows_eight_segments_without_covering_the_state_label(self):
        self.state.flags[FLAG] = True
        self.stage.enter("lobby")
        self.stage.double_jump_collected = True
        with mock.patch.object(stage_04_hud.gfx, "rect", wraps=stage_04_hud.gfx.rect) as rect, \
             mock.patch.object(stage_04_hud.TextRenderer, "draw_text") as text, \
             mock.patch.object(stage_04_hud.TextRenderer, "draw_panel") as panel:
            stage_04_hud.draw_hud(make_surface(), self.stage)

        segments = [c.args[2] for c in rect.call_args_list if c.args[2][2:] == (13, 12) and "width" not in c.kwargs]
        self.assertEqual(len(segments), 8)
        labels = {c.args[1]: c.args[2] for c in text.call_args_list}
        label_x = labels[self.stage.player.state_label]
        self.assertGreaterEqual(label_x, segments[-1][0] + 13)
        vitality, double_jump = panel.call_args_list[0].args[1], panel.call_args_list[1].args[1]
        widest = stage_04_hud.TextRenderer.measure("WALL-SLIDE", 11)[0]
        self.assertLessEqual(label_x + widest, vitality.right)
        self.assertFalse(vitality.colliderect(double_jump))


if __name__ == "__main__":
    unittest.main()
