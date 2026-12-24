"""Headless unit tests for Stage 07 EarthBound solo combat, rolling HP, Prece, Courage & status."""
import random
import unittest

from src.entities.stage_07_void_cave.stage_07_models import (
    ECCENTRIC_STATUS_ID,
    EnemyAttackData,
    EnemyState,
    PlayerState,
)
from src.systems.stage_07_void_cave.stage_07_combat import CombatSession, roll_enemy_drop
from src.systems.stage_07_void_cave.stage_07_content_loader import load_stage_07_catalog
from src.systems.stage_07_void_cave.stage_07_survival import (
    cure_eccentric_status,
    describe_item,
    get_combat_hit_chance,
    get_guts_survive_chance,
    get_smash_crit_chance,
    inflict_eccentric_status,
    is_movement_inverted,
    use_backpack_item,
)


class _FixedSequenceRng(random.Random):
    """Deterministic RNG stub returning caller-specified floats and choices."""

    def __init__(
        self,
        floats: list[float] | None = None,
        choice_index: int = 0,
    ) -> None:
        super().__init__(0)
        self._floats = list(floats if floats is not None else [0.5])
        self._choice_index = choice_index

    def random(self) -> float:
        if len(self._floats) > 1:
            return self._floats.pop(0)
        return self._floats[0]

    def choice(self, seq):
        return seq[self._choice_index % len(seq)]


def _make_enemy(
    catalog,
    enemy_id: str = "espectro_espelho",
    hp_override: int | None = None,
) -> EnemyState:
    template = catalog.enemies[enemy_id]
    enemy = EnemyState(
        instance_id=f"test_{enemy_id}",
        enemy_id=template.id,
        name=template.name,
        room_id="sala_3_abismo_invertido",
        tier=template.tier,
        is_boss=template.is_boss,
        max_hp=hp_override if hp_override is not None else template.max_hp,
        hp=hp_override if hp_override is not None else template.max_hp,
        attack_power=template.attack_power,
        defense=template.defense,
        x=200.0,
        y=180.0,
        auto_win_chance=template.auto_win_chance,
        drop_chance=template.drop_chance,
        drop_pool=list(template.drop_pool),
        attacks=list(template.attacks),
        prece_stages_required=template.prece_stages_required,
        prece_messages=list(template.prece_messages),
        normal_attack_barrier_message=template.normal_attack_barrier_message,
    )
    return enemy


