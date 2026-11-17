"""
HUD and combat gauge rendering for Stage 2 (Timing Hero Duel).
Draws boss HP bar, posture meter, player health, and real-time combat feedback prompts.
"""
import pygame
from core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PINK,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_DARK_GRAY,
    COLOR_MID_GRAY,
    COLOR_BLACK,
    COLOR_LIGHT_GRAY,
    COLOR_GREEN,
    COLOR_ORANGE,
)
from shared.ui.text_renderer import TextRenderer


class DuelHUD:
    BAR_WIDTH = 360
    HP_BAR_HEIGHT = 12
    POSTURE_BAR_HEIGHT = 6

    def __init__(self):
        self.feedback_text = ""
        self.feedback_color = COLOR_GOLD
        self.feedback_timer = 0.0

    def trigger_feedback(self, text: str, color: tuple[int, int, int] = COLOR_GOLD, duration: float = 0.8):
        self.feedback_text = text
        self.feedback_color = color
        self.feedback_timer = duration

    def update(self, dt: float):
        if self.feedback_timer > 0:
            self.feedback_timer -= dt
            if self.feedback_timer <= 0:
                self.feedback_text = ""

    def draw(
        self,
        surface: pygame.Surface,
        player_hp: int,
        boss_hp: int,
        boss_max_hp: int,
        boss_posture: int,
        boss_max_posture: int,
        is_boss_staggered: bool,
    ):
        # 1. Player Hearts (Top-Left)
        heart_start_x = 24
        heart_y = 22
        TextRenderer.draw_text(surface, "VIDA DO HERÓI", heart_start_x, heart_y - 12, size=14, color=COLOR_LIGHT_GRAY)
        for i in range(3):
            hp_for_heart = player_hp - (i * 2)
            if hp_for_heart >= 2:
                heart_color = COLOR_RED
            elif hp_for_heart == 1:
                heart_color = COLOR_PINK
            else:
                heart_color = COLOR_MID_GRAY

            cx = heart_start_x + i * 22 + 8
            cy = heart_y + 8
            # Heart icon (diamond/rounded retro shape)
            pygame.draw.circle(surface, heart_color, (cx - 4, cy - 2), 6)
            pygame.draw.circle(surface, heart_color, (cx + 4, cy - 2), 6)
            pts = [(cx - 9, cy), (cx + 9, cy), (cx, cy + 9)]
            pygame.draw.polygon(surface, heart_color, pts)

        # 2. Boss Health and Posture Bar (Top-Center)
        bar_x = (INTERNAL_WIDTH - self.BAR_WIDTH) // 2
        bar_y = 16

        # Boss Name Title
        boss_title = "DARK SCYTHE (A FOICE SOMBRIA)"
        title_color = COLOR_GOLD if is_boss_staggered else COLOR_RED
        TextRenderer.draw_text(
            surface,
            boss_title,
            INTERNAL_WIDTH // 2,
            bar_y - 2,
            size=16,
            color=title_color,
            align="center",
        )

        # HP Bar Frame
        hp_rect = pygame.Rect(bar_x, bar_y + 12, self.BAR_WIDTH, self.HP_BAR_HEIGHT)
        pygame.draw.rect(surface, (20, 16, 25), hp_rect)
        pygame.draw.rect(surface, (70, 50, 80), hp_rect, width=1)

        # HP Bar Fill
        fill_ratio = max(0.0, boss_hp / max(1, boss_max_hp))
        fill_w = int(self.BAR_WIDTH * fill_ratio)
        if fill_w > 0:
            hp_fill_rect = pygame.Rect(bar_x, bar_y + 12, fill_w, self.HP_BAR_HEIGHT)
            pygame.draw.rect(surface, COLOR_RED, hp_fill_rect)
            # HP glossy highlight
            pygame.draw.line(surface, COLOR_PINK, (bar_x, bar_y + 13), (bar_x + fill_w, bar_y + 13), 1)

        # Posture Bar (Directly below HP bar)
        posture_y = bar_y + 12 + self.HP_BAR_HEIGHT + 2
        posture_rect = pygame.Rect(bar_x, posture_y, self.BAR_WIDTH, self.POSTURE_BAR_HEIGHT)
        pygame.draw.rect(surface, (25, 20, 15), posture_rect)
        pygame.draw.rect(surface, (80, 65, 30), posture_rect, width=1)

        # Posture Bar Fill
        posture_ratio = max(0.0, boss_posture / max(1, boss_max_posture))
        posture_fill_w = int(self.BAR_WIDTH * posture_ratio)
        posture_col = COLOR_GOLD if not is_boss_staggered else COLOR_CYAN
        if posture_fill_w > 0:
            posture_fill_rect = pygame.Rect(bar_x, posture_y, posture_fill_w, self.POSTURE_BAR_HEIGHT)
            pygame.draw.rect(surface, posture_col, posture_fill_rect)

        # Stagger Announcement Banner
        if is_boss_staggered:
            TextRenderer.draw_text(
                surface,
                "★ POSTURA QUEBRADA! ATAQUE COM [X] PARA DANO CRÍTICO! ★",
                INTERNAL_WIDTH // 2,
                posture_y + 14,
                size=16,
                color=COLOR_GOLD,
                align="center",
            )

        # Real-time Combat Feedback Text
        if self.feedback_text and self.feedback_timer > 0:
            TextRenderer.draw_text(
                surface,
                self.feedback_text,
                INTERNAL_WIDTH // 2,
                INTERNAL_HEIGHT // 2 - 55,
                size=22,
                color=self.feedback_color,
                align="center",
            )

        # Controls Indicator at Bottom of Screen
        controls_hint = "[▲] Pular   [▼] Abaixar   [◄] Recuar   |   [Z] Parry   [X] Atacar   |   [ESC] Menu"
        TextRenderer.draw_panel(
            surface,
            pygame.Rect((INTERNAL_WIDTH - 540) // 2, INTERNAL_HEIGHT - 24, 540, 20),
            bg_color=(15, 18, 25),
            border_color=(45, 55, 75),
            border_width=1,
        )
        TextRenderer.draw_text(
            surface,
            controls_hint,
            INTERNAL_WIDTH // 2,
            INTERNAL_HEIGHT - 19,
            size=14,
            color=COLOR_LIGHT_GRAY,
            align="center",
        )
