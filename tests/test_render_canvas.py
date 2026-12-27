"""Tests for the scale layer: Canvas, gfx drawing functions and scaled text."""
import math
import unittest
import pygame

from tests.helpers import init_headless_pygame, make_surface

from src.shared.render import Canvas, gfx
from src.shared.ui.text_renderer import SYMBOL_SHAPES, TextRenderer

RED = (200, 30, 30)
BLACK = (0, 0, 0)
SYMBOLS = "↑→↓←▲▶►▼◄◆★"


def pixels(surface: pygame.Surface) -> bytes:
    return pygame.image.tobytes(surface, "RGBA")


def draw_every_primitive(module, surface) -> list:
    return [
        module.rect(surface, RED, (10, 10, 30, 20)),
        module.rect(surface, RED, pygame.Rect(50, 10, 30, 20), 2, border_radius=5),
        module.rect(surface, RED, (90, 10, 30, 20), width=1, border_top_left_radius=6),
        module.circle(surface, RED, (30, 60), 12),
        module.circle(surface, RED, (70.5, 60.5), 12.5, width=2),
        module.ellipse(surface, RED, (90, 50, 40, 20), 3),
        module.arc(surface, RED, (10, 90, 40, 40), 0.0, math.pi, 4),
        module.line(surface, RED, (60, 90), (120, 110), 3),
        module.lines(surface, RED, True, [(10, 140), (30, 150), (20, 160)], 2),
        module.polygon(surface, RED, [(60, 140), (90, 150), (70, 170)]),
        module.polygon(surface, RED, [(100, 140), (130, 150), (110, 170)], width=2),
    ]


