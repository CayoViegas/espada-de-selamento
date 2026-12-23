"""Stage 07 (Caverna do Vazio) — Main BaseStage orchestrator."""
import random
import pygame

from src.core.base_stage import BaseStage
from src.entities.stage_07_void_cave.stage_07_models import (
    EnemyState,
    PlayerSurvivalState,
    RiskInteractable,
    Stage07Catalog,
)
from src.scenes.stage_07_void_cave.stage_07_hud import (
    draw_inventory_overlay,
    draw_stage_07_hud,
)
from src.scenes.stage_07_void_cave.stage_07_renderer import (
    draw_coin_flip_overlay,
    draw_combat,
    draw_dialogue_overlay,
    draw_exploration,
    draw_game_over_overlay,
    draw_victory_overlay,
)
from src.systems.stage_07_void_cave.stage_07_combat import CombatSession
from src.systems.stage_07_void_cave.stage_07_content_loader import load_stage_07_catalog
from src.systems.stage_07_void_cave.stage_07_dialogue import DialogueEngine
from src.systems.stage_07_void_cave.stage_07_exploration import (
    ExplorationEvent,
    Stage07Exploration,
)
from src.systems.stage_07_void_cave.stage_07_media import Stage07MediaStore
from src.systems.stage_07_void_cave.stage_07_survival import (
    COIN_HEADS,
    COIN_TAILS,
    CoinFlipResult,
    SurvivalSystem,
    is_player_dead,
    resolve_coin_flip,
    use_item,
)

CONFIRM_KEYS = (pygame.K_e, pygame.K_RETURN, pygame.K_SPACE)
BACK_KEYS = (pygame.K_z, pygame.K_BACKSPACE)
UP_KEYS = (pygame.K_UP, pygame.K_w)
DOWN_KEYS = (pygame.K_DOWN, pygame.K_s)
LEFT_KEYS = (pygame.K_LEFT, pygame.K_a)
RIGHT_KEYS = (pygame.K_RIGHT, pygame.K_d)


