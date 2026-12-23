"""Headless unit tests for Stage 07 surgical combat, functional damage, attrition & coin flip."""
import random
import unittest

from src.entities.stage_07_void_cave.stage_07_models import PlayerSurvivalState
from src.systems.stage_07_void_cave.stage_07_combat import CombatSession
from src.systems.stage_07_void_cave.stage_07_content_loader import load_stage_07_catalog
from src.systems.stage_07_void_cave.stage_07_survival import (
    COIN_HEADS,
    COIN_TAILS,
    CoinFlipChallenge,
    SurvivalSystem,
    can_use_heavy_strike,
    cripple_limb,
    get_accuracy_penalty,
    get_active_conditions,
    get_attack_damage_multiplier,
    get_distortion_level,
    get_move_speed_multiplier,
    inflict_bleeding,
    inflict_infection,
    resolve_coin_flip,
    use_item,
)


class _FixedSequenceRng(random.Random):
    """Deterministic RNG stub returning caller-specified floats and choices."""

    def __init__(self, floats: list[float] | None = None, choices: list[str] | None = None):
        super().__init__(0)
        self._floats = list(floats or [0.0])
        self._choices = list(choices or [COIN_HEADS])

    def random(self) -> float:
        if len(self._floats) > 1:
            return self._floats.pop(0)
        return self._floats[0]

    def choice(self, seq):
        if self._choices:
            picked = self._choices.pop(0) if len(self._choices) > 1 else self._choices[0]
            if picked in seq:
                return picked
        return seq[0]


