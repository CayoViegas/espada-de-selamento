"""Cross-cutting structural, naming, import-graph, and end-to-end Engine verification tests."""
import ast
import importlib
from pathlib import Path
import unittest
import pygame

from tests.helpers import init_headless_pygame, key_down, key_up


REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_ROOT = REPO_ROOT / "src"
ASSETS_ROOT = REPO_ROOT / "assets"

EXPECTED_SRC_CATEGORIES = frozenset(
    {"core", "states", "shared", "entities", "systems", "scenes"}
)

LEGACY_ROOT_PACKAGES = ("core", "shared", "stages")

FORBIDDEN_MEDIA_EXTENSIONS = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".bmp",
        ".gif",
        ".webp",
        ".wav",
        ".ogg",
        ".mp3",
        ".flac",
        ".ttf",
        ".otf",
        ".woff",
        ".woff2",
    }
)

STAGE_OWNERSHIP_PREFIXES: dict[str, str] = {
    "lobby": "lobby_",
    "stage_01_sword": "stage_01_",
    "stage_02_timing": "stage_02_",
    "stage_03_bomber": "stage_03_",
    "stage_04_castlevania": "stage_04_",
    "stage_05_pong": "stage_05_",
    "stage_06_tower_defense": "stage_06_",
    "stage_07_void_cave": "stage_07_",
    "secret_01_sewers": "secret_01_",
    "secret_02_shifter": "secret_02_",
    "secret_03_tower": "secret_03_",
}

EXPECTED_STAGE_IDS = (
    "lobby",
    "stage_01",
    "stage_02",
    "stage_03",
    "stage_04",
    "stage_05",
    "stage_06",
    "stage_07",
    "secret_01",
    "secret_02",
    "secret_03",
)


def _iter_production_py_files() -> list[Path]:
    """Returns main.py and every Python file under src/ (excluding __pycache__)."""
    src_files = sorted(
        p for p in SRC_ROOT.rglob("*.py") if "__pycache__" not in p.parts
    )
    return [REPO_ROOT / "main.py", *src_files]


def _path_to_module_name(path: Path) -> str:
    """Converts a repository Python file path into its dotted import name."""
    rel = path.relative_to(REPO_ROOT)
    if rel.name == "__init__.py":
        return ".".join(rel.parent.parts)
    return ".".join(rel.with_suffix("").parts)


def _resolve_relative_base(current_module: str, is_package: bool, level: int, module: str | None) -> str:
    """Resolves a relative import base module name given AST ImportFrom metadata."""
    parts = current_module.split(".")
    pkg_parts = parts if is_package else parts[:-1]
    trim = level - 1
    anchor = pkg_parts[: len(pkg_parts) - trim] if trim > 0 else pkg_parts
    if module:
        return ".".join([*anchor, module])
    return ".".join(anchor)


def _analyze_imports(
    mod_map: dict[str, Path],
) -> tuple[dict[str, set[str]], list[tuple[str, str]]]:
    """Builds the internal module import graph and collects any legacy root imports."""
    graph: dict[str, set[str]] = {mod: set() for mod in mod_map}
    legacy_imports: list[tuple[str, str]] = []

    for mod, path in mod_map.items():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        is_pkg = path.name == "__init__.py"

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in LEGACY_ROOT_PACKAGES:
                        legacy_imports.append((mod, alias.name))
                    if alias.name in mod_map and alias.name != mod:
                        graph[mod].add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.level > 0:
                    base = _resolve_relative_base(mod, is_pkg, node.level, node.module)
                else:
                    base = node.module or ""

                top = base.split(".")[0] if base else ""
                if top in LEGACY_ROOT_PACKAGES:
                    legacy_imports.append((mod, base))

                if base in mod_map and base != mod:
                    graph[mod].add(base)
                for alias in node.names:
                    candidate = f"{base}.{alias.name}" if base else alias.name
                    if candidate in mod_map and candidate != mod:
                        graph[mod].add(candidate)

    return graph, legacy_imports


def _find_cycles(graph: dict[str, set[str]]) -> list[list[str]]:
    """Finds directed cycles in the internal module import graph via DFS."""
    unvisited, visiting, visited = 0, 1, 2
    state = {node: unvisited for node in graph}
    stack: list[str] = []
    cycles: list[list[str]] = []

    def dfs(node: str) -> None:
        state[node] = visiting
        stack.append(node)
        for neighbor in sorted(graph.get(node, ())):
            neighbor_state = state.get(neighbor, unvisited)
            if neighbor_state == visiting:
                idx = stack.index(neighbor)
                cycles.append([*stack[idx:], neighbor])
            elif neighbor_state == unvisited:
                dfs(neighbor)
        stack.pop()
        state[node] = visited

    for node in sorted(graph):
        if state[node] == unvisited:
            dfs(node)

    return cycles


