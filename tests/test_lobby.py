"""Regression and characterization tests for the Lobby sanctuary stage."""
import ast
import importlib
import math
from pathlib import Path
import random
import unittest
from unittest.mock import patch
import pygame

from src.core.input_manager import InputManager
from src.scenes.lobby.lobby_stage import LobbyStage
from src.shared.ui.text_renderer import TextRenderer
from src.shared.render import Canvas
from src.scenes.lobby.lobby_renderer import draw_pedestal_tooltip
from src.states.game_state import GameState
from tests.helpers import (
    clear_frame_keys,
    init_headless_pygame,
    make_surface,
    press_keys,
    release_keys,
    step_stage,
)


class _SpySceneManager:
    """Minimal SceneManager stand-in capturing switch_to calls."""

    def __init__(self):
        self.switches: list[tuple[str, bool]] = []

    def switch_to(self, stage_id: str, immediate: bool = False):
        self.switches.append((stage_id, immediate))


def _make_lobby():
    scene_manager = _SpySceneManager()
    game_state = GameState()
    input_manager = InputManager()
    stage = LobbyStage(scene_manager, game_state, input_manager)
    return stage, scene_manager, game_state, input_manager


class TestLobbySmokeLifecycle(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_enter_events_update_and_draw_offscreen(self):
        random.seed(42)
        stage, _, game_state, _ = _make_lobby()
        surface = make_surface()

        stage.enter(None)
        stage.handle_event(pygame.event.Event(pygame.NOEVENT))
        step_stage(stage, dt=1.0 / 60.0, ticks=12)
        stage.draw(surface)

        # Ambient particles should have been spawned after 12 ticks (0.2s > 0.08s)
        self.assertGreater(len(stage.particles.particles), 0)

        # Render with cleared stage crest, seals counter > 0, and active ready tooltip
        game_state.collect_seal("stage_01")
        stage.player_x, stage.player_y = 160.0, 185.0
        step_stage(stage, ticks=1)
        self.assertIsNotNone(stage.active_pedestal)
        self.assertEqual(stage.active_pedestal.stage_id, "stage_01")
        stage.draw(surface)

        # Render with active unready pedestal tooltip
        stage.player_x, stage.player_y = 320.0, 240.0
        step_stage(stage, ticks=1)
        self.assertIsNotNone(stage.active_pedestal)
        self.assertEqual(stage.active_pedestal.stage_id, "secret_01")
        self.assertFalse(stage.active_pedestal.is_ready)
        stage.draw(surface)

    def test_lobby_hud_displays_nine_total_seals_and_reaches_nine_of_nine(self):
        stage, _, game_state, _ = _make_lobby()
        surface = make_surface()
        rendered_texts: list[str] = []

        original_draw_text = TextRenderer.draw_text

        def capture_draw_text(surf, text, *args, **kwargs):
            rendered_texts.append(text)
            return original_draw_text(surf, text, *args, **kwargs)

        with patch.object(TextRenderer, "draw_text", side_effect=capture_draw_text):
            stage.draw(surface)
            self.assertIn("★ SELOS: 0/10", rendered_texts)

            rendered_texts.clear()
            for stage_id in (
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
            ):
                game_state.collect_seal(stage_id)

            stage.draw(surface)
            self.assertIn("★ SELOS: 10/10", rendered_texts)


class TestLobbyPedestalsCatalog(unittest.TestCase):
    EXPECTED_PEDESTALS = [
        ("stage_01", 160, 160, True),
        ("stage_02", 100, 95, True),
        ("secret_02", 480, 160, True),
        ("stage_03", 210, 95, True),
        ("stage_04", 320, 95, True),
        ("stage_05", 430, 95, True),
        ("stage_06", 540, 95, True),
        ("stage_07", 180, 260, True),
        ("secret_01", 320, 268, False),
        ("secret_03", 460, 260, False),
    ]

    def setUp(self):
        init_headless_pygame()

    def test_all_ten_pedestals_match_stage_ids_positions_and_ready_states(self):
        stage, _, _, _ = _make_lobby()
        self.assertEqual(len(stage.pedestals), 10)

        actual = [(p.stage_id, p.x, p.y, p.is_ready) for p in stage.pedestals]
        self.assertEqual(actual, self.EXPECTED_PEDESTALS)

        ready_ids = {p.stage_id for p in stage.pedestals if p.is_ready}
        unready_ids = {p.stage_id for p in stage.pedestals if not p.is_ready}
        self.assertEqual(
            ready_ids,
            {"stage_01", "stage_02", "stage_03", "stage_04", "stage_05", "stage_06", "stage_07", "secret_02"},
        )
        self.assertEqual(unready_ids, {"secret_01", "secret_03"})

    def test_pedestal_rect_proximity_pulse_and_draw(self):
        stage, _, _, _ = _make_lobby()
        surface = make_surface()
        pedestal = stage.pedestals[0]

        self.assertEqual(
            pedestal.rect,
            pygame.Rect(
                pedestal.x - pedestal.BASE_WIDTH // 2,
                pedestal.y - pedestal.BASE_HEIGHT // 2,
                pedestal.BASE_WIDTH,
                pedestal.BASE_HEIGHT,
            ),
        )

        self.assertTrue(pedestal.is_near(pedestal.x + pedestal.INTERACTION_RADIUS, pedestal.y))
        self.assertFalse(pedestal.is_near(pedestal.x + pedestal.INTERACTION_RADIUS + 0.5, pedestal.y))

        pedestal.update(10.0)
        self.assertGreaterEqual(pedestal.pulse, 0.0)
        self.assertLess(pedestal.pulse, math.pi * 2)

        pedestal.draw(surface, is_cleared=False)
        pedestal.draw(surface, is_cleared=True)


class TestLobbyMovementAndCollisions(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_cardinal_and_diagonal_movement_and_facing(self):
        stage, _, _, inp = _make_lobby()
        start_x, start_y = 320.0, 190.0
        stage.player_x, stage.player_y = start_x, start_y
        dt = 0.1

        # Move right
        press_keys(inp, pygame.K_d)
        stage.update(dt)
        self.assertAlmostEqual(stage.player_x, start_x + stage.PLAYER_SPEED * dt, places=4)
        self.assertAlmostEqual(stage.player_y, start_y, places=4)
        self.assertEqual(stage.facing, (1, 0))
        release_keys(inp, pygame.K_d)

        # Move diagonally (down-left) with normalized speed
        diag_start_x, diag_start_y = stage.player_x, stage.player_y
        press_keys(inp, pygame.K_a, pygame.K_s)
        stage.update(dt)
        expected_delta = stage.PLAYER_SPEED * stage.INV_SQRT_2 * dt
        self.assertAlmostEqual(stage.player_x, diag_start_x - expected_delta, places=4)
        self.assertAlmostEqual(stage.player_y, diag_start_y + expected_delta, places=4)
        self.assertEqual(stage.facing, (-1, 1))
        release_keys(inp, pygame.K_a, pygame.K_s)

    def test_room_boundary_clamping_all_four_walls(self):
        stage, _, _, inp = _make_lobby()
        half = stage.PLAYER_SIZE / 2

        # Left wall
        stage.player_x, stage.player_y = float(stage.room_rect.left + 12), 200.0
        press_keys(inp, pygame.K_a)
        step_stage(stage, dt=0.1, ticks=5)
        self.assertEqual(stage.player_x, stage.room_rect.left + half)
        release_keys(inp, pygame.K_a)

        # Right wall
        stage.player_x, stage.player_y = float(stage.room_rect.right - 12), 200.0
        press_keys(inp, pygame.K_d)
        step_stage(stage, dt=0.1, ticks=5)
        self.assertEqual(stage.player_x, stage.room_rect.right - half)
        release_keys(inp, pygame.K_d)

        # Top wall
        stage.player_x, stage.player_y = 260.0, float(stage.room_rect.top + 12)
        press_keys(inp, pygame.K_w)
        step_stage(stage, dt=0.1, ticks=5)
        self.assertEqual(stage.player_y, stage.room_rect.top + half)
        release_keys(inp, pygame.K_w)

        # Bottom wall
        stage.player_x, stage.player_y = 260.0, float(stage.room_rect.bottom - 12)
        press_keys(inp, pygame.K_s)
        step_stage(stage, dt=0.1, ticks=5)
        self.assertEqual(stage.player_y, stage.room_rect.bottom - half)
        release_keys(inp, pygame.K_s)

    def test_pedestal_collision_clamping_from_all_directions(self):
        stage, _, _, inp = _make_lobby()
        pedestal = stage.pedestals[0]  # stage_01 at (160, 160), rect (142, 148, 36, 24)
        half = stage.PLAYER_SIZE / 2

        # Approach from left moving right
        stage.player_x = float(pedestal.rect.left - half - 4)
        stage.player_y = float(pedestal.y)
        press_keys(inp, pygame.K_d)
        step_stage(stage, dt=0.05, ticks=4)
        self.assertEqual(stage.player_x, pedestal.rect.left - half)
        release_keys(inp, pygame.K_d)

        # Approach from right moving left
        stage.player_x = float(pedestal.rect.right + half + 4)
        stage.player_y = float(pedestal.y)
        press_keys(inp, pygame.K_a)
        step_stage(stage, dt=0.05, ticks=4)
        self.assertEqual(stage.player_x, pedestal.rect.right + half)
        release_keys(inp, pygame.K_a)

        # Approach from top moving down
        stage.player_x = float(pedestal.x)
        stage.player_y = float(pedestal.rect.top - half - 4)
        press_keys(inp, pygame.K_s)
        step_stage(stage, dt=0.05, ticks=4)
        self.assertEqual(stage.player_y, pedestal.rect.top - half)
        release_keys(inp, pygame.K_s)

        # Approach from bottom moving up
        stage.player_x = float(pedestal.x)
        stage.player_y = float(pedestal.rect.bottom + half + 4)
        press_keys(inp, pygame.K_w)
        step_stage(stage, dt=0.05, ticks=4)
        self.assertEqual(stage.player_y, pedestal.rect.bottom + half)
        release_keys(inp, pygame.K_w)


class TestLobbyPedestalInteractions(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_interact_and_attack_launch_ready_pedestals(self):
        stage, scene_manager, _, inp = _make_lobby()
        stage_01 = next(p for p in stage.pedestals if p.stage_id == "stage_01")
        stage.player_x = float(stage_01.x)
        stage.player_y = float(stage_01.y + 30)

        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        self.assertEqual(scene_manager.switches, [("stage_01", False)])
        clear_frame_keys(inp)
        release_keys(inp, pygame.K_e)

        # ATTACK key also triggers ready pedestal transition
        secret_02 = next(p for p in stage.pedestals if p.stage_id == "secret_02")
        stage.player_x = float(secret_02.x)
        stage.player_y = float(secret_02.y + 30)

        press_keys(inp, pygame.K_x)
        stage.update(1.0 / 60.0)
        self.assertEqual(scene_manager.switches[-1], ("secret_02", False))
        release_keys(inp, pygame.K_x)

    def test_unready_pedestals_do_not_trigger_transition(self):
        stage, scene_manager, _, inp = _make_lobby()
        unready = [p for p in stage.pedestals if not p.is_ready]
        self.assertEqual(len(unready), 2)

        for pedestal in unready:
            with self.subTest(stage_id=pedestal.stage_id):
                stage.player_x = float(pedestal.x)
                stage.player_y = float(pedestal.y - 28)

                press_keys(inp, pygame.K_e, pygame.K_x)
                stage.update(1.0 / 60.0)
                self.assertIs(stage.active_pedestal, pedestal)
                self.assertEqual(scene_manager.switches, [])
                release_keys(inp, pygame.K_e, pygame.K_x)
                clear_frame_keys(inp)

    def test_no_active_pedestal_ignores_interact(self):
        stage, scene_manager, _, inp = _make_lobby()
        stage.player_x, stage.player_y = 320.0, 190.0

        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        self.assertIsNone(stage.active_pedestal)
        self.assertEqual(scene_manager.switches, [])
        release_keys(inp, pygame.K_e)


class TestLobbyEntryAndSecretWarps(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_normal_reentry_positions_near_exited_pedestals(self):
        expected_positions = {
            "stage_01": (160.0, 200.0),
            "stage_02": (100.0, 135.0),
            "stage_03": (210.0, 135.0),
            "stage_04": (320.0, 135.0),
            "stage_05": (430.0, 135.0),
            "stage_06": (540.0, 135.0),
            "stage_07": (180.0, 222.0),
            "secret_02": (480.0, 200.0),
        }

        for prev_stage, expected_pos in expected_positions.items():
            with self.subTest(previous_stage_id=prev_stage):
                stage, _, _, _ = _make_lobby()
                stage.enter(prev_stage)
                self.assertEqual((stage.player_x, stage.player_y), expected_pos)

    def test_cleared_stage_05_06_and_07_burst_celebratory_particles(self):
        for stage_id in ("stage_05", "stage_06", "stage_07"):
            with self.subTest(stage_id=stage_id):
                stage, _, game_state, _ = _make_lobby()
                game_state.flags[f"{stage_id}_cleared"] = True
                stage.enter(stage_id)
                self.assertEqual(len(stage.particles.particles), 36)

    def test_stage_03_secret_warp_consumes_flag_and_positions_near_secret_03(self):
        stage, _, game_state, _ = _make_lobby()
        game_state.flags["stage_03_secret_warp"] = True

        stage.enter("stage_03")
        self.assertNotIn("stage_03_secret_warp", game_state.flags)
        self.assertEqual((stage.player_x, stage.player_y), (460.0, 222.0))
        self.assertEqual(stage.facing, (0, 1))
        self.assertEqual(len(stage.particles.particles), 38)

        # Verify hero is right next to secret_03 pedestal
        secret_03 = next(p for p in stage.pedestals if p.stage_id == "secret_03")
        self.assertTrue(secret_03.is_near(stage.player_x, stage.player_y))

        # Flag was consumed, so a second enter uses normal position
        stage.enter("stage_03")
        self.assertEqual((stage.player_x, stage.player_y), (210.0, 135.0))

    def test_stage_04_secret_warp_consumes_flag_and_positions_near_secret_01(self):
        stage, _, game_state, _ = _make_lobby()
        game_state.flags["stage_04_secret_warp"] = True

        stage.enter("stage_04")
        self.assertNotIn("stage_04_secret_warp", game_state.flags)
        self.assertEqual((stage.player_x, stage.player_y), (320.0, 230.0))
        self.assertEqual(stage.facing, (0, 1))
        self.assertEqual(len(stage.particles.particles), 38)

        secret_01 = next(p for p in stage.pedestals if p.stage_id == "secret_01")
        self.assertTrue(secret_01.is_near(stage.player_x, stage.player_y))

        stage.enter("stage_04")
        self.assertEqual((stage.player_x, stage.player_y), (320.0, 135.0))

    def test_stage_06_secret_warp_consumes_flag_and_positions_near_secret_03(self):
        stage, _, game_state, _ = _make_lobby()
        game_state.flags["stage_06_secret_warp"] = True

        stage.enter("stage_06")
        self.assertNotIn("stage_06_secret_warp", game_state.flags)
        self.assertEqual((stage.player_x, stage.player_y), (460.0, 222.0))
        self.assertEqual(stage.facing, (0, 1))
        self.assertEqual(len(stage.particles.particles), 44)

        secret_03 = next(p for p in stage.pedestals if p.stage_id == "secret_03")
        self.assertTrue(secret_03.is_near(stage.player_x, stage.player_y))

        stage.enter("stage_06")
        self.assertEqual((stage.player_x, stage.player_y), (540.0, 135.0))


class TestLobbyDecomposition(unittest.TestCase):
    REPO_ROOT = Path(__file__).resolve().parent.parent

    def setUp(self):
        init_headless_pygame()

    def test_entity_and_renderer_modules_import_and_execute_cleanly(self):
        pedestal_mod = importlib.import_module("src.entities.lobby.lobby_pedestal")
        renderer_mod = importlib.import_module("src.scenes.lobby.lobby_renderer")

        pedestals = pedestal_mod.create_default_pedestals()
        self.assertEqual(len(pedestals), 10)
        self.assertTrue(all(isinstance(p, pedestal_mod.Pedestal) for p in pedestals))

        stage, _, game_state, _ = _make_lobby()
        surface = make_surface()
        renderer_mod.draw_lobby(
            surface=surface,
            room_rect=stage.room_rect,
            tile_size=stage.TILE_SIZE,
            particles=stage.particles,
            pedestals=pedestals,
            active_pedestal=pedestals[0],
            player_x=stage.player_x,
            player_y=stage.player_y,
            facing=stage.facing,
            game_state=game_state,
        )

    def test_lobby_module_imports_are_strictly_acyclic(self):
        def imported_modules(rel_path: str) -> set[str]:
            tree = ast.parse((self.REPO_ROOT / rel_path).read_text(encoding="utf-8"))
            mods: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    mods.update(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    mods.add(node.module)
            return mods

        entity_imports = imported_modules("src/entities/lobby/lobby_pedestal.py")
        renderer_imports = imported_modules("src/scenes/lobby/lobby_renderer.py")

        self.assertFalse(any(m.startswith("src.scenes") for m in entity_imports))
        self.assertNotIn("src.scenes.lobby.lobby_stage", renderer_imports)


class TestLobbyScaleLayer(unittest.TestCase):
    """spec-007: all drawing goes through the shared scale layer."""

    SCOPE = ('scenes/lobby', 'entities/lobby', 'shared/fx')

    def setUp(self):
        init_headless_pygame()

    def test_scope_has_no_direct_pygame_drawing(self):
        root = Path(__file__).resolve().parents[1] / "src"
        files = [f for d in self.SCOPE for f in (root / d).rglob("*.py")]
        self.assertTrue(files)
        for file in files:
            source = file.read_text(encoding="utf-8")
            for forbidden in ("pygame.draw.", "pygame.Surface(", "font.render"):
                self.assertNotIn(forbidden, source, file.name)

    def test_draws_on_scaled_canvas(self):
        stage, _, game_state, _ = _make_lobby()
        game_state.flags["stage_01_cleared"] = True
        stage.enter("stage_05")
        stage.active_pedestal = stage.pedestals[0]
        canvas = Canvas((640, 360), 2)
        stage.draw(canvas)
        self.assertEqual(canvas.surface.get_size(), (1280, 720))

    def test_info_box_never_covers_portals_or_player(self):
        stage, _, _, _ = _make_lobby()
        room = stage.room_rect
        # Portal art: aura radius up to 23, seal crest up to 29 above the centre.
        portals = [pygame.Rect(p.x - 23, p.y - 29, 46, 52) for p in stage.pedestals]
        # Lowest hero sprite (shadow included): clamped to the room floor.
        lowest_player_y = room.bottom - stage.PLAYER_SIZE // 2
        screen = pygame.Rect(0, 0, 640, 360)
        for pedestal in stage.pedestals:
            with patch.object(TextRenderer, "draw_panel") as panel:
                draw_pedestal_tooltip(make_surface(), pedestal, room, is_cleared=True)
            box = panel.call_args.args[1]
            self.assertTrue(screen.contains(box))
            self.assertEqual(box.collidelist(portals), -1, pedestal.stage_id)
            self.assertGreaterEqual(box.top, lowest_player_y + 12)


if __name__ == "__main__":
    unittest.main()
