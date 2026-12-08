"""The split's boundary: the GUI never imports CAD/CAM (`T.g~6` #S2).

The generic GUI is `overlay_tree_gui/`, beside `scraftcam/` (#S3); it
never imports `scraftcam`.  The GUI's modules still inside
`scraftcam/program/` (`TASKS/6_GUI/Split_Inventory.md`) are named
here until they move: one may import a CAD/CAM module only when
`ALLOWED` names the pair.  #S5 and #S6 empty `ALLOWED` and the list,
and #S9 checks that both are empty.

Only static imports are seen, not `importlib.import_module()`.
"""

import ast
import unittest
from pathlib import Path

# The checkout, the GUI's package, and scraftcam's code with the
# dotted prefix of its absolute imports.
TOP: Path = Path(__file__).resolve().parents[2]
GUI_PACKAGE: Path = TOP / "overlay_tree_gui"
PROGRAM: Path = TOP / "scraftcam" / "program"
PREFIX: str = "scraftcam.program"

# What an import from above `program/` counts as (`from ... import
# __version__` reaches `scraftcam/__init__.py`).
ABOVE: str = "<scraftcam>"

# The GUI's modules still in `scraftcam/program/`: those that import
# CAD/CAM (#S5, #S6), then those held only by them, then one to
# delete (#h51).
GUI_MODULES: frozenset[str] = frozenset(
    (
        # Mixed.
        "page_locks",
        "issues",
        "notes",
        "settings",
        "sources",
        "doc_browser",
        "docs_html",
        "drive_editor",
        "check_layers",
        "filters",
        "copying",
        "doc_pages",
        "gui.doc_viewer",
        "gui.tree",
        "gui.app",
        "gui.views",
        "gui.window",
        "gui.window_exposed",
        # Held by the mixed ones.
        "gui.fetching",
        "gui.measure",
        "gui.note_bar",
        "gui.note_edit",
        "gui.notes_manager",
        "gui.page_edit",
        "gui.page_find",
        "gui.recorded_actions",
        "gui.tab_bar",
        "gui.tree_preview",
        "gui.undo_bar",
        # To delete.
        "page_copies",
    )
)

# The crossings still allowed: a GUI module and the CAD/CAM modules
# it imports today.  Each goes when its module is split (#S5, #S6).
ALLOWED: dict[str, frozenset[str]] = {
    "check_layers": frozenset(("shop_checks",)),
    "copying": frozenset(("item_dirs", "shops", "template_id")),
    "doc_browser": frozenset(("shops",)),
    "doc_pages": frozenset(("item_dirs", "shops", "template_id")),
    "docs_html": frozenset(("places", "shops")),
    "drive_editor": frozenset(("places", "shops")),
    "filters": frozenset(("item_dirs",)),
    "gui.app": frozenset(
        ("catalog.pdf", "item_dirs", "shop_checks", "shop_writer", "shops")
    ),
    "gui.doc_viewer": frozenset(("shops",)),
    "gui.tree": frozenset(("item_dirs", "shops")),
    "gui.views": frozenset(
        (
            "gui.fields",
            "gui.machines",
            "gui.outline_editor",
            "gui.outline_values",
            "gui.templates",
            "item_dirs",
            "shops",
        )
    ),
    "gui.window": frozenset(
        (
            "catalog.catxtract",
            "gui.fields",
            "gui.machines",
            "item_dirs",
            "shops",
        )
    ),
    "gui.window_exposed": frozenset(
        (
            "gui.machines",
            "gui.narration",
            "gui.outline_editor",
            "gui.outline_exposed",
            "gui.tutorial_mouse",
            "item_dirs",
        )
    ),
    "issues": frozenset(("item_dirs",)),
    "notes": frozenset(("places", "shops")),
    "page_locks": frozenset(("shops",)),
    "settings": frozenset(("shops",)),
    "sources": frozenset(("shops",)),
}


