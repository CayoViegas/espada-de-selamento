"""Characterization and regression tests for Stage 04 (Citadel of the Forgotten)."""
import importlib
from pathlib import Path
import random
import unittest
import pygame

from src.core.input_manager import InputManager
from src.shared.render import Canvas
from src.states.game_state import GameState
from src.scenes.stage_04_castlevania.stage_04_scene import Stage04Castlevania
from tests.helpers import (
    clear_frame_keys,
    init_headless_pygame,
    make_surface,
    press_keys,
    release_keys,
    step_stage,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


class _SpySceneManager:
    """Minimal SceneManager stand-in recording requested transitions."""

    def __init__(self):
        self.switches: list[str] = []

    def switch_to(self, stage_id: str, immediate: bool = False):
        self.switches.append(stage_id)


def _make_stage() -> tuple[Stage04Castlevania, _SpySceneManager, GameState, InputManager]:
    init_headless_pygame()
    scene_mgr = _SpySceneManager()
    game_state = GameState()
    inp = InputManager()
    stage = Stage04Castlevania(scene_mgr, game_state, inp)
    return stage, scene_mgr, game_state, inp


class TestStage04SmokeAndLifecycle(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        random.seed(42)

    def test_smoke_lifecycle_enter_event_update_draw(self):
        stage, scene_mgr, _, _ = _make_stage()
        surface = make_surface()

        stage.enter("lobby")
        stage.handle_event(pygame.event.Event(pygame.NOEVENT))
        step_stage(stage, ticks=10)
        stage.draw(surface)
        stage.exit()

        self.assertEqual(scene_mgr.switches, [])
        self.assertFalse(stage.is_dead)
        self.assertFalse(stage.seal_collected)

    def test_menu_shortcut_switches_to_lobby(self):
        stage, scene_mgr, _, inp = _make_stage()
        press_keys(inp, pygame.K_ESCAPE)
        stage.update(1.0 / 60.0)
        self.assertEqual(scene_mgr.switches, ["lobby"])

    def test_reset_respawns_at_checkpoint_and_shift_reset_restarts_full_stage(self):
        stage, _, _, inp = _make_stage()
        cp = stage.level.checkpoints[0]
        stage.player.x = cp.pixel_x
        stage.player.y = cp.pixel_y
        stage.player_hp = 3
        stage.update(1.0 / 60.0)
        self.assertTrue(cp.is_active)
        self.assertEqual(stage.active_checkpoint_name, cp.name)

        # Grant double jump and take damage, then press plain R -> keeps checkpoint & upgrade
        stage.player.has_double_jump = True
        stage.double_jump_collected = True
        stage.player_hp = 2
        press_keys(inp, pygame.K_r)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        release_keys(inp, pygame.K_r)

        self.assertEqual(stage.player_hp, stage.PLAYER_MAX_HP)
        self.assertEqual(stage.respawn_pos, (cp.pixel_x, cp.pixel_y))
        self.assertTrue(stage.player.has_double_jump)

        # Shift+R resets the entire stage including checkpoints and upgrades
        press_keys(inp, pygame.K_LSHIFT, pygame.K_r)
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.active_checkpoint_name, "ENTRADA")
        self.assertEqual(stage.respawn_pos, stage.level.spawn_pos)
        self.assertFalse(stage.player.has_double_jump)
        self.assertFalse(stage.double_jump_collected)

    def test_draw_overlays_for_boss_victory_gameover_and_life_item(self):
        stage, _, _, _ = _make_stage()
        surface = make_surface()

        # Draw during boss fight
        stage.boss.start_intro()
        stage.boss.y = stage.boss.floor_y
        stage.boss.state = stage.boss.STATE_IDLE
        stage.boss.display_hp_ratio = 1.0
        stage.draw(surface)

        # Draw with life item and fourth seal visible
        stage.secret_wall_broken = True
        stage.boss_defeated = True
        stage.boss.state = stage.boss.STATE_DEFEATED
        stage.draw(surface)

        # Draw victory overlay
        stage.seal_collected = True
        stage.draw(surface)

        # Draw game over overlay
        stage.seal_collected = False
        stage.is_dead = True
        stage.draw(surface)


class TestStage04CitadelMap(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_build_citadel_level_geometry_and_spawns(self):
        stage, _, _, _ = _make_stage()
        level = stage.level

        self.assertEqual(len(level.grid), 36)
        self.assertTrue(all(len(row) == 112 for row in level.grid))
        self.assertGreater(len(level.solids), 20)
        self.assertGreater(len(level.one_way_platforms), 20)
        self.assertGreater(len(level.spikes), 3)
        self.assertEqual(len(level.checkpoints), 3)
        self.assertEqual(len(level.secret_wall_tiles), 4)
        self.assertGreater(level.secret_wall_rect.height, 0)
        self.assertGreater(level.boss_trigger_rect.width, 0)
        self.assertGreater(level.boss_gate_rect.height, 0)
        self.assertGreater(len(level.knight_spawns), 0)
        self.assertGreater(len(level.wisp_spawns), 0)
        self.assertGreater(len(level.turret_spawns), 0)
        self.assertGreater(len(level.candle_spawns), 0)


class TestStage04PlayerMobilityAndCombo(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def _make_arena_player(self):
        stage, _, _, inp = _make_stage()
        player = stage.player
        particles = stage.particles
        floor = [pygame.Rect(0, 200, 600, 40)]
        player.reset(100.0, 200.0, keep_upgrades=False)
        # Settle onto floor
        player.update(1.0 / 60.0, inp, floor, [], particles)
        self.assertTrue(player.is_grounded)
        return player, inp, floor, particles

    def test_jump_and_variable_jump_cut(self):
        player, inp, floor, particles = self._make_arena_player()

        press_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        self.assertFalse(player.is_grounded)
        vy_after_jump = player.vy
        self.assertLess(vy_after_jump, -300.0)

        release_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        # Early release cuts upward speed by roughly JUMP_CUT_MULTIPLIER
        self.assertGreater(player.vy, vy_after_jump * 0.65)

    def test_coyote_time_allows_jump_just_after_leaving_ledge(self):
        player, inp, _, particles = self._make_arena_player()
        ledge = [pygame.Rect(0, 200, 110, 40)]
        player.reset(105.0, 200.0, keep_upgrades=False)
        player.update(1.0 / 60.0, inp, ledge, [], particles)
        self.assertTrue(player.is_grounded)

        # Walk off ledge to the right
        press_keys(inp, pygame.K_RIGHT)
        for _ in range(6):
            player.update(1.0 / 60.0, inp, ledge, [], particles)
            clear_frame_keys(inp)
            if not player.is_grounded:
                break

        self.assertFalse(player.is_grounded)
        self.assertGreater(player.coyote_timer, 0.0)

        # Jump during coyote window succeeds
        press_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, ledge, [], particles)
        self.assertLess(player.vy, -300.0)

    def test_wall_slide_and_wall_jump(self):
        player, inp, _, particles = self._make_arena_player()
        solids = [
            pygame.Rect(0, 300, 400, 40),
            pygame.Rect(200, 40, 24, 260),
        ]
        # Place hero falling right next to right wall
        player.reset(191.0, 140.0, keep_upgrades=False)
        player.vy = 120.0
        press_keys(inp, pygame.K_RIGHT)
        for _ in range(4):
            player.update(1.0 / 60.0, inp, solids, [], particles)
            clear_frame_keys(inp)

        self.assertTrue(player.is_wall_sliding)
        self.assertEqual(player.wall_dir, 1)
        self.assertLessEqual(player.vy, player.WALL_SLIDE_SPEED + 1e-3)

        # Wall-jump kicks away to the left
        press_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, solids, [], particles)
        self.assertFalse(player.is_wall_sliding)
        self.assertEqual(player.facing, -1)
        self.assertLess(player.vx, -150.0)
        self.assertLess(player.vy, -300.0)

    def test_dash_and_dash_jump_spawn_afterimages(self):
        player, inp, floor, particles = self._make_arena_player()

        press_keys(inp, pygame.K_a)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        self.assertTrue(player.is_dashing)
        self.assertAlmostEqual(player.vx, player.DASH_SPEED, delta=1.0)

        clear_frame_keys(inp)
        for _ in range(3):
            player.update(1.0 / 60.0, inp, floor, [], particles)
        self.assertGreater(len(player.afterimages), 0)

        # Jump while dashing -> Dash-Jump
        press_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        self.assertTrue(player.is_dash_jumping)
        self.assertFalse(player.is_grounded)

    def test_double_jump_only_when_unlocked(self):
        player, inp, floor, particles = self._make_arena_player()

        # Without upgrade: jump once, wait until airborne and falling, second Z does not double-jump
        press_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        clear_frame_keys(inp)
        for _ in range(30):
            player.update(1.0 / 60.0, inp, floor, [], particles)
            clear_frame_keys(inp)
            if not player.is_grounded and player.vy > 20.0:
                break
        release_keys(inp, pygame.K_z)
        self.assertFalse(player.is_grounded)
        self.assertGreater(player.vy, 0.0)

        press_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        self.assertGreater(player.vy, 0.0)

        # Unlock Double Jump upgrade and retry
        player.reset(100.0, 200.0, keep_upgrades=False)
        player.has_double_jump = True
        player.air_jumps_remaining = 1
        release_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, floor, [], particles)

        press_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        clear_frame_keys(inp)
        for _ in range(25):
            player.update(1.0 / 60.0, inp, floor, [], particles)
            clear_frame_keys(inp)
            if not player.is_grounded and player.vy > 20.0:
                break
        release_keys(inp, pygame.K_z)

        press_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        self.assertEqual(player.air_jumps_remaining, 0)
        self.assertLess(player.vy, -290.0)

    def test_three_hit_ground_combo_and_air_slash(self):
        player, inp, floor, particles = self._make_arena_player()

        # Cut 1
        press_keys(inp, pygame.K_x)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        self.assertEqual(player.combo_step, player.COMBO_CUT_1)
        self.assertEqual(player.current_attack_damage, 1)
        self.assertIsNotNone(player.sword_hitbox)
        release_keys(inp, pygame.K_x)

        # Queue Cut 2 mid-swing
        press_keys(inp, pygame.K_x)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        release_keys(inp, pygame.K_x)
        for _ in range(15):
            player.update(1.0 / 60.0, inp, floor, [], particles)
            clear_frame_keys(inp)
            if player.combo_step == player.COMBO_CUT_2:
                break
        self.assertEqual(player.combo_step, player.COMBO_CUT_2)
        self.assertEqual(player.current_attack_damage, 1)

        # Queue Cut 3 finisher mid-swing
        press_keys(inp, pygame.K_x)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        release_keys(inp, pygame.K_x)
        for _ in range(15):
            player.update(1.0 / 60.0, inp, floor, [], particles)
            clear_frame_keys(inp)
            if player.combo_step == player.COMBO_CUT_3:
                break
        self.assertEqual(player.combo_step, player.COMBO_CUT_3)
        self.assertEqual(player.current_attack_damage, 2)
        self.assertIsNotNone(player.sword_hitbox)

        # Finish recovery then jump and perform Air Slash
        for _ in range(30):
            player.update(1.0 / 60.0, inp, floor, [], particles)
            clear_frame_keys(inp)
        self.assertEqual(player.combo_step, player.COMBO_NONE)

        press_keys(inp, pygame.K_z)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        release_keys(inp, pygame.K_z)
        press_keys(inp, pygame.K_x)
        player.update(1.0 / 60.0, inp, floor, [], particles)
        self.assertEqual(player.combo_step, player.COMBO_AIR_SLASH)
        self.assertEqual(player.current_attack_damage, 1)
        self.assertEqual(player.sword_hitbox.width, player.AIR_SLASH_RADIUS * 2)
        self.assertEqual(player.sword_hitbox.height, player.AIR_SLASH_RADIUS * 2)


