"""Characterization, unit, and headless smoke tests for Stage 02 (Timing Hero / Dark Scythe)."""
import ast
import importlib
from pathlib import Path
import random
import unittest
from unittest.mock import patch
import pygame

from src.core.input_manager import InputManager
from src.core.scene_manager import SceneManager
from src.scenes.stage_02_timing.stage_02_scene import Stage02Timing
from src.shared.fx.effects import ParticleEmitter, ScreenShake
from src.shared.render import Canvas
from src.scenes.stage_02_timing.stage_02_hud import DuelHUD
from src.shared.ui.text_renderer import TextRenderer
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


class _DummyLobby:
    """Minimal lobby stub so Stage02Timing MENU shortcut can switch cleanly."""

    def __init__(self, scene_manager, game_state, input_manager):
        self.entered_from = []

    def enter(self, previous_stage_id: str | None = None):
        self.entered_from.append(previous_stage_id)

    def exit(self):
        pass

    def handle_event(self, event):
        pass

    def update(self, dt: float):
        pass

    def draw(self, surface):
        pass


def _build_stage() -> tuple[Stage02Timing, SceneManager, GameState, InputManager]:
    """Creates a Stage02Timing wired to real core services in headless mode."""
    init_headless_pygame()
    game_state = GameState()
    input_manager = InputManager()
    scene_manager = SceneManager(game_state, input_manager)
    scene_manager.register_stage("lobby", _DummyLobby)
    scene_manager.register_stage("stage_02", Stage02Timing)
    scene_manager.switch_to("stage_02", immediate=True)
    stage = scene_manager.current_stage
    assert isinstance(stage, Stage02Timing)
    return stage, scene_manager, game_state, input_manager


class TestStage02ModuleStructure(unittest.TestCase):
    """Verifies decomposed Stage 02 modules, naming, removal of legacy files, and acyclic imports."""

    def test_decomposed_modules_import_cleanly_and_expose_expected_symbols(self):
        boss_mod = importlib.import_module("src.entities.stage_02_timing.stage_02_boss")
        boss_renderer_mod = importlib.import_module(
            "src.scenes.stage_02_timing.stage_02_boss_renderer"
        )
        renderer_mod = importlib.import_module(
            "src.scenes.stage_02_timing.stage_02_renderer"
        )
        hud_mod = importlib.import_module("src.scenes.stage_02_timing.stage_02_hud")
        scene_mod = importlib.import_module("src.scenes.stage_02_timing.stage_02_scene")

        self.assertTrue(hasattr(boss_mod, "BossDarkScythe"))
        self.assertTrue(callable(getattr(boss_renderer_mod, "draw_boss", None)))
        self.assertTrue(callable(getattr(renderer_mod, "draw_background", None)))
        self.assertTrue(callable(getattr(renderer_mod, "draw_duel_player", None)))
        self.assertTrue(hasattr(hud_mod, "DuelHUD"))
        self.assertIs(scene_mod.Stage02Timing, Stage02Timing)

    def test_legacy_stage_02_files_are_removed(self):
        stage_dir = REPO_ROOT / "src" / "scenes" / "stage_02_timing"
        self.assertFalse((stage_dir / "boss_dark_scythe.py").exists())
        self.assertFalse((stage_dir / "duel_hud.py").exists())

    def test_acyclic_layer_imports(self):
        def _imported_modules(path: Path) -> set[str]:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            mods: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        mods.add(alias.name)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    mods.add(node.module)
            return mods

        boss_path = REPO_ROOT / "src" / "entities" / "stage_02_timing" / "stage_02_boss.py"
        boss_renderer_path = (
            REPO_ROOT / "src" / "scenes" / "stage_02_timing" / "stage_02_boss_renderer.py"
        )
        renderer_path = (
            REPO_ROOT / "src" / "scenes" / "stage_02_timing" / "stage_02_renderer.py"
        )
        hud_path = REPO_ROOT / "src" / "scenes" / "stage_02_timing" / "stage_02_hud.py"

        boss_imports = _imported_modules(boss_path)
        self.assertFalse(
            any(m.startswith("src.scenes") for m in boss_imports),
            f"Entity boss module must not import scenes: {boss_imports}",
        )

        for layer3_path in (boss_renderer_path, renderer_path, hud_path):
            imports = _imported_modules(layer3_path)
            self.assertNotIn(
                "src.scenes.stage_02_timing.stage_02_scene",
                imports,
                f"{layer3_path.name} must not import stage_02_scene",
            )