def _stage_package_of(module_name: str) -> str | None:
    """Returns the stage subpackage name if module belongs to a specific stage."""
    parts = module_name.split(".")
    if (
        len(parts) >= 3
        and parts[0] == "src"
        and parts[1] in ("entities", "systems", "scenes")
        and parts[2] in STAGE_OWNERSHIP_PREFIXES
    ):
        return parts[2]
    return None


class TestRepositoryLayoutAndAssets(unittest.TestCase):
    def test_assets_directory_exists_without_media_assets(self):
        self.assertTrue(ASSETS_ROOT.is_dir(), "Expected root 'assets/' directory.")
        self.assertTrue(
            (ASSETS_ROOT / ".gitkeep").is_file(),
            "Expected placeholder 'assets/.gitkeep'.",
        )

        all_files = sorted(p for p in ASSETS_ROOT.rglob("*") if p.is_file())
        media_files = [
            p for p in all_files if p.suffix.lower() in FORBIDDEN_MEDIA_EXTENSIONS
        ]
        self.assertEqual(
            media_files,
            [],
            f"No real media assets should be added in this refactoring: {media_files}",
        )
        rel_files = [p.relative_to(ASSETS_ROOT).as_posix() for p in all_files]
        self.assertEqual(rel_files, [".gitkeep"])

    def test_legacy_root_directories_are_removed(self):
        for legacy_name in LEGACY_ROOT_PACKAGES:
            self.assertFalse(
                (REPO_ROOT / legacy_name).exists(),
                f"Legacy root directory '{legacy_name}/' must not exist.",
            )

    def test_src_contains_all_six_populated_categories_without_empty_folders(self):
        self.assertTrue(SRC_ROOT.is_dir(), "Expected root 'src/' directory.")
        top_categories = {
            p.name
            for p in SRC_ROOT.iterdir()
            if p.is_dir() and p.name != "__pycache__"
        }
        self.assertEqual(top_categories, EXPECTED_SRC_CATEGORIES)

        all_src_dirs = [SRC_ROOT] + sorted(
            p for p in SRC_ROOT.rglob("*") if p.is_dir() and p.name != "__pycache__"
        )
        for directory in all_src_dirs:
            with self.subTest(directory=directory.relative_to(REPO_ROOT).as_posix()):
                self.assertTrue(
                    (directory / "__init__.py").is_file(),
                    f"Missing '__init__.py' in package directory '{directory}'.",
                )
                real_modules = [
                    f
                    for f in directory.rglob("*.py")
                    if f.name != "__init__.py" and "__pycache__" not in f.parts
                ]
                self.assertGreater(
                    len(real_modules),
                    0,
                    f"Artificial empty package directory found: '{directory}'.",
                )


class TestStageOwnershipNaming(unittest.TestCase):
    def test_stage_specific_modules_carry_subpackage_and_filename_prefix(self):
        for category in ("entities", "systems", "scenes"):
            cat_dir = SRC_ROOT / category
            loose_modules = [
                f.name
                for f in cat_dir.iterdir()
                if f.is_file() and f.suffix == ".py" and f.name != "__init__.py"
            ]
            self.assertEqual(
                loose_modules,
                [],
                f"Unexpected ungrouped modules directly under 'src/{category}/': {loose_modules}",
            )

            stage_dirs = sorted(
                d for d in cat_dir.iterdir() if d.is_dir() and d.name != "__pycache__"
            )
            self.assertGreater(len(stage_dirs), 0)

            for stage_dir in stage_dirs:
                self.assertIn(
                    stage_dir.name,
                    STAGE_OWNERSHIP_PREFIXES,
                    f"Unknown stage subpackage 'src/{category}/{stage_dir.name}'.",
                )
                expected_prefix = STAGE_OWNERSHIP_PREFIXES[stage_dir.name]
                stage_modules = sorted(
                    f
                    for f in stage_dir.rglob("*.py")
                    if f.name != "__init__.py" and "__pycache__" not in f.parts
                )
                self.assertGreater(
                    len(stage_modules),
                    0,
                    f"Stage subpackage 'src/{category}/{stage_dir.name}' has no Python modules.",
                )
                for module_file in stage_modules:
                    with self.subTest(
                        module=module_file.relative_to(REPO_ROOT).as_posix()
                    ):
                        self.assertTrue(
                            module_file.name.startswith(expected_prefix),
                            (
                                f"Stage module '{module_file.relative_to(REPO_ROOT)}' must start "
                                f"with prefix '{expected_prefix}'."
                            ),
                        )

        # Every stage must have dedicated scene and entity packages.
        for stage_pkg in STAGE_OWNERSHIP_PREFIXES:
            self.assertTrue((SRC_ROOT / "scenes" / stage_pkg).is_dir())
            self.assertTrue((SRC_ROOT / "entities" / stage_pkg).is_dir())


