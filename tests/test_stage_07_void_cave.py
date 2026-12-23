"""End-to-end headless scene tests for Stage 07 (Caverna do Vazio)."""
import random
import unittest
import pygame

from src.core.input_manager import InputManager
from src.scenes.stage_07_void_cave.stage_07_scene import Stage07VoidCave
from src.states.game_state import GameState
from tests.helpers import (
    clear_frame_keys,
    init_headless_pygame,
    key_down,
    make_surface,
    press_keys,
    release_keys,
    step_stage,
)


class _SpySceneManager:
    def __init__(self):
        self.switches: list[tuple[str, bool]] = []

    def switch_to(self, stage_id: str, immediate: bool = False):
        self.switches.append((stage_id, immediate))


def _make_stage(seed: int = 42):
    scene_manager = _SpySceneManager()
    game_state = GameState()
    input_manager = InputManager()
    stage = Stage07VoidCave(
        scene_manager,
        game_state,
        input_manager,
        rng=random.Random(seed),
    )
    stage.enter("lobby")
    return stage, scene_manager, game_state, input_manager


def _tap_key(stage: Stage07VoidCave, inp: InputManager, key: int, dt: float = 1.0 / 60.0):
    ev = key_down(key)
    stage.handle_event(ev)
    press_keys(inp, key)
    stage.update(dt)
    clear_frame_keys(inp)
    release_keys(inp, key)


class TestStage07LifecycleAndShortcuts(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_enter_update_draw_offscreen_without_assets(self):
        stage, _, _, _ = _make_stage()
        surface = make_surface()

        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertEqual(stage.exploration.current_room_id, "entry_rift")
        self.assertEqual(stage.player.xp, 0)

        step_stage(stage, dt=1.0 / 60.0, ticks=10)
        stage.draw(surface)

    def test_universal_shortcuts_esc_returns_to_lobby_and_r_resets_stage(self):
        stage, scene_manager, _, inp = _make_stage()

        stage.player.hp = 42.0
        stage.player.hunger = 30.0
        stage.player.bleeding = True
        stage.exploration.transition_to_room("stalker_corridor", 100.0, 180.0)

        _tap_key(stage, inp, pygame.K_r)
        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertEqual(stage.exploration.current_room_id, "entry_rift")
        self.assertEqual(stage.player.hp, stage.player.max_hp)
        self.assertFalse(stage.player.bleeding)

        _tap_key(stage, inp, pygame.K_ESCAPE)
        self.assertEqual(scene_manager.switches, [("lobby", False)])

    def test_inventory_overlay_toggle_and_render(self):
        stage, _, _, inp = _make_stage()
        surface = make_surface()

        self.assertFalse(stage.inventory_open)
        _tap_key(stage, inp, pygame.K_i)
        self.assertTrue(stage.inventory_open)
        stage.draw(surface)

        _tap_key(stage, inp, pygame.K_TAB)
        self.assertFalse(stage.inventory_open)


class TestStage07ExplorationTrapBaitAndPacifistClear(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_bear_trap_mutilates_pursuer_legs_before_combat_and_persists_into_battle(self):
        stage, _, _, inp = _make_stage(seed=7)
        surface = make_surface()

        stage.player.add_item("bear_trap", 1)
        stage.exploration.transition_to_room("stalker_corridor", 260.0, 180.0)
        stage.exploration.player_facing = (1.0, 0.0)

        # Place Bear Trap via hotkey '1'
        _tap_key(stage, inp, pygame.K_1)
        self.assertEqual(len(stage.exploration.current_traps), 1)
        trap = stage.exploration.current_traps[0]
        self.assertTrue(trap.armed)

        # Move pursuer onto the trap
        pursuer = stage.exploration.current_enemies[0]
        pursuer.x = trap.x + 4.0
        pursuer.y = trap.y
        stage.exploration.player_x = 120.0
        stage.update(0.1)

        self.assertFalse(trap.armed)
        self.assertTrue(pursuer.legs_severed_pre_combat)
        self.assertTrue(pursuer.get_part("legs").destroyed)
        stage.draw(surface)

        # Trigger combat with the trapped pursuer and verify legs remain severed
        stage.start_combat(pursuer)
        self.assertEqual(stage.mode, stage.MODE_COMBAT)
        self.assertIsNotNone(stage.combat)
        self.assertTrue(stage.combat.enemy.get_part("legs").destroyed)
        stage.draw(surface)

    def test_pacifist_non_violent_clear_claims_seal_without_double_counting(self):
        stage, scene_manager, game_state, inp = _make_stage(seed=11)
        surface = make_surface()

        # 1. Shadow Chamber: distract Void Hound with bait hotkey '2'
        stage.player.add_item("ration", 2)
        stage.exploration.transition_to_room("shadow_chamber", 220.0, 195.0)
        stage.exploration.player_facing = (1.0, 0.0)
        _tap_key(stage, inp, pygame.K_2)
        stage.update(0.1)

        hound = next(
            e for e in stage.exploration.current_enemies if e.enemy_id == "void_hound"
        )
        self.assertIsNotNone(hound.distracted_pos)

        # 2. Pacify Void Adept via branching dialogue
        adept = next(
            e for e in stage.exploration.current_enemies if e.enemy_id == "void_adept"
        )
        stage.exploration.player_x = adept.x - 40.0
        stage.exploration.player_y = adept.y
        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.mode, stage.MODE_DIALOGUE)
        stage.draw(surface)

        # Pick choice 0 (deceive/recite seal oath) -> next node -> pacify
        for _ in range(4):
            if stage.mode != stage.MODE_DIALOGUE:
                break
            _tap_key(stage, inp, pygame.K_e)

        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertTrue(adept.pacified)

        # 3. Reach Seal Sanctum and claim the 7th Cosmic Seal with 0 enemies defeated
        stage.exploration.transition_to_room("seal_sanctum", 445.0, 180.0)
        _tap_key(stage, inp, pygame.K_e)

        self.assertEqual(stage.mode, stage.MODE_VICTORY)
        self.assertEqual(stage.enemies_defeated_in_combat, 0)
        self.assertEqual(stage.player.xp, 0)
        self.assertTrue(game_state.flags["stage_07_cleared"])
        self.assertEqual(game_state.seals_collected, 1)
        stage.draw(surface)

        # Replaying and claiming seal again must not double-count
        _tap_key(stage, inp, pygame.K_r)
        stage.exploration.transition_to_room("seal_sanctum", 445.0, 180.0)
        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.mode, stage.MODE_VICTORY)
        self.assertEqual(game_state.seals_collected, 1)

        # Confirm on victory returns to lobby
        _tap_key(stage, inp, pygame.K_RETURN)
        self.assertEqual(scene_manager.switches[-1], ("lobby", False))


