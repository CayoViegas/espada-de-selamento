"""
Bomb and Light Rune system for Stage 3 (Forest of Echoes - Bomberman Maze).
Handles rune placement, fuse progression, cross-shaped detonations, chain reactions,
destructible trunks/bushes, power-up drops, mystical secret tree opening, and blast hazards.
"""
import random
import pygame
from src.core.constants import (
    COLOR_WHITE,
    COLOR_GOLD,
    COLOR_MID_GRAY,
    COLOR_PURPLE,
)
from src.entities.stage_03_bomber.stage_03_items import (
    LightRune,
    ExplosionFlame,
    PowerUp,
)


def check_rune_placement(stage):
    """Places a Light Rune on the player's current tile if capacity and tile rules permit."""
    action_pressed = (
        pygame.K_SPACE in stage.input_manager.just_pressed_keys
        or pygame.K_z in stage.input_manager.just_pressed_keys
        or pygame.K_x in stage.input_manager.just_pressed_keys
        or stage.input_manager.just_pressed("ATTACK")
        or stage.input_manager.just_pressed("INTERACT")
        or stage.input_manager.just_pressed("PARRY")
    )

    if action_pressed and len(stage.active_runes) < stage.max_runes:
        current_tx = stage.tile_x
        current_ty = stage.tile_y

        # Do not place runes directly inside perimeter exit doorways
        if stage._find_exit_at(current_tx, current_ty) is not None:
            return

        has_rune = any(r.tile_x == current_tx and r.tile_y == current_ty for r in stage.active_runes)
        if not has_rune:
            new_rune = LightRune(current_tx, current_ty, stage.blast_radius)
            stage.active_runes.append(new_rune)

            center_px = stage.GRID_OFFSET_X + current_tx * stage.TILE_SIZE + stage.TILE_SIZE // 2
            center_py = stage.GRID_OFFSET_Y + current_ty * stage.TILE_SIZE + stage.TILE_SIZE // 2
            stage.particles.burst(center_px, center_py, count=8, color=COLOR_GOLD, speed=45.0)


def update_runes(stage, dt: float):
    """Advances fuse timers and detonates completed runes with chain reactions."""
    detonating_runes: list[LightRune] = []

    for rune in stage.active_runes:
        if rune.is_imminent and random.random() < 0.25:
            r_px = stage.GRID_OFFSET_X + rune.tile_x * stage.TILE_SIZE + stage.TILE_SIZE // 2
            r_py = stage.GRID_OFFSET_Y + rune.tile_y * stage.TILE_SIZE + stage.TILE_SIZE // 2
            stage.particles.burst(r_px, r_py, count=1, color=COLOR_GOLD, speed=25.0)

        if rune.update(dt):
            detonating_runes.append(rune)

    for rune in detonating_runes:
        if rune in stage.active_runes:
            detonate_rune(stage, rune)


def detonate_rune(stage, rune: LightRune):
    """Detonates a rune, generating cross flames, destroying blocks, and dropping power-ups."""
    if rune in stage.active_runes:
        stage.active_runes.remove(rune)

    # Snapshot power-ups already on the floor prior to this detonation
    existing_powerups = list(stage.powerups)

    affected_tiles: list[tuple[int, int]] = [(rune.tile_x, rune.tile_y)]
    cardinal_dirs = [(0, -1), (0, 1), (-1, 0), (1, 0)]

    for dx, dy in cardinal_dirs:
        for step in range(1, rune.blast_radius + 1):
            tx = rune.tile_x + dx * step
            ty = rune.tile_y + dy * step

            if not (0 <= tx < stage.GRID_COLS and 0 <= ty < stage.GRID_ROWS):
                break

            tile_type = stage.grid[ty][tx]

            # Destructible mystical secret tree on the perimeter!
            if tile_type == stage.TILE_SECRET_TREE:
                affected_tiles.append((tx, ty))
                open_secret_tree(stage, tx, ty)
                break

            # Keep flames inside the inner clearing (do not blast outside normal perimeter walls/exits)
            if not (1 <= tx < stage.GRID_COLS - 1 and 1 <= ty < stage.GRID_ROWS - 1):
                break

            if tile_type in (stage.TILE_WALL_PERIMETER, stage.TILE_WALL_PILLAR, stage.TILE_ALTAR):
                break

            if tile_type in (stage.TILE_BLOCK_TRUNK, stage.TILE_BLOCK_BUSH):
                affected_tiles.append((tx, ty))
                destroy_block(stage, tx, ty, tile_type)
                break

            affected_tiles.append((tx, ty))

    flame = ExplosionFlame(rune.tile_x, rune.tile_y, affected_tiles)
    stage.active_explosions.append(flame)

    # Incinerate only pre-existing exposed power-ups past their grace period
    incinerated_powerups = [
        p for p in existing_powerups
        if (p.tile_x, p.tile_y) in affected_tiles and p.anim_time > PowerUp.INCINERATE_GRACE_TIME
    ]
    for p in incinerated_powerups:
        if p in stage.powerups:
            stage.powerups.remove(p)
            p_px = stage.GRID_OFFSET_X + p.tile_x * stage.TILE_SIZE + stage.TILE_SIZE // 2
            p_py = stage.GRID_OFFSET_Y + p.tile_y * stage.TILE_SIZE + stage.TILE_SIZE // 2
            stage.particles.burst(p_px, p_py, count=10, color=COLOR_MID_GRAY, speed=60.0)

    stage.shake.trigger(duration=0.18, magnitude=4.0)
    center_px = stage.GRID_OFFSET_X + rune.tile_x * stage.TILE_SIZE + stage.TILE_SIZE // 2
    center_py = stage.GRID_OFFSET_Y + rune.tile_y * stage.TILE_SIZE + stage.TILE_SIZE // 2
    stage.particles.burst(center_px, center_py, count=22, color=COLOR_GOLD, speed=150.0, size=3.5)
    stage.particles.burst(center_px, center_py, count=10, color=COLOR_WHITE, speed=110.0)

    # Chain reaction check
    runes_in_blast = [r for r in stage.active_runes if (r.tile_x, r.tile_y) in affected_tiles]
    for chained_rune in runes_in_blast:
        detonate_rune(stage, chained_rune)


