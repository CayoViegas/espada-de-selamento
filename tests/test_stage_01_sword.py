"""Regression, characterization, and modular-architecture tests for Stage 01 (Sword)."""
import ast
import importlib
from pathlib import Path
import unittest
from unittest.mock import patch
import pygame

from src.core.constants import INTERNAL_WIDTH
from src.core.input_manager import InputManager
from src.core.scene_manager import SceneManager
from src.scenes.stage_01_sword.stage_01_scene import Stage01Sword
from src.shared.render import Canvas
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


class _RecordingSceneManager(SceneManager):
    """SceneManager subclass that records requested transitions."""

    def __init__(self, game_state: GameState, input_manager: InputManager):
        super().__init__(game_state, input_manager)
        self.switch_calls: list[tuple[str, bool]] = []

    def switch_to(self, stage_id: str, immediate: bool = False):
        self.switch_calls.append((stage_id, immediate))
        super().switch_to(stage_id, immediate=immediate)


def _make_stage() -> tuple[Stage01Sword, _RecordingSceneManager, GameState, InputManager]:
    init_headless_pygame()
    game_state = GameState()
    input_manager = InputManager()
    scene_manager = _RecordingSceneManager(game_state, input_manager)
    stage = Stage01Sword(scene_manager, game_state, input_manager)
    return stage, scene_manager, game_state, input_manager


