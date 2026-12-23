"""Tests for Stage 07 (Caverna do Vazio) data-driven catalog, models, and media hooks."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import pygame

from tests.helpers import init_headless_pygame


class TestStage07ContentAndModels(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_default_catalog_loads_all_five_json_files(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()

        self.assertEqual(catalog.start_room_id, "entry_rift")
        self.assertEqual(
            set(catalog.rooms.keys()),
            {"entry_rift", "stalker_corridor", "shadow_chamber", "seal_sanctum"},
        )
        self.assertGreaterEqual(len(catalog.enemies), 3)
        self.assertGreaterEqual(len(catalog.items), 6)
        self.assertIn("void_adept_encounter", catalog.dialogues)
        self.assertTrue(catalog.media.sprites)
        self.assertTrue(catalog.media.tiles)
        self.assertTrue(catalog.media.portraits)
        self.assertTrue(catalog.media.sfx)
        self.assertTrue(catalog.media.music)

    def test_items_catalog_defines_finite_survival_and_tactical_items(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()

        expected_items = {
            "ration",
            "torch",
            "bandage",
            "purifying_herb",
            "lucky_coin",
            "bear_trap",
        }
        self.assertTrue(expected_items.issubset(catalog.items.keys()))

        ration = catalog.items["ration"]
        self.assertEqual(ration.hunger_restore, 40)
        self.assertTrue(ration.is_bait)

        torch = catalog.items["torch"]
        self.assertEqual(torch.torch_duration, 45)

        bandage = catalog.items["bandage"]
        self.assertTrue(bandage.cures_bleeding)
        self.assertEqual(bandage.hp_restore, 10)

        herb = catalog.items["purifying_herb"]
        self.assertTrue(herb.cures_infection)

        coin = catalog.items["lucky_coin"]
        self.assertTrue(coin.is_lucky_coin)

        trap = catalog.items["bear_trap"]
        self.assertTrue(trap.is_trap)

    def test_enemies_have_zero_xp_and_targetable_body_parts(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()

        for enemy_id in ("void_pursuer", "void_hound", "void_adept"):
            self.assertIn(enemy_id, catalog.enemies)

        for enemy in catalog.enemies.values():
            with self.subTest(enemy_id=enemy.id):
                self.assertEqual(enemy.xp_reward, 0)
                self.assertGreaterEqual(len(enemy.parts), 3)
                part_ids = {part.id for part in enemy.parts}
                self.assertIn("torso", part_ids)
                self.assertIn("head", part_ids)
                self.assertTrue(
                    any(attack.is_coin_flip and attack.telegraph_text for attack in enemy.attacks),
                    f"Enemy '{enemy.id}' should define a telegraphed coin-flip attack.",
                )

        self.assertTrue(catalog.enemies["void_pursuer"].trap_vulnerable)
        self.assertTrue(catalog.enemies["void_hound"].bait_vulnerable)
        self.assertEqual(
            catalog.enemies["void_adept"].dialogue_id,
            "void_adept_encounter",
        )

    def test_rooms_form_connected_void_cave_path_to_seal_sanctum(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()

        # Verify BFS reachability from entry_rift to seal_sanctum
        visited: set[str] = set()
        queue = [catalog.start_room_id]
        while queue:
            room_id = queue.pop(0)
            if room_id in visited:
                continue
            visited.add(room_id)
            for room_exit in catalog.rooms[room_id].exits:
                self.assertIn(room_exit.target_room_id, catalog.rooms)
                queue.append(room_exit.target_room_id)

        self.assertIn("seal_sanctum", visited)
        self.assertEqual(visited, set(catalog.rooms.keys()))

        entry = catalog.rooms["entry_rift"]
        self.assertIsNotNone(entry.player_spawn)
        self.assertTrue(any(r.id == "risk_chest" for r in entry.risk_interactables))
        pickup_item_ids = {p.item_id for p in entry.pickups}
        self.assertTrue(
            {"torch", "ration", "bandage", "lucky_coin", "bear_trap"}.issubset(
                pickup_item_ids
            )
        )

        corridor = catalog.rooms["stalker_corridor"]
        self.assertTrue(
            any(s.enemy_id == "void_pursuer" for s in corridor.enemy_spawns)
        )

        chamber = catalog.rooms["shadow_chamber"]
        chamber_enemy_ids = {s.enemy_id for s in chamber.enemy_spawns}
        self.assertIn("void_hound", chamber_enemy_ids)
        self.assertIn("void_adept", chamber_enemy_ids)

        sanctum = catalog.rooms["seal_sanctum"]
        self.assertIsNotNone(sanctum.seal_altar)
        self.assertEqual(sanctum.seal_altar.id, "seal_altar")

    def test_void_adept_dialogue_has_branching_peaceful_hostile_and_retreat_choices(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()
        tree = catalog.dialogues["void_adept_encounter"]
        start_node = tree.nodes[tree.start_node_id]

        self.assertGreaterEqual(len(start_node.choices), 3)
        all_outcomes = {
            choice.outcome
            for node in tree.nodes.values()
            for choice in node.choices
        }
        self.assertIn("pacify", all_outcomes)
        self.assertIn("combat", all_outcomes)
        self.assertIn("retreat", all_outcomes)

    def test_custom_json_directory_overrides_data_without_code_changes(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            DEFAULT_STAGE_07_DATA_DIR,
            load_stage_07_catalog,
        )

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp) / "stage_07_custom"
            shutil.copytree(DEFAULT_STAGE_07_DATA_DIR, tmp_dir)

            # Edit items.json and rooms.json
            items_path = tmp_dir / "items.json"
            items_data = json.loads(items_path.read_text(encoding="utf-8"))
            items_data["items"]["ration"]["name"] = "Ração Rúnica Custom"
            items_data["items"]["ration"]["hunger_restore"] = 55
            items_path.write_text(json.dumps(items_data, ensure_ascii=False), encoding="utf-8")

            rooms_path = tmp_dir / "rooms.json"
            rooms_data = json.loads(rooms_path.read_text(encoding="utf-8"))
            rooms_data["rooms"]["entry_rift"]["name"] = "Fenda Modificada"
            rooms_path.write_text(json.dumps(rooms_data, ensure_ascii=False), encoding="utf-8")

            custom_catalog = load_stage_07_catalog(tmp_dir)
            self.assertEqual(custom_catalog.items["ration"].name, "Ração Rúnica Custom")
            self.assertEqual(custom_catalog.items["ration"].hunger_restore, 55)
            self.assertEqual(custom_catalog.rooms["entry_rift"].name, "Fenda Modificada")

            # Non-zero xp_reward in custom enemies.json must be rejected (Zero XP pillar)
            enemies_path = tmp_dir / "enemies.json"
            enemies_data = json.loads(enemies_path.read_text(encoding="utf-8"))
            enemies_data["enemies"]["void_pursuer"]["xp_reward"] = 10
            enemies_path.write_text(json.dumps(enemies_data, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_stage_07_catalog(tmp_dir)

    def test_body_part_and_enemy_state_disable_attacks_when_destroyed(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()
        spawn = catalog.rooms["stalker_corridor"].enemy_spawns[0]
        enemy = catalog.create_enemy_state(spawn, "stalker_corridor")

        self.assertEqual(enemy.enemy_id, "void_pursuer")
        self.assertTrue(enemy.alive)

        initial_attack_ids = {atk.id for atk in enemy.active_attacks()}
        weapon_part = enemy.get_part("weapon_arm")
        self.assertIsNotNone(weapon_part)
        self.assertFalse(weapon_part.destroyed)

        dealt = weapon_part.take_damage(999)
        self.assertGreater(dealt, 0)
        self.assertTrue(weapon_part.destroyed)
        self.assertEqual(weapon_part.hp, 0)

        remaining_attack_ids = {atk.id for atk in enemy.active_attacks()}
        for disabled_id in weapon_part.disables_attack_ids:
            self.assertIn(disabled_id, initial_attack_ids)
            self.assertNotIn(disabled_id, remaining_attack_ids)

    def test_player_survival_state_and_map_entity_models(self):
        from src.entities.stage_07_void_cave.stage_07_models import (
            DroppedBait,
            PlacedTrap,
            PlayerSurvivalState,
        )

        player = PlayerSurvivalState()
        self.assertEqual(player.hp, 100.0)
        self.assertEqual(player.max_hp, 100.0)
        self.assertEqual(player.hunger, 100.0)
        self.assertEqual(player.mind, 100.0)
        self.assertEqual(player.xp, 0)
        self.assertFalse(player.torch_lit)

        player.add_item("ration", 2)
        self.assertTrue(player.has_item("ration", 2))
        self.assertTrue(player.consume_item("ration", 1))
        self.assertEqual(player.inventory["ration"], 1)
        self.assertFalse(player.consume_item("ration", 5))

        player.torch_timer = 30.0
        self.assertTrue(player.torch_lit)

        trap = PlacedTrap(room_id="stalker_corridor", x=220.0, y=180.0)
        self.assertTrue(trap.armed)
        bait = DroppedBait(room_id="shadow_chamber", x=300.0, y=200.0)
        self.assertTrue(bait.active)

    def test_media_loader_falls_back_safely_when_files_missing_and_loads_when_present(self):
        from src.entities.stage_07_void_cave.stage_07_models import MediaManifest
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )
        from src.systems.stage_07_void_cave.stage_07_media import Stage07MediaStore

        catalog = load_stage_07_catalog()
        store = Stage07MediaStore(catalog.media)

        # No assets exist under assets/stage_07/... -> must return None / False without error
        for key in catalog.media.sprites:
            self.assertIsNone(store.get_sprite(key))
        for key in catalog.media.tiles:
            self.assertIsNone(store.get_tile(key))
        for key in catalog.media.portraits:
            self.assertIsNone(store.get_portrait(key))
        for key in catalog.media.sfx:
            self.assertIsNone(store.get_sfx(key))
            self.assertFalse(store.play_sfx(key))
        for key in catalog.media.music:
            self.assertIsNone(store.get_music_path(key))

        # Unknown keys also return None safely
        self.assertIsNone(store.get_sprite("nonexistent_key"))
        self.assertFalse(store.play_sfx("nonexistent_sfx"))

        # When a real image file exists at the configured relative path, loader returns a Surface
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sprite_rel = "assets/stage_07/sprites/player.png"
            sprite_path = root / sprite_rel
            sprite_path.parent.mkdir(parents=True, exist_ok=True)
            surf = pygame.Surface((16, 16))
            surf.fill((120, 60, 200))
            pygame.image.save(surf, str(sprite_path))

            custom_manifest = MediaManifest(sprites={"player": sprite_rel})
            custom_store = Stage07MediaStore(custom_manifest, project_root=root)
            loaded = custom_store.get_sprite("player")
            self.assertIsInstance(loaded, pygame.Surface)
            self.assertEqual(loaded.get_size(), (16, 16))


if __name__ == "__main__":
    unittest.main()