class TestStage07SurvivalAndCoinFlip(unittest.TestCase):
    """Verifies functional damage, coupled attrition, and Coin Flip + Lucky Coin."""

    def setUp(self) -> None:
        self.catalog = load_stage_07_catalog()
        self.player = PlayerSurvivalState(
            hp=100.0,
            max_hp=100.0,
            hunger=100.0,
            mind=100.0,
            torch_timer=0.0,
            inventory={
                "bandage": 2,
                "purifying_herb": 2,
                "ration": 2,
                "torch": 2,
                "lucky_coin": 2,
                "bear_trap": 1,
            },
        )

    def test_bleeding_drains_hp_in_exploration_and_is_cured_by_bandage(self) -> None:
        survival = SurvivalSystem()
        inflict_bleeding(self.player)
        self.assertTrue(self.player.bleeding)

        self.player.hp = 80.0
        events = survival.update_exploration(self.player, dt=3.5, ambient_darkness=0.5)
        self.assertLess(self.player.hp, 80.0)
        self.assertTrue(any("Sangramento" in msg for msg in events))

        hp_before_bandage = self.player.hp
        ok, msg = use_item(self.player, self.catalog.items["bandage"])
        self.assertTrue(ok)
        self.assertFalse(self.player.bleeding)
        self.assertAlmostEqual(self.player.hp, hp_before_bandage + 10.0)
        self.assertIn("Atadura", msg)

    def test_infection_escalates_and_is_cured_by_purifying_herb(self) -> None:
        survival = SurvivalSystem()
        inflict_infection(self.player)
        self.assertTrue(self.player.infected)
        self.assertEqual(self.player.infection_stage, 1)

        hp_before = self.player.hp
        mind_before = self.player.mind
        events = survival.update_exploration(self.player, dt=8.5, ambient_darkness=0.0)
        self.assertGreater(self.player.infection_stage, 1)
        self.assertLess(self.player.hp, hp_before)
        self.assertLess(self.player.mind, mind_before)
        self.assertTrue(any("Corrupção" in msg for msg in events))

        ok, msg = use_item(self.player, self.catalog.items["purifying_herb"])
        self.assertTrue(ok)
        self.assertFalse(self.player.infected)
        self.assertEqual(self.player.infection_stage, 0)
        self.assertIn("Erva Purificadora", msg)

    def test_crippled_limbs_change_capabilities(self) -> None:
        self.assertTrue(can_use_heavy_strike(self.player))
        self.assertAlmostEqual(get_move_speed_multiplier(self.player), 1.0)
        self.assertAlmostEqual(get_attack_damage_multiplier(self.player), 1.0)

        cripple_limb(self.player, "right_arm")
        self.assertTrue(self.player.right_arm_crippled)
        self.assertFalse(can_use_heavy_strike(self.player))
        self.assertLess(get_attack_damage_multiplier(self.player), 1.0)

        cripple_limb(self.player, "legs")
        self.assertTrue(self.player.legs_crippled)
        self.assertLess(get_move_speed_multiplier(self.player), 1.0)

        conditions = get_active_conditions(self.player)
        labels = [label for label, _ in conditions]
        self.assertTrue(any("Braço" in label for label in labels))
        self.assertTrue(any("Pernas" in label for label in labels))

    def test_hunger_drains_applies_starvation_penalty_and_recovers_with_ration(self) -> None:
        survival = SurvivalSystem()
        self.player.hunger = 26.0
        self.player.hp = 100.0
        survival.update_exploration(self.player, dt=4.0, ambient_darkness=0.5)

        self.assertLessEqual(self.player.hunger, 25.0)
        self.assertAlmostEqual(self.player.effective_max_hp, 75.0)
        self.assertLessEqual(self.player.hp, 75.0)
        self.assertLess(get_attack_damage_multiplier(self.player), 1.0)

        ok, _ = use_item(self.player, self.catalog.items["ration"])
        self.assertTrue(ok)
        self.assertGreater(self.player.hunger, 25.0)
        self.assertAlmostEqual(self.player.effective_max_hp, 100.0)

    def test_void_darkness_drains_mind_and_torch_halts_drain(self) -> None:
        survival = SurvivalSystem()
        self.player.torch_timer = 0.0
        self.player.mind = 30.0

        survival.update_exploration(self.player, dt=10.0, ambient_darkness=0.8)
        self.assertLessEqual(self.player.mind, 25.0)
        self.assertGreater(get_accuracy_penalty(self.player), 0.0)
        self.assertGreater(get_distortion_level(self.player), 0.0)

        mind_after_dark = self.player.mind
        ok, _ = use_item(self.player, self.catalog.items["torch"])
        self.assertTrue(ok)
        self.assertGreater(self.player.torch_timer, 0.0)

        survival.update_exploration(self.player, dt=5.0, ambient_darkness=0.8)
        self.assertAlmostEqual(self.player.mind, mind_after_dark)
        self.assertLess(self.player.torch_timer, 45.0)

    def test_coin_flip_single_and_lucky_coin_two_tosses_deterministic(self) -> None:
        # Single coin loses when roll differs from choice
        rng_lose = _FixedSequenceRng(choices=[COIN_TAILS])
        res_lose = resolve_coin_flip(COIN_HEADS, self.player, use_lucky_coin=False, rng=rng_lose)
        self.assertFalse(res_lose.won)
        self.assertEqual(res_lose.rolls, (COIN_TAILS,))
        self.assertFalse(res_lose.used_lucky_coin)
        self.assertEqual(self.player.inventory["lucky_coin"], 2)

        # Lucky coin tosses 2 coins: first misses, second matches -> wins & consumes 1 coin
        rng_lucky = _FixedSequenceRng(choices=[COIN_TAILS, COIN_HEADS])
        challenge = CoinFlipChallenge(
            title="Aposta do Vazio",
            description="Escolha Cara ou Coroa.",
            source="risk_interactable",
        )
        res_win = challenge.resolve(COIN_HEADS, self.player, use_lucky_coin=True, rng=rng_lucky)
        self.assertTrue(res_win.won)
        self.assertEqual(res_win.rolls, (COIN_TAILS, COIN_HEADS))
        self.assertTrue(res_win.used_lucky_coin)
        self.assertEqual(self.player.inventory["lucky_coin"], 1)
        self.assertTrue(challenge.resolved)