class TestCleanImportsAndAcyclicGraph(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_every_src_module_and_main_imports_cleanly(self):
        py_files = _iter_production_py_files()
        non_init_files = [p for p in py_files if p.name != "__init__.py"]
        self.assertGreaterEqual(len(non_init_files), 60)

        for path in py_files:
            mod_name = _path_to_module_name(path)
            with self.subTest(module=mod_name):
                imported = importlib.import_module(mod_name)
                self.assertIsNotNone(imported)

    def test_import_graph_is_acyclic_with_no_cross_stage_or_legacy_imports(self):
        mod_map = {_path_to_module_name(p): p for p in _iter_production_py_files()}
        graph, legacy_imports = _analyze_imports(mod_map)

        self.assertEqual(
            legacy_imports,
            [],
            f"Legacy root imports detected: {legacy_imports}",
        )

        cycles = _find_cycles(graph)
        self.assertEqual(
            cycles,
            [],
            f"Circular imports detected: {cycles}",
        )

        cross_stage_edges: list[tuple[str, str]] = []
        for source_mod, targets in sorted(graph.items()):
            source_stage = _stage_package_of(source_mod)
            if source_stage is None:
                continue
            for target_mod in sorted(targets):
                target_stage = _stage_package_of(target_mod)
                if target_stage is not None and target_stage != source_stage:
                    cross_stage_edges.append((source_mod, target_mod))

        self.assertEqual(
            cross_stage_edges,
            [],
            f"Cross-stage imports detected: {cross_stage_edges}",
        )


class TestEngineEndToEndAllStages(unittest.TestCase):
    def setUp(self):
        init_headless_pygame()

    def test_engine_bootstrap_and_full_cycle_across_all_stages(self):
        from src.core.base_stage import BaseStage
        from src.core.engine import Engine
        from src.core.scene_manager import SceneManager

        engine = Engine()
        self.assertEqual(
            set(engine.scene_manager.stages.keys()),
            set(EXPECTED_STAGE_IDS),
        )
        self.assertEqual(engine.scene_manager.current_stage_id, "lobby")

        for stage_id, stage_cls in engine.scene_manager.stages.items():
            with self.subTest(stage_subclass=stage_id):
                self.assertTrue(
                    issubclass(stage_cls, BaseStage),
                    f"Registered stage '{stage_id}' ({stage_cls}) must subclass BaseStage.",
                )

        no_event = pygame.event.Event(pygame.NOEVENT)
        move_right_down = key_down(pygame.K_RIGHT)
        move_right_up = key_up(pygame.K_RIGHT)

        for stage_id in EXPECTED_STAGE_IDS:
            with self.subTest(stage_lifecycle=stage_id):
                engine.scene_manager.switch_to(stage_id, immediate=True)
                self.assertEqual(engine.scene_manager.current_stage_id, stage_id)
                self.assertEqual(engine.game_state.last_stage_id, stage_id)
                self.assertIsNotNone(engine.scene_manager.current_stage)

                # Feed synthetic events + input updates, tick simulation, draw & project
                engine.scene_manager.handle_event(no_event)
                engine.scene_manager.handle_event(move_right_down)
                engine.input_manager.process_events([move_right_down])
                for _ in range(3):
                    engine.scene_manager.update(1.0 / 60.0)
                    engine.input_manager.process_events([])

                engine.scene_manager.handle_event(move_right_up)
                engine.input_manager.process_events([move_right_up])
                engine.scene_manager.update(1.0 / 60.0)
                engine.input_manager.process_events([])

                engine.internal_surface.fill((0, 0, 0))
                engine.scene_manager.draw(engine.internal_surface)
                engine._render_to_window()

        # Verify fade transition back to lobby completes cleanly end-to-end
        engine.scene_manager.switch_to("lobby", immediate=False)
        self.assertEqual(
            engine.scene_manager.transition_state, SceneManager.STATE_FADING_OUT
        )
        for _ in range(60):
            engine.scene_manager.update(1.0 / 60.0)
            engine.scene_manager.draw(engine.internal_surface)
            engine._render_to_window()

        self.assertEqual(engine.scene_manager.current_stage_id, "lobby")
        self.assertEqual(
            engine.scene_manager.transition_state, SceneManager.STATE_ACTIVE
        )


if __name__ == "__main__":
    unittest.main()