class TestRollingHPCounter(unittest.TestCase):
    """Verifies AC-04, AC-05, AC-06, AC-07: real-time rolling HP odometer calibrated for solo."""

    def setUp(self) -> None:
        self.catalog = load_stage_07_catalog()

    def test_lethal_damage_rolls_down_over_time_and_only_defeats_at_zero(self) -> None:
        player = self.catalog.create_player_state()
        player.target_hp = 30
        player.displayed_hp = 30.0
        enemy = _make_enemy(self.catalog, "colosso_vazio")
        # High float -> no guts survival, attack hits, enemy hits with heavy attack
        rng = _FixedSequenceRng(floats=[0.5, 0.99, 0.99], choice_index=0)
        session = CombatSession(
            player=player,
            enemy=enemy,
            items_catalog=self.catalog.items,
            prece_data=self.catalog.narrative.prece,
            rolling_hp_rate=12.0,
            rng=rng,
        )

        session.player_attack()

        # Target HP dropped to 0, but displayed_hp is still 30.0 -> NOT defeated yet!
        self.assertEqual(player.target_hp, 0)
        self.assertEqual(player.displayed_hp, 30.0)
        self.assertEqual(session.status, "ongoing")

        # After 1.0s at 12 HP/s -> displayed_hp = 18.0 (solo-friendly reaction window)
        session.update(1.0)
        self.assertAlmostEqual(player.displayed_hp, 18.0, places=3)
        self.assertEqual(session.status, "ongoing")

        # After another 1.0s -> displayed_hp = 6.0, still alive!
        session.update(1.0)
        self.assertAlmostEqual(player.displayed_hp, 6.0, places=3)
        self.assertEqual(session.status, "ongoing")

        # Final 0.6s brings displayed_hp to 0.0 -> NOW defeat triggers
        session.update(0.6)
        self.assertEqual(player.displayed_hp, 0.0)
        self.assertEqual(session.status, "defeat")
        self.assertTrue(player.is_defeated())

    def test_healing_mid_roll_stops_and_reverses_pending_lethal_damage(self) -> None:
        player = self.catalog.create_player_state()
        player.backpack = ["pocao_brasa"]
        player.target_hp = 0
        player.displayed_hp = 24.0
        enemy = _make_enemy(self.catalog, "eco_errante")
        # Enemy attack does 12 - 4 = 8 dmg, which won't kill after +45 heal
        rng = _FixedSequenceRng(floats=[0.99], choice_index=0)
        session = CombatSession(
            player=player,
            enemy=enemy,
            items_catalog=self.catalog.items,
            prece_data=self.catalog.narrative.prece,
            rolling_hp_rate=12.0,
            rng=rng,
        )

        # Roll down slightly to 18.0
        session.update(0.5)
        self.assertAlmostEqual(player.displayed_hp, 18.0, places=3)
        self.assertEqual(session.status, "ongoing")

        # Use Poção de Brasa (+45 HP) before counter hits 0 -> survives!
        session.player_use_item(0)
        self.assertGreater(player.target_hp, 18)
        self.assertEqual(session.status, "ongoing")

        # Updating now rolls displayed_hp UPWARD toward target_hp
        before = player.displayed_hp
        session.update(0.5)
        self.assertGreater(player.displayed_hp, before)
        self.assertEqual(session.status, "ongoing")

    def test_winning_battle_mid_roll_stops_pending_lethal_damage(self) -> None:
        player = self.catalog.create_player_state()
        player.target_hp = 0
        player.displayed_hp = 15.0
        enemy = _make_enemy(self.catalog, "eco_errante", hp_override=10)
        # Hit succeeds, no crit, no drop
        rng = _FixedSequenceRng(floats=[0.1, 0.99, 0.99])
        session = CombatSession(
            player=player,
            enemy=enemy,
            items_catalog=self.catalog.items,
            prece_data=self.catalog.narrative.prece,
            rolling_hp_rate=12.0,
            rng=rng,
        )

        session.player_attack()

        self.assertEqual(session.status, "victory")
        self.assertGreater(player.displayed_hp, 0.0)
        self.assertGreaterEqual(player.target_hp, 1)
        self.assertFalse(player.is_defeated())

        # Further dt updates do not drain HP after victory
        hp_at_victory = player.displayed_hp
        session.update(5.0)
        self.assertEqual(player.displayed_hp, hp_at_victory)
        self.assertEqual(session.status, "victory")


