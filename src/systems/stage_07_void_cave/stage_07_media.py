"""Optional image/audio asset loader for Stage 07 with safe procedural/silent fallbacks."""
from pathlib import Path

import pygame

from src.entities.stage_07_void_cave.stage_07_models import MediaManifest

DEFAULT_PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Stage07MediaStore:
    """Loads optional sprites, tiles, portraits, SFX, and music paths from MediaManifest.

    Missing files or unavailable audio drivers return None / False without raising,
    allowing the stage to render procedural placeholders and run silently in headless tests.
    """

    def __init__(
        self,
        manifest: MediaManifest,
        project_root: Path | str | None = None,
    ) -> None:
        self.manifest = manifest
        self.project_root = (
            Path(project_root) if project_root is not None else DEFAULT_PROJECT_ROOT
        )
        self._image_cache: dict[tuple[str, str], pygame.Surface | None] = {}
        self._sfx_cache: dict[str, pygame.mixer.Sound | None] = {}

    def _load_image(self, category: str, mapping: dict[str, str], key: str) -> pygame.Surface | None:
        cache_key = (category, key)
        if cache_key in self._image_cache:
            return self._image_cache[cache_key]

        rel_path = mapping.get(key)
        if not rel_path:
            self._image_cache[cache_key] = None
            return None

        full_path = self.project_root / rel_path
        if not full_path.is_file():
            self._image_cache[cache_key] = None
            return None

        try:
            surface = pygame.image.load(str(full_path))
            if pygame.display.get_surface() is not None:
                surface = surface.convert_alpha()
        except (pygame.error, OSError):
            surface = None

        self._image_cache[cache_key] = surface
        return surface

    def get_sprite(self, key: str) -> pygame.Surface | None:
        return self._load_image("sprites", self.manifest.sprites, key)

    def get_tile(self, key: str) -> pygame.Surface | None:
        return self._load_image("tiles", self.manifest.tiles, key)

    def get_portrait(self, key: str) -> pygame.Surface | None:
        return self._load_image("portraits", self.manifest.portraits, key)

    def get_sfx(self, key: str) -> pygame.mixer.Sound | None:
        if key in self._sfx_cache:
            return self._sfx_cache[key]

        rel_path = self.manifest.sfx.get(key)
        if not rel_path:
            self._sfx_cache[key] = None
            return None

        full_path = self.project_root / rel_path
        if not full_path.is_file() or not pygame.mixer.get_init():
            self._sfx_cache[key] = None
            return None

        try:
            sound = pygame.mixer.Sound(str(full_path))
        except (pygame.error, OSError):
            sound = None

        self._sfx_cache[key] = sound
        return sound

    def play_sfx(self, key: str) -> bool:
        sound = self.get_sfx(key)
        if sound is None:
            return False
        try:
            sound.play()
            return True
        except pygame.error:
            return False

    def get_music_path(self, key: str) -> Path | None:
        rel_path = self.manifest.music.get(key)
        if not rel_path:
            return None
        full_path = self.project_root / rel_path
        if not full_path.is_file():
            return None
        return full_path
