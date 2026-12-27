"""Headless smoke and regression tests for Stage 05 (Forest Hill Arena — Action-Pong Boss)."""
import ast
import importlib
import math
from pathlib import Path
import random
import unittest
import pygame

from src.shared.render import Canvas
from src.core.input_manager import InputManager
from src.core.scene_manager import SceneManager
from src.entities.stage_05_pong.stage_05_boss import ShadowDragon
from src.entities.stage_05_pong.stage_05_projectiles import (
    DragonSpawn,
    FloatingCallout,
    PongOrb,
    ShadowBolt,
    VerticalAfterimage,
)
from src.scenes.stage_05_pong.stage_05_boss_renderer import draw_boss_hud, draw_shadow_dragon
from src.scenes.stage_05_pong.stage_05_scene import Stage05Pong
from src.shared.fx.effects import ParticleEmitter
from src.states.game_state import GameState
from tests.helpers import (
    clear_frame_keys,
    init_headless_pygame,
    make_surface,
    press_keys,
    release_keys,
    step_stage,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _create_stage_05() -> tuple[Stage05Pong, SceneManager, GameState, InputManager]:
    """Builds a headless Stage05Pong wired to real GameState, InputManager, and SceneManager."""
    init_headless_pygame()
    game_state = GameState()
    input_manager = InputManager()
    scene_manager = SceneManager(game_state, input_manager)

    class _LobbyStub:
        def __init__(self, sm, gs, im):
            self.entered_from = None

        def enter(self, prev=None):
            self.entered_from = prev

        def exit(self):
            pass

        def handle_event(self, event):
            pass

        def update(self, dt):
            pass

        def draw(self, surface):
            pass

    scene_manager.register_stage("lobby", _LobbyStub)
    scene_manager.register_stage("stage_05", Stage05Pong)
    scene_manager.switch_to("stage_05", immediate=True)
    return scene_manager.current_stage, scene_manager, game_state, input_manager


class TestStage05Lifecycle(unittest.TestCase):
    def setUp(self):
        random.seed(105)
        self.stage, self.scene_manager, self.game_state, self.input_manager = _create_stage_05()

    def test_smoke_lifecycle_enter_events_update_draw(self):
        surface = make_surface()
        self.stage.enter("lobby")
        self.stage.handle_event(pygame.event.Event(pygame.NOEVENT))
        step_stage(self.stage, dt=1.0 / 60.0, ticks=20)
        self.stage.draw(surface)

        self.assertEqual(self.stage.hero_hp, Stage05Pong.HERO_MAX_HP)
        self.assertEqual(self.stage.city_hp, Stage05Pong.CITY_MAX_HP)
        self.assertEqual(self.stage.dragon.hp, ShadowDragon.MAX_HP)
        self.assertFalse(self.stage.is_dead)

    def test_menu_shortcut_switches_to_lobby(self):
        press_keys(self.input_manager, pygame.K_ESCAPE)
        self.stage.update(1.0 / 60.0)
        self.assertEqual(self.scene_manager.transition_state, SceneManager.STATE_FADING_OUT)
        self.assertEqual(self.scene_manager.target_stage_id, "lobby")

    def test_reset_shortcut_restores_stage_state(self):
        self.stage.hero_hp = 1
        self.stage.city_hp = 2
        self.stage.dragon.hp = 10
        self.stage.is_dead = True
        self.stage.deflect_count = 7
        self.stage.seal_spawned = True

        press_keys(self.input_manager, pygame.K_r)
        self.stage.update(1.0 / 60.0)

        self.assertEqual(self.stage.hero_hp, Stage05Pong.HERO_MAX_HP)
        self.assertEqual(self.stage.city_hp, Stage05Pong.CITY_MAX_HP)
        self.assertEqual(self.stage.dragon.hp, ShadowDragon.MAX_HP)
        self.assertEqual(self.stage.dragon.phase, 1)
        self.assertFalse(self.stage.is_dead)
        self.assertEqual(self.stage.deflect_count, 0)
        self.assertFalse(self.stage.seal_spawned)
        self.assertFalse(self.stage.seal_collected)

    def test_vertical_movement_dash_and_rail_clamping(self):
        start_y = self.stage.player_y
        press_keys(self.input_manager, pygame.K_UP)
        step_stage(self.stage, dt=1.0 / 60.0, ticks=5)
        self.assertLess(self.stage.player_y, start_y)

        # Trigger vertical dash downward
        release_keys(self.input_manager, pygame.K_UP)
        press_keys(self.input_manager, pygame.K_DOWN, pygame.K_z)
        self.stage.update(1.0 / 60.0)
        self.assertTrue(self.stage.is_dashing)
        clear_frame_keys(self.input_manager)
        step_stage(self.stage, dt=1.0 / 60.0, ticks=5)
        self.assertGreater(len(self.stage.afterimages), 0)

        # Clamp inside bottom rail
        step_stage(self.stage, dt=1.0 / 60.0, ticks=60)
        max_y = Stage05Pong.ARENA_BOTTOM - Stage05Pong.PADDLE_HEIGHT * 0.5 - 2.0
        self.assertAlmostEqual(self.stage.player_y, max_y, places=2)


class TestStage05PongOrbMechanics(unittest.TestCase):
    def setUp(self):
        random.seed(205)
        self.stage, self.scene_manager, self.game_state, self.input_manager = _create_stage_05()

    def test_orb_bounces_off_top_and_bottom_wind_rails(self):
        orb_top = PongOrb(300.0, Stage05Pong.ARENA_TOP + 2.0, -math.pi * 0.75, speed=240.0)
        orb_top.update(1.0 / 60.0, Stage05Pong.ARENA_TOP, Stage05Pong.ARENA_BOTTOM, self.stage.particles)
        self.assertGreater(orb_top.vy, 0.0)
        self.assertGreaterEqual(orb_top.y, Stage05Pong.ARENA_TOP + PongOrb.RADIUS)

        orb_bot = PongOrb(300.0, Stage05Pong.ARENA_BOTTOM - 2.0, math.pi * 0.75, speed=240.0)
        orb_bot.update(1.0 / 60.0, Stage05Pong.ARENA_TOP, Stage05Pong.ARENA_BOTTOM, self.stage.particles)
        self.assertLess(orb_bot.vy, 0.0)
        self.assertLessEqual(orb_bot.y, Stage05Pong.ARENA_BOTTOM - PongOrb.RADIUS)

    def test_orb_phase_2_3_curve_bends_incoming_trajectory_and_clears_on_deflect(self):
        orb = PongOrb(350.0, 190.0, math.pi, speed=260.0, curve_rate=0.80)
        self.assertTrue(orb.is_curved)
        initial_vy = orb.vy
        orb.update(0.1, Stage05Pong.ARENA_TOP, Stage05Pong.ARENA_BOTTOM, self.stage.particles)
        self.assertNotAlmostEqual(orb.vy, initial_vy, places=3)
        self.assertLess(orb.vx, 0.0)

        # Deflecting right purifies curve spin
        orb.deflect_right(0.0, is_smash=False)
        self.assertTrue(orb.is_reflected)
        self.assertFalse(orb.is_curved)
        self.assertEqual(orb.curve_rate, 0.0)
        self.assertGreater(orb.vx, 0.0)

    def test_normal_paddle_deflect_sets_reflected_without_super_smash(self):
        orb = PongOrb(Stage05Pong.PLAYER_X + 6.0, self.stage.player_y, math.pi, speed=240.0)
        self.stage.orbs.append(orb)
        self.stage.update(1.0 / 60.0)

        self.assertTrue(orb.is_reflected)
        self.assertFalse(orb.is_super_smashed)
        self.assertGreater(orb.vx, 0.0)
        self.assertEqual(self.stage.deflect_count, 1)
        self.assertEqual(self.stage.smash_count, 0)

    def test_super_smash_deflect_sets_super_smashed_and_boosts_speed(self):
        press_keys(self.input_manager, pygame.K_x)
        orb = PongOrb(Stage05Pong.PLAYER_X + 12.0, self.stage.player_y, math.pi, speed=240.0)
        self.stage.orbs.append(orb)
        self.stage.update(1.0 / 60.0)

        self.assertTrue(self.stage.is_smashing)
        self.assertTrue(orb.is_reflected)
        self.assertTrue(orb.is_super_smashed)
        self.assertGreater(orb.speed, 240.0)
        self.assertEqual(self.stage.deflect_count, 1)
        self.assertEqual(self.stage.smash_count, 1)


class TestStage05ShadowDragonAndCombat(unittest.TestCase):
    def setUp(self):
        random.seed(305)
        self.stage, self.scene_manager, self.game_state, self.input_manager = _create_stage_05()

    def test_dragon_phase_scaling_thresholds_40_to_1(self):
        dragon = self.stage.dragon
        self.assertEqual(dragon.MAX_HP, 40)
        self.assertEqual(dragon.phase, 1)

        # Stay in Phase 1 at 28 HP
        dragon.hp = 29
        dragon.take_body_goal()  # -> 28 HP
        self.assertEqual(dragon.hp, 28)
        self.assertEqual(dragon.phase, 1)

        # Enter Phase 2 at 27 HP
        dragon.take_body_goal()  # -> 27 HP
        self.assertEqual(dragon.hp, 27)
        self.assertEqual(dragon.phase, 2)
        self.assertEqual(dragon.consume_phase_announcement(), 2)
        self.assertIsNone(dragon.consume_phase_announcement())

        # Stay in Phase 2 at 14 HP
        dragon.hp = 15
        dragon.take_body_goal()  # -> 14 HP
        self.assertEqual(dragon.hp, 14)
        self.assertEqual(dragon.phase, 2)

        # Enter Phase 3 at 13 HP
        dragon.take_body_goal()  # -> 13 HP
        self.assertEqual(dragon.hp, 13)
        self.assertEqual(dragon.phase, 3)
        self.assertEqual(dragon.consume_phase_announcement(), 3)

    def test_dragon_phase_3_emits_twin_bolts_and_combined_volleys(self):
        dragon = self.stage.dragon
        dragon.hp = 10
        dragon.phase = 3
        dragon.phase_roar_timer = 0.0

        dragon.charge_type = ShadowDragon.CHARGE_BOLT
        dragon.charge_timer = 0.01
        bolt_spawns = dragon.update(0.02, self.stage.player_y, [], self.stage.particles)
        self.assertEqual(len(bolt_spawns), 2)
        self.assertTrue(all(s.kind == "bolt" for s in bolt_spawns))

        dragon.charge_type = ShadowDragon.CHARGE_VOLLEY
        dragon.charge_timer = 0.01
        volley_spawns = dragon.update(0.02, self.stage.player_y, [], self.stage.particles)
        kinds = [s.kind for s in volley_spawns]
        self.assertIn("orb", kinds)
        self.assertIn("bolt", kinds)

    def test_normal_orb_hitting_dragon_head_is_deflected_back(self):
        dragon = self.stage.dragon
        start_hp = dragon.hp
        orb = PongOrb(dragon.HEAD_X - 10.0, dragon.head_y, 0.0, speed=260.0)
        orb.is_reflected = True
        orb.is_super_smashed = False
        self.stage.orbs.append(orb)

        self.stage.update(1.0 / 60.0)

        self.assertEqual(dragon.hp, start_hp)
        self.assertFalse(orb.is_destroyed)
        self.assertFalse(orb.is_reflected)
        self.assertLess(orb.vx, 0.0)

    def test_super_smashed_orb_hitting_dragon_head_deals_critical_and_stuns(self):
        dragon = self.stage.dragon
        start_hp = dragon.hp
        orb = PongOrb(dragon.HEAD_X - 10.0, dragon.head_y, 0.0, speed=360.0)
        orb.is_reflected = True
        orb.is_super_smashed = True
        self.stage.orbs.append(orb)

        self.stage.update(1.0 / 60.0)

        self.assertEqual(dragon.hp, start_hp - ShadowDragon.HEAD_CRIT_DAMAGE)
        self.assertGreater(dragon.head_stun_timer, 0.0)
        self.assertTrue(orb.is_destroyed)
        self.assertEqual(self.stage.head_crit_count, 1)

    def test_reflected_orb_past_head_scores_body_goal_damage(self):
        dragon = self.stage.dragon
        dragon.head_y = Stage05Pong.ARENA_TOP + 40.0
        start_hp = dragon.hp
        orb = PongOrb(dragon.BODY_GOAL_X - 4.0, Stage05Pong.ARENA_BOTTOM - 40.0, 0.0, speed=320.0)
        orb.is_reflected = True
        self.stage.orbs.append(orb)

        self.stage.update(1.0 / 60.0)

        self.assertEqual(dragon.hp, start_hp - ShadowDragon.BODY_GOAL_DAMAGE)
        self.assertTrue(orb.is_destroyed)
        self.assertEqual(self.stage.body_goal_count, 1)

    def test_shadow_bolt_unsmashed_hit_hurts_hero(self):
        start_hero_hp = self.stage.hero_hp
        bolt = ShadowBolt(Stage05Pong.PLAYER_X + 6.0, self.stage.player_y, math.pi, speed=240.0)
        self.stage.shadow_bolts.append(bolt)

        self.stage.update(1.0 / 60.0)

        self.assertEqual(self.stage.hero_hp, start_hero_hp - 1)
        self.assertGreater(self.stage.hero_invuln_timer, 0.0)
        self.assertTrue(bolt.is_destroyed)

    def test_shadow_bolt_counter_smash_reflects_golden_spear_and_crits_head(self):
        press_keys(self.input_manager, pygame.K_SPACE)
        bolt = ShadowBolt(Stage05Pong.PLAYER_X + 12.0, self.stage.player_y, math.pi, speed=240.0)
        self.stage.shadow_bolts.append(bolt)

        self.stage.update(1.0 / 60.0)

        self.assertTrue(bolt.is_reflected)
        self.assertTrue(bolt.is_super_smashed)
        self.assertGreater(bolt.vx, 0.0)
        self.assertEqual(self.stage.hero_hp, Stage05Pong.HERO_MAX_HP)

        # Advance reflected golden spear directly into Dragon's head for -3 HP critical
        self.stage.hitstop = 0
        clear_frame_keys(self.input_manager)
        bolt.x = self.stage.dragon.HEAD_X - 8.0
        bolt.y = self.stage.dragon.head_y
        start_hp = self.stage.dragon.hp
        self.stage.update(1.0 / 60.0)

        self.assertEqual(self.stage.dragon.hp, start_hp - ShadowDragon.HEAD_CRIT_DAMAGE)
        self.assertGreater(self.stage.dragon.head_stun_timer, 0.0)
        self.assertTrue(bolt.is_destroyed)

    def test_counter_smashed_bolt_past_head_scores_body_goal(self):
        dragon = self.stage.dragon
        dragon.head_y = Stage05Pong.ARENA_TOP + 40.0
        start_hp = dragon.hp
        bolt = ShadowBolt(dragon.BODY_GOAL_X - 4.0, Stage05Pong.ARENA_BOTTOM - 40.0, 0.0, speed=340.0)
        bolt.deflect_right_smash(0.0)
        self.stage.shadow_bolts.append(bolt)

        self.stage.update(1.0 / 60.0)

        self.assertEqual(dragon.hp, start_hp - ShadowDragon.BODY_GOAL_DAMAGE)
        self.assertTrue(bolt.is_destroyed)
        self.assertEqual(self.stage.body_goal_count, 1)

    def test_dodged_shadow_bolt_dissipates_at_city_barrier_without_city_damage(self):
        start_city_hp = self.stage.city_hp
        bolt = ShadowBolt(Stage05Pong.CITY_WALL_X + 2.0, Stage05Pong.ARENA_TOP + 20.0, math.pi, speed=240.0)
        self.stage.shadow_bolts.append(bolt)

        self.stage.update(1.0 / 60.0)

        self.assertTrue(bolt.is_destroyed)
        self.assertEqual(self.stage.city_hp, start_city_hp)
        self.assertFalse(self.stage.is_dead)

    def test_missed_orb_damages_city_and_triggers_game_over_at_zero(self):
        self.stage.city_hp = 2
        orb1 = PongOrb(Stage05Pong.CITY_WALL_X + 2.0, Stage05Pong.ARENA_TOP + 20.0, math.pi, speed=240.0)
        self.stage.orbs.append(orb1)
        self.stage.update(1.0 / 60.0)

        self.assertEqual(self.stage.city_hp, 1)
        self.assertFalse(self.stage.is_dead)

        orb2 = PongOrb(Stage05Pong.CITY_WALL_X + 2.0, Stage05Pong.ARENA_TOP + 20.0, math.pi, speed=240.0)
        self.stage.orbs.append(orb2)
        self.stage.update(1.0 / 60.0)

        self.assertEqual(self.stage.city_hp, 0)
        self.assertTrue(self.stage.is_dead)
        self.assertIn("CIDADE", self.stage.fail_reason)

        # Game over overlay renders cleanly
        surface = make_surface()
        self.stage.draw(surface)

    def test_hero_hp_zero_triggers_game_over(self):
        self.stage.hero_hp = 1
        self.stage.hero_invuln_timer = 0.0
        bolt = ShadowBolt(Stage05Pong.PLAYER_X + 4.0, self.stage.player_y, math.pi, speed=240.0)
        self.stage.shadow_bolts.append(bolt)

        self.stage.update(1.0 / 60.0)

        self.assertEqual(self.stage.hero_hp, 0)
        self.assertTrue(self.stage.is_dead)
        self.assertIn("HERÓI", self.stage.fail_reason)

    def test_defeating_dragon_spawns_fifth_seal_and_collecting_unlocks_stage_06(self):
        surface = make_surface()
        dragon = self.stage.dragon
        dragon.hp = 3
        orb = PongOrb(dragon.HEAD_X - 8.0, dragon.head_y, 0.0, speed=360.0)
        orb.is_reflected = True
        orb.is_super_smashed = True
        self.stage.orbs.append(orb)

        self.stage.update(1.0 / 60.0)

        self.assertTrue(dragon.is_defeated)
        self.assertTrue(self.stage.seal_spawned)
        self.assertFalse(self.stage.seal_collected)
        self.assertEqual(len(self.stage.orbs), 0)
        self.assertEqual(len(self.stage.shadow_bolts), 0)

        # Render with 5th seal gliding
        self.stage.draw(surface)

        # Let hitstop expire and glide seal into hero's paddle
        self.stage.hitstop = 0
        self.stage.player_y = (Stage05Pong.ARENA_TOP + Stage05Pong.ARENA_BOTTOM) * 0.5
        step_stage(self.stage, dt=1.0 / 60.0, ticks=220)

        self.assertTrue(self.stage.seal_collected)
        self.assertIn("stage_05", self.game_state.collected_seals)
        self.assertTrue(self.game_state.flags["stage_05_cleared"])
        self.assertIn("stage_06", self.game_state.unlocked_stages)

        # Victory screen renders cleanly and RETURN switches back to lobby
        self.stage.draw(surface)
        press_keys(self.input_manager, pygame.K_RETURN)
        self.stage.update(1.0 / 60.0)
        self.assertEqual(self.scene_manager.target_stage_id, "lobby")

    def test_phase_banner_and_dragon_spawns_render_and_execute_cleanly(self):
        surface = make_surface()
        dragon = self.stage.dragon
        dragon.hp = 28
        dragon.take_body_goal()
        self.stage.shadow_bolts.append(ShadowBolt(300.0, 180.0, math.pi, speed=220.0))
        self.stage.update(1.0 / 60.0)

        self.assertEqual(dragon.phase, 2)
        self.assertGreater(self.stage.phase_banner_timer, 0.0)
        self.assertEqual(len(self.stage.shadow_bolts), 0)
        self.stage.draw(surface)

        # Step through Phase 2 updates to verify dragon firing and rendering
        dragon.phase_roar_timer = 0.0
        step_stage(self.stage, dt=1.0 / 60.0, ticks=90)
        self.stage.draw(surface)


class TestStage05ModularDecomposition(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_decomposed_modules_import_cleanly_and_legacy_boss_file_removed(self):
        for mod_name in (
            "src.entities.stage_05_pong",
            "src.entities.stage_05_pong.stage_05_projectiles",
            "src.entities.stage_05_pong.stage_05_boss",
            "src.systems.stage_05_pong",
            "src.systems.stage_05_pong.stage_05_rally_system",
            "src.scenes.stage_05_pong",
            "src.scenes.stage_05_pong.stage_05_boss_renderer",
            "src.scenes.stage_05_pong.stage_05_renderer",
            "src.scenes.stage_05_pong.stage_05_hud",
            "src.scenes.stage_05_pong.stage_05_scene",
        ):
            mod = importlib.import_module(mod_name)
            self.assertIsNotNone(mod)

        legacy_boss = REPO_ROOT / "src" / "scenes" / "stage_05_pong" / "boss_shadow_dragon.py"
        self.assertFalse(legacy_boss.exists(), "Legacy boss_shadow_dragon.py should be removed after migration.")

    def test_stage_05_imports_respect_acyclic_layer_boundaries(self):
        def _imported_modules(rel_path: str) -> list[str]:
            tree = ast.parse((REPO_ROOT / rel_path).read_text(encoding="utf-8"))
            mods: list[str] = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    mods.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    mods.append(node.module)
            return mods

        for entity_file in (
            "src/entities/stage_05_pong/stage_05_projectiles.py",
            "src/entities/stage_05_pong/stage_05_boss.py",
        ):
            for mod in _imported_modules(entity_file):
                self.assertFalse(mod.startswith("src.systems."), f"{entity_file} must not import {mod}")
                self.assertFalse(mod.startswith("src.scenes."), f"{entity_file} must not import {mod}")

        for mod in _imported_modules("src/systems/stage_05_pong/stage_05_rally_system.py"):
            self.assertFalse(mod.startswith("src.scenes."), f"rally system must not import {mod}")

        for renderer_file in (
            "src/scenes/stage_05_pong/stage_05_boss_renderer.py",
            "src/scenes/stage_05_pong/stage_05_renderer.py",
            "src/scenes/stage_05_pong/stage_05_hud.py",
        ):
            for mod in _imported_modules(renderer_file):
                self.assertNotEqual(mod, "src.scenes.stage_05_pong.stage_05_scene")

    def test_entities_and_renderers_work_independently_in_headless_mode(self):
        surface = make_surface()
        particles = ParticleEmitter()
        dragon = ShadowDragon(Stage05Pong.ARENA_TOP, Stage05Pong.ARENA_BOTTOM)
        spawn = DragonSpawn("orb", 500.0, 180.0, math.pi, 240.0, 0.5)
        orb = PongOrb(spawn.x, spawn.y, spawn.angle_rad, speed=spawn.speed, curve_rate=spawn.curve_rate)
        bolt = ShadowBolt(480.0, 200.0, math.pi)
        afterimage = VerticalAfterimage(114.0, 180.0, 0.1, 0.14)
        callout = FloatingCallout(320.0, 120.0, "TEST", (255, 255, 255), 0.5)

        orb.update(1.0 / 60.0, Stage05Pong.ARENA_TOP, Stage05Pong.ARENA_BOTTOM, particles)
        bolt.update(1.0 / 60.0, Stage05Pong.ARENA_TOP, Stage05Pong.ARENA_BOTTOM, particles)
        orb.draw(surface)
        bolt.draw(surface)
        draw_shadow_dragon(surface, dragon, 0, 0)
        draw_boss_hud(surface, dragon)
        self.assertEqual(afterimage.x, 114.0)
        self.assertEqual(callout.text, "TEST")


class TestStage05CanvasRendering(unittest.TestCase):
    def test_draw_all_states_on_scale_2_canvas(self):
        random.seed(105)
        stage, _, _, _ = _create_stage_05()
        canvas = Canvas((640, 360), 2)
        step_stage(stage, dt=1.0 / 60.0, ticks=30)
        stage.draw(canvas)
        stage.orbs.append(PongOrb(320.0, 180.0, 0.3))
        stage.shadow_bolts.append(ShadowBolt(300.0, 120.0, 3.0))
        stage.particles.burst(320.0, 180.0)
        step_stage(stage, dt=1.0 / 60.0, ticks=5)
        stage.draw(canvas)
        stage.dragon.hp, stage.dragon.is_defeated = 0, True
        stage.seal_spawned = True
        stage.draw(canvas)
        stage.seal_collected = True
        stage.draw(canvas)
        stage.is_dead = True
        stage.draw(canvas)


if __name__ == "__main__":
    unittest.main()