class TestStage04NoCollisionTeleport(unittest.TestCase):
    """Regressions: a body pushed into a long solid was thrown to the far end of it."""

    def setUp(self):
        random.seed(42)
        self.stage, _, _, self.inp = _make_stage()
        self.stage.enter("lobby")
        self.stage.enemies.clear()

    def _frame(self, press: tuple[int, ...] = ()):
        press_keys(self.inp, *press)
        self.stage.update(1.0 / 60.0)

    def _assert_not_inside_solid(self):
        rect = self.stage.player.get_rect()
        self.assertEqual([s for s in self.stage.level.solids if rect.colliderect(s)], [])

    def test_down_and_jump_while_walking_on_solid_floor_stays_in_place(self):
        player = self.stage.player
        for direction in (pygame.K_RIGHT, pygame.K_LEFT):
            release_keys(self.inp, pygame.K_RIGHT, pygame.K_LEFT, pygame.K_DOWN, pygame.K_z)
            player.reset(200.0, 816.0)
            self._frame()
            self._frame((direction,))
            start_x = player.x
            self._frame((pygame.K_DOWN, pygame.K_z))

            self.assertLess(abs(player.x - start_x), 4.0)
            self.assertEqual(player.y, 816.0)
            self.assertFalse(self.stage.in_boss_chamber)

    def test_down_and_jump_still_drops_through_one_way_platform(self):
        player = self.stage.player
        player.reset(8 * 24.0, 32 * 24.0)  # courtyard warm-up platform
        self._frame()
        self.assertTrue(player.is_grounded)
        self._frame((pygame.K_DOWN, pygame.K_z))
        for _ in range(20):
            clear_frame_keys(self.inp)
            self.stage.update(1.0 / 60.0)
        self.assertGreater(player.y, 32 * 24.0 + 10)

    def test_jump_under_low_ceiling_does_not_snap_head_into_it(self):
        # East stairwell: the platform at row 28 sits only 24 px below the ceiling.
        player = self.stage.player
        player.reset(1582.0, 30 * 24.0)
        self._frame()
        self._frame((pygame.K_z,))
        for _ in range(60):
            clear_frame_keys(self.inp)
            self.stage.update(1.0 / 60.0)
            self._assert_not_inside_solid()