class TestStage01LifecycleAndSmoke(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_smoke_lifecycle_enter_events_update_and_offscreen_draw(self):
        stage, _, _, input_manager = _make_stage()
        surface = make_surface()

        stage.enter("lobby")
        self.assertEqual(stage.current_room_index, 0)
        self.assertEqual(stage.player_hp, stage.PLAYER_MAX_HP)
        self.assertFalse(stage.is_dead)
        self.assertFalse(stage.is_stage_cleared)

        stage.handle_event(pygame.event.Event(pygame.NOEVENT))
        step_stage(stage, dt=1.0 / 60.0, ticks=5)
        stage.draw(surface)

        # Render while attacking in all four directions
        for facing in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            stage.facing = facing
            stage.is_attacking = False
            stage.attack_cooldown = 0.0
            press_keys(input_manager, pygame.K_SPACE)
            stage.update(1.0 / 60.0)
            stage.draw(surface)
            release_keys(input_manager, pygame.K_SPACE)
            clear_frame_keys(input_manager)

        # Render game over overlay
        stage.is_dead = True
        stage.draw(surface)

        # Render Room 5 altar and victory overlay
        stage.is_dead = False
        stage._load_room(4)
        stage.draw(surface)
        stage.is_stage_cleared = True
        stage.draw(surface)

    def test_menu_key_requests_lobby_transition(self):
        stage, scene_manager, _, input_manager = _make_stage()
        press_keys(input_manager, pygame.K_ESCAPE)
        stage.update(1.0 / 60.0)
        self.assertEqual(scene_manager.switch_calls, [("lobby", False)])

    def test_reset_key_restarts_dungeon_run(self):
        stage, _, _, input_manager = _make_stage()
        stage._load_room(2)
        stage.player_hp = 2
        stage.is_dead = True
        stage.is_stage_cleared = True

        press_keys(input_manager, pygame.K_r)
        stage.update(1.0 / 60.0)

        self.assertEqual(stage.current_room_index, 0)
        self.assertEqual(stage.player_hp, stage.PLAYER_MAX_HP)
        self.assertFalse(stage.is_dead)
        self.assertFalse(stage.is_stage_cleared)
        self.assertEqual(len(stage.rooms), 5)


class TestStage01DungeonStructure(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_generated_dungeon_has_five_progressive_rooms(self):
        stage, _, _, _ = _make_stage()
        rooms = stage.rooms

        self.assertEqual(len(rooms), 5)
        for idx in range(4):
            room = rooms[idx]
            self.assertEqual(room.room_index, idx)
            self.assertFalse(room.is_final_room)
            self.assertFalse(room.is_door_open)
            self.assertGreater(len(room.enemies), 0)
            self.assertTrue(all(not e.is_dead for e in room.enemies))
            self.assertGreaterEqual(len(room.solids), 4)
            self.assertGreater(len(room.pots), 0)

        final_room = rooms[4]
        self.assertEqual(final_room.room_index, 4)
        self.assertTrue(final_room.is_final_room)
        self.assertTrue(final_room.is_door_open)
        self.assertEqual(len(final_room.enemies), 0)


class TestStage01SwordCombatAndMechanics(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_sword_attack_breaks_pot_and_clears_obstacle(self):
        stage, _, _, input_manager = _make_stage()
        pot = stage.pots[0]
        self.assertFalse(pot.is_broken)

        # Position player directly left of pot, facing right
        stage.player_x = float(pot.rect.left - 10)
        stage.player_y = float(pot.rect.centery)
        stage.facing = (1, 0)
        stage.enemies.clear()

        press_keys(input_manager, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_SPACE)

        self.assertTrue(pot.is_broken)

    def test_sword_attack_destroys_dark_projectile(self):
        stage, _, _, input_manager = _make_stage()
        stage._load_room(1)
        spitter = next(e for e in stage.enemies if type(e).__name__ == "SpitterEnemy")

        # Force spitter to fire a projectile
        spitter.attack_timer = 0.01
        spitter.update(0.02, stage.player_x, stage.player_y, stage.solids, stage.projectiles)
        self.assertEqual(len(stage.projectiles), 1)
        proj = stage.projectiles[0]

        # Move projectile right in front of player and slash right
        stage.enemies.clear()
        stage.player_x = 200.0
        stage.player_y = 200.0
        stage.facing = (1, 0)
        proj.x = 216.0
        proj.y = 200.0
        proj.vx = 0.0
        proj.vy = 0.0

        press_keys(input_manager, pygame.K_j)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_j)

        self.assertTrue(proj.is_destroyed)
        self.assertEqual(len(stage.projectiles), 0)

    def test_sword_damages_and_knocks_back_enemies_without_double_hit_on_same_swing(self):
        stage, _, _, input_manager = _make_stage()
        stage._load_room(1)

        chaser = next(e for e in stage.enemies if type(e).__name__ == "ChaserEnemy")
        spitter = next(e for e in stage.enemies if type(e).__name__ == "SpitterEnemy")
        stage.enemies = [chaser, spitter]

        # Place both enemies inside the right-facing sword hitbox
        stage.player_x = 260.0
        stage.player_y = 180.0
        stage.facing = (1, 0)
        chaser.x, chaser.y = 276.0, 174.0
        spitter.x, spitter.y = 278.0, 186.0

        initial_chaser_hp = chaser.hp
        initial_spitter_hp = spitter.hp

        press_keys(input_manager, pygame.K_x)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_x)
        clear_frame_keys(input_manager)

        # Advance through hitstop and remaining active swing frames
        step_stage(stage, dt=1.0 / 60.0, ticks=8)

        # Each enemy must be damaged exactly once during the single swing
        self.assertEqual(chaser.hp, initial_chaser_hp - 1)
        self.assertEqual(spitter.hp, initial_spitter_hp - 1)
        self.assertGreater(chaser.x, 276.0)
        self.assertGreater(spitter.x, 278.0)

    def test_player_movement_blocked_by_solid_wall_and_unbroken_pot(self):
        stage, _, _, input_manager = _make_stage()
        stage.enemies.clear()
        stage.player_x = 60.0
        stage.player_y = 200.0

        press_keys(input_manager, pygame.K_a)
        step_stage(stage, dt=1.0 / 60.0, ticks=20)
        release_keys(input_manager, pygame.K_a)

        min_x = stage.ARENA_MARGIN_X + stage.PLAYER_SIZE / 2
        self.assertGreaterEqual(stage.player_x, min_x)

        # Unbroken pot blocks horizontal movement; breaking it allows passing through
        pot = stage.pots[0]
        stage.player_x = float(pot.rect.left - stage.PLAYER_SIZE / 2 - 2)
        stage.player_y = float(pot.rect.centery)

        press_keys(input_manager, pygame.K_d)
        step_stage(stage, dt=1.0 / 60.0, ticks=10)
        self.assertLessEqual(stage.player_x, float(pot.rect.left - stage.PLAYER_SIZE / 2))

        pot.is_broken = True
        step_stage(stage, dt=1.0 / 60.0, ticks=10)
        release_keys(input_manager, pygame.K_d)
        self.assertGreater(stage.player_x, float(pot.rect.left))

    def test_player_takes_damage_and_dies_at_zero_hp(self):
        stage, _, _, _ = _make_stage()
        enemy = stage.enemies[0]
        stage.player_x = enemy.x
        stage.player_y = enemy.y
        stage.invulnerable_timer = 0.0

        stage.update(1.0 / 60.0)
        self.assertEqual(stage.player_hp, stage.PLAYER_MAX_HP - 1)
        self.assertGreater(stage.invulnerable_timer, 0.0)

        # While invulnerable, another tick does not reduce HP again
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.player_hp, stage.PLAYER_MAX_HP - 1)

        # Drain remaining HP
        stage._damage_player(stage.player_hp)
        self.assertEqual(stage.player_hp, 0)
        self.assertTrue(stage.is_dead)


