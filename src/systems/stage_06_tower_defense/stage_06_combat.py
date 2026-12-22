"""
Combat, economy/shop, wave resolution, drops, 6th Seal, and secret tower doors system
for Stage 6 (Tower Pinnacle — Action Tower Defense).
"""
import math
import random
import pygame
from src.core.constants import (
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_GREEN,
    COLOR_LIGHT_GRAY,
    COLOR_ORANGE,
    COLOR_PINK,
    COLOR_PURPLE,
    COLOR_RED,
)
from src.entities.stage_06_tower_defense.stage_06_drones import FlyingSword
from src.entities.stage_06_tower_defense.stage_06_drops import FloatingCallout, FragmentDrop
from src.entities.stage_06_tower_defense.stage_06_enemies import EnemyBolt, TowerEnemy
from src.entities.stage_06_tower_defense.stage_06_turrets import FixedTurret, RunicSlot, TurretShot
from src.systems.stage_06_tower_defense.stage_06_wave_director import WaveDirector


def trigger_wave_banner(stage, text: str, color: tuple[int, int, int]):
    stage.wave_banner_text = text
    stage.wave_banner_color = color
    stage.wave_banner_timer = stage.WAVE_BANNER_DURATION


def update_active_slot(stage):
    """Identifies the closest Runic Turret Slot within interaction range of the Hero."""
    best_slot: RunicSlot | None = None
    best_dist = stage.SLOT_INTERACT_RADIUS
    for slot in stage.slots:
        dist = abs(stage.player_x - slot.x)
        if dist <= best_dist:
            best_dist = dist
            best_slot = slot
    stage.active_slot = best_slot


def interact_with_slot(stage, slot: RunicSlot):
    """Builds, upgrades, or repairs a FixedTurret on the given RunicSlot using Fragments."""
    turret = slot.turret
    if turret is None or not turret.is_alive:
        cost = FixedTurret.BUILD_COST
        if stage.fragments < cost:
            stage.callouts.append(FloatingCallout(slot.x, stage.GROUND_Y - 40, f"PRECISA {cost}◆!", COLOR_RED, 0.75))
            return
        stage.fragments -= cost
        slot.turret = FixedTurret(slot.x, stage.GROUND_Y, slot.side, level=1)
        stage.particles.burst(slot.x, stage.GROUND_Y - 16, count=18, color=COLOR_CYAN, speed=110.0, size=2.5)
        stage.callouts.append(FloatingCallout(slot.x, stage.GROUND_Y - 46, "TORRETA NV.1 CONSTRUÍDA!", COLOR_CYAN, 0.90))
        return

    upgrade_cost = turret.get_upgrade_cost()
    if upgrade_cost is not None:
        if stage.fragments < upgrade_cost:
            stage.callouts.append(FloatingCallout(slot.x, stage.GROUND_Y - 44, f"PRECISA {upgrade_cost}◆!", COLOR_RED, 0.75))
            return
        stage.fragments -= upgrade_cost
        turret.upgrade()
        stage.shake.trigger(duration=0.14, magnitude=3.0)
        stage.particles.burst(slot.x, stage.GROUND_Y - 22, count=22, color=COLOR_GOLD, speed=130.0, size=3.0)
        stage.callouts.append(FloatingCallout(slot.x, stage.GROUND_Y - 50, f"★ TORRETA NV.{turret.level}! ★", COLOR_GOLD, 0.95))
        return

    if turret.hp < turret.max_hp:
        if stage.fragments < FixedTurret.REPAIR_COST:
            stage.callouts.append(FloatingCallout(slot.x, stage.GROUND_Y - 44, f"PRECISA {FixedTurret.REPAIR_COST}◆!", COLOR_RED, 0.75))
            return
        stage.fragments -= FixedTurret.REPAIR_COST
        turret.repair()
        stage.particles.burst(slot.x, stage.GROUND_Y - 22, count=14, color=COLOR_GREEN, speed=95.0, size=2.5)
        stage.callouts.append(FloatingCallout(slot.x, stage.GROUND_Y - 50, "TORRETA REPARADA!", COLOR_GREEN, 0.85))
    else:
        stage.callouts.append(FloatingCallout(slot.x, stage.GROUND_Y - 48, "TORRETA NV. MÁXIMO!", COLOR_GOLD, 0.70))