class TestPlainSurfacePassthrough(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_gfx_is_identical_to_pygame_draw(self):
        expected, actual = make_surface(), make_surface()
        expected_rects = draw_every_primitive(pygame.draw, expected)
        actual_rects = draw_every_primitive(gfx, actual)
        self.assertEqual(actual_rects, expected_rects)
        self.assertEqual(pixels(actual), pixels(expected))

    def test_layer_is_a_plain_surface(self):
        for target in (make_surface(), None):
            layer = gfx.layer(target, (20, 8), pygame.SRCALPHA)
            self.assertIs(type(layer), pygame.Surface)
            self.assertEqual(layer.get_size(), (20, 8))
            self.assertEqual(layer.get_at((0, 0))[3], 0)
        self.assertEqual(gfx.scale_of(make_surface()), 1)

    def test_text_is_identical_to_font_render(self):
        expected, actual = make_surface(), make_surface()
        font = pygame.font.Font(None, 18)
        expected.blit(font.render("Selo", True, BLACK), (21, 31))
        expected.blit(font.render("Selo", True, RED), (20, 30))
        rect = TextRenderer.draw_text(
            actual, "Selo", 20, 30, size=18, color=RED, shadow_color=BLACK
        )
        self.assertEqual(rect, font.render("Selo", True, RED).get_rect(topleft=(20, 30)))
        self.assertEqual(pixels(actual), pixels(expected))


class TestCanvas(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        self.canvas = Canvas((640, 360), scale=2)

    def at(self, x: int, y: int) -> tuple[int, int, int]:
        return tuple(self.canvas.surface.get_at((x, y)))[:3]

    def red_bounds(self) -> pygame.Rect:
        return pygame.mask.from_threshold(
            self.canvas.surface, RED, (1, 1, 1, 255)
        ).get_bounding_rects()[0]

    def test_logical_size_and_physical_surface(self):
        self.assertEqual(self.canvas.get_size(), (640, 360))
        self.assertEqual(self.canvas.get_width(), 640)
        self.assertEqual(self.canvas.get_height(), 360)
        self.assertEqual(self.canvas.get_rect(), pygame.Rect(0, 0, 640, 360))
        self.assertEqual(self.canvas.get_rect(center=(5, 6)).center, (5, 6))
        self.assertEqual(self.canvas.surface.get_size(), (1280, 720))
        self.assertEqual(gfx.scale_of(self.canvas), 2)

    def test_rect_and_border_are_scaled(self):
        returned = gfx.rect(self.canvas, RED, (10, 20, 30, 40))
        self.assertEqual(returned, pygame.Rect(10, 20, 30, 40))
        self.assertEqual(self.red_bounds(), pygame.Rect(20, 40, 60, 80))

        self.canvas.fill(BLACK)
        gfx.rect(self.canvas, RED, (10, 10, 20, 20), 3)
        self.assertEqual(self.at(25, 30), RED)
        self.assertEqual(self.at(26, 30), BLACK)
        self.assertEqual(self.at(40, 40), BLACK)

    def test_shapes_are_rasterized_at_physical_resolution(self):
        gfx.circle(self.canvas, RED, (50, 50), 20)
        self.assertEqual(self.red_bounds().size, (80, 80))
        # A nearest-neighbour upscale would only produce uniform 2x2 blocks.
        small = self.canvas.surface.subsurface((60, 60, 80, 80))
        uneven = any(
            len({tuple(small.get_at((x + dx, y + dy))) for dx in (0, 1) for dy in (0, 1)}) > 1
            for x in range(0, 80, 2)
            for y in range(0, 80, 2)
        )
        self.assertTrue(uneven)

    def test_line_and_polygon_are_scaled(self):
        gfx.line(self.canvas, RED, (10, 10), (20, 10), 1)
        self.assertEqual((self.at(20, 20), self.at(40, 21)), (RED, RED))
        self.assertEqual(self.at(20, 22), BLACK)
        gfx.polygon(self.canvas, RED, [(100, 100), (120, 100), (100, 120)])
        self.assertEqual(self.at(201, 201), RED)
        gfx.lines(self.canvas, RED, False, [(200, 100), (210, 100)], 2)
        self.assertEqual(self.at(410, 201), RED)
        gfx.ellipse(self.canvas, RED, (300, 100, 20, 10))
        self.assertEqual(self.at(620, 210), RED)
        gfx.arc(self.canvas, RED, (400, 100, 40, 40), 0.0, math.pi, 4)
        self.assertEqual(self.at(840, 202), RED)

    def test_fill_and_set_at_use_logical_coordinates(self):
        self.canvas.fill(RED, pygame.Rect(1, 2, 3, 4))
        self.assertEqual(self.red_bounds(), pygame.Rect(2, 4, 6, 8))
        self.canvas.fill(BLACK)
        self.canvas.set_at((7, 9), RED)
        self.assertEqual(self.red_bounds(), pygame.Rect(14, 18, 2, 2))
        self.assertEqual(tuple(self.canvas.get_at((7, 9)))[:3], RED)

    def test_clip_is_logical_and_restorable(self):
        old = self.canvas.get_clip()
        self.assertEqual(old, pygame.Rect(0, 0, 640, 360))
        self.canvas.set_clip(pygame.Rect(10, 10, 5, 5))
        self.assertEqual(self.canvas.get_clip(), pygame.Rect(10, 10, 5, 5))
        gfx.rect(self.canvas, RED, (0, 0, 640, 360))
        self.assertEqual(self.red_bounds(), pygame.Rect(20, 20, 10, 10))
        self.canvas.set_clip(old)
        self.assertEqual(self.canvas.get_clip(), old)
        self.canvas.set_clip(None)
        self.assertEqual(self.canvas.get_clip(), old)

    def test_alpha_layer_composes_without_resampling(self):
        layer = gfx.layer(self.canvas, (41, 41), pygame.SRCALPHA)
        self.assertIsInstance(layer, Canvas)
        self.assertEqual((layer.get_size(), layer.scale), ((41, 41), 2))
        gfx.circle(layer, (*RED, 128), (20, 20), 20)
        self.canvas.blit(layer, (100, 100))
        composed = self.canvas.surface.subsurface((200, 200, 82, 82))
        direct = pygame.Surface((82, 82), pygame.SRCALPHA)
        direct.blit(layer.surface, (0, 0))
        expected = pygame.Surface((82, 82))
        expected.blit(direct, (0, 0))
        self.assertEqual(pygame.image.tobytes(composed, "RGB"), pygame.image.tobytes(expected, "RGB"))
        self.assertAlmostEqual(composed.get_at((40, 40))[0], 100, delta=2)

    def test_blit_supports_area_special_flags_rect_dest_and_copy(self):
        sprite = gfx.layer(self.canvas, (10, 10), pygame.SRCALPHA)
        sprite.fill((100, 0, 0, 255))
        flashed = sprite.copy()
        flashed.fill((100, 0, 0), special_flags=pygame.BLEND_RGB_ADD)
        self.assertEqual(sprite.surface.get_at((0, 0))[0], 100)
        returned = self.canvas.blit(flashed, flashed.get_rect(center=(55, 55)), pygame.Rect(0, 0, 4, 4))
        self.assertEqual(returned, pygame.Rect(50, 50, 4, 4))
        self.assertEqual(self.at(107, 107), (200, 0, 0))
        self.assertEqual(self.at(108, 108), BLACK)
        self.canvas.blit(sprite, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        self.assertEqual(self.at(0, 0), (100, 0, 0))

    def test_plain_surface_source_is_upscaled_keeping_surface_alpha(self):
        fade = pygame.Surface((640, 360))
        fade.fill((200, 0, 0))
        fade.set_alpha(128)
        self.canvas.blit(fade, (0, 0))
        self.assertAlmostEqual(self.at(1279, 719)[0], 100, delta=2)

    def test_canvas_of_another_scale_is_rejected(self):
        with self.assertRaises(ValueError):
            self.canvas.blit(Canvas((4, 4), scale=3), (0, 0))

    def test_panel_is_scaled(self):
        TextRenderer.draw_panel(self.canvas, pygame.Rect(10, 10, 50, 30), bg_color=BLACK, border_color=RED)
        self.assertEqual(self.red_bounds(), pygame.Rect(20, 20, 100, 60))


class TestScaledText(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()
        self.canvas = Canvas((640, 360), scale=2)

    def ink(self, surface: pygame.Surface) -> pygame.Rect:
        rects = pygame.mask.from_threshold(surface, RED, (120, 120, 120, 255)).get_bounding_rects()
        return rects[0].unionall(rects[1:])

    def test_returned_rect_is_logical_and_glyphs_are_native(self):
        text = "Pressione ESPACO para atacar"
        for size in (10, 11, 12, 13, 14, 16, 20, 32):
            with self.subTest(size=size):
                self.canvas.fill(BLACK)
                plain = TextRenderer.draw_text(make_surface(), text, 320, 180, size=size, align="center")
                rect = TextRenderer.draw_text(
                    self.canvas, text, 320, 180, size=size, color=RED, align="center", shadow=False
                )
                self.assertEqual(rect, plain)
                ink = self.ink(self.canvas.surface)
                self.assertLessEqual(ink.width, plain.width * 2 * 1.06)
                self.assertGreaterEqual(ink.width, plain.width * 2 * 0.90)
                self.assertAlmostEqual(ink.centerx, 640, delta=4)

    def test_accented_runs_between_symbols_share_the_baseline(self):
        for surface, scale in ((make_surface(), 1), (self.canvas, 2)):
            with self.subTest(scale=scale):
                surface.fill(BLACK)
                rect = TextRenderer.draw_text(
                    surface, "H ★ HÓ", 20, 20, size=20, color=RED, shadow=False
                )
                pixels_ = surface.surface if isinstance(surface, Canvas) else surface
                first = TextRenderer.measure("H", 20)[0] * scale
                last = TextRenderer.measure("HÓ", 20)[0] * scale
                left = self.ink(pixels_.subsurface((20 * scale, 0, first, 60 * scale)))
                # Only the H of the last run, which starts right after the star.
                right = self.ink(
                    pixels_.subsurface((rect.right * scale - last, 0, first, 60 * scale))
                )
                self.assertAlmostEqual(left.bottom, right.bottom, delta=1)

    def test_scaled_advances_are_not_rounded_to_whole_pixels_per_glyph(self):
        text = "A SAÍDA ESTÁ TRANCADA! Selecionar PARA Plataforma Reiniciar"
        for size in (11, 12, 14, 16):
            with self.subTest(size=size):
                self.canvas.fill(BLACK)
                TextRenderer.draw_text(self.canvas, text, 5, 100, size=size, color=RED, shadow=False)
                points = math.ceil(2 * int(size * 0.6875) / 0.6875)
                # Near-linear advances, taken from a much larger rendering.
                linear = pygame.font.Font(None, points * 8).size(text)[0] / 8
                expected = min(linear, TextRenderer.measure(text, size)[0] * 2 * 1.04)
                self.assertAlmostEqual(self.ink(self.canvas.surface).width, expected, delta=expected * 0.012)

    def test_every_symbol_is_drawn_as_geometry(self):
        self.assertEqual(set(SYMBOLS), set(SYMBOL_SHAPES))
        tofu = make_surface(60, 40)
        TextRenderer.draw_text(tofu, "\U000F0000", 5, 5, size=32, color=RED, shadow=False)
        seen = set()
        for symbol in SYMBOLS:
            with self.subTest(symbol=symbol):
                surface = make_surface(60, 40)
                rect = TextRenderer.draw_text(surface, symbol, 5, 5, size=32, color=RED, shadow=False)
                self.assertNotEqual(pixels(surface), pixels(tofu))
                self.assertTrue(rect.contains(self.ink(surface)))
                seen.add(pixels(surface))
        self.assertEqual(len(seen), len(SYMBOLS) - 1)  # ▶ and ► share a shape

    def test_symbols_inside_text_keep_alignment_and_colour(self):
        text = "[↑/↓] Escolher ▶"
        plain = make_surface()
        rect = TextRenderer.draw_text(plain, text, 600, 20, size=16, color=RED, align="topright", shadow=False)
        self.assertEqual(rect.topright, (600, 20))
        self.assertEqual(rect.size, TextRenderer.measure(text, 16))
        self.assertTrue(rect.contains(self.ink(plain)))
        scaled = TextRenderer.draw_text(
            self.canvas, text, 600, 20, size=16, color=RED, align="topright", shadow=False
        )
        self.assertEqual(scaled, rect)
        self.assertGreater(self.ink(self.canvas.surface).width, rect.width * 2 * 0.9)
        # Antialiased edges must not be darkened by the composition step.
        solid = make_surface()
        solid.fill((255, 255, 255))
        TextRenderer.draw_text(solid, "o↑", 10, 10, size=32, color=(255, 255, 255), shadow=False)
        self.assertEqual(pygame.transform.average_color(solid)[:3], (255, 255, 255))


if __name__ == "__main__":
    unittest.main()
