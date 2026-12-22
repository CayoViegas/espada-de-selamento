"""Turn-based surgical combat engine for Stage 07 (Caverna do Vazio)."""
import random

from src.entities.stage_07_void_cave.stage_07_models import (
    BodyPartState,
    EnemyAttackData,
    EnemyState,
    ItemData,
    PlayerSurvivalState,
)
from src.systems.stage_07_void_cave.stage_07_survival import (
    COIN_HEADS,
    COIN_TAILS,
    CoinFlipChallenge,
    CoinFlipResult,
    apply_combat_turn_attrition,
    can_use_heavy_strike,
    cripple_limb,
    get_accuracy_penalty,
    get_attack_damage_multiplier,
    inflict_bleeding,
    inflict_infection,
    is_player_dead,
    resolve_coin_flip,
    use_item,
)

BASE_STRIKE_DAMAGE = 18
BASE_HEAVY_STRIKE_DAMAGE = 30
HEAD_EXPOSED_HIT_BONUS = 0.35
BASE_FLEE_CHANCE = 0.50
FLEE_ENEMY_LEGS_BONUS = 0.30
FLEE_PLAYER_LEGS_PENALTY = 0.30
PRE_COMBAT_TRAP_TORSO_DAMAGE = 10

__all__ = [
    "COIN_HEADS",
    "COIN_TAILS",
    "CoinFlipChallenge",
    "CoinFlipResult",
    "CombatSession",
    "resolve_coin_flip",
]


