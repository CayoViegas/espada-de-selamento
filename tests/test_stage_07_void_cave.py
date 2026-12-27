"""End-to-end headless scene, battle UI layout, and integration tests for Stage 07."""
import random
import unittest
from unittest.mock import patch

import pygame

from src.shared.render import Canvas, gfx
from src.core.constants import INTERNAL_HEIGHT, INTERNAL_WIDTH
from src.core.input_manager import InputManager
from src.entities.lobby.lobby_pedestal import create_default_pedestals
from src.entities.stage_07_void_cave.stage_07_models import ECCENTRIC_STATUS_ID
from src.scenes.stage_07_void_cave.stage_07_hud import (
    BATTLE_HUD_TOP_Y,
    draw_odometer,
    get_battle_layout,
)
from src.scenes.stage_07_void_cave.stage_07_scene import Stage07VoidCave
from src.shared.ui.text_renderer import TextRenderer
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
    def __init__(self) -> None:
        self.switches: list[tuple[str, bool]] = []

    def switch_to(self, stage_id: str, immediate: bool = False) -> None:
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


def _tap_key(
    stage: Stage07VoidCave,
    inp: InputManager,
    key: int,
    dt: float = 1.0 / 60.0,
) -> None:
    stage.handle_event(key_down(key))
    press_keys(inp, key)
    stage.update(dt)
    clear_frame_keys(inp)
    release_keys(inp, key)


class TestStage07LobbyIntegrationAndShortcuts(unittest.TestCase):
    def setUp(self) -> None:
        init_headless_pygame()

    def test_lobby_pedestal_updated_to_earthbound_solo_rpg_and_ready(self) -> None:
        pedestals = create_default_pedestals()
        stage_07 = next(p for p in pedestals if p.stage_id == "stage_07")
        self.assertTrue(stage_07.is_ready)
        self.assertIn("EarthBound", stage_07.genre)
        self.assertNotIn("Fear & Hunger", stage_07.genre)

    def test_enter_update_draw_offscreen_and_universal_shortcuts(self) -> None:
        stage, scene_manager, _, inp = _make_stage()
        surface = make_surface()

        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertEqual(stage.exploration.current_room_id, "sala_1_entrada")
        step_stage(stage, dt=1.0 / 60.0, ticks=8)
        stage.draw(surface)

        # Mutate state, then R must reset cleanly
        stage.player.target_hp = 35
        stage.player.displayed_hp = 35.0
        stage.player.status = ECCENTRIC_STATUS_ID
        stage.exploration.transition_to_room("sala_3_abismo_invertido", 120.0, 180.0)
        _tap_key(stage, inp, pygame.K_r)

        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertEqual(stage.exploration.current_room_id, "sala_1_entrada")
        self.assertEqual(stage.player.target_hp, stage.player.max_hp)
        self.assertEqual(stage.player.displayed_hp, float(stage.player.max_hp))
        self.assertIsNone(stage.player.status)

        # ESC returns to lobby
        _tap_key(stage, inp, pygame.K_ESCAPE)
        self.assertEqual(scene_manager.switches, [("lobby", False)])