class TestStage02SmokeAndShortcuts(unittest.TestCase):
    def setUp(self):
        self.surface = make_surface()

    def test_smoke_lifecycle_across_all_states(self):
        stage, _, _, input_manager = _build_stage()
        no_event = pygame.event.Event(pygame.NOEVENT)
        stage.enter("lobby")
        stage.handle_event(no_event)

        # STATE_WALK
        self.assertEqual(stage.state, Stage02Timing.STATE_WALK)
        step_stage(stage, ticks=5)
        stage.draw(self.surface)

        # STATE_CUTSCENE
        stage.state = Stage02Timing.STATE_CUTSCENE
        stage.cutscene_timer = 1.0
        step_stage(stage, ticks=3)
        stage.draw(self.surface)

        # STATE_DUEL: exercise every boss state, attack telegraph, dodge, parry, attack
        stage.state = Stage02Timing.STATE_DUEL
        for attack_type in (
            stage.boss.ATTACK_TYPE_SWEEP,
            stage.boss.ATTACK_TYPE_SLAM,
            stage.boss.ATTACK_TYPE_HIGH_SLASH,
            stage.boss.ATTACK_TYPE_COMBO,
        ):
            stage.boss.current_attack = attack_type
            for boss_state in (
                stage.boss.STATE_IDLE,
                stage.boss.STATE_WINDUP,
                stage.boss.STATE_ACTIVE,
                stage.boss.STATE_RECOVERY,
                stage.boss.STATE_STAGGERED,
            ):
                stage.boss.state = boss_state
                stage.boss.state_timer = 0.5
                stage.draw(self.surface)

        for dodge_state in (
            Stage02Timing.DODGE_NONE,
            Stage02Timing.DODGE_UP,
            Stage02Timing.DODGE_DOWN,
            Stage02Timing.DODGE_BACK,
        ):
            stage.dodge_state = dodge_state
            stage.dodge_timer = Stage02Timing.DODGE_PEAK_TIME
            stage.is_parrying = dodge_state == Stage02Timing.DODGE_NONE
            stage.is_attacking = True
            stage.draw(self.surface)

        # STATE_VICTORY before and after seal collection
        stage.state = Stage02Timing.STATE_VICTORY
        stage.seal_collected = False
        stage.draw(self.surface)
        stage.seal_collected = True
        stage.draw(self.surface)

        # STATE_GAME_OVER
        stage.state = Stage02Timing.STATE_GAME_OVER
        stage.player_hp = 0
        stage.draw(self.surface)

        clear_frame_keys(input_manager)

    def test_menu_shortcut_switches_to_lobby(self):
        stage, scene_manager, _, input_manager = _build_stage()
        press_keys(input_manager, pygame.K_ESCAPE)
        stage.update(1.0 / 60.0)
        self.assertEqual(scene_manager.transition_state, SceneManager.STATE_FADING_OUT)
        self.assertEqual(scene_manager.target_stage_id, "lobby")

    def test_reset_shortcut_behaviour_in_walk_duel_and_game_over(self):
        stage, _, _, input_manager = _build_stage()

        # In STATE_WALK, RESET restores walk_x to 60.0
        stage.walk_x = 240.0
        press_keys(input_manager, pygame.K_r)
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.state, Stage02Timing.STATE_WALK)
        self.assertEqual(stage.walk_x, 60.0)
        release_keys(input_manager, pygame.K_r)

        # In STATE_DUEL, RESET performs instant duel restart
        stage.state = Stage02Timing.STATE_DUEL
        stage.player_hp = 2
        stage.boss.hp = 40
        press_keys(input_manager, pygame.K_r)
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.state, Stage02Timing.STATE_DUEL)
        self.assertEqual(stage.player_hp, Stage02Timing.PLAYER_MAX_HP)
        self.assertEqual(stage.boss.hp, stage.boss.MAX_HP)
        release_keys(input_manager, pygame.K_r)

        # In STATE_GAME_OVER, RESET jumps straight back to STATE_DUEL
        stage.state = Stage02Timing.STATE_GAME_OVER
        stage.player_hp = 0
        press_keys(input_manager, pygame.K_r)
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.state, Stage02Timing.STATE_DUEL)
        self.assertEqual(stage.player_hp, Stage02Timing.PLAYER_MAX_HP)