class TestPreceAndFinalBoss(unittest.TestCase):
    """Verifies AC-08, AC-09, AC-10: Prece command in normal combat and Final Boss climax."""

    def setUp(self) -> None:
        self.catalog = load_stage_07_catalog()

    def test_prece_command_is_present_and_gives_narrative_and_heal_in_normal_battle(self) -> None:
        player = self.catalog.create_player_state()
        player.target_hp = 80
        player.displayed_hp = 80.0
        enemy = _make_enemy(self.catalog, "eco_errante")
        # Enemy hits for 12 - 4 = 8; Prece heals +14 -> net +6
        rng = _FixedSequenceRng(floats=[0.99], choice_index=0)
        session = CombatSession(
            player=player,
            enemy=enemy,
            items_catalog=self.catalog.items,
            prece_data=self.catalog.narrative.prece,
            rng=rng,
        )

        self.assertIn("Prece", session.get_command_labels())
        logs = session.player_prece()

        self.assertTrue(any("Prece" in line or "Espada" in line or "Vazio" in line for line in logs))
        self.assertGreater(player.target_hp, 80)
        self.assertEqual(session.status, "ongoing")

    def test_final_boss_cannot_be_finished_by_normal_attacks_and_requires_prece_stages(self) -> None:
        player = self.catalog.create_player_state()
        player.backpack = ["bomba_astral"]
        boss = _make_enemy(self.catalog, "soberano_vazio", hp_override=10)
        rng = _FixedSequenceRng(floats=[0.1, 0.99, 0.99], choice_index=0)
        session = CombatSession(
            player=player,
            enemy=boss,
            items_catalog=self.catalog.items,
            prece_data=self.catalog.narrative.prece,
            rng=rng,
        )

        # Normal attack cannot finish boss -> clamps at 1 HP with barrier message
        atk_logs = session.player_attack()
        self.assertEqual(boss.hp, 1)
        self.assertTrue(boss.alive)
        self.assertEqual(session.status, "ongoing")
        self.assertTrue(any("barreira" in line.lower() or "prece" in line.lower() for line in atk_logs))

        # Burst damage item also cannot bypass boss barrier
        burst_logs = session.player_use_item(0)
        self.assertEqual(boss.hp, 1)
        self.assertTrue(boss.alive)
        self.assertEqual(session.status, "ongoing")
        self.assertTrue(any("barreira" in line.lower() or "prece" in line.lower() for line in burst_logs))

        # Advance Prece emotional stages (3 required)
        required = boss.prece_stages_required
        self.assertEqual(required, 3)

        for stage in range(1, required):
            # Keep player alive during scripted boss hits
            player.target_hp = player.max_hp
            player.displayed_hp = float(player.max_hp)
            logs = session.player_prece()
            self.assertEqual(boss.prece_stages_completed, stage)
            self.assertEqual(session.status, "ongoing")
            self.assertTrue(any("prece" in line.lower() for line in logs))

        # Final Prece seals and defeats the Final Boss!
        player.target_hp = 0
        player.displayed_hp = 12.0  # Even while rolling toward 0, final Prece saves the player!
        final_logs = session.player_prece()
        self.assertEqual(boss.prece_stages_completed, required)
        self.assertEqual(session.status, "victory")
        self.assertTrue(boss.is_defeated())
        self.assertGreater(player.displayed_hp, 0.0)
        self.assertTrue(any("prece" in line.lower() or "sel" in line.lower() for line in final_logs))


