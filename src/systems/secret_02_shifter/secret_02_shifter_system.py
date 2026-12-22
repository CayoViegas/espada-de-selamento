"""
Secret Stage 2 gameplay system:
- 2x3 grid cursor navigation, module swapping, and player-anchoring rules.
- 2D platformer movement, coyote time, jump buffering, axis-separated collisions.
- Hypercube key retrieval and exit portal progression checks.
"""
import math
import pygame

from src.core.constants import COLOR_CYAN, COLOR_GOLD
from src.entities.secret_02_shifter.secret_02_module import ShifterModule


def find_player_module(
    modules: list[ShifterModule],
    player_x: float,
    player_y: float,
) -> ShifterModule | None:
    """Finds the module currently containing the player's position."""
    for mod in modules:
        if mod.contains_point(player_x, player_y):
            return mod
    return None


def update_module_targets(
    grid: list[list[ShifterModule]],
    grid_origin_x: int,
    grid_origin_y: int,
    module_width: int,
    module_height: int,
    module_gap: int,
    snap: bool = False,
) -> None:
    """Updates every module's world target coordinates from its logical 2x3 grid slot."""
    for r, row in enumerate(grid):
        for c, module in enumerate(row):
            target_x = grid_origin_x + c * (module_width + module_gap)
            target_y = grid_origin_y + r * (module_height + module_gap)
            module.set_target(target_x, target_y, snap=snap)


def trigger_warning(stage, message: str) -> None:
    """Displays a timed warning banner with light screen shake."""
    stage.warning_text = message
    stage.warning_timer = 1.6
    stage.shake.trigger(0.12, 2.5)


def update_shifter_mode(stage) -> None:
    """Handles 2x3 grid cursor movement, anchoring restriction, and module swapping."""
    if stage.input_manager.just_pressed("UP"):
        stage.cursor_row = max(0, stage.cursor_row - 1)
    if stage.input_manager.just_pressed("DOWN"):
        stage.cursor_row = min(stage.GRID_ROWS - 1, stage.cursor_row + 1)
    if stage.input_manager.just_pressed("LEFT"):
        stage.cursor_col = max(0, stage.cursor_col - 1)
    if stage.input_manager.just_pressed("RIGHT"):
        stage.cursor_col = min(stage.GRID_COLS - 1, stage.cursor_col + 1)

    if not (
        stage.input_manager.just_pressed("INTERACT")
        or stage.input_manager.just_pressed("ATTACK")
    ):
        return

    clicked_module = stage.grid[stage.cursor_row][stage.cursor_col]
    player_module = find_player_module(stage.modules, stage.player_x, stage.player_y)

    # Rule: Disallow moving the module currently occupied by the player
    if clicked_module == player_module:
        trigger_warning(
            stage,
            "BLOQUEADO: NÃO É POSSÍVEL MOVER O MÓDULO EM QUE VOCÊ ESTÁ!",
        )
        return

    if stage.selected_module is None:
        stage.selected_module = clicked_module
        stage.selected_pos = (stage.cursor_row, stage.cursor_col)
        stage.shake.trigger(0.08, 1.5)
    elif stage.selected_module == clicked_module:
        stage.selected_module = None
        stage.selected_pos = None
    else:
        r1, c1 = stage.selected_pos
        r2, c2 = stage.cursor_row, stage.cursor_col

        # Double check neither module is the player's current module
        if stage.selected_module == player_module or clicked_module == player_module:
            trigger_warning(
                stage,
                "BLOQUEADO: NÃO É POSSÍVEL MOVER O MÓDULO EM QUE VOCÊ ESTÁ!",
            )
            stage.selected_module = None
            stage.selected_pos = None
            return

        # Swap modules in logical matrix
        stage.grid[r1][c1], stage.grid[r2][c2] = stage.grid[r2][c2], stage.grid[r1][c1]
        update_module_targets(
            stage.grid,
            stage.grid_origin_x,
            stage.grid_origin_y,
            stage.MODULE_WIDTH,
            stage.MODULE_HEIGHT,
            stage.MODULE_GAP,
            snap=False,
        )

        stage.shake.trigger(0.18, 4.0)
        stage.particles.burst(
            stage.grid_origin_x
            + c2 * (stage.MODULE_WIDTH + stage.MODULE_GAP)
            + stage.MODULE_WIDTH // 2,
            stage.grid_origin_y
            + r2 * (stage.MODULE_HEIGHT + stage.MODULE_GAP)
            + stage.MODULE_HEIGHT // 2,
            count=16,
            color=COLOR_GOLD,
            speed=130.0,
        )

        stage.selected_module = None
        stage.selected_pos = None


