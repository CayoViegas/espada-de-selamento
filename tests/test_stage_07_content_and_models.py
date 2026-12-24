"""Tests for Stage 07 (Caverna do Vazio) EarthBound Solo data, models, loader, and media."""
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

    def test_default_catalog_loads_five_connected_rooms_and_all_json_files(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()

        self.assertEqual(catalog.start_room_id, "sala_1_entrada")
        self.assertEqual(len(catalog.rooms), 5)
        self.assertEqual(
            set(catalog.rooms.keys()),
            {
                "sala_1_entrada",
                "sala_2_galeria_ecos",
                "sala_3_abismo_invertido",
                "sala_4_antecamara_selo",
                "sala_5_camara_chefe",
            },
        )
        self.assertEqual(catalog.backpack_capacity, 6)
        self.assertEqual(catalog.narrative.prece.command_label, "Prece")
        self.assertGreaterEqual(catalog.rolling_hp_rate, 4.0)
        self.assertLessEqual(catalog.rolling_hp_rate, 6.0)
        self.assertTrue(catalog.media.sprites)
        self.assertTrue(catalog.media.battle_sprites)
        self.assertTrue(catalog.media.tiles)
        self.assertTrue(catalog.media.sfx)
        self.assertTrue(catalog.media.music)

        # BFS reachability from start room to all 5 rooms including boss chamber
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

        self.assertEqual(visited, set(catalog.rooms.keys()))

    def test_five_rooms_progression_matches_tiers_relics_hazard_inscription_and_boss(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()

        room1 = catalog.rooms["sala_1_entrada"]
        self.assertIsNotNone(room1.player_spawn)
        self.assertGreaterEqual(len(room1.pickups), 1)

        room2 = catalog.rooms["sala_2_galeria_ecos"]
        room2_tiers = {catalog.enemies[s.enemy_id].tier for s in room2.enemy_spawns}
        self.assertIn("easy", room2_tiers)

        room3 = catalog.rooms["sala_3_abismo_invertido"]
        room3_tiers = {catalog.enemies[s.enemy_id].tier for s in room3.enemy_spawns}
        self.assertIn("medium", room3_tiers)
        self.assertTrue(room3.hazards, "Sala 3 should include an eccentric status hazard.")
        room3_pickup_cats = {catalog.items[p.item_id].category for p in room3.pickups}
        self.assertIn("courage_relic", room3_pickup_cats)

        room4 = catalog.rooms["sala_4_antecamara_selo"]
        room4_tiers = {catalog.enemies[s.enemy_id].tier for s in room4.enemy_spawns}
        self.assertIn("hard", room4_tiers)
        self.assertTrue(
            room4.inscriptions,
            "Sala 4 must contain an interactive cave inscription linking Prece to the boss.",
        )
        boss_hint_ids = [ins.dialogue_id for ins in room4.inscriptions]
        self.assertIn("inscricao_prece_chefe", boss_hint_ids)
        hint_text = " ".join(
            catalog.narrative.inscriptions["inscricao_prece_chefe"].lines
        ).lower()
        self.assertIn("prece", hint_text)
        self.assertIn("soberano", hint_text)

        room5 = catalog.rooms["sala_5_camara_chefe"]
        self.assertTrue(
            any(catalog.enemies[s.enemy_id].is_boss for s in room5.enemy_spawns),
            "Sala 5 must spawn the final boss.",
        )
        self.assertIsNotNone(room5.seal_altar)

    def test_enemies_define_three_tiers_plus_boss_auto_win_drops_and_no_xp(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()
        tiers_present = {enemy.tier for enemy in catalog.enemies.values()}
        self.assertEqual(tiers_present, {"easy", "medium", "hard", "boss"})

        bosses = [e for e in catalog.enemies.values() if e.is_boss]
        self.assertEqual(len(bosses), 1)
        boss = bosses[0]
        self.assertEqual(boss.tier, "boss")
        self.assertEqual(boss.auto_win_chance, 0.0)
        self.assertGreaterEqual(boss.prece_stages_required, 3)
        self.assertGreaterEqual(len(boss.prece_messages), boss.prece_stages_required)
        self.assertTrue(boss.normal_attack_barrier_message)

        for enemy in catalog.enemies.values():
            with self.subTest(enemy_id=enemy.id):
                self.assertFalse(hasattr(enemy, "xp_reward"))
                self.assertGreater(enemy.max_hp, 0)
                self.assertTrue(enemy.attacks)
                if enemy.tier == "easy":
                    self.assertGreater(enemy.auto_win_chance, 0.5)
                    self.assertLess(enemy.auto_win_chance, 1.0)
                else:
                    self.assertEqual(enemy.auto_win_chance, 0.0)

                if not enemy.is_boss:
                    self.assertGreater(enemy.drop_chance, 0.0)
                    self.assertLessEqual(enemy.drop_chance, 0.35)
                    self.assertTrue(enemy.drop_pool)
                    for item_id in enemy.drop_pool:
                        self.assertIn(item_id, catalog.items)

                for atk in enemy.attacks:
                    self.assertNotIn(
                        atk.inflicts_status,
                        {"stun", "paralysis", "paralisia", "freeze"},
                    )

                # AC-11a: Solo-balanced HP & damage envelopes per tier
                max_atk = max(atk.damage for atk in enemy.attacks)
                if enemy.tier == "easy":
                    self.assertLessEqual(enemy.max_hp, 30)
                    self.assertLessEqual(max_atk, 12)
                elif enemy.tier == "medium":
                    self.assertLessEqual(enemy.max_hp, 55)
                    self.assertLessEqual(max_atk, 18)
                elif enemy.tier == "hard":
                    self.assertLessEqual(enemy.max_hp, 80)
                    self.assertLessEqual(max_atk, 24)
                elif enemy.tier == "boss":
                    self.assertLessEqual(enemy.max_hp, 115)
                    self.assertLessEqual(max_atk, 26)

    def test_items_cover_all_four_categories_with_portuguese_descriptions(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()
        categories = {item.category for item in catalog.items.values()}
        self.assertEqual(
            categories,
            {"heal", "status_cure", "burst_damage", "courage_relic"},
        )

        for item in catalog.items.values():
            with self.subTest(item_id=item.id):
                self.assertTrue(item.name.strip())
                self.assertTrue(item.description.strip())
                if item.category == "heal":
                    self.assertGreater(item.hp_restore, 0)
                elif item.category == "status_cure":
                    self.assertTrue(item.cures_status)
                elif item.category == "burst_damage":
                    self.assertGreater(item.burst_damage, 0)
                elif item.category == "courage_relic":
                    self.assertGreater(item.courage_bonus, 0)
                    self.assertTrue(item.is_passive)

    def test_player_state_backpack_limit_rolling_hp_and_effective_courage(self):
        from src.entities.stage_07_void_cave.stage_07_models import (
            ECCENTRIC_STATUS_ID,
            PlayerState,
        )
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )

        catalog = load_stage_07_catalog()
        player = catalog.create_player_state()

        self.assertIsInstance(player, PlayerState)
        self.assertEqual(player.backpack_capacity, 6)
        self.assertEqual(player.target_hp, player.max_hp)
        self.assertIsInstance(player.displayed_hp, float)
        self.assertEqual(player.displayed_hp, float(player.max_hp))
        self.assertEqual(player.narrative_command_label, "Prece")
        self.assertIsNone(player.status)

        base_courage = player.base_courage
        self.assertEqual(player.effective_courage(catalog.items), base_courage)

        # Adding passive Courage relic boosts effective_courage while occupying a slot
        player.backpack.clear()
        self.assertTrue(player.add_item("amuleto_coragem"))
        expected_bonus = catalog.items["amuleto_coragem"].courage_bonus
        self.assertEqual(
            player.effective_courage(catalog.items),
            base_courage + expected_bonus,
        )

        # Fill remaining 5 slots
        for _ in range(5):
            self.assertTrue(player.add_item("pocao_brasa"))
        self.assertTrue(player.is_backpack_full())
        self.assertEqual(player.backpack_free_slots(), 0)
        self.assertFalse(player.add_item("cristal_faisca"))

        # Swap item in slot 1 when full
        discarded = player.replace_item_at(1, "cristal_faisca")
        self.assertEqual(discarded, "pocao_brasa")
        self.assertEqual(player.backpack[1], "cristal_faisca")

        # Safe eccentric status can be assigned and cleared
        player.status = ECCENTRIC_STATUS_ID
        self.assertEqual(player.status, "vertigem_vazio")

        # Defeated only when displayed_hp reaches 0.0
        player.target_hp = 0
        player.displayed_hp = 12.5
        self.assertFalse(player.is_defeated())
        player.displayed_hp = 0.0
        self.assertTrue(player.is_defeated())

    def test_content_loader_validation_and_custom_json_override(self):
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            DEFAULT_STAGE_07_DATA_DIR,
            load_stage_07_catalog,
        )

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp) / "stage_07_custom"
            shutil.copytree(DEFAULT_STAGE_07_DATA_DIR, tmp_dir)

            # Rename Prece command label in dialogues.json without code changes
            dialogues_path = tmp_dir / "dialogues.json"
            dialogues_data = json.loads(dialogues_path.read_text(encoding="utf-8"))
            dialogues_data["prece"]["command_label"] = "Ressoar"
            dialogues_path.write_text(
                json.dumps(dialogues_data, ensure_ascii=False), encoding="utf-8"
            )

            custom_catalog = load_stage_07_catalog(tmp_dir)
            self.assertEqual(custom_catalog.narrative.prece.command_label, "Ressoar")
            self.assertEqual(
                custom_catalog.create_player_state().narrative_command_label,
                "Ressoar",
            )

            # Reject auto_win_chance >= 1.0 on easy enemy
            enemies_path = tmp_dir / "enemies.json"
            enemies_data = json.loads(enemies_path.read_text(encoding="utf-8"))
            enemies_data["enemies"]["eco_errante"]["auto_win_chance"] = 1.0
            enemies_path.write_text(
                json.dumps(enemies_data, ensure_ascii=False), encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                load_stage_07_catalog(tmp_dir)

            # Reject auto_win_chance > 0 on medium enemy
            enemies_data["enemies"]["eco_errante"]["auto_win_chance"] = 0.8
            enemies_data["enemies"]["espectro_espelho"]["auto_win_chance"] = 0.2
            enemies_path.write_text(
                json.dumps(enemies_data, ensure_ascii=False), encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                load_stage_07_catalog(tmp_dir)

            # Reject xp_reward field (no XP/level-up in Stage 07)
            enemies_data["enemies"]["espectro_espelho"]["auto_win_chance"] = 0.0
            enemies_data["enemies"]["eco_errante"]["xp_reward"] = 15
            enemies_path.write_text(
                json.dumps(enemies_data, ensure_ascii=False), encoding="utf-8"
            )
            with self.assertRaises(ValueError):
                load_stage_07_catalog(tmp_dir)

    def test_media_store_safe_fallbacks_and_procedural_battle_art(self):
        from src.entities.stage_07_void_cave.stage_07_models import MediaManifest
        from src.systems.stage_07_void_cave.stage_07_content_loader import (
            load_stage_07_catalog,
        )
        from src.systems.stage_07_void_cave.stage_07_media import Stage07MediaStore

        catalog = load_stage_07_catalog()
        store = Stage07MediaStore(catalog.media)

        # Raw disk assets do not exist under assets/ -> safe None / False
        for key in catalog.media.sprites:
            self.assertIsNone(store.get_sprite(key))
        for key in catalog.media.battle_sprites:
            self.assertIsNone(store.get_battle_sprite(key))
        for key in catalog.media.sfx:
            self.assertIsNone(store.get_sfx(key))
            self.assertFalse(store.play_sfx(key))
        for key in catalog.media.music:
            self.assertIsNone(store.get_music_path(key))

        # Procedural battle art fallbacks for large enemy art & protagonist back sprite
        for enemy_id in catalog.enemies:
            art = store.get_or_create_enemy_battle_art(enemy_id, size=(180, 140))
            self.assertIsInstance(art, pygame.Surface)
            self.assertEqual(art.get_size(), (180, 140))

        back_sprite = store.get_or_create_protagonist_back_sprite(size=(84, 76))
        self.assertIsInstance(back_sprite, pygame.Surface)
        self.assertEqual(back_sprite.get_size(), (84, 76))

        map_icon = store.get_or_create_map_sprite("player", size=(24, 24))
        self.assertIsInstance(map_icon, pygame.Surface)
        self.assertEqual(map_icon.get_size(), (24, 24))

        # When a real file exists in a custom project root, disk image is returned
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rel_path = "assets/stage_07/battle/protagonist_back.png"
            full_path = root / rel_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            surf = pygame.Surface((84, 76))
            surf.fill((80, 160, 220))
            pygame.image.save(surf, str(full_path))

            manifest = MediaManifest(battle_sprites={"protagonist_back": rel_path})
            custom_store = Stage07MediaStore(manifest, project_root=root)
            loaded = custom_store.get_or_create_protagonist_back_sprite(size=(84, 76))
            self.assertIsInstance(loaded, pygame.Surface)
            self.assertEqual(loaded.get_size(), (84, 76))
            self.assertEqual(loaded.get_at((10, 10))[:3], (80, 160, 220))


if __name__ == "__main__":
    unittest.main()