class TestCourageAndSafeEccentricStatus(unittest.TestCase):
    """Verifies AC-17, AC-18, AC-19: Courage (1 HP + SMAAAASH!!) and safe eccentric status."""

    def setUp(self) -> None:
        self.catalog = load_stage_07_catalog()

    def test_courage_relics_increase_crit_and_willpower_chances_without_level_up(self) -> None:
        player = self.catalog.create_player_state()
        player.backpack = []
        base = player.effective_courage(self.catalog.items)

        player.add_item("amuleto_coragem")
        with_amulet = player.effective_courage(self.catalog.items)
        self.assertGreater(with_amulet, base)
        self.assertGreater(get_smash_crit_chance(with_amulet), get_smash_crit_chance(base))
        self.assertGreater(get_guts_survive_chance(with_amulet), get_guts_survive_chance(base))

    def test_courage_triggers_1hp_willpower_survival_on_mortal_blow(self) -> None:
        player = self.catalog.create_player_state()
        player.target_hp = 20
        player.displayed_hp = 20.0
        player.backpack = ["amuleto_coragem"]
        enemy = _make_enemy(self.catalog, "colosso_vazio")
        # 1) player hit roll=0.1 (hits), 2) crit roll=0.99 (no crit), 3) guts roll=0.01 (survives!)
        rng = _FixedSequenceRng(floats=[0.1, 0.99, 0.01], choice_index=0)
        session = CombatSession(
            player=player,
            enemy=enemy,
            items_catalog=self.catalog.items,
            prece_data=self.catalog.narrative.prece,
            rng=rng,
        )

        logs = session.player_attack()

        self.assertTrue(session.last_guts_survived)
        self.assertEqual(player.target_hp, 1)
        self.assertTrue(any("1 hp" in line.lower() or "coragem" in line.lower() for line in logs))

    def test_courage_triggers_smaaash_critical_hit_with_amplified_damage(self) -> None:
        player = self.catalog.create_player_state()
        player.backpack = ["insignia_destemor"]

        enemy_normal = _make_enemy(self.catalog, "sentinela_fenda")
        rng_normal = _FixedSequenceRng(floats=[0.1, 0.99, 0.99], choice_index=0)
        session_normal = CombatSession(
            player=player,
            enemy=enemy_normal,
            items_catalog=self.catalog.items,
            advantage="player_advantage",
            rng=rng_normal,
        )
        session_normal.player_attack()
        normal_damage = enemy_normal.max_hp - enemy_normal.hp

        enemy_crit = _make_enemy(self.catalog, "sentinela_fenda")
        # hit=0.1 (hits), crit=0.01 (SMAAAASH!!)
        rng_crit = _FixedSequenceRng(floats=[0.1, 0.01], choice_index=0)
        session_crit = CombatSession(
            player=player,
            enemy=enemy_crit,
            items_catalog=self.catalog.items,
            advantage="player_advantage",
            rng=rng_crit,
        )
        crit_logs = session_crit.player_attack()
        crit_damage = enemy_crit.max_hp - enemy_crit.hp

        self.assertTrue(session_crit.last_smash)
        self.assertGreater(crit_damage, normal_damage)
        self.assertTrue(any("SMAAAASH!!" in line for line in crit_logs))

    def test_eccentric_status_lowers_accuracy_never_locks_turn_and_is_curable(self) -> None:
        player = self.catalog.create_player_state()
        player.backpack = ["tonico_lucidez"]

        normal_hit = get_combat_hit_chance(player)
        self.assertFalse(is_movement_inverted(player))

        msg = inflict_eccentric_status(player, ECCENTRIC_STATUS_ID)
        self.assertIsNotNone(msg)
        self.assertEqual(player.status, ECCENTRIC_STATUS_ID)
        self.assertTrue(is_movement_inverted(player))

        dizzy_hit = get_combat_hit_chance(player)
        self.assertLess(dizzy_hit, normal_hit)
        self.assertGreater(dizzy_hit, 0.5)

        # In combat, player can still attack (never locked out, never self-harm)
        enemy = _make_enemy(self.catalog, "espectro_espelho")
        # Roll 0.85 -> misses under vertigem (0.80), would have hit normally (0.95)
        rng = _FixedSequenceRng(floats=[0.85], choice_index=0)
        session = CombatSession(
            player=player,
            enemy=enemy,
            items_catalog=self.catalog.items,
            advantage="player_advantage",
            rng=rng,
        )
        hp_before = player.target_hp
        miss_logs = session.player_attack()
        self.assertTrue(session.last_action_accepted)
        self.assertEqual(player.target_hp, hp_before, "Eccentric status must never cause self-harm.")
        self.assertTrue(any("errou" in line.lower() or "vertigem" in line.lower() for line in miss_logs))

        # Cure via Tônico de Lucidez
        session.player_use_item(0)
        self.assertIsNone(player.status)
        self.assertFalse(is_movement_inverted(player))

        # Reject forbidden lockout statuses
        with self.assertRaises(ValueError):
            inflict_eccentric_status(player, "stun")
        with self.assertRaises(ValueError):
            inflict_eccentric_status(player, "paralisia")

        # Direct cure helper works cleanly
        inflict_eccentric_status(player, ECCENTRIC_STATUS_ID)
        self.assertTrue(cure_eccentric_status(player))
        self.assertIsNone(player.status)


