"""
World and entity renderer for Stage 6 (Tower Pinnacle — Action Tower Defense):
- Starry twilight background & parallax distant peaks
- Central Pinnacle Tower, Sealing Crystal shrine & animated secret stone doors
- Swirling Void Portals
- Stone battlement walkway, 8 Runic Turret Slots & contextual build/upgrade/repair prompts
- Hero defender & directional Sealing Sword slash arc
- Sixth Cosmic Seal
"""
import math
import pygame
from src.core.constants import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_GREEN,
    COLOR_BLUE,
    COLOR_ORANGE,
    COLOR_PINK,
)
from src.entities.stage_06_tower_defense.stage_06_turrets import FixedTurret
from src.shared.ui.text_renderer import TextRenderer


def draw_background(surface: pygame.Surface, stage, cam_x: float, off_x: int, off_y: int):
    """Renders starry twilight sky and parallax mountain silhouettes behind the Tower Pinnacle."""
    surface.fill(stage.COLOR_SKY_TOP)
    pygame.draw.rect(surface, stage.COLOR_SKY_HORIZON, (0, 170, INTERNAL_WIDTH, INTERNAL_HEIGHT - 170))

    # Parallax twinkling stars (0.2x scroll)
    for idx, (sx, sy) in enumerate(stage.stars):
        px = int((sx - cam_x * 0.20) % INTERNAL_WIDTH)
        col = COLOR_WHITE if (idx + int(stage.anim_time * 3)) % 6 == 0 else (120, 130, 165)
        surface.set_at((px, sy), col)

    # Distant jagged peaks (0.35x scroll)
    peak_shift = int(cam_x * 0.35)
    peak_pts = [
        (0, INTERNAL_HEIGHT),
        (0 - peak_shift, 255),
        (160 - peak_shift, 196),
        (310 - peak_shift, 240),
        (490 - peak_shift, 182),
        (690 - peak_shift, 232),
        (890 - peak_shift, 190),
        (1140 - peak_shift, 246),
        (1260 - peak_shift, INTERNAL_HEIGHT),
    ]
    pygame.draw.polygon(surface, stage.COLOR_MOUNTAIN_FAR, peak_pts)