class TestStage02WalkAndCutscene(unittest.TestCase):
    def test_walk_right_past_360_transitions_to_cutscene_then_duel(self):
        stage, _, _, input_manager = _build_stage()
        self.assertEqual(stage.state, Stage02Timing.STATE_WALK)
        self.assertEqual(stage.walk_x, 60.0)

        # Hold RIGHT until walk_x >= 360.0 (distance = 300, speed = 130 => ~2.31s)
        press_keys(input_manager, pygame.K_RIGHT)
        for _ in range(150):
            stage.update(1.0 / 60.0)
            clear_frame_keys(input_manager)
            if stage.state == Stage02Timing.STATE_CUTSCENE:
                break

        self.assertEqual(stage.state, Stage02Timing.STATE_CUTSCENE)
        self.assertGreaterEqual(stage.walk_x, 360.0)
        self.assertAlmostEqual(stage.cutscene_timer, 2.0, places=3)

        release_keys(input_manager, pygame.K_RIGHT)

        # Advance 2.0s cutscene timer -> transitions to STATE_DUEL
        for _ in range(130):
            stage.update(1.0 / 60.0)
            if stage.state == Stage02Timing.STATE_DUEL:
                break

        self.assertEqual(stage.state, Stage02Timing.STATE_DUEL)
        self.assertEqual(stage.hud.feedback_text, "DUELO INICIADO!")


class TestStage02DodgeDamageAndGameOver(unittest.TestCase):
    def _prepare_active_boss_strike(self, stage: Stage02Timing, attack_type: int):
        stage._start_duel_instant()
        stage.boss.current_attack = attack_type
        stage.boss.state = stage.boss.STATE_ACTIVE
        stage.boss.state_timer = 0.25
        stage.boss.strike_has_hit = False
        stage.boss.is_deflected = False

    def test_correct_directional_dodges_evade_each_telegraphed_attack(self):
        cases = [
            ("SWEEP+UP", "ATTACK_TYPE_SWEEP", pygame.K_UP, Stage02Timing.DODGE_UP),
            ("SLAM+LEFT", "ATTACK_TYPE_SLAM", pygame.K_LEFT, Stage02Timing.DODGE_BACK),
            ("HIGH_SLASH+DOWN", "ATTACK_TYPE_HIGH_SLASH", pygame.K_DOWN, Stage02Timing.DODGE_DOWN),
        ]
        for label, attack_attr, dodge_key, expected_dodge in cases:
            with self.subTest(case=label):
                stage, _, _, input_manager = _build_stage()
                attack_type = getattr(stage.boss, attack_attr)
                self._prepare_active_boss_strike(stage, attack_type)

                press_keys(input_manager, dodge_key)
                stage.update(1.0 / 60.0)

                self.assertEqual(stage.dodge_state, expected_dodge)
                self.assertEqual(stage.player_hp, Stage02Timing.PLAYER_MAX_HP)
                self.assertTrue(stage.boss.strike_has_hit)
                self.assertEqual(stage.hud.feedback_text, "DESVIO PERFEITO!")

    def test_missed_defense_reduces_hp_and_zero_hp_triggers_game_over(self):
        stage, _, _, input_manager = _build_stage()
        self._prepare_active_boss_strike(stage, stage.boss.ATTACK_TYPE_SWEEP)

        # Wrong dodge (DOWN instead of UP) takes damage
        press_keys(input_manager, pygame.K_DOWN)
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.player_hp, Stage02Timing.PLAYER_MAX_HP - 1)
        self.assertAlmostEqual(stage.invulnerable_timer, Stage02Timing.PLAYER_INVULN_TIME, places=2)
        self.assertEqual(stage.state, Stage02Timing.STATE_DUEL)
        release_keys(input_manager, pygame.K_DOWN)

        # While invulnerable, another active strike deals no damage
        stage.boss.strike_has_hit = False
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.player_hp, Stage02Timing.PLAYER_MAX_HP - 1)

        # Drop to 1 HP with no invulnerability -> next unblocked hit triggers STATE_GAME_OVER
        stage.player_hp = 1
        stage.invulnerable_timer = 0.0
        stage.dodge_state = Stage02Timing.DODGE_NONE
        stage.boss.strike_has_hit = False
        stage.boss.state = stage.boss.STATE_ACTIVE
        stage.boss.state_timer = 0.25
        clear_frame_keys(input_manager)
        stage.update(1.0 / 60.0)

        self.assertEqual(stage.player_hp, 0)
        self.assertEqual(stage.state, Stage02Timing.STATE_GAME_OVER)