class TestStage07SurgicalCombat(unittest.TestCase):
    """Verifies Zero XP, surgical body-part targeting, Guard vs telegraphs, and traps."""

    def setUp(self) -> None:
        self.catalog = load_stage_07_catalog()
        self.player = PlayerSurvivalState(
            hp=100.0,
            max_hp=100.0,
            hunger=90.0,
            mind=90.0,
            torch_timer=30.0,
            inventory={
                "bandage": 2,
                "purifying_herb": 2,
                "ration": 1,
                "torch": 1,
                "lucky_coin": 2,
            },
        )

    def _spawn_enemy(self, room_id: str = "stalker_corridor", spawn_index: int = 0):
        room = self.catalog.rooms[room_id]
        return self.catalog.create_enemy_state(room.enemy_spawns[spawn_index], room_id)

    def test_victory_grants_zero_xp_and_logs_warning(self) -> None:
        enemy = self._spawn_enemy("stalker_corridor")
        # Weakened head so one strike defeats the pursuer cleanly
        enemy.get_part("head").hp = 10
        rng = _FixedSequenceRng(floats=[0.0])

        session = CombatSession(self.player, enemy, self.catalog.items, rng=rng)
        logs = session.player_strike("head")

        self.assertEqual(session.status, "victory")
        self.assertFalse(enemy.alive)
        self.assertEqual(session.xp_gained, 0)
        self.assertEqual(self.player.xp, 0)
        self.assertTrue(any("XP" in line for line in logs))

    def test_severing_weapon_arm_disables_cleaver_attacks(self) -> None:
        enemy = self._spawn_enemy("stalker_corridor")
        enemy.get_part("weapon_arm").hp = 15
        rng = _FixedSequenceRng(floats=[0.0])

        session = CombatSession(self.player, enemy, self.catalog.items, rng=rng)
        session.player_strike("weapon_arm")

        self.assertTrue(enemy.get_part("weapon_arm").destroyed)
        active_ids = {atk.id for atk in enemy.active_attacks()}
        self.assertNotIn("cleaver_sever", active_ids)
        self.assertNotIn("heavy_slash", active_ids)

    def test_severing_legs_exposes_head_and_boosts_flee_chance(self) -> None:
        enemy = self._spawn_enemy("stalker_corridor")
        rng = _FixedSequenceRng(floats=[0.0])
        session = CombatSession(self.player, enemy, self.catalog.items, rng=rng)

        head_hit_before = session.get_target_hit_chance("head")
        flee_before = session.get_flee_chance()

        enemy.get_part("legs").hp = 10
        session.player_strike("legs")

        self.assertTrue(enemy.get_part("legs").destroyed)
        self.assertGreater(session.get_target_hit_chance("head"), head_hit_before)
        self.assertGreater(session.get_flee_chance(), flee_before)

    def test_pre_combat_trap_starts_enemy_with_mutilated_legs(self) -> None:
        enemy = self._spawn_enemy("stalker_corridor")
        enemy.legs_severed_pre_combat = True
        rng = _FixedSequenceRng(floats=[0.0])

        session = CombatSession(self.player, enemy, self.catalog.items, rng=rng)
        self.assertTrue(enemy.get_part("legs").destroyed)
        self.assertLess(enemy.get_part("torso").hp, enemy.get_part("torso").max_hp)
        self.assertTrue(any("Armadilha" in line for line in session.combat_log))

    def test_guard_completely_negates_telegraphed_coin_flip_attack(self) -> None:
        enemy = self._spawn_enemy("stalker_corridor")
        rng = _FixedSequenceRng(floats=[0.0])
        session = CombatSession(self.player, enemy, self.catalog.items, rng=rng)

        # Force a telegraphed coin-flip attack
        cleaver_flip = next(atk for atk in enemy.attacks if atk.id == "cleaver_sever")
        session.pending_telegraph = cleaver_flip

        hp_before = self.player.hp
        logs = session.player_guard()

        self.assertEqual(session.status, "ongoing")
        self.assertIsNone(session.pending_coin_flip)
        self.assertIsNone(session.pending_telegraph)
        self.assertEqual(self.player.hp, hp_before)
        self.assertFalse(self.player.right_arm_crippled)
        self.assertFalse(self.player.bleeding)
        self.assertTrue(any("anulou" in line.lower() or "bloqueou" in line.lower() for line in logs))

    def test_unguarded_telegraphed_coin_flip_triggers_challenge_and_lucky_coin_saves(self) -> None:
        enemy = self._spawn_enemy("stalker_corridor")
        rng = _FixedSequenceRng(floats=[0.0], choices=[COIN_TAILS, COIN_HEADS])
        session = CombatSession(self.player, enemy, self.catalog.items, rng=rng)

        cleaver_flip = next(atk for atk in enemy.attacks if atk.id == "cleaver_sever")
        session.pending_telegraph = cleaver_flip

        # Attack torso instead of guarding -> triggers coin flip
        session.player_strike("torso")
        self.assertEqual(session.status, "awaiting_coin_flip")
        self.assertIsNotNone(session.pending_coin_flip)

        hp_before_flip = self.player.hp
        result = session.resolve_pending_coin_flip(COIN_HEADS, use_lucky_coin=True)
        self.assertTrue(result.won)
        self.assertEqual(result.rolls, (COIN_TAILS, COIN_HEADS))
        self.assertEqual(session.status, "ongoing")
        self.assertEqual(self.player.hp, hp_before_flip)
        self.assertFalse(self.player.right_arm_crippled)

    def test_failed_coin_flip_cripples_arm_and_blocks_heavy_strike(self) -> None:
        enemy = self._spawn_enemy("stalker_corridor")
        rng = _FixedSequenceRng(floats=[0.0], choices=[COIN_TAILS])
        session = CombatSession(self.player, enemy, self.catalog.items, rng=rng)

        cleaver_flip = next(atk for atk in enemy.attacks if atk.id == "cleaver_sever")
        session.pending_telegraph = cleaver_flip

        session.player_strike("torso")
        self.assertEqual(session.status, "awaiting_coin_flip")

        result = session.resolve_pending_coin_flip(COIN_HEADS, use_lucky_coin=False)
        self.assertFalse(result.won)
        self.assertTrue(self.player.right_arm_crippled)
        self.assertTrue(self.player.bleeding)
        self.assertLess(self.player.hp, 100.0)

        # Heavy two-handed strike must now be blocked
        self.assertFalse(session.can_heavy_strike())
        torso_hp_before = enemy.get_part("torso").hp
        logs = session.player_heavy_strike("torso")
        self.assertFalse(session.last_action_accepted)
        self.assertEqual(enemy.get_part("torso").hp, torso_hp_before)
        self.assertTrue(any("braço" in line.lower() for line in logs))

    def test_crippled_legs_reduce_flee_chance_and_combat_items_work(self) -> None:
        enemy = self._spawn_enemy("stalker_corridor")
        # Disable coin-flip arm so consecutive item turns stay in standard combat
        enemy.get_part("weapon_arm").hp = 0
        rng = _FixedSequenceRng(floats=[0.99])  # guaranteed flee fail
        session = CombatSession(self.player, enemy, self.catalog.items, rng=rng)

        normal_flee = session.get_flee_chance()
        cripple_limb(self.player, "legs")
        self.assertLess(session.get_flee_chance(), normal_flee)

        # Bleeding + bandage in combat
        inflict_bleeding(self.player)
        self.player.hp = 60.0
        session.player_use_item("bandage")
        self.assertTrue(session.last_action_accepted)
        self.assertFalse(self.player.bleeding)

        # Ration & torch also usable in combat per task spec
        self.player.hunger = 30.0
        session.player_use_item("ration")
        self.assertTrue(session.last_action_accepted)
        self.assertGreater(self.player.hunger, 50.0)

        self.player.torch_timer = 0.0
        session.player_use_item("torch")
        self.assertTrue(session.last_action_accepted)
        self.assertGreater(self.player.torch_timer, 0.0)

    def test_enemy_telegraphs_coin_flip_and_severing_arm_cancels_it(self) -> None:
        enemy = self._spawn_enemy("stalker_corridor")
        rng = _FixedSequenceRng(floats=[0.0])
        session = CombatSession(self.player, enemy, self.catalog.items, rng=rng)

        # Turn 1: striking torso triggers enemy telegraph for cleaver_sever
        session.player_strike("torso")
        self.assertIsNotNone(session.pending_telegraph)
        self.assertEqual(session.pending_telegraph.id, "cleaver_sever")

        # Turn 2: severing weapon_arm immediately cancels the pending telegraph
        enemy.get_part("weapon_arm").hp = 10
        logs = session.player_strike("weapon_arm")
        self.assertTrue(enemy.get_part("weapon_arm").destroyed)
        self.assertIsNone(session.pending_telegraph)
        self.assertEqual(session.status, "ongoing")
        self.assertTrue(any("interrompido" in line.lower() for line in logs))

    def test_guard_halves_standard_attack_damage(self) -> None:
        enemy = self._spawn_enemy("stalker_corridor")
        # Destroy weapon_arm so only legs (crushing_lunge, 14 dmg) and torso (9 dmg) remain
        enemy.get_part("weapon_arm").hp = 0
        rng = _FixedSequenceRng(floats=[0.0])
        session = CombatSession(self.player, enemy, self.catalog.items, rng=rng)

        hp_before = self.player.hp
        session.player_guard()
        # Crushing lunge is 14 dmg -> halved to 7 dmg when guarding
        self.assertAlmostEqual(hp_before - self.player.hp, 7.0)

    def test_lethal_coin_flip_defeats_player_on_loss(self) -> None:
        adept = self._spawn_enemy("shadow_chamber", spawn_index=1)
        rng = _FixedSequenceRng(floats=[0.0], choices=[COIN_TAILS])
        session = CombatSession(self.player, adept, self.catalog.items, rng=rng)

        curse_flip = next(atk for atk in adept.attacks if atk.id == "void_curse_flip")
        session.pending_telegraph = curse_flip

        session.player_strike("torso")
        self.assertEqual(session.status, "awaiting_coin_flip")

        result = session.resolve_pending_coin_flip(COIN_HEADS, use_lucky_coin=False)
        self.assertFalse(result.won)
        self.assertEqual(self.player.hp, 0.0)
        self.assertEqual(session.status, "defeat")


if __name__ == "__main__":
    unittest.main()