class TestStage04CombatCandlesCheckpointsBossAndSecret(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        random.seed(123)

    def test_breaking_candles_spawns_heart_and_relic_double_jump_pickup(self):
        stage, _, _, inp = _make_stage()

        # Force candle 0 to be a normal heart candle and candle 1 to hold the DoubleJump relic
        stage.relic_host_kind = "candle"
        stage.relic_host_index = 1

        # Slash candle 0 -> spawns HeartPickup
        c0 = stage.candles[0]
        stage.player.x = c0.x - 16.0
        stage.player.y = c0.y
        stage.player.facing = 1
        stage.player.is_grounded = True
        press_keys(inp, pygame.K_x)
        stage.update(1.0 / 60.0)
        release_keys(inp, pygame.K_x)

        self.assertTrue(c0.is_broken)
        self.assertEqual(len(stage.hearts), 1)

        # Heal player by touching the spawned heart
        stage.player_hp = 4
        heart = stage.hearts[0]
        heart.x = stage.player.x
        heart.y = stage.player.y
        stage.hitstop = 0
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.player_hp, 5)

        # Wait out attack and slash candle 1 -> spawns DoubleJumpPickup
        for _ in range(25):
            stage.update(1.0 / 60.0)
            clear_frame_keys(inp)
        c1 = stage.candles[1]
        stage.player.x = c1.x - 16.0
        stage.player.y = c1.y
        stage.player.facing = 1
        stage.player.is_grounded = True
        press_keys(inp, pygame.K_x)
        stage.update(1.0 / 60.0)
        release_keys(inp, pygame.K_x)

        self.assertTrue(c1.is_broken)
        self.assertIsNotNone(stage.double_jump_pickup)

        # Touch the DoubleJumpPickup to unlock double jump
        stage.hitstop = 0
        stage.double_jump_pickup.x = stage.player.x
        stage.double_jump_pickup.y = stage.player.y
        stage.update(1.0 / 60.0)
        self.assertTrue(stage.double_jump_collected)
        self.assertTrue(stage.player.has_double_jump)

    def test_slashing_projectile_destroys_it_without_hurting_player(self):
        stage, _, _, inp = _make_stage()
        # Import projectile class via existing scene references / turret spawn
        turret = next(e for e in stage.enemies if hasattr(e, "is_charging"))
        stage.player.x = turret.x - 40.0
        stage.player.y = turret.y
        stage.player.facing = 1
        stage.player.is_grounded = True

        # Force turret to fire immediately
        turret.is_charging = True
        turret.windup_timer = 0.001
        stage.update(1.0 / 60.0)
        self.assertEqual(len(stage.projectiles), 1)

        proj = stage.projectiles[0]
        # Place projectile inside upcoming Cut 1 hitbox
        proj.x = stage.player.x + 18.0
        proj.y = stage.player.y - 12.0
        hp_before = stage.player_hp

        press_keys(inp, pygame.K_x)
        stage.update(1.0 / 60.0)
        release_keys(inp, pygame.K_x)

        self.assertTrue(proj.is_destroyed)
        self.assertEqual(len(stage.projectiles), 0)
        self.assertEqual(stage.player_hp, hp_before)

    def test_activating_checkpoint_updates_respawn_and_heals_hp(self):
        stage, _, _, _ = _make_stage()
        cp = stage.level.checkpoints[1]
        stage.player_hp = 2
        stage.player.x = cp.pixel_x
        stage.player.y = cp.pixel_y

        stage.update(1.0 / 60.0)

        self.assertTrue(cp.is_active)
        self.assertEqual(stage.respawn_pos, (cp.pixel_x, cp.pixel_y))
        self.assertEqual(stage.active_checkpoint_name, cp.name)
        self.assertEqual(stage.player_hp, stage.PLAYER_MAX_HP)

    def test_boss_trigger_intro_phase_2_defeat_and_fourth_seal(self):
        stage, _, game_state, inp = _make_stage()
        trig = stage.level.boss_trigger_rect
        stage.player.x = float(trig.centerx)
        stage.player.y = float(trig.bottom - 20)

        # Enter boss trigger -> locks gate & starts intro
        stage.update(1.0 / 60.0)
        self.assertTrue(stage.boss_gate_locked)
        self.assertTrue(stage.in_boss_chamber)
        self.assertEqual(stage.boss.state, stage.boss.STATE_INTRO)

        # Advance through intro duration -> enters active fight
        step_stage(stage, dt=1.0 / 60.0, ticks=95)
        self.assertTrue(stage.boss.is_active_fight)
        self.assertAlmostEqual(stage.boss.display_hp_ratio, 1.0, places=2)

        # Reduce boss HP to Phase 2 threshold (<= 18)
        stage.boss.take_damage(stage.boss.MAX_HP - stage.boss.PHASE_2_THRESHOLD)
        self.assertTrue(stage.boss.is_phase_2)

        # Finish boss with a sword slash
        stage.boss.hp = 1
        stage.boss.x = stage.player.x + 26.0
        stage.boss.y = stage.player.y
        stage.player.facing = 1
        stage.player.is_grounded = True
        stage.invulnerable_timer = 5.0
        press_keys(inp, pygame.K_x)
        stage.update(1.0 / 60.0)
        release_keys(inp, pygame.K_x)

        self.assertTrue(stage.boss.is_defeated)
        self.assertTrue(stage.boss_defeated)
        self.assertFalse(stage.boss_gate_locked)

        # Collect Fourth Cosmic Seal
        stage.hitstop = 0
        sx, sy = stage.level.fourth_seal_pos
        stage.player.x = sx
        stage.player.y = sy + 13.0
        stage.update(1.0 / 60.0)

        self.assertTrue(stage.seal_collected)
        self.assertIn("stage_04", game_state.collected_seals)
        self.assertTrue(game_state.flags.get("stage_04_cleared"))

    def test_secret_wall_breaks_after_three_damage_and_does_not_unlock_secret_stage(self):
        stage, scene_mgr, game_state, inp = _make_stage()
        wall = stage.level.secret_wall_rect

        # Position hero right next to the cracked wall facing left
        stage.player.x = float(wall.right + 12)
        stage.player.y = float(wall.bottom)
        stage.player.facing = -1
        stage.player.is_grounded = True
        stage.invulnerable_timer = 5.0

        # Slash the wall until 3 damage breaks it
        for _ in range(3):
            stage.hitstop = 0
            stage.player.combo_step = stage.player.COMBO_NONE
            stage.player.attack_recovery_timer = 0.0
            stage.player.combo_window_timer = 0.0
            stage.player.last_ground_cut = stage.player.COMBO_NONE
            stage.player.x = float(wall.right + 12)
            stage.player.y = float(wall.bottom)
            stage.player.facing = -1
            stage.player.is_grounded = True
            press_keys(inp, pygame.K_x)
            stage.update(1.0 / 60.0)
            release_keys(inp, pygame.K_x)
            clear_frame_keys(inp)

        self.assertTrue(stage.secret_wall_broken)
        self.assertEqual(stage.secret_wall_hp, 0)
        for tc, tr in stage.level.secret_wall_tiles:
            self.assertEqual(stage.level.grid[tr][tc], 0)

        # Interacting in the revealed alcove leads nowhere and unlocks no secret stage
        item = stage.level.life_item_rect
        stage.hitstop = 0
        stage.player.x = float(item.centerx)
        stage.player.y = float(item.bottom)
        press_keys(inp, pygame.K_UP, pygame.K_e, pygame.K_RETURN)
        stage.update(1.0 / 60.0)

        self.assertFalse(game_state.flags.get("secret_01_unlocked"))
        self.assertEqual(scene_mgr.switches, [])

    def test_spike_damage_invulnerability_and_game_over(self):
        stage, _, _, _ = _make_stage()
        spike = stage.level.spikes[0]
        stage.player_hp = 1
        stage.invulnerable_timer = 0.0
        stage.player.x = float(spike.centerx)
        stage.player.y = float(spike.bottom)

        stage.update(1.0 / 60.0)
        self.assertEqual(stage.player_hp, 0)
        self.assertTrue(stage.is_dead)

    def test_boss_blade_wave_can_be_sliced_and_enemies_update(self):
        stage, _, _, inp = _make_stage()
        # Activate boss fight directly in Blade Volley
        stage.boss_gate_locked = True
        stage.in_boss_chamber = True
        stage.boss.y = stage.boss.floor_y
        stage.boss.state = stage.boss.STATE_ACTIVE
        stage.boss.current_attack = stage.boss.ATTACK_BLADE_VOLLEY
        stage.boss.volley_shots_left = 1
        stage.boss.volley_shot_timer = 0.0

        stage.player.x = stage.boss.x - 120.0
        stage.player.y = stage.boss.floor_y
        stage.player.facing = 1
        stage.player.is_grounded = True
        stage.invulnerable_timer = 5.0

        stage.update(1.0 / 60.0)
        self.assertEqual(len(stage.boss.waves), 1)
        blade = stage.boss.waves[0]
        self.assertTrue(blade.can_be_sliced)

        # Position blade inside player sword slash hitbox
        blade.x = stage.player.x + 18.0
        blade.y = stage.player.y - 12.0
        press_keys(inp, pygame.K_x)
        stage.update(1.0 / 60.0)
        release_keys(inp, pygame.K_x)

        self.assertTrue(blade.is_destroyed)

        # Verify SkeletonKnight takes 4 damage (1+1+2 combo) to die
        knight = next(e for e in stage.enemies if e.__class__.__name__ == "SkeletonKnight")
        self.assertEqual(knight.max_hp, 4)
        self.assertFalse(knight.take_damage(1, 1, False))
        self.assertFalse(knight.take_damage(1, 1, False))
        self.assertTrue(knight.take_damage(2, 1, True))
        self.assertTrue(knight.is_dead)