class TestStage02ParryStaggerCriticalAndVictory(unittest.TestCase):
    def test_parry_drops_posture_by_35_and_staggers_at_zero(self):
        stage, _, _, input_manager = _build_stage()
        stage._start_duel_instant()

        # First parry from 100 posture -> drops by 35 (approx 65, minor recovery during tick)
        stage.boss.current_attack = stage.boss.ATTACK_TYPE_COMBO
        stage.boss.state = stage.boss.STATE_ACTIVE
        stage.boss.state_timer = 0.5
        stage.boss.strike_has_hit = False
        stage.boss.is_deflected = False

        press_keys(input_manager, pygame.K_z)
        stage.update(1.0 / 60.0)

        self.assertTrue(stage.boss.is_deflected)
        self.assertEqual(stage.boss.posture, stage.boss.MAX_POSTURE - stage.boss.POSTURE_PARRY_DAMAGE)
        self.assertEqual(stage.boss.state, stage.boss.STATE_RECOVERY)
        self.assertEqual(stage.hitstop, 3)
        self.assertEqual(stage.hud.feedback_text, "★ PARRY PERFEITO! ★")
        release_keys(input_manager, pygame.K_z)

        # Expire hitstop and parry window/cooldown, then parry from posture <= 34 -> STAGGERED
        # (accounts for 5.0/s passive posture recovery during the 1/60s tick before strike resolution)
        stage.hitstop = 0
        stage.is_parrying = False
        stage.parry_cooldown = 0.0
        stage.boss.posture = 34
        stage.boss.state = stage.boss.STATE_ACTIVE
        stage.boss.state_timer = 0.5
        stage.boss.strike_has_hit = False
        stage.boss.is_deflected = False

        press_keys(input_manager, pygame.K_z)
        stage.update(1.0 / 60.0)

        self.assertEqual(stage.boss.posture, 0)
        self.assertTrue(stage.boss.is_staggered)
        self.assertEqual(stage.boss.state, stage.boss.STATE_STAGGERED)
        self.assertAlmostEqual(stage.boss.state_timer, stage.boss.STAGGER_DURATION, places=3)

    def test_attacking_staggered_boss_deals_critical_and_defeat_allows_seal_collection(self):
        stage, _, game_state, input_manager = _build_stage()
        stage._start_duel_instant()

        # Chip hit on idle boss deals -4 HP and -12 posture
        stage.boss.state = stage.boss.STATE_IDLE
        stage.boss.state_timer = 1.0
        press_keys(input_manager, pygame.K_x)
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.boss.hp, stage.boss.MAX_HP - 4)
        self.assertAlmostEqual(stage.boss.posture, stage.boss.MAX_POSTURE - 12, delta=0.2)
        release_keys(input_manager, pygame.K_x)

        # Reset attack cooldown, stagger boss, attack -> critical -20 HP
        stage.is_attacking = False
        stage.boss.state = stage.boss.STATE_STAGGERED
        stage.boss.state_timer = 3.0
        hp_before_crit = stage.boss.hp

        press_keys(input_manager, pygame.K_x)
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.boss.hp, hp_before_crit - 20)
        self.assertEqual(stage.hitstop, 3)
        self.assertIn("-20 HP", stage.hud.feedback_text)
        release_keys(input_manager, pygame.K_x)

        # Lethal critical hit transitions to STATE_VICTORY
        stage.hitstop = 0
        stage.is_attacking = False
        stage.boss.hp = 20
        stage.boss.state = stage.boss.STATE_STAGGERED
        stage.boss.state_timer = 3.0

        press_keys(input_manager, pygame.K_x)
        stage.update(1.0 / 60.0)
        self.assertTrue(stage.boss.is_dead)
        self.assertEqual(stage.state, Stage02Timing.STATE_VICTORY)
        self.assertFalse(stage.seal_collected)
        release_keys(input_manager, pygame.K_x)

        # Clear hitstop and collect the 2nd Cosmic Seal via X
        stage.hitstop = 0
        press_keys(input_manager, pygame.K_x)
        stage.update(1.0 / 60.0)

        self.assertTrue(stage.seal_collected)
        self.assertIn("stage_02", game_state.collected_seals)
        self.assertTrue(game_state.flags.get("stage_02_cleared"))


