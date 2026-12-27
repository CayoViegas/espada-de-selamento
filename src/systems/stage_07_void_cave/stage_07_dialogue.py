"""Cave inscription and narrative text reader for Stage 07 (Caverna do Vazio)."""
from src.entities.stage_07_void_cave.stage_07_models import InscriptionText


class InscriptionReader:
    """Steps line-by-line through declarative Portuguese cave inscriptions."""

    def __init__(self, inscriptions: dict[str, InscriptionText]) -> None:
        self._inscriptions = inscriptions
        self._current: InscriptionText | None = None
        self.current_line_index: int = 0

    @property
    def active(self) -> bool:
        return self._current is not None

    @property
    def current_inscription(self) -> InscriptionText | None:
        return self._current

    @property
    def current_line(self) -> str | None:
        if self._current is None:
            return None
        if 0 <= self.current_line_index < len(self._current.lines):
            return self._current.lines[self.current_line_index]
        return None

    def start(self, dialogue_id: str) -> InscriptionText:
        """Opens an inscription by id at its first line."""
        if dialogue_id not in self._inscriptions:
            raise KeyError(f"Unknown inscription dialogue_id '{dialogue_id}'.")
        self._current = self._inscriptions[dialogue_id]
        self.current_line_index = 0
        return self._current

    def advance(self) -> bool:
        """Advances to the next line; closes and returns False after the last line."""
        if self._current is None:
            return False
        self.current_line_index += 1
        if self.current_line_index >= len(self._current.lines):
            self.close()
            return False
        return True

    def close(self) -> None:
        """Closes the active inscription reader."""
        self._current = None
        self.current_line_index = 0
