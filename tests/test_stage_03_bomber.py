"""Regression, characterization, and modular-architecture tests for Stage 03 (Bomber)."""
import ast
import importlib
from pathlib import Path
import random
import unittest
from unittest import mock
import pygame

from src.core.input_manager import InputManager
from src.shared.render import Canvas
from src.shared.ui.text_renderer import TextRenderer
from src.core.scene_manager import SceneManager
from src.scenes.stage_03_bomber.stage_03_scene import Stage03Bomber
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


def _make_stage() -> tuple[Stage03Bomber, _RecordingSceneManager, GameState, InputManager]:
    init_headless_pygame()
    game_state = GameState()
    input_manager = InputManager()
    scene_manager = _RecordingSceneManager(game_state, input_manager)
    stage = Stage03Bomber(scene_manager, game_state, input_manager)
    return stage, scene_manager, game_state, input_manager


class TestStage03LifecycleAndSmoke(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_smoke_lifecycle_enter_events_update_and_offscreen_draw(self):
        stage, _, _, input_manager = _make_stage()
        surface = make_surface()

        stage.enter("lobby")
        self.assertEqual(stage.current_glade_id, "entrance")
        self.assertEqual(stage.player_hp, stage.PLAYER_MAX_HP)
        self.assertFalse(stage.is_dead)
        self.assertFalse(stage.seal_collected)

        stage.handle_event(pygame.event.Event(pygame.NOEVENT))
        step_stage(stage, dt=1.0 / 60.0, ticks=5)
        stage.draw(surface)

        # Render entrance with planted rune, explosion, and all four power-up types
        from src.entities.stage_03_bomber.stage_03_items import ExplosionFlame, PowerUp

        stage.powerups.extend([
            PowerUp(3, 8, PowerUp.TYPE_FIRE),
            PowerUp(4, 8, PowerUp.TYPE_BOMB),
            PowerUp(8, 8, PowerUp.TYPE_SPEED),
            PowerUp(9, 8, PowerUp.TYPE_HEART),
        ])
        stage.active_explosions.append(ExplosionFlame(5, 8, [(5, 8), (5, 7), (4, 8)]))
        press_keys(input_manager, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_SPACE)
        clear_frame_keys(input_manager)
        stage.draw(surface)

        # Render combat glade (hard_1) with secret tree closed and then opened
        stage._load_glade("hard_1")
        step_stage(stage, dt=1.0 / 60.0, ticks=3)
        stage.draw(surface)
        stage.grid[6][12] = stage.TILE_PATH
        stage.glade_states["hard_1"]["secret_opened"] = True
        stage.draw(surface)

        # Render transition fade overlay
        stage.transition_phase = 1
        stage.transition_timer = 0.08
        stage.draw(surface)
        stage.transition_phase = 0

        # Render altar glade, seal prompt, victory overlay, and game-over overlay
        stage._load_glade("altar")
        stage.draw(surface)
        stage.tile_x, stage.tile_y = stage.ALTAR_TILE_X, stage.ALTAR_TILE_Y + 1
        stage._update_pixel_position()
        stage.draw(surface)

        stage.seal_collected = True
        stage.draw(surface)
        stage.seal_collected = False
        stage.is_dead = True
        stage.draw(surface)

    def test_menu_key_requests_lobby_transition(self):
        stage, scene_manager, _, input_manager = _make_stage()
        press_keys(input_manager, pygame.K_ESCAPE)
        stage.update(1.0 / 60.0)
        self.assertEqual(scene_manager.switch_calls, [("lobby", False)])

    def test_reset_key_restarts_forest_run(self):
        stage, _, _, input_manager = _make_stage()
        stage._load_glade("hard_1")
        stage.player_hp = 1
        stage.max_runes = 3
        stage.blast_radius = 4
        stage.is_dead = True
        stage.seal_collected = True

        press_keys(input_manager, pygame.K_r)
        stage.update(1.0 / 60.0)

        self.assertEqual(stage.current_glade_id, "entrance")
        self.assertEqual(stage.player_hp, stage.PLAYER_MAX_HP)
        self.assertEqual(stage.max_runes, stage.DEFAULT_MAX_RUNES)
        self.assertEqual(stage.blast_radius, stage.DEFAULT_BLAST_RADIUS)
        self.assertFalse(stage.is_dead)
        self.assertFalse(stage.seal_collected)


class TestStage03GladeMapsAndDeterminism(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_forest_has_all_five_glades_and_deterministic_grids(self):
        stage, _, _, _ = _make_stage()
        expected_ids = {"entrance", "easy_1", "easy_2", "hard_1", "altar"}
        self.assertEqual(set(stage.glades.keys()), expected_ids)

        # Grids built for the same glade across fresh runs must be identical
        stage2, _, _, _ = _make_stage()
        for gid in expected_ids:
            stage._load_glade(gid)
            stage2._load_glade(gid)
            self.assertEqual(stage.grid, stage2.grid, f"Grid mismatch for glade '{gid}'")
            self.assertEqual(len(stage.grid), stage.GRID_ROWS)
            self.assertTrue(all(len(row) == stage.GRID_COLS for row in stage.grid))

            # Non-secret exits must be TILE_PATH and their inward spawn corridor must be walkable
            for ex in stage.glades[gid].exits:
                if ex.is_secret:
                    self.assertEqual(stage.grid[ex.tile_y][ex.tile_x], stage.TILE_SECRET_TREE)
                else:
                    self.assertEqual(stage.grid[ex.tile_y][ex.tile_x], stage.TILE_PATH)

    def test_hard_1_has_secret_tree_at_12_6_and_altar_has_altar_tile(self):
        stage, _, _, _ = _make_stage()
        stage._load_glade("hard_1")
        self.assertEqual(stage.grid[6][12], stage.TILE_SECRET_TREE)

        stage._load_glade("altar")
        self.assertEqual(stage.grid[stage.ALTAR_TILE_Y][stage.ALTAR_TILE_X], stage.TILE_ALTAR)


class TestStage03LightRunesAndBombSystem(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_rune_planting_respects_max_runes_and_becomes_solid_after_exit(self):
        stage, _, _, input_manager = _make_stage()
        stage.tile_x, stage.tile_y = 6, 8
        stage._update_pixel_position()
        stage.max_runes = 1

        # Plant first rune
        press_keys(input_manager, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_SPACE)
        clear_frame_keys(input_manager)

        self.assertEqual(len(stage.active_runes), 1)
        rune = stage.active_runes[0]
        self.assertEqual((rune.tile_x, rune.tile_y), (6, 8))
        self.assertFalse(rune.is_solid_for_player)

        # Walk south one tile (6, 8) -> (6, 9)
        press_keys(input_manager, pygame.K_s)
        step_stage(stage, dt=1.0 / 60.0, ticks=15)
        release_keys(input_manager, pygame.K_s)
        clear_frame_keys(input_manager)

        self.assertEqual((stage.tile_x, stage.tile_y), (6, 9))
        self.assertTrue(rune.is_solid_for_player)
        self.assertFalse(stage._is_walkable(6, 8))

        # With max_runes == 1, planting a second rune is blocked
        press_keys(input_manager, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_SPACE)
        self.assertEqual(len(stage.active_runes), 1)

    def test_cross_detonation_breaks_destructible_blocks_and_chains_runes(self):
        stage, _, _, input_manager = _make_stage()
        stage._load_glade("entrance")
        stage.max_runes = 3
        stage.blast_radius = 2

        # Clear interior around (5, 5) and place a destructible trunk + bush + chained rune
        for r in range(3, 8):
            for c in range(3, 8):
                stage.grid[r][c] = stage.TILE_FLOOR
        stage.grid[5][7] = stage.TILE_BLOCK_TRUNK
        stage.grid[3][5] = stage.TILE_BLOCK_BUSH

        # Move hero out of the blast zone after planting runes
        stage.tile_x, stage.tile_y = 5, 5
        stage._update_pixel_position()
        press_keys(input_manager, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_SPACE)
        clear_frame_keys(input_manager)

        # Plant second rune at (5, 6) within blast radius of first rune
        stage.tile_x, stage.tile_y = 5, 6
        stage._update_pixel_position()
        press_keys(input_manager, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_SPACE)
        clear_frame_keys(input_manager)

        # Park player safely far from blast
        stage.tile_x, stage.tile_y = 1, 10
        stage._update_pixel_position()

        self.assertEqual(len(stage.active_runes), 2)
        first_rune, second_rune = stage.active_runes[0], stage.active_runes[1]
        first_rune.fuse_timer = 0.01
        second_rune.fuse_timer = 2.0  # Would not expire on its own yet

        random.seed(42)
        stage.update(0.02)

        # Both runes detonated via chain reaction; both destructible blocks cleared
        self.assertEqual(len(stage.active_runes), 0)
        self.assertEqual(len(stage.active_explosions), 2)
        self.assertEqual(stage.grid[5][7], stage.TILE_FLOOR)
        self.assertEqual(stage.grid[3][5], stage.TILE_FLOOR)

    def test_rune_blast_opens_secret_tree_in_hard_1(self):
        stage, _, _, input_manager = _make_stage()
        stage._load_glade("hard_1")
        stage.enemies.clear()
        stage.grid[6][11] = stage.TILE_FLOOR
        self.assertEqual(stage.grid[6][12], stage.TILE_SECRET_TREE)

        secret_exit = stage._find_exit_at(12, 6)
        self.assertIsNotNone(secret_exit)
        self.assertFalse(stage._is_exit_unlocked(secret_exit))

        # Plant rune right next to the secret tree at (11, 6), then move hero away
        stage.tile_x, stage.tile_y = 11, 6
        stage._update_pixel_position()
        press_keys(input_manager, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_SPACE)
        clear_frame_keys(input_manager)

        stage.tile_x, stage.tile_y = 1, 6
        stage._update_pixel_position()
        stage.active_runes[0].fuse_timer = 0.01
        stage.update(0.02)

        self.assertEqual(stage.grid[6][12], stage.TILE_PATH)
        self.assertTrue(stage.glade_states["hard_1"]["secret_opened"])
        self.assertTrue(stage._is_exit_unlocked(secret_exit))

    def test_powerup_application_and_blast_damage_to_player(self):
        stage, _, _, _ = _make_stage()
        stage.player_hp = 2
        start_radius = stage.blast_radius
        start_runes = stage.max_runes
        start_speed = stage.tiles_per_second

        stage._apply_powerup("fire")
        stage._apply_powerup("bomb")
        stage._apply_powerup("speed")
        stage._apply_powerup("heart")

        self.assertEqual(stage.blast_radius, start_radius + 1)
        self.assertEqual(stage.max_runes, start_runes + 1)
        self.assertGreater(stage.tiles_per_second, start_speed)
        self.assertEqual(stage.player_hp, 3)

        # Standing in an active explosion damages player once per invulnerability window
        from src.entities.stage_03_bomber.stage_03_items import ExplosionFlame

        stage.tile_x, stage.tile_y = 6, 8
        stage._update_pixel_position()
        stage.invulnerable_timer = 0.0
        stage.active_explosions.append(ExplosionFlame(6, 8, [(6, 8)]))
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.player_hp, 2)
        self.assertGreater(stage.invulnerable_timer, 0.0)

    def test_powerup_pickup_persists_across_glades_and_old_powerup_incinerates(self):
        from src.entities.stage_03_bomber.stage_03_items import LightRune, PowerUp
        from src.systems.stage_03_bomber.stage_03_bomb_system import detonate_rune

        stage, _, _, input_manager = _make_stage()
        stage.tile_x, stage.tile_y = 6, 8
        stage._update_pixel_position()
        stage.powerups.append(PowerUp(6, 9, PowerUp.TYPE_FIRE))

        # Walk onto (6, 9) to collect the fire power-up
        press_keys(input_manager, pygame.K_s)
        step_stage(stage, dt=1.0 / 60.0, ticks=15)
        release_keys(input_manager, pygame.K_s)
        clear_frame_keys(input_manager)

        self.assertEqual(stage.blast_radius, stage.DEFAULT_BLAST_RADIUS + 1)
        self.assertEqual(len(stage.powerups), 0)

        # Upgrades persist when transitioning to another glade
        stage._load_glade("easy_1")
        self.assertEqual(stage.blast_radius, stage.DEFAULT_BLAST_RADIUS + 1)

        # Old exposed power-up past grace period is incinerated; fresh one is spared
        stage.grid[6][5] = stage.TILE_FLOOR
        stage.grid[6][6] = stage.TILE_FLOOR
        stage.grid[6][7] = stage.TILE_FLOOR
        old_pu = PowerUp(5, 6, PowerUp.TYPE_BOMB)
        old_pu.anim_time = PowerUp.INCINERATE_GRACE_TIME + 0.5
        fresh_pu = PowerUp(7, 6, PowerUp.TYPE_SPEED)
        fresh_pu.anim_time = 0.1
        stage.powerups.extend([old_pu, fresh_pu])

        rune = LightRune(6, 6, blast_radius=1)
        stage.active_runes.append(rune)
        detonate_rune(stage, rune)

        self.assertNotIn(old_pu, stage.powerups)
        self.assertIn(fresh_pu, stage.powerups)


class TestStage03EnemiesAndGladeUnlock(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_patrol_beetle_patrols_walkable_tiles(self):
        stage, _, _, _ = _make_stage()
        stage._load_glade("easy_1")
        beetle = stage.enemies[0]
        self.assertEqual(type(beetle).__name__, "PatrolBeetle")

        # Keep player away so no contact damage occurs
        stage.tile_x, stage.tile_y = 11, 6
        stage._update_pixel_position()

        start_pos = (beetle.tile_x, beetle.tile_y)
        random.seed(123)
        step_stage(stage, dt=1.0 / 60.0, ticks=40)

        self.assertNotEqual((beetle.tile_x, beetle.tile_y), start_pos)
        self.assertTrue(stage._is_enemy_walkable(beetle.tile_x, beetle.tile_y))

    def test_echo_stalker_chases_via_line_of_sight_and_bfs(self):
        stage, _, _, _ = _make_stage()
        stage._load_glade("hard_1")
        stalker = next(e for e in stage.enemies if type(e).__name__ == "EchoStalker")

        # Clear an open corridor for direct LOS chase
        for c in range(2, 10):
            stage.grid[5][c] = stage.TILE_FLOOR
        stalker.tile_x, stalker.tile_y = 7, 5
        stalker.is_moving = False
        stalker._snap_pixel_position()

        stalker.update(0.05, (3, 5), stage._is_enemy_walkable)
        self.assertTrue(stalker.is_chasing)
        self.assertEqual(stalker.facing, (-1, 0))
        self.assertEqual(stalker.current_speed, stalker.CHASE_SPEED)

        # Now place player around a corner (no direct LOS) within BFS range
        for r in range(3, 8):
            for c in range(3, 8):
                stage.grid[r][c] = stage.TILE_FLOOR
        stage.grid[5][5] = stage.TILE_WALL_PILLAR  # Pillar blocks straight diagonal / direct line
        stalker.tile_x, stalker.tile_y = 7, 5
        stalker.is_moving = False
        stalker.is_chasing = False
        stalker._snap_pixel_position()

        stalker.update(0.05, (5, 3), stage._is_enemy_walkable)
        self.assertTrue(stalker.is_chasing)
        self.assertIn(stalker.facing, ((0, -1), (-1, 0)))

    def test_enemy_contact_damages_player_until_death_and_blast_kills_enemy(self):
        from src.entities.stage_03_bomber.stage_03_items import ExplosionFlame

        stage, _, _, _ = _make_stage()
        stage._load_glade("easy_1")
        beetle = stage.enemies[0]

        # Explosion overlapping enemy tile eliminates it
        stage.active_explosions.append(ExplosionFlame(beetle.tile_x, beetle.tile_y, [(beetle.tile_x, beetle.tile_y)]))
        stage.update(1.0 / 60.0)
        self.assertTrue(beetle.is_dead)

        # Enemy contact damages player and zero HP marks player dead
        survivor = next(e for e in stage.enemies if not e.is_dead)
        stage.tile_x, stage.tile_y = survivor.tile_x, survivor.tile_y
        stage._update_pixel_position()
        stage.player_hp = 1
        stage.invulnerable_timer = 0.0

        stage.update(1.0 / 60.0)
        self.assertEqual(stage.player_hp, 0)
        self.assertTrue(stage.is_dead)

    def test_clearing_enemies_unlocks_requires_clear_exits(self):
        stage, _, _, input_manager = _make_stage()
        stage._load_glade("easy_1")
        north_exit = stage._find_exit_at(6, 0)
        self.assertIsNotNone(north_exit)
        self.assertTrue(north_exit.requires_clear)
        self.assertFalse(stage.all_enemies_cleared)
        self.assertFalse(stage._is_exit_unlocked(north_exit))

        # Kill all enemies via rune blast
        for enemy in stage.enemies:
            stage._kill_enemy(enemy)

        self.assertTrue(stage.all_enemies_cleared)
        self.assertTrue(stage.glade_states["easy_1"]["is_cleared"])
        self.assertTrue(stage._is_exit_unlocked(north_exit))

        # Stepping north onto the unlocked exit starts glade transition to easy_2
        stage.tile_x, stage.tile_y = 6, 1
        stage._update_pixel_position()
        press_keys(input_manager, pygame.K_w)
        step_stage(stage, dt=1.0 / 60.0, ticks=20)
        release_keys(input_manager, pygame.K_w)

        self.assertEqual(stage.transition_phase, 1)
        self.assertIsNotNone(stage.pending_exit)
        self.assertEqual(stage.pending_exit.target_glade_id, "easy_2")

        # Complete transition fade out + fade in
        step_stage(stage, dt=0.05, ticks=10)
        self.assertEqual(stage.current_glade_id, "easy_2")
        self.assertEqual(stage.transition_phase, 0)


class TestStage03AltarAndSecretWarp(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_interacting_at_altar_collects_third_seal(self):
        stage, _, game_state, input_manager = _make_stage()
        stage._load_glade("altar")

        # Far from altar: pressing interact does NOT collect seal
        stage.tile_x, stage.tile_y = 6, 11
        stage._update_pixel_position()
        press_keys(input_manager, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_SPACE)
        clear_frame_keys(input_manager)
        self.assertFalse(stage.seal_collected)
        self.assertEqual(game_state.seals_collected, 0)

        # Adjacent to altar (6, 6): interacting collects seal "stage_03"
        stage.tile_x, stage.tile_y = stage.ALTAR_TILE_X, stage.ALTAR_TILE_Y + 1
        stage._update_pixel_position()
        press_keys(input_manager, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(input_manager, pygame.K_SPACE)

        self.assertTrue(stage.seal_collected)
        self.assertIn("stage_03", game_state.collected_seals)
        self.assertEqual(game_state.seals_collected, 1)
        self.assertTrue(game_state.flags.get("stage_03_cleared"))

    def test_taking_opened_secret_exit_in_hard_1_warps_to_lobby_with_flags(self):
        stage, scene_manager, game_state, input_manager = _make_stage()
        stage._load_glade("hard_1")
        stage.enemies.clear()

        # Open secret tree at (12, 6) and position hero at (11, 6)
        stage.grid[6][11] = stage.TILE_FLOOR
        stage.grid[6][12] = stage.TILE_PATH
        stage.glade_states["hard_1"]["secret_opened"] = True
        stage.tile_x, stage.tile_y = 11, 6
        stage._update_pixel_position()

        # Walk east onto the opened secret path (12, 6)
        press_keys(input_manager, pygame.K_d)
        step_stage(stage, dt=1.0 / 60.0, ticks=20)
        release_keys(input_manager, pygame.K_d)
        clear_frame_keys(input_manager)

        self.assertEqual(stage.transition_phase, 1)

        # Advance past fade-out midpoint to execute lobby secret warp
        step_stage(stage, dt=0.05, ticks=6)

        self.assertTrue(game_state.flags.get("stage_03_secret_warp"))
        self.assertTrue(game_state.flags.get("secret_02_unlocked"))
        self.assertFalse(game_state.flags.get("secret_03_unlocked"))
        self.assertEqual(scene_manager.switch_calls, [("lobby", False)])

    def test_route_taken_tracks_hard_route_to_altar(self):
        stage, _, _, input_manager = _make_stage()
        stage._load_glade("hard_1")
        for enemy in stage.enemies:
            stage._kill_enemy(enemy)

        stage.tile_x, stage.tile_y = 6, 1
        stage._update_pixel_position()
        press_keys(input_manager, pygame.K_w)
        step_stage(stage, dt=1.0 / 60.0, ticks=20)
        release_keys(input_manager, pygame.K_w)
        step_stage(stage, dt=0.05, ticks=10)

        self.assertEqual(stage.current_glade_id, "altar")
        self.assertIn("Difícil", stage.route_taken)


class TestStage03ModularArchitectureAndUnits(unittest.TestCase):
    """Verifies decomposed modules, standalone entity/system behavior, and strict DAG."""

    def setUp(self):
        init_headless_pygame()

    def test_modular_packages_import_cleanly_and_legacy_files_removed(self):
        enemies_mod = importlib.import_module("src.entities.stage_03_bomber.stage_03_enemies")
        items_mod = importlib.import_module("src.entities.stage_03_bomber.stage_03_items")
        maps_mod = importlib.import_module("src.systems.stage_03_bomber.stage_03_glade_maps")
        bomb_mod = importlib.import_module("src.systems.stage_03_bomber.stage_03_bomb_system")
        renderer_mod = importlib.import_module("src.scenes.stage_03_bomber.stage_03_renderer")
        hud_mod = importlib.import_module("src.scenes.stage_03_bomber.stage_03_hud")

        for attr in ("GridEnemy", "PatrolBeetle", "EchoStalker"):
            self.assertTrue(hasattr(enemies_mod, attr), f"Missing {attr} in stage_03_enemies")
        for attr in ("LightRune", "ExplosionFlame", "PowerUp"):
            self.assertTrue(hasattr(items_mod, attr), f"Missing {attr} in stage_03_items")
        for attr in ("GladeExit", "GladeConfig", "get_forest_glades", "build_glade_grid", "TILE_SECRET_TREE"):
            self.assertTrue(hasattr(maps_mod, attr), f"Missing {attr} in stage_03_glade_maps")
        for attr in ("check_rune_placement", "update_runes", "detonate_rune", "update_explosions"):
            self.assertTrue(hasattr(bomb_mod, attr), f"Missing {attr} in stage_03_bomb_system")
        for attr in ("build_canopy_backdrop", "draw_stage_03_world"):
            self.assertTrue(hasattr(renderer_mod, attr), f"Missing {attr} in stage_03_renderer")
        for attr in ("draw_route_minimap", "draw_hud", "draw_stage_03_overlays"):
            self.assertTrue(hasattr(hud_mod, attr), f"Missing {attr} in stage_03_hud")

        legacy_enemies = REPO_ROOT / "src" / "scenes" / "stage_03_bomber" / "enemies.py"
        legacy_maps = REPO_ROOT / "src" / "scenes" / "stage_03_bomber" / "glade_maps.py"
        self.assertFalse(legacy_enemies.exists(), "Legacy enemies.py must be removed.")
        self.assertFalse(legacy_maps.exists(), "Legacy glade_maps.py must be removed.")

    def test_glade_maps_and_items_standalone(self):
        from src.entities.stage_03_bomber.stage_03_items import ExplosionFlame, LightRune, PowerUp
        from src.systems.stage_03_bomber.stage_03_glade_maps import (
            TILE_SECRET_TREE,
            build_glade_grid,
            get_forest_glades,
        )

        glades = get_forest_glades()
        self.assertEqual(set(glades.keys()), {"entrance", "easy_1", "easy_2", "hard_1", "altar"})
        hard_grid_a = build_glade_grid(glades["hard_1"])
        hard_grid_b = build_glade_grid(glades["hard_1"])
        self.assertEqual(hard_grid_a, hard_grid_b)
        self.assertEqual(hard_grid_a[6][12], TILE_SECRET_TREE)

        rune = LightRune(4, 4, blast_radius=2)
        self.assertFalse(rune.is_imminent)
        self.assertFalse(rune.update(1.7))
        self.assertTrue(rune.is_imminent)
        self.assertTrue(rune.update(1.0))
        self.assertTrue(rune.is_detonated)

        flame = ExplosionFlame(4, 4, [(4, 4), (4, 5)])
        self.assertFalse(flame.is_expired)
        flame.update(ExplosionFlame.DURATION + 0.01)
        self.assertTrue(flame.is_expired)

        pu = PowerUp(3, 3, PowerUp.TYPE_FIRE)
        pu.update(0.5)
        self.assertAlmostEqual(pu.anim_time, 0.5)

    def test_strict_dag_and_no_lazy_or_circular_imports(self):
        files = {
            "enemies": REPO_ROOT / "src" / "entities" / "stage_03_bomber" / "stage_03_enemies.py",
            "items": REPO_ROOT / "src" / "entities" / "stage_03_bomber" / "stage_03_items.py",
            "glade_maps": REPO_ROOT / "src" / "systems" / "stage_03_bomber" / "stage_03_glade_maps.py",
            "bomb_system": REPO_ROOT / "src" / "systems" / "stage_03_bomber" / "stage_03_bomb_system.py",
            "renderer": REPO_ROOT / "src" / "scenes" / "stage_03_bomber" / "stage_03_renderer.py",
            "hud": REPO_ROOT / "src" / "scenes" / "stage_03_bomber" / "stage_03_hud.py",
            "scene": REPO_ROOT / "src" / "scenes" / "stage_03_bomber" / "stage_03_scene.py",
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

            if name in ("enemies", "items"):
                self.assertFalse(any("src.systems" in m or "src.scenes" in m for m in top_imports))
            elif name == "glade_maps":
                self.assertFalse(any("src.scenes" in m or "src.entities" in m for m in top_imports))
            elif name == "bomb_system":
                self.assertFalse(any("src.scenes" in m for m in top_imports))
            elif name in ("renderer", "hud"):
                self.assertFalse(any("stage_03_scene" in m or "src.systems" in m for m in top_imports))
            elif name == "scene":
                self.assertIn("src.systems.stage_03_bomber.stage_03_glade_maps", top_imports)
                self.assertIn("src.systems.stage_03_bomber.stage_03_bomb_system", top_imports)
                self.assertIn("src.scenes.stage_03_bomber.stage_03_renderer", top_imports)
                self.assertIn("src.scenes.stage_03_bomber.stage_03_hud", top_imports)


class TestStage03HdRendering(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_scope_files_draw_only_through_shared_render_layer(self):
        for folder in ("entities", "scenes"):
            for path in (REPO_ROOT / "src" / folder / "stage_03_bomber").glob("*.py"):
                source = path.read_text(encoding="utf-8")
                for banned in ("pygame.draw.", "pygame.Surface(", ".render(", "scale_of(surface) *"):
                    self.assertNotIn(banned, source, f"{banned} in {path.name}")

    def test_draws_every_screen_on_scaled_canvas_and_back(self):
        stage, _, _, _ = _make_stage()
        stage.enter("lobby")
        canvas = Canvas((640, 360), 2)
        for glade_id in ("entrance", "easy_1", "hard_1", "altar"):
            stage._load_glade(glade_id)
            stage.particles.burst(200, 100, count=3)
            stage.draw(canvas)
            self.assertEqual(stage.canopy_surface.scale, 2)
        stage.seal_collected = True
        stage.draw(canvas)
        stage.seal_collected, stage.is_dead, stage.transition_phase = False, True, 1
        stage.draw(canvas)
        stage.draw(make_surface())
        self.assertIsInstance(stage.canopy_surface, pygame.Surface)

    def test_feedback_banner_is_whole_and_clear_of_other_panels(self):
        stage, _, _, _ = _make_stage()
        stage.enter("lobby")
        surface = make_surface()
        messages = (
            "ESCOLHA SUA ROTA: FÁCIL (◄) OU DIFÍCIL (►)",
            "★ CLAREIRA LIMPA! TRILHA DESBLOQUEADA! ★",
        )
        for message in messages:
            stage.trigger_feedback(message)
            panels, texts = [], {}
            real_panel, real_text = TextRenderer.draw_panel, TextRenderer.draw_text

            def panel(target, rect, *args, **kwargs):
                panels.append(pygame.Rect(rect))
                real_panel(target, rect, *args, **kwargs)

            def text(target, value, *args, **kwargs):
                texts[value] = real_text(target, value, *args, **kwargs)
                return texts[value]

            with mock.patch.object(TextRenderer, "draw_panel", panel), mock.patch.object(TextRenderer, "draw_text", text):
                stage.draw(surface)

            drawn = texts[message]
            banner = next(p for p in panels if p.collidepoint(drawn.center))
            self.assertTrue(banner.inflate(-2, -2).contains(drawn), f"{drawn} outside {banner}")
            others = [p for p in panels if p != banner]
            self.assertEqual(banner.collidelist(others), -1)


if __name__ == "__main__":
    unittest.main()
