"""
Renderer for Stage 01 (The City of Whispers).
Draws the checkered arena, stone obstacles, exit door, First Cosmic Seal altar,
hero sprite, sword slash arc, HUD, and victory/game-over overlays.
"""
import math
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PINK,
    COLOR_CYAN,
    COLOR_MID_GRAY,
    COLOR_LIGHT_GRAY,
    COLOR_BLACK,
    COLOR_GREEN,
    COLOR_BLUE,
)
from src.shared.render import gfx
from src.shared.ui.text_renderer import TextRenderer


def draw_stage_01(stage, surface: pygame.Surface):
    """Renders the full Stage 01 scene frame onto the internal retro surface."""
    off_x, off_y = stage.shake.get_offset()
    surface.fill((16, 18, 24))

    draw_arena(stage, surface, off_x, off_y)

    well = stage.current_room.well if stage.current_room else None
    if well:
        well.draw(surface, off_x, off_y)

    # Destructible pots
    for pot in stage.pots:
        pot.draw(surface, off_x, off_y)

    # Exit Door / Portal & Seal Altar
    if stage.current_room:
        draw_door(stage.current_room, surface, off_x, off_y)
        if stage.current_room.is_final_room:
            draw_altar(surface, off_x, off_y)

    # Projectiles
    for proj in stage.projectiles:
        proj.draw(surface, off_x, off_y)

    # Enemies
    for enemy in stage.enemies:
        enemy.draw(surface, off_x, off_y)

    # Particles
    stage.particles.draw(surface, off_x, off_y)

    # Player & Sword Slash
    if not stage.is_dead:
        draw_player(stage, surface, off_x, off_y)
        if stage.is_attacking and stage.sword_hitbox:
            draw_sword_slash(stage.sword_hitbox, stage.facing, surface, off_x, off_y)
        if stage.is_near_well():
            TextRenderer.draw_text(
                surface,
                "[E / ENTER] Entrar no poço",
                well.rect.centerx + off_x,
                well.rect.top - 48 + off_y,  # above the hero's head when coming from the north
                size=14,
                color=COLOR_CYAN,
                align="center",
            )

    # HUD
    draw_hud(stage, surface)

    # Game Over Overlay
    if stage.is_dead:
        draw_game_over(surface)

    # Victory Celebration Overlay
    if stage.is_stage_cleared:
        draw_stage_cleared(surface)


