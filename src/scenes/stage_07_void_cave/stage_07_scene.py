"""Stage 07 (Caverna do Vazio) — EarthBound-inspired Solo RPG BaseStage orchestrator."""
import random

import pygame

from src.core.base_stage import BaseStage
from src.entities.stage_07_void_cave.stage_07_models import (
    EnemyState,
    PlayerState,
    Stage07Catalog,
)
from src.scenes.stage_07_void_cave.stage_07_hud import (
    draw_backpack_overlay,
    draw_battle_hud,
    draw_exploration_hud,
)
from src.scenes.stage_07_void_cave.stage_07_renderer import (
    draw_battle_scene,
    draw_defeat_overlay,
    draw_exploration,
    draw_inscription_overlay,
    draw_victory_overlay,
)
from src.systems.stage_07_void_cave.stage_07_combat import CombatSession
from src.systems.stage_07_void_cave.stage_07_content_loader import load_stage_07_catalog
from src.systems.stage_07_void_cave.stage_07_dialogue import InscriptionReader
from src.systems.stage_07_void_cave.stage_07_exploration import (
    ExplorationEvent,
    Stage07Exploration,
)
from src.systems.stage_07_void_cave.stage_07_media import Stage07MediaStore
from src.systems.stage_07_void_cave.stage_07_survival import use_backpack_item

CONFIRM_KEYS = (pygame.K_e, pygame.K_RETURN, pygame.K_SPACE)
INTERACT_KEYS = (pygame.K_e, pygame.K_RETURN)
STRIKE_KEYS = (pygame.K_SPACE, pygame.K_j, pygame.K_x, pygame.K_z)
BACK_KEYS = (pygame.K_z, pygame.K_BACKSPACE)
UP_KEYS = (pygame.K_UP, pygame.K_w)
DOWN_KEYS = (pygame.K_DOWN, pygame.K_s)
LEFT_KEYS = (pygame.K_LEFT, pygame.K_a)
RIGHT_KEYS = (pygame.K_RIGHT, pygame.K_d)


