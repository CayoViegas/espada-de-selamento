"""Optional image/audio asset loader for Stage 07 with procedural visual fallbacks."""
from pathlib import Path

import pygame

from src.entities.stage_07_void_cave.stage_07_models import MediaManifest

DEFAULT_PROJECT_ROOT = Path(__file__).resolve().parents[3]

_ENEMY_PALETTES: dict[str, tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]] = {
    "eco_errante": ((90, 145, 210), (160, 215, 255), (30, 50, 85)),
    "larva_sombria": ((105, 85, 155), (185, 140, 235), (42, 28, 68)),
    "espectro_espelho": ((145, 95, 200), (235, 195, 255), (50, 25, 82)),
    "sentinela_fenda": ((170, 90, 115), (245, 165, 180), (65, 28, 42)),
    "colosso_vazio": ((195, 78, 86), (255, 195, 130), (68, 22, 32)),
    "soberano_vazio": ((135, 45, 175), (255, 220, 120), (38, 12, 58)),
}


class Stage07MediaStore:
    """Loads optional sprites, battle art, tiles, SFX, and music from MediaManifest.

    Missing files or unavailable audio drivers return None / False without raising.
    Procedural fallback helpers generate cached pygame.Surface art for battle and
    exploration without creating any files under assets/.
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
        self._procedural_cache: dict[tuple[str, str, int, int], pygame.Surface] = {}
        self._sfx_cache: dict[str, pygame.mixer.Sound | None] = {}

    def _load_image(
        self, category: str, mapping: dict[str, str], key: str
    ) -> pygame.Surface | None:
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

    def get_battle_sprite(self, key: str) -> pygame.Surface | None:
        return self._load_image("battle_sprites", self.manifest.battle_sprites, key)

    def get_tile(self, key: str) -> pygame.Surface | None:
        return self._load_image("tiles", self.manifest.tiles, key)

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

    def get_or_create_enemy_battle_art(
        self, enemy_key: str, size: tuple[int, int] = (180, 140)
    ) -> pygame.Surface:
        """Returns disk battle art if present, or cached procedural large enemy art."""
        loaded = self.get_battle_sprite(enemy_key)
        if loaded is not None:
            if loaded.get_size() != size:
                return pygame.transform.smoothscale(loaded, size)
            return loaded

        cache_key = ("battle_enemy", enemy_key, size[0], size[1])
        if cache_key in self._procedural_cache:
            return self._procedural_cache[cache_key]

        w, h = size
        surface = pygame.Surface((w, h), pygame.SRCALPHA)
        body_col, glow_col, shadow_col = _ENEMY_PALETTES.get(
            enemy_key, ((130, 90, 175), (220, 185, 255), (45, 25, 65))
        )
        cx, cy = w // 2, h // 2

        # Outer aura halo
        pygame.draw.ellipse(
            surface, (*glow_col, 48), (w // 8, h // 10, int(w * 0.75), int(h * 0.8))
        )

        if enemy_key == "soberano_vazio":
            # Boss: horned cosmic sovereign with floating halo & mantle
            pygame.draw.polygon(
                surface,
                shadow_col,
                [(cx, h - 8), (w // 6, h - 18), (w // 4, h // 3), (3 * w // 4, h // 3), (5 * w // 6, h - 18)],
            )
            pygame.draw.polygon(
                surface,
                body_col,
                [(cx, h // 6), (cx - w // 4, h - 14), (cx + w // 4, h - 14)],
            )
            pygame.draw.circle(surface, glow_col, (cx, h // 4), w // 7, 3)
            pygame.draw.circle(surface, (20, 8, 32), (cx, h // 3), w // 8)
            # Crown horns
            pygame.draw.polygon(
                surface, glow_col, [(cx - 24, h // 3 - 6), (cx - 42, h // 9), (cx - 10, h // 3 - 12)]
            )
            pygame.draw.polygon(
                surface, glow_col, [(cx + 24, h // 3 - 6), (cx + 42, h // 9), (cx + 10, h // 3 - 12)]
            )
            # Glowing eyes
            pygame.draw.circle(surface, glow_col, (cx - 10, h // 3), 5)
            pygame.draw.circle(surface, glow_col, (cx + 10, h // 3), 5)
        elif enemy_key == "colosso_vazio":
            # Hard enemy: broad armored golem
            pygame.draw.rect(
                surface, shadow_col, (cx - w // 3, cy - h // 4, 2 * w // 3, int(h * 0.62)), border_radius=14
            )
            pygame.draw.rect(
                surface, body_col, (cx - w // 4, cy - h // 3, w // 2, int(h * 0.56)), border_radius=10
            )
            pygame.draw.circle(surface, glow_col, (cx, cy - h // 8), 12)
            pygame.draw.line(surface, glow_col, (cx - 22, cy + 12), (cx + 22, cy + 12), 4)
        else:
            # Distinct floating/ethereal void creature silhouette
            pygame.draw.ellipse(
                surface, shadow_col, (cx - w // 4, cy - h // 4, w // 2, int(h * 0.58))
            )
            pygame.draw.ellipse(
                surface, body_col, (cx - w // 5, cy - h // 3, int(w * 0.4), int(h * 0.52))
            )
            pygame.draw.circle(surface, glow_col, (cx - 12, cy - 8), 6)
            pygame.draw.circle(surface, glow_col, (cx + 12, cy - 8), 6)
            pygame.draw.arc(
                surface, glow_col, (cx - 18, cy + 4, 36, 16), 3.4, 6.0, 2
            )

        self._procedural_cache[cache_key] = surface
        return surface

    def get_or_create_protagonist_back_sprite(
        self, size: tuple[int, int] = (84, 76)
    ) -> pygame.Surface:
        """Returns disk back sprite or procedural protagonist-from-behind foreground art."""
        loaded = self.get_battle_sprite("protagonist_back")
        if loaded is not None:
            if loaded.get_size() != size:
                return pygame.transform.smoothscale(loaded, size)
            return loaded

        cache_key = ("battle_player_back", "protagonist_back", size[0], size[1])
        if cache_key in self._procedural_cache:
            return self._procedural_cache[cache_key]

        w, h = size
        surface = pygame.Surface((w, h), pygame.SRCALPHA)
        cx = w // 2

        # Glowing Sealing Sword angled behind right shoulder
        pygame.draw.line(
            surface, (110, 225, 255), (cx + 10, h - 18), (w - 8, 8), 5
        )
        pygame.draw.line(
            surface, (235, 250, 255), (cx + 10, h - 18), (w - 8, 8), 2
        )
        # Hilt guard
        pygame.draw.line(
            surface, (230, 195, 90), (cx + 4, h - 22), (cx + 18, h - 12), 4
        )
        # Cloak / shoulders seen from behind
        pygame.draw.polygon(
            surface,
            (46, 58, 102),
            [(cx - 28, h), (cx - 22, h // 2 - 2), (cx + 22, h // 2 - 2), (cx + 28, h)],
        )
        pygame.draw.polygon(
            surface,
            (72, 92, 152),
            [(cx - 20, h), (cx - 16, h // 2 + 2), (cx + 16, h // 2 + 2), (cx + 20, h)],
        )
        # Back of head / dark hair
        pygame.draw.circle(surface, (36, 32, 48), (cx, h // 3 + 4), 13)
        pygame.draw.arc(
            surface, (125, 165, 225), (cx - 13, h // 3 - 9, 26, 26), 0.3, 2.8, 2
        )

        self._procedural_cache[cache_key] = surface
        return surface

    def get_or_create_map_sprite(
        self, key: str, size: tuple[int, int] = (24, 24)
    ) -> pygame.Surface:
        """Returns disk map sprite or procedural top-down icon for map entities."""
        loaded = self.get_sprite(key)
        if loaded is not None:
            if loaded.get_size() != size:
                return pygame.transform.smoothscale(loaded, size)
            return loaded

        cache_key = ("map_sprite", key, size[0], size[1])
        if cache_key in self._procedural_cache:
            return self._procedural_cache[cache_key]

        w, h = size
        surface = pygame.Surface((w, h), pygame.SRCALPHA)
        cx, cy = w // 2, h // 2

        if key == "player":
            pygame.draw.circle(surface, (85, 180, 255), (cx, cy), min(w, h) // 2 - 2)
            pygame.draw.circle(surface, (235, 248, 255), (cx, cy - 2), 4)
        elif key == "seal_altar":
            pygame.draw.polygon(
                surface,
                (250, 215, 110),
                [(cx, 2), (w - 3, cy), (cx, h - 2), (3, cy)],
            )
            pygame.draw.circle(surface, (255, 250, 220), (cx, cy), 4)
        elif key == "inscription":
            pygame.draw.rect(surface, (110, 100, 140), (3, 3, w - 6, h - 6), border_radius=3)
            pygame.draw.line(surface, (180, 230, 255), (6, cy - 3), (w - 6, cy - 3), 2)
            pygame.draw.line(surface, (180, 230, 255), (6, cy + 3), (w - 8, cy + 3), 2)
        elif key.startswith("pickup_"):
            color_map = {
                "pickup_heal": (95, 225, 130),
                "pickup_status_cure": (110, 220, 245),
                "pickup_burst_damage": (245, 130, 85),
                "pickup_courage_relic": (250, 210, 95),
            }
            col = color_map.get(key, (220, 220, 140))
            pygame.draw.circle(surface, col, (cx, cy), min(w, h) // 3)
            pygame.draw.circle(surface, (255, 255, 255), (cx, cy), min(w, h) // 3, 2)
        else:
            body_col, glow_col, _ = _ENEMY_PALETTES.get(
                key, ((175, 85, 125), (255, 195, 220), (50, 20, 40))
            )
            pygame.draw.circle(surface, body_col, (cx, cy), min(w, h) // 2 - 2)
            pygame.draw.circle(surface, glow_col, (cx - 3, cy - 2), 2)
            pygame.draw.circle(surface, glow_col, (cx + 3, cy - 2), 2)

        self._procedural_cache[cache_key] = surface
        return surface