def _resolve_player_collisions(stage, dt: float) -> None:
    """Applies axis-separated player movement and collision resolution against all solids."""
    all_solids = list(stage.boundary_solids)
    for mod in stage.modules:
        all_solids.extend(mod.get_world_solids())

    half_w = stage.PLAYER_WIDTH / 2
    half_h = stage.PLAYER_HEIGHT / 2

    # X-axis move & collide
    stage.player_x += stage.vx * dt
    p_rect_x = pygame.Rect(
        int(stage.player_x - half_w),
        int(stage.player_y - half_h),
        stage.PLAYER_WIDTH,
        stage.PLAYER_HEIGHT,
    )
    for solid in all_solids:
        if p_rect_x.colliderect(solid):
            if stage.vx > 0:
                stage.player_x = solid.left - half_w
            elif stage.vx < 0:
                stage.player_x = solid.right + half_w
            stage.vx = 0

    # Y-axis move & collide
    stage.player_y += stage.vy * dt
    stage.is_grounded = False
    p_rect_y = pygame.Rect(
        int(stage.player_x - half_w),
        int(stage.player_y - half_h),
        stage.PLAYER_WIDTH,
        stage.PLAYER_HEIGHT,
    )
    for solid in all_solids:
        if p_rect_y.colliderect(solid):
            if stage.vy > 0:
                stage.player_y = solid.top - half_h
                stage.vy = 0
                stage.is_grounded = True
            elif stage.vy < 0:
                stage.player_y = solid.bottom + half_h
                stage.vy = 0


def _check_key_collection(stage) -> None:
    """Checks if the player touches the uncollected Hypercube Key."""
    for mod in stage.modules:
        if mod.has_key and not mod.key_collected:
            kx, ky = mod.get_key_world_pos()
            if math.hypot(stage.player_x - kx, stage.player_y - ky) < 18.0:
                mod.key_collected = True
                stage.has_key = True
                stage.shake.trigger(0.20, 3.5)
                stage.particles.burst(
                    kx,
                    ky,
                    count=25,
                    color=COLOR_GOLD,
                    speed=140.0,
                    size=3.5,
                )
                trigger_warning(
                    stage,
                    "CHAVE DO HIPERCUBO COLETADA! O PORTAL ESTÁ DESTRANCADO!",
                )


def _check_exit_portal(stage) -> None:
    """Validates reaching the exit portal in Module F with or without the key."""
    exit_mod = stage.modules[5]
    portal_x, portal_y = exit_mod.get_portal_world_pos()
    dist_to_portal = math.hypot(stage.player_x - portal_x, stage.player_y - portal_y)

    if dist_to_portal >= 22.0:
        return

    if stage.has_key:
        stage.is_level_cleared = True
        stage.game_state.flags["secret_02_cleared"] = True
        stage.shake.trigger(0.35, 5.0)
        stage.particles.burst(
            portal_x,
            portal_y,
            count=36,
            color=COLOR_GOLD,
            speed=160.0,
            size=4.0,
        )
    elif stage.warning_timer <= 0.0:
        trigger_warning(
            stage,
            "PORTAL TRANCADO! ENCONTRE A CHAVE NO MÓDULO [D] PRIMEIRO!",
        )


def update_platformer_mode(stage, dt: float) -> None:
    """Updates 2D platformer movement, jumping, collisions, key retrieval, and exit portal."""
    if stage.is_level_cleared:
        return

    # 1. Horizontal movement
    dx, _ = stage.input_manager.get_axis()
    stage.vx = dx * stage.PLAYER_SPEED

    # 2. Gravity
    stage.vy += stage.PLAYER_GRAVITY * dt

    # 3. Jumping with coyote time and jump buffering
    if stage.is_grounded:
        stage.coyote_timer = stage.COYOTE_DURATION
    else:
        stage.coyote_timer -= dt

    if stage.input_manager.just_pressed("JUMP"):
        stage.jump_buffer = stage.JUMP_BUFFER_DURATION
    else:
        stage.jump_buffer -= dt

    if stage.jump_buffer > 0 and stage.coyote_timer > 0:
        stage.vy = stage.PLAYER_JUMP_FORCE
        stage.jump_buffer = 0.0
        stage.coyote_timer = 0.0
        stage.is_grounded = False
        stage.particles.burst(
            stage.player_x,
            stage.player_y + stage.PLAYER_HEIGHT / 2,
            count=6,
            color=COLOR_CYAN,
            speed=50.0,
        )

    # 4. Axis-separated collisions against module solids AND outer boundary barriers
    _resolve_player_collisions(stage, dt)

    # 5. Check Hypercube Key Collection
    _check_key_collection(stage)

    # 6. Fall out of bottom reset
    bottom_limit = stage.grid_origin_y + stage.total_grid_h + 30
    if stage.player_y > bottom_limit:
        stage.shake.trigger(0.2, 4.0)
        stage._reset_player_position()

    # 7. Exit portal check
    _check_exit_portal(stage)