class TestStage07BattleLayoutAndHud(unittest.TestCase):
    def setUp(self) -> None:
        init_headless_pygame()

    def test_battle_layout_geometry_keeps_upper_viewport_free_for_art(self) -> None:
        layout = get_battle_layout(INTERNAL_WIDTH, INTERNAL_HEIGHT)
        hud_top = layout["hud_bar"].top

        self.assertEqual(hud_top, BATTLE_HUD_TOP_Y)
        viewport_ratio = hud_top / INTERNAL_HEIGHT
        self.assertGreaterEqual(viewport_ratio, 0.68)
        self.assertLessEqual(viewport_ratio, 0.72)

        # Enemy art centered in upper-middle viewport; compact odometer near enemy head
        enemy_rect = layout["enemy_art"]
        enemy_odo_rect = layout["enemy_odometer_rect"]
        player_rect = layout["player_back"]
        viewport = layout["viewport"]

        self.assertTrue(viewport.contains(enemy_rect))
        self.assertTrue(viewport.contains(enemy_odo_rect))
        self.assertTrue(viewport.contains(player_rect))
        self.assertLessEqual(enemy_odo_rect.width, 96)
        self.assertLessEqual(enemy_odo_rect.height, 26)
        self.assertLessEqual(enemy_odo_rect.bottom, enemy_rect.top + 12)
        self.assertLessEqual(abs(enemy_odo_rect.centerx - enemy_rect.centerx), 20)
        self.assertLess(enemy_rect.centery, player_rect.centery)
        self.assertLessEqual(player_rect.bottom, BATTLE_HUD_TOP_Y)

        # Left command panel and right status panel sit side-by-side inside bottom HUD bar
        cmd_rect = layout["command_panel"]
        status_rect = layout["status_panel"]
        self.assertTrue(layout["hud_bar"].contains(cmd_rect))
        self.assertTrue(layout["hud_bar"].contains(status_rect))
        self.assertLess(cmd_rect.right, status_rect.left)

    def test_combat_draw_keeps_upper_viewport_free_except_enemy_head_odometer_and_vfx(self) -> None:
        stage, _, _, _ = _make_stage(seed=10)
        surface = make_surface()
        layout = get_battle_layout(INTERNAL_WIDTH, INTERNAL_HEIGHT)
        enemy_odo_rect = layout["enemy_odometer_rect"]

        stage.exploration.transition_to_room("sala_3_abismo_invertido", 120.0, 180.0)
        enemy = stage.exploration.current_enemies[0]
        stage.player.status = ECCENTRIC_STATUS_ID
        stage.player.target_hp = 50
        stage.player.displayed_hp = 88.0
        stage.start_combat(enemy, advantage="player_advantage")
        assert stage.combat is not None
        stage.combat.skip_feedback_phase()

        text_calls: list[tuple[str, int, int]] = []
        panel_tops: list[int] = []

        orig_draw_text = TextRenderer.draw_text
        orig_draw_panel = TextRenderer.draw_panel

        def spy_draw_text(surf, text, x, y, *args, **kwargs):
            text_calls.append((str(text), int(x), int(y)))
            return orig_draw_text(surf, text, x, y, *args, **kwargs)

        def spy_draw_panel(surf, rect, *args, **kwargs):
            panel_tops.append(int(rect.top))
            return orig_draw_panel(surf, rect, *args, **kwargs)

        with (
            patch.object(TextRenderer, "draw_text", side_effect=spy_draw_text),
            patch.object(TextRenderer, "draw_panel", side_effect=spy_draw_panel),
        ):
            stage.draw(surface)

        self.assertGreater(len(text_calls), 0)
        self.assertGreater(len(panel_tops), 0)
        allowed_odo_box = enemy_odo_rect.inflate(16, 16)
        active_vfx_texts = {ev.text for ev in stage.combat.visual_events}
        for txt, x, y in text_calls:
            if y < BATTLE_HUD_TOP_Y:
                in_enemy_odo = allowed_odo_box.collidepoint(x, y)
                is_ephemeral_vfx = txt in active_vfx_texts
                self.assertTrue(
                    in_enemy_odo or is_ephemeral_vfx,
                    f"Unexpected upper-viewport text '{txt}' at ({x}, {y})",
                )
        for top in panel_tops:
            self.assertGreaterEqual(
                top,
                BATTLE_HUD_TOP_Y,
                f"Battle panel rendered at top={top} above BATTLE_HUD_TOP_Y={BATTLE_HUD_TOP_Y}",
            )

        rendered_bottom = " | ".join(txt for txt, _, y in text_calls if y >= BATTLE_HUD_TOP_Y)
        for cmd_label in ("Atacar", "Prece", "Mochila", "Defender", "Fugir"):
            self.assertIn(cmd_label, rendered_bottom)
        self.assertIn("Coragem", rendered_bottom)
        self.assertIn("VERTIGEM", rendered_bottom.upper())
        self.assertIn("SUA VEZ", rendered_bottom.upper())
        self.assertTrue(
            "PERIGO" in rendered_bottom.upper() or "ROLANDO" in rendered_bottom.upper(),
            f"Expected rolling HP danger alert in bottom HUD, got: {rendered_bottom}",
        )

    def test_draw_odometer_and_mortal_danger_alert_and_stepped_combat_phases(self) -> None:
        stage, _, _, inp = _make_stage(seed=7)
        surface = make_surface()

        # Reusable mechanical odometer renders integer and fractional rolling values cleanly
        for val in (120.0, 99.6, 19.3, 0.0):
            draw_odometer(surface, pygame.Rect(10, 10, 88, 20), val)

        stage.exploration.transition_to_room("sala_3_abismo_invertido", 120.0, 180.0)
        enemy = stage.exploration.current_enemies[0]
        stage.start_combat(enemy, advantage="neutral")
        assert stage.combat is not None

        # Intro phase locks menu and pauses player HP drain
        self.assertEqual(stage.combat.phase, "intro")
        self.assertFalse(stage.combat.can_player_act)
        stage.player.target_hp = 0
        stage.player.displayed_hp = 40.0
        stage.update(0.2)
        self.assertEqual(stage.player.displayed_hp, 40.0)

        # Confirm key fast-forwards intro into player_turn without executing a menu action
        _tap_key(stage, inp, pygame.K_e, dt=0.0)
        self.assertEqual(stage.combat.phase, "player_turn")
        self.assertTrue(stage.combat.can_player_act)

        # During player_turn, HP rolls down and mortal danger alert is shown in bottom HUD
        stage.update(0.5)
        self.assertLess(stage.player.displayed_hp, 40.0)
        self.assertGreater(stage.player.displayed_hp, 35.0)

        rendered: list[str] = []
        orig_draw_text = TextRenderer.draw_text

        def spy_draw_text(surf, text, x, y, *args, **kwargs):
            rendered.append(str(text))
            return orig_draw_text(surf, text, x, y, *args, **kwargs)

        with patch.object(TextRenderer, "draw_text", side_effect=spy_draw_text):
            stage.draw(surface)
        joined = " | ".join(rendered).upper()
        self.assertIn("PERIGO! CURE-SE!", joined)
        self.assertIn("SUA VEZ", joined)

        # Attack enters player_feedback (locked, pauses HP drain) and emits floating VFX
        stage.player.target_hp = 30
        stage.player.displayed_hp = 35.0
        _tap_key(stage, inp, pygame.K_e, dt=0.0)
        self.assertEqual(stage.combat.phase, "player_feedback")
        self.assertGreater(len(stage.combat.visual_events), 0)
        stage.update(0.2)
        self.assertEqual(stage.player.displayed_hp, 35.0)
        stage.draw(surface)

        # Confirm key advances player_feedback -> enemy_feedback (still paused)
        _tap_key(stage, inp, pygame.K_e, dt=0.0)
        self.assertEqual(stage.combat.phase, "enemy_feedback")
        hp_before_enemy_wait = stage.player.displayed_hp
        stage.update(0.2)
        self.assertEqual(stage.player.displayed_hp, hp_before_enemy_wait)
        stage.draw(surface)

        # Confirm key advances enemy_feedback -> player_turn
        _tap_key(stage, inp, pygame.K_e, dt=0.0)
        self.assertEqual(stage.combat.phase, "player_turn")

    def test_overworld_persona_strike_triggers_advantage_neutral_and_enemy_touch_ambush(self) -> None:
        stage, _, _, inp = _make_stage(seed=33)
        surface = make_surface()

        # Verify overworld hint shows [Espaço/J] Golpe
        hud_texts: list[str] = []
        orig_draw_text = TextRenderer.draw_text

        def spy_draw_text(surf, text, x, y, *args, **kwargs):
            hud_texts.append(str(text))
            return orig_draw_text(surf, text, x, y, *args, **kwargs)

        with patch.object(TextRenderer, "draw_text", side_effect=spy_draw_text):
            stage.draw(surface)
        self.assertTrue(any("Golpe" in t for t in hud_texts))

        # 1. Strike from behind enemy -> player_advantage
        stage.exploration.transition_to_room("sala_3_abismo_invertido", 120.0, 180.0)
        enemy = stage.exploration.current_enemies[0]
        enemy.facing_x, enemy.facing_y = 1.0, 0.0
        stage.exploration.player_x = enemy.x - 24.0
        stage.exploration.player_y = enemy.y
        stage.exploration.player_facing = (1.0, 0.0)

        stage.handle_event(key_down(pygame.K_SPACE))
        self.assertEqual(stage.mode, stage.MODE_COMBAT)
        assert stage.combat is not None
        self.assertEqual(stage.combat.advantage, "player_advantage")

        # 2. Strike from front of enemy -> neutral
        stage.reset_stage()
        stage.exploration.transition_to_room("sala_3_abismo_invertido", 120.0, 180.0)
        enemy = stage.exploration.current_enemies[0]
        enemy.facing_x, enemy.facing_y = 1.0, 0.0
        stage.exploration.player_x = enemy.x + 24.0
        stage.exploration.player_y = enemy.y
        stage.exploration.player_facing = (-1.0, 0.0)

        stage.handle_event(key_down(pygame.K_j))
        self.assertEqual(stage.mode, stage.MODE_COMBAT)
        assert stage.combat is not None
        self.assertEqual(stage.combat.advantage, "neutral")

        # 3. Strike in open space activates sword arc and draws cleanly
        stage.reset_stage()
        stage.handle_event(key_down(pygame.K_SPACE))
        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertTrue(stage.exploration.is_striking)
        stage.draw(surface)

        # 4. Enemy touching player first -> enemy_advantage
        stage.reset_stage()
        stage.exploration.transition_to_room("sala_3_abismo_invertido", 120.0, 180.0)
        enemy = stage.exploration.current_enemies[0]
        stage.exploration.player_x = enemy.x
        stage.exploration.player_y = enemy.y
        stage.update(0.05)
        self.assertEqual(stage.mode, stage.MODE_COMBAT)
        assert stage.combat is not None
        self.assertEqual(stage.combat.advantage, "enemy_advantage")

    def test_combat_backpack_submenu_displays_selected_item_description_inside_bottom_bar(self) -> None:
        stage, _, _, inp = _make_stage(seed=12)
        surface = make_surface()

        stage.exploration.transition_to_room("sala_2_galeria_ecos", 120.0, 180.0)
        enemy = stage.exploration.current_enemies[0]
        stage.start_combat(enemy)
        assert stage.combat is not None
        stage.combat.skip_feedback_phase()

        # Navigate to "Mochila" (index 2) and open it
        _tap_key(stage, inp, pygame.K_DOWN)
        _tap_key(stage, inp, pygame.K_DOWN)
        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.combat_submenu, "item")

        first_item = stage.catalog.items[stage.player.backpack[0]]
        text_calls: list[tuple[str, int, int]] = []
        orig_draw_text = TextRenderer.draw_text

        def spy_draw_text(surf, text, x, y, *args, **kwargs):
            text_calls.append((str(text), int(x), int(y)))
            return orig_draw_text(surf, text, x, y, *args, **kwargs)

        with patch.object(TextRenderer, "draw_text", side_effect=spy_draw_text):
            stage.draw(surface)

        joined = " ".join(txt for txt, _, y in text_calls if y >= BATTLE_HUD_TOP_Y)
        self.assertIn(first_item.name, joined)
        self.assertIn(first_item.description[:24], joined)