class CombatSession:
    """Manages one Zero-XP surgical turn-based battle in Stage 07."""

    def __init__(
        self,
        player: PlayerSurvivalState,
        enemy: EnemyState,
        items_catalog: dict[str, ItemData],
        ambient_darkness: float = 0.75,
        rng: random.Random | None = None,
    ) -> None:
        self.player = player
        self.enemy = enemy
        self.items_catalog = items_catalog
        self.ambient_darkness = ambient_darkness
        self.rng = rng if rng is not None else random.Random()

        self.status: str = "ongoing"
        self.turn_number: int = 1
        self.guarding: bool = False
        self.pending_telegraph: EnemyAttackData | None = None
        self.pending_coin_flip: CoinFlipChallenge | None = None
        self.pending_coin_flip_attack: EnemyAttackData | None = None
        self.last_action_accepted: bool = True
        self.xp_gained: int = 0
        self.combat_log: list[str] = [
            f"Encontro na Caverna do Vazio: {enemy.name} bloqueia seu caminho! "
            "(Combates não concedem XP — sobreviva gastando o mínimo possível.)"
        ]

        self._apply_pre_combat_trap_state()

    def _apply_pre_combat_trap_state(self) -> None:
        if not self.enemy.legs_severed_pre_combat:
            return
        for part in self.enemy.parts:
            if part.role == "legs" or part.id == "legs":
                part.hp = 0
            elif part.role == "torso" and part.hp == part.max_hp:
                part.take_damage(min(PRE_COMBAT_TRAP_TORSO_DAMAGE, max(0, part.max_hp - 1)))
        self._append_log(
            f"{self.enemy.name} inicia o combate com as pernas mutiladas pela Armadilha de Garra!"
        )

    def _append_log(self, *messages: str) -> list[str]:
        added = [msg for msg in messages if msg]
        self.combat_log.extend(added)
        return added

    def can_heavy_strike(self) -> bool:
        return can_use_heavy_strike(self.player)

    def enemy_legs_destroyed(self) -> bool:
        return any(
            (part.role == "legs" or part.id == "legs") and part.destroyed
            for part in self.enemy.parts
        )

    def get_target_hit_chance(self, part_id: str, heavy: bool = False) -> float:
        part = self.enemy.get_part(part_id)
        if part is None:
            return 0.0
        chance = part.hit_chance
        if part.role == "head" and self.enemy_legs_destroyed():
            chance = min(0.95, chance + HEAD_EXPOSED_HIT_BONUS)
        if heavy:
            chance -= 0.10
        chance -= get_accuracy_penalty(self.player)
        return max(0.15, min(0.98, chance))

    def get_flee_chance(self) -> float:
        chance = BASE_FLEE_CHANCE
        if self.enemy_legs_destroyed():
            chance += FLEE_ENEMY_LEGS_BONUS
        if self.player.legs_crippled:
            chance -= FLEE_PLAYER_LEGS_PENALTY
        return max(0.10, min(0.95, chance))

    def get_live_parts(self) -> list[BodyPartState]:
        return [part for part in self.enemy.parts if not part.destroyed]

    def _ensure_actionable(self) -> bool:
        if self.status != "ongoing":
            self.last_action_accepted = False
            return False
        self.last_action_accepted = True
        return True

    def player_strike(self, part_id: str) -> list[str]:
        """Standard one-handed strike with the Espada de Selamento."""
        if not self._ensure_actionable():
            return []
        return self._execute_player_attack(part_id, base_damage=BASE_STRIKE_DAMAGE, heavy=False)

    def player_heavy_strike(self, part_id: str) -> list[str]:
        """Two-handed heavy strike with the Espada de Selamento (blocked if arm crippled)."""
        if not self._ensure_actionable():
            return []
        if not self.can_heavy_strike():
            self.last_action_accepted = False
            return self._append_log(
                "Golpe Pesado indisponível: seu braço direito está comprometido!"
            )
        return self._execute_player_attack(
            part_id, base_damage=BASE_HEAVY_STRIKE_DAMAGE, heavy=True
        )

    def _execute_player_attack(
        self, part_id: str, base_damage: int, heavy: bool
    ) -> list[str]:
        part = self.enemy.get_part(part_id)
        if part is None or part.destroyed:
            self.last_action_accepted = False
            return self._append_log("Alvo inválido ou parte do corpo já destruída.")

        logs: list[str] = []
        hit_chance = self.get_target_hit_chance(part_id, heavy=heavy)
        strike_name = (
            "Golpe Pesado da Espada de Selamento"
            if heavy
            else "Golpe da Espada de Selamento"
        )

        if self.rng.random() <= hit_chance:
            damage = max(1, round(base_damage * get_attack_damage_multiplier(self.player)))
            dealt = part.take_damage(damage)
            logs.append(f"{strike_name} atingiu {part.name} causando {dealt} de dano!")
            if part.destroyed:
                logs.extend(self._handle_part_destroyed(part))
        else:
            logs.append(f"{strike_name} errou {part.name}!")

        if self.enemy.is_defeated():
            self.enemy.alive = False
            self.status = "victory"
            self.xp_gained = 0
            self.pending_telegraph = None
            logs.append(
                f"{self.enemy.name} foi abatido. Nenhum XP foi ganho — "
                "na Caverna do Vazio, lutar apenas consome seus recursos."
            )
            return self._append_log(*logs)

        logs.extend(self._resolve_enemy_turn())
        return self._append_log(*logs)

    def _handle_part_destroyed(self, part: BodyPartState) -> list[str]:
        logs = [f"{part.name} de {self.enemy.name}: {part.destroyed_label}!"]
        if part.disables_attack_ids:
            logs.append("Os ataques ligados a essa parte foram desabilitados!")
        if part.role == "legs":
            logs.append("Sem pernas, a cabeça do inimigo ficou exposta e fugir é mais fácil!")

        if self.pending_telegraph is not None:
            active_ids = {atk.id for atk in self.enemy.active_attacks()}
            if self.pending_telegraph.id not in active_ids:
                logs.append(
                    f"O ataque telegrafado ({self.pending_telegraph.name}) foi interrompido!"
                )
                self.pending_telegraph = None
        return logs

    def player_guard(self) -> list[str]:
        """Raises guard: halves standard damage and completely negates telegraphed coin flips."""
        if not self._ensure_actionable():
            return []
        self.guarding = True
        logs = ["Você ergue a Espada de Selamento em guarda defensiva (Guardar)."]
        logs.extend(self._resolve_enemy_turn())
        self.guarding = False
        return self._append_log(*logs)

    def player_use_item(self, item_id: str) -> list[str]:
        """Uses a survival consumable during combat."""
        if not self._ensure_actionable():
            return []
        item = self.items_catalog.get(item_id)
        if item is None:
            self.last_action_accepted = False
            return self._append_log("Item desconhecido.")

        used, message = use_item(self.player, item, in_combat=True)
        if not used:
            self.last_action_accepted = False
            return self._append_log(message)

        logs = [message]
        logs.extend(self._resolve_enemy_turn())
        return self._append_log(*logs)

    def player_flee(self) -> list[str]:
        """Attempts to flee combat; odds depend on enemy and player leg integrity."""
        if not self._ensure_actionable():
            return []
        if self.rng.random() < self.get_flee_chance():
            self.status = "fled"
            self.pending_telegraph = None
            return self._append_log(
                "Você escapou do combate pelas sombras da Caverna do Vazio."
            )

        logs = ["Tentativa de fuga falhou!"]
        logs.extend(self._resolve_enemy_turn())
        return self._append_log(*logs)

    def _resolve_enemy_turn(self) -> list[str]:
        logs: list[str] = []
        active_attacks = self.enemy.active_attacks()

        if self.pending_telegraph is not None:
            telegraphed = self.pending_telegraph
            self.pending_telegraph = None
            active_ids = {atk.id for atk in active_attacks}

            if telegraphed.id in active_ids:
                if self.guarding:
                    logs.append(
                        f"Sua guarda anulou completamente {telegraphed.name}! "
                        "Nenhum Cara ou Coroa foi necessário."
                    )
                    logs.extend(self._finish_turn_attrition())
                    return logs

                if telegraphed.is_coin_flip:
                    self.status = "awaiting_coin_flip"
                    self.pending_coin_flip_attack = telegraphed
                    self.pending_coin_flip = CoinFlipChallenge(
                        title=f"Cara ou Coroa: {telegraphed.name}",
                        description=(
                            f"{self.enemy.name} dispara {telegraphed.name}! "
                            "Escolha CARA ou COROA (ou gaste uma Moeda da Sorte)."
                        ),
                        source="combat",
                    )
                    logs.append(
                        f"{self.enemy.name} executa {telegraphed.name}! "
                        "Aposta de Cara ou Coroa iniciada!"
                    )
                    return logs

                logs.extend(self._apply_standard_enemy_attack(telegraphed))
                logs.extend(self._finish_turn_attrition())
                return logs

        if not active_attacks:
            logs.append(f"{self.enemy.name} tenta reagir, mas não tem membros úteis para atacar.")
            logs.extend(self._finish_turn_attrition())
            return logs

        coin_flip_attacks = [atk for atk in active_attacks if atk.is_coin_flip]
        standard_attacks = [atk for atk in active_attacks if not atk.is_coin_flip]

        should_telegraph = bool(coin_flip_attacks) and (
            not standard_attacks or self.turn_number % 2 == 1
        )
        if should_telegraph:
            chosen = self.rng.choice(coin_flip_attacks)
            self.pending_telegraph = chosen
            warning = (
                chosen.telegraph_text
                or f"{self.enemy.name} prepara {chosen.name}! (Use GUARDAR no próximo turno)"
            )
            logs.append(f"AVISO: {warning}")
        else:
            chosen = self.rng.choice(standard_attacks)
            logs.extend(self._apply_standard_enemy_attack(chosen))

        logs.extend(self._finish_turn_attrition())
        return logs

    def _apply_standard_enemy_attack(self, attack: EnemyAttackData) -> list[str]:
        logs: list[str] = []
        damage = max(1, attack.damage // 2) if self.guarding else attack.damage
        self.player.hp = max(0.0, self.player.hp - damage)
        guard_note = " (reduzido pela Guarda)" if self.guarding else ""
        logs.append(
            f"{self.enemy.name} usou {attack.name} causando {damage} de dano{guard_note}."
        )

        if not self.guarding:
            if attack.inflicts_bleeding:
                msg = inflict_bleeding(self.player)
                if msg:
                    logs.append(msg)
            if attack.inflicts_infection:
                logs.append(inflict_infection(self.player))
            if attack.cripples_limb:
                msg = cripple_limb(self.player, attack.cripples_limb)
                if msg:
                    logs.append(msg)
        return logs

    def resolve_pending_coin_flip(
        self,
        choice: str,
        use_lucky_coin: bool = False,
    ) -> CoinFlipResult:
        """Resolves an active combat Coin Flip challenge and finishes the turn."""
        if (
            self.status != "awaiting_coin_flip"
            or self.pending_coin_flip is None
            or self.pending_coin_flip_attack is None
        ):
            raise RuntimeError("Não há desafio de Cara ou Coroa pendente neste combate.")

        attack = self.pending_coin_flip_attack
        result = self.pending_coin_flip.resolve(
            choice=choice,
            player=self.player,
            use_lucky_coin=use_lucky_coin,
            rng=self.rng,
        )
        logs = [result.message]

        if result.won:
            logs.append(
                f"Você escapou por pouco de {attack.name} com a Espada de Selamento!"
            )
        else:
            if attack.coin_flip_lethal:
                self.player.hp = 0.0
                logs.append(f"{attack.name} consumiu sua vida instantaneamente!")
            else:
                damage = attack.coin_flip_damage or attack.damage
                self.player.hp = max(0.0, self.player.hp - damage)
                logs.append(f"{attack.name} atingiu em cheio causando {damage} de dano!")
            if attack.cripples_limb:
                msg = cripple_limb(self.player, attack.cripples_limb)
                if msg:
                    logs.append(msg)
            if attack.inflicts_bleeding:
                msg = inflict_bleeding(self.player)
                if msg:
                    logs.append(msg)
            if attack.inflicts_infection:
                logs.append(inflict_infection(self.player))

        self.pending_coin_flip = None
        self.pending_coin_flip_attack = None
        self.guarding = False

        if not is_player_dead(self.player):
            self.status = "ongoing"
            logs.extend(self._finish_turn_attrition())
        else:
            self.status = "defeat"
            logs.append("Você tombou na Caverna do Vazio...")

        self._append_log(*logs)
        return result

    def _finish_turn_attrition(self) -> list[str]:
        logs = apply_combat_turn_attrition(
            self.player, ambient_darkness=self.ambient_darkness
        )
        if is_player_dead(self.player):
            self.status = "defeat"
            logs.append("Você tombou na Caverna do Vazio...")
        else:
            self.turn_number += 1
        return logs
