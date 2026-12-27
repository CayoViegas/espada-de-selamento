"""EarthBound-inspired solo turn-based combat engine for Stage 07 (Caverna do Vazio)."""
import math
import random

from src.entities.stage_07_void_cave.stage_07_models import (
    ECCENTRIC_STATUS_ID,
    ECCENTRIC_STATUS_NAME,
    CombatVisualEvent,
    EnemyAttackData,
    EnemyState,
    ItemData,
    PlayerState,
    PreceNarrativeData,
)
from src.systems.stage_07_void_cave.stage_07_survival import (
    SMASH_DAMAGE_MULTIPLIER,
    apply_player_heal,
    cure_eccentric_status,
    get_combat_hit_chance,
    get_guts_survive_chance,
    get_smash_crit_chance,
    inflict_eccentric_status,
    use_backpack_item,
)

DEFAULT_ROLLING_HP_RATE = 4.5
DEFAULT_ROLLING_HEAL_RATE = 55.0
DEFAULT_ENEMY_ROLLING_HP_RATE = 40.0
INTRO_PHASE_DURATION = 0.55
PLAYER_FEEDBACK_DURATION = 0.85
ENEMY_FEEDBACK_DURATION = 0.90
HIT_FLASH_DURATION = 0.24
HIT_SHAKE_DURATION = 0.28
BASE_FLEE_CHANCE = 0.72
EASY_FLEE_CHANCE = 0.90
ECCENTRIC_COMBAT_DURATION_TURNS = 3


def roll_enemy_drop(enemy: EnemyState, rng: random.Random) -> str | None:
    """Rolls a low-probability item drop from the enemy's drop_pool."""
    if enemy.is_boss or enemy.drop_chance <= 0.0 or not enemy.drop_pool:
        return None
    if rng.random() < enemy.drop_chance:
        return rng.choice(enemy.drop_pool)
    return None


