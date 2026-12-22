"""Rally, combat, damage, phase escalation, and 5th seal reward system for Stage 05."""
import random
from src.core.constants import (
    COLOR_CYAN,
    COLOR_GOLD,
    COLOR_GREEN,
    COLOR_ORANGE,
    COLOR_PINK,
    COLOR_PURPLE,
    COLOR_RED,
    COLOR_WHITE,
    INTERNAL_WIDTH,
)
from src.entities.stage_05_pong.stage_05_boss import ShadowDragon
from src.entities.stage_05_pong.stage_05_projectiles import (
    DragonSpawn,
    FloatingCallout,
    PongOrb,
    ShadowBolt,
)


def spawn_dragon_projectiles(stage, spawns: list[DragonSpawn]) -> None:
    """Materializes Shadow Dragon spawn commands into active orbs, bolts, FX, and callouts."""
    kinds = {cmd.kind for cmd in spawns}
    is_combined_volley = "orb" in kinds and "bolt" in kinds
    for cmd in spawns:
        if cmd.kind == "orb":
            stage.orbs.append(PongOrb(cmd.x, cmd.y, cmd.angle_rad, speed=cmd.speed, curve_rate=cmd.curve_rate))
            burst_col = COLOR_PINK if abs(cmd.curve_rate) > 0.01 else COLOR_ORANGE
            stage.particles.burst(cmd.x, cmd.y, count=11, color=burst_col, speed=100.0, size=2.5)
        elif cmd.kind == "bolt":
            stage.shadow_bolts.append(ShadowBolt(cmd.x, cmd.y, cmd.angle_rad, speed=cmd.speed))
            stage.particles.burst(cmd.x, cmd.y, count=9, color=COLOR_PURPLE, speed=95.0, size=2.5)

    if is_combined_volley:
        stage.callouts.append(
            FloatingCallout(stage.dragon.HEAD_X - 48, stage.dragon.head_y - 26, "RAJADA COMBINADA!", COLOR_ORANGE, 0.80)
        )
    elif any(cmd.kind == "orb" and abs(cmd.curve_rate) > 0.01 for cmd in spawns):
        stage.callouts.append(
            FloatingCallout(stage.dragon.HEAD_X - 40, stage.dragon.head_y - 24, "ORBE CURVO!", COLOR_PINK, 0.70)
        )


