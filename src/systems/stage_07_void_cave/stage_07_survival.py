"""Functional damage, coupled attrition, item usage, and Coin Flip rules for Stage 07."""
from dataclasses import dataclass
import random

from src.entities.stage_07_void_cave.stage_07_models import ItemData, PlayerSurvivalState

COIN_HEADS = "CARA"
COIN_TAILS = "COROA"
VALID_COIN_SIDES = (COIN_HEADS, COIN_TAILS)

CRITICAL_HUNGER_THRESHOLD = 25.0
LOW_MIND_THRESHOLD = 25.0

HUNGER_DRAIN_PER_SEC = 0.45
HUNGER_DRAIN_PER_TURN = 2.0
DARKNESS_MIND_DRAIN_PER_SEC = 1.1
DARKNESS_MIND_DRAIN_PER_TURN = 3.0
TORCH_BURN_PER_TURN = 4.0

BLEEDING_EXPLORATION_INTERVAL = 3.0
BLEEDING_EXPLORATION_DAMAGE = 3.0
BLEEDING_COMBAT_DAMAGE = 6.0

INFECTION_EXPLORATION_INTERVAL = 8.0
MAX_INFECTION_STAGE = 5


@dataclass(frozen=True)
class CoinFlipResult:
    """Outcome of a single or Lucky Coin-mitigated Coin Flip."""

    choice: str
    rolls: tuple[str, ...]
    won: bool
    used_lucky_coin: bool
    message: str


@dataclass
class CoinFlipChallenge:
    """Interactive Coin Flip challenge usable in both combat and map risk events."""

    title: str
    description: str
    source: str = "combat"
    resolved: bool = False
    result: CoinFlipResult | None = None

    def resolve(
        self,
        choice: str,
        player: PlayerSurvivalState,
        use_lucky_coin: bool = False,
        rng: random.Random | None = None,
    ) -> CoinFlipResult:
        """Resolves the coin flip, optionally consuming one Lucky Coin for two tosses."""
        result = resolve_coin_flip(
            choice=choice,
            player=player,
            use_lucky_coin=use_lucky_coin,
            rng=rng,
        )
        self.result = result
        self.resolved = True
        return result


def resolve_coin_flip(
    choice: str,
    player: PlayerSurvivalState,
    use_lucky_coin: bool = False,
    rng: random.Random | None = None,
) -> CoinFlipResult:
    """Resolves a Cara ou Coroa roll with optional Lucky Coin double toss."""
    normalized = choice.strip().upper()
    if normalized not in VALID_COIN_SIDES:
        raise ValueError(f"Escolha inválida para Cara ou Coroa: '{choice}'.")

    roller = rng if rng is not None else random.Random()
    used_lucky = bool(use_lucky_coin and player.consume_item("lucky_coin", 1))
    toss_count = 2 if used_lucky else 1
    rolls = tuple(roller.choice(VALID_COIN_SIDES) for _ in range(toss_count))
    won = normalized in rolls

    rolls_text = " / ".join(rolls)
    prefix = "Moeda da Sorte ativada! " if used_lucky else ""
    if won:
        message = f"{prefix}Resultado: {rolls_text}. Você venceu a aposta ({normalized})!"
    else:
        message = f"{prefix}Resultado: {rolls_text}. A aposta ({normalized}) falhou!"

    return CoinFlipResult(
        choice=normalized,
        rolls=rolls,
        won=won,
        used_lucky_coin=used_lucky,
        message=message,
    )


def is_player_dead(player: PlayerSurvivalState) -> bool:
    return player.hp <= 0.0


def can_use_heavy_strike(player: PlayerSurvivalState) -> bool:
    return not player.right_arm_crippled


def get_move_speed_multiplier(player: PlayerSurvivalState) -> float:
    return 0.55 if player.legs_crippled else 1.0


def get_attack_damage_multiplier(player: PlayerSurvivalState) -> float:
    multiplier = 1.0
    if player.right_arm_crippled:
        multiplier *= 0.60
    if player.hunger <= CRITICAL_HUNGER_THRESHOLD:
        multiplier *= 0.80
    return multiplier


def get_accuracy_penalty(player: PlayerSurvivalState) -> float:
    return 0.15 if player.mind <= LOW_MIND_THRESHOLD else 0.0