class Stage07VoidCave(BaseStage):
    """Playable demo of Stage 07: Caverna do Vazio (Fear & Hunger Turn-Based)."""

    MODE_EXPLORE = "EXPLORE"
    MODE_COMBAT = "COMBAT"
    MODE_COIN_FLIP = "COIN_FLIP"
    MODE_DIALOGUE = "DIALOGUE"
    MODE_VICTORY = "VICTORY"
    MODE_GAME_OVER = "GAME_OVER"

    COMBAT_ACTIONS = ("strike", "heavy_strike", "guard", "item", "flee")
    FLEE_GRACE_DURATION = 1.5

    def __init__(
        self,
        scene_manager,
        game_state,
        input_manager,
        catalog: Stage07Catalog | None = None,
        rng: random.Random | None = None,
    ) -> None:
        super().__init__(scene_manager, game_state, input_manager)
        self.catalog = catalog if catalog is not None else load_stage_07_catalog()
        self.rng = rng if rng is not None else random.Random()
        self.media = Stage07MediaStore(self.catalog.media)
        self.exploration = Stage07Exploration(self.catalog)
        self.survival = SurvivalSystem()
        self.dialogue = DialogueEngine(self.catalog.dialogues)

        self.mode: str = self.MODE_EXPLORE
        self.player: PlayerSurvivalState = self._create_initial_player()
        self.combat: CombatSession | None = None
        self.inventory_open: bool = False
        self.elapsed: float = 0.0
        self.status_message: str = ""
        self.game_over_reason: str = "Sua força se esvaiu na Caverna do Vazio."
        self.enemies_defeated_in_combat: int = 0
        self._flee_grace_timer: float = 0.0

        # Combat UI cursors
        self.combat_submenu: str = "action"
        self.combat_action_index: int = 0
        self.combat_target_index: int = 0
        self.combat_item_index: int = 0

        # Dialogue cursor
        self.dialogue_choice_index: int = 0

        # Coin Flip modal state
        self.coin_flip_context: str = "combat"
        self.coin_flip_title: str = ""
        self.coin_flip_desc: str = ""
        self.coin_flip_side: str = COIN_HEADS
        self.coin_flip_use_lucky: bool = False
        self.coin_flip_result: CoinFlipResult | None = None
        self._pending_risk: RiskInteractable | None = None

    @staticmethod
    def _create_initial_player() -> PlayerSurvivalState:
        return PlayerSurvivalState(
            hp=100.0,
            max_hp=100.0,
            hunger=100.0,
            mind=100.0,
            torch_timer=25.0,
            inventory={
                "torch": 1,
                "ration": 1,
                "bandage": 1,
            },
            xp=0,
        )

    def reset_stage(self) -> None:
        """Resets Stage 07 completely to a fresh run."""
        self.player = self._create_initial_player()
        self.exploration.reset()
        self.survival.reset_timers()
        self.dialogue.close()
        self.combat = None
        self.mode = self.MODE_EXPLORE
        self.inventory_open = False
        self.enemies_defeated_in_combat = 0
        self._flee_grace_timer = 0.0
        self.combat_submenu = "action"
        self.combat_action_index = 0
        self.combat_target_index = 0
        self.combat_item_index = 0
        self.dialogue_choice_index = 0
        self.coin_flip_result = None
        self._pending_risk = None
        self.game_over_reason = "Sua força se esvaiu na Caverna do Vazio."
        self.status_message = (
            "Você desceu à Caverna do Vazio. Evite combates, conserve sua luz e encontre o 7º Selo."
        )

    def enter(self, previous_stage_id: str | None = None) -> None:
        del previous_stage_id
        self.reset_stage()

    def exit(self) -> None:
        self.dialogue.close()
        self.combat = None

    def get_combat_consumable_ids(self) -> list[str]:
        """Returns owned item IDs with category == 'consumable' for combat item menu."""
        result: list[str] = []
        for item_id, qty in self.player.inventory.items():
            if qty <= 0:
                continue
            item = self.catalog.items.get(item_id)
            if item is not None and item.category == "consumable":
                result.append(item_id)
        return result

    def start_combat(self, enemy: EnemyState) -> None:
        """Enters surgical turn-based combat against the given map enemy."""
        self.inventory_open = False
        self.dialogue.close()
        self.combat = CombatSession(
            player=self.player,
            enemy=enemy,
            items_catalog=self.catalog.items,
            ambient_darkness=self.exploration.current_room.ambient_darkness,
            rng=self.rng,
        )
        self.combat_submenu = "action"
        self.combat_action_index = 0
        self.combat_target_index = self._first_live_part_index()
        self.combat_item_index = 0
        self.mode = self.MODE_COMBAT

    def _first_live_part_index(self) -> int:
        if self.combat is None:
            return 0
        for idx, part in enumerate(self.combat.enemy.parts):
            if not part.destroyed:
                return idx
        return 0

    def _enter_game_over(self, reason: str) -> None:
        self.game_over_reason = reason
        self.mode = self.MODE_GAME_OVER
        self.inventory_open = False
        self.dialogue.close()

    def _open_coin_flip(
        self,
        context: str,
        title: str,
        description: str,
        risk: RiskInteractable | None = None,
    ) -> None:
        self.coin_flip_context = context
        self.coin_flip_title = title
        self.coin_flip_desc = description
        self.coin_flip_side = COIN_HEADS
        self.coin_flip_use_lucky = False
        self.coin_flip_result = None
        self._pending_risk = risk
        self.mode = self.MODE_COIN_FLIP

    def _handle_exploration_events(self, events: list[ExplorationEvent]) -> None:
        for ev in events:
            if ev.message:
                self.status_message = ev.message
            if ev.kind == "pickup_collected":
                self.media.play_sfx("pickup")
            elif ev.kind == "trap_triggered":
                self.media.play_sfx("trap_snap")
            elif ev.kind == "seal_claimed":
                self.game_state.collect_seal("stage_07")
                self.media.play_sfx("seal_claim")
                self.mode = self.MODE_VICTORY
                return
            elif ev.kind == "risk_coin_flip_requested" and ev.risk_interactable is not None:
                risk = ev.risk_interactable
                self._open_coin_flip(
                    context="risk",
                    title=f"Cara ou Coroa: {risk.name}",
                    description=risk.description,
                    risk=risk,
                )
                return
            elif ev.kind == "dialogue_requested" and ev.dialogue_id is not None:
                self.dialogue.start(ev.dialogue_id, enemy=ev.enemy)
                self.dialogue_choice_index = 0
                self.mode = self.MODE_DIALOGUE
                return
            elif ev.kind == "combat_triggered" and ev.enemy is not None:
                if self._flee_grace_timer <= 0.0:
                    self.start_combat(ev.enemy)
                    return

    def _use_exploration_hotkey(self, item_id: str) -> None:
        item = self.catalog.items.get(item_id)
        if item is None:
            return
        used, msg = use_item(self.player, item, in_combat=False)
        self.status_message = msg
        if used and item_id == "torch":
            self.media.play_sfx("torch_light")

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return

        key = event.key

        # Universal shortcuts (AC-03)
        if key == pygame.K_ESCAPE:
            self.scene_manager.switch_to("lobby")
            return
        if key == pygame.K_r:
            self.reset_stage()
            return

        if self.mode == self.MODE_EXPLORE:
            self._handle_explore_key(key)
        elif self.mode == self.MODE_COMBAT:
            self._handle_combat_key(key)
        elif self.mode == self.MODE_COIN_FLIP:
            self._handle_coin_flip_key(key)
        elif self.mode == self.MODE_DIALOGUE:
            self._handle_dialogue_key(key)
        elif self.mode == self.MODE_VICTORY:
            if key in CONFIRM_KEYS:
                self.scene_manager.switch_to("lobby")
        elif self.mode == self.MODE_GAME_OVER:
            if key in CONFIRM_KEYS:
                self.reset_stage()

    def _handle_explore_key(self, key: int) -> None:
        if key in (pygame.K_i, pygame.K_TAB):
            self.inventory_open = not self.inventory_open
            return

        if self.inventory_open:
            if key in BACK_KEYS:
                self.inventory_open = False
            return

        if key in CONFIRM_KEYS:
            events = self.exploration.interact(self.player)
            self._handle_exploration_events(events)
        elif key == pygame.K_1:
            ev = self.exploration.place_bear_trap(self.player)
            self._handle_exploration_events([ev])
        elif key == pygame.K_2:
            ev = self.exploration.drop_bait(self.player, "ration")
            self._handle_exploration_events([ev])
        elif key == pygame.K_3:
            self._use_exploration_hotkey("torch")
        elif key == pygame.K_4:
            self._use_exploration_hotkey("bandage")
        elif key == pygame.K_5:
            self._use_exploration_hotkey("purifying_herb")
        elif key == pygame.K_6:
            self._use_exploration_hotkey("ration")

    def _handle_combat_key(self, key: int) -> None:
        if self.combat is None:
            self.mode = self.MODE_EXPLORE
            return

        if self.combat_submenu == "action":
            if key in UP_KEYS:
                self.combat_action_index = (self.combat_action_index - 1) % len(self.COMBAT_ACTIONS)
            elif key in DOWN_KEYS:
                self.combat_action_index = (self.combat_action_index + 1) % len(self.COMBAT_ACTIONS)
            elif key in CONFIRM_KEYS:
                action = self.COMBAT_ACTIONS[self.combat_action_index]
                if action in ("strike", "heavy_strike"):
                    if action == "heavy_strike" and not self.combat.can_heavy_strike():
                        self.combat.player_heavy_strike(self.combat.enemy.parts[0].id)
                        return
                    self.combat_target_index = self._first_live_part_index()
                    self.combat_submenu = "target"
                elif action == "guard":
                    self.media.play_sfx("guard_block")
                    self.combat.player_guard()
                    self._check_combat_outcome()
                elif action == "item":
                    self.combat_item_index = 0
                    self.combat_submenu = "item"
                elif action == "flee":
                    self.combat.player_flee()
                    self._check_combat_outcome()

        elif self.combat_submenu == "target":
            parts = self.combat.enemy.parts
            if key in BACK_KEYS:
                self.combat_submenu = "action"
            elif key in UP_KEYS:
                self.combat_target_index = (self.combat_target_index - 1) % len(parts)
            elif key in DOWN_KEYS:
                self.combat_target_index = (self.combat_target_index + 1) % len(parts)
            elif key in CONFIRM_KEYS:
                part = parts[self.combat_target_index]
                if part.destroyed:
                    return
                action = self.COMBAT_ACTIONS[self.combat_action_index]
                self.media.play_sfx("sword_slash")
                if action == "heavy_strike":
                    self.combat.player_heavy_strike(part.id)
                else:
                    self.combat.player_strike(part.id)
                self.combat_submenu = "action"
                self._check_combat_outcome()

        elif self.combat_submenu == "item":
            consumables = self.get_combat_consumable_ids()
            if key in BACK_KEYS:
                self.combat_submenu = "action"
            elif not consumables:
                if key in CONFIRM_KEYS:
                    self.combat_submenu = "action"
            elif key in UP_KEYS:
                self.combat_item_index = (self.combat_item_index - 1) % len(consumables)
            elif key in DOWN_KEYS:
                self.combat_item_index = (self.combat_item_index + 1) % len(consumables)
            elif key in CONFIRM_KEYS:
                item_id = consumables[self.combat_item_index]
                self.combat.player_use_item(item_id)
                if item_id == "torch":
                    self.media.play_sfx("torch_light")
                self.combat_submenu = "action"
                self._check_combat_outcome()

    def _check_combat_outcome(self) -> None:
        if self.combat is None:
            return
        status = self.combat.status
        if status == "awaiting_coin_flip" and self.combat.pending_coin_flip is not None:
            challenge = self.combat.pending_coin_flip
            self._open_coin_flip(
                context="combat",
                title=challenge.title,
                description=challenge.description,
            )
        elif status == "victory":
            self.exploration.mark_enemy_defeated(self.combat.enemy)
            self.enemies_defeated_in_combat += 1
            self.status_message = (
                f"{self.combat.enemy.name} abatido. Nenhum XP foi ganho."
            )
            self.combat = None
            self.mode = self.MODE_EXPLORE
        elif status == "fled":
            self.status_message = "Você fugiu do combate pelas sombras."
            self._flee_grace_timer = self.FLEE_GRACE_DURATION
            self.combat = None
            self.mode = self.MODE_EXPLORE
        elif status == "defeat" or is_player_dead(self.player):
            self.combat = None
            self._enter_game_over("Você foi derrotado em combate na Caverna do Vazio.")

    def _handle_coin_flip_key(self, key: int) -> None:
        if self.coin_flip_result is None:
            if key in LEFT_KEYS or key in RIGHT_KEYS:
                self.coin_flip_side = (
                    COIN_TAILS if self.coin_flip_side == COIN_HEADS else COIN_HEADS
                )
            elif key in (pygame.K_l, pygame.K_TAB, pygame.K_LSHIFT, pygame.K_RSHIFT):
                if self.player.has_item("lucky_coin"):
                    self.coin_flip_use_lucky = not self.coin_flip_use_lucky
            elif key in CONFIRM_KEYS:
                self.media.play_sfx("coin_flip")
                if self.coin_flip_context == "combat" and self.combat is not None:
                    self.coin_flip_result = self.combat.resolve_pending_coin_flip(
                        choice=self.coin_flip_side,
                        use_lucky_coin=self.coin_flip_use_lucky,
                    )
                else:
                    self.coin_flip_result = resolve_coin_flip(
                        choice=self.coin_flip_side,
                        player=self.player,
                        use_lucky_coin=self.coin_flip_use_lucky,
                        rng=self.rng,
                    )
                    if self._pending_risk is not None:
                        ev = self.exploration.resolve_risk_interactable(
                            self._pending_risk,
                            self.coin_flip_result.won,
                            self.player,
                        )
                        self.status_message = ev.message
        else:
            if key in CONFIRM_KEYS:
                ctx = self.coin_flip_context
                self.coin_flip_result = None
                self._pending_risk = None
                if is_player_dead(self.player):
                    self._enter_game_over("O Cara ou Coroa selou seu destino na Caverna do Vazio.")
                elif ctx == "combat" and self.combat is not None:
                    if self.combat.status == "defeat":
                        self.combat = None
                        self._enter_game_over("O ataque fatal do Vazio consumiu sua vida.")
                    else:
                        self.mode = self.MODE_COMBAT
                else:
                    self.mode = self.MODE_EXPLORE

    def _handle_dialogue_key(self, key: int) -> None:
        choices = self.dialogue.get_choices_with_availability(self.player)
        if not choices:
            self.dialogue.close()
            self.mode = self.MODE_EXPLORE
            return

        if key in UP_KEYS:
            self.dialogue_choice_index = (self.dialogue_choice_index - 1) % len(choices)
        elif key in DOWN_KEYS:
            self.dialogue_choice_index = (self.dialogue_choice_index + 1) % len(choices)
        elif key in CONFIRM_KEYS:
            result = self.dialogue.select_choice(self.dialogue_choice_index, self.player)
            if result.response_text:
                self.status_message = result.response_text
            if result.outcome == "continue":
                self.dialogue_choice_index = 0
            elif result.ended:
                if result.outcome == "combat" and result.enemy is not None:
                    self.start_combat(result.enemy)
                else:
                    if result.enemy is not None:
                        self.exploration.set_dialogue_cooldown(result.enemy.instance_id, 2.0)
                    self.mode = self.MODE_EXPLORE

    def update(self, dt: float) -> None:
        self.elapsed += max(0.0, dt)

        if self.mode != self.MODE_EXPLORE or self.inventory_open:
            return

        if self._flee_grace_timer > 0.0:
            self._flee_grace_timer = max(0.0, self._flee_grace_timer - dt)

        # Survival attrition (hunger, darkness/torch, bleeding, infection)
        surv_msgs = self.survival.update_exploration(
            self.player,
            dt,
            ambient_darkness=self.exploration.current_room.ambient_darkness,
        )
        if surv_msgs:
            self.status_message = surv_msgs[-1]

        if is_player_dead(self.player):
            self._enter_game_over("Suas feridas e o desgaste do Vazio encerraram sua jornada.")
            return

        # Top-down movement & room/enemy/trap/bait simulation
        dx, dy = self.input_manager.get_axis()
        events = self.exploration.update(dt, float(dx), float(dy), self.player)
        self._handle_exploration_events(events)

        if is_player_dead(self.player):
            self._enter_game_over("Você sucumbiu na Caverna do Vazio.")

    def draw(self, surface: pygame.Surface) -> None:
        if self.mode == self.MODE_COMBAT and self.combat is not None:
            draw_combat(
                surface=surface,
                combat=self.combat,
                media=self.media,
                submenu=self.combat_submenu,
                action_index=self.combat_action_index,
                target_index=self.combat_target_index,
                item_index=self.combat_item_index,
                consumable_ids=self.get_combat_consumable_ids(),
                items_catalog=self.catalog.items,
                elapsed=self.elapsed,
            )
        else:
            draw_exploration(
                surface=surface,
                exploration=self.exploration,
                player=self.player,
                catalog=self.catalog,
                media=self.media,
                elapsed=self.elapsed,
            )

        nearby_prompt = (
            self.exploration.get_nearby_prompt(self.player)
            if self.mode == self.MODE_EXPLORE and not self.inventory_open
            else None
        )
        draw_stage_07_hud(
            surface=surface,
            player=self.player,
            room_name=self.exploration.current_room.name,
            status_message=self.status_message,
            nearby_prompt=nearby_prompt,
            mode=self.mode,
        )

        if self.inventory_open and self.mode == self.MODE_EXPLORE:
            draw_inventory_overlay(surface, self.player, self.catalog)
        elif self.mode == self.MODE_COIN_FLIP:
            draw_coin_flip_overlay(
                surface=surface,
                title=self.coin_flip_title,
                description=self.coin_flip_desc,
                selected_side=self.coin_flip_side,
                use_lucky_coin=self.coin_flip_use_lucky,
                lucky_coins_owned=self.player.inventory.get("lucky_coin", 0),
                result=self.coin_flip_result,
                elapsed=self.elapsed,
            )
        elif self.mode == self.MODE_DIALOGUE and self.dialogue.current_node is not None:
            portrait_key = (
                self.dialogue.enemy.sprite_key
                if self.dialogue.enemy is not None
                else None
            )
            draw_dialogue_overlay(
                surface=surface,
                node=self.dialogue.current_node,
                choices_with_avail=self.dialogue.get_choices_with_availability(self.player),
                selected_index=self.dialogue_choice_index,
                last_response=self.dialogue.last_response_text,
                portrait_key=portrait_key,
                media=self.media,
            )
        elif self.mode == self.MODE_VICTORY:
            draw_victory_overlay(surface, self.player, self.enemies_defeated_in_combat)
        elif self.mode == self.MODE_GAME_OVER:
            draw_game_over_overlay(surface, self.game_over_reason)
