"""Headless characterization, regression, and unit tests for Stage 6 (Tower Pinnacle)."""
import random
import unittest
import pygame

from src.shared.render import Canvas
from src.core.input_manager import InputManager
from src.core.scene_manager import SceneManager
from src.entities.stage_06_tower_defense.stage_06_enemies import EnemyBolt, TowerEnemy
from src.scenes.stage_06_tower_defense.stage_06_scene import Stage06TowerDefense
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


def _make_stage() -> tuple[Stage06TowerDefense, _SpySceneManager, GameState, InputManager]:
    init_headless_pygame()
    scene_manager = _SpySceneManager()
    game_state = GameState()
    input_manager = InputManager()
    stage = Stage06TowerDefense(scene_manager, game_state, input_manager)
    stage.enter("lobby")
    return stage, scene_manager, game_state, input_manager


class TestStage06SmokeAndLifecycle(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        random.seed(606)

    def test_smoke_lifecycle_update_and_offscreen_draw_all_states(self):
        stage, _, _, _ = _make_stage()
        surface = make_surface()

        stage.handle_event(pygame.event.Event(pygame.NOEVENT))
        step_stage(stage, dt=1.0 / 60.0, ticks=15)
        stage.draw(surface)

        # Render with active slot prompt, active hero slash, and wave banner
        stage.player_x = stage.slots[0].x
        stage.is_attacking = True
        stage.attack_timer = 0.1
        stage.update(1.0 / 60.0)
        stage.draw(surface)

        # Render with 6th seal spawned
        stage.wave_director.all_waves_cleared = True
        stage.seal_spawned = True
        stage.seal_collected = False
        stage.draw(surface)

        # Render with 6th seal collected + victory banner
        stage.seal_collected = True
        stage.draw(surface)

        # Render with secret tower doors open + entry prompt
        stage.doors_open = True
        stage.door_open_progress = 1.0
        stage.player_x = stage.TOWER_X
        stage.draw(surface)

        # Render with tower destroyed game over overlay
        stage.is_tower_destroyed = True
        stage.draw(surface)

    def test_menu_returns_to_lobby_and_reset_restores_initial_state(self):
        stage, scene_manager, _, inp = _make_stage()

        # Mutate state across economy, defenses, tower HP, wave, and victory flags
        stage.tower_hp = 25
        stage.fragments = 999
        stage.hero_hp = 2
        stage.sword_drone_level = 3
        stage.is_tower_destroyed = True
        stage.seal_spawned = True
        stage.seal_collected = True
        stage.doors_open = True
        stage.enemies_defeated = 42

        press_keys(inp, pygame.K_r)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)

        self.assertEqual(stage.tower_hp, Stage06TowerDefense.TOWER_MAX_HP)
        self.assertEqual(stage.fragments, Stage06TowerDefense.STARTING_FRAGMENTS)
        self.assertEqual(stage.hero_hp, Stage06TowerDefense.HERO_MAX_HP)
        self.assertEqual(stage.sword_drone_level, 1)
        self.assertEqual(len(stage.flying_swords), 1)
        self.assertFalse(stage.is_tower_destroyed)
        self.assertFalse(stage.seal_spawned)
        self.assertFalse(stage.seal_collected)
        self.assertFalse(stage.doors_open)
        self.assertEqual(stage.enemies_defeated, 0)
        self.assertIsNotNone(stage.slots[Stage06TowerDefense.STARTING_TURRET_SLOT_INDEX].turret)
        self.assertEqual(stage.slots[Stage06TowerDefense.STARTING_TURRET_SLOT_INDEX].turret.level, 1)

        # Press MENU -> lobby
        press_keys(inp, pygame.K_ESCAPE)
        stage.update(1.0 / 60.0)
        self.assertEqual(scene_manager.switched_to, [("lobby", False)])

    def test_scene_manager_integration_compatibility(self):
        game_state = GameState()
        input_manager = InputManager()
        scene_manager = SceneManager(game_state, input_manager)
        scene_manager.register_stage("stage_06", Stage06TowerDefense)
        scene_manager.switch_to("stage_06", immediate=True)

        self.assertIsInstance(scene_manager.current_stage, Stage06TowerDefense)
        scene_manager.update(1.0 / 60.0)
        scene_manager.draw(make_surface())

    def test_hero_movement_jump_and_camera_clamping(self):
        stage, _, _, inp = _make_stage()

        start_x = stage.player_x
        press_keys(inp, pygame.K_RIGHT)
        step_stage(stage, dt=1.0 / 60.0, ticks=12)
        release_keys(inp, pygame.K_RIGHT)
        clear_frame_keys(inp)
        self.assertGreater(stage.player_x, start_x)
        self.assertEqual(stage.facing, 1)

        # Jump from grounded state
        self.assertTrue(stage.is_grounded)
        press_keys(inp, pygame.K_SPACE)
        stage.update(1.0 / 60.0)
        release_keys(inp, pygame.K_SPACE)
        clear_frame_keys(inp)
        self.assertFalse(stage.is_grounded)
        self.assertLess(stage.player_y, stage.GROUND_Y)

        # Land back on parapet
        step_stage(stage, dt=1.0 / 60.0, ticks=60)
        self.assertTrue(stage.is_grounded)
        self.assertEqual(stage.player_y, stage.GROUND_Y)


