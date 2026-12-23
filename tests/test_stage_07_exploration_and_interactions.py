"""Headless unit tests for Stage 07 exploration, traps, bait, dialogue, and pacifist path."""
import unittest

from src.entities.stage_07_void_cave.stage_07_models import PlayerSurvivalState
from src.systems.stage_07_void_cave.stage_07_content_loader import load_stage_07_catalog
from src.systems.stage_07_void_cave.stage_07_dialogue import DialogueEngine
from src.systems.stage_07_void_cave.stage_07_exploration import Stage07Exploration


class TestStage07ExplorationAndInteractions(unittest.TestCase):
    """Covers Task 003-03 acceptance criteria in a headless environment."""

    def setUp(self) -> None:
        self.catalog = load_stage_07_catalog()
        self.player = PlayerSurvivalState()
        self.exploration = Stage07Exploration(self.catalog)

    def test_catalog_is_not_mutated_by_exploration_pickups_and_risk(self) -> None:
        torch_pickup = next(
            p for p in self.exploration.current_pickups if p.id == "entry_torch"
        )
        self.exploration.player_x = torch_pickup.x
        self.exploration.player_y = torch_pickup.y
        self.exploration.interact(self.player)

        risk = self.exploration.current_risk_interactables[0]
        self.exploration.resolve_risk_interactable(risk, won=True, player=self.player)

        catalog_room = self.catalog.rooms["entry_rift"]
        self.assertTrue(all(not p.collected for p in catalog_room.pickups))
        self.assertTrue(all(not r.resolved for r in catalog_room.risk_interactables))

        fresh = Stage07Exploration(self.catalog)
        self.assertTrue(all(not p.collected for p in fresh.current_pickups))
        self.assertTrue(all(not r.resolved for r in fresh.current_risk_interactables))

    def test_player_movement_wall_collision_and_legs_crippled_penalty(self) -> None:
        # Move directly left into the entry_rift west wall (x=0..24)
        self.exploration.player_x = 40.0
        self.exploration.player_y = 180.0
        for _ in range(20):
            self.exploration.update(0.1, -1.0, 0.0, self.player)
        self.assertGreaterEqual(self.exploration.player_x, 24.0 + self.exploration.PLAYER_RADIUS)

        # Compare movement distance with healthy legs vs crippled legs
        self.exploration.player_x = 80.0
        self.exploration.player_y = 180.0
        self.player.legs_crippled = False
        self.exploration.update(0.5, 1.0, 0.0, self.player)
        healthy_dx = self.exploration.player_x - 80.0

        self.exploration.player_x = 80.0
        self.exploration.player_y = 180.0
        self.player.legs_crippled = True
        self.exploration.update(0.5, 1.0, 0.0, self.player)
        crippled_dx = self.exploration.player_x - 80.0

        self.assertGreater(healthy_dx, 0.0)
        self.assertGreater(crippled_dx, 0.0)
        self.assertLess(crippled_dx, healthy_dx)

    def test_room_navigation_between_all_four_rooms(self) -> None:
        self.assertEqual(self.exploration.current_room_id, "entry_rift")

        # Move to east exit of entry_rift -> stalker_corridor
        self.exploration.player_x = 606.0
        self.exploration.player_y = 180.0
        events = self.exploration.update(0.2, 1.0, 0.0, self.player)
        self.assertEqual(self.exploration.current_room_id, "stalker_corridor")
        self.assertTrue(any(e.kind == "room_changed" for e in events))

        # Move to east exit of stalker_corridor -> shadow_chamber
        self.exploration.player_x = 606.0
        self.exploration.player_y = 180.0
        events = self.exploration.update(0.2, 1.0, 0.0, self.player)
        self.assertEqual(self.exploration.current_room_id, "shadow_chamber")
        self.assertTrue(any(e.kind == "room_changed" for e in events))

        # Move to east exit of shadow_chamber -> seal_sanctum
        self.exploration.player_x = 606.0
        self.exploration.player_y = 180.0
        events = self.exploration.update(0.2, 1.0, 0.0, self.player)
        self.assertEqual(self.exploration.current_room_id, "seal_sanctum")
        self.assertTrue(any(e.kind == "room_changed" for e in events))

        # Return west -> shadow_chamber
        self.exploration.player_x = 34.0
        self.exploration.player_y = 180.0
        events = self.exploration.update(0.2, -1.0, 0.0, self.player)
        self.assertEqual(self.exploration.current_room_id, "shadow_chamber")
        self.assertTrue(any(e.kind == "room_changed" for e in events))

    def test_pickup_collection_is_finite(self) -> None:
        pickup = next(
            p for p in self.exploration.current_pickups if p.id == "entry_ration"
        )
        self.exploration.player_x = pickup.x
        self.exploration.player_y = pickup.y

        first_events = self.exploration.interact(self.player)
        self.assertTrue(any(e.kind == "pickup_collected" for e in first_events))
        self.assertEqual(self.player.inventory.get("ration"), 2)
        self.assertTrue(pickup.collected)

        second_events = self.exploration.interact(self.player)
        self.assertFalse(any(e.kind == "pickup_collected" for e in second_events))
        self.assertEqual(self.player.inventory.get("ration"), 2)

    def test_bear_trap_severs_pursuer_legs_pre_combat_and_reduces_speed(self) -> None:
        self.player.add_item("bear_trap", 1)
        self.exploration.transition_to_room("stalker_corridor", 140.0, 180.0)

        pursuer = self.exploration.current_enemies[0]
        self.assertEqual(pursuer.enemy_id, "void_pursuer")
        original_speed = pursuer.speed
        torso_before = pursuer.get_part("torso").hp

        # Place trap directly in the corridor path between player and pursuer
        trap_event = self.exploration.place_bear_trap(self.player, x=350.0, y=180.0)
        self.assertEqual(trap_event.kind, "trap_placed")
        self.assertFalse(self.player.has_item("bear_trap"))
        self.assertEqual(len(self.exploration.current_traps), 1)
        self.assertTrue(self.exploration.current_traps[0].armed)

        # Advance simulation until pursuer patrols/pursues into the trap
        triggered = False
        for _ in range(80):
            events = self.exploration.update(0.1, 0.0, 0.0, self.player)
            if any(e.kind == "trap_triggered" for e in events):
                triggered = True
                break

        self.assertTrue(triggered)
        self.assertFalse(self.exploration.current_traps[0].armed)
        self.assertTrue(pursuer.legs_severed_pre_combat)
        self.assertTrue(pursuer.get_part("legs").destroyed)
        self.assertEqual(pursuer.get_part("legs").hp, 0)
        self.assertLess(pursuer.get_part("torso").hp, torso_before)
        self.assertLess(pursuer.speed, original_speed * 0.5)

    def test_bait_distracts_void_hound_allowing_safe_passage(self) -> None:
        self.player.add_item("ration", 1)
        self.exploration.transition_to_room("shadow_chamber", 200.0, 110.0)

        hound = next(
            e for e in self.exploration.current_enemies if e.enemy_id == "void_hound"
        )
        bait_event = self.exploration.drop_bait(
            self.player, item_id="ration", x=310.0, y=255.0
        )
        self.assertEqual(bait_event.kind, "bait_dropped")
        self.assertFalse(self.player.has_item("ration"))

        distracted_event_seen = False
        for _ in range(30):
            events = self.exploration.update(0.1, 0.0, 0.0, self.player)
            if any(e.kind == "enemy_distracted" for e in events):
                distracted_event_seen = True

        self.assertTrue(distracted_event_seen)
        self.assertIsNotNone(hound.distracted_pos)
        self.assertGreater(hound.y, 220.0)

        # Walk past the upper corridor near the hound without triggering combat
        self.exploration.player_x = 300.0
        self.exploration.player_y = 110.0
        combat_events = []
        for _ in range(15):
            events = self.exploration.update(0.1, 1.0, 0.0, self.player)
            combat_events.extend(e for e in events if e.kind == "combat_triggered")
        self.assertEqual(combat_events, [])

    def test_dialogue_engine_deception_pacifies_void_adept(self) -> None:
        self.exploration.transition_to_room("shadow_chamber", 480.0, 180.0)
        adept = next(
            e for e in self.exploration.current_enemies if e.enemy_id == "void_adept"
        )
        engine = DialogueEngine(self.catalog.dialogues)
        node = engine.start("void_adept_encounter", enemy=adept)
        self.assertEqual(node.id, "greeting")
        self.assertTrue(engine.active)

        step1 = engine.select_choice("deceive_seal", self.player)
        self.assertEqual(step1.outcome, "continue")
        self.assertFalse(step1.ended)
        self.assertEqual(engine.current_node.id, "deception_check")

        step2 = engine.select_choice("recite_pact", self.player)
        self.assertEqual(step2.outcome, "pacify")
        self.assertTrue(step2.ended)
        self.assertFalse(engine.active)
        self.assertTrue(adept.pacified)

    def test_dialogue_engine_bargain_requires_and_consumes_item(self) -> None:
        self.exploration.transition_to_room("shadow_chamber", 480.0, 180.0)
        adept = next(
            e for e in self.exploration.current_enemies if e.enemy_id == "void_adept"
        )
        engine = DialogueEngine(self.catalog.dialogues)
        engine.start("void_adept_encounter", enemy=adept)

        blocked = engine.select_choice("offer_coin", self.player)
        self.assertEqual(blocked.outcome, "blocked")
        self.assertFalse(blocked.ended)
        self.assertFalse(adept.pacified)

        self.player.add_item("lucky_coin", 1)
        accepted = engine.select_choice("offer_coin", self.player)
        self.assertEqual(accepted.outcome, "pacify")
        self.assertTrue(accepted.ended)
        self.assertTrue(adept.pacified)
        self.assertFalse(self.player.has_item("lucky_coin"))

    def test_dialogue_engine_hostile_triggers_combat_and_retreat_closes_peacefully(self) -> None:
        self.exploration.transition_to_room("shadow_chamber", 480.0, 180.0)
        adept = next(
            e for e in self.exploration.current_enemies if e.enemy_id == "void_adept"
        )
        engine = DialogueEngine(self.catalog.dialogues)

        engine.start("void_adept_encounter", enemy=adept)
        retreat = engine.select_choice("retreat", self.player)
        self.assertEqual(retreat.outcome, "retreat")
        self.assertTrue(retreat.ended)
        self.assertFalse(adept.pacified)

        engine.start("void_adept_encounter", enemy=adept)
        hostile = engine.select_choice("challenge", self.player)
        self.assertEqual(hostile.outcome, "combat")
        self.assertTrue(hostile.ended)
        self.assertFalse(adept.pacified)

    def test_risk_altar_coin_flip_request_win_and_loss(self) -> None:
        risk = self.exploration.current_risk_interactables[0]
        self.exploration.player_x = risk.x
        self.exploration.player_y = risk.y

        events = self.exploration.interact(self.player)
        self.assertTrue(any(e.kind == "risk_coin_flip_requested" for e in events))

        win_event = self.exploration.resolve_risk_interactable(
            risk, won=True, player=self.player
        )
        self.assertEqual(win_event.kind, "risk_resolved")
        self.assertTrue(risk.resolved)
        self.assertEqual(self.player.inventory.get("purifying_herb"), 1)
        self.assertEqual(self.player.inventory.get("lucky_coin"), 1)

        # Fresh run for loss penalty
        fresh_player = PlayerSurvivalState(hp=100.0, mind=100.0)
        fresh_exploration = Stage07Exploration(self.catalog)
        fresh_risk = fresh_exploration.current_risk_interactables[0]
        loss_event = fresh_exploration.resolve_risk_interactable(
            fresh_risk, won=False, player=fresh_player
        )
        self.assertEqual(loss_event.kind, "risk_resolved")
        self.assertTrue(fresh_risk.resolved)
        self.assertEqual(fresh_player.hp, 100.0 - fresh_risk.fail_hp_damage)
        self.assertTrue(fresh_player.bleeding)

    def test_full_pacifist_path_reaches_seal_altar_without_combat(self) -> None:
        dialogue = DialogueEngine(self.catalog.dialogues)
        combat_events = []

        # 1. entry_rift: collect ration and bear_trap
        for pickup_id in ("entry_ration", "entry_bear_trap"):
            pickup = next(
                p for p in self.exploration.current_pickups if p.id == pickup_id
            )
            self.exploration.player_x = pickup.x
            self.exploration.player_y = pickup.y
            self.exploration.interact(self.player)

        self.assertTrue(self.player.has_item("ration"))
        self.assertTrue(self.player.has_item("bear_trap"))

        # 2. Enter stalker_corridor, place bear trap, wait for pursuer to trigger it
        self.exploration.player_x = 606.0
        self.exploration.player_y = 180.0
        self.exploration.update(0.2, 1.0, 0.0, self.player)
        self.assertEqual(self.exploration.current_room_id, "stalker_corridor")

        self.exploration.place_bear_trap(self.player, x=350.0, y=180.0)
        for _ in range(80):
            events = self.exploration.update(0.1, 0.0, 0.0, self.player)
            combat_events.extend(e for e in events if e.kind == "combat_triggered")
            if any(e.kind == "trap_triggered" for e in events):
                break

        pursuer = self.exploration.current_enemies[0]
        self.assertTrue(pursuer.legs_severed_pre_combat)

        # Slip past crippled pursuer along upper lane of corridor (y=152) into shadow_chamber
        self.exploration.player_x = 180.0
        self.exploration.player_y = 152.0
        for _ in range(50):
            events = self.exploration.update(0.1, 1.0, 0.0, self.player)
            combat_events.extend(e for e in events if e.kind == "combat_triggered")
            if self.exploration.current_room_id == "shadow_chamber":
                break
        self.assertEqual(self.exploration.current_room_id, "shadow_chamber")

        # 3. shadow_chamber: drop ration bait to lure void_hound south
        self.exploration.player_x = 200.0
        self.exploration.player_y = 110.0
        self.exploration.drop_bait(self.player, item_id="ration", x=310.0, y=260.0)
        for _ in range(30):
            events = self.exploration.update(0.1, 0.0, 0.0, self.player)
            combat_events.extend(e for e in events if e.kind == "combat_triggered")

        # Approach void_adept and pacify via dialogue deception
        self.exploration.player_x = 470.0
        self.exploration.player_y = 180.0
        interact_events = self.exploration.interact(self.player)
        dialogue_req = next(
            (e for e in interact_events if e.kind == "dialogue_requested"), None
        )
        self.assertIsNotNone(dialogue_req)

        dialogue.start(dialogue_req.dialogue_id, enemy=dialogue_req.enemy)
        dialogue.select_choice("deceive_seal", self.player)
        result = dialogue.select_choice("recite_pact", self.player)
        self.assertEqual(result.outcome, "pacify")
        self.assertTrue(dialogue_req.enemy.pacified)

        # Walk past pacified adept to seal_sanctum
        for _ in range(30):
            events = self.exploration.update(0.1, 1.0, 0.0, self.player)
            combat_events.extend(e for e in events if e.kind == "combat_triggered")
            if self.exploration.current_room_id == "seal_sanctum":
                break
        self.assertEqual(self.exploration.current_room_id, "seal_sanctum")

        # 4. seal_sanctum: interact with seal_altar to claim 7th Cosmic Seal
        altar = self.exploration.current_room.seal_altar
        self.assertIsNotNone(altar)
        self.exploration.player_x = altar.x
        self.exploration.player_y = altar.y
        claim_events = self.exploration.interact(self.player)

        self.assertTrue(any(e.kind == "seal_claimed" for e in claim_events))
        self.assertTrue(self.exploration.seal_claimed)
        self.assertEqual(combat_events, [])


if __name__ == "__main__":
    unittest.main()