class CombatSession:
    """Solo turn-based battle with stepped cadence, safe Rolling HP, Prece, and Courage."""

    def __init__(
        self,
        player: PlayerState,
        enemy: EnemyState,
        items_catalog: dict[str, ItemData],
        prece_data: PreceNarrativeData | None = None,
        advantage: str = "neutral",
        rolling_hp_rate: float = DEFAULT_ROLLING_HP_RATE,
        rolling_heal_rate: float = DEFAULT_ROLLING_HEAL_RATE,
        enemy_rolling_hp_rate: float = DEFAULT_ENEMY_ROLLING_HP_RATE,
        rng: random.Random | None = None,
    ) -> None:
        self.player = player
        self.enemy = enemy
        self.items_catalog = items_catalog
        self.prece_data = prece_data if prece_data is not None else PreceNarrativeData()
        self.advantage = advantage
        self.rolling_hp_rate = max(1.0, float(rolling_hp_rate))
        self.rolling_heal_rate = max(1.0, float(rolling_heal_rate))
        self.enemy_rolling_hp_rate = max(1.0, float(enemy_rolling_hp_rate))
        self.rng = rng if rng is not None else random.Random()

        self.status: str = "ongoing"
        self.phase: str = "intro"
        self.phase_timer: float = INTRO_PHASE_DURATION
        self.turn_number: int = 1
        self.guarding: bool = False
        self.last_action_accepted: bool = True
        self.last_smash: bool = False
        self.last_guts_survived: bool = False
        self.last_prece_stage: int = 0
        self.dropped_item_id: str | None = None
        self.enemy_displayed_hp: float = float(enemy.hp)

        self.visual_events: list[CombatVisualEvent] = []
        self.enemy_hit_flash: float = 0.0
        self.enemy_shake_timer: float = 0.0
        self.player_hit_flash: float = 0.0
        self.player_shake_timer: float = 0.0

        self._player_free_first_turn: bool = advantage == "player_advantage"
        self._pending_enemy_turn: bool = advantage == "enemy_advantage"
        self._eccentric_turns_remaining: int = (
            ECCENTRIC_COMBAT_DURATION_TURNS
            if player.status == ECCENTRIC_STATUS_ID
            else 0
        )

        self.combat_log: list[str] = []
        if advantage == "player_advantage":
            self._append_log(
                f"Vantagem! Você surpreendeu {enemy.name} e age primeiro!"
            )
            self._emit_visual("center", "VANTAGEM!", "info", ttl=0.9)
        elif advantage == "enemy_advantage":
            self._append_log(
                f"Desvantagem! {enemy.name} atacou primeiro!"
            )
            self._emit_visual("center", "EMBOSCADA!", "status", ttl=0.9)
        else:
            self._append_log(f"{enemy.name} surge diante da Espada de Selamento!")

        if enemy.is_boss and self.prece_data.boss_intro_message:
            self._append_log(self.prece_data.boss_intro_message)

    @property
    def latest_message(self) -> str:
        return self.combat_log[-1] if self.combat_log else ""

    @property
    def can_player_act(self) -> bool:
        return self.status == "ongoing" and self.phase == "player_turn"

    @property
    def is_player_hp_rolling(self) -> bool:
        return self.player.displayed_hp > float(self.player.target_hp) + 0.05

    @property
    def is_player_in_mortal_danger(self) -> bool:
        if not self.is_player_hp_rolling:
            return False
        pending_drop = self.player.displayed_hp - float(self.player.target_hp)
        return (
            self.player.target_hp <= 0
            or self.player.target_hp <= int(self.player.max_hp * 0.25)
            or pending_drop >= 20.0
        )

    @property
    def is_enemy_hp_rolling(self) -> bool:
        return abs(self.enemy_displayed_hp - float(self.enemy.hp)) > 0.05

    def get_command_labels(self) -> list[str]:
        """Returns the bottom-left vertical command list with editable Prece label."""
        prece_label = self.prece_data.command_label or self.player.narrative_command_label
        return ["Atacar", prece_label, "Mochila", "Defender", "Fugir"]

    def _emit_visual(
        self, target: str, text: str, kind: str = "damage", ttl: float = 1.05
    ) -> None:
        self.visual_events.append(
            CombatVisualEvent(target=target, text=text, kind=kind, ttl=ttl, max_ttl=ttl)
        )

    def _append_log(self, *messages: str) -> list[str]:
        added = [msg for msg in messages if msg]
        self.combat_log.extend(added)
        return added

    def _ensure_actionable(self) -> bool:
        if not self.can_player_act:
            self.last_action_accepted = False
            return False
        self.last_action_accepted = True
        self.last_smash = False
        self.last_guts_survived = False
        return True

    def _freeze_hp_roll_safely(self) -> None:
        """Immediately halts any pending downward HP roll on victory or escape."""
        if self.player.displayed_hp > 0.0:
            safe_hp = max(1, int(math.ceil(self.player.displayed_hp)))
            if self.player.target_hp < safe_hp:
                self.player.target_hp = safe_hp
            self.player.displayed_hp = float(self.player.target_hp)

    def _on_victory(self, extra_logs: list[str]) -> list[str]:
        self.enemy.alive = False
        self.enemy.hp = 0
        self.status = "victory"
        self.phase = "victory"
        self.phase_timer = 0.0
        self._pending_enemy_turn = False
        self.guarding = False
        self._freeze_hp_roll_safely()
        self.dropped_item_id = roll_enemy_drop(self.enemy, self.rng)
        if self.dropped_item_id is not None:
            item = self.items_catalog.get(self.dropped_item_id)
            item_name = item.name if item is not None else self.dropped_item_id
            extra_logs.append(f"{self.enemy.name} deixou cair: {item_name}!")
        return self._append_log(*extra_logs)

    def _boss_barrier_active(self) -> bool:
        return (
            self.enemy.is_boss
            and self.enemy.prece_stages_required > 0
            and self.enemy.prece_stages_completed < self.enemy.prece_stages_required
        )

    def _after_player_action(self, logs: list[str]) -> list[str]:
        if self.enemy.is_defeated():
            logs.append(f"{self.enemy.name} foi derrotado!")
            return self._on_victory(logs)

        self.phase = "player_feedback"
        self.phase_timer = PLAYER_FEEDBACK_DURATION

        if self._player_free_first_turn:
            self._player_free_first_turn = False
            self._pending_enemy_turn = False
            self.turn_number += 1
            logs.append(f"{self.enemy.name} ainda está surpreso e perde a reação!")
            return self._append_log(*logs)

        self._pending_enemy_turn = True
        return self._append_log(*logs)

    def skip_feedback_phase(self) -> list[str]:
        """Fast-forwards the current non-terminal feedback or intro beat."""
        if self.status != "ongoing" or self.phase not in (
            "intro",
            "player_feedback",
            "enemy_feedback",
        ):
            return []
        return self.update(max(0.001, self.phase_timer + 0.001))

    def _update_visual_timers(self, dt: float) -> None:
        if self.enemy_hit_flash > 0.0:
            self.enemy_hit_flash = max(0.0, self.enemy_hit_flash - dt)
        if self.enemy_shake_timer > 0.0:
            self.enemy_shake_timer = max(0.0, self.enemy_shake_timer - dt)
        if self.player_hit_flash > 0.0:
            self.player_hit_flash = max(0.0, self.player_hit_flash - dt)
        if self.player_shake_timer > 0.0:
            self.player_shake_timer = max(0.0, self.player_shake_timer - dt)

        alive_events: list[CombatVisualEvent] = []
        for ev in self.visual_events:
            ev.ttl -= dt
            if ev.ttl > 0.0:
                alive_events.append(ev)
        self.visual_events = alive_events

        enemy_target = float(self.enemy.hp)
        if self.enemy_displayed_hp > enemy_target:
            self.enemy_displayed_hp = max(
                enemy_target,
                self.enemy_displayed_hp - self.enemy_rolling_hp_rate * dt,
            )
        elif self.enemy_displayed_hp < enemy_target:
            self.enemy_displayed_hp = min(
                enemy_target,
                self.enemy_displayed_hp + self.enemy_rolling_hp_rate * dt,
            )

    def update(self, dt: float) -> list[str]:
        """Advances stepped phases, enemy odometer, visual FX, and safe Rolling HP."""
        if dt <= 0.0:
            return []

        self._update_visual_timers(dt)
        if self.status != "ongoing":
            return []

        # Upward healing roll is always responsive regardless of feedback phase
        target = float(self.player.target_hp)
        if self.player.displayed_hp < target:
            self.player.displayed_hp = min(
                target, self.player.displayed_hp + self.rolling_heal_rate * dt
            )

        # Stepped feedback / intro beats: NEVER drain player HP while locked out of menu (AC-05)
        if self.phase in ("intro", "player_feedback", "enemy_feedback"):
            self.phase_timer -= dt
            if self.phase_timer <= 0.0:
                if self.phase in ("intro", "player_feedback") and self._pending_enemy_turn:
                    self._pending_enemy_turn = False
                    enemy_logs = self._resolve_enemy_turn()
                    self.phase = "enemy_feedback"
                    self.phase_timer = ENEMY_FEEDBACK_DURATION
                    return self._append_log(*enemy_logs)
                self.phase = "player_turn"
                self.phase_timer = 0.0
                self.guarding = False
            return []

        # Active player_turn: NOW downward Rolling HP drains at the solo-calibrated rate
        if self.phase == "player_turn" and self.player.displayed_hp > target:
            self.player.displayed_hp = max(
                target, self.player.displayed_hp - self.rolling_hp_rate * dt
            )

        if self.player.displayed_hp <= 0.0:
            self.player.displayed_hp = 0.0
            self.status = "defeat"
            self.phase = "defeat"
            self.phase_timer = 0.0
            return self._append_log(
                "O contador de HP chegou a zero! Você tombou na Caverna do Vazio..."
            )
        return []

    def player_attack(self) -> list[str]:
        """Executes a physical strike with Courage-based SMAAAASH!! crit chance."""
        if not self._ensure_actionable():
            return []

        logs: list[str] = []
        hit_chance = get_combat_hit_chance(self.player)
        if self.rng.random() >= hit_chance:
            self._emit_visual("enemy", "ERROU!", "miss")
            if self.player.status == ECCENTRIC_STATUS_ID:
                logs.append(
                    f"A {ECCENTRIC_STATUS_NAME} desviou seu golpe — você errou {self.enemy.name}!"
                )
            else:
                logs.append(f"Seu golpe da Espada de Selamento errou {self.enemy.name}!")
            return self._after_player_action(logs)

        base_damage = max(4, self.player.base_attack - self.enemy.defense)
        courage = self.player.effective_courage(self.items_catalog)
        crit_chance = get_smash_crit_chance(courage)

        if self.rng.random() < crit_chance:
            self.last_smash = True
            damage = max(base_damage + 1, round(base_damage * SMASH_DAMAGE_MULTIPLIER))
        else:
            damage = base_damage

        min_hp = 1 if self._boss_barrier_active() else 0
        dealt = self.enemy.take_damage(damage, min_hp=min_hp)

        self.enemy_hit_flash = HIT_FLASH_DURATION
        self.enemy_shake_timer = HIT_SHAKE_DURATION
        if self.last_smash:
            self._emit_visual("enemy", "SMAAAASH!!", "crit", ttl=1.15)
            self._emit_visual("enemy", f"-{dealt}", "crit", ttl=1.05)
            logs.append(
                f"SMAAAASH!! Golpe crítico da Espada de Selamento causa {dealt} de dano em {self.enemy.name}!"
            )
        else:
            self._emit_visual("enemy", f"-{dealt}", "damage")
            logs.append(
                f"Você ataca {self.enemy.name} causando {dealt} de dano."
            )

        if self._boss_barrier_active() and self.enemy.hp <= 1:
            self._emit_visual("enemy", "BARREIRA!", "info")
            barrier_msg = (
                self.enemy.normal_attack_barrier_message
                or f"A barreira de {self.enemy.name} permanece intacta! Use {self.prece_data.command_label} para selá-lo."
            )
            logs.append(barrier_msg)

        return self._after_player_action(logs)

    def player_prece(self) -> list[str]:
        """Executes the exclusive narrative command ('Prece'), central to the Final Boss climax."""
        if not self._ensure_actionable():
            return []

        logs: list[str] = []
        if self.enemy.is_boss and self.enemy.prece_stages_required > 0:
            self.enemy.prece_stages_completed += 1
            stage = self.enemy.prece_stages_completed
            self.last_prece_stage = stage
            self.enemy_hit_flash = HIT_FLASH_DURATION
            self.enemy_shake_timer = HIT_SHAKE_DURATION
            self._emit_visual(
                "enemy",
                f"PRECE {stage}/{self.enemy.prece_stages_required}!",
                "prece",
                ttl=1.2,
            )

            if stage - 1 < len(self.enemy.prece_messages):
                stage_msg = self.enemy.prece_messages[stage - 1]
            else:
                stage_msg = (
                    f"Sua {self.prece_data.command_label} ecoa pela Caverna do Vazio "
                    f"(estágio {stage}/{self.enemy.prece_stages_required})!"
                )
            logs.append(stage_msg)

            if stage >= self.enemy.prece_stages_required:
                if self.prece_data.boss_victory_message:
                    logs.append(self.prece_data.boss_victory_message)
                return self._on_victory(logs)

            stage_damage = max(
                1, self.enemy.max_hp // max(1, self.enemy.prece_stages_required)
            )
            self.enemy.take_damage(stage_damage, min_hp=1)
            return self._after_player_action(logs)

        heal_amount = max(0, self.prece_data.normal_battle_heal_amount)
        if heal_amount > 0:
            apply_player_heal(self.player, heal_amount, snap_displayed=False)
            self._emit_visual("player", f"+{heal_amount} HP", "heal")
        self._emit_visual("player", self.prece_data.command_label.upper(), "prece")

        if self.prece_data.normal_battle_messages:
            idx = (self.turn_number - 1) % len(self.prece_data.normal_battle_messages)
            logs.append(self.prece_data.normal_battle_messages[idx])
        else:
            logs.append(
                f"Você eleva uma {self.prece_data.command_label} silenciosa (+{heal_amount} HP)."
            )

        return self._after_player_action(logs)

    def player_use_item(self, slot_index: int) -> list[str]:
        """Uses a backpack item during combat (heal, status_cure, or burst_damage)."""
        if not self._ensure_actionable():
            return []

        ok, message, item = use_backpack_item(
            self.player, slot_index, self.items_catalog, in_combat=True
        )
        if not ok or item is None:
            self.last_action_accepted = False
            return self._append_log(message)

        logs = [message]
        if item.hp_restore > 0:
            self._emit_visual("player", f"+{item.hp_restore} HP", "heal")
        if item.cures_status:
            self._emit_visual("player", "LUCIDEZ!", "status")
        if item.burst_damage > 0:
            min_hp = 1 if self._boss_barrier_active() else 0
            dealt = self.enemy.take_damage(item.burst_damage, min_hp=min_hp)
            self.enemy_hit_flash = HIT_FLASH_DURATION
            self.enemy_shake_timer = HIT_SHAKE_DURATION
            self._emit_visual("enemy", f"-{dealt}", "damage")
            logs.append(f"{item.name} explode causando {dealt} de dano em {self.enemy.name}!")
            if self._boss_barrier_active() and self.enemy.hp <= 1:
                self._emit_visual("enemy", "BARREIRA!", "info")
                barrier_msg = (
                    self.enemy.normal_attack_barrier_message
                    or f"A barreira de {self.enemy.name} resiste! Use {self.prece_data.command_label}."
                )
                logs.append(barrier_msg)

        return self._after_player_action(logs)

    def player_defend(self) -> list[str]:
        """Raises defensive guard, halving incoming damage for the upcoming enemy turn."""
        if not self._ensure_actionable():
            return []
        self.guarding = True
        self._emit_visual("player", "DEFESA!", "info")
        logs = ["Você ergue a Espada de Selamento em defesa (dano reduzido pela metade)."]
        return self._after_player_action(logs)

    def player_flee(self) -> list[str]:
        """Attempts to flee from non-boss encounters."""
        if not self._ensure_actionable():
            return []
        if self.enemy.is_boss:
            self.last_action_accepted = False
            return self._append_log(
                f"Não há fuga diante de {self.enemy.name}! Enfrente o selamento."
            )

        flee_chance = EASY_FLEE_CHANCE if self.enemy.tier == "easy" else BASE_FLEE_CHANCE
        if self.rng.random() < flee_chance:
            self._freeze_hp_roll_safely()
            self.status = "fled"
            self.phase = "fled"
            self.phase_timer = 0.0
            return self._append_log("Você recuou estrategicamente pelo corredor da caverna.")

        self._emit_visual("player", "SEM FUGA!", "miss")
        logs = ["A tentativa de fuga falhou!"]
        return self._after_player_action(logs)

    def _choose_enemy_attack(self) -> EnemyAttackData:
        if self.enemy.attacks:
            return self.rng.choice(self.enemy.attacks)
        return EnemyAttackData(
            id="investida",
            name="Investida do Vazio",
            damage=self.enemy.attack_power,
            message=f"{self.enemy.name} avança contra você!",
        )

    def _resolve_enemy_turn(self) -> list[str]:
        logs: list[str] = []
        attack = self._choose_enemy_attack()

        raw_damage = max(1, attack.damage - self.player.base_defense)
        damage = max(1, raw_damage // 2) if self.guarding else raw_damage

        previous_target = self.player.target_hp
        new_target = previous_target - damage

        # Courage (Guts) willpower 1 HP survival on mortal blow from HP > 1
        if previous_target > 1 and new_target <= 0:
            courage = self.player.effective_courage(self.items_catalog)
            if self.rng.random() < get_guts_survive_chance(courage):
                new_target = 1
                self.last_guts_survived = True

        self.player.target_hp = max(0, new_target)
        self.player_hit_flash = HIT_FLASH_DURATION
        self.player_shake_timer = HIT_SHAKE_DURATION
        self._emit_visual("player", f"-{damage}", "damage")

        guard_note = " (reduzido pela defesa)" if self.guarding else ""
        if attack.message:
            logs.append(f"{attack.message} (-{damage} HP{guard_note})")
        else:
            logs.append(f"{self.enemy.name} usa {attack.name} (-{damage} HP{guard_note}).")

        if self.last_guts_survived:
            self._emit_visual("player", "1 HP!", "guts", ttl=1.2)
            logs.append(
                "CORAGEM! Você resistiu ao golpe mortal na força de vontade e ficou com 1 HP!"
            )

        # Safe eccentric status affliction (never locks out player turns)
        if (
            attack.inflicts_status is not None
            and attack.status_chance > 0.0
            and self.rng.random() < attack.status_chance
        ):
            status_msg = inflict_eccentric_status(self.player, attack.inflicts_status)
            self._eccentric_turns_remaining = ECCENTRIC_COMBAT_DURATION_TURNS
            if status_msg:
                self._emit_visual("player", "VERTIGEM!", "status")
                logs.append(status_msg)
        elif self.player.status == ECCENTRIC_STATUS_ID:
            self._eccentric_turns_remaining -= 1
            if self._eccentric_turns_remaining <= 0:
                cure_eccentric_status(self.player)
                logs.append(f"A {ECCENTRIC_STATUS_NAME} se dissipa naturalmente.")

        self.guarding = False
        self.turn_number += 1
        return logs
