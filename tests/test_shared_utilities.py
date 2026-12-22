"""Unit tests for shared visual effects and UI text rendering utilities."""
import random
import unittest
import pygame

from tests.helpers import init_headless_pygame, make_surface


class TestScreenShake(unittest.TestCase):
    def test_trigger_bounds_and_expiration(self):
        from src.shared.fx.effects import ScreenShake

        random.seed(42)
        shake = ScreenShake()
        self.assertEqual(shake.get_offset(), (0, 0))

        shake.trigger(duration=0.1, magnitude=5.0)
        shake.update(0.05)
        ox, oy = shake.get_offset()
        self.assertGreaterEqual(ox, -5)
        self.assertLessEqual(ox, 5)
        self.assertGreaterEqual(oy, -5)
        self.assertLessEqual(oy, 5)

        # Calling trigger with smaller values keeps the larger active parameters
        shake.trigger(duration=0.01, magnitude=2.0)
        self.assertGreaterEqual(shake.time_remaining, 0.049)
        self.assertEqual(shake.magnitude, 5.0)

        # Once expired, next update resets offset back to zero
        shake.update(0.2)
        shake.update(0.016)
        self.assertEqual(shake.get_offset(), (0, 0))


class TestParticleEmitter(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_burst_update_draw_and_expiration(self):
        from src.shared.fx.effects import Particle, ParticleEmitter

        random.seed(7)
        emitter = ParticleEmitter()
        surface = make_surface()

        emitter.burst(100.0, 120.0, count=12, color=(240, 195, 60), speed=80.0, size=4.0)
        self.assertEqual(len(emitter.particles), 12)

        emitter.update(0.05)
        self.assertGreater(len(emitter.particles), 0)
        emitter.draw(surface, offset_x=2, offset_y=-2)

        # Expired particle draw is a safe no-op
        dead_particle = Particle(10.0, 10.0, 0.0, 0.0, (255, 255, 255), lifetime=0.0)
        dead_particle.draw(surface)

        # Advancing past maximum lifetime clears all particles
        emitter.update(1.0)
        self.assertEqual(emitter.particles, [])


class TestTextRenderer(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_font_cache_text_rendering_and_panel_drawing(self):
        from src.shared.ui.text_renderer import TextRenderer

        font_a = TextRenderer.get_font(18)
        font_b = TextRenderer.get_font(18)
        self.assertIs(font_a, font_b)

        surface = make_surface()
        rect_topleft = TextRenderer.draw_text(
            surface, "A Espada de Selamento", 20, 30, size=18, align="topleft", shadow=True
        )
        self.assertEqual(rect_topleft.topleft, (20, 30))
        self.assertGreater(rect_topleft.width, 0)
        self.assertGreater(rect_topleft.height, 0)

        rect_center = TextRenderer.draw_text(
            surface, "Selo", 320, 180, size=24, align="center", shadow=False
        )
        self.assertEqual(rect_center.center, (320, 180))

        panel_rect = pygame.Rect(10, 10, 120, 60)
        TextRenderer.draw_panel(surface, panel_rect, border_width=2)
        TextRenderer.draw_panel(surface, panel_rect, border_width=0)


if __name__ == "__main__":
    unittest.main()