class TestStage06FixedTurretEconomyAndCombat(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        random.seed(607)

    def test_build_upgrade_lv1_to_lv3_repair_and_destruction(self):
        stage, _, _, inp = _make_stage()
        slot = stage.slots[0]  # Empty outer-left slot
        self.assertIsNone(slot.turret)

        # Position hero directly over slot 0
        stage.player_x = slot.x
        stage.fragments = 10  # Insufficient (< 15)
        press_keys(inp, pygame.K_1)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertIsNone(slot.turret)
        self.assertEqual(stage.fragments, 10)

        # Give enough fragments to build (15) + upgrade Lv.2 (20) + upgrade Lv.3 (35) + repair (10)
        stage.fragments = 100

        # Build Lv.1 turret (cost 15)
        press_keys(inp, pygame.K_1)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertIsNotNone(slot.turret)
        turret = slot.turret
        self.assertEqual(turret.level, 1)
        self.assertEqual(turret.max_hp, 45)
        self.assertEqual(turret.hp, 45)
        self.assertEqual(stage.fragments, 85)

        # Damage turret slightly, then upgrade to Lv.2 (cost 20) -> heals to new max_hp (85)
        turret.take_damage(15)
        self.assertEqual(turret.hp, 30)
        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertEqual(turret.level, 2)
        self.assertEqual(turret.max_hp, 85)
        self.assertEqual(turret.hp, 85)
        self.assertEqual(stage.fragments, 65)

        # Upgrade to Lv.3 (cost 35) -> max_hp 135
        press_keys(inp, pygame.K_1)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertEqual(turret.level, 3)
        self.assertEqual(turret.max_hp, 135)
        self.assertEqual(turret.hp, 135)
        self.assertEqual(stage.fragments, 30)

        # Damage Lv.3 turret and repair (cost 10)
        turret.take_damage(50)
        self.assertEqual(turret.hp, 85)
        press_keys(inp, pygame.K_1)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertEqual(turret.hp, 135)
        self.assertEqual(stage.fragments, 20)

        # Destroy turret completely -> slot clears on next update
        destroyed = turret.take_damage(200)
        self.assertTrue(destroyed)
        self.assertFalse(turret.is_alive)
        stage.update(1.0 / 60.0)
        self.assertIsNone(slot.turret)

    def test_turret_shot_damage_and_lv3_pierce_three_targets(self):
        stage, _, _, _ = _make_stage()
        # Use starting turret upgraded to Lv.3
        slot = stage.slots[Stage06TowerDefense.STARTING_TURRET_SLOT_INDEX]
        turret = slot.turret
        turret.upgrade()
        turret.upgrade()
        self.assertEqual(turret.level, 3)

        # Spawn 4 Shield enemies (HP=20 each) aligned to the left of the turret
        stage.wave_director.in_prep = True
        stage.wave_director.prep_timer = 99.0
        stage.enemies.clear()
        stage.flying_swords.clear()
        stage.turret_shots.clear()

        targets = [
            TowerEnemy(TowerEnemy.KIND_SHIELD, turret.x - 65.0, stage.GROUND_Y, stage.TOWER_X),
            TowerEnemy(TowerEnemy.KIND_SHIELD, turret.x - 105.0, stage.GROUND_Y, stage.TOWER_X),
            TowerEnemy(TowerEnemy.KIND_SHIELD, turret.x - 145.0, stage.GROUND_Y, stage.TOWER_X),
            TowerEnemy(TowerEnemy.KIND_SHIELD, turret.x - 185.0, stage.GROUND_Y, stage.TOWER_X),
        ]
        stage.enemies.extend(targets)

        turret.fire_timer = 0.0
        stage.update(1.0 / 60.0)
        self.assertEqual(len(stage.turret_shots), 1)
        shot = stage.turret_shots[0]
        self.assertEqual(shot.level, 3)
        self.assertEqual(shot.damage, 7)
        self.assertEqual(shot.pierce_left, 3)

        # Prevent turret from firing a second shot while we watch the first piercing shot travel
        turret.fire_timer = 10.0
        step_stage(stage, dt=1.0 / 60.0, ticks=35)

        # First 3 shields each took 7 damage (20 -> 13); 4th remained untouched (20) because pierce=3
        self.assertEqual(targets[0].hp, 13)
        self.assertEqual(targets[1].hp, 13)
        self.assertEqual(targets[2].hp, 13)
        self.assertEqual(targets[3].hp, 20)
        self.assertTrue(shot.is_destroyed)


class TestStage06FlyingSwordDrones(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        random.seed(608)

    def test_buy_up_to_five_drones_and_upgrade_speed_lv1_to_lv3(self):
        stage, _, _, inp = _make_stage()
        self.assertEqual(len(stage.flying_swords), 1)
        self.assertEqual(stage.sword_drone_level, 1)

        stage.fragments = 300
        # Buy 4 more drones -> capped at 5
        for expected_count in (2, 3, 4, 5):
            press_keys(inp, pygame.K_2)
            stage.update(1.0 / 60.0)
            clear_frame_keys(inp)
            self.assertEqual(len(stage.flying_swords), expected_count)

        frags_at_cap = stage.fragments
        # Attempting a 6th drone is rejected without spending fragments
        press_keys(inp, pygame.K_2)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertEqual(len(stage.flying_swords), 5)
        self.assertEqual(stage.fragments, frags_at_cap)

        # Upgrade global speed tier Lv.1 -> Lv.2 (cost 30) -> Lv.3 (cost 50)
        press_keys(inp, pygame.K_3)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertEqual(stage.sword_drone_level, 2)
        self.assertEqual(stage.fragments, frags_at_cap - 30)

        press_keys(inp, pygame.K_3)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertEqual(stage.sword_drone_level, 3)
        self.assertEqual(stage.fragments, frags_at_cap - 80)

        # Upgrading past Lv.3 does not spend fragments
        press_keys(inp, pygame.K_3)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertEqual(stage.sword_drone_level, 3)
        self.assertEqual(stage.fragments, frags_at_cap - 80)

    def test_flying_sword_autonomously_targets_and_strikes_enemies(self):
        stage, _, _, _ = _make_stage()
        # Clear starting turret so only the Flying Sword damages the target
        stage.slots[Stage06TowerDefense.STARTING_TURRET_SLOT_INDEX].turret = None

        # Place a Shield target without triggering wave spawns
        stage.wave_director.in_prep = True
        stage.wave_director.prep_timer = 99.0
        target = TowerEnemy(TowerEnemy.KIND_SHIELD, stage.TOWER_X + 75.0, stage.GROUND_Y, stage.TOWER_X)
        stage.enemies.append(target)

        # Place drone close to target and step until it strikes
        drone = stage.flying_swords[0]
        drone.x = target.x - 10.0
        drone.y = target.get_target_point()[1]
        drone.slash_cooldown = 0.0

        initial_hp = target.hp
        step_stage(stage, dt=1.0 / 60.0, ticks=5)
        self.assertLess(target.hp, initial_hp)


class TestStage06WavesAndSixArchetypes(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        random.seed(609)

    def test_wave_director_prep_skip_five_waves_dual_portals_and_all_six_archetypes(self):
        stage, _, _, inp = _make_stage()
        wd = stage.wave_director
        self.assertTrue(wd.in_prep)
        self.assertEqual(wd.current_wave, 0)
        self.assertFalse(wd.all_waves_cleared)

        # Press ENTER to skip Wave 1 prep immediately
        press_keys(inp, pygame.K_RETURN)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertFalse(wd.in_prep)
        self.assertEqual(wd.current_wave, 1)

        seen_kinds: set[str] = set()
        seen_sides: set[str] = set()

        # Drain all 5 waves cleanly by simulating spawns and clearing active enemies each wave
        for expected_wave in range(1, 6):
            if wd.in_prep:
                banner = wd.skip_prep()
                self.assertIsNotNone(banner)
            self.assertEqual(wd.current_wave, expected_wave)

            active: list = []
            for _ in range(300):
                spawned, _, cleared = wd.update(
                    0.2,
                    active,
                    stage.LEFT_PORTAL_X,
                    stage.RIGHT_PORTAL_X,
                    stage.GROUND_Y,
                    stage.TOWER_X,
                )
                for enemy in spawned:
                    seen_kinds.add(enemy.kind)
                    seen_sides.add("left" if enemy.x == stage.LEFT_PORTAL_X else "right")
                # Mark all enemies dead so wave clears once queue empties
                active.clear()
                if cleared:
                    break
            else:
                self.fail(f"Wave {expected_wave} did not complete within 300 ticks")

        self.assertTrue(wd.all_waves_cleared)
        self.assertEqual(seen_sides, {"left", "right"})
        self.assertEqual(
            seen_kinds,
            {"scout", "shield", "gargoyle", "sapper", "caster", "titan"},
        )

    def test_archetype_behaviors_gargoyle_sapper_caster_bolt_slash_and_titan(self):
        stage, _, _, inp = _make_stage()
        stage.enemies.clear()
        stage.flying_swords.clear()
        stage.wave_director.in_prep = True
        stage.wave_director.prep_timer = 99.0

        turret_slot = stage.slots[Stage06TowerDefense.STARTING_TURRET_SLOT_INDEX]
        turret = turret_slot.turret
        turret.fire_timer = 99.0

        # 1. Flying Gargoyle ignores blocking ground turret and flies straight over it
        gargoyle = TowerEnemy(TowerEnemy.KIND_GARGOYLE, turret.x - 10.0, stage.GROUND_Y, stage.TOWER_X)
        self.assertTrue(gargoyle.is_flying)
        turret_hp_before = turret.hp
        for _ in range(30):
            gargoyle.update(1.0 / 60.0, stage.slots, stage.particles)
        self.assertGreater(gargoyle.x, turret.x)
        self.assertEqual(turret.hp, turret_hp_before)

        # 2. Sapper detonates against blocking turret, dealing heavy damage and setting detonated=True
        sapper = TowerEnemy(TowerEnemy.KIND_SAPPER, turret.x - 12.0, stage.GROUND_Y, stage.TOWER_X)
        _, hit_turret, _ = sapper.update(1.0 / 60.0, stage.slots, stage.particles)
        self.assertIs(hit_turret, turret)
        self.assertTrue(sapper.detonated)
        self.assertFalse(sapper.is_alive)
        self.assertEqual(turret.hp, turret_hp_before - sapper.dmg_turret)

        # 3. Caster stops at mid-range and fires EnemyBolt; Hero sword slices EnemyBolt cleanly
        caster = TowerEnemy(TowerEnemy.KIND_CASTER, turret.x - 100.0, stage.GROUND_Y, stage.TOWER_X)
        caster.attack_timer = 0.0
        _, _, bolt = caster.update(1.0 / 60.0, stage.slots, stage.particles)
        self.assertIsNotNone(bolt)

        # Place Hero directly in front of bolt and slash with [X]
        stage.enemy_bolts.append(bolt)
        stage.player_x = bolt.x - 16.0
        stage.player_y = stage.GROUND_Y
        stage.facing = 1
        bolt.y = stage.GROUND_Y - 14.0
        press_keys(inp, pygame.K_x)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertTrue(bolt.is_destroyed)
        self.assertEqual(len(stage.enemy_bolts), 0)

        # Uncut EnemyBolt damages Central Tower on impact
        tower_hp_before = stage.tower_hp
        stage.enemy_bolts.append(EnemyBolt(stage.TOWER_X, stage.GROUND_Y - 40.0, 0.0, 0.0))
        stage.update(1.0 / 60.0)
        self.assertEqual(stage.tower_hp, tower_hp_before - EnemyBolt.TOWER_DAMAGE)

        # 4. Siege Titan is a boss and drops 8 fragments upon defeat
        titan = TowerEnemy(TowerEnemy.KIND_TITAN, stage.TOWER_X + 120.0, stage.GROUND_Y, stage.TOWER_X)
        self.assertTrue(titan.is_boss)
        self.assertEqual(titan.max_hp, 85)
        self.assertEqual(titan.drop_count, 8)
        stage.enemies.append(titan)
        stage.drops.clear()
        titan.hp = 2  # One Hero sword slash away from defeat
        stage.player_x = titan.x - 24.0
        stage.facing = 1
        stage.attack_cooldown = 0.0
        stage.is_attacking = False
        press_keys(inp, pygame.K_x)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertFalse(titan.is_alive)
        self.assertEqual(len(stage.drops), 8)
        self.assertEqual(stage.enemies_defeated, 1)


class TestStage06DropsTowerDefeatAndPostVictorySecret(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        random.seed(610)

    def test_fragment_drop_magnet_and_collection_increments_fragments(self):
        stage, _, _, _ = _make_stage()
        stage.wave_director.prep_timer = 99.0
        start_frags = stage.fragments

        stage.spawn_fragments(stage.player_x + 40.0, stage.player_y - 16.0, count=2, value_each=5)
        self.assertEqual(len(stage.drops), 2)

        # Step until magnetic pull brings fragments into Hero pickup radius
        step_stage(stage, dt=1.0 / 60.0, ticks=30)
        self.assertEqual(stage.fragments, start_frags + 10)
        self.assertEqual(len(stage.drops), 0)

    def test_tower_destruction_sets_game_over_flag(self):
        stage, _, _, _ = _make_stage()
        stage.enemies.clear()
        stage.flying_swords.clear()
        stage.slots[Stage06TowerDefense.STARTING_TURRET_SLOT_INDEX].turret = None
        stage.wave_director.in_prep = True
        stage.wave_director.prep_timer = 99.0

        # Put tower at 5 HP and place a Scout right next to the tower ready to strike
        stage.tower_hp = 5
        scout = TowerEnemy(TowerEnemy.KIND_SCOUT, stage.TOWER_X + 45.0, stage.GROUND_Y, stage.TOWER_X)
        scout.attack_timer = 0.0
        stage.enemies.append(scout)

        stage.update(1.0 / 60.0)
        self.assertEqual(stage.tower_hp, 0)
        self.assertTrue(stage.is_tower_destroyed)

    def test_hero_knockout_triggers_respawn_at_tower(self):
        stage, _, _, _ = _make_stage()
        stage.wave_director.in_prep = True
        stage.wave_director.prep_timer = 99.0
        stage.hero_hp = 1
        stage.player_x = 300.0
        scout = TowerEnemy(TowerEnemy.KIND_SCOUT, 300.0, stage.GROUND_Y, stage.TOWER_X)
        stage.enemies.append(scout)

        stage.update(1.0 / 60.0)
        self.assertEqual(stage.hero_hp, 0)
        self.assertGreater(stage.hero_respawn_timer, 0.0)

        # Clear enemies and advance past respawn duration (2.40s)
        stage.enemies.clear()
        step_stage(stage, dt=0.05, ticks=55)
        self.assertLessEqual(stage.hero_respawn_timer, 0.0)
        self.assertEqual(stage.hero_hp, Stage06TowerDefense.HERO_MAX_HP)
        self.assertEqual(stage.player_x, Stage06TowerDefense.TOWER_X)

    def test_sixth_seal_collection_and_idle_secret_tower_doors_warp(self):
        stage, scene_manager, game_state, inp = _make_stage()

        # Simulate finishing Wave 5 -> triggers all_waves_cleared and spawns 6th Seal
        stage.wave_director.current_wave = 5
        stage.wave_director.in_prep = False
        stage.wave_director.spawn_queue.clear()
        stage.enemies.clear()

        stage.update(1.0 / 60.0)
        self.assertTrue(stage.wave_director.all_waves_cleared)
        self.assertTrue(stage.seal_spawned)
        self.assertFalse(stage.seal_collected)

        # Hero stands right under the descending 6th Seal until it touches pickup radius
        stage.player_x = stage.TOWER_X
        stage.player_y = stage.GROUND_Y
        step_stage(stage, dt=0.05, ticks=35)

        self.assertTrue(stage.seal_collected)
        self.assertIn("stage_06", game_state.collected_seals)
        self.assertTrue(game_state.flags["stage_06_cleared"])
        self.assertIn("stage_07", game_state.unlocked_stages)

        # Verify movement resets post-victory idle timer
        step_stage(stage, dt=0.05, ticks=20)
        self.assertGreater(stage.post_victory_idle_timer, 0.5)
        press_keys(inp, pygame.K_RIGHT)
        stage.update(1.0 / 60.0)
        release_keys(inp, pygame.K_RIGHT)
        clear_frame_keys(inp)
        self.assertEqual(stage.post_victory_idle_timer, 0.0)
        self.assertFalse(stage.doors_open)

        # Return Hero in front of the Central Tower and remain completely still for 18.0s
        stage.player_x = stage.TOWER_X
        stage.player_vx = 0.0
        # Advance to foreshadow threshold (14.5s) -> still closed, foreshadowed=True
        step_stage(stage, dt=0.05, ticks=300)  # 15.0s
        self.assertTrue(stage.secret_foreshadowed)
        self.assertFalse(stage.doors_open)

        # Advance past SECRET_IDLE_THRESHOLD (18.0s) -> doors open!
        step_stage(stage, dt=0.05, ticks=70)  # +3.5s -> 18.5s total
        self.assertTrue(stage.doors_open)

        # Wait for door_open_progress to reach >= 0.85
        step_stage(stage, dt=0.05, ticks=30)
        self.assertGreaterEqual(stage.door_open_progress, 0.85)

        # Press [E] in front of open doors -> secret warp flags + lobby switch!
        press_keys(inp, pygame.K_e)
        stage.update(1.0 / 60.0)
        clear_frame_keys(inp)
        self.assertTrue(game_state.flags.get("stage_06_secret_warp"))
        self.assertTrue(game_state.flags.get("secret_03_unlocked"))
        self.assertEqual(scene_manager.switched_to, [("lobby", False)])


class TestStage06ModularUnits(unittest.TestCase):
    """Direct unit tests for decomposed Stage 06 entities, systems, renderer, and HUD."""

    def setUp(self):
        init_headless_pygame()
        random.seed(611)

    def test_entities_modules_turrets_drones_enemies_drops(self):
        from src.entities.stage_06_tower_defense.stage_06_drops import (
            FloatingCallout,
            FragmentDrop,
        )
        from src.entities.stage_06_tower_defense.stage_06_drones import FlyingSword
        from src.entities.stage_06_tower_defense.stage_06_enemies import (
            EnemyBolt,
            TowerEnemy,
        )
        from src.entities.stage_06_tower_defense.stage_06_turrets import (
            FixedTurret,
            RunicSlot,
            TurretShot,
        )
        from src.shared.fx.effects import ParticleEmitter

        particles = ParticleEmitter()
        surface = make_surface()

        # Turret & RunicSlot & TurretShot
        turret = FixedTurret(280.0, 296.0, "left", level=1)
        slot = RunicSlot(slot_id=1, x=280.0, y=296.0, side="left", turret=turret)
        self.assertIs(slot.turret, turret)
        self.assertEqual(turret.get_upgrade_cost(), 20)
        self.assertTrue(turret.upgrade())
        self.assertEqual(turret.level, 2)
        self.assertEqual(turret.max_hp, 85)
        self.assertTrue(turret.upgrade())
        self.assertEqual(turret.level, 3)
        self.assertIsNone(turret.get_upgrade_cost())
        turret.draw(surface, 0.0, 0, 0)

        shot = TurretShot(300.0, 270.0, 0.0, level=3)
        self.assertEqual(shot.pierce_left, 3)
        self.assertTrue(shot.register_hit(1))
        self.assertFalse(shot.register_hit(1))  # duplicate target ignored
        self.assertTrue(shot.register_hit(2))
        self.assertTrue(shot.register_hit(3))
        self.assertTrue(shot.is_destroyed)

        # FlyingSword idle orbit + draw
        drone = FlyingSword(560.0, 250.0, drone_index=0)
        self.assertIsNone(drone.update(0.05, 2, 560.0, 296.0, 560.0, [], particles))
        drone.draw(surface, 2, 0.0, 0, 0)

        # EnemyBolt + TowerEnemy
        bolt = EnemyBolt(300.0, 270.0, 100.0, 0.0)
        bolt.update(0.1, 1120.0)
        self.assertAlmostEqual(bolt.x, 310.0)
        bolt.draw(surface, 0.0, 0, 0)

        enemy = TowerEnemy(TowerEnemy.KIND_SCOUT, 62.0, 296.0, 560.0)
        enemy.draw(surface, 0.0, 0, 0)

        # FragmentDrop + FloatingCallout
        drop = FragmentDrop(300.0, 290.0, value=5)
        self.assertTrue(drop.update(1.0 / 60.0, 296.0, 300.0, 296.0))
        self.assertTrue(drop.is_collected)
        callout = FloatingCallout(300.0, 250.0, "+5", (255, 215, 0), 0.5)
        self.assertEqual(callout.text, "+5")

    def test_systems_wave_director_and_combat_modules(self):
        from src.systems.stage_06_tower_defense.stage_06_combat import (
            damage_hero,
            damage_tower,
            update_active_slot,
        )
        from src.systems.stage_06_tower_defense.stage_06_wave_director import (
            SpawnEvent,
            WaveDirector,
        )

        wd = WaveDirector()
        ev = SpawnEvent(0.5, "scout", "left")
        self.assertEqual(ev.kind, "scout")
        banner = wd.skip_prep()
        self.assertIn("ONDA 1/5", banner)

        stage, _, _, _ = _make_stage()
        stage.player_x = stage.slots[2].x
        update_active_slot(stage)
        self.assertIs(stage.active_slot, stage.slots[2])

        # Hero knockout starts respawn timer; tower damage reduces tower_hp
        stage.hero_hp = 1
        damage_hero(stage, knock_dir=-1)
        self.assertEqual(stage.hero_hp, 0)
        self.assertGreater(stage.hero_respawn_timer, 0.0)

        damage_tower(stage, 15)
        self.assertEqual(stage.tower_hp, Stage06TowerDefense.TOWER_MAX_HP - 15)

    def test_renderer_and_hud_modules_direct_calls(self):
        from src.scenes.stage_06_tower_defense.stage_06_hud import (
            draw_game_over,
            draw_stage_06_hud,
            draw_victory_banner,
            draw_wave_banner,
        )
        from src.scenes.stage_06_tower_defense.stage_06_renderer import (
            draw_background,
            draw_battlement_and_slots,
            draw_central_tower,
            draw_player,
            draw_portal,
            draw_sixth_seal,
        )

        stage, _, _, _ = _make_stage()
        surface = make_surface()

        draw_background(surface, stage, stage.camera_x, 0, 0)
        draw_central_tower(surface, stage, stage.camera_x, 0, 0)
        draw_portal(surface, stage, stage.LEFT_PORTAL_X, stage.camera_x, 0, 0)
        draw_battlement_and_slots(surface, stage, stage.camera_x, 0, 0)
        draw_player(surface, stage, stage.camera_x, 0, 0)
        draw_sixth_seal(surface, stage, stage.camera_x, 0, 0)

        draw_stage_06_hud(surface, stage)
        draw_wave_banner(surface, stage)
        draw_victory_banner(surface, stage)
        draw_game_over(surface, stage)


class TestStage06CanvasRendering(unittest.TestCase):
    def test_draw_all_states_on_scale_2_canvas(self):
        random.seed(606)
        stage, _, _, _ = _make_stage()
        canvas = Canvas((640, 360), 2)
        step_stage(stage, dt=1.0 / 60.0, ticks=15)
        stage.player_x = stage.slots[0].x
        stage.is_attacking = True
        stage.attack_timer = 0.1
        stage.update(1.0 / 60.0)
        stage.draw(canvas)
        stage.wave_director.all_waves_cleared = True
        stage.seal_spawned = True
        stage.draw(canvas)
        stage.seal_collected = True
        stage.doors_open = True
        stage.door_open_progress = 1.0
        stage.player_x = stage.TOWER_X
        stage.draw(canvas)
        stage.is_tower_destroyed = True
        stage.draw(canvas)


if __name__ == "__main__":
    unittest.main()