def update_orbs(stage, dt: float) -> None:
    """Resolves Pong orb collisions against Hero paddle, Dragon Head paddle, Dragon Body, and City."""
    paddle_rect = stage.get_paddle_rect()
    smash_rect = stage.get_smash_rect()
    dragon_head_rect = stage.dragon.get_head_rect()

    alive_orbs: list[PongOrb] = []
    for orb in stage.orbs:
        orb.update(dt, stage.ARENA_TOP, stage.ARENA_BOTTOM, stage.particles)
        orb_rect = orb.get_rect()

        # 1. Hero Paddle / Super Smash Deflection (incoming leftward orbs)
        if orb.vx < 0:
            hit_smash = stage.is_smashing and orb_rect.colliderect(smash_rect)
            hit_paddle = orb_rect.colliderect(paddle_rect)

            if hit_smash or hit_paddle:
                offset_norm = (orb.y - stage.player_y) / (stage.PADDLE_HEIGHT * 0.5)
                offset_norm = max(-1.0, min(1.0, offset_norm))
                out_angle = offset_norm * stage.MAX_BOUNCE_ANGLE_RAD

                orb.x = stage.PLAYER_X + stage.PADDLE_WIDTH * 0.5 + orb.RADIUS + 2.0
                orb.deflect_right(out_angle, is_smash=hit_smash)
                stage.deflect_count += 1

                if hit_smash:
                    stage.smash_count += 1
                    stage.hitstop = stage.HITSTOP_SMASH
                    stage.shake.trigger(duration=0.16, magnitude=4.2)
                    stage.particles.burst(orb.x, orb.y, count=22, color=COLOR_GOLD, speed=175.0, size=3.5)
                    stage.particles.burst(orb.x, orb.y, count=10, color=COLOR_WHITE, speed=130.0, size=2.5)
                    stage.callouts.append(FloatingCallout(orb.x + 28, orb.y - 18, "★ SUPER SMASH! ★", COLOR_GOLD, 0.75))
                else:
                    stage.hitstop = stage.HITSTOP_NORMAL
                    stage.shake.trigger(duration=0.07, magnitude=2.0)
                    stage.particles.burst(orb.x, orb.y, count=10, color=COLOR_CYAN, speed=115.0, size=2.5)

        # 2. Dragon Head Paddle Interaction (Rightward reflected orbs)
        if orb.vx > 0 and orb_rect.colliderect(dragon_head_rect):
            if orb.is_super_smashed:
                # CRITICAL HIT ON DRAGON'S HEAD (-3 HP)!
                orb.is_destroyed = True
                stage.head_crit_count += 1
                is_lethal = stage.dragon.take_head_critical()
                stage.hitstop = stage.HITSTOP_CRIT
                stage.shake.trigger(duration=0.28, magnitude=6.0)
                stage.particles.burst(orb.x, orb.y, count=30, color=COLOR_GOLD, speed=195.0, size=3.5)
                stage.particles.burst(orb.x, orb.y, count=18, color=COLOR_RED, speed=160.0, size=3.0)
                stage.callouts.append(
                    FloatingCallout(
                        stage.dragon.HEAD_X - 42,
                        stage.dragon.head_y - 24,
                        f"★ CRÍTICO NA CABEÇA! -{ShadowDragon.HEAD_CRIT_DAMAGE} ★",
                        COLOR_GOLD,
                        0.95,
                    )
                )
                if is_lethal:
                    on_dragon_defeated(stage)
                    return
                continue
            else:
                # Normal orb hits Dragon's Head -> Dragon bats it back in a Pong Rally (with spin in P2/P3)!
                orb.x = stage.dragon.HEAD_X - stage.dragon.HEAD_WIDTH * 0.5 - orb.RADIUS - 2.0
                ret_angle, ret_curve = stage.dragon.compute_head_deflection(orb.y)
                orb.deflect_left(ret_angle, curve_rate=ret_curve)
                stage.hitstop = stage.HITSTOP_NORMAL
                stage.shake.trigger(duration=0.09, magnitude=2.5)
                burst_col = COLOR_PINK if abs(ret_curve) > 0.01 else COLOR_PURPLE
                stage.particles.burst(orb.x, orb.y, count=12, color=burst_col, speed=125.0, size=2.5)
                label = "REBATE CURVO!" if abs(ret_curve) > 0.01 else "REBATE!"
                stage.callouts.append(FloatingCallout(stage.dragon.HEAD_X - 38, orb.y - 16, label, burst_col, 0.60))

        # 3. Goal Past Dragon's Head into the Looming Dragon Body (-1 HP)!
        if orb.vx > 0 and orb.x + orb.RADIUS >= stage.dragon.BODY_GOAL_X:
            orb.is_destroyed = True
            stage.body_goal_count += 1
            is_lethal = stage.dragon.take_body_goal()
            stage.hitstop = 2
            stage.shake.trigger(duration=0.16, magnitude=4.0)
            stage.particles.burst(stage.dragon.BODY_GOAL_X - 4, orb.y, count=18, color=COLOR_ORANGE, speed=150.0, size=3.0)
            stage.particles.burst(stage.dragon.BODY_GOAL_X - 4, orb.y, count=10, color=COLOR_PURPLE, speed=120.0, size=2.5)
            stage.callouts.append(
                FloatingCallout(
                    stage.dragon.BODY_GOAL_X - 54,
                    orb.y - 14,
                    f"GOL NO CORPO! -{ShadowDragon.BODY_GOAL_DAMAGE}",
                    COLOR_CYAN,
                    0.75,
                )
            )
            if is_lethal:
                on_dragon_defeated(stage)
                return
            continue

        # 4. Missed Orb Hitting the City Barrier behind the Hero (-1 City Shield!)
        if orb.vx < 0 and orb.x - orb.RADIUS <= stage.CITY_WALL_X:
            orb.is_destroyed = True
            damage_city(stage, orb.y)
            continue

        if not orb.is_destroyed:
            alive_orbs.append(orb)

    stage.orbs = alive_orbs