class TestStage07ExplorationBackpackInscriptionAndBossClimax(unittest.TestCase):
    def setUp(self) -> None:
        init_headless_pygame()

    def test_auto_win_banner_and_sala_4_prece_inscription_flow(self) -> None:
        # Seed 0 produces random() ~0.844, seed 2 produces random() ~0.956, seed 1 produces ~0.134 (< 0.80 auto_win)
        stage, _, _, inp = _make_stage(seed=1)
        surface = make_surface()

        # Trigger easy enemy Auto-Win in Sala 2
        stage.exploration.transition_to_room("sala_2_galeria_ecos", 310.0, 135.0)
        easy_enemy = stage.exploration.current_enemies[0]
        self.assertEqual(easy_enemy.tier, "easy")
        stage.update(0.05)

        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertFalse(easy_enemy.alive)
        self.assertGreater(stage.auto_win_banner_timer, 0.0)
        self.assertIn("Vitória Automática", stage.auto_win_banner_text)
        stage.draw(surface)

        # Sala 4 cave inscription linking Prece to Final Boss
        stage.exploration.transition_to_room("sala_4_antecamara_selo", 215.0, 180.0)
        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.mode, stage.MODE_INSCRIPTION)
        self.assertTrue(stage.inscription_reader.active)
        stage.draw(surface)

        # Read all lines and verify Prece is mentioned
        seen_lines: list[str] = []
        while stage.mode == stage.MODE_INSCRIPTION:
            if stage.inscription_reader.current_line:
                seen_lines.append(stage.inscription_reader.current_line)
            _tap_key(stage, inp, pygame.K_e)

        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertTrue(any("Prece" in line for line in seen_lines))

    def test_exploration_backpack_descriptions_and_full_bag_swap_or_decline(self) -> None:
        stage, _, _, inp = _make_stage(seed=5)
        surface = make_surface()

        # Fill backpack to 6/6
        while not stage.player.is_backpack_full():
            stage.player.add_item("pocao_brasa")

        # Open backpack via I and verify render
        _tap_key(stage, inp, pygame.K_i)
        self.assertEqual(stage.mode, stage.MODE_BACKPACK)
        stage.draw(surface)
        _tap_key(stage, inp, pygame.K_i)
        self.assertEqual(stage.mode, stage.MODE_EXPLORE)

        # Try picking up item in Sala 1 while bag is full -> opens swap/decline prompt
        pickup = stage.exploration.current_pickups[0]
        stage.exploration.player_x = pickup.x
        stage.exploration.player_y = pickup.y
        _tap_key(stage, inp, pygame.K_e)

        self.assertEqual(stage.mode, stage.MODE_BACKPACK)
        self.assertIsNotNone(stage.exploration.pending_item_offer)
        stage.draw(surface)

        # Decline with Z -> pickup stays uncollected, bag unchanged
        _tap_key(stage, inp, pygame.K_z)
        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertIsNone(stage.exploration.pending_item_offer)
        self.assertFalse(pickup.collected)

        # Interact again and swap into slot 0
        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.mode, stage.MODE_BACKPACK)
        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertTrue(pickup.collected)
        self.assertEqual(stage.player.backpack[0], pickup.item_id)

    def test_vertigem_vazio_inverted_controls_and_hud_indicator(self) -> None:
        stage, _, _, inp = _make_stage(seed=9)
        surface = make_surface()

        stage.player.status = ECCENTRIC_STATUS_ID
        start_x = stage.exploration.player_x

        press_keys(inp, pygame.K_d)
        stage.update(0.1)
        release_keys(inp, pygame.K_d)
        self.assertLess(stage.exploration.player_x, start_x)

        rendered: list[str] = []
        orig_draw_text = TextRenderer.draw_text

        def spy_draw_text(surf, text, x, y, *args, **kwargs):
            rendered.append(str(text))
            return orig_draw_text(surf, text, x, y, *args, **kwargs)

        with patch.object(TextRenderer, "draw_text", side_effect=spy_draw_text):
            stage.draw(surface)
        self.assertTrue(any("VERTIGEM" in t.upper() for t in rendered))

    def test_rolling_hp_defeat_only_when_counter_reaches_zero_and_shortcuts(self) -> None:
        stage, scene_manager, _, inp = _make_stage(seed=15)
        surface = make_surface()

        stage.exploration.transition_to_room("sala_3_abismo_invertido", 120.0, 180.0)
        enemy = stage.exploration.current_enemies[0]
        stage.start_combat(enemy)
        assert stage.combat is not None
        stage.combat.skip_feedback_phase()

        # Fatal pending damage: target_hp = 0, displayed_hp = 20 -> NOT defeated yet
        stage.player.target_hp = 0
        stage.player.displayed_hp = 20.0
        stage.update(0.5)
        self.assertEqual(stage.mode, stage.MODE_COMBAT)
        self.assertGreater(stage.player.displayed_hp, 0.0)

        # Let solo-calibrated rolling counter reach 0 -> MODE_DEFEAT
        for _ in range(60):
            stage.update(0.1)
            if stage.mode == stage.MODE_DEFEAT:
                break
        self.assertEqual(stage.mode, stage.MODE_DEFEAT)
        stage.draw(surface)

        # R restarts from defeat
        _tap_key(stage, inp, pygame.K_r)
        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertEqual(stage.player.displayed_hp, float(stage.player.max_hp))

        # ESC from defeat returns to lobby
        stage.mode = stage.MODE_DEFEAT
        _tap_key(stage, inp, pygame.K_ESCAPE)
        self.assertEqual(scene_manager.switches[-1], ("lobby", False))

    def test_boss_climax_via_prece_awards_cosmic_seal_without_double_count(self) -> None:
        stage, scene_manager, game_state, inp = _make_stage(seed=21)
        surface = make_surface()

        stage.exploration.transition_to_room("sala_5_camara_chefe", 260.0, 180.0)
        boss = stage.exploration.current_enemies[0]
        self.assertTrue(boss.is_boss)

        stage.start_combat(boss)
        self.assertEqual(stage.mode, stage.MODE_COMBAT)
        stage.draw(surface)

        # Use Prece (index 1) repeatedly until boss is sealed (advancing feedback beats)
        stage.combat_action_index = 1
        assert stage.combat is not None
        stage.combat.skip_feedback_phase()
        for _ in range(boss.prece_stages_required):
            stage.player.target_hp = stage.player.max_hp
            stage.player.displayed_hp = float(stage.player.max_hp)
            _tap_key(stage, inp, pygame.K_e, dt=0.0)
            while stage.mode == stage.MODE_COMBAT and stage.combat is not None and not stage.combat.can_player_act:
                _tap_key(stage, inp, pygame.K_e, dt=0.0)

        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertFalse(boss.alive)

        # Walk to Seal Altar and claim 7th Cosmic Seal
        altar = stage.exploration.current_room.seal_altar
        self.assertIsNotNone(altar)
        stage.exploration.player_x = altar.x
        stage.exploration.player_y = altar.y
        _tap_key(stage, inp, pygame.K_e)

        self.assertEqual(stage.mode, stage.MODE_VICTORY)
        self.assertTrue(game_state.flags["stage_07_cleared"])
        self.assertEqual(game_state.seals_collected, 1)
        stage.draw(surface)

        # Replay and claim again -> no double-count
        _tap_key(stage, inp, pygame.K_r)
        stage.exploration.transition_to_room("sala_5_camara_chefe", altar.x, altar.y)
        stage.exploration.current_enemies[0].alive = False
        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.mode, stage.MODE_VICTORY)
        self.assertEqual(game_state.seals_collected, 1)

        # Confirm on victory returns to lobby
        _tap_key(stage, inp, pygame.K_RETURN)
        self.assertEqual(scene_manager.switches[-1], ("lobby", False))

    def test_entering_boss_room_opens_intro_dialogue_and_starts_neutral_boss_battle(self) -> None:
        stage, _, _, inp = _make_stage(seed=25)
        surface = make_surface()

        # Editable boss intro dialogue loaded from dialogues.json
        self.assertIn("boss_intro_dialogue", stage.catalog.narrative.inscriptions)
        boss_dialogue = stage.catalog.narrative.inscriptions["boss_intro_dialogue"]
        self.assertTrue(boss_dialogue.title.strip())
        self.assertGreaterEqual(len(boss_dialogue.lines), 1)

        # Walk from Sala 4 east exit into Sala 5 while boss is alive -> auto dialogue
        stage.exploration.transition_to_room("sala_4_antecamara_selo", 604.0, 180.0)
        press_keys(inp, pygame.K_d)
        stage.update(0.2)
        release_keys(inp, pygame.K_d)

        self.assertEqual(stage.exploration.current_room_id, "sala_5_camara_chefe")
        self.assertEqual(stage.mode, stage.MODE_INSCRIPTION)
        self.assertTrue(stage.inscription_reader.active)
        self.assertEqual(stage.inscription_reader.current_inscription.id, "boss_intro_dialogue")
        stage.draw(surface)

        # Advance through all lines of boss intro dialogue -> immediately starts neutral boss battle
        steps = 0
        while stage.mode == stage.MODE_INSCRIPTION:
            _tap_key(stage, inp, pygame.K_e, dt=0.0)
            steps += 1
            self.assertLess(steps, 20)

        self.assertEqual(stage.mode, stage.MODE_COMBAT)
        assert stage.combat is not None
        self.assertTrue(stage.combat.enemy.is_boss)
        self.assertEqual(stage.combat.advantage, "neutral")
        stage.draw(surface)

        # Even if start_combat is called with player_advantage on boss, it forces neutral
        boss = stage.combat.enemy
        stage.start_combat(boss, advantage="player_advantage")
        assert stage.combat is not None
        self.assertEqual(stage.combat.advantage, "neutral")

        # Once boss is defeated, leaving and re-entering Sala 5 does NOT re-trigger dialogue/battle
        stage.exploration.mark_enemy_defeated(boss)
        stage.combat = None
        stage.mode = stage.MODE_EXPLORE
        stage.exploration.transition_to_room("sala_4_antecamara_selo", 604.0, 180.0)
        press_keys(inp, pygame.K_d)
        stage.update(0.2)
        release_keys(inp, pygame.K_d)

        self.assertEqual(stage.exploration.current_room_id, "sala_5_camara_chefe")
        self.assertEqual(stage.mode, stage.MODE_EXPLORE)
        self.assertIsNone(stage.combat)
        self.assertFalse(stage.inscription_reader.active)

        # Altar remains freely interactable
        altar = stage.exploration.current_room.seal_altar
        self.assertIsNotNone(altar)
        stage.exploration.player_x = altar.x
        stage.exploration.player_y = altar.y
        _tap_key(stage, inp, pygame.K_e)
        self.assertEqual(stage.mode, stage.MODE_VICTORY)


