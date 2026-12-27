"""Cross-cutting checks for spec-007: engine resolution, glyph coverage and draw budget."""
import ast
import json
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pygame

from tests.helpers import init_headless_pygame

from src.core.engine import Engine
from src.scenes.stage_07_void_cave import stage_07_hud
from src.scenes.stage_07_void_cave.stage_07_renderer import draw_exploration
from src.shared.render import Canvas
from src.shared.ui.text_renderer import SYMBOL_SHAPES, TextRenderer
from src.systems.stage_07_void_cave.stage_07_content_loader import load_stage_07_catalog
from src.systems.stage_07_void_cave.stage_07_exploration import (
    PendingItemOffer,
    Stage07Exploration,
)
from src.systems.stage_07_void_cave.stage_07_media import Stage07MediaStore

REPO_ROOT = Path(__file__).resolve().parent.parent
STAGE_IDS = (
    "lobby", "stage_01", "stage_02", "stage_03", "stage_04",
    "stage_05", "stage_06", "stage_07", "secret_01", "secret_02",
)


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from strings(child)


def _source_strings():
    """Yields (location, text) for every non-docstring literal in src/ and data/*.json."""
    for path in sorted((REPO_ROOT / "src").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        # Bare string statements are documentation and never reach the screen.
        docs = {
            id(node.value)
            for node in ast.walk(tree)
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                yield f"{path.relative_to(REPO_ROOT)}:{node.lineno}", node.value

    for path in sorted((REPO_ROOT / "data").rglob("*.json")):
        for text in strings(json.loads(path.read_text(encoding="utf-8"))):
            yield str(path.relative_to(REPO_ROOT)), text


class TestGlyphCoverage(unittest.TestCase):
    def test_every_displayed_character_has_a_glyph_or_a_shape(self):
        init_headless_pygame()
        font = pygame.font.Font(None, 24)

        def bitmap(char):
            surf = font.render(char, True, (255, 255, 255))
            return surf.get_size(), pygame.image.tobytes(surf, "RGBA")

        notdef = bitmap("\uffff")
        self.assertEqual(bitmap("\u25b2"), notdef, "notdef probe no longer detects missing glyphs")

        missing: dict[str, str] = {}
        seen: set[str] = set()
        for where, text in _source_strings():
            for char in set(text) - seen:
                seen.add(char)
                if char in SYMBOL_SHAPES or not char.isprintable() or char == "\uffff":
                    continue
                if bitmap(char) == notdef:
                    missing[f"U+{ord(char):04X}"] = where
        self.assertEqual(missing, {})


class TestEngineResolution(unittest.TestCase):
    def setUp(self):
        self.engine = Engine()

    def test_engine_draws_every_stage_on_a_1280x720_canvas(self):
        canvas = self.engine.internal_surface
        self.assertIsInstance(canvas, Canvas)
        self.assertEqual(canvas.get_size(), (640, 360))
        self.assertEqual(canvas.surface.get_size(), (1280, 720))

    def test_resized_window_keeps_aspect_ratio_with_black_bars(self):
        self.engine.window = pygame.Surface((1000, 1000))
        self.engine.internal_surface.fill((200, 100, 50))
        self.engine._render_to_window()
        # 1000x562 image centred vertically.
        self.assertEqual(self.engine.window.get_at((500, 500))[:3], (200, 100, 50))
        self.assertEqual(self.engine.window.get_at((0, 219))[:3], (200, 100, 50))
        self.assertEqual(self.engine.window.get_at((0, 218))[:3], (10, 10, 15))
        self.assertEqual(self.engine.window.get_at((999, 781))[:3], (10, 10, 15))

    def test_fade_overlay_matches_the_canvas_resolution(self):
        manager = self.engine.scene_manager
        manager.switch_to("stage_01")
        manager.update(0.2)
        manager.draw(self.engine.internal_surface)
        self.assertIsInstance(manager.fade_surface, Canvas)

    def test_average_draw_time_per_stage_is_within_10_ms(self):
        canvas = self.engine.internal_surface
        manager = self.engine.scene_manager
        for stage_id in STAGE_IDS:
            with self.subTest(stage=stage_id):
                manager.switch_to(stage_id, immediate=True)
                manager.update(1.0 / 60.0)
                manager.draw(canvas)  # builds per-stage caches
                start = time.perf_counter()
                for _ in range(30):
                    manager.draw(canvas)
                average_ms = (time.perf_counter() - start) * 1000.0 / 30
                self.assertLessEqual(average_ms, 10.0)


def captured_text(draw):
    """Runs draw() and returns (text, logical rect, panels drawn before it)."""
    calls, panels = [], []
    original_text, original_panel = TextRenderer.draw_text, TextRenderer.draw_panel

    def draw_text(surface, text, *args, **kwargs):
        rect = original_text(surface, text, *args, **kwargs)
        calls.append((text, rect, list(panels)))
        return rect

    def draw_panel(surface, rect, *args, **kwargs):
        panels.append(pygame.Rect(rect))
        return original_panel(surface, rect, *args, **kwargs)

    with mock.patch.object(TextRenderer, "draw_text", draw_text), mock.patch.object(
        TextRenderer, "draw_panel", draw_panel
    ):
        draw()
    return calls


class TestLegibility(unittest.TestCase):
    """spec-007 AC-13: text stays whole, inside its panel and clear of the player."""

    @classmethod
    def setUpClass(cls):
        init_headless_pygame()
        cls.catalog = load_stage_07_catalog()

    def setUp(self):
        self.canvas = Canvas((640, 360), 2)

    def assert_shown_whole(self, calls, message, bounds):
        words = " ".join(text for text, _, _ in calls)
        self.assertIn(message, words)
        for text, rect, _ in calls:
            if len(text) > 8 and (text in message or message in text):
                self.assertTrue(bounds.contains(rect), f"{text!r} {rect} outside {bounds}")

    def test_hud_text_does_not_cross_panel_edges(self):
        engine = Engine()
        self.addCleanup(init_headless_pygame)
        # Stage 7 fills its HUD bars with gfx.rect instead of draw_panel.
        bars = {"stage_07": [pygame.Rect(0, 0, 640, 44), pygame.Rect(0, 316, 640, 44)]}
        for stage_id in STAGE_IDS:
            engine.scene_manager.switch_to(stage_id, immediate=True)
            self.assertEqual(engine.scene_manager.current_stage_id, stage_id)
            scene = engine.scene_manager.current_stage
            for text, rect, panels in captured_text(lambda: scene.draw(self.canvas)):
                for panel in panels + bars.get(stage_id, []):
                    if panel.collidepoint(rect.center):
                        with self.subTest(stage=stage_id, text=text):
                            self.assertGreaterEqual(rect.top, panel.top + 2)
                            self.assertLessEqual(rect.bottom, panel.bottom - 2)

    def battle(self, message, backpack, item_index, submenu):
        player = self.catalog.create_player_state()
        player.backpack[:] = backpack
        combat = SimpleNamespace(
            player=player,
            can_player_act=True,
            get_command_labels=lambda: ["Atacar"],
            is_player_hp_rolling=False,
            is_player_in_mortal_danger=False,
            phase="player_turn",
            latest_message=message,
            enemy=SimpleNamespace(
                name="Eco", hp=10, max_hp=10, is_boss=False, prece_stages_required=0
            ),
        )
        return captured_text(
            lambda: stage_07_hud.draw_battle_hud(
                self.canvas, combat, submenu, 0, item_index, self.catalog.items, 0.0
            )
        )

    def test_battle_shows_whole_item_descriptions(self):
        panel = stage_07_hud.get_battle_layout()["status_panel"]
        items = list(self.catalog.items.values())
        for item in items:
            with self.subTest(item=item.id):
                others = [i.id for i in items if i is not item]
                backpack = [item.id, *others][:6]
                calls = self.battle("", backpack, 0, "item")
                self.assert_shown_whole(calls, item.description, panel)

    def test_battle_shows_whole_messages(self):
        panel = stage_07_hud.get_battle_layout()["status_panel"]
        data = json.loads((REPO_ROOT / "data/stage_07_void_cave/dialogues.json").read_text("utf-8"))
        for message in [s for s in strings(data) if len(s) > 60]:
            with self.subTest(message=message):
                self.assert_shown_whole(self.battle(message, [], 0, "action"), message, panel)

    def test_exploration_bar_shows_whole_room_descriptions(self):
        player = self.catalog.create_player_state()
        for room in self.catalog.rooms.values():
            message = f"{room.name}: {room.description}"
            with self.subTest(room=room.id):
                calls = captured_text(
                    lambda: stage_07_hud.draw_exploration_hud(
                        self.canvas, player, self.catalog.items, "#", message
                    )
                )
                self.assert_shown_whole(calls, message, pygame.Rect(0, 316, 640, 44))
                controls = next(rect for text, rect, _ in calls if text.startswith("[WASD"))
                for text, rect, _ in calls:
                    if text in message:
                        self.assertLessEqual(rect.bottom, controls.top + 1)

    def test_backpack_overlay_shows_whole_messages(self):
        player = self.catalog.create_player_state()
        player.backpack.clear()
        message = "Mochila cheia (6/6)! Escolha um item para trocar por Amuleto Antigo ou recuse."
        calls = captured_text(
            lambda: stage_07_hud.draw_backpack_overlay(
                self.canvas, player, self.catalog, 0, status_message=message
            )
        )
        self.assert_shown_whole(calls, message, pygame.Rect(42, 48, 556, 264))
        for item in self.catalog.items.values():
            with self.subTest(item=item.id):
                offer = PendingItemOffer(item_id=item.id, source="drop", pickup=None)
                calls = captured_text(
                    lambda: stage_07_hud.draw_backpack_overlay(
                        self.canvas, player, self.catalog, 0, pending_offer=offer
                    )
                )
                self.assert_shown_whole(
                    calls, f"Novo item: {item.description}", pygame.Rect(42, 48, 556, 48)
                )

    def test_exit_labels_are_clear_of_the_arriving_player(self):
        rooms = self.catalog.rooms
        media = Stage07MediaStore(self.catalog.media)
        for source in rooms.values():
            for room_exit in source.exits:
                with self.subTest(source=source.id, target=room_exit.target_room_id):
                    exploration = Stage07Exploration(self.catalog)
                    spawn = (room_exit.spawn_x, room_exit.spawn_y)
                    exploration.transition_to_room(room_exit.target_room_id, *spawn)
                    calls = captured_text(
                        lambda: draw_exploration(
                            self.canvas,
                            exploration,
                            self.catalog.create_player_state(),
                            self.catalog,
                            media,
                            0.0,
                        )
                    )
                    body = pygame.Rect(0, 0, 28, 36)
                    body.center = (int(spawn[0]), int(spawn[1]))
                    labels = {e.label for e in rooms[room_exit.target_room_id].exits}
                    for text, rect, _ in calls:
                        if text in labels:
                            self.assertFalse(rect.colliderect(body), f"{text} {rect} under player")
                            self.assertTrue(self.canvas.get_rect().contains(rect))


if __name__ == "__main__":
    unittest.main()