def handle_defense_purchases(stage):
    """Processes Fragment purchases for Fixed Turrets ([1]/[E]) and Flying Swords ([2]/[3])."""
    pressed = stage.input_manager.just_pressed_keys

    # [1] or [E]: Build, Upgrade (Nv. 1 -> 2 -> 3), or Repair Fixed Turret on active Runic Slot
    if pygame.K_1 in pressed or pygame.K_e in pressed:
        if stage.active_slot is None:
            stage.callouts.append(FloatingCallout(stage.player_x, stage.player_y - 38, "VÁ ATÉ UM ENCAIXE!", COLOR_ORANGE, 0.75))
        else:
            interact_with_slot(stage, stage.active_slot)

    # [2]: Buy an additional Flying Sword Drone (up to MAX_SWORDS)
    if pygame.K_2 in pressed:
        if len(stage.flying_swords) >= FlyingSword.MAX_SWORDS:
            stage.callouts.append(FloatingCallout(stage.player_x, stage.player_y - 38, "MÁXIMO DE ESPADAS!", COLOR_GOLD, 0.75))
        elif stage.fragments < FlyingSword.BUY_COST:
            stage.callouts.append(FloatingCallout(stage.player_x, stage.player_y - 38, f"PRECISA {FlyingSword.BUY_COST}◆!", COLOR_RED, 0.75))
        else:
            stage.fragments -= FlyingSword.BUY_COST
            idx = len(stage.flying_swords)
            stage.flying_swords.append(FlyingSword(stage.player_x, stage.player_y - 42.0, drone_index=idx))
            stage.particles.burst(stage.player_x, stage.player_y - 38.0, count=18, color=COLOR_CYAN, speed=115.0, size=2.5)
            stage.callouts.append(FloatingCallout(stage.player_x, stage.player_y - 44, f"+ESPADA VOADORA ({idx + 1})!", COLOR_CYAN, 0.90))

    # [3]: Upgrade global Flying Sword Speed Tier (Nv. 1 -> Nv. 2 -> Nv. 3)
    if pygame.K_3 in pressed:
        cost = FlyingSword.UPGRADE_COSTS.get(stage.sword_drone_level)
        if cost is None:
            stage.callouts.append(FloatingCallout(stage.player_x, stage.player_y - 38, "ESPADAS VELOCIDADE MÁX!", COLOR_GOLD, 0.75))
        elif stage.fragments < cost:
            stage.callouts.append(FloatingCallout(stage.player_x, stage.player_y - 38, f"PRECISA {cost}◆!", COLOR_RED, 0.75))
        else:
            stage.fragments -= cost
            stage.sword_drone_level += 1
            stage.shake.trigger(duration=0.14, magnitude=3.0)
            for sword in stage.flying_swords:
                stage.particles.burst(sword.x, sword.y, count=14, color=COLOR_GOLD, speed=120.0, size=2.5)
            stage.callouts.append(
                FloatingCallout(stage.player_x, stage.player_y - 44, f"★ ESPADAS NV.{stage.sword_drone_level} (+VEL)! ★", COLOR_GOLD, 1.0)
            )


def on_target_shattered(stage, enemy: TowerEnemy):
    """Handles Fragment drops and death burst when an enemy is defeated."""
    stage.enemies_defeated += 1
    tx, ty = enemy.get_target_point()
    if enemy.is_boss:
        stage.shake.trigger(duration=0.42, magnitude=6.5)
        stage.particles.burst(tx, ty, count=38, color=COLOR_GOLD, speed=200.0, size=3.8)
        stage.particles.burst(tx, ty, count=26, color=COLOR_RED, speed=175.0, size=3.5)
        stage.callouts.append(FloatingCallout(tx, ty - 34, "TITA DO CERCO ABATIDO!", COLOR_GOLD, 1.3))
    else:
        burst_col = COLOR_ORANGE if enemy.kind == TowerEnemy.KIND_SAPPER else COLOR_PINK
        stage.particles.burst(tx, ty, count=14, color=burst_col, speed=125.0, size=2.5)
    stage.spawn_fragments(tx, ty, count=enemy.drop_count, value_each=enemy.drop_value)