def open_secret_tree(stage, tx: int, ty: int):
    """Shatters a mystical strange tree on the perimeter, revealing a hidden forest path."""
    stage.grid[ty][tx] = stage.TILE_PATH
    stage.glade_states[stage.current_glade_id]["secret_opened"] = True

    bx = stage.GRID_OFFSET_X + tx * stage.TILE_SIZE + stage.TILE_SIZE // 2
    by = stage.GRID_OFFSET_Y + ty * stage.TILE_SIZE + stage.TILE_SIZE // 2

    stage.shake.trigger(duration=0.26, magnitude=5.0)
    stage.particles.burst(bx, by, count=24, color=stage.COLOR_SECRET_LIGHT, speed=110.0, size=3.5)
    stage.particles.burst(bx, by, count=14, color=COLOR_GOLD, speed=85.0, size=3.0)
    stage.trigger_feedback("★ CAMINHO SECRETO REVELADO! ★", COLOR_PURPLE, duration=2.4)


def destroy_block(stage, tx: int, ty: int, block_type: int):
    """Converts block to floor, bursts debris particles, and rolls for power-up drops."""
    stage.grid[ty][tx] = stage.TILE_FLOOR

    bx = stage.GRID_OFFSET_X + tx * stage.TILE_SIZE + stage.TILE_SIZE // 2
    by = stage.GRID_OFFSET_Y + ty * stage.TILE_SIZE + stage.TILE_SIZE // 2

    if block_type == stage.TILE_BLOCK_TRUNK:
        stage.particles.burst(bx, by, count=14, color=stage.COLOR_TRUNK_INNER, speed=85.0, size=3.0)
        stage.particles.burst(bx, by, count=8, color=stage.COLOR_TRUNK_BARK, speed=65.0, size=2.5)
    else:
        stage.particles.burst(bx, by, count=16, color=stage.COLOR_BUSH_LEAF, speed=90.0, size=3.0)
        stage.particles.burst(bx, by, count=6, color=stage.COLOR_BERRY, speed=60.0, size=2.0)

    # Roll for power-up drop using current glade's configured drop rate
    if random.random() < stage.current_glade.powerup_drop_chance:
        ptype_pool = [
            PowerUp.TYPE_FIRE,
            PowerUp.TYPE_BOMB,
            PowerUp.TYPE_SPEED,
            PowerUp.TYPE_HEART,
        ]
        weights = [0.40, 0.35, 0.15, 0.10]
        chosen_type = random.choices(ptype_pool, weights=weights)[0]
        stage.powerups.append(PowerUp(tx, ty, chosen_type))
        stage.particles.burst(bx, by, count=12, color=COLOR_GOLD, speed=60.0)


def update_explosions(stage, dt: float):
    """Updates explosion flame timers and checks hazards against player and enemies."""
    remaining_flames: list[ExplosionFlame] = []

    for flame in stage.active_explosions:
        flame.update(dt)
        if not flame.is_expired:
            remaining_flames.append(flame)

            # 1. Check player hazard
            player_occupied_tiles = [(stage.tile_x, stage.tile_y)]
            if stage.is_moving:
                player_occupied_tiles.append((stage.target_tile_x, stage.target_tile_y))

            is_player_hit = any(tile in flame.affected_tiles for tile in player_occupied_tiles)
            if is_player_hit and stage.invulnerable_timer <= 0:
                stage._damage_player()

            # 2. Check enemy elimination
            for enemy in stage.enemies:
                if not enemy.is_dead:
                    if any(tile in flame.affected_tiles for tile in enemy.get_occupied_tiles()):
                        stage._kill_enemy(enemy)

    stage.active_explosions = remaining_flames
