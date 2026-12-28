"""Headless characterization, regression, and unit tests for Secret Stage 2 (Level Shifter)."""
from pathlib import Path
import unittest
from unittest.mock import patch
import pygame

from src.core.constants import INTERNAL_HEIGHT, INTERNAL_WIDTH
from src.core.input_manager import InputManager
from src.core.scene_manager import SceneManager
from src.scenes.secret_02_shifter.secret_02_scene import Secret02Shifter
from src.shared.ui.text_renderer import TextRenderer
from src.scenes.secret_02_shifter.secret_02_renderer import draw_hud
from src.shared.render import Canvas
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
    """Lightweight SceneManager spy recording stage switch requests."""

    def __init__(self):
        self.switched_to: list[tuple[str, bool]] = []

    def switch_to(self, stage_id: str, immediate: bool = False):
        self.switched_to.append((stage_id, immediate))


def _make_stage() -> tuple[Secret02Shifter, _SpySceneManager, GameState, InputManager]:
    init_headless_pygame()
    scene_manager = _SpySceneManager()
    game_state = GameState()
    input_manager = InputManager()
    stage = Secret02Shifter(scene_manager, game_state, input_manager)
    stage.enter("lobby")
    return stage, scene_manager, game_state, input_manager


class TestSecret02SmokeAndLifecycle(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_smoke_lifecycle_update_and_offscreen_draw(self):
        stage, _, _, _ = _make_stage()
        surface = make_surface()

        stage.handle_event(pygame.event.Event(pygame.NOEVENT))
        step_stage(stage, dt=1.0 / 60.0, ticks=15)
        stage.draw(surface)

        # Draw in shifter mode with active cursor, selection, and warning banner
        stage.is_shifter_mode = True
        stage.cursor_row = 0
        stage.cursor_col = 1
        stage.selected_module = stage.grid[0][1]
        stage.warning_text = "AVISO DE TESTE"
        stage.warning_timer = 1.0
        stage.draw(surface)

        # Draw with key collected and victory overlay active
        stage.is_shifter_mode = False
        stage.has_key = True
        stage.is_level_cleared = True
        stage.draw(surface)

    def test_menu_returns_to_lobby_and_reset_restores_state(self):
        stage, scene_manager, _, inp = _make_stage()

        # Mutate state and trigger RESET
        stage.has_key = True
        stage.modules[3].key_collected = True
        stage.is_level_cleared = True
        stage.selected_module = stage.modules[1]
        stage.selected_pos = (0, 1)
        stage.warning_text = "TESTE"
        stage.player_x += 75.0

        press_keys(inp, pygame.K_r)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)

        self.assertFalse(stage.has_key)
        self.assertFalse(stage.modules[3].key_collected)
        self.assertFalse(stage.is_level_cleared)
        self.assertIsNone(stage.selected_module)
        self.assertIsNone(stage.selected_pos)
        self.assertEqual(stage.warning_text, "")
        self.assertAlmostEqual(stage.player_x, stage.modules[0].current_x + 35.0)
        self.assertAlmostEqual(stage.player_y, stage.modules[0].current_y + 90.0)

        # Press MENU -> lobby
        press_keys(inp, pygame.K_ESCAPE)
        stage.update(1.0 / 60.0)
        self.assertEqual(scene_manager.switched_to, [("lobby", False)])

    def test_scene_manager_integration_compatibility(self):
        game_state = GameState()
        input_manager = InputManager()
        scene_manager = SceneManager(game_state, input_manager)
        scene_manager.register_stage("secret_02", Secret02Shifter)
        scene_manager.switch_to("secret_02", immediate=True)

        self.assertIsInstance(scene_manager.current_stage, Secret02Shifter)
        scene_manager.update(1.0 / 60.0)
        scene_manager.draw(make_surface())