def draw_central_tower(surface: pygame.Surface, stage, cam_x: float, off_x: int, off_y: int):
    """Renders the Central Pinnacle Spire, Sealing Crystal core, and Sealed Stone Doors."""
    tx = int(stage.TOWER_X - cam_x + off_x)
    gy = int(stage.GROUND_Y + off_y)
    half_w = stage.TOWER_WIDTH // 2

    if tx + half_w < -20 or tx - half_w > INTERNAL_WIDTH + 20:
        return

    body_col = COLOR_WHITE if stage.tower_flash_timer > 0 else stage.COLOR_TOWER_STONE
    # Main stone tower shaft rising toward the sky
    tower_rect = pygame.Rect(tx - half_w, 42 + off_y, stage.TOWER_WIDTH, gy - (42 + off_y))
    pygame.draw.rect(surface, body_col, tower_rect)
    pygame.draw.rect(surface, stage.COLOR_TOWER_SHADOW, (tx - half_w, 42 + off_y, 14, tower_rect.height))
    pygame.draw.rect(surface, stage.COLOR_TOWER_SHADOW, (tx + half_w - 14, 42 + off_y, 14, tower_rect.height))
    pygame.draw.rect(surface, stage.COLOR_PARAPET_TRIM, tower_rect, width=2)

    # Upper stone cornice & battlements
    pygame.draw.rect(surface, stage.COLOR_PARAPET_TRIM, (tx - half_w - 6, 134 + off_y, stage.TOWER_WIDTH + 12, 8))
    for cx in range(tx - half_w - 4, tx + half_w + 4, 16):
        pygame.draw.rect(surface, stage.COLOR_TOWER_STONE, (cx, 124 + off_y, 10, 10))
        pygame.draw.rect(surface, stage.COLOR_PARAPET_TRIM, (cx, 124 + off_y, 10, 10), width=1)

    # Glowing Sealing Crystal Shrine hovering in the upper arch
    arch_y = 178 + off_y
    pygame.draw.ellipse(surface, (18, 20, 34), (tx - 20, arch_y - 26, 40, 52))
    pygame.draw.ellipse(surface, COLOR_GOLD, (tx - 20, arch_y - 26, 40, 52), width=2)
    bob = int(math.sin(stage.anim_time * 3.6) * 4)
    crystal_pts = [
        (tx, arch_y - 16 + bob),
        (tx + 9, arch_y + bob),
        (tx, arch_y + 16 + bob),
        (tx - 9, arch_y + bob),
    ]
    pygame.draw.polygon(surface, COLOR_CYAN, crystal_pts)
    pygame.draw.polygon(surface, COLOR_WHITE, crystal_pts, width=2)

    # Massive Tower Doors at ground level (slide open during Hidden Post-Victory Secret!)
    door_w, door_h = 46, 58
    door_rect = pygame.Rect(tx - door_w // 2, gy - door_h, door_w, door_h)

    if stage.doors_open:
        # Swirling secret orange-purple rift inside the opened Tower Interior!
        pygame.draw.rect(surface, (26, 12, 34), door_rect, border_top_left_radius=12, border_top_right_radius=12)
        pulse = int(math.sin(stage.anim_time * 6.0) * 3)
        rift_w = max(4, int((door_w - 10) * stage.door_open_progress))
        rift_rect = pygame.Rect(tx - rift_w // 2, door_rect.top + 8, rift_w, door_h - 10)
        pygame.draw.ellipse(surface, COLOR_PURPLE, rift_rect)
        pygame.draw.ellipse(surface, COLOR_ORANGE, rift_rect.inflate(-6, -8), width=2)
        if rift_w > 12:
            pygame.draw.ellipse(surface, COLOR_GOLD, (tx - 4 - pulse // 2, door_rect.centery - 6, 8 + pulse, 16))

        # Two sliding stone door leaves retracting outward
        leaf_w = max(0, int((door_w // 2) * (1.0 - stage.door_open_progress)))
        if leaf_w > 0:
            pygame.draw.rect(surface, stage.COLOR_TOWER_DOOR, (door_rect.left, door_rect.top, leaf_w, door_h))
            pygame.draw.rect(surface, stage.COLOR_TOWER_DOOR, (door_rect.right - leaf_w, door_rect.top, leaf_w, door_h))

        pygame.draw.rect(surface, COLOR_ORANGE, door_rect, width=2, border_top_left_radius=12, border_top_right_radius=12)

        # Show entry prompt when Hero walks up to the opened Tower Doors
        if stage.door_open_progress >= 0.85 and abs(stage.player_x - stage.TOWER_X) <= stage.DOOR_INTERACT_RADIUS:
            pill_w = 216
            pill_x = max(8, min(INTERNAL_WIDTH - pill_w - 8, tx - pill_w // 2))
            TextRenderer.draw_panel(
                surface,
                pygame.Rect(pill_x, gy - 84, pill_w, 22),
                bg_color=(20, 12, 28),
                border_color=COLOR_ORANGE,
                border_width=2,
            )
            TextRenderer.draw_text(
                surface,
                "[E / ENTER] Entrar na Torre",
                pill_x + pill_w // 2,
                gy - 79,
                size=14,
                color=COLOR_GOLD,
                align="center",
            )
    else:
        pygame.draw.rect(surface, stage.COLOR_TOWER_DOOR, door_rect, border_top_left_radius=12, border_top_right_radius=12)
        pygame.draw.rect(surface, stage.COLOR_PARAPET_TRIM, door_rect, width=2, border_top_left_radius=12, border_top_right_radius=12)
        # Vertical center seam & subtle ancient rune seal on locked doors
        pygame.draw.line(surface, (62, 58, 80), (tx, door_rect.top + 4), (tx, door_rect.bottom), 2)
        pygame.draw.circle(surface, (82, 72, 106), (tx, door_rect.centery + 2), 8, width=1)


def draw_portal(surface: pygame.Surface, stage, world_x: float, cam_x: float, off_x: int, off_y: int):
    """Renders a swirling Etherian-style Void Portal on the left or right flank."""
    px = int(world_x - cam_x + off_x)
    gy = int(stage.GROUND_Y + off_y)
    if px < -40 or px > INTERNAL_WIDTH + 40:
        return

    cy = gy - 36
    pulse = int(math.sin(stage.anim_time * 4.5) * 3)
    aura = pygame.Surface((52, 76), pygame.SRCALPHA)
    pygame.draw.ellipse(aura, (150, 40, 210, 95), (2, 2, 48, 72))
    surface.blit(aura, (px - 26, cy - 38))

    pygame.draw.ellipse(surface, (46, 16, 74), (px - 16, cy - 30 - pulse // 2, 32, 60 + pulse))
    pygame.draw.ellipse(surface, COLOR_PURPLE, (px - 16, cy - 30 - pulse // 2, 32, 60 + pulse), width=3)
    pygame.draw.ellipse(surface, COLOR_PINK, (px - 9, cy - 20, 18, 40), width=2)
    pygame.draw.ellipse(surface, COLOR_WHITE, (px - 4, cy - 10, 8, 20))


def draw_battlement_and_slots(surface: pygame.Surface, stage, cam_x: float, off_x: int, off_y: int):
    """Renders the stone battlement walkway and all 8 Runic Turret Slots."""
    gy = int(stage.GROUND_Y + off_y)
    # Main floor slab
    pygame.draw.rect(surface, stage.COLOR_PARAPET_STONE, (0, gy, INTERNAL_WIDTH, INTERNAL_HEIGHT - gy))
    pygame.draw.line(surface, stage.COLOR_PARAPET_TRIM, (0, gy), (INTERNAL_WIDTH, gy), 3)

    # Repeating stone brick seams & low parapet crenellations
    brick_step = 40
    start_x = -(int(cam_x) % brick_step)
    for bx in range(start_x - brick_step, INTERNAL_WIDTH + brick_step, brick_step):
        pygame.draw.line(surface, stage.COLOR_PARAPET_DARK, (bx + off_x, gy + 3), (bx + off_x, INTERNAL_HEIGHT), 2)
        pygame.draw.rect(surface, stage.COLOR_PARAPET_DARK, (bx + 6 + off_x, gy + 12, 26, 14), width=1)

    # Draw 8 Runic Turret Slots carved into the walkway
    for slot in stage.slots:
        sx = int(slot.x - cam_x + off_x)
        if sx < -32 or sx > INTERNAL_WIDTH + 32:
            continue
        is_active = (slot is stage.active_slot)
        pad_col = COLOR_GOLD if is_active else COLOR_CYAN
        pygame.draw.rect(surface, (28, 34, 52), (sx - 18, gy - 3, 36, 7), border_radius=2)
        pygame.draw.rect(surface, pad_col, (sx - 18, gy - 3, 36, 7), width=2 if is_active else 1, border_radius=2)

        # Contextual Build / Upgrade / Repair Prompt when the Hero stands near a Runic Slot
        if is_active:
            turret = slot.turret
            if turret is None or not turret.is_alive:
                glow = pygame.Surface((34, 24), pygame.SRCALPHA)
                alpha = int(75 + math.sin(stage.anim_time * 7.0) * 30)
                glow.fill((*COLOR_GOLD, alpha))
                surface.blit(glow, (sx - 17, gy - 26))
                can_afford = stage.fragments >= FixedTurret.BUILD_COST
                prompt = f"[1/E] Torreta Nv.1 ({FixedTurret.BUILD_COST})"
                p_col = COLOR_GOLD if can_afford else COLOR_RED
                py_box = gy - 54
            else:
                upg_cost = turret.get_upgrade_cost()
                if upg_cost is not None:
                    can_afford = stage.fragments >= upg_cost
                    prompt = f"[1/E] Evoluir Nv.{turret.level + 1} ({upg_cost})"
                    p_col = COLOR_GOLD if can_afford else COLOR_RED
                elif turret.hp < turret.max_hp:
                    can_afford = stage.fragments >= FixedTurret.REPAIR_COST
                    prompt = f"[1/E] Reparar ({FixedTurret.REPAIR_COST})"
                    p_col = COLOR_GREEN if can_afford else COLOR_RED
                else:
                    prompt = "Torreta Nv.3 (MÁX)"
                    p_col = COLOR_CYAN
                py_box = gy - 64

            pill_w = 152
            pill_x = max(8, min(INTERNAL_WIDTH - pill_w - 8, sx - pill_w // 2))
            TextRenderer.draw_panel(
                surface,
                pygame.Rect(pill_x, py_box, pill_w, 20),
                bg_color=(14, 18, 28),
                border_color=p_col,
                border_width=1,
            )
            TextRenderer.draw_text(surface, prompt, pill_x + pill_w // 2, py_box + 4, size=14, color=p_col, align="center")


def draw_player(surface: pygame.Surface, stage, cam_x: float, off_x: int, off_y: int):
    """Renders the Hero defender and directional Sealing Sword slash arc."""
    if stage.hero_invuln_timer > 0 and int(pygame.time.get_ticks() / 65) % 2 == 1:
        return

    px = int(stage.player_x - cam_x + off_x)
    py = int(stage.player_y + off_y)

    # Ground shadow
    shadow = pygame.Surface((22, 6), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 110), (0, 0, 22, 6))
    surface.blit(shadow, (px - 11, int(stage.GROUND_Y + off_y) - 2))

    # Hero body, cloak & head
    pygame.draw.rect(surface, COLOR_BLUE, (px - 6, py - 18, 12, 16), border_radius=3)
    pygame.draw.rect(surface, COLOR_CYAN, (px - 6, py - 18, 12, 5), border_radius=2)
    pygame.draw.circle(surface, (235, 200, 165), (px, py - 23), 5)
    pygame.draw.circle(surface, COLOR_WHITE, (px + stage.facing * 2, py - 23), 1)

    # Held Sealing Sword or Active Slash Arc
    if stage.is_attacking:
        hb = stage.get_sword_hitbox()
        if hb is not None:
            sx = int(hb.left - cam_x + off_x)
            sy = int(hb.top + off_y)
            arc_surf = pygame.Surface((hb.width, hb.height), pygame.SRCALPHA)
            if stage.facing >= 0:
                pygame.draw.arc(arc_surf, (*COLOR_CYAN, 220), (-hb.width // 2, 0, int(hb.width * 1.45), hb.height), -1.1, 1.1, 7)
                pygame.draw.arc(arc_surf, (*COLOR_WHITE, 245), (-hb.width // 2 + 2, 2, int(hb.width * 1.4), hb.height - 4), -0.95, 0.95, 3)
            else:
                pygame.draw.arc(arc_surf, (*COLOR_CYAN, 220), (0, 0, int(hb.width * 1.45), hb.height), math.pi - 1.1, math.pi + 1.1, 7)
                pygame.draw.arc(arc_surf, (*COLOR_WHITE, 245), (2, 2, int(hb.width * 1.4), hb.height - 4), math.pi - 0.95, math.pi + 0.95, 3)
            surface.blit(arc_surf, (sx, sy))
    else:
        sword_tip_x = px + stage.facing * 14
        pygame.draw.line(surface, COLOR_GOLD, (px + stage.facing * 4, py - 12), (sword_tip_x, py - 22), 2)


def draw_sixth_seal(surface: pygame.Surface, stage, cam_x: float, off_x: int, off_y: int):
    """Renders the radiant Sixth Cosmic Seal floating in front of the Central Tower."""
    bob = math.sin(stage.anim_time * 4.2) * 5.0
    sx = int(stage.TOWER_X - cam_x + off_x)
    sy = int(stage.seal_y + bob + off_y)
    if sx < -40 or sx > INTERNAL_WIDTH + 40:
        return

    halo = pygame.Surface((64, 64), pygame.SRCALPHA)
    alpha = int(115 + math.sin(stage.anim_time * 5.5) * 40)
    pygame.draw.circle(halo, (165, 110, 255, alpha // 2), (32, 32), 28)
    pygame.draw.circle(halo, (255, 220, 95, alpha), (32, 32), 18)
    surface.blit(halo, (sx - 32, sy - 32))

    # 6 Orbiting cosmic light motes (signifying the Sixth Seal!)
    for i in range(stage.SEAL_ORBIT_COUNT):
        ang = stage.anim_time * 3.1 + i * (2.0 * math.pi / stage.SEAL_ORBIT_COUNT)
        mx = sx + int(math.cos(ang) * 21)
        my = sy + int(math.sin(ang) * 11)
        pygame.draw.circle(surface, COLOR_GOLD if i % 2 == 0 else COLOR_CYAN, (mx, my), 2)

    pygame.draw.circle(surface, COLOR_GOLD, (sx, sy), 13, width=2)
    pygame.draw.circle(surface, COLOR_PURPLE, (sx, sy), 9)
    hex_pts = [
        (sx, sy - 7),
        (sx + 6, sy - 3),
        (sx + 6, sy + 3),
        (sx, sy + 7),
        (sx - 6, sy + 3),
        (sx - 6, sy - 3),
    ]
    pygame.draw.polygon(surface, COLOR_CYAN, hex_pts)
    pygame.draw.circle(surface, COLOR_WHITE, (sx, sy), 3)

    pill_w = 216
    pill_x = max(8, min(INTERNAL_WIDTH - pill_w - 8, sx - pill_w // 2))
    TextRenderer.draw_panel(
        surface,
        pygame.Rect(pill_x, sy - 42, pill_w, 20),
        bg_color=(16, 14, 28),
        border_color=COLOR_GOLD,
        border_width=1,
    )
    TextRenderer.draw_text(
        surface,
        "6o SELO COSMICO (TOQUE!)",
        pill_x + pill_w // 2,
        sy - 38,
        size=14,
        color=COLOR_GOLD,
        align="center",
    )
