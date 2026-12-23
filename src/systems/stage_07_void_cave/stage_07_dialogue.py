"""Branching dialogue engine for Stage 07 (Caverna do Vazio)."""
from dataclasses import dataclass

from src.entities.stage_07_void_cave.stage_07_models import (
    DialogueChoice,
    DialogueNode,
    DialogueTree,
    EnemyState,
    PlayerSurvivalState,
)


@dataclass(frozen=True)
class DialogueStepResult:
    """Result of choosing one option inside an active dialogue."""

    outcome: str
    response_text: str
    ended: bool
    consumed_item_id: str | None = None
    enemy: EnemyState | None = None
    next_node_id: str | None = None


class DialogueEngine:
    """Navigates declarative DialogueTree definitions for non-violent encounters."""

    def __init__(self, dialogues: dict[str, DialogueTree]) -> None:
        self._dialogues = dialogues
        self._current_tree: DialogueTree | None = None
        self._current_node_id: str | None = None
        self.enemy: EnemyState | None = None
        self.last_response_text: str = ""

    @property
    def active(self) -> bool:
        return self._current_tree is not None and self._current_node_id is not None

    @property
    def current_node(self) -> DialogueNode | None:
        if not self.active or self._current_tree is None or self._current_node_id is None:
            return None
        return self._current_tree.nodes[self._current_node_id]

    def start(self, dialogue_id: str, enemy: EnemyState | None = None) -> DialogueNode:
        """Opens a dialogue tree at its start node."""
        if dialogue_id not in self._dialogues:
            raise KeyError(f"Unknown dialogue_id '{dialogue_id}'.")
        tree = self._dialogues[dialogue_id]
        self._current_tree = tree
        self._current_node_id = tree.start_node_id
        self.enemy = enemy
        self.last_response_text = ""
        return tree.nodes[tree.start_node_id]

    def close(self) -> None:
        """Closes the active dialogue session."""
        self._current_tree = None
        self._current_node_id = None
        self.enemy = None

    @staticmethod
    def is_choice_available(
        choice: DialogueChoice, player: PlayerSurvivalState
    ) -> bool:
        """Returns True if the player satisfies the choice's item requirement."""
        if choice.required_item_id is None:
            return True
        return player.has_item(choice.required_item_id)

    def get_choices_with_availability(
        self, player: PlayerSurvivalState
    ) -> list[tuple[DialogueChoice, bool]]:
        """Returns current node choices paired with whether the player can pick them."""
        node = self.current_node
        if node is None:
            return []
        return [
            (choice, self.is_choice_available(choice, player))
            for choice in node.choices
        ]

    def _resolve_choice(
        self, node: DialogueNode, choice_key: int | str
    ) -> DialogueChoice:
        if isinstance(choice_key, int):
            if 0 <= choice_key < len(node.choices):
                return node.choices[choice_key]
            raise IndexError(f"Dialogue choice index {choice_key} out of range.")
        for choice in node.choices:
            if choice.id == choice_key:
                return choice
        raise KeyError(f"Dialogue choice '{choice_key}' not found in node '{node.id}'.")

    def select_choice(
        self, choice_key: int | str, player: PlayerSurvivalState
    ) -> DialogueStepResult:
        """Applies the chosen dialogue reply and transitions or ends the session."""
        node = self.current_node
        if node is None or self._current_tree is None:
            return DialogueStepResult(
                outcome="closed",
                response_text="",
                ended=True,
            )

        choice = self._resolve_choice(node, choice_key)
        if not self.is_choice_available(choice, player):
            msg = "Você não possui o item necessário para esta oferta."
            self.last_response_text = msg
            return DialogueStepResult(
                outcome="blocked",
                response_text=msg,
                ended=False,
                enemy=self.enemy,
                next_node_id=self._current_node_id,
            )

        consumed_item_id: str | None = None
        if choice.consume_item and choice.required_item_id is not None:
            player.consume_item(choice.required_item_id, 1)
            consumed_item_id = choice.required_item_id

        self.last_response_text = choice.response_text
        target_enemy = self.enemy

        if choice.outcome == "continue" and choice.next_node_id is not None:
            if choice.next_node_id not in self._current_tree.nodes:
                raise KeyError(
                    f"Dialogue '{self._current_tree.id}' references missing node '{choice.next_node_id}'."
                )
            self._current_node_id = choice.next_node_id
            return DialogueStepResult(
                outcome="continue",
                response_text=choice.response_text,
                ended=False,
                consumed_item_id=consumed_item_id,
                enemy=target_enemy,
                next_node_id=choice.next_node_id,
            )

        if choice.outcome == "pacify" and target_enemy is not None:
            target_enemy.pacified = True

        self.close()
        return DialogueStepResult(
            outcome=choice.outcome,
            response_text=choice.response_text,
            ended=True,
            consumed_item_id=consumed_item_id,
            enemy=target_enemy,
        )