class Stage07VoidCave(BaseStage):
    """Playable Stage 07: Caverna do Vazio (EarthBound Solo RPG rework)."""

    MODE_EXPLORE = "EXPLORE"
    MODE_COMBAT = "COMBAT"
    MODE_INSCRIPTION = "INSCRIPTION"
    MODE_BACKPACK = "BACKPACK"
    MODE_VICTORY = "VICTORY"
    MODE_DEFEAT = "DEFEAT"
    MODE_GAME_OVER = MODE_DEFEAT

    COMBAT_ACTIONS = ("attack", "prece", "backpack", "defend", "flee")
    FLEE_GRACE_DURATION = 1.5
    AUTO_WIN_BANNER_DURATION = 2.4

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
        self.exploration = Stage07Exploration(self.catalog, rng=self.rng)
        self.inscription_reader = InscriptionReader(self.catalog.narrative.inscriptions)

        self.mode: str = self.MODE_EXPLORE
        self.player: PlayerState = self.catalog.create_player_state()
        self.combat: CombatSession | None = None
        self.elapsed: float = 0.0
        self.status_message: str = ""
        self.defeat_reason: str = self.catalog.narrative.defeat_message
        self.enemies_defeated: int = 0
        self.auto_wins_count: int = 0
        self.auto_win_banner_text: str = ""
        self.auto_win_banner_timer: float = 0.0
        self._flee_grace_timer: float = 0.0
        self._pending_boss_enemy: EnemyState | None = None

        # Menu cursors
        self.combat_submenu: str = "action"
        self.combat_action_index: int = 0
        self.combat_item_index: int = 0
        self.backpack_cursor: int = 0

    def reset_stage(self) -> None:
        """Resets Stage 07 completely to a fresh solo run."""
        self.player = self.catalog.create_player_state()
        self.exploration.reset()
        self.inscription_reader.close()
        self.combat = None
        self.mode = self.MODE_EXPLORE
        self.enemies_defeated = 0
        self.auto_wins_count = 0
        self.auto_win_banner_text = ""
        self.auto_win_banner_timer = 0.0
        self._flee_grace_timer = 0.0
        self._pending_boss_enemy = None
        self.combat_submenu = "action"
        self.combat_action_index = 0
        self.combat_item_index = 0
        self.backpack_cursor = 0
        self.defeat_reason = (
            self.catalog.narrative.defeat_message
            or "O contador de HP chegou a zero na Caverna do Vazio."
        )
        intro = self.catalog.narrative.stage_intro
        self.status_message = (
            intro[0]
            if intro
            else "Você adentra sozinho a Caverna do Vazio com a Espada de Selamento."
        )

    def enter(self, previous_stage_id: str | None = None) -> None:
        del previous_stage_id
        self.reset_stage()

    def exit(self) -> None:
        self.inscription_reader.close()
        self.combat = None
        self._pending_boss_enemy = None

    def start_combat(self, enemy: EnemyState, advantage: str = "neutral") -> None:
        """Enters EarthBound-style solo turn-based combat against the map enemy."""
        if enemy.is_boss:
            advantage = "neutral"
        self._pending_boss_enemy = None
        self.inscription_reader.close()
        self.combat = CombatSession(
            player=self.player,
            enemy=enemy,
            items_catalog=self.catalog.items,
            prece_data=self.catalog.narrative.prece,
            advantage=advantage,
            rolling_hp_rate=self.catalog.rolling_hp_rate,
            rng=self.rng,
        )
        self.combat_submenu = "action"
        self.combat_action_index = 0
        self.combat_item_index = 0
        self.mode = self.MODE_COMBAT
        self._check_combat_outcome()

    def _enter_defeat(self, reason: str | None = None) -> None:
        self.defeat_reason = (
            reason
            or self.catalog.narrative.defeat_message
            or "O contador de HP chegou a zero na Caverna do Vazio."
        )
        self.combat = None
        self._pending_boss_enemy = None
        self.inscription_reader.close()
        self.mode = self.MODE_DEFEAT

    def _handle_exploration_events(self, events: list[ExplorationEvent]) -> None:
        for ev in events:
            if ev.message:
                self.status_message = ev.message
            if ev.kind in ("pickup_collected", "item_dropped"):
                self.media.play_sfx("pickup")
            elif ev.kind == "auto_win":
                self.auto_wins_count += 1
                self.auto_win_banner_text = ev.message
                self.auto_win_banner_timer = self.AUTO_WIN_BANNER_DURATION
                self.media.play_sfx("auto_win")
            elif ev.kind == "backpack_full":
                self.backpack_cursor = 0
                self.mode = self.MODE_BACKPACK
            elif ev.kind == "boss_intro_triggered" and ev.enemy is not None:
                self._pending_boss_enemy = ev.enemy
                if (
                    ev.dialogue_id is not None
                    and ev.dialogue_id in self.catalog.narrative.inscriptions
                ):
                    self.inscription_reader.start(ev.dialogue_id)
                    self.mode = self.MODE_INSCRIPTION
                else:
                    self._pending_boss_enemy = None
                    self.start_combat(ev.enemy, advantage="neutral")
                return
            elif ev.kind == "inscription_read" and ev.dialogue_id is not None:
                self.inscription_reader.start(ev.dialogue_id)
                self.mode = self.MODE_INSCRIPTION
                return
            elif ev.kind == "seal_claimed":
                self.game_state.collect_seal("stage_07")
                self.media.play_sfx("seal_claim")
                self.mode = self.MODE_VICTORY
                return
            elif ev.kind == "combat_triggered" and ev.enemy is not None:
                if self._flee_grace_timer <= 0.0:
                    self.start_combat(ev.enemy, advantage=ev.advantage)
                    return

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return

        key = event.key

        # Universal shortcuts (AC-03) active in every mode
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
        elif self.mode == self.MODE_INSCRIPTION:
            self._handle_inscription_key(key)
        elif self.mode == self.MODE_BACKPACK:
            self._handle_backpack_key(key)
        elif self.mode == self.MODE_VICTORY:
            if key in CONFIRM_KEYS:
                self.scene_manager.switch_to("lobby")
        elif self.mode == self.MODE_DEFEAT:
            if key in CONFIRM_KEYS:
                self.reset_stage()

    def _handle_explore_key(self, key: int) -> None:
        if key in (pygame.K_i, pygame.K_TAB):
            self.backpack_cursor = 0
            self.mode = self.MODE_BACKPACK
            return
        if key in INTERACT_KEYS:
            events = self.exploration.interact(self.player)
            self._handle_exploration_events(events)
            return
        if key in STRIKE_KEYS:
            events = self.exploration.trigger_player_strike(self.player)
            if any(ev.kind == "player_strike" for ev in events):
                self.media.play_sfx("attack")
            self._handle_exploration_events(events)

    def _handle_inscription_key(self, key: int) -> None:
        if key in CONFIRM_KEYS:
            if not self.inscription_reader.advance():
                self._finish_inscription()
        elif key in BACK_KEYS:
            self.inscription_reader.close()
            self._finish_inscription()

    def _finish_inscription(self) -> None:
        if self._pending_boss_enemy is not None:
            boss = self._pending_boss_enemy
            self._pending_boss_enemy = None
            if boss.alive:
                self.start_combat(boss, advantage="neutral")
                return
        self.mode = self.MODE_EXPLORE

    def _handle_backpack_key(self, key: int) -> None:
        pending = self.exploration.pending_item_offer
        if pending is not None:
            # Full-bag swap / decline prompt: slots 0..N-1 + Decline at index N
            option_count = len(self.player.backpack) + 1
            if key in BACK_KEYS:
                ev = self.exploration.decline_pending_item()
                self.status_message = ev.message
                self.mode = self.MODE_EXPLORE
                return
            if key in UP_KEYS:
                self.backpack_cursor = (self.backpack_cursor - 1) % option_count
            elif key in DOWN_KEYS:
                self.backpack_cursor = (self.backpack_cursor + 1) % option_count
            elif key in CONFIRM_KEYS:
                if self.backpack_cursor >= len(self.player.backpack):
                    ev = self.exploration.decline_pending_item()
                else:
                    ev = self.exploration.resolve_pending_item_swap(
                        self.player, self.backpack_cursor
                    )
                    self.media.play_sfx("pickup")
                self.status_message = ev.message
                self.mode = self.MODE_EXPLORE
            return

        # Normal exploration backpack management
        if key in (pygame.K_i, pygame.K_TAB) or key in BACK_KEYS:
            self.mode = self.MODE_EXPLORE
            return

        bag_len = len(self.player.backpack)
        if bag_len == 0:
            return

        self.backpack_cursor = max(0, min(self.backpack_cursor, bag_len - 1))
        if key in UP_KEYS:
            self.backpack_cursor = (self.backpack_cursor - 1) % bag_len
        elif key in DOWN_KEYS:
            self.backpack_cursor = (self.backpack_cursor + 1) % bag_len
        elif key in CONFIRM_KEYS:
            ok, msg, _ = use_backpack_item(
                self.player, self.backpack_cursor, self.catalog.items, in_combat=False
            )
            self.status_message = msg
            if ok:
                self.media.play_sfx("heal")
                if self.player.backpack:
                    self.backpack_cursor = min(
                        self.backpack_cursor, len(self.player.backpack) - 1
                    )
                else:
                    self.backpack_cursor = 0
        elif key in (pygame.K_x, pygame.K_DELETE):
            ev = self.exploration.discard_backpack_item(self.player, self.backpack_cursor)
            self.status_message = ev.message
            if self.player.backpack:
                self.backpack_cursor = min(
                    self.backpack_cursor, len(self.player.backpack) - 1
                )
            else:
                self.backpack_cursor = 0

    def _handle_combat_key(self, key: int) -> None:
        if self.combat is None:
            self.mode = self.MODE_EXPLORE
            return

        if not self.combat.can_player_act:
            if key in CONFIRM_KEYS:
                self.combat.skip_feedback_phase()
                self._check_combat_outcome()
            return

        if self.combat_submenu == "action":
            if key in UP_KEYS:
                self.combat_action_index = (self.combat_action_index - 1) % len(
                    self.COMBAT_ACTIONS
                )
            elif key in DOWN_KEYS:
                self.combat_action_index = (self.combat_action_index + 1) % len(
                    self.COMBAT_ACTIONS
                )
            elif key in CONFIRM_KEYS:
                action = self.COMBAT_ACTIONS[self.combat_action_index]
                if action == "attack":
                    self.combat.player_attack()
                    self.media.play_sfx("smash" if self.combat.last_smash else "attack")
                    self._check_combat_outcome()
                elif action == "prece":
                    self.combat.player_prece()
                    self.media.play_sfx("prece")
                    self._check_combat_outcome()
                elif action == "backpack":
                    self.combat_item_index = 0
                    self.combat_submenu = "item"
                elif action == "defend":
                    self.combat.player_defend()
                    self.media.play_sfx("defend")
                    self._check_combat_outcome()
                elif action == "flee":
                    self.combat.player_flee()
                    self._check_combat_outcome()

        elif self.combat_submenu == "item":
            bag_len = len(self.player.backpack)
            if key in BACK_KEYS:
                self.combat_submenu = "action"
                return
            if bag_len == 0:
                if key in CONFIRM_KEYS:
                    self.combat_submenu = "action"
                return
            self.combat_item_index = max(0, min(self.combat_item_index, bag_len - 1))
            if key in UP_KEYS:
                self.combat_item_index = (self.combat_item_index - 1) % bag_len
            elif key in DOWN_KEYS:
                self.combat_item_index = (self.combat_item_index + 1) % bag_len
            elif key in LEFT_KEYS or key in RIGHT_KEYS:
                if bag_len > 3:
                    self.combat_item_index = (self.combat_item_index + 3) % bag_len
            elif key in CONFIRM_KEYS:
                self.combat.player_use_item(self.combat_item_index)
                if self.combat.last_action_accepted:
                    self.media.play_sfx("heal")
                    self.combat_submenu = "action"
                    self._check_combat_outcome()

    def _check_combat_outcome(self) -> None:
        if self.combat is None:
            return
        status = self.combat.status
        if status == "victory":
            enemy = self.combat.enemy
            dropped_id = self.combat.dropped_item_id
            self.exploration.mark_enemy_defeated(enemy)
            self.enemies_defeated += 1
            self.status_message = self.combat.latest_message
            self.combat = None
            self.mode = self.MODE_EXPLORE
            if dropped_id is not None:
                drop_ev = self.exploration.offer_item(
                    self.player, dropped_id, source="drop"
                )
                self._handle_exploration_events([drop_ev])
        elif status == "fled":
            self.status_message = self.combat.latest_message
            self._flee_grace_timer = self.FLEE_GRACE_DURATION
            self.combat = None
            self.mode = self.MODE_EXPLORE
        elif status == "defeat":
            self._enter_defeat()

    def update(self, dt: float) -> None:
        dt = max(0.0, dt)
        self.elapsed += dt

        if self.auto_win_banner_timer > 0.0:
            self.auto_win_banner_timer = max(0.0, self.auto_win_banner_timer - dt)

        if self.mode == self.MODE_COMBAT and self.combat is not None:
            self.combat.update(dt)
            self._check_combat_outcome()
            return

        if self.mode != self.MODE_EXPLORE:
            return

        if self._flee_grace_timer > 0.0:
            self._flee_grace_timer = max(0.0, self._flee_grace_timer - dt)

        dx, dy = self.input_manager.get_axis()
        events = self.exploration.update(dt, float(dx), float(dy), self.player)
        self._handle_exploration_events(events)

    def draw(self, surface: pygame.Surface) -> None:
        if self.mode == self.MODE_COMBAT and self.combat is not None:
            # Fear & Hunger-inspired battle composition:
            # Upper viewport (~70%) is 100% free of HUD; all battle UI lives in the bottom bar.
            draw_battle_scene(
                surface=surface,
                combat=self.combat,
                media=self.media,
                elapsed=self.elapsed,
            )
            draw_battle_hud(
                surface=surface,
                combat=self.combat,
                submenu=self.combat_submenu,
                action_index=self.combat_action_index,
                item_index=self.combat_item_index,
                items_catalog=self.catalog.items,
                elapsed=self.elapsed,
            )
            return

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
            if self.mode == self.MODE_EXPLORE
            else None
        )
        draw_exploration_hud(
            surface=surface,
            player=self.player,
            items_catalog=self.catalog.items,
            room_name=self.exploration.current_room.name,
            status_message=self.status_message,
            nearby_prompt=nearby_prompt,
            auto_win_banner=self.auto_win_banner_text,
            auto_win_timer=self.auto_win_banner_timer,
        )

        if self.mode == self.MODE_BACKPACK:
            draw_backpack_overlay(
                surface=surface,
                player=self.player,
                catalog=self.catalog,
                selected_index=self.backpack_cursor,
                pending_offer=self.exploration.pending_item_offer,
                status_message=self.status_message,
            )
        elif (
            self.mode == self.MODE_INSCRIPTION
            and self.inscription_reader.current_inscription is not None
        ):
            draw_inscription_overlay(
                surface=surface,
                inscription=self.inscription_reader.current_inscription,
                line_index=self.inscription_reader.current_line_index,
            )
        elif self.mode == self.MODE_VICTORY:
            draw_victory_overlay(
                surface=surface,
                narrative=self.catalog.narrative,
                enemies_defeated=self.enemies_defeated,
                auto_wins=self.auto_wins_count,
            )
        elif self.mode == self.MODE_DEFEAT:
            draw_defeat_overlay(surface=surface, reason=self.defeat_reason)