class TestStage01ProgressionAndSealAltar(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_clearing_enemies_unlocks_door_and_touching_door_advances_room(self):
        stage, _, _, _ = _make_stage()
        self.assertEqual(stage.current_room_index, 0)
        self.assertFalse(stage.current_room.is_door_open)

        # Touching locked door does NOT advance room
        door = stage.current_room.door_rect
        stage.player_x = float(door.centerx)
        stage.player_y = float(door.centery)
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.current_room_index, 0)
        self.assertFalse(stage.current_room.is_door_open)

        # Defeating all enemies unlocks the door; touching it advances to room 1
        for enemy in stage.enemies:
            enemy.is_dead = True
            enemy.hp = 0

        stage.update(1.0 / 60.0)
        self.assertTrue(stage.rooms[0].is_door_open)
        self.assertEqual(stage.current_room_index, 1)
        self.assertEqual(stage.facing, (0, -1))
        self.assertEqual(stage.player_x, float(INTERNAL_WIDTH // 2))

    def test_touching_room_five_altar_clears_stage_and_collects_seal(self):
        stage, _, game_state, _ = _make_stage()
        stage._load_room(4)
        self.assertTrue(stage.current_room.is_final_room)
        self.assertFalse(stage.is_stage_cleared)
        self.assertEqual(game_state.seals_collected, 0)

        # Move player onto the altar rect (INTERNAL_WIDTH // 2 - 24, 130, 48, 36)
        stage.player_x = float(INTERNAL_WIDTH // 2)
        stage.player_y = 148.0
        stage.update(1.0 / 60.0)

        self.assertTrue(stage.is_stage_cleared)
        self.assertIn("stage_01", game_state.collected_seals)
        self.assertEqual(game_state.seals_collected, 1)
        self.assertTrue(game_state.flags.get("stage_01_cleared"))


class TestStage01ModularArchitectureAndUnits(unittest.TestCase):
    """Verifies decomposed modules, standalone entity/system behavior, and strict DAG."""

    def setUp(self):
        init_headless_pygame()

    def test_modular_packages_import_cleanly_and_legacy_room_generator_removed(self):
        objects_mod = importlib.import_module("src.entities.stage_01_sword.stage_01_objects")
        enemies_mod = importlib.import_module("src.entities.stage_01_sword.stage_01_enemies")
        gen_mod = importlib.import_module("src.systems.stage_01_sword.stage_01_room_generator")
        renderer_mod = importlib.import_module("src.scenes.stage_01_sword.stage_01_renderer")

        for attr in ("SolidObstacle", "BreakablePot", "DarkProjectile"):
            self.assertTrue(hasattr(objects_mod, attr), f"Missing {attr} in stage_01_objects")
        for attr in ("BaseEnemy", "ChaserEnemy", "SpitterEnemy"):
            self.assertTrue(hasattr(enemies_mod, attr), f"Missing {attr} in stage_01_enemies")
        for attr in ("RoomData", "RoomGenerator"):
            self.assertTrue(hasattr(gen_mod, attr), f"Missing {attr} in stage_01_room_generator")
        self.assertTrue(hasattr(renderer_mod, "draw_stage_01"))

        legacy_gen = REPO_ROOT / "src" / "scenes" / "stage_01_sword" / "room_generator.py"
        self.assertFalse(legacy_gen.exists(), "Legacy room_generator.py must be removed.")

    def test_room_generator_system_standalone(self):
        from src.systems.stage_01_sword.stage_01_room_generator import RoomData, RoomGenerator

        rooms = RoomGenerator.generate_dungeon()
        self.assertEqual(len(rooms), RoomGenerator.TOTAL_ROOMS)
        self.assertTrue(all(isinstance(room, RoomData) for room in rooms))
        self.assertTrue(rooms[4].is_final_room)
        self.assertTrue(rooms[4].is_door_open)
        for idx in range(4):
            self.assertFalse(rooms[idx].is_final_room)
            self.assertFalse(rooms[idx].is_door_open)
            self.assertGreater(len(rooms[idx].enemies), 0)

    def test_entities_standalone_physics_and_drawing(self):
        from src.entities.stage_01_sword.stage_01_enemies import ChaserEnemy, SpitterEnemy
        from src.entities.stage_01_sword.stage_01_objects import (
            BreakablePot,
            DarkProjectile,
            SolidObstacle,
        )

        surface = make_surface()
        wall = SolidObstacle(pygame.Rect(100, 100, 32, 32))
        pot = BreakablePot(160, 160)
        wall.draw(surface)
        pot.draw(surface)

        proj = DarkProjectile(200.0, 200.0, 260.0, 200.0)
        self.assertTrue(proj.update(0.1, [wall.rect]))
        proj.draw(surface)
        # Out-of-bounds destroys projectile
        proj.x = -20.0
        self.assertFalse(proj.update(0.1, []))
        self.assertTrue(proj.is_destroyed)

        chaser = ChaserEnemy(220.0, 220.0)
        chaser.update(0.1, 300.0, 220.0, [wall.rect])
        self.assertGreater(chaser.x, 220.0)
        chaser.draw(surface)

        spitter = SpitterEnemy(300.0, 220.0)
        projectiles: list[DarkProjectile] = []
        spitter.attack_timer = 0.05
        spitter.update(0.1, 150.0, 220.0, [wall.rect], projectiles)
        self.assertEqual(len(projectiles), 1)
        spitter.draw(surface)

    def test_strict_dag_and_no_lazy_or_circular_imports(self):
        files = {
            "objects": REPO_ROOT / "src" / "entities" / "stage_01_sword" / "stage_01_objects.py",
            "enemies": REPO_ROOT / "src" / "entities" / "stage_01_sword" / "stage_01_enemies.py",
            "generator": REPO_ROOT / "src" / "systems" / "stage_01_sword" / "stage_01_room_generator.py",
            "renderer": REPO_ROOT / "src" / "scenes" / "stage_01_sword" / "stage_01_renderer.py",
            "scene": REPO_ROOT / "src" / "scenes" / "stage_01_sword" / "stage_01_scene.py",
        }

        def _collect_imports(path: Path) -> tuple[list[str], list[str]]:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            top_level: list[str] = []
            nested: list[str] = []

            for node in tree.body:
                if isinstance(node, ast.Import):
                    top_level.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top_level.append(node.module)

            top_ids = {id(n) for n in tree.body}
            for node in ast.walk(tree):
                if id(node) in top_ids:
                    continue
                if isinstance(node, ast.Import):
                    nested.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    nested.append(node.module)
            return top_level, nested

        for name, path in files.items():
            self.assertTrue(path.is_file(), f"Missing expected module file: {path}")
            top_imports, nested_imports = _collect_imports(path)
            self.assertEqual(
                nested_imports,
                [],
                f"Module '{name}' must not use lazy/nested imports: {nested_imports}",
            )

            if name == "objects":
                self.assertFalse(any("stage_01_enemies" in m or "src.systems" in m or "src.scenes" in m for m in top_imports))
            elif name == "enemies":
                self.assertFalse(any("src.systems" in m or "src.scenes" in m for m in top_imports))
            elif name == "generator":
                self.assertFalse(any("src.scenes" in m for m in top_imports))
            elif name == "renderer":
                self.assertFalse(any("stage_01_scene" in m or "src.systems" in m for m in top_imports))
            elif name == "scene":
                self.assertIn("src.systems.stage_01_sword.stage_01_room_generator", top_imports)
                self.assertIn("src.scenes.stage_01_sword.stage_01_renderer", top_imports)


class TestStage01ScaleLayer(unittest.TestCase):
    """spec-007: all drawing goes through the shared scale layer."""

    SCOPE = ('scenes/stage_01_sword', 'entities/stage_01_sword', 'systems/stage_01_sword')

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
        stage.enter("lobby")
        canvas = Canvas((640, 360), 2)
        for room in range(len(stage.rooms)):
            stage._load_room(room)
            for facing in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                stage.facing, stage.is_attacking = facing, True
                stage.draw(canvas)
        stage.is_dead = True
        stage.draw(canvas)
        stage.is_dead, stage.is_stage_cleared = False, True
        stage.draw(canvas)

    def test_hud_panel_does_not_cover_north_door(self):
        stage, _, _, _ = _make_stage()
        stage.enter("lobby")
        with patch.object(TextRenderer, "draw_panel") as panel:
            stage.draw(make_surface())
        self.assertFalse(panel.call_args_list[0].args[1].colliderect(stage.current_room.door_rect))


if __name__ == "__main__":
    unittest.main()