def get_distortion_level(player: PlayerSurvivalState) -> float:
    if player.mind > LOW_MIND_THRESHOLD:
        return 0.0
    severity = (LOW_MIND_THRESHOLD - max(0.0, player.mind)) / LOW_MIND_THRESHOLD
    return 0.35 + 0.65 * severity


def get_active_conditions(player: PlayerSurvivalState) -> list[tuple[str, str]]:
    """Returns active functional afflictions as (label, practical_effect) pairs."""
    conditions: list[tuple[str, str]] = []
    if player.bleeding:
        conditions.append(
            ("Sangramento", "Perde HP continuamente; use Atadura de Linho.")
        )
    if player.infected:
        stage = max(1, player.infection_stage)
        conditions.append(
            (
                f"Corrupção do Vazio (Est. {stage})",
                "Agrava com o tempo e drena HP/Mente; use Erva Purificadora.",
            )
        )
    if player.right_arm_crippled:
        conditions.append(
            (
                "Braço Comprometido",
                "Bloqueia Golpe Pesado e reduz dano da Espada de Selamento.",
            )
        )
    if player.legs_crippled:
        conditions.append(
            (
                "Pernas Feridas",
                "Reduz velocidade na caverna e chance de fuga em combate.",
            )
        )
    if player.hunger <= CRITICAL_HUNGER_THRESHOLD:
        conditions.append(
            (
                "Fome Crítica",
                "HP máximo reduzido e ataque enfraquecido; coma Carne Seca.",
            )
        )
    if player.mind <= LOW_MIND_THRESHOLD:
        conditions.append(
            (
                "Mente Abalada",
                "Distorção do Vazio e menor precisão; acenda Tocha Rúnica.",
            )
        )
    return conditions


def inflict_bleeding(player: PlayerSurvivalState) -> str | None:
    if player.bleeding:
        return None
    player.bleeding = True
    return "Você sofreu Sangramento! Use uma Atadura de Linho para estancar."


def inflict_infection(player: PlayerSurvivalState) -> str:
    player.infected = True
    player.infection_stage = min(MAX_INFECTION_STAGE, max(1, player.infection_stage + 1))
    return (
        f"Corrupção do Vazio infiltrada (Estágio {player.infection_stage})! "
        "Use Erva Purificadora."
    )


def cripple_limb(player: PlayerSurvivalState, limb: str) -> str | None:
    if limb == "right_arm" and not player.right_arm_crippled:
        player.right_arm_crippled = True
        return (
            "Seu braço direito foi comprometido! Golpe Pesado bloqueado e dano reduzido."
        )
    if limb == "legs" and not player.legs_crippled:
        player.legs_crippled = True
        return "Suas pernas foram feridas! Movimento na caverna e fuga reduzidos."
    return None


def use_item(
    player: PlayerSurvivalState,
    item: ItemData,
    in_combat: bool = False,
) -> tuple[bool, str]:
    """Consumes one survival consumable and applies its healing/relief effects."""
    if not player.has_item(item.id, 1):
        return False, f"Você não possui {item.name}."

    if item.category != "consumable":
        if item.is_lucky_coin:
            return False, "A Moeda da Sorte só pode ser gasta durante um Cara ou Coroa."
        if item.is_trap:
            return False, "A Armadilha de Garra deve ser armada no chão durante a exploração."
        return False, f"{item.name} não pode ser consumido diretamente."

    if not in_combat and not item.usable_in_exploration:
        return False, f"{item.name} não pode ser usado agora."

    player.consume_item(item.id, 1)
    effects: list[str] = []

    if item.cures_bleeding and player.bleeding:
        player.bleeding = False
        effects.append("Sangramento estancado")
    if item.cures_infection and player.infected:
        player.infected = False
        player.infection_stage = 0
        effects.append("Corrupção do Vazio purificada")
    if item.hunger_restore > 0.0:
        player.hunger = min(100.0, player.hunger + item.hunger_restore)
        effects.append(f"+{int(item.hunger_restore)} Fome")
    if item.hp_restore > 0.0:
        player.hp = min(player.effective_max_hp, player.hp + item.hp_restore)
        effects.append(f"+{int(item.hp_restore)} HP")
    if item.mind_restore > 0.0:
        player.mind = min(100.0, player.mind + item.mind_restore)
        effects.append(f"+{int(item.mind_restore)} Mente")
    if item.torch_duration > 0.0:
        player.torch_timer += item.torch_duration
        effects.append(f"Tocha Rúnica acesa (+{int(item.torch_duration)}s)")

    summary = ", ".join(effects) if effects else "sem efeito adicional"
    return True, f"Usou {item.name}: {summary}."


