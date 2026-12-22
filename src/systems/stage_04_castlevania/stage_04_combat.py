"""
World combat, candles, projectiles, Boss duel resolution, secret wall/portal,
Double Jump relic drop/pickup, spikes, and Fourth Cosmic Seal logic for Stage 04.
"""
import math
import random
import pygame
from src.core.constants import (
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_RED,
    COLOR_PURPLE,
    COLOR_CYAN,
    COLOR_LIGHT_GRAY,
    COLOR_GREEN,
    COLOR_ORANGE,
    COLOR_PINK,
)
from src.entities.stage_04_castlevania.stage_04_boss import CitadelWarden
from src.entities.stage_04_castlevania.stage_04_enemies import BaseCitadelEnemy
from src.entities.stage_04_castlevania.stage_04_pickups import (
    CitadelProjectile,
    DoubleJumpPickup,
    FloatingPopup,
    HeartPickup,
)
from src.entities.stage_04_castlevania.stage_04_player import CitadelPlayer
from src.systems.stage_04_castlevania.stage_04_citadel_map import (
    TILE_EMPTY,
    TILE_SIZE,
    CitadelLevelData,
)


def roll_random_relic_host(level: CitadelLevelData) -> tuple[str, int]:
    """Randomly hides the single unique Double Jump Relic inside one Citadel candle or enemy."""
    sc1, sr1, sc2, sr2 = level.secret_alcove_bounds
    candidates: list[tuple[str, int]] = []

    # Include all main-map breakable candles (excluding the secret-wall alcove candle)
    for idx, (cx, cy) in enumerate(level.candle_spawns):
        tc, tr = int(cx // TILE_SIZE), int((cy - 1) // TILE_SIZE)
        if not (sc1 <= tc <= sc2 and sr1 <= tr <= sr2):
            candidates.append(("candle", idx))

    # Include all Citadel enemies (SkeletonKnights, MedusaWisps, BoneTurrets)
    total_enemies = (
        len(level.knight_spawns)
        + len(level.wisp_spawns)
        + len(level.turret_spawns)
    )
    for idx in range(total_enemies):
        candidates.append(("enemy", idx))

    return random.choice(candidates)


def damage_player(stage, amount: int) -> None:
    """Applies damage to the hero with invulnerability frames and Game Over check."""
    stage.player_hp = max(0, stage.player_hp - amount)
    stage.invulnerable_timer = stage.PLAYER_INVULN_TIME
    stage.shake.trigger(duration=0.22, magnitude=5.0)
    stage.particles.burst(stage.player.x, stage.player.y - 14, count=16, color=COLOR_RED, speed=130.0, size=3.0)
    stage.popups.append(FloatingPopup(stage.player.x, stage.player.y - 32, f"-{amount}", COLOR_RED, 0.6, 0.6))

    if stage.player_hp <= 0:
        stage.is_dead = True


def update_hazards(stage) -> None:
    """Checks collision against castle spikes and applies damage + recovery hop."""
    if stage.invulnerable_timer > 0:
        return

    player_rect = stage.player.get_rect()
    for spike in stage.level.spikes:
        if player_rect.colliderect(spike):
            damage_player(stage, 1)
            if not stage.is_dead:
                stage.player.vy = stage.SPIKE_KNOCKBACK_VY
                stage.player.is_grounded = False
                stage.player.is_dashing = False
            break


def check_boss_trigger(stage) -> None:
    """Slams the iron portcullis gate shut and launches the 1v1 Boss intro upon entering the chamber."""
    if stage.boss_defeated or stage.boss.state != CitadelWarden.STATE_DORMANT:
        return

    if stage.player.get_rect().colliderect(stage.level.boss_trigger_rect):
        stage.boss_gate_locked = True
        stage.in_boss_chamber = True
        stage.projectiles.clear()
        stage.player.vx = 0.0
        stage.player.is_dashing = False

        # Portcullis slam impact FX
        stage.shake.trigger(duration=0.28, magnitude=6.0)
        gate = stage.level.boss_gate_rect
        for gy in range(gate.top + 12, gate.bottom, 24):
            stage.particles.burst(gate.centerx, gy, count=6, color=COLOR_RED, speed=85.0, size=2.5)
            stage.particles.burst(gate.centerx, gy, count=4, color=COLOR_GOLD, speed=65.0, size=2.0)

        stage.boss.start_intro()
        stage.trigger_banner("A CÂMARA SE TRANCOU — GUARDIÃO DA CIDADELA!", COLOR_RED, duration=2.2)


def on_boss_defeated(stage, bx: float, by: float) -> None:
    """Handles Boss defeat: explodes crimson/gold particles, unlocks gate, and reveals Fourth Seal."""
    stage.boss_defeated = True
    stage.boss_gate_locked = False
    stage.particles.burst(bx, by, count=42, color=COLOR_RED, speed=210.0, size=4.0)
    stage.particles.burst(bx, by, count=30, color=COLOR_GOLD, speed=175.0, size=3.5)
    stage.particles.burst(bx, by, count=18, color=COLOR_WHITE, speed=140.0, size=3.0)
    stage.trigger_banner("★ GUARDIÃO VENCIDO! COLETE O 4º SELO CÓSMICO! ★", COLOR_GOLD, duration=3.0)


def update_boss_combat(stage, dt: float) -> None:
    """Updates the Crimson Warden AI and resolves sword strikes, wave slicing, and damage."""
    if not stage.boss.is_active_fight:
        return

    stage.boss.update(dt, stage.player.x, stage.player.y, stage.shake, stage.particles)

    player_rect = stage.player.get_rect()
    sword_hb = stage.player.sword_hitbox if stage.player.is_attacking else None
    is_finisher = (stage.player.combo_step == CitadelPlayer.COMBO_CUT_3)

    # 1. Hero Sword vs Crimson Warden
    boss_rect = stage.boss.get_rect()
    if sword_hb is not None:
        boss_id = id(stage.boss)
        if boss_id not in stage.player.hit_targets_this_swing and sword_hb.colliderect(boss_rect):
            stage.player.hit_targets_this_swing.add(boss_id)
            damage = stage.player.current_attack_damage
            is_lethal = stage.boss.take_damage(damage)

            stage.hitstop = stage.HITSTOP_FINISHER if (is_finisher or is_lethal) else stage.HITSTOP_NORMAL
            stage.shake.trigger(
                duration=0.45 if is_lethal else (0.16 if is_finisher else 0.09),
                magnitude=7.0 if is_lethal else (4.5 if is_finisher else 2.5),
            )
            hit_col = COLOR_GOLD if is_finisher else COLOR_CYAN
            stage.particles.burst(boss_rect.centerx, boss_rect.centery, count=16 if is_finisher else 9, color=hit_col, speed=150.0, size=3.0)
            pop_text = f"-{damage} FINALIZADOR!" if is_finisher else f"-{damage}"
            stage.popups.append(FloatingPopup(boss_rect.centerx, boss_rect.top - 10, pop_text, hit_col, 0.65, 0.65))

            if is_lethal:
                on_boss_defeated(stage, boss_rect.centerx, boss_rect.centery)
                return

    # 2. Hero Sword vs Boss Crescent Energy Blades (and Hazard Wave Contact on Hero)
    for wave in stage.boss.waves:
        if wave.is_destroyed:
            continue
        wave_rect = wave.get_rect()

        if sword_hb is not None and wave.can_be_sliced and sword_hb.colliderect(wave_rect):
            wave.is_destroyed = True
            stage.particles.burst(wave.x, wave.y, count=12, color=COLOR_CYAN, speed=120.0, size=2.5)
            stage.popups.append(FloatingPopup(wave.x, wave.y - 14, "CORTADO!", COLOR_CYAN, 0.45, 0.45))
            continue

        if stage.invulnerable_timer <= 0 and player_rect.colliderect(wave_rect):
            wave.is_destroyed = True
            damage_player(stage, 1)
            if not stage.is_dead:
                stage.player.vy = -195.0
                stage.player.is_grounded = False
                stage.player.is_dashing = False
            return

    # 3. Boss Body & Active Greatsword Cleave Contact on Hero
    boss_hit = player_rect.colliderect(boss_rect)
    if not boss_hit and stage.boss.active_sword_hitbox is not None:
        boss_hit = player_rect.colliderect(stage.boss.active_sword_hitbox)

    if boss_hit and stage.invulnerable_timer <= 0:
        damage_player(stage, 1)
        if not stage.is_dead:
            stage.player.vy = -210.0
            stage.player.is_grounded = False
            stage.player.is_dashing = False


def shatter_secret_wall(stage) -> None:
    """Destroys the cracked stone tiles, reveals the secret alcove on the mini-map, and celebrates."""
    stage.secret_wall_broken = True
    for tc, tr in stage.level.secret_wall_tiles:
        stage.level.grid[tr][tc] = TILE_EMPTY

    # Rebuild mini-map so the newly uncovered secret chamber lights up in purple!
    stage.rebuild_minimap()

    wall = stage.level.secret_wall_rect
    stage.shake.trigger(duration=0.28, magnitude=5.5)
    for wy in range(wall.top + 10, wall.bottom, 22):
        stage.particles.burst(wall.centerx, wy, count=10, color=COLOR_LIGHT_GRAY, speed=135.0, size=3.5)
        stage.particles.burst(wall.centerx, wy, count=6, color=COLOR_PURPLE, speed=110.0, size=3.0)
    stage.trigger_banner("★ PAREDE SECRETA QUEBRADA! CÂMARA OCULTA REVELADA! ★", COLOR_PURPLE, duration=2.6)


def update_secret_wall_and_portal(stage, dt: float) -> None:
    """Handles sword damage against the cracked Castlevania wall and Secret 1 Lobby warp portal."""
    if not stage.secret_wall_broken:
        if stage.player.is_attacking and stage.player.sword_hitbox:
            wall_id = id(stage.level.secret_wall_rect)
            if wall_id not in stage.player.hit_targets_this_swing:
                if stage.player.sword_hitbox.colliderect(stage.level.secret_wall_rect):
                    stage.player.hit_targets_this_swing.add(wall_id)
                    damage = stage.player.current_attack_damage
                    stage.secret_wall_hp = max(0, stage.secret_wall_hp - damage)
                    stage.secret_wall_flash = 0.14
                    stage.hitstop = stage.HITSTOP_NORMAL
                    stage.shake.trigger(duration=0.14, magnitude=3.5)

                    wx = float(stage.level.secret_wall_rect.centerx)
                    wy = float(stage.level.secret_wall_rect.centery)
                    stage.particles.burst(wx, wy, count=14, color=COLOR_LIGHT_GRAY, speed=110.0, size=3.0)
                    stage.particles.burst(wx, wy, count=6, color=COLOR_PURPLE, speed=80.0, size=2.5)

                    if stage.secret_wall_hp <= 0:
                        shatter_secret_wall(stage)
                    else:
                        stage.popups.append(FloatingPopup(wx, wy - 16, "RACHADURA!", COLOR_PURPLE, 0.55, 0.55))
    else:
        # Ambient mystical particles from the revealed Secret Rift Portal
        portal = stage.level.secret_portal_rect
        if random.random() < 0.20:
            stage.particles.burst(
                portal.centerx + random.uniform(-10, 10),
                portal.centery + random.uniform(-18, 18),
                count=1,
                color=COLOR_PURPLE if random.random() < 0.6 else COLOR_GOLD,
                speed=28.0,
                size=2.0,
            )

        if stage.player.get_rect().colliderect(portal):
            pressed = stage.input_manager.just_pressed_keys
            enter_portal = (
                pygame.K_UP in pressed
                or pygame.K_e in pressed
                or pygame.K_RETURN in pressed
            )
            if enter_portal:
                stage.game_state.flags["stage_04_secret_warp"] = True
                stage.game_state.flags["secret_01_unlocked"] = True
                if stage.scene_manager is not None:
                    stage.scene_manager.switch_to("lobby")


def update_fourth_seal(stage, dt: float) -> None:
    """Animates the floating Fourth Cosmic Seal and handles victory collection after Boss defeat."""
    if not stage.boss_defeated or stage.seal_collected:
        return

    sx, sy = stage.level.fourth_seal_pos
    if random.random() < 0.22:
        col = random.choice([COLOR_GOLD, COLOR_RED, COLOR_CYAN])
        stage.particles.burst(sx + random.uniform(-10, 10), sy + random.uniform(-10, 10), count=1, color=col, speed=32.0, size=2.0)

    dist = math.hypot(stage.player.x - sx, (stage.player.y - 13.0) - sy)
    if dist < stage.SEAL_PICKUP_RADIUS:
        stage.seal_collected = True
        stage.game_state.collect_seal("stage_04")
        stage.shake.trigger(duration=0.36, magnitude=5.5)
        stage.particles.burst(sx, sy, count=36, color=COLOR_GOLD, speed=175.0, size=4.0)
        stage.particles.burst(sx, sy, count=24, color=COLOR_RED, speed=145.0, size=3.5)
        stage.particles.burst(sx, sy, count=18, color=COLOR_CYAN, speed=120.0, size=3.0)


def update_double_jump_relic(stage, dt: float) -> None:
    """Updates the dropped Double Jump Relic pickup and unlocks Double Jump upon touch."""
    if stage.double_jump_collected or stage.double_jump_pickup is None:
        return

    pickup = stage.double_jump_pickup
    pickup.update(dt, stage.level.solids, stage.level.one_way_platforms, stage.level.spikes)

    if random.random() < 0.28:
        col = COLOR_CYAN if random.random() < 0.65 else COLOR_GOLD
        stage.particles.burst(pickup.x + random.uniform(-8, 8), pickup.y - 10 + random.uniform(-8, 8), count=1, color=col, speed=30.0, size=2.0)

    if stage.player.get_rect().colliderect(pickup.get_rect()):
        pickup.is_collected = True
        stage.double_jump_pickup = None
        stage.double_jump_collected = True
        stage.player.has_double_jump = True
        stage.player.air_jumps_remaining = 1
        stage.player.jump_buffer_timer = 0.0
        stage.hitstop = stage.HITSTOP_FINISHER
        stage.shake.trigger(duration=0.28, magnitude=4.5)
        stage.particles.burst(pickup.x, pickup.y - 10, count=28, color=COLOR_CYAN, speed=165.0, size=3.5)
        stage.particles.burst(pickup.x, pickup.y - 10, count=18, color=COLOR_GOLD, speed=135.0, size=3.0)
        stage.popups.append(FloatingPopup(pickup.x, pickup.y - 24, "★ PULO DUPLO! ★", COLOR_CYAN, 1.1, 1.1))
        stage.trigger_banner("★ UPGRADE OBTIDO: PULO DUPLO! (APERTE Z NO AR) ★", COLOR_CYAN, duration=3.0)


def update_combat_targets(stage, dt: float) -> None:
    """Updates enemies, candles, projectiles, hearts, and resolves sword & contact collisions."""
    player_rect = stage.player.get_rect()
    sword_hb = stage.player.sword_hitbox if stage.player.is_attacking else None
    is_finisher = (stage.player.combo_step == CitadelPlayer.COMBO_CUT_3)

    # 1. Training Dummies (Boss Chamber placeholder)
    for dummy in stage.dummies:
        dummy.update(dt)
        if sword_hb is not None:
            dummy_id = id(dummy)
            if dummy_id not in stage.player.hit_targets_this_swing and sword_hb.colliderect(dummy.get_rect()):
                stage.player.hit_targets_this_swing.add(dummy_id)
                damage = stage.player.current_attack_damage
                dummy.on_hit(damage, stage.player.facing, is_finisher)
                stage.hitstop = stage.HITSTOP_FINISHER if is_finisher else stage.HITSTOP_NORMAL
                stage.shake.trigger(duration=0.16 if is_finisher else 0.08, magnitude=4.5 if is_finisher else 2.2)
                hit_col = COLOR_GOLD if is_finisher else COLOR_CYAN
                stage.particles.burst(dummy.x, dummy.ground_y - 20, count=18 if is_finisher else 9, color=hit_col, speed=150.0, size=3.0)
                pop_text = f"-{damage} FINALIZADOR!" if is_finisher else f"-{damage}"
                stage.popups.append(FloatingPopup(dummy.x, dummy.ground_y - 38, pop_text, hit_col, 0.65, 0.65))

    # 2. Breakable Castlevania Gothic Candles -> Drop HeartPickups (or the hidden Double Jump Relic!)
    for c_idx, candle in enumerate(stage.candles):
        if candle.is_broken:
            continue
        candle.update(dt)
        if sword_hb is not None and sword_hb.colliderect(candle.get_rect()):
            candle.is_broken = True
            stage.particles.burst(candle.x, candle.y - 16, count=12, color=COLOR_ORANGE, speed=95.0, size=2.5)
            stage.particles.burst(candle.x, candle.y - 16, count=8, color=COLOR_GOLD, speed=75.0, size=2.0)
            if (
                not stage.double_jump_collected
                and stage.double_jump_pickup is None
                and stage.relic_host_kind == "candle"
                and c_idx == stage.relic_host_index
            ):
                stage.double_jump_pickup = DoubleJumpPickup(candle.x, candle.y - 10)
                stage.particles.burst(candle.x, candle.y - 16, count=18, color=COLOR_CYAN, speed=130.0, size=3.0)
                stage.popups.append(FloatingPopup(candle.x, candle.y - 32, "★ RELÍQUIA! ★", COLOR_CYAN, 0.95, 0.95))
            else:
                stage.hearts.append(HeartPickup(candle.x, candle.y - 10))

    # 3. Citadel Enemies (SkeletonKnight, MedusaWisp, BoneTurret)
    for e_idx, enemy in enumerate(stage.enemies):
        if enemy.is_dead:
            continue

        enemy.update(
            dt,
            stage.player.x,
            stage.player.y,
            stage.level.solids,
            stage.level.one_way_platforms,
            stage.level.spikes,
            stage.projectiles,
            stage.particles,
        )

        enemy_rect = enemy.get_rect()

        # Check Player Sword Strike on Enemy
        if sword_hb is not None:
            enemy_id = id(enemy)
            if enemy_id not in stage.player.hit_targets_this_swing and sword_hb.colliderect(enemy_rect):
                stage.player.hit_targets_this_swing.add(enemy_id)
                damage = stage.player.current_attack_damage
                hit_dir = 1 if enemy.x >= stage.player.x else -1
                is_lethal = enemy.take_damage(damage, hit_dir, is_finisher)

                stage.hitstop = stage.HITSTOP_FINISHER if (is_finisher or is_lethal) else stage.HITSTOP_NORMAL
                stage.shake.trigger(
                    duration=0.16 if (is_finisher or is_lethal) else 0.08,
                    magnitude=4.2 if (is_finisher or is_lethal) else 2.2,
                )
                hit_col = COLOR_GOLD if is_finisher else COLOR_CYAN
                stage.particles.burst(
                    enemy_rect.centerx,
                    enemy_rect.centery,
                    count=20 if is_lethal else (14 if is_finisher else 8),
                    color=COLOR_ORANGE if is_lethal else hit_col,
                    speed=155.0 if is_lethal else 120.0,
                    size=3.0,
                )
                pop_text = f"-{damage}!" if is_finisher else f"-{damage}"
                stage.popups.append(FloatingPopup(enemy_rect.centerx, enemy_rect.top - 8, pop_text, hit_col, 0.60, 0.60))

                if is_lethal:
                    if (
                        not stage.double_jump_collected
                        and stage.double_jump_pickup is None
                        and stage.relic_host_kind == "enemy"
                        and e_idx == stage.relic_host_index
                    ):
                        stage.double_jump_pickup = DoubleJumpPickup(float(enemy_rect.centerx), float(enemy_rect.centery))
                        stage.particles.burst(enemy_rect.centerx, enemy_rect.centery, count=20, color=COLOR_CYAN, speed=140.0, size=3.0)
                        stage.popups.append(FloatingPopup(enemy_rect.centerx, enemy_rect.top - 22, "★ RELÍQUIA! ★", COLOR_CYAN, 0.95, 0.95))
                    elif random.random() < BaseCitadelEnemy.HEART_DROP_CHANCE:
                        stage.hearts.append(HeartPickup(float(enemy_rect.centerx), float(enemy_rect.centery)))
                    continue

        # Check Enemy Contact Damage on Player
        if stage.invulnerable_timer <= 0 and player_rect.colliderect(enemy_rect):
            damage_player(stage, 1)
            if not stage.is_dead:
                stage.player.vy = -190.0
                stage.player.is_grounded = False
                stage.player.is_dashing = False

    # 4. Enemy Projectiles (Can be sliced away with the sword!)
    active_projectiles: list[CitadelProjectile] = []
    for proj in stage.projectiles:
        if not proj.update(dt, stage.level.solids):
            continue

        proj_rect = proj.get_rect()
        if sword_hb is not None and sword_hb.colliderect(proj_rect):
            proj.is_destroyed = True
            stage.particles.burst(proj.x, proj.y, count=10, color=COLOR_CYAN, speed=110.0, size=2.5)
            stage.popups.append(FloatingPopup(proj.x, proj.y - 12, "CORTADO!", COLOR_CYAN, 0.45, 0.45))
            continue

        if stage.invulnerable_timer <= 0 and player_rect.colliderect(proj_rect):
            proj.is_destroyed = True
            damage_player(stage, 1)
            continue

        active_projectiles.append(proj)
    stage.projectiles = active_projectiles

    # 5. Collectible Healing HeartPickups
    active_hearts: list[HeartPickup] = []
    for heart in stage.hearts:
        if not heart.update(dt, stage.level.solids, stage.level.one_way_platforms):
            continue

        if player_rect.colliderect(heart.get_rect()):
            heart.is_collected = True
            if stage.player_hp < stage.PLAYER_MAX_HP:
                stage.player_hp = min(stage.PLAYER_MAX_HP, stage.player_hp + 1)
                stage.popups.append(FloatingPopup(heart.x, heart.y - 16, "+1 HP", COLOR_GREEN, 0.70, 0.70))
            else:
                stage.popups.append(FloatingPopup(heart.x, heart.y - 16, "HP CHEIO", COLOR_PINK, 0.55, 0.55))
            stage.particles.burst(heart.x, heart.y - 8, count=10, color=COLOR_PINK, speed=75.0, size=2.5)
            continue

        active_hearts.append(heart)
    stage.hearts = active_hearts
