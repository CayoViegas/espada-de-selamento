"""
Persistent global game state across stages.
Stores unlocked stages, collected seals, story flags, and player progression.
"""

class GameState:
    DEFAULT_MAX_HP = 6
    TOTAL_SEALS = 10

    def __init__(self):
        self.player_max_hp = self.DEFAULT_MAX_HP
        self.player_hp = self.DEFAULT_MAX_HP
        self.collected_seals: set[str] = set()
        self.unlocked_stages = {"stage_01"}
        self.flags = {
            "stage_01_cleared": False,
            "stage_02_cleared": False,
            "stage_03_cleared": False,
            "stage_04_cleared": False,
            "stage_05_cleared": False,
            "stage_06_cleared": False,
            "stage_07_cleared": False,
            "secret_01_cleared": False,
            "secret_02_cleared": False,
            "secret_03_cleared": False,
            "secret_01_unlocked": False,
            "secret_02_unlocked": False,
            "secret_03_unlocked": False,
            "stage_04_life_item_collected": False,
        }
        self.last_stage_id = "lobby"

    @property
    def seals_collected(self) -> int:
        """Returns the exact count of unique Cosmic Seals earned across any play order."""
        return len(self.collected_seals)

    def collect_seal(self, stage_id: str):
        """Records a unique Cosmic Seal for the given stage without double-counting."""
        self.collected_seals.add(stage_id)
        self.flags[f"{stage_id}_cleared"] = True

    def reset_for_stage(self):
        """Restores health and basic conditions when testing a new stage."""
        self.player_hp = self.player_max_hp