class TestStage07CanvasRendering(unittest.TestCase):
    def setUp(self) -> None:
        init_headless_pygame()

    def test_draw_rooms_overlays_and_battle_on_scale_2_canvas(self) -> None:
        stage, _, _, _ = _make_stage()
        canvas = Canvas((INTERNAL_WIDTH, INTERNAL_HEIGHT), 2)
        stage.draw(make_surface())
        for room_id in stage.catalog.rooms:
            stage.exploration.current_room_id = room_id
            stage.exploration.strike_timer = 0.1
            stage.draw(canvas)
        boss = stage.exploration.current_enemies[0]
        stage.start_combat(boss)
        stage.combat.player_hit_flash = 0.2
        stage.combat.enemy_hit_flash = 0.2
        stage.draw(canvas)
        stage.draw(make_surface())

    def test_procedural_art_is_generated_at_destination_scale(self) -> None:
        stage, _, _, _ = _make_stage()
        media = stage.media
        canvas = Canvas((INTERNAL_WIDTH, INTERNAL_HEIGHT), 2)
        makers = (
            lambda target: media.get_or_create_enemy_battle_art("eco_errante", target=target),
            lambda target: media.get_or_create_protagonist_back_sprite(target=target),
            lambda target: media.get_or_create_map_sprite("player", target=target),
        )
        for make in makers:
            plain, hd = make(None), make(canvas)
            self.assertIsInstance(plain, pygame.Surface)
            self.assertEqual(gfx.scale_of(hd), 2)
            self.assertEqual(hd.get_size(), plain.get_size())
            self.assertIs(make(canvas), hd)


if __name__ == "__main__":
    unittest.main()