def update_shadow_bolts(stage, dt: float) -> None:
    """
    Updates Shadow Bolts:
    - Incoming bolts can be COUNTER-SMASHED rightward during a timed Super Smash (X/SPACE)!
    - Touching an incoming bolt without Smash damages Hero HP (-1).
    - Reflected Smash bolts deal the SAME damage as a Super Smashed Orb:
      Head Critical (-3 HP + stun) or Body Goal (-1 HP)!
    - Dodged bolts dissolve harmlessly on the City Shield.
    """
    hero_rect = stage.get_paddle_rect()
    smash_rect = stage.get_smash_rect()
    dragon_head_rect = stage.dragon.get_head_rect()
    alive_bolts: list[ShadowBolt] = []

    for bolt in stage.shadow_bolts:
        bolt.update(dt, stage.ARENA_TOP, stage.ARENA_BOTTOM, stage.particles)
        bolt_rect = bolt.get_rect()

        # 1. Incoming Shadow Bolt vs Hero Super Smash Counter or Contact Damage
        if bolt.vx < 0:
            if stage.is_smashing and bolt_rect.colliderect(smash_rect):
                # High-risk, high-reward Super Smash Counter on Shadow Bolt!
                offset_norm = (bolt.y - stage.player_y) / (stage.PADDLE_HEIGHT * 0.5)
                offset_norm = max(-1.0, min(1.0, offset_norm))
                out_angle = offset_norm * stage.MAX_BOUNCE_ANGLE_RAD

                bolt.x = stage.PLAYER_X + stage.PADDLE_WIDTH * 0.5 + bolt.WIDTH * 0.5 + 2.0
                bolt.deflect_right_smash(out_angle)
                stage.deflect_count += 1
                stage.smash_count += 1
                stage.hitstop = stage.HITSTOP_SMASH
                stage.shake.trigger(duration=0.16, magnitude=4.2)
                stage.particles.burst(bolt.x, bolt.y, count=22, color=COLOR_GOLD, speed=175.0, size=3.5)
                stage.particles.burst(bolt.x, bolt.y, count=10, color=COLOR_ORANGE, speed=135.0, size=2.5)
                stage.callouts.append(FloatingCallout(bolt.x + 30, bolt.y - 18, "★ CONTRA-SMASH! ★", COLOR_GOLD, 0.78))
            elif bolt_rect.colliderect(hero_rect):
                if stage.hero_invuln_timer <= 0:
                    bolt.is_destroyed = True
                    damage_hero(stage)
                    continue

        # 2. Counter-Smashed Shadow Bolt hitting Dragon's Head -> Critical Hit (-3 HP)!
        if bolt.vx > 0 and bolt_rect.colliderect(dragon_head_rect):
            bolt.is_destroyed = True
            stage.head_crit_count += 1
            is_lethal = stage.dragon.take_head_critical()
            stage.hitstop = stage.HITSTOP_CRIT
            stage.shake.trigger(duration=0.28, magnitude=6.0)
            stage.particles.burst(bolt.x, bolt.y, count=30, color=COLOR_GOLD, speed=195.0, size=3.5)
            stage.particles.burst(bolt.x, bolt.y, count=18, color=COLOR_RED, speed=160.0, size=3.0)
            stage.callouts.append(
                FloatingCallout(
                    stage.dragon.HEAD_X - 42,
                    stage.dragon.head_y - 24,
                    f"★ CRÍTICO NA CABEÇA! -{ShadowDragon.HEAD_CRIT_DAMAGE} ★",
                    COLOR_GOLD,
                    0.95,
                )
            )
            if is_lethal:
                on_dragon_defeated(stage)
                return
            continue

        # 3. Counter-Smashed Shadow Bolt slipping past Dragon's Head into Body -> Goal (-1 HP)!
        if bolt.vx > 0 and bolt.x + bolt.WIDTH * 0.5 >= stage.dragon.BODY_GOAL_X:
            bolt.is_destroyed = True
            stage.body_goal_count += 1
            is_lethal = stage.dragon.take_body_goal()
            stage.hitstop = 2
            stage.shake.trigger(duration=0.16, magnitude=4.0)
            stage.particles.burst(stage.dragon.BODY_GOAL_X - 4, bolt.y, count=18, color=COLOR_ORANGE, speed=150.0, size=3.0)
            stage.particles.burst(stage.dragon.BODY_GOAL_X - 4, bolt.y, count=10, color=COLOR_GOLD, speed=120.0, size=2.5)
            stage.callouts.append(
                FloatingCallout(
                    stage.dragon.BODY_GOAL_X - 54,
                    bolt.y - 14,
                    f"GOL NO CORPO! -{ShadowDragon.BODY_GOAL_DAMAGE}",
                    COLOR_CYAN,
                    0.75,
                )
            )
            if is_lethal:
                on_dragon_defeated(stage)
                return
            continue

        # 4. Dodged incoming bolt -> Dissipates harmlessly on City's light barrier!
        if bolt.vx < 0 and bolt.x <= stage.CITY_WALL_X:
            bolt.is_destroyed = True
            stage.particles.burst(stage.CITY_WALL_X + 4, bolt.y, count=8, color=COLOR_PURPLE, speed=75.0, size=2.0)
            continue

        if not bolt.is_destroyed:
            alive_bolts.append(bolt)

    stage.shadow_bolts = alive_bolts


