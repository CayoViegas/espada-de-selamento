"""Unit and headless smoke tests for src/ layout, core services, and Engine."""
from contextlib import redirect_stdout
import importlib
import io
from pathlib import Path
import unittest
import pygame

from tests.helpers import (
    clear_frame_keys,
    init_headless_pygame,
    key_down,
    key_up,
    make_surface,
    press_keys,
    release_keys,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


class _StubStage:
    """Minimal BaseStage-compatible stub for testing SceneManager lifecycle."""

    def __init__(self, scene_manager, game_state, input_manager):
        self.scene_manager = scene_manager
        self.game_state = game_state
        self.input_manager = input_manager
        self.entered_from: list[str | None] = []
        self.exited_count = 0
        self.events_received: list[pygame.event.Event] = []
        self.update_dts: list[float] = []
        self.draw_calls = 0

    def enter(self, previous_stage_id: str | None = None):
        self.entered_from.append(previous_stage_id)

    def exit(self):
        self.exited_count += 1

    def handle_event(self, event: pygame.event.Event):
        self.events_received.append(event)

    def update(self, dt: float):
        self.update_dts.append(dt)

    def draw(self, surface: pygame.Surface):
        self.draw_calls += 1


class TestRepositoryStructure(unittest.TestCase):
    def test_assets_directory_exists_with_gitkeep_and_no_media(self):
        assets_dir = REPO_ROOT / "assets"
        gitkeep = assets_dir / ".gitkeep"
        self.assertTrue(assets_dir.is_dir())
        self.assertTrue(gitkeep.is_file())
        entries = sorted(p.name for p in assets_dir.iterdir())
        self.assertEqual(entries, [".gitkeep"])

    def test_legacy_root_packages_are_removed(self):
        for legacy_dir in ("core", "shared", "stages"):
            self.assertFalse(
                (REPO_ROOT / legacy_dir).exists(),
                f"Legacy root directory '{legacy_dir}/' should be removed.",
            )

    def test_src_top_level_packages_import_cleanly(self):
        for module_name in (
            "src",
            "src.core",
            "src.core.base_stage",
            "src.core.constants",
            "src.core.engine",
            "src.core.input_manager",
            "src.core.scene_manager",
            "src.states",
            "src.states.game_state",
            "src.shared",
            "src.shared.fx",
            "src.shared.fx.effects",
            "src.shared.ui",
            "src.shared.ui.text_renderer",
            "src.entities",
            "src.systems",
            "src.scenes",
        ):
            mod = importlib.import_module(module_name)
            self.assertIsNotNone(mod)

    def test_main_entrypoint_imports_src_engine(self):
        import main as main_module
        from src.core.engine import Engine

        self.assertIs(main_module.Engine, Engine)


class TestGameState(unittest.TestCase):
    def test_defaults_and_idempotent_seal_collection(self):
        from src.states.game_state import GameState

        state = GameState()
        self.assertEqual(state.DEFAULT_MAX_HP, 6)
        self.assertEqual(state.TOTAL_SEALS, 10)
        self.assertEqual(state.player_max_hp, 6)
        self.assertEqual(state.player_hp, 6)
        self.assertEqual(state.seals_collected, 0)
        self.assertEqual(state.last_stage_id, "lobby")
        self.assertIn("stage_01", state.unlocked_stages)
        self.assertFalse(state.flags["secret_02_unlocked"])

        state.collect_seal("stage_01")
        state.collect_seal("stage_01")
        self.assertEqual(state.seals_collected, 1)
        self.assertTrue(state.flags["stage_01_cleared"])

        state.collect_seal("stage_02")
        self.assertEqual(state.seals_collected, 2)
        self.assertTrue(state.flags["stage_02_cleared"])

    def test_collecting_all_ten_playable_seals_reaches_total_seals(self):
        from src.states.game_state import GameState

        state = GameState()
        all_ten_stages = (
            "stage_01",
            "stage_02",
            "stage_03",
            "stage_04",
            "stage_05",
            "stage_06",
            "stage_07",
            "secret_01",
            "secret_02",
            "secret_03",
        )
        for stage_id in all_ten_stages:
            state.collect_seal(stage_id)

        self.assertEqual(state.seals_collected, 10)
        self.assertEqual(state.seals_collected, state.TOTAL_SEALS)
        for stage_id in all_ten_stages:
            self.assertTrue(state.flags[f"{stage_id}_cleared"])

    def test_reset_for_stage_restores_hp(self):
        from src.states.game_state import GameState

        state = GameState()
        state.player_hp = 2
        state.reset_for_stage()
        self.assertEqual(state.player_hp, state.player_max_hp)


class TestInputManager(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_pressed_held_and_released_transitions(self):
        from src.core.input_manager import InputManager

        inp = InputManager()
        self.assertFalse(inp.is_held("ATTACK"))
        self.assertFalse(inp.just_pressed("ATTACK"))
        self.assertFalse(inp.just_released("ATTACK"))
        self.assertFalse(inp.is_held("UNKNOWN_ACTION"))

        press_keys(inp, pygame.K_x)
        self.assertTrue(inp.is_held("ATTACK"))
        self.assertTrue(inp.just_pressed("ATTACK"))
        self.assertFalse(inp.just_released("ATTACK"))

        clear_frame_keys(inp)
        self.assertTrue(inp.is_held("ATTACK"))
        self.assertFalse(inp.just_pressed("ATTACK"))
        self.assertFalse(inp.just_released("ATTACK"))

        release_keys(inp, pygame.K_x)
        self.assertFalse(inp.is_held("ATTACK"))
        self.assertFalse(inp.just_pressed("ATTACK"))
        self.assertTrue(inp.just_released("ATTACK"))

        clear_frame_keys(inp)
        self.assertFalse(inp.just_released("ATTACK"))

    def test_get_axis_and_opposite_key_cancellation(self):
        from src.core.input_manager import InputManager

        inp = InputManager()
        self.assertEqual(inp.get_axis(), (0, 0))

        press_keys(inp, pygame.K_a, pygame.K_w)
        self.assertEqual(inp.get_axis(), (-1, -1))

        # Opposite directions cancel each other out
        inp.process_events([key_down(pygame.K_d), key_down(pygame.K_s)])
        self.assertEqual(inp.get_axis(), (0, 0))

        inp.process_events([key_up(pygame.K_a), key_up(pygame.K_w)])
        self.assertEqual(inp.get_axis(), (1, 1))


class TestSceneManager(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_immediate_switch_calls_exit_and_enter_and_updates_last_stage(self):
        from src.core.input_manager import InputManager
        from src.core.scene_manager import SceneManager
        from src.states.game_state import GameState

        state = GameState()
        inp = InputManager()
        manager = SceneManager(state, inp)
        manager.register_stage("alpha", _StubStage)
        manager.register_stage("beta", _StubStage)

        manager.switch_to("alpha", immediate=True)
        first_stage = manager.current_stage
        self.assertEqual(manager.current_stage_id, "alpha")
        self.assertEqual(state.last_stage_id, "alpha")
        self.assertEqual(first_stage.entered_from, [None])
        self.assertEqual(manager.transition_state, SceneManager.STATE_ACTIVE)

        manager.switch_to("beta", immediate=True)
        self.assertEqual(first_stage.exited_count, 1)
        self.assertEqual(manager.current_stage_id, "beta")
        self.assertEqual(state.last_stage_id, "beta")
        self.assertEqual(manager.current_stage.entered_from, ["alpha"])

    def test_fade_transition_lifecycle_and_unknown_stage_guard(self):
        from src.core.input_manager import InputManager
        from src.core.scene_manager import SceneManager
        from src.states.game_state import GameState

        state = GameState()
        inp = InputManager()
        manager = SceneManager(state, inp)
        manager.register_stage("alpha", _StubStage)
        manager.register_stage("beta", _StubStage)

        manager.switch_to("alpha", immediate=True)
        alpha = manager.current_stage

        # Unknown stage should be safely ignored with a warning
        warning_buf = io.StringIO()
        with redirect_stdout(warning_buf):
            manager.switch_to("does_not_exist", immediate=False)
        self.assertIn("does_not_exist", warning_buf.getvalue())
        self.assertEqual(manager.current_stage_id, "alpha")
        self.assertEqual(manager.transition_state, SceneManager.STATE_ACTIVE)

        # Start fade out
        manager.switch_to("beta", immediate=False)
        self.assertEqual(manager.transition_state, SceneManager.STATE_FADING_OUT)

        # Events and updates are suppressed while fading out
        manager.handle_event(pygame.event.Event(pygame.NOEVENT))
        manager.update(0.2)
        self.assertEqual(len(alpha.events_received), 0)
        self.assertEqual(len(alpha.update_dts), 0)

        # Draw during fade renders stage and fade overlay
        surface = make_surface()
        manager.draw(surface)
        self.assertEqual(alpha.draw_calls, 1)

        # Advance past fade-out threshold (255 / 600 = 0.425s)
        manager.update(0.3)
        self.assertEqual(manager.current_stage_id, "beta")
        self.assertEqual(alpha.exited_count, 1)
        self.assertEqual(manager.transition_state, SceneManager.STATE_FADING_IN)
        self.assertEqual(manager.current_stage.entered_from, ["alpha"])

        # Advance fade-in to completion
        manager.update(0.5)
        self.assertEqual(manager.transition_state, SceneManager.STATE_ACTIVE)
        self.assertEqual(manager.fade_alpha, SceneManager.MIN_ALPHA)


class TestEngineAndStageSmoke(unittest.TestCase):
    EXPECTED_STAGES = {
        "lobby": "src.scenes.lobby.lobby_stage",
        "stage_01": "src.scenes.stage_01_sword.stage_01_scene",
        "stage_02": "src.scenes.stage_02_timing.stage_02_scene",
        "stage_03": "src.scenes.stage_03_bomber.stage_03_scene",
        "stage_04": "src.scenes.stage_04_castlevania.stage_04_scene",
        "stage_05": "src.scenes.stage_05_pong.stage_05_scene",
        "stage_06": "src.scenes.stage_06_tower_defense.stage_06_scene",
        "stage_07": "src.scenes.stage_07_void_cave.stage_07_scene",
        "secret_01": "src.scenes.secret_01_sewers.secret_01_scene",
        "secret_02": "src.scenes.secret_02_shifter.secret_02_scene",
        "secret_03": "src.scenes.secret_03_tower.secret_03_scene",
    }

    def setUp(self):
        init_headless_pygame()

    def test_engine_registers_all_stages_at_final_module_paths(self):
        from src.core.engine import Engine

        engine = Engine()
        self.assertEqual(
            set(engine.scene_manager.stages.keys()),
            set(self.EXPECTED_STAGES.keys()),
        )
        self.assertEqual(engine.scene_manager.current_stage_id, "lobby")
        for stage_id, expected_module in self.EXPECTED_STAGES.items():
            stage_cls = engine.scene_manager.stages[stage_id]
            self.assertEqual(stage_cls.__module__, expected_module)

    def test_headless_smoke_all_stages(self):
        from src.core.engine import Engine

        engine = Engine()
        surface = make_surface()
        no_event = pygame.event.Event(pygame.NOEVENT)

        for stage_id in self.EXPECTED_STAGES:
            with self.subTest(stage_id=stage_id):
                engine.scene_manager.switch_to(stage_id, immediate=True)
                self.assertEqual(engine.scene_manager.current_stage_id, stage_id)
                engine.scene_manager.handle_event(no_event)
                for _ in range(5):
                    engine.scene_manager.update(1.0 / 60.0)
                engine.scene_manager.draw(surface)
                engine._render_to_window()


if __name__ == "__main__":
    unittest.main()