def module_names() -> dict[str, Path]:
    """Every module of the package, by its dotted name in it.

    Returns:
    * (`dict[str, Path]`): a package's `__init__.py` under the
      package's name.
    """
    # Walk the package, skipping caches.
    names: dict[str, Path] = {}
    path: Path
    for path in sorted(PROGRAM.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        parts: list[str] = list(
            path.relative_to(PROGRAM).with_suffix("").parts
        )
        if parts[-1] == "__init__":
            parts.pop()
        if parts:
            names[".".join(parts)] = path
    return names


def imported(name: str, path: Path, known: set[str]) -> set[str]:
    """The package's modules that a module imports, wherever it does.

    Arguments:
    * `name` (`str`):
      The module's dotted name in the package.
    * `path` (`Path`):
      Its file.
    * `known` (`set[str]`):
      Every module's dotted name, to tell a module from a name in one.

    Returns:
    * (`set[str]`): the dotted names imported.
    """
    # The package a relative import starts from.
    package: list[str] = (
        name.split(".")
        if path.name == "__init__.py"
        else (name.split(".")[:-1])
    )
    found: set[str] = set()
    node: ast.AST
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        # `from .x import y`: `y` when it is a module, else `x`.
        if isinstance(node, ast.ImportFrom):
            base: list[str]
            if node.level > len(package) + 1:
                found.add(ABOVE)
                continue
            if node.level:
                base = package[: len(package) - (node.level - 1)]
            elif node.module and node.module.startswith(PREFIX):
                base = []
            else:
                continue
            target: list[str] = base + (
                node.module.removeprefix(PREFIX).lstrip(".").split(".")
                if node.module and node.module != PREFIX
                else []
            )
            alias: ast.alias
            for alias in node.names:
                whole: str = ".".join([*target, alias.name])
                if whole in known:
                    found.add(whole)
                elif target:
                    found.add(".".join(target))

        # `import scraftcam.program.x`.
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith(PREFIX + "."):
                    found.add(alias.name.removeprefix(PREFIX + "."))
    return found


def crossings() -> dict[str, set[str]]:
    """The CAD/CAM modules each GUI module imports (none: left out)."""
    names: dict[str, Path] = module_names()
    known: set[str] = set(names)
    result: dict[str, set[str]] = {}
    name: str
    for name in sorted(GUI_MODULES & known):
        cad: set[str] = {
            other
            for other in imported(name, names[name], known)
            if other not in GUI_MODULES and other != "gui"
        }
        if cad:
            result[name] = cad
    return result


def scraftcam_imports(path: Path, depth: int) -> list[str]:
    """The imports of `scraftcam` in a module of `overlay_tree_gui`.

    Arguments:
    * `path` (`Path`):
      The module's file.
    * `depth` (`int`):
      How many packages deep it is (1: `overlay_tree_gui` itself).

    Returns:
    * (`list[str]`): `LINE: TEXT` for each, absolute or reaching above
      the package.
    """
    found: list[str] = []
    node: ast.AST
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        names: list[str] = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        else:
            names = [node.module or ""]
            if node.level > depth:
                found.append(f"{node.lineno}: above the package")
        name: str
        for name in names:
            if name == "scraftcam" or name.startswith("scraftcam."):
                found.append(f"{node.lineno}: {name}")
    return found


class GuiPackageTest(unittest.TestCase):
    """`overlay_tree_gui` never imports `scraftcam` (#j26)."""

    def test_no_scraftcam(self) -> None:
        """No module of the GUI's package imports `scraftcam`."""
        bad: dict[str, list[str]] = {}
        path: Path
        for path in sorted(GUI_PACKAGE.rglob("*.py")):
            depth: int = len(path.relative_to(GUI_PACKAGE).parts)
            found: list[str] = scraftcam_imports(path, depth)
            if found:
                bad[str(path.relative_to(GUI_PACKAGE))] = found
        self.assertEqual(bad, {}, "the GUI importing scraftcam")


class SplitBoundaryTest(unittest.TestCase):
    """The GUI's modules import CAD/CAM only where `ALLOWED` says."""

    def test_modules_exist(self) -> None:
        """Every module named here is in the package."""
        missing: frozenset[str] = GUI_MODULES - set(module_names())
        self.assertEqual(missing, set(), "named but not in the package")

    def test_no_new_crossings(self) -> None:
        """No GUI module imports a CAD/CAM module `ALLOWED` lacks."""
        new: dict[str, set[str]] = {}
        name: str
        cad: set[str]
        for name, cad in crossings().items():
            extra: set[str] = cad - ALLOWED.get(name, frozenset())
            if extra:
                new[name] = extra
        self.assertEqual(new, {}, "GUI modules importing CAD/CAM")

    def test_allowed_still_needed(self) -> None:
        """`ALLOWED` names only crossings still made: it only shrinks."""
        found: dict[str, set[str]] = crossings()
        stale: dict[str, set[str]] = {}
        name: str
        cad: frozenset[str]
        for name, cad in ALLOWED.items():
            gone: set[str] = set(cad) - found.get(name, set())
            if gone:
                stale[name] = gone
        self.assertEqual(stale, {}, "allowed, no longer imported")

    def test_resolves_imports(self) -> None:
        """Relative imports, from the package, a subpackage, above."""
        # A module known to import CAD/CAM in each way.
        names: dict[str, Path] = module_names()
        known: set[str] = set(names)
        self.assertIn(
            "shops", imported("page_locks", names["page_locks"], known)
        )
        self.assertIn(
            "item_dirs", imported("gui.tree", names["gui.tree"], known)
        )
        self.assertIn(
            ABOVE,
            imported("setup_comments", names["setup_comments"], known),
        )


if __name__ == "__main__":
    unittest.main()