def damage_hero(stage, knock_dir: int = -1):
    """Damages the active Hero; if knocked out, triggers brief Tower respawn (Old One's Army style)."""
    stage.hero_hp = max(0, stage.hero_hp - 1)
    stage.hero_invuln_timer = stage.HERO_INVULN_TIME
    stage.shake.trigger(duration=0.18, magnitude=4.0)
    stage.particles.burst(stage.player_x, stage.player_y - 14, count=14, color=COLOR_RED, speed=120.0, size=2.5)
    if stage.hero_hp <= 0:
        stage.hero_respawn_timer = stage.HERO_RESPAWN_TIME
        stage.is_attacking = False
        stage.callouts.append(FloatingCallout(stage.player_x, stage.player_y - 36, "NOCAUTEADO! REVIVENDO...", COLOR_RED, 1.4))
    else:
        stage.player_vy = -175.0
        stage.is_grounded = False
        stage.player_x = max(stage.PLAYABLE_MIN_X, min(stage.PLAYABLE_MAX_X, stage.player_x + knock_dir * 16.0))


def damage_tower(stage, amount: int):
    """Applies enemy assault damage to the Central Pinnacle Tower; 0 HP triggers Game Over."""
    if stage.is_tower_destroyed:
        return
    stage.tower_hp = max(0, stage.tower_hp - amount)
    stage.tower_flash_timer = 0.22
    stage.shake.trigger(duration=0.22, magnitude=5.0)
    stage.particles.burst(stage.TOWER_X, stage.GROUND_Y - 40, count=16, color=COLOR_RED, speed=135.0, size=2.8)
    stage.callouts.append(FloatingCallout(stage.TOWER_X, stage.GROUND_Y - 72, f"-{amount} TORRE!", COLOR_RED, 0.75))
    if stage.tower_hp <= 0:
        stage.is_tower_destroyed = True
        stage.shake.trigger(duration=0.48, magnitude=8.0)
        stage.particles.burst(stage.TOWER_X, stage.GROUND_Y - 60, count=45, color=COLOR_RED, speed=210.0, size=4.0)
        stage.particles.burst(stage.TOWER_X, stage.GROUND_Y - 60, count=30, color=COLOR_ORANGE, speed=175.0, size=3.5)


def update_waves(stage, dt: float):
    """Advances the 5-Wave Director, spawning foes from Left & Right Void Portals."""
    spawned, banner, wave_cleared = stage.wave_director.update(
        dt,
        stage.enemies,
        stage.LEFT_PORTAL_X,
        stage.RIGHT_PORTAL_X,
        stage.GROUND_Y,
        stage.TOWER_X,
    )
    for enemy in spawned:
        stage.enemies.append(enemy)
        tx, ty = enemy.get_target_point()
        stage.particles.burst(tx, ty, count=10, color=COLOR_PURPLE, speed=95.0, size=2.5)

    if wave_cleared:
        # Reward player with +2 Hero HP between waves
        stage.hero_hp = min(stage.HERO_MAX_HP, stage.hero_hp + stage.WAVE_CLEAR_HEAL)
        stage.shake.trigger(duration=0.22, magnitude=4.0)
        if stage.wave_director.all_waves_cleared:
            stage.enemy_bolts.clear()
            stage.seal_spawned = True
            stage.seal_collected = False
            stage.seal_y = stage.GROUND_Y - 118.0
            stage.particles.burst(stage.LEFT_PORTAL_X, stage.GROUND_Y - 36, count=24, color=COLOR_PURPLE, speed=165.0, size=3.0)
            stage.particles.burst(stage.RIGHT_PORTAL_X, stage.GROUND_Y - 36, count=24, color=COLOR_PURPLE, speed=165.0, size=3.0)
            stage.particles.burst(stage.TOWER_X, stage.GROUND_Y - 118, count=36, color=COLOR_GOLD, speed=180.0, size=3.5)
            stage.particles.burst(stage.TOWER_X, stage.GROUND_Y - 118, count=24, color=COLOR_CYAN, speed=150.0, size=3.0)
            trigger_wave_banner(stage, "TODAS AS ONDAS VENCIDAS! COLETE O 6o SELO!", COLOR_GOLD)
        elif banner:
            trigger_wave_banner(stage, banner, COLOR_GREEN)
    elif banner:
        b_col = COLOR_RED if stage.wave_director.current_wave == WaveDirector.TOTAL_WAVES else COLOR_ORANGE
        trigger_wave_banner(stage, banner, b_col)