class TestStage04ModularArchitecture(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_decomposed_modules_import_cleanly_without_cycles(self):
        expected_modules = [
            "src.entities.stage_04_castlevania",
            "src.entities.stage_04_castlevania.stage_04_player",
            "src.entities.stage_04_castlevania.stage_04_pickups",
            "src.entities.stage_04_castlevania.stage_04_enemies",
            "src.entities.stage_04_castlevania.stage_04_boss",
            "src.systems.stage_04_castlevania",
            "src.systems.stage_04_castlevania.stage_04_citadel_map",
            "src.systems.stage_04_castlevania.stage_04_player_combo",
            "src.systems.stage_04_castlevania.stage_04_combat",
            "src.scenes.stage_04_castlevania",
            "src.scenes.stage_04_castlevania.stage_04_player_renderer",
            "src.scenes.stage_04_castlevania.stage_04_boss_renderer",
            "src.scenes.stage_04_castlevania.stage_04_renderer",
            "src.scenes.stage_04_castlevania.stage_04_hud",
            "src.scenes.stage_04_castlevania.stage_04_scene",
        ]
        for mod_name in expected_modules:
            with self.subTest(module=mod_name):
                mod = importlib.import_module(mod_name)
                self.assertIsNotNone(mod)

    def test_legacy_monolithic_stage_04_files_removed(self):
        scene_dir = REPO_ROOT / "src" / "scenes" / "stage_04_castlevania"
        for legacy_file in (
            "player_controller.py",
            "enemies.py",
            "boss_citadel.py",
            "citadel_map.py",
        ):
            self.assertFalse(
                (scene_dir / legacy_file).exists(),
                f"Legacy file {legacy_file} should be removed after migration.",
            )

    def test_direct_module_exports_and_headless_renderers(self):
        from src.entities.stage_04_castlevania.stage_04_boss import (
            BossAfterimage,
            BossHazardWave,
            CitadelWarden,
        )
        from src.entities.stage_04_castlevania.stage_04_enemies import (
            BaseCitadelEnemy,
            BoneTurret,
            MedusaWisp,
            SkeletonKnight,
        )
        from src.entities.stage_04_castlevania.stage_04_pickups import (
            CitadelProjectile,
            DoubleJumpPickup,
            FloatingPopup,
            GothicCandle,
            HeartPickup,
            TrainingDummy,
        )
        from src.entities.stage_04_castlevania.stage_04_player import (
            Afterimage,
            CitadelPlayer,
        )
        from src.systems.stage_04_castlevania.stage_04_citadel_map import (
            Checkpoint,
            CitadelLevelData,
            ZoneLabel,
            build_citadel_level,
        )
        from src.scenes.stage_04_castlevania.stage_04_boss_renderer import (
            draw_boss,
            draw_boss_hud,
        )
        from src.scenes.stage_04_castlevania.stage_04_player_renderer import (
            draw_player,
        )

        surface = make_surface()
        level = build_citadel_level()
        self.assertIsInstance(level, CitadelLevelData)
        self.assertIsInstance(level.checkpoints[0], Checkpoint)
        self.assertIsInstance(level.zones[0], ZoneLabel)

        player = CitadelPlayer(*level.spawn_pos)
        player.afterimages.append(Afterimage(player.x, player.y, 1, 0.1, 0.16))
        draw_player(surface, player, 0, 0)

        boss = CitadelWarden(100.0, 200.0, 20.0, 300.0)
        boss.start_intro()
        boss.y = boss.floor_y
        boss.state = CitadelWarden.STATE_IDLE
        boss.afterimages.append(BossAfterimage(boss.x, boss.y, -1, 0.1, 0.18))
        boss.waves.append(BossHazardWave(120.0, 200.0, -1, BossHazardWave.TYPE_SHOCKWAVE))
        draw_boss(surface, boss, 0, 0)
        draw_boss_hud(surface, boss)

        # Confirm enemy & pickup symbols are exported as expected
        self.assertTrue(issubclass(SkeletonKnight, BaseCitadelEnemy))
        self.assertTrue(issubclass(MedusaWisp, BaseCitadelEnemy))
        self.assertTrue(issubclass(BoneTurret, BaseCitadelEnemy))
        self.assertIsNotNone(CitadelProjectile(0.0, 0.0, 1))
        self.assertIsNotNone(HeartPickup(0.0, 0.0))
        self.assertIsNotNone(DoubleJumpPickup(0.0, 0.0))
        self.assertIsNotNone(GothicCandle(0.0, 0.0))
        self.assertIsNotNone(TrainingDummy(0.0, 0.0))
        self.assertIsNotNone(FloatingPopup(0.0, 0.0, "-1", (255, 255, 255), 0.5, 0.5))


class TestStage04HdRendering(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        random.seed(42)

    def test_scope_files_draw_only_through_shared_render_layer(self):
        for folder in ("entities", "scenes"):
            for path in (REPO_ROOT / "src" / folder / "stage_04_castlevania").glob("*.py"):
                source = path.read_text(encoding="utf-8")
                for banned in ("pygame.draw.", "pygame.Surface(", ".render(", "scale_of(surface) *"):
                    self.assertNotIn(banned, source, f"{banned} in {path.name}")

    def test_draws_world_boss_and_overlays_on_scaled_canvas_and_back(self):
        stage, _, _, _ = _make_stage()
        stage.enter("lobby")
        canvas = Canvas((640, 360), 2)
        stage.draw(canvas)
        self.assertEqual(stage.minimap_base.scale, 2)

        stage.boss.start_intro()
        stage.boss.state = stage.boss.STATE_IDLE
        stage.double_jump_collected = True
        stage.seal_collected = True
        stage.draw(canvas)
        stage.seal_collected, stage.is_dead = False, True
        stage.draw(canvas)
        # The mini-map is hidden during the duel.
        stage.boss.reset()
        stage.draw(make_surface())
        self.assertIsInstance(stage.minimap_base, pygame.Surface)


if __name__ == "__main__":
    unittest.main()
