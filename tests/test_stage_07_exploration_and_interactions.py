"""Headless unit tests for Stage 07 5-room exploration, contact advantage, auto-win, backpack & inscriptions."""
import random
import unittest

from src.entities.stage_07_void_cave.stage_07_models import ECCENTRIC_STATUS_ID
from src.systems.stage_07_void_cave.stage_07_content_loader import load_stage_07_catalog
from src.systems.stage_07_void_cave.stage_07_dialogue import InscriptionReader
from src.systems.stage_07_void_cave.stage_07_exploration import (
    Stage07Exploration,
    determine_contact_advantage,
    determine_strike_advantage,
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

    def test_visible_enemies_patrol_and_only_chase_inside_frontal_vision_cone(self) -> None:
        self.exploration.transition_to_room("sala_2_galeria_ecos", 60.0, 260.0)
        enemy = self.exploration.current_enemies[0]
        enemy.x = 310.0
        enemy.y = 135.0
        enemy.facing_x = 1.0
        enemy.facing_y = 0.0
        enemy.patrol_points = [(310.0, 135.0), (470.0, 135.0)]
        enemy.patrol_index = 1

        # Far from player -> enemy patrols along patrol points
        start_pos = (enemy.x, enemy.y)
        self.exploration.update(0.3, 0.0, 0.0, self.player)
        self.assertGreater(enemy.x, start_pos[0])
        self.assertGreater(enemy.facing_x, 0.5)

        # Place player BEHIND the enemy within aggro_radius -> enemy must NOT snap-face or chase!
        self.exploration.player_x = enemy.x - 55.0
        self.exploration.player_y = enemy.y
        self.exploration.update(0.3, 0.0, 0.0, self.player)
        self.assertGreater(
            enemy.facing_x,
            0.5,
            "Enemy must not instantly snap-face a player standing behind it.",
        )
        self.assertFalse(enemy.alerted)

        # Place player IN FRONT of enemy within aggro_radius -> alerts after delay and chases
        self.exploration.player_x = enemy.x + 65.0
        self.exploration.player_y = enemy.y
        dist_before = abs(self.exploration.player_x - enemy.x)
        for _ in range(10):
            self.exploration.update(0.1, 0.0, 0.0, self.player)
        self.assertTrue(enemy.alerted)
        dist_after = abs(self.exploration.player_x - enemy.x)
        self.assertLess(dist_after, dist_before)

    def test_persona_sword_strike_advantage_front_side_back_and_enemy_body_contact(self) -> None:
        # 1. Strike from BACK -> player_advantage
        exp = Stage07Exploration(self.catalog, rng=_FixedSequenceRng(floats=[0.95]))
        exp.transition_to_room("sala_3_abismo_invertido", 100.0, 180.0)
        enemy = exp.current_enemies[0]
        enemy.x = 300.0
        enemy.y = 180.0
        enemy.facing_x = 1.0
        enemy.facing_y = 0.0
        exp.player_x = 276.0
        exp.player_y = 180.0
        exp.player_facing = (1.0, 0.0)

        events = exp.trigger_player_strike(self.player)
        combat_ev = next((e for e in events if e.kind == "combat_triggered"), None)
        self.assertIsNotNone(combat_ev)
        self.assertEqual(combat_ev.advantage, "player_advantage")
        self.assertTrue(exp.is_striking)

        # 2. Strike from SIDE (flank) -> player_advantage
        exp2 = Stage07Exploration(self.catalog, rng=_FixedSequenceRng(floats=[0.95]))
        exp2.transition_to_room("sala_3_abismo_invertido", 100.0, 180.0)
        enemy2 = exp2.current_enemies[0]
        enemy2.x = 300.0
        enemy2.y = 180.0
        enemy2.facing_x = 1.0
        enemy2.facing_y = 0.0
        exp2.player_x = 300.0
        exp2.player_y = 156.0
        exp2.player_facing = (0.0, 1.0)

        events2 = exp2.trigger_player_strike(self.player)
        combat_ev2 = next((e for e in events2 if e.kind == "combat_triggered"), None)
        self.assertIsNotNone(combat_ev2)
        self.assertEqual(combat_ev2.advantage, "player_advantage")

        # 3. Strike from FRONT -> neutral
        exp3 = Stage07Exploration(self.catalog, rng=_FixedSequenceRng(floats=[0.95]))
        exp3.transition_to_room("sala_3_abismo_invertido", 100.0, 180.0)
        enemy3 = exp3.current_enemies[0]
        enemy3.x = 300.0
        enemy3.y = 180.0
        enemy3.facing_x = 1.0
        enemy3.facing_y = 0.0
        exp3.player_x = 324.0
        exp3.player_y = 180.0
        exp3.player_facing = (-1.0, 0.0)

        events3 = exp3.trigger_player_strike(self.player)
        combat_ev3 = next((e for e in events3 if e.kind == "combat_triggered"), None)
        self.assertIsNotNone(combat_ev3)
        self.assertEqual(combat_ev3.advantage, "neutral")

        # 4. Enemy touches player first (no strike) -> enemy_advantage
        exp4 = Stage07Exploration(self.catalog, rng=_FixedSequenceRng(floats=[0.95]))
        exp4.transition_to_room("sala_3_abismo_invertido", 100.0, 180.0)
        enemy4 = exp4.current_enemies[0]
        enemy4.x = 300.0
        enemy4.y = 180.0
        enemy4.facing_x = 1.0
        enemy4.facing_y = 0.0
        exp4.player_x = 315.0
        exp4.player_y = 180.0
        exp4.player_facing = (-1.0, 0.0)

        events4 = exp4.update(0.05, 0.0, 0.0, self.player)
        combat_ev4 = next((e for e in events4 if e.kind == "combat_triggered"), None)
        self.assertIsNotNone(combat_ev4)
        self.assertEqual(combat_ev4.advantage, "enemy_advantage")

        # 5. Easy enemy struck by player still rolls probabilistic Auto-Win (< 100%)
        exp5 = Stage07Exploration(self.catalog, rng=_FixedSequenceRng(floats=[0.10, 0.99]))
        exp5.transition_to_room("sala_2_galeria_ecos", 100.0, 180.0)
        easy = exp5.current_enemies[0]
        exp5.player_x = easy.x - 24.0
        exp5.player_y = easy.y
        exp5.player_facing = (1.0, 0.0)

        events5 = exp5.trigger_player_strike(self.player)
        self.assertTrue(any(e.kind == "auto_win" for e in events5))
        self.assertFalse(easy.alive)

    def test_boss_cannot_be_back_attacked_or_flanked_for_player_advantage(self) -> None:
        exp = Stage07Exploration(self.catalog, rng=_FixedSequenceRng(floats=[0.95]))
        exp.transition_to_room("sala_5_camara_chefe", 100.0, 180.0)
        boss = exp.current_enemies[0]
        self.assertTrue(boss.is_boss)
        boss.x = 350.0
        boss.y = 180.0
        boss.facing_x = -1.0
        boss.facing_y = 0.0

        # Back and side angles must still yield neutral for boss
        self.assertEqual(determine_strike_advantage(376.0, 180.0, boss), "neutral")
        self.assertEqual(determine_strike_advantage(350.0, 156.0, boss), "neutral")
        self.assertEqual(
            determine_contact_advantage(376.0, 180.0, (-1.0, 0.0), boss),
            "neutral",
        )

        # Sword strike from behind boss triggers combat in neutral initiative
        exp.player_x = 374.0
        exp.player_y = 180.0
        exp.player_facing = (-1.0, 0.0)
        events = exp.trigger_player_strike(self.player)
        combat_ev = next((e for e in events if e.kind == "combat_triggered"), None)
        self.assertIsNotNone(combat_ev)
        self.assertEqual(combat_ev.advantage, "neutral")

        # Direct body contact with boss also yields neutral (never enemy_advantage)
        exp.strike_cooldown = 0.0
        exp.strike_timer = 0.0
        exp.player_x = boss.x - 10.0
        exp.player_y = boss.y
        contact_events = exp.update(0.05, 0.0, 0.0, self.player)
        contact_ev = next((e for e in contact_events if e.kind == "combat_triggered"), None)
        self.assertIsNotNone(contact_ev)
        self.assertEqual(contact_ev.advantage, "neutral")

    def test_entering_boss_room_emits_boss_intro_only_while_boss_alive(self) -> None:
        # Walk from Sala 4 east exit into Sala 5 while boss is alive
        self.exploration.transition_to_room("sala_4_antecamara_selo", 604.0, 180.0)
        events = self.exploration.update(0.2, 1.0, 0.0, self.player)
        self.assertEqual(self.exploration.current_room_id, "sala_5_camara_chefe")
        self.assertTrue(any(e.kind == "room_changed" for e in events))
        intro_ev = next((e for e in events if e.kind == "boss_intro_triggered"), None)
        self.assertIsNotNone(intro_ev)
        self.assertIsNotNone(intro_ev.enemy)
        self.assertTrue(intro_ev.enemy.is_boss)
        self.assertEqual(intro_ev.advantage, "neutral")
        self.assertEqual(intro_ev.dialogue_id, "boss_intro_dialogue")

        # Defeat boss, leave to Sala 4, and re-enter Sala 5 -> no intro re-trigger
        self.exploration.mark_enemy_defeated(intro_ev.enemy)
        self.exploration.player_x = 34.0
        self.exploration.player_y = 180.0
        self.exploration.update(0.2, -1.0, 0.0, self.player)
        self.assertEqual(self.exploration.current_room_id, "sala_4_antecamara_selo")

        self.exploration.player_x = 604.0
        self.exploration.player_y = 180.0
        reenter_events = self.exploration.update(0.2, 1.0, 0.0, self.player)
        self.assertEqual(self.exploration.current_room_id, "sala_5_camara_chefe")
        self.assertTrue(any(e.kind == "room_changed" for e in reenter_events))
        self.assertFalse(any(e.kind == "boss_intro_triggered" for e in reenter_events))
        self.assertFalse(any(e.kind == "combat_triggered" for e in reenter_events))


class TestStage07ChaseAroundObstacles(unittest.TestCase):
    """spec-007 AC-11: an alerted enemy walks around walls instead of pushing into them."""

    def _chase(self, enemy_pos, player_pos, facing):
        catalog = load_stage_07_catalog()
        player = catalog.create_player_state()
        exploration = Stage07Exploration(catalog, rng=_FixedSequenceRng(floats=[0.99]))
        exploration.transition_to_room("sala_2_galeria_ecos", *player_pos)
        enemy, *others = exploration.current_enemies
        for other in others:
            other.alive = False
        enemy.x, enemy.y = enemy_pos
        enemy.facing_x, enemy.facing_y = facing
        enemy.alerted = True
        for _ in range(60 * 8):
            events = exploration.update(1.0 / 60.0, 0.0, 0.0, player)
            if any(e.kind == "combat_triggered" for e in events):
                return events
            self.assertFalse(
                exploration._collides_with_walls(
                    enemy.x, enemy.y, exploration.ENEMY_RADIUS, exploration.current_room
                )
            )
        self.fail(f"enemy stuck at ({enemy.x:.1f}, {enemy.y:.1f})")

    def test_chases_around_wall_between_enemy_and_player(self) -> None:
        events = self._chase((225.0, 132.0), (292.0, 132.0), (1.0, 0.0))
        self.assertEqual(events[-1].advantage, "enemy_advantage")

    def test_chases_around_wall_to_player_hugging_it(self) -> None:
        self._chase((430.0, 228.0), (369.0, 228.0), (-1.0, 0.0))


class TestStage07PatrolAroundObstacles(unittest.TestCase):
    """spec-007 AC-11: patrol, and the return to it after a chase, walk around walls."""

    def _patroller(self, position):
        catalog = load_stage_07_catalog()
        player = catalog.create_player_state()
        exploration = Stage07Exploration(catalog, rng=_FixedSequenceRng(floats=[0.99]))
        # Far behind every patroller, so nothing is seen or touched.
        exploration.transition_to_room("sala_2_galeria_ecos", 60.0, 90.0)
        enemy = next(
            e for e in exploration.current_enemies if (295.0, 240.0) in e.patrol_points
        )
        for other in exploration.current_enemies:
            other.alive = other is enemy
        enemy.x, enemy.y = position
        enemy.patrol_index = enemy.patrol_points.index((295.0, 240.0))
        return exploration, player, enemy

    def test_patrol_reaches_the_point_behind_an_obstacle(self) -> None:
        # (465, 240) is the authored patrol point, (428, 240) is flush with the wall.
        for start in ((465.0, 240.0), (428.0, 240.0)):
            with self.subTest(start=start):
                exploration, player, enemy = self._patroller(start)
                for _ in range(60 * 10):
                    exploration.update(1.0 / 60.0, 0.0, 0.0, player)
                    self.assertFalse(
                        exploration._collides_with_walls(
                            enemy.x, enemy.y, exploration.ENEMY_RADIUS, exploration.current_room
                        )
                    )
                    if abs(enemy.x - 295.0) <= 6.0 and abs(enemy.y - 240.0) <= 6.0:
                        break
                else:
                    self.fail(f"patrol stuck at ({enemy.x:.1f}, {enemy.y:.1f})")

    def test_detour_does_not_turn_the_vision_cone(self) -> None:
        exploration, player, enemy = self._patroller((428.0, 240.0))
        exploration.update(1.0 / 60.0, 0.0, 0.0, player)
        self.assertNotEqual(enemy.y, 240.0)
        self.assertEqual((enemy.facing_x, enemy.facing_y), (-1.0, 0.0))


if __name__ == "__main__":
    unittest.main()