def update_enemies(stage, dt: float):
    """Updates all active enemies, Hero sword strikes, enemy-to-hero contact, and Tower/Turret hits."""
    sword_hb = stage.get_sword_hitbox() if stage.hero_respawn_timer <= 0 else None
    player_rect = stage.get_player_rect()
    alive_enemies: list[TowerEnemy] = []

    for enemy in stage.enemies:
        if not enemy.is_alive:
            continue

        # 1. Hero Sealing Sword Slash vs Enemy
        if sword_hb is not None:
            eid = id(enemy)
            if eid not in stage.hit_targets_this_swing and sword_hb.colliderect(enemy.get_rect()):
                stage.hit_targets_this_swing.add(eid)
                killed = enemy.take_damage(stage.SWORD_DAMAGE)
                # Light knockback away from the Hero on non-boss foes
                if not enemy.is_boss:
                    enemy.x += stage.facing * 12.0
                stage.hitstop = 2 if killed else 1
                stage.shake.trigger(duration=0.12 if killed else 0.06, magnitude=3.0 if killed else 1.5)
                if killed:
                    on_target_shattered(stage, enemy)
                    continue
                tx, ty = enemy.get_target_point()
                stage.particles.burst(tx, ty, count=7, color=COLOR_CYAN, speed=105.0, size=2.2)

        # 2. Enemy Movement, Turret Attack, Tower Attack & Caster Bolt Firing
        tower_dmg, hit_turret, bolt = enemy.update(dt, stage.slots, stage.particles)
        if bolt is not None:
            stage.enemy_bolts.append(bolt)
        if hit_turret is not None and not hit_turret.is_alive:
            stage.shake.trigger(duration=0.24, magnitude=5.0)
            stage.particles.burst(hit_turret.x, hit_turret.turret_y, count=22, color=COLOR_ORANGE, speed=145.0, size=3.0)
            stage.callouts.append(FloatingCallout(hit_turret.x, hit_turret.turret_y - 24, "TORRETA DESTRUIDA!", COLOR_RED, 0.95))
        if tower_dmg > 0:
            damage_tower(stage, tower_dmg)

        # If Sapper self-destructed on Turret/Tower, skip Hero contact & skip keeping alive
        if not enemy.is_alive:
            continue

        # 3. Enemy Contact Damage on Active Hero
        if stage.hero_respawn_timer <= 0 and stage.hero_invuln_timer <= 0:
            if player_rect.colliderect(enemy.get_rect()):
                damage_hero(stage, knock_dir=-enemy.direction if enemy.direction != 0 else -1)

        if enemy.is_alive:
            alive_enemies.append(enemy)

    stage.enemies = alive_enemies