def apply_combat_turn_attrition(
    player: PlayerSurvivalState,
    ambient_darkness: float = 0.75,
) -> list[str]:
    """Applies per-turn hunger, Void darkness/torch, bleeding, and infection ticks."""
    logs: list[str] = []

    player.hunger = max(0.0, player.hunger - HUNGER_DRAIN_PER_TURN)
    if player.hp > player.effective_max_hp:
        player.hp = player.effective_max_hp

    if player.torch_timer > 0.0:
        player.torch_timer = max(0.0, player.torch_timer - TORCH_BURN_PER_TURN)
        if player.torch_timer == 0.0:
            logs.append("Sua Tocha Rúnica se apagou durante o combate!")
    else:
        mind_loss = DARKNESS_MIND_DRAIN_PER_TURN * max(0.5, ambient_darkness)
        player.mind = max(0.0, player.mind - mind_loss)

    if player.bleeding:
        player.hp = max(0.0, player.hp - BLEEDING_COMBAT_DAMAGE)
        logs.append(f"Sangramento drena {int(BLEEDING_COMBAT_DAMAGE)} de HP.")

    if player.infected:
        player.infection_stage = min(
            MAX_INFECTION_STAGE, max(1, player.infection_stage) + 1
        )
        hp_loss = 3.0 + player.infection_stage * 2.0
        mind_loss = 2.0 + player.infection_stage
        player.hp = max(0.0, player.hp - hp_loss)
        player.mind = max(0.0, player.mind - mind_loss)
        logs.append(
            f"Corrupção do Vazio (Est. {player.infection_stage}) drena "
            f"{int(hp_loss)} HP e {int(mind_loss)} Mente."
        )

    return logs


class SurvivalSystem:
    """Tracks continuous exploration attrition and periodic affliction timers."""

    def __init__(self) -> None:
        self._bleed_timer: float = 0.0
        self._infection_timer: float = 0.0

    def reset_timers(self) -> None:
        self._bleed_timer = 0.0
        self._infection_timer = 0.0

    def update_exploration(
        self,
        player: PlayerSurvivalState,
        dt: float,
        ambient_darkness: float = 0.75,
    ) -> list[str]:
        """Advances hunger, Void darkness/torch, bleeding, and infection over dt seconds."""
        if dt <= 0.0 or is_player_dead(player):
            return []

        events: list[str] = []

        player.hunger = max(0.0, player.hunger - HUNGER_DRAIN_PER_SEC * dt)
        if player.hp > player.effective_max_hp:
            player.hp = player.effective_max_hp

        if player.torch_timer > 0.0:
            player.torch_timer = max(0.0, player.torch_timer - dt)
            if player.torch_timer == 0.0:
                events.append(
                    "Sua Tocha Rúnica se apagou. A escuridão da Caverna do Vazio avança!"
                )
        elif ambient_darkness > 0.0:
            mind_loss = DARKNESS_MIND_DRAIN_PER_SEC * ambient_darkness * dt
            player.mind = max(0.0, player.mind - mind_loss)

        if player.bleeding:
            self._bleed_timer += dt
            while self._bleed_timer >= BLEEDING_EXPLORATION_INTERVAL:
                self._bleed_timer -= BLEEDING_EXPLORATION_INTERVAL
                player.hp = max(0.0, player.hp - BLEEDING_EXPLORATION_DAMAGE)
                events.append(
                    f"Sangramento drena {int(BLEEDING_EXPLORATION_DAMAGE)} de HP."
                )
        else:
            self._bleed_timer = 0.0

        if player.infected:
            self._infection_timer += dt
            while self._infection_timer >= INFECTION_EXPLORATION_INTERVAL:
                self._infection_timer -= INFECTION_EXPLORATION_INTERVAL
                player.infection_stage = min(
                    MAX_INFECTION_STAGE, max(1, player.infection_stage) + 1
                )
                hp_loss = 2.0 + player.infection_stage
                mind_loss = 2.0
                player.hp = max(0.0, player.hp - hp_loss)
                player.mind = max(0.0, player.mind - mind_loss)
                events.append(
                    f"A Corrupção do Vazio se agrava (Estágio {player.infection_stage}): "
                    f"-{int(hp_loss)} HP, -{int(mind_loss)} Mente."
                )
        else:
            self._infection_timer = 0.0

        return events