def draw_arena(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Draws the checkered dungeon floor and solid stone obstacles."""
    for y in range(stage.ARENA_MARGIN_Y, INTERNAL_HEIGHT - stage.ARENA_MARGIN_Y, stage.TILE_SIZE):
        for x in range(stage.ARENA_MARGIN_X, INTERNAL_WIDTH - stage.ARENA_MARGIN_X, stage.TILE_SIZE):
            gfx.rect(
                surface,
                (22, 26, 36),
                (x + off_x, y + off_y, stage.TILE_SIZE, stage.TILE_SIZE),
                width=1,
            )

    for solid in stage.solids:
        draw_s = solid.move(off_x, off_y)
        gfx.rect(surface, (45, 52, 70), draw_s)
        gfx.rect(surface, (30, 35, 48), draw_s, width=2)


def draw_door(room, surface: pygame.Surface, off_x: int, off_y: int):
    """Draws the northern exit gate (locked portcullis or illuminated open archway)."""
    if not room or room.is_final_room:
        return

    door_rect = room.door_rect.move(off_x, off_y)
    if room.is_door_open:
        gfx.rect(surface, (10, 20, 35), door_rect)
        gfx.rect(surface, COLOR_CYAN, door_rect, width=2)
        glow_surf = gfx.layer(surface, (door_rect.width, door_rect.height), pygame.SRCALPHA)
        glow_surf.fill((60, 200, 220, 70))
        surface.blit(glow_surf, door_rect.topleft)
    else:
        gfx.rect(surface, (30, 25, 30), door_rect)
        gfx.rect(surface, COLOR_RED, door_rect, width=2)
        bar_spacing = 8
        for bx in range(door_rect.left + 4, door_rect.right - 4, bar_spacing):
            gfx.line(surface, (80, 50, 60), (bx, door_rect.top), (bx, door_rect.bottom), 2)


def draw_altar(surface: pygame.Surface, off_x: int, off_y: int):
    """Draws the Room 5 stone pedestal and floating First Cosmic Seal."""
    altar_x = INTERNAL_WIDTH // 2 - 24 + off_x
    altar_y = 130 + off_y
    rect = pygame.Rect(altar_x, altar_y, 48, 36)

    gfx.rect(surface, (40, 48, 65), rect, border_radius=4)
    gfx.rect(surface, COLOR_GOLD, rect, width=2, border_radius=4)

    pulse = math.sin(pygame.time.get_ticks() / 250.0) * 4
    gem_y = int(altar_y - 12 + pulse)
    gfx.circle(surface, COLOR_CYAN, (INTERNAL_WIDTH // 2 + off_x, gem_y), 10)
    gfx.circle(surface, COLOR_WHITE, (INTERNAL_WIDTH // 2 + off_x, gem_y), 5)

    TextRenderer.draw_text(
        surface,
        "PRIMEIRO SELO CÓSMICO (TOQUE PARA COLETAR)",
        INTERNAL_WIDTH // 2 + off_x,
        altar_y - 28,
        size=14,
        color=COLOR_GOLD,
        align="center",
    )


def draw_player(stage, surface: pygame.Surface, off_x: int, off_y: int):
    """Draws the top-down hero with invulnerability blink and directional gaze."""
    px = int(stage.player_x + off_x)
    py = int(stage.player_y + off_y)

    if stage.invulnerable_timer > 0 and int(pygame.time.get_ticks() / 60) % 2 == 0:
        return

    shadow_surf = gfx.layer(surface, (18, 6), pygame.SRCALPHA)
    gfx.ellipse(shadow_surf, (0, 0, 0, 100), (0, 0, 18, 6))
    surface.blit(shadow_surf, (px - 9, py + 4))

    gfx.rect(surface, COLOR_BLUE, (px - 7, py - 12, 14, 16), border_radius=3)
    gfx.circle(surface, (230, 185, 140), (px, py - 14), 6)

    fx, fy = stage.facing
    eye_x = px + fx * 3
    eye_y = py - 14 + fy * 3
    gfx.circle(surface, COLOR_WHITE, (eye_x, eye_y), 2)
    gfx.circle(surface, COLOR_BLACK, (eye_x, eye_y), 1)


def draw_sword_slash(
    sword_hitbox: pygame.Rect,
    facing: tuple[int, int],
    surface: pygame.Surface,
    off_x: int,
    off_y: int,
):
    """Draws the directional sword slash arc and blade gleam."""
    hitbox = sword_hitbox.move(off_x, off_y)
    slash_surf = gfx.layer(surface, (hitbox.width, hitbox.height), pygame.SRCALPHA)
    color_arc = (120, 230, 255, 200)

    fx, fy = facing
    if fx == 1:
        gfx.arc(slash_surf, color_arc, (0, 0, hitbox.width, hitbox.height), -math.pi / 2, math.pi / 2, 4)
        gfx.line(slash_surf, COLOR_WHITE, (0, hitbox.height // 2), (hitbox.width - 4, hitbox.height // 2), 2)
    elif fx == -1:
        gfx.arc(slash_surf, color_arc, (0, 0, hitbox.width, hitbox.height), math.pi / 2, 3 * math.pi / 2, 4)
        gfx.line(slash_surf, COLOR_WHITE, (hitbox.width, hitbox.height // 2), (4, hitbox.height // 2), 2)
    elif fy == 1:
        gfx.arc(slash_surf, color_arc, (0, 0, hitbox.width, hitbox.height), math.pi, 2 * math.pi, 4)
        gfx.line(slash_surf, COLOR_WHITE, (hitbox.width // 2, 0), (hitbox.width // 2, hitbox.height - 4), 2)
    elif fy == -1:
        gfx.arc(slash_surf, color_arc, (0, 0, hitbox.width, hitbox.height), 0, math.pi, 4)
        gfx.line(slash_surf, COLOR_WHITE, (hitbox.width // 2, hitbox.height), (hitbox.width // 2, 4), 2)

    surface.blit(slash_surf, hitbox.topleft)


def draw_hud(stage, surface: pygame.Surface):
    """Draws room progress banner, heart indicators, room status, and control footer."""
    room_num = stage.current_room_index + 1
    room_label = f"SALA {room_num}/5" if room_num < 5 else "SALA DO SELO (5/5)"

    TextRenderer.draw_panel(
        surface,
        pygame.Rect(10, 8, 270, 26),
        bg_color=(20, 24, 34),
        border_color=COLOR_CYAN,
        border_width=1,
    )
    TextRenderer.draw_text(surface, f"STAGE 1: {room_label}", 20, 14, size=16, color=COLOR_CYAN)

    # Hearts display
    heart_x = 330
    for i in range(3):
        hp_for_heart = stage.player_hp - (i * 2)
        if hp_for_heart >= 2:
            heart_color = COLOR_RED
        elif hp_for_heart == 1:
            heart_color = COLOR_PINK
        else:
            heart_color = COLOR_MID_GRAY

        gfx.circle(surface, heart_color, (heart_x + i * 16, 20), 5)

    # Status text
    alive_count = sum(1 for e in stage.enemies if not e.is_dead)
    if stage.current_room and stage.current_room.is_final_room:
        status_text = "SANTUÁRIO DO PRIMEIRO SELO"
        status_color = COLOR_GOLD
    elif alive_count == 0:
        status_text = "PORTA ABERTA! AVANCE PARA O NORTE"
        status_color = COLOR_GREEN
    else:
        status_text = f"Inimigos Restantes: {alive_count}"
        status_color = COLOR_GOLD

    TextRenderer.draw_text(surface, status_text, INTERNAL_WIDTH - 20, 14, size=16, color=status_color, align="topright")

    # Bottom controls banner
    footer = "[ESPAÇO / J] Cortar  |  [ESC] Voltar ao Santuário  |  [R] Reiniciar Demo (5 Salas)"
    TextRenderer.draw_text(surface, footer, INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 16, size=15, color=COLOR_LIGHT_GRAY, align="center")


def draw_game_over(surface: pygame.Surface):
    """Draws the defeat overlay."""
    overlay = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((15, 10, 20, 180))
    surface.blit(overlay, (0, 0))

    box_w = 340
    box_h = 80
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(25, 20, 32),
        border_color=COLOR_RED,
        border_width=2,
    )

    TextRenderer.draw_text(surface, "O HERÓI FOI DERROTADO", INTERNAL_WIDTH // 2, box_y + 16, size=20, color=COLOR_RED, align="center")
    TextRenderer.draw_text(surface, "[R] Tentar Novamente   |   [ESC] Voltar ao Santuário", INTERNAL_WIDTH // 2, box_y + 46, size=16, color=COLOR_WHITE, align="center")


def draw_stage_cleared(surface: pygame.Surface):
    """Draws the First Cosmic Seal victory celebration overlay."""
    overlay = gfx.layer(surface, (INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
    overlay.fill((15, 25, 35, 180))
    surface.blit(overlay, (0, 0))

    box_w = 400
    box_h = 95
    box_x = (INTERNAL_WIDTH - box_w) // 2
    box_y = (INTERNAL_HEIGHT - box_h) // 2
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(box_x, box_y, box_w, box_h),
        bg_color=(20, 30, 45),
        border_color=COLOR_GOLD,
        border_width=2,
    )

    TextRenderer.draw_text(surface, "PRIMEIRO SELO CÓSMICO ADQUIRIDO!", INTERNAL_WIDTH // 2, box_y + 16, size=18, color=COLOR_GOLD, align="center")
    TextRenderer.draw_text(surface, "Stage 1 concluído com sucesso!", INTERNAL_WIDTH // 2, box_y + 40, size=15, color=COLOR_WHITE, align="center")
    TextRenderer.draw_text(surface, "[ESC] Voltar ao Santuário  |  [R] Jogar Novamente", INTERNAL_WIDTH // 2, box_y + 68, size=15, color=COLOR_CYAN, align="center")