def update_enemy_bolts(stage, dt: float):
    """Updates dark Caster bolts: sliceable by Hero sword, damages Turrets, Hero, or Central Tower."""
    sword_hb = stage.get_sword_hitbox() if stage.hero_respawn_timer <= 0 else None
    player_rect = stage.get_player_rect()
    tower_rect = pygame.Rect(int(stage.TOWER_X - stage.TOWER_WIDTH // 2), int(stage.GROUND_Y - 120), stage.TOWER_WIDTH, 120)
    alive_bolts: list[EnemyBolt] = []

    for bolt in stage.enemy_bolts:
        bolt.update(dt, stage.WORLD_WIDTH)
        if bolt.is_destroyed:
            continue
        brect = bolt.get_rect()

        # Hero sword can cleanly slice enemy bolts out of the air!
        if sword_hb is not None and sword_hb.colliderect(brect):
            bolt.is_destroyed = True
            stage.particles.burst(bolt.x, bolt.y, count=10, color=COLOR_CYAN, speed=110.0, size=2.2)
            stage.callouts.append(FloatingCallout(bolt.x, bolt.y - 16, "CORTADO!", COLOR_CYAN, 0.50))
            continue

        # Check hit against deployed Fixed Turrets
        hit_something = False
        for slot in stage.slots:
            t = slot.turret
            if t is not None and t.is_alive and brect.colliderect(t.get_rect()):
                bolt.is_destroyed = True
                destroyed = t.take_damage(EnemyBolt.TURRET_DAMAGE)
                stage.particles.burst(bolt.x, bolt.y, count=9, color=COLOR_PURPLE, speed=95.0, size=2.2)
                if destroyed:
                    stage.shake.trigger(duration=0.22, magnitude=4.5)
                    stage.callouts.append(FloatingCallout(t.x, t.turret_y - 24, "TORRETA DESTRUIDA!", COLOR_RED, 0.95))
                hit_something = True
                break
        if hit_something:
            continue

        # Check hit against Active Hero
        if stage.hero_respawn_timer <= 0 and stage.hero_invuln_timer <= 0 and brect.colliderect(player_rect):
            bolt.is_destroyed = True
            damage_hero(stage, knock_dir=1 if bolt.vx > 0 else -1)
            continue

        # Check hit against Central Pinnacle Tower
        if brect.colliderect(tower_rect):
            bolt.is_destroyed = True
            damage_tower(stage, EnemyBolt.TOWER_DAMAGE)
            continue

        alive_bolts.append(bolt)

    stage.enemy_bolts = alive_bolts


def update_defenses(stage, dt: float):
    """Updates all Fixed Turrets, Turret Shots, and autonomous Flying Sword drones."""
    targets = stage.enemies

    # 1. Fixed Turrets aim & fire level-scaled energy shots
    for slot in stage.slots:
        if slot.turret is None:
            continue
        if not slot.turret.is_alive:
            slot.turret = None
            continue
        shot = slot.turret.update(dt, targets, stage.particles)
        if shot is not None:
            stage.turret_shots.append(shot)

    # 2. Update Turret Shots & check hits (including Nv. 3 piercing!)
    alive_shots: list[TurretShot] = []
    for shot in stage.turret_shots:
        shot.update(dt, stage.WORLD_WIDTH, stage.GROUND_Y)
        if not shot.is_destroyed:
            shot_rect = shot.get_rect()
            for target in targets:
                if not target.is_alive:
                    continue
                if shot_rect.colliderect(target.get_rect()) and shot.register_hit(id(target)):
                    shattered = target.take_damage(shot.damage)
                    hit_col = COLOR_GOLD if shot.level == 3 else COLOR_CYAN
                    tx, ty = target.get_target_point()
                    stage.particles.burst(tx, ty, count=7 + shot.level * 2, color=hit_col, speed=110.0, size=2.2)
                    if shattered:
                        on_target_shattered(stage, target)
                    if shot.is_destroyed:
                        break
        if not shot.is_destroyed:
            alive_shots.append(shot)
    stage.turret_shots = alive_shots

    # 3. Autonomous Flying Sword Drones zip across both flanks slashing foes!
    for sword in stage.flying_swords:
        hit = sword.update(
            dt,
            stage.sword_drone_level,
            stage.player_x,
            stage.player_y,
            stage.TOWER_X,
            targets,
            stage.particles,
        )
        if hit is not None:
            target, dmg = hit
            if target.is_alive:
                shattered = target.take_damage(dmg)
                if shattered:
                    on_target_shattered(stage, target)


def update_drops(stage, dt: float):
    """Updates all Fragment drops and adds collected values to the player's Fragment pool."""
    alive_drops: list[FragmentDrop] = []
    for drop in stage.drops:
        collected = drop.update(dt, stage.GROUND_Y, stage.player_x, stage.player_y)
        if collected:
            stage.fragments += drop.value
            stage.particles.burst(stage.player_x, stage.player_y - 16, count=6, color=COLOR_CYAN, speed=80.0, size=2.0)
            stage.callouts.append(FloatingCallout(stage.player_x, stage.player_y - 34, f"+{drop.value}", COLOR_GOLD, 0.55))
        elif not drop.is_expired:
            alive_drops.append(drop)
    stage.drops = alive_drops


def update_sixth_seal(stage, dt: float):
    """Descends the Sixth Cosmic Seal in front of the Central Tower and handles collection."""
    if not stage.seal_spawned or stage.seal_collected:
        return

    if stage.seal_y < stage.SEAL_REST_Y:
        stage.seal_y = min(stage.SEAL_REST_Y, stage.seal_y + stage.SEAL_DESCEND_SPEED * dt)

    if random.random() < 0.30:
        col = random.choice([COLOR_GOLD, COLOR_CYAN, COLOR_PURPLE])
        stage.particles.burst(
            stage.TOWER_X + random.uniform(-12, 12),
            stage.seal_y + random.uniform(-12, 12),
            count=1,
            color=col,
            speed=34.0,
            size=2.0,
        )

    if stage.hero_respawn_timer <= 0:
        dist = math.hypot(stage.player_x - stage.TOWER_X, (stage.player_y - 14.0) - stage.seal_y)
        if dist <= stage.SEAL_PICKUP_RADIUS:
            stage.seal_collected = True
            stage.game_state.collect_seal("stage_06")
            stage.game_state.unlocked_stages.add("stage_07")
            stage.shake.trigger(duration=0.38, magnitude=5.5)
            stage.particles.burst(stage.TOWER_X, stage.seal_y, count=40, color=COLOR_GOLD, speed=185.0, size=4.0)
            stage.particles.burst(stage.TOWER_X, stage.seal_y, count=26, color=COLOR_CYAN, speed=155.0, size=3.5)
            stage.particles.burst(stage.TOWER_X, stage.seal_y, count=18, color=COLOR_PURPLE, speed=130.0, size=3.0)


def update_secret_tower_doors(stage, dt: float):
    """
    Hidden Post-Victory Secret: Standing completely still for SECRET_IDLE_THRESHOLD seconds
    after claiming the 6th Seal unseals the Central Tower Doors leading to Secret Stage 3!
    """
    if not stage.seal_collected:
        return

    if not stage.doors_open:
        held = stage.input_manager.current_keys
        pressed = stage.input_manager.just_pressed_keys
        any_movement = (
            abs(stage.player_vx) > 0.1
            or not stage.is_grounded
            or stage.is_attacking
            or any(k in held for k in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d))
            or any(
                k in pressed
                for k in (
                    pygame.K_z,
                    pygame.K_w,
                    pygame.K_UP,
                    pygame.K_SPACE,
                    pygame.K_x,
                    pygame.K_j,
                    pygame.K_1,
                    pygame.K_2,
                    pygame.K_3,
                    pygame.K_e,
                )
            )
        )
        if any_movement:
            stage.post_victory_idle_timer = 0.0
            stage.secret_foreshadowed = False
        else:
            stage.post_victory_idle_timer += dt
            # Subtle, unannounced dust tremor foreshadowing near the threshold
            if not stage.secret_foreshadowed and stage.post_victory_idle_timer >= stage.SECRET_IDLE_FORESHADOW_TIME:
                stage.secret_foreshadowed = True
                stage.shake.trigger(duration=0.14, magnitude=1.4)
                stage.particles.burst(stage.TOWER_X, stage.GROUND_Y - 54, count=5, color=COLOR_LIGHT_GRAY, speed=35.0, size=2.0)

            if stage.post_victory_idle_timer >= stage.SECRET_IDLE_THRESHOLD:
                stage.doors_open = True
                stage.door_open_progress = 0.0
                stage.shake.trigger(duration=0.65, magnitude=5.5)
                stage.particles.burst(stage.TOWER_X, stage.GROUND_Y - 28, count=30, color=COLOR_ORANGE, speed=150.0, size=3.2)
                stage.particles.burst(stage.TOWER_X, stage.GROUND_Y - 28, count=24, color=COLOR_PURPLE, speed=130.0, size=3.0)
                trigger_wave_banner(stage, "AS PORTAS DA TORRE SE ABRIRAM...", COLOR_ORANGE)
    else:
        if stage.door_open_progress < 1.0:
            stage.door_open_progress = min(1.0, stage.door_open_progress + dt / stage.DOOR_OPEN_DURATION)

        # Ambient secret rift embers emerging from inside the open Tower Doors
        if random.random() < 0.24:
            stage.particles.burst(
                stage.TOWER_X + random.uniform(-14, 14),
                stage.GROUND_Y - random.uniform(10, 48),
                count=1,
                color=COLOR_ORANGE if random.random() < 0.55 else COLOR_PURPLE,
                speed=38.0,
                size=2.2,
            )

        # Allow entering the secret Tower Interior when standing in front of the open doors!
        if stage.door_open_progress >= 0.85 and abs(stage.player_x - stage.TOWER_X) <= stage.DOOR_INTERACT_RADIUS:
            pressed = stage.input_manager.just_pressed_keys
            enter_secret = (
                pygame.K_UP in pressed
                or pygame.K_w in pressed
                or pygame.K_e in pressed
                or pygame.K_RETURN in pressed
            )
            if enter_secret:
                stage.game_state.flags["stage_06_secret_warp"] = True
                stage.game_state.flags["secret_03_unlocked"] = True
                if stage.scene_manager is not None:
                    stage.scene_manager.switch_to("lobby")