class TestBossDarkScytheAndHUDUnit(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_boss_fsm_combo_steps_and_no_consecutive_duplicate_attack(self):
        from src.entities.stage_02_timing.stage_02_boss import BossDarkScythe

        random.seed(42)
        boss = BossDarkScythe(490.0, 285.0)
        particles = ParticleEmitter()

        # Verify _choose_next_attack never repeats the exact same attack consecutively
        prev_attack = boss.current_attack
        for _ in range(20):
            boss.state = boss.STATE_IDLE
            boss.state_timer = 0.01
            boss.update(0.02, particles)
            self.assertEqual(boss.state, boss.STATE_WINDUP)
            self.assertNotEqual(boss.current_attack, prev_attack)
            prev_attack = boss.current_attack

        # Verify combo attack steps 1 -> 2 -> 3 and resets strike flags
        boss.current_attack = boss.ATTACK_TYPE_COMBO
        boss.state = boss.STATE_WINDUP
        boss.state_timer = 0.01
        boss.update(0.02, particles)
        self.assertEqual(boss.state, boss.STATE_ACTIVE)
        self.assertEqual(boss.combo_step, 1)

        boss.strike_has_hit = True
        boss.is_deflected = True
        boss.update(boss.COMBO_STRIKE_INTERVAL + 0.01, particles)
        self.assertEqual(boss.combo_step, 2)
        self.assertFalse(boss.strike_has_hit)
        self.assertFalse(boss.is_deflected)

        boss.update(boss.COMBO_STRIKE_INTERVAL + 0.01, particles)
        self.assertEqual(boss.combo_step, 3)

        # Stagger expiry restores full posture and returns to STATE_IDLE
        shake = ScreenShake()
        boss.posture = 30
        boss.on_parried(shake, particles)
        self.assertTrue(boss.is_staggered)
        boss.update(boss.STAGGER_DURATION + 0.1, particles)
        self.assertEqual(boss.state, boss.STATE_IDLE)
        self.assertEqual(boss.posture, boss.MAX_POSTURE)

        # Lethal hit marks dead; subsequent hits return False
        self.assertTrue(boss.take_player_hit(boss.MAX_HP))
        self.assertTrue(boss.is_dead)
        self.assertFalse(boss.take_player_hit(10))

    def test_duel_hud_feedback_timer_and_offscreen_draw(self):
        from src.scenes.stage_02_timing.stage_02_hud import DuelHUD

        hud = DuelHUD()
        surface = make_surface()

        hud.trigger_feedback("TESTE", duration=0.5)
        self.assertEqual(hud.feedback_text, "TESTE")
        hud.draw(surface, player_hp=5, boss_hp=80, boss_max_hp=120, boss_posture=50, boss_max_posture=100, is_boss_staggered=False)
        hud.draw(surface, player_hp=0, boss_hp=20, boss_max_hp=120, boss_posture=0, boss_max_posture=100, is_boss_staggered=True)

        hud.update(0.6)
        self.assertEqual(hud.feedback_text, "")


class TestStage02ScaleLayer(unittest.TestCase):
    """spec-007: all drawing goes through the shared scale layer."""

    SCOPE = ('scenes/stage_02_timing', 'entities/stage_02_timing')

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

    def test_smoke_lifecycle_draws_on_scaled_canvas(self):
        with patch(__name__ + ".make_surface", lambda: Canvas((640, 360), 2)):
            smoke = TestStage02SmokeAndShortcuts("test_smoke_lifecycle_across_all_states")
            smoke.setUp()
            smoke.test_smoke_lifecycle_across_all_states()

    def test_duel_hud_texts_stay_readable(self):
        stage = TestStage02SmokeAndShortcuts("test_smoke_lifecycle_across_all_states")
        stage.setUp()
        hud, rects, panels = DuelHUD(), {}, []
        hud.trigger_feedback("DUELO REINICIADO!")
        draw_text = TextRenderer.draw_text

        def record(target, text, *args, **kwargs):
            rects[text] = draw_text(target, text, *args, **kwargs)
            return rects[text]

        with patch.object(TextRenderer, "draw_panel", side_effect=lambda s, r, **k: panels.append(r)), \
                patch.object(TextRenderer, "draw_text", side_effect=record):
            hud.draw(Canvas((640, 360), 2), 6, 10, 10, 0, 10, True)
        controls = next(r for t, r in rects.items() if t.startswith("[▲]"))
        self.assertTrue(panels[-1].contains(controls))
        # Dodge prompts are drawn from y=120 down; the banner stays between them and the bars.
        self.assertLessEqual(rects["DUELO REINICIADO!"].bottom, 110)
        posture = next(r for t, r in rects.items() if "POSTURA" in t)
        self.assertGreaterEqual(rects["DUELO REINICIADO!"].top, posture.bottom)


if __name__ == "__main__":
    unittest.main()