class TestStage07CombatCoinFlipAndGameOver(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_combat_item_menu_lists_all_owned_consumables_including_ration_and_torch(self):
        stage, _, _, inp = _make_stage(seed=3)
        surface = make_surface()

        stage.player.inventory = {
            "bandage": 1,
            "purifying_herb": 1,
            "ration": 1,
            "torch": 1,
            "lucky_coin": 1,
            "bear_trap": 1,
        }
        stage.exploration.transition_to_room("stalker_corridor", 120.0, 180.0)
        pursuer = stage.exploration.current_enemies[0]
        stage.start_combat(pursuer)

        consumables = stage.get_combat_consumable_ids()
        self.assertEqual(
            set(consumables),
            {"bandage", "purifying_herb", "ration", "torch"},
        )

        # Open item submenu via navigation and render
        stage.combat_submenu = "item"
        stage.draw(surface)

        # Guard action works cleanly
        stage.combat_submenu = "action"
        stage.combat_action_index = stage.COMBAT_ACTIONS.index("guard")
        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.mode, stage.MODE_COMBAT)
        self.assertEqual(stage.player.xp, 0)

    def test_risk_chest_coin_flip_with_lucky_coin_overlay_flow(self):
        stage, _, _, inp = _make_stage(seed=101)
        surface = make_surface()

        stage.player.add_item("lucky_coin", 1)
        risk = stage.exploration.current_risk_interactables[0]
        stage.exploration.player_x = risk.x
        stage.exploration.player_y = risk.y

        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.mode, stage.MODE_COIN_FLIP)
        stage.draw(surface)

        # Toggle Lucky Coin ON ('L') and flip ('E')
        _tap_key(stage, inp, pygame.K_l)
        self.assertTrue(stage.coin_flip_use_lucky)

        _tap_key(stage, inp, pygame.K_e)
        self.assertIsNotNone(stage.coin_flip_result)
        self.assertTrue(stage.coin_flip_result.used_lucky_coin)
        self.assertEqual(len(stage.coin_flip_result.rolls), 2)
        stage.draw(surface)

        # Confirm result to return to exploration
        _tap_key(stage, inp, pygame.K_e)
        self.assertTrue(risk.resolved)
        self.assertIn(stage.mode, (stage.MODE_EXPLORE, stage.MODE_GAME_OVER))

    def test_game_over_state_triggers_on_zero_hp_and_supports_restart_or_lobby(self):
        stage, scene_manager, _, inp = _make_stage()
        surface = make_surface()

        stage.player.hp = 1.0
        stage.player.bleeding = True
        stage.update(3.5)

        self.assertEqual(stage.mode, stage.MODE_GAME_OVER)
        stage.draw(surface)

        # Restart with R
        _tap_key(stage, inp, pygame.K_r)
        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertEqual(stage.player.hp, stage.player.max_hp)

        # Force Game Over again and exit with ESC
        stage.player.hp = 0.0
        stage.update(0.05)
        self.assertEqual(stage.mode, stage.MODE_GAME_OVER)
        _tap_key(stage, inp, pygame.K_ESCAPE)
        self.assertEqual(scene_manager.switches[-1], ("lobby", False))

    def test_exploration_hotkeys_and_low_mind_distortion_render(self):
        stage, _, _, inp = _make_stage()
        surface = make_surface()

        stage.player.hp = 60.0
        stage.player.hunger = 40.0
        stage.player.mind = 10.0
        stage.player.torch_timer = 0.0
        stage.player.bleeding = True
        stage.player.infected = True
        stage.player.infection_stage = 2
        stage.player.add_item("purifying_herb", 1)

        # Render low mind distortion + dark cave
        stage.draw(surface)

        # Hotkey 3: Torch, 4: Bandage, 5: Purifying Herb, 6: Eat Ration
        _tap_key(stage, inp, pygame.K_3)
        self.assertTrue(stage.player.torch_lit)
        _tap_key(stage, inp, pygame.K_4)
        self.assertFalse(stage.player.bleeding)
        _tap_key(stage, inp, pygame.K_5)
        self.assertFalse(stage.player.infected)
        _tap_key(stage, inp, pygame.K_6)
        self.assertGreater(stage.player.hunger, 70.0)
        stage.draw(surface)

    def test_combat_telegraphed_coin_flip_and_surgical_target_flow(self):
        stage, _, _, inp = _make_stage(seed=19)
        surface = make_surface()

        stage.exploration.transition_to_room("stalker_corridor", 120.0, 180.0)
        pursuer = stage.exploration.current_enemies[0]
        stage.start_combat(pursuer)

        # Enter target submenu and strike torso (turn 1 -> enemy telegraphs coin flip)
        _tap_key(stage, inp, pygame.K_e)  # select "strike" -> target submenu
        self.assertEqual(stage.combat_submenu, "target")
        _tap_key(stage, inp, pygame.K_DOWN)  # legs
        _tap_key(stage, inp, pygame.K_DOWN)  # torso (70 HP, keeps weapon_arm intact)
        stage.draw(surface)

        _tap_key(stage, inp, pygame.K_e)  # strike torso
        self.assertIsNotNone(stage.combat)
        self.assertIsNotNone(stage.combat.pending_telegraph)
        stage.draw(surface)

        # Ignore telegraph by striking torso again -> triggers MODE_COIN_FLIP
        _tap_key(stage, inp, pygame.K_e)
        _tap_key(stage, inp, pygame.K_DOWN)
        _tap_key(stage, inp, pygame.K_DOWN)
        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.mode, stage.MODE_COIN_FLIP)
        stage.draw(surface)

        # Switch side to COROA and resolve flip
        _tap_key(stage, inp, pygame.K_RIGHT)
        _tap_key(stage, inp, pygame.K_e)
        self.assertIsNotNone(stage.coin_flip_result)
        stage.draw(surface)

        # Dismiss coin flip overlay
        _tap_key(stage, inp, pygame.K_e)
        self.assertIn(stage.mode, (stage.MODE_COMBAT, stage.MODE_GAME_OVER))


if __name__ == "__main__":
    unittest.main()
