"""Headless unit tests for Stage 07 5-room exploration, contact advantage, auto-win, backpack & inscriptions."""
import random
import unittest

from src.entities.stage_07_void_cave.stage_07_models import ECCENTRIC_STATUS_ID
from src.systems.stage_07_void_cave.stage_07_content_loader import load_stage_07_catalog
from src.systems.stage_07_void_cave.stage_07_dialogue import InscriptionReader
from src.systems.stage_07_void_cave.stage_07_exploration import (
    Stage07Exploration,
    determine_contact_advantage,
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


class TestStage07ExplorationAndInteractions(unittest.TestCase):
    """Verifies AC-10a, AC-11–AC-16, AC-18, AC-19, AC-24 for overworld simulation."""

    def setUp(self) -> None:
        self.catalog = load_stage_07_catalog()
        self.player = self.catalog.create_player_state()
        self.exploration = Stage07Exploration(
            self.catalog, rng=_FixedSequenceRng(floats=[0.5])
        )

    def test_catalog_is_not_mutated_across_exploration_runs(self) -> None:
        pickup = self.exploration.current_pickups[0]
        self.exploration.player_x = pickup.x
        self.exploration.player_y = pickup.y
        self.exploration.interact(self.player)

        self.assertTrue(pickup.collected)
        catalog_room = self.catalog.rooms["sala_1_entrada"]
        self.assertTrue(all(not p.collected for p in catalog_room.pickups))

        fresh = Stage07Exploration(self.catalog)
        self.assertTrue(all(not p.collected for p in fresh.current_pickups))

    def test_navigation_across_all_five_connected_rooms(self) -> None:
        self.assertEqual(self.exploration.current_room_id, "sala_1_entrada")

        expected_rooms = [
            "sala_2_galeria_ecos",
            "sala_3_abismo_invertido",
            "sala_4_antecamara_selo",
            "sala_5_camara_chefe",
        ]
        for next_room in expected_rooms:
            self.exploration.player_x = 604.0
            self.exploration.player_y = 180.0
            events = self.exploration.update(0.2, 1.0, 0.0, self.player)
            self.assertEqual(self.exploration.current_room_id, next_room)
            self.assertTrue(any(e.kind == "room_changed" for e in events))

        # Return west to Sala 4
        self.exploration.player_x = 34.0
        self.exploration.player_y = 180.0
        events = self.exploration.update(0.2, -1.0, 0.0, self.player)
        self.assertEqual(self.exploration.current_room_id, "sala_4_antecamara_selo")
        self.assertTrue(any(e.kind == "room_changed" for e in events))

    def test_contact_direction_determines_player_enemy_and_neutral_advantage(self) -> None:
        self.exploration.transition_to_room("sala_3_abismo_invertido", 100.0, 180.0)
        enemy = self.exploration.current_enemies[0]
        enemy.x = 300.0
        enemy.y = 180.0
        enemy.facing_x = 1.0
        enemy.facing_y = 0.0

        # Player behind enemy -> player_advantage
        self.assertEqual(
            determine_contact_advantage(280.0, 180.0, (1.0, 0.0), enemy),
            "player_advantage",
        )

        # Enemy behind player -> enemy_advantage
        enemy.facing_x = -1.0
        enemy.facing_y = 0.0
        self.assertEqual(
            determine_contact_advantage(280.0, 180.0, (-1.0, 0.0), enemy),
            "enemy_advantage",
        )

        # Face to face -> neutral
        self.assertEqual(
            determine_contact_advantage(280.0, 180.0, (1.0, 0.0), enemy),
            "neutral",
        )

    def test_easy_enemy_probabilistic_auto_win_and_drop_vs_normal_combat(self) -> None:
        # Case 1: roll < auto_win_chance (0.80) AND roll < drop_chance (0.20) -> instant auto_win + drop
        exp_win = Stage07Exploration(
            self.catalog, rng=_FixedSequenceRng(floats=[0.10, 0.05], choice_index=0)
        )
        exp_win.transition_to_room("sala_2_galeria_ecos", 100.0, 180.0)
        easy_enemy = exp_win.current_enemies[0]
        self.assertEqual(easy_enemy.tier, "easy")

        exp_win.player_x = easy_enemy.x - 16.0
        exp_win.player_y = easy_enemy.y
        bag_before = len(self.player.backpack)

        events = exp_win.update(0.05, 1.0, 0.0, self.player)
        self.assertTrue(any(e.kind == "auto_win" for e in events))
        self.assertFalse(any(e.kind == "combat_triggered" for e in events))
        self.assertFalse(easy_enemy.alive)
        self.assertTrue(any(e.kind == "item_dropped" for e in events))
        self.assertEqual(len(self.player.backpack), bag_before + 1)

        # Case 2: roll >= auto_win_chance (0.80) -> opens regular combat!
        exp_fight = Stage07Exploration(
            self.catalog, rng=_FixedSequenceRng(floats=[0.95])
        )
        exp_fight.transition_to_room("sala_2_galeria_ecos", 100.0, 180.0)
        easy_enemy2 = exp_fight.current_enemies[0]
        exp_fight.player_x = easy_enemy2.x - 16.0
        exp_fight.player_y = easy_enemy2.y

        events_fight = exp_fight.update(0.05, 1.0, 0.0, self.player)
        self.assertTrue(any(e.kind == "combat_triggered" for e in events_fight))
        self.assertFalse(any(e.kind == "auto_win" for e in events_fight))
        self.assertTrue(easy_enemy2.alive)

    def test_medium_hard_and_boss_enemies_never_auto_win(self) -> None:
        exp = Stage07Exploration(self.catalog, rng=_FixedSequenceRng(floats=[0.0]))
        for room_id in (
            "sala_3_abismo_invertido",
            "sala_4_antecamara_selo",
            "sala_5_camara_chefe",
        ):
            with self.subTest(room_id=room_id):
                exp.transition_to_room(room_id, 80.0, 180.0)
                enemy = exp.current_enemies[0]
                exp.player_x = enemy.x - 16.0
                exp.player_y = enemy.y
                events = exp.update(0.05, 1.0, 0.0, self.player)
                self.assertTrue(any(e.kind == "combat_triggered" for e in events))
                self.assertFalse(any(e.kind == "auto_win" for e in events))

    def test_six_slot_backpack_full_swap_decline_and_discard_flow(self) -> None:
        # Fill all 6 slots
        self.player.backpack = ["pocao_brasa"] * 6
        self.assertTrue(self.player.is_backpack_full())

        pickup = next(
            p for p in self.exploration.current_pickups if p.item_id == "cristal_faisca"
        )
        self.exploration.player_x = pickup.x
        self.exploration.player_y = pickup.y

        # Attempt pickup with full bag -> emits backpack_full without silent loss
        events = self.exploration.interact(self.player)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].kind, "backpack_full")
        self.assertFalse(pickup.collected)
        self.assertIsNotNone(self.exploration.pending_item_offer)

        # Decline keeps pickup on floor and backpack untouched
        decline_ev = self.exploration.decline_pending_item()
        self.assertEqual(decline_ev.kind, "info")
        self.assertFalse(pickup.collected)
        self.assertIsNone(self.exploration.pending_item_offer)
        self.assertEqual(self.player.backpack, ["pocao_brasa"] * 6)

        # Interact again and swap slot 2
        self.exploration.interact(self.player)
        swap_ev = self.exploration.resolve_pending_item_swap(self.player, 2)
        self.assertEqual(swap_ev.kind, "pickup_collected")
        self.assertTrue(pickup.collected)
        self.assertEqual(self.player.backpack[2], "cristal_faisca")
        self.assertEqual(len(self.player.backpack), 6)

        # Discard slot 0 frees a slot
        discard_ev = self.exploration.discard_backpack_item(self.player, 0)
        self.assertEqual(discard_ev.kind, "info")
        self.assertEqual(len(self.player.backpack), 5)

    def test_eccentric_status_hazard_inverts_overworld_movement_and_dissipates(self) -> None:
        self.exploration.transition_to_room("sala_3_abismo_invertido", 150.0, 180.0)
        # Step inside Névoa de Vertigem (rect [120, 145, 72, 70])
        events = self.exploration.update(0.1, 0.0, 0.0, self.player)
        self.assertEqual(self.player.status, ECCENTRIC_STATUS_ID)
        self.assertTrue(any(e.kind == "status_inflicted" for e in events))

        # Move to open space in Sala 1 while afflicted
        self.exploration.transition_to_room("sala_1_entrada", 200.0, 180.0)
        start_x = self.exploration.player_x
        # Pressing RIGHT (+1, 0) moves LEFT under Vertigem do Vazio
        self.exploration.update(0.2, 1.0, 0.0, self.player)
        self.assertLess(self.exploration.player_x, start_x)

        # Natural dissipation over time restores normal movement
        cured_events = []
        for _ in range(30):
            cured_events.extend(self.exploration.update(0.5, 0.0, 0.0, self.player))
        self.assertIsNone(self.player.status)
        self.assertTrue(any(e.kind == "status_cured" for e in cured_events))

        x_after_cure = self.exploration.player_x
        self.exploration.update(0.2, 1.0, 0.0, self.player)
        self.assertGreater(self.exploration.player_x, x_after_cure)

    def test_sala_4_cave_inscription_links_prece_to_final_boss(self) -> None:
        self.exploration.transition_to_room("sala_4_antecamara_selo", 215.0, 180.0)
        prompt = self.exploration.get_nearby_prompt(self.player)
        self.assertIsNotNone(prompt)
        self.assertIn("Inscrição", prompt)

        events = self.exploration.interact(self.player)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].kind, "inscription_read")
        self.assertEqual(events[0].dialogue_id, "inscricao_prece_chefe")

        reader = InscriptionReader(self.catalog.narrative.inscriptions)
        ins = reader.start(events[0].dialogue_id)
        self.assertTrue(reader.active)
        full_text = " ".join(ins.lines).lower()
        self.assertIn("prece", full_text)
        self.assertIn("soberano", full_text)

        # Step through all lines until closed
        steps = 0
        while reader.active:
            reader.advance()
            steps += 1
            self.assertLess(steps, 20)
        self.assertFalse(reader.active)

    def test_seal_altar_requires_boss_defeated_before_claiming(self) -> None:
        self.exploration.transition_to_room("sala_5_camara_chefe", 525.0, 180.0)

        # Boss still alive -> cannot claim yet
        blocked = self.exploration.interact(self.player)
        self.assertEqual(blocked[0].kind, "info")
        self.assertFalse(self.exploration.seal_claimed)

        # Defeat boss -> now altar grants the 7th Cosmic Seal
        boss = self.exploration.current_enemies[0]
        self.exploration.mark_enemy_defeated(boss)

        claimed = self.exploration.interact(self.player)
        self.assertEqual(claimed[0].kind, "seal_claimed")
        self.assertTrue(self.exploration.seal_claimed)

    def test_visible_enemies_patrol_and_chase_within_aggro_radius(self) -> None:
        self.exploration.transition_to_room("sala_2_galeria_ecos", 60.0, 260.0)
        enemy = self.exploration.current_enemies[0]
        # Far from player -> enemy patrols toward its next patrol point
        start_pos = (enemy.x, enemy.y)
        self.exploration.update(0.5, 0.0, 0.0, self.player)
        self.assertNotEqual((enemy.x, enemy.y), start_pos)

        # Move player within aggro_radius -> enemy chases player
        self.exploration.player_x = enemy.x - 60.0
        self.exploration.player_y = enemy.y
        dist_before = abs(enemy.x - self.exploration.player_x)
        self.exploration.update(0.3, 0.0, 0.0, self.player)
        dist_after = abs(enemy.x - self.exploration.player_x)
        self.assertLess(dist_after, dist_before)


if __name__ == "__main__":
    unittest.main()