class TestContactAdvantageItemsAndDrops(unittest.TestCase):
    """Verifies AC-12, AC-13, AC-15, AC-16 in combat."""

    def setUp(self) -> None:
        self.catalog = load_stage_07_catalog()

    def test_contact_advantage_controls_turn_initiative(self) -> None:
        # Player advantage: enemy does not counter on turn 1
        p_adv = self.catalog.create_player_state()
        e_adv = _make_enemy(self.catalog, "espectro_espelho")
        s_adv = CombatSession(
            player=p_adv,
            enemy=e_adv,
            items_catalog=self.catalog.items,
            advantage="player_advantage",
            rng=_FixedSequenceRng(floats=[0.1, 0.99]),
        )
        s_adv.player_attack()
        self.assertEqual(p_adv.target_hp, p_adv.max_hp)
        self.assertLess(e_adv.hp, e_adv.max_hp)

        # Enemy advantage: enemy strikes immediately on combat start
        p_ambush = self.catalog.create_player_state()
        e_ambush = _make_enemy(self.catalog, "espectro_espelho")
        s_ambush = CombatSession(
            player=p_ambush,
            enemy=e_ambush,
            items_catalog=self.catalog.items,
            advantage="enemy_advantage",
            rng=_FixedSequenceRng(floats=[0.99], choice_index=1),
        )
        self.assertLess(p_ambush.target_hp, p_ambush.max_hp)
        self.assertEqual(s_ambush.status, "ongoing")

    def test_burst_item_and_passive_relic_usage_and_descriptions(self) -> None:
        player = self.catalog.create_player_state()
        player.backpack = ["cristal_faisca", "amuleto_coragem"]

        # Description is non-empty Portuguese text
        self.assertIn("45", describe_item(self.catalog.items["cristal_faisca"]))
        self.assertIn("Coragem", describe_item(self.catalog.items["amuleto_coragem"]))

        # Passive relic cannot be consumed
        ok, msg, _ = use_backpack_item(player, 1, self.catalog.items, in_combat=True)
        self.assertFalse(ok)
        self.assertIn("passiva", msg.lower())
        self.assertEqual(len(player.backpack), 2)

        # Burst item deals damage in combat and finishes low-HP enemy
        enemy = _make_enemy(self.catalog, "eco_errante", hp_override=34)
        session = CombatSession(
            player=player,
            enemy=enemy,
            items_catalog=self.catalog.items,
            rng=_FixedSequenceRng(floats=[0.01], choice_index=0),
        )
        session.player_use_item(0)
        self.assertEqual(session.status, "victory")
        self.assertIn(session.dropped_item_id, enemy.drop_pool)

    def test_roll_enemy_drop_respects_drop_chance(self) -> None:
        enemy = _make_enemy(self.catalog, "eco_errante")
        self.assertIn(
            roll_enemy_drop(enemy, _FixedSequenceRng(floats=[0.05], choice_index=0)),
            enemy.drop_pool,
        )
        self.assertIsNone(
            roll_enemy_drop(enemy, _FixedSequenceRng(floats=[0.95], choice_index=0))
        )

    def test_defend_halves_damage_and_boss_cannot_be_fled(self) -> None:
        player_normal = self.catalog.create_player_state()
        enemy_a = _make_enemy(self.catalog, "colosso_vazio")
        s_normal = CombatSession(
            player=player_normal,
            enemy=enemy_a,
            items_catalog=self.catalog.items,
            rng=_FixedSequenceRng(floats=[0.99], choice_index=0),
        )
        s_normal.player_attack()
        dmg_normal = player_normal.max_hp - player_normal.target_hp

        player_guard = self.catalog.create_player_state()
        enemy_b = _make_enemy(self.catalog, "colosso_vazio")
        s_guard = CombatSession(
            player=player_guard,
            enemy=enemy_b,
            items_catalog=self.catalog.items,
            rng=_FixedSequenceRng(floats=[0.99], choice_index=0),
        )
        s_guard.player_defend()
        dmg_guard = player_guard.max_hp - player_guard.target_hp
        self.assertLess(dmg_guard, dmg_normal)

        # Cannot flee from Final Boss
        boss = _make_enemy(self.catalog, "soberano_vazio")
        s_boss = CombatSession(
            player=self.catalog.create_player_state(),
            enemy=boss,
            items_catalog=self.catalog.items,
            rng=_FixedSequenceRng(floats=[0.0]),
        )
        s_boss.player_flee()
        self.assertFalse(s_boss.last_action_accepted)
        self.assertEqual(s_boss.status, "ongoing")

        # Can flee from normal enemy
        normal_enemy = _make_enemy(self.catalog, "eco_errante")
        s_flee = CombatSession(
            player=self.catalog.create_player_state(),
            enemy=normal_enemy,
            items_catalog=self.catalog.items,
            rng=_FixedSequenceRng(floats=[0.1]),
        )
        s_flee.player_flee()
        self.assertEqual(s_flee.status, "fled")


if __name__ == "__main__":
    unittest.main()