def damage_hero(stage) -> None:
    """Damages the Hero when struck by a corrupted Shadow Bolt."""
    stage.hero_hp = max(0, stage.hero_hp - 1)
    stage.hero_invuln_timer = stage.HERO_INVULN_TIME
    stage.shake.trigger(duration=0.24, magnitude=5.5)
    stage.particles.burst(stage.PLAYER_X, stage.player_y, count=18, color=COLOR_RED, speed=140.0, size=3.0)
    stage.particles.burst(stage.PLAYER_X, stage.player_y, count=10, color=COLOR_PURPLE, speed=110.0, size=2.5)
    stage.callouts.append(FloatingCallout(stage.PLAYER_X + 26, stage.player_y - 18, "-1 VIDA HERÓI!", COLOR_RED, 0.80))

    if stage.hero_hp <= 0:
        stage.is_dead = True
        stage.fail_reason = "O HERÓI SUCUMBIU ÀS LANÇAS SOMBRIAS!"


def damage_city(stage, impact_y: float) -> None:
    """Damages the protected village barrier when a deflectable orb slips past the hero."""
    stage.city_hp = max(0, stage.city_hp - 1)
    stage.city_flash_timer = 0.25
    stage.shake.trigger(duration=0.26, magnitude=6.0)
    stage.particles.burst(stage.CITY_WALL_X, impact_y, count=22, color=COLOR_RED, speed=150.0, size=3.5)
    stage.particles.burst(stage.CITY_WALL_X, impact_y, count=10, color=COLOR_ORANGE, speed=110.0, size=2.5)
    stage.callouts.append(FloatingCallout(stage.CITY_WALL_X + 44, impact_y - 12, "-1 ESCUDO CIDADE!", COLOR_RED, 0.85))

    if stage.city_hp <= 0:
        stage.is_dead = True
        stage.fail_reason = "A CIDADE FOI DESTRUÍDA PELAS CHAMAS!"