class TestSecret02GridAndContainment(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_six_modules_in_2x3_grid_and_metadata(self):
        stage, _, _, _ = _make_stage()

        self.assertEqual(len(stage.modules), 6)
        self.assertEqual(len(stage.grid), 2)
        self.assertEqual(len(stage.grid[0]), 3)
        self.assertEqual(len(stage.grid[1]), 3)

        labels = [m.label for m in stage.modules]
        self.assertEqual(labels, ["A", "B", "C", "D", "E", "F"])

        # Module D has spikes + key; Module F is exit
        self.assertTrue(stage.modules[3].has_spikes)
        self.assertTrue(stage.modules[3].has_key)
        self.assertFalse(stage.modules[3].key_collected)
        self.assertTrue(stage.modules[5].is_exit)
        self.assertEqual(len(stage.boundary_solids), 3)

    def test_outer_boundaries_prevent_escaping_left_right_and_top(self):
        stage, _, _, inp = _make_stage()
        half_w = stage.PLAYER_WIDTH / 2
        half_h = stage.PLAYER_HEIGHT / 2

        # Run hard left against left containment wall
        press_keys(inp, pygame.K_a)
        step_stage(stage, dt=1.0 / 60.0, ticks=60)
        release_keys(inp, pygame.K_a)
        clear_frame_keys(inp)
        self.assertGreaterEqual(stage.player_x - half_w, stage.grid_origin_x - 1.0)

        # Place near right edge and run hard right against right containment wall
        right_edge = stage.grid_origin_x + stage.total_grid_w
        stage.player_x = right_edge - 20.0
        stage.player_y = stage.grid_origin_y + 100.0
        press_keys(inp, pygame.K_d)
        step_stage(stage, dt=1.0 / 60.0, ticks=60)
        release_keys(inp, pygame.K_d)
        clear_frame_keys(inp)
        self.assertLessEqual(stage.player_x + half_w, right_edge + 1.0)

        # Place near top ceiling with strong upward velocity
        stage.player_x = stage.grid_origin_x + 40.0
        stage.player_y = stage.grid_origin_y + half_h + 2.0
        stage.vy = -500.0
        step_stage(stage, dt=1.0 / 60.0, ticks=5)
        self.assertGreaterEqual(stage.player_y - half_h, stage.grid_origin_y - 1.0)

    def test_platforming_grounding_jump_coyote_and_bottom_reset(self):
        stage, _, _, inp = _make_stage()

        # Settle onto Module A floor
        step_stage(stage, dt=1.0 / 60.0, ticks=30)
        self.assertTrue(stage.is_grounded)
        grounded_y = stage.player_y

        # Jump launches upward
        press_keys(inp, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(inp, pygame.K_SPACE)
        clear_frame_keys(inp)
        self.assertFalse(stage.is_grounded)
        self.assertLess(stage.vy, 0.0)
        self.assertLess(stage.player_y, grounded_y)

        # Coyote jump works briefly after leaving ground
        stage.is_grounded = False
        stage.coyote_timer = 0.08
        stage.vy = 20.0
        press_keys(inp, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(inp, pygame.K_SPACE)
        clear_frame_keys(inp)
        self.assertLess(stage.vy, 0.0)

        # Jump buffer pressed just before landing triggers jump upon landing
        stage.is_grounded = False
        stage.coyote_timer = 0.0
        stage.player_x = stage.modules[0].current_x + 35.0
        stage.player_y = grounded_y - 2.0
        stage.vy = 240.0
        press_keys(inp, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(inp, pygame.K_SPACE)
        clear_frame_keys(inp)
        self.assertTrue(stage.is_grounded)
        self.assertGreater(stage.jump_buffer, 0.0)
        stage.update(1.0 / 60.0)
        self.assertLess(stage.vy, 0.0)

        # Falling below bottom resets player back into Module A
        stage.has_key = True
        stage.player_y = stage.grid_origin_y + stage.total_grid_h + 60.0
        stage.update(1.0 / 60.0)
        self.assertAlmostEqual(stage.player_x, stage.modules[0].current_x + 35.0)
        self.assertFalse(stage.has_key)


class TestSecret02ShifterModeAndAnchoring(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_toggle_shift_mode_and_cursor_navigation(self):
        stage, _, _, inp = _make_stage()
        self.assertFalse(stage.is_shifter_mode)

        press_keys(inp, pygame.K_TAB)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertTrue(stage.is_shifter_mode)
        self.assertEqual((stage.cursor_row, stage.cursor_col), (0, 0))

        # Navigate right twice and down once; bounds clamp at (1, 2)
        for key in (pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_DOWN, pygame.K_DOWN):
            press_keys(inp, key)
            stage.update(1.0 / 60.0)
            clear_frame_keys(inp)
        self.assertEqual((stage.cursor_row, stage.cursor_col), (1, 2))

        # Toggle back to platforming mode
        press_keys(inp, pygame.K_TAB)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertFalse(stage.is_shifter_mode)

    def test_anchoring_blocks_selecting_or_swapping_player_occupied_module(self):
        stage, _, _, inp = _make_stage()
        # Ensure player settles inside Module A at grid (0, 0)
        step_stage(stage, dt=1.0 / 60.0, ticks=20)
        self.assertIs(stage._get_player_module(), stage.modules[0])

        # Enter shifter mode (cursor starts on (0, 0) = Module A)
        press_keys(inp, pygame.K_TAB)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)

        # Attempt to select occupied Module A -> blocked with warning
        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertIsNone(stage.selected_module)
        self.assertIn("BLOQUEADO", stage.warning_text)
        self.assertGreater(stage.warning_timer, 0.0)

        # Move to unoccupied Module B at (0, 1) and select it
        press_keys(inp, pygame.K_RIGHT)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertIs(stage.selected_module, stage.modules[1])

        # Move back to occupied Module A at (0, 0) and attempt swap -> blocked!
        press_keys(inp, pygame.K_LEFT)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        stage.warning_text = ""
        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)

        self.assertIs(stage.grid[0][0], stage.modules[0])
        self.assertIs(stage.grid[0][1], stage.modules[1])
        self.assertIn("BLOQUEADO", stage.warning_text)

        # Warning timer expires cleanly back to empty string
        step_stage(stage, dt=0.5, ticks=4)
        self.assertEqual(stage.warning_text, "")

    def test_swapping_two_unoccupied_modules_exchanges_grid_slots(self):
        stage, _, _, inp = _make_stage()
        step_stage(stage, dt=1.0 / 60.0, ticks=10)

        mod_b = stage.grid[0][1]
        mod_f = stage.grid[1][2]
        orig_b_target = (mod_b.target_x, mod_b.target_y)
        orig_f_target = (mod_f.target_x, mod_f.target_y)

        # Enter shifter mode
        press_keys(inp, pygame.K_TAB)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)

        # Move to (0, 1) = Module B, select, deselect, then re-select
        press_keys(inp, pygame.K_RIGHT)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertIs(stage.selected_module, mod_b)

        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertIsNone(stage.selected_module)

        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertIs(stage.selected_module, mod_b)

        # Move to (1, 2) = Module F and swap
        for key in (pygame.K_RIGHT, pygame.K_DOWN):
            press_keys(inp, key)
            stage.update(1.0 / 60.0)
            clear_frame_keys(inp)
        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)

        self.assertIs(stage.grid[0][1], mod_f)
        self.assertIs(stage.grid[1][2], mod_b)
        self.assertIsNone(stage.selected_module)
        self.assertEqual((mod_b.target_x, mod_b.target_y), orig_f_target)
        self.assertEqual((mod_f.target_x, mod_f.target_y), orig_b_target)

        # Lerp converges towards new target positions over ticks
        step_stage(stage, dt=1.0 / 60.0, ticks=40)
        self.assertAlmostEqual(mod_b.current_x, orig_f_target[0], delta=1.0)
        self.assertAlmostEqual(mod_b.current_y, orig_f_target[1], delta=1.0)


class TestSecret02KeyAndPortalProgression(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_portal_stays_locked_without_key_then_grants_seal_on_clear(self):
        stage, _, game_state, _ = _make_stage()
        exit_mod = stage.modules[5]
        key_mod = stage.modules[3]

        # Move player directly onto exit portal WITHOUT key
        portal_x, portal_y = exit_mod.get_portal_world_pos()
        stage.player_x = portal_x
        stage.player_y = portal_y
        stage.vy = 0.0
        stage.update(1.0 / 60.0)

        self.assertFalse(stage.has_key)
        self.assertFalse(stage.is_level_cleared)
        self.assertFalse(game_state.flags["secret_02_cleared"])
        self.assertEqual(game_state.seals_collected, 0)
        self.assertNotIn("secret_02", game_state.collected_seals)
        self.assertIn("PORTAL TRANCADO", stage.warning_text)

        # Move player onto Hypercube Key in Module D
        key_x, key_y = key_mod.get_key_world_pos()
        stage.player_x = key_x
        stage.player_y = key_y
        stage.vy = 0.0
        stage.update(1.0 / 60.0)

        self.assertTrue(stage.has_key)
        self.assertTrue(key_mod.key_collected)
        self.assertIn("CHAVE DO HIPERCUBO COLETADA", stage.warning_text)

        # Now move player onto exit portal WITH key
        stage.player_x = portal_x
        stage.player_y = portal_y
        stage.vy = 0.0
        stage.update(1.0 / 60.0)

        self.assertTrue(stage.is_level_cleared)
        self.assertTrue(game_state.flags["secret_02_cleared"])
        self.assertIn("secret_02", game_state.collected_seals)
        self.assertEqual(game_state.seals_collected, 1)
        self.assertEqual(GameState.TOTAL_SEALS, 10)

        # Further platforming ticks do not move player after clear
        cleared_x, cleared_y = stage.player_x, stage.player_y
        step_stage(stage, dt=1.0 / 60.0, ticks=5)
        self.assertEqual((stage.player_x, stage.player_y), (cleared_x, cleared_y))

    def test_clearing_secret_02_twice_is_idempotent(self):
        stage, _, game_state, inp = _make_stage()

        for _ in range(2):
            key_mod = stage.modules[3]
            exit_mod = stage.modules[5]

            key_x, key_y = key_mod.get_key_world_pos()
            stage.player_x = key_x
            stage.player_y = key_y
            stage.vy = 0.0
            stage.update(1.0 / 60.0)

            portal_x, portal_y = exit_mod.get_portal_world_pos()
            stage.player_x = portal_x
            stage.player_y = portal_y
            stage.vy = 0.0
            stage.update(1.0 / 60.0)

            self.assertTrue(stage.is_level_cleared)
            self.assertEqual(game_state.seals_collected, 1)
            self.assertEqual(game_state.collected_seals, {"secret_02"})
            self.assertEqual(GameState.TOTAL_SEALS, 10)

            # Reset stage via R and replay
            press_keys(inp, pygame.K_r)
            stage.update(1.0 / 60.0)
            release_keys(inp, pygame.K_r)
            clear_frame_keys(inp)

    def test_victory_banner_communicates_seal_and_fits_virtual_screen(self):
        from src.scenes.secret_02_shifter.secret_02_renderer import draw_hud

        surface = make_surface()
        screen_rect = pygame.Rect(0, 0, INTERNAL_WIDTH, INTERNAL_HEIGHT)
        drawn_texts: list[tuple[str, pygame.Rect]] = []
        drawn_panels: list[pygame.Rect] = []

        orig_draw_text = TextRenderer.draw_text
        orig_draw_panel = TextRenderer.draw_panel

        def _spy_draw_text(surf, text, *args, **kwargs):
            rect = orig_draw_text(surf, text, *args, **kwargs)
            drawn_texts.append((text, rect))
            return rect

        def _spy_draw_panel(surf, rect, *args, **kwargs):
            drawn_panels.append(rect.copy())
            return orig_draw_panel(surf, rect, *args, **kwargs)

        with (
            patch.object(TextRenderer, "draw_text", side_effect=_spy_draw_text),
            patch.object(TextRenderer, "draw_panel", side_effect=_spy_draw_panel),
        ):
            draw_hud(
                surface,
                is_shifter_mode=False,
                has_key=True,
                warning_text="",
                warning_timer=0.0,
                is_level_cleared=True,
                grid_origin_y=45,
                total_grid_h=278,
            )

        # Victory panel is the centered panel (last panel drawn when warning is empty)
        self.assertGreaterEqual(len(drawn_panels), 3)
        win_box = drawn_panels[-1]
        self.assertTrue(screen_rect.contains(win_box))

        texts = [text for text, _ in drawn_texts]
        self.assertTrue(
            any("SELO" in text.upper() for text in texts),
            f"Expected seal reward message in victory banner, got: {texts}",
        )
        self.assertIn(
            "[ESC] Voltar ao Santuário  |  [R] Jogar Novamente",
            texts,
        )

        # Verify every text rendered inside the victory banner fits inside win_box and screen
        for text, rect in drawn_texts:
            if "HIPERCUBO" in text.upper() or "SELO" in text.upper() or "[ESC] Voltar ao Santuário" in text:
                self.assertTrue(
                    win_box.contains(rect),
                    f"Victory banner text {text!r} ({rect}) overflows win_box ({win_box})",
                )
                self.assertTrue(screen_rect.contains(rect))


class TestSecret02ModularUnits(unittest.TestCase):
    """Direct unit tests for decomposed entity, system, and renderer modules."""

    def setUp(self):
        init_headless_pygame()

    def test_module_entity_helpers_and_boundary_builder(self):
        from src.entities.secret_02_shifter.secret_02_module import (
            ShifterModule,
            build_boundary_solids,
            create_hypercube_modules,
        )

        modules = create_hypercube_modules()
        self.assertEqual(len(modules), 6)
        self.assertIsInstance(modules[0], ShifterModule)

        mod = modules[3]
        mod.set_target(100.0, 200.0, snap=True)
        self.assertEqual((mod.current_x, mod.current_y), (100.0, 200.0))
        self.assertTrue(mod.contains_point(150.0, 250.0))
        self.assertFalse(mod.contains_point(99.0, 250.0))
        self.assertEqual(mod.get_key_world_pos(), (190.0, 248.0))
        self.assertEqual(mod.get_portal_world_pos(), (240.0, 245.0))
        self.assertEqual(mod.get_world_solids()[0].topleft, (100, 315))

        mod.set_target(200.0, 200.0, snap=False)
        mod.update(0.05)
        self.assertGreater(mod.current_x, 100.0)
        self.assertLessEqual(mod.current_x, 200.0)

        solids = build_boundary_solids(grid_origin_x=42, grid_origin_y=45, total_grid_w=556)
        self.assertEqual(len(solids), 3)
        self.assertEqual(solids[0], pygame.Rect(0, 0, INTERNAL_WIDTH, 45))
        self.assertEqual(solids[1], pygame.Rect(0, 0, 42, INTERNAL_HEIGHT))
        self.assertEqual(solids[2], pygame.Rect(598, 0, INTERNAL_WIDTH - 598, INTERNAL_HEIGHT))

    def test_shifter_system_and_renderer_imports_and_direct_calls(self):
        from src.entities.secret_02_shifter.secret_02_module import create_hypercube_modules
        from src.scenes.secret_02_shifter.secret_02_renderer import (
            draw_module,
            draw_secret_02_scene,
        )
        from src.systems.secret_02_shifter.secret_02_shifter_system import (
            find_player_module,
            update_module_targets,
        )

        modules = create_hypercube_modules()
        grid = [modules[:3], modules[3:]]
        update_module_targets(grid, 42, 45, 180, 135, 8, snap=True)

        found = find_player_module(modules, 60.0, 80.0)
        self.assertIs(found, modules[0])
        self.assertIsNone(find_player_module(modules, -10.0, -10.0))

        surface = make_surface()
        draw_module(surface, modules[3], is_selected=False, is_cursor=True, is_occupied_by_player=False, has_hypercube_key=False)
        draw_module(surface, modules[5], is_selected=True, is_cursor=False, is_occupied_by_player=True, has_hypercube_key=True)

        stage, _, _, _ = _make_stage()
        draw_secret_02_scene(surface, stage, stage._get_player_module())


class TestSecret02ScaleLayer(unittest.TestCase):
    """spec-007: all drawing goes through the shared scale layer."""

    SCOPE = ('scenes/secret_02_shifter', 'entities/secret_02_shifter', 'systems/secret_02_shifter')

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

    def test_every_state_draws_on_scaled_canvas(self):
        stage, _, _, _ = _make_stage()
        canvas = Canvas((640, 360), 2)
        stage.draw(canvas)
        stage.is_shifter_mode, stage.has_key, stage.is_level_cleared = True, True, True
        stage.warning_text, stage.warning_timer = "Aviso", 1.0
        stage.selected_module = stage.modules[1]
        stage.draw(canvas)

    def test_key_and_warning_texts_fit_inside_their_boxes_with_margin(self):
        for surface in (make_surface(), Canvas((640, 360), 2)):
            for has_key in (False, True):
                panels, texts = [], {}
                draw_text = TextRenderer.draw_text

                def record_text(target, text, *args, **kwargs):
                    texts[text] = draw_text(target, text, *args, **kwargs)
                    return texts[text]

                with patch.object(TextRenderer, "draw_panel", side_effect=lambda s, r, **k: panels.append(r)), \
                        patch.object(TextRenderer, "draw_text", side_effect=record_text):
                    draw_hud(surface, False, has_key, "Aviso", 1.0, False, 45, 270)
                label = "[CHAVE: OBTIDA]" if has_key else "[CHAVE: NÃO ENCONTRADA]"
                for panel, text in ((panels[1], texts[label]), (panels[2], texts["Aviso"])):
                    self.assertTrue(panel.inflate(-8, -8).contains(text), (panel, text))
                    self.assertLessEqual(abs(panel.centery - text.centery), 1)


if __name__ == "__main__":
    unittest.main()
