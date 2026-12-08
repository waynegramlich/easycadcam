"""The split's boundary: the GUI never imports CAD/CAM (`T.g~6` #S2).

The modules of `scraftcam/program/` are sorted in
`TASKS/6_GUI/Split_Inventory.md` into the generic GUI (to become
`overlay_tree_gui`) and CAD/CAM.  Until the GUI is a subpackage of
its own (#S3), its modules are named here.  A GUI module may import
a CAD/CAM module only when `ALLOWED` names the pair; #S5 and #S6
empty `ALLOWED`, and #S9 checks that it is empty.

Only static imports are seen: `importlib.import_module()` (in
`exposed.server` and `packages`) is not.
"""

import ast
import unittest
from pathlib import Path

# The package checked, and the dotted prefix of its absolute imports.
PROGRAM: Path = Path(__file__).resolve().parents[2] / "scraftcam" / "program"
PREFIX: str = "scraftcam.program"

# The GUI's modules (Split_Inventory.md): the 45 clean, then the 20
# mixed, then the packages' `__init__.py`s that hold only GUI code.
GUI_MODULES: frozenset[str] = frozenset(
    (
        # Clean: the tree's rules.
        "tabs",
        "seen",
        "layers",
        "overlay.checks",
        "overlay.switches",
        "history",
        "names",
        "formats",
        # Clean: pages.
        "books",
        "dir_order",
        "doc_check",
        "doc_contents",
        "doc_editor",
        "doc_tutorials",
        "page_search",
        "lock_step",
        # Clean: MCP and start-up.
        "exposed.client",
        "exposed.exposed",
        "exposed.handles",
        "exposed.qt_runner",
        "exposed.samples",
        "exposed.steps",
        "early",
        "speech",
        "emacs_link",
        # Clean: Qt.
        "gui.tab_bar",
        "gui.tree_preview",
        "gui.note_bar",
        "gui.note_edit",
        "gui.notes_manager",
        "gui.page_find",
        "gui.page_edit",
        "gui.prompt",
        "gui.gui_recorder",
        "gui.recorded_actions",
        "gui.undo_bar",
        "gui.theme",
        "gui.flow_layout",
        "gui.emacs_keys",
        "gui.layout",
        "gui.measure",
        "gui.fetching",
        # Clean: named for scraftcam (#S4), or to be deleted (#h51).
        "home",
        "places",
        "page_copies",
        # Mixed (#S5, #S6).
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
        "exposed.server",
        "packages",
        # The packages' own `__init__.py`s.
        "exposed",
        "overlay",
    )
)

# The crossings still allowed: a GUI module and the CAD/CAM modules
# it imports today.  Each goes when its module is split (#S5, #S6).
ALLOWED: dict[str, frozenset[str]] = {
    "check_layers": frozenset(("shop_checks",)),
    "copying": frozenset(("item_dirs", "shops", "template_id")),
    "doc_browser": frozenset(("shops",)),
    "doc_pages": frozenset(("item_dirs", "shops", "template_id")),
    "docs_html": frozenset(("shops",)),
    "drive_editor": frozenset(("shops",)),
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
    "notes": frozenset(("shops",)),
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
        """Relative imports, from the package and a subpackage."""
        # A module known to import CAD/CAM in each way.
        names: dict[str, Path] = module_names()
        known: set[str] = set(names)
        self.assertIn(
            "shops", imported("page_locks", names["page_locks"], known)
        )
        self.assertIn(
            "item_dirs", imported("gui.tree", names["gui.tree"], known)
        )


if __name__ == "__main__":
    unittest.main()