def check_phase_announcement(stage) -> None:
    """Triggers dramatic phase transition roar FX and banner when Dragon enters Phase 2 or 3."""
    new_phase = stage.dragon.consume_phase_announcement()
    if new_phase is None:
        return
    stage.phase_banner_timer = stage.PHASE_BANNER_DURATION
    stage.phase_banner_title = ShadowDragon.PHASE_TITLES.get(new_phase, f"FASE {new_phase}!")
    stage.phase_banner_sub = stage.PHASE_SUBTITLES.get(new_phase, "")
    stage.phase_banner_color = COLOR_RED if new_phase == 3 else COLOR_ORANGE

    # Clear stray shadow bolts so the roar breather feels crisp and fair
    stage.shadow_bolts.clear()
    stage.shake.trigger(duration=0.38, magnitude=6.5)
    stage.particles.burst(stage.dragon.HEAD_X, stage.dragon.head_y, count=30, color=stage.phase_banner_color, speed=200.0, size=3.5)
    stage.particles.burst(stage.dragon.HEAD_X, stage.dragon.head_y, count=18, color=COLOR_PURPLE, speed=165.0, size=3.0)


def on_dragon_defeated(stage) -> None:
    """Triggers dramatic Shadow Dragon defeat burst and releases the Fifth Cosmic Seal."""
    stage.orbs.clear()
    stage.shadow_bolts.clear()
    stage.phase_banner_timer = 0.0
    stage.seal_spawned = True
    stage.seal_collected = False
    stage.seal_x = stage.dragon.HEAD_X
    stage.seal_y = stage.dragon.head_y

    stage.shake.trigger(duration=0.45, magnitude=7.5)
    stage.particles.burst(stage.dragon.HEAD_X, stage.dragon.head_y, count=42, color=COLOR_PURPLE, speed=220.0, size=4.0)
    stage.particles.burst(stage.dragon.HEAD_X, stage.dragon.head_y, count=30, color=COLOR_GOLD, speed=180.0, size=3.5)
    stage.particles.burst(stage.dragon.BODY_GOAL_X - 10, (stage.ARENA_TOP + stage.ARENA_BOTTOM) * 0.5, count=28, color=COLOR_RED, speed=195.0, size=3.5)
    stage.callouts.append(
        FloatingCallout(INTERNAL_WIDTH // 2, stage.ARENA_TOP + 34, "★ DRAGÃO DERROTADO! PEGUE O 5º SELO! ★", COLOR_GOLD, 2.2)
    )


def update_fifth_seal(stage, dt: float) -> None:
    """Glides the Fifth Cosmic Seal leftward toward the Hero's lane until caught."""
    if not stage.seal_spawned or stage.seal_collected:
        return

    # Glide smoothly leftward until resting just in front of the Hero's lane
    center_y = (stage.ARENA_TOP + stage.ARENA_BOTTOM) * 0.5
    if stage.seal_x > stage.SEAL_REST_X:
        stage.seal_x = max(stage.SEAL_REST_X, stage.seal_x - stage.SEAL_GLIDE_SPEED * dt)
        # Gently steer toward mid-arena height so it never hovers awkwardly in a corner
        stage.seal_y += (center_y - stage.seal_y) * min(1.0, 2.2 * dt)

    # Ambient cosmic shimmer motes
    if random.random() < 0.35:
        col = random.choice([COLOR_GOLD, COLOR_CYAN, COLOR_GREEN])
        stage.particles.burst(
            stage.seal_x + random.uniform(-10, 10),
            stage.seal_y + random.uniform(-10, 10),
            count=1,
            color=col,
            speed=34.0,
            size=2.0,
        )

    # Check catch by Hero's vertical defender paddle
    pickup_rect = stage.get_paddle_rect().inflate(stage.SEAL_PICKUP_INFLATE_X, stage.SEAL_PICKUP_INFLATE_Y)
    if pickup_rect.collidepoint(int(stage.seal_x), int(stage.seal_y)):
        stage.seal_collected = True
        stage.game_state.collect_seal("stage_05")
        stage.game_state.unlocked_stages.add("stage_06")
        stage.shake.trigger(duration=0.38, magnitude=5.5)
        stage.particles.burst(stage.seal_x, stage.seal_y, count=36, color=COLOR_GOLD, speed=180.0, size=4.0)
        stage.particles.burst(stage.seal_x, stage.seal_y, count=24, color=COLOR_CYAN, speed=150.0, size=3.5)
        stage.particles.burst(stage.seal_x, stage.seal_y, count=18, color=COLOR_GREEN, speed=130.0, size=3.0)
