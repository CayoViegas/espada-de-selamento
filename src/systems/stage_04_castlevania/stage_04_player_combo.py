"""
3-Hit Ground Sword Combo (Cut 1 -> Cut 2 -> Cut 3 Finisher) & Rolling Air Slash
state machine and hitbox generator for Stage 04 (Citadel of the Forgotten).
"""
import pygame
from src.core.constants import COLOR_CYAN, COLOR_GOLD
from src.shared.fx.effects import ParticleEmitter


COMBO_NONE = 0
COMBO_CUT_1 = 1
COMBO_CUT_2 = 2
COMBO_CUT_3 = 3
COMBO_AIR_SLASH = 4

CUT_1_DURATION = 0.15
CUT_2_DURATION = 0.16
CUT_3_DURATION = 0.24
AIR_SLASH_DURATION = 0.22

COMBO_WINDOW_DURATION = 0.28
COMBO_FINISHER_RECOVERY = 0.14
AIR_SLASH_COOLDOWN = 0.10

CUT_1_DAMAGE = 1
CUT_2_DAMAGE = 1
CUT_3_DAMAGE = 2
AIR_SLASH_DAMAGE = 1

CUT_1_SIZE = (34, 22)
CUT_2_SIZE = (38, 28)
CUT_3_SIZE = (48, 34)
AIR_SLASH_RADIUS = 22  # Circular spin hitbox (44x44) centered around the 16x26 hero
AIR_SLASH_SPIN_ROTATIONS = 2.0

COLOR_CUT_2 = (140, 240, 255)


def get_attack_damage(combo_step: int) -> int:
    """Returns sword damage for the active combo step."""
    if combo_step == COMBO_CUT_3:
        return CUT_3_DAMAGE
    if combo_step == COMBO_CUT_2:
        return CUT_2_DAMAGE
    if combo_step == COMBO_AIR_SLASH:
        return AIR_SLASH_DAMAGE
    if combo_step == COMBO_CUT_1:
        return CUT_1_DAMAGE
    return 0


def reset_combo_state(player) -> None:
    """Clears all active sword combo timers, queued inputs, and hitboxes."""
    player.combo_step = COMBO_NONE
    player.attack_timer = 0.0
    player.attack_duration = 0.0
    player.combo_window_timer = 0.0
    player.attack_recovery_timer = 0.0
    player.attack_queued = False
    player.last_ground_cut = COMBO_NONE
    player.sword_hitbox = None
    player.hit_targets_this_swing.clear()


def refresh_sword_hitbox(player) -> None:
    """Updates the active sword hitbox aligned with the player's position and facing."""
    if player.combo_step == COMBO_NONE:
        player.sword_hitbox = None
        return

    if player.combo_step == COMBO_AIR_SLASH:
        # 360-degree circular spin hitbox centered around the hero (Sonic / Rolling Slash)
        center_x = player.x
        center_y = player.y - player.HEIGHT * 0.5
        r = AIR_SLASH_RADIUS
        player.sword_hitbox = pygame.Rect(int(center_x - r), int(center_y - r), r * 2, r * 2)
        return

    if player.combo_step == COMBO_CUT_1:
        w, h = CUT_1_SIZE
        top_offset = -22
    elif player.combo_step == COMBO_CUT_2:
        w, h = CUT_2_SIZE
        top_offset = -30
    else:  # COMBO_CUT_3
        w, h = CUT_3_SIZE
        top_offset = -32

    if player.facing > 0:
        hb_x = int(player.x + 2)
    else:
        hb_x = int(player.x - 2 - w)
    hb_y = int(player.y + top_offset)
    player.sword_hitbox = pygame.Rect(hb_x, hb_y, w, h)


def start_next_attack(player, particles: ParticleEmitter) -> None:
    """Initiates the appropriate sword cut based on ground state and combo chain."""
    player.hit_targets_this_swing.clear()
    player.attack_queued = False

    if not player.is_grounded:
        player.combo_step = COMBO_AIR_SLASH
        player.attack_duration = AIR_SLASH_DURATION
        player.attack_timer = AIR_SLASH_DURATION
        spark_col = COLOR_CYAN
    else:
        # Determine next step in Cut 1 -> Cut 2 -> Cut 3 chain
        if player.last_ground_cut == COMBO_CUT_1 and player.combo_window_timer > 0:
            player.combo_step = COMBO_CUT_2
            player.attack_duration = CUT_2_DURATION
            player.attack_timer = CUT_2_DURATION
            spark_col = COLOR_CUT_2
            if not player.is_dashing:
                player.vx = player.facing * 55.0
        elif player.last_ground_cut == COMBO_CUT_2 and player.combo_window_timer > 0:
            player.combo_step = COMBO_CUT_3
            player.attack_duration = CUT_3_DURATION
            player.attack_timer = CUT_3_DURATION
            spark_col = COLOR_GOLD
            if not player.is_dashing:
                player.vx = player.facing * 110.0
        else:
            player.combo_step = COMBO_CUT_1
            player.attack_duration = CUT_1_DURATION
            player.attack_timer = CUT_1_DURATION
            spark_col = COLOR_CYAN
            if not player.is_dashing:
                player.vx = player.facing * 35.0

    refresh_sword_hitbox(player)
    if player.combo_step == COMBO_AIR_SLASH:
        particles.burst(player.x, player.y - player.HEIGHT * 0.5, count=10, color=spark_col, speed=115.0, size=2.5)
    else:
        slash_x = player.x + player.facing * 22
        slash_y = player.y - player.HEIGHT * 0.55
        spark_count = 12 if player.combo_step == COMBO_CUT_3 else 6
        particles.burst(slash_x, slash_y, count=spark_count, color=spark_col, speed=110.0, size=2.5)


def update_sword_combo(player, dt: float, attack_pressed: bool, particles: ParticleEmitter) -> None:
    """Manages the 3-step ground sword combo (Cut 1 -> Cut 2 -> Cut 3) and Air Slash."""
    if attack_pressed:
        if not player.is_attacking and player.attack_recovery_timer <= 0:
            start_next_attack(player, particles)
        elif player.is_attacking and player.combo_step in (COMBO_CUT_1, COMBO_CUT_2):
            # Buffer next combo cut seamlessly when X is pressed mid-swing!
            player.attack_queued = True

    if player.is_attacking:
        # Cancel rolling aerial spin cleanly upon touching the ground
        if player.combo_step == COMBO_AIR_SLASH and player.is_grounded:
            player.combo_step = COMBO_NONE
            player.sword_hitbox = None
            player.attack_timer = 0.0
            player.attack_queued = False
            return

        player.attack_timer -= dt
        refresh_sword_hitbox(player)

        if player.attack_timer <= 0:
            finished_step = player.combo_step
            player.combo_step = COMBO_NONE
            player.sword_hitbox = None

            if finished_step in (COMBO_CUT_1, COMBO_CUT_2):
                player.last_ground_cut = finished_step
                player.combo_window_timer = COMBO_WINDOW_DURATION
                if player.attack_queued and player.is_grounded:
                    player.attack_queued = False
                    start_next_attack(player, particles)
            elif finished_step == COMBO_CUT_3:
                player.last_ground_cut = COMBO_NONE
                player.combo_window_timer = 0.0
                player.attack_recovery_timer = COMBO_FINISHER_RECOVERY
                player.attack_queued = False
            elif finished_step == COMBO_AIR_SLASH:
                player.attack_recovery_timer = AIR_SLASH_COOLDOWN
                player.attack_queued = False
