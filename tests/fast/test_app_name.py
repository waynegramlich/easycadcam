"""The GUI names its application, never `easycadcam` (#k78).

The tests here run under the GUI's own example application
(`layeredtree.example`, named `tree_example`), so what the GUI writes
and shows must carry that name.
"""

import ast
import unittest
from pathlib import Path

import layeredtree
from layeredtree import doc_tutorials, identity, notes, workspace

# The package, and the one file allowed to name `easycadcam`: the
# example checks that no module of it was loaded.
PACKAGE: Path = Path(layeredtree.__file__).resolve().parent
ALLOWED: frozenset[str] = frozenset({"example/__main__.py"})


# Function `code_strings()`:
def code_strings(path: Path) -> list[tuple[int, str]]:
    """Return a module's string constants, docstrings left out.

    Arguments:
    * `path` (`Path`):
      The module.

    Returns:
    * (`list[tuple[int, str]]`): Each string's line and text.
    """
    # Docstrings are expression statements holding a lone string.
    tree: ast.Module = ast.parse(path.read_text(encoding="utf-8"))
    docstrings: set[int] = set()
    node: ast.AST
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        ):
            docstrings.add(id(node.value))

    # Every other string, f-string parts included.
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in docstrings
        ):
            found.append((node.lineno, node.value))
    return found


class AppNameTest(unittest.TestCase):
    """What the GUI writes or shows carries the application's name."""

    def test_example_name(self) -> None:
        """The texts written at import say `tree_example`."""
        self.assertEqual(identity.current().name, "tree_example")
        texts: dict[str, str] = {
            "workspace.SHOPS_PAGE": workspace.SHOPS_PAGE,
            "notes.PREAMBLE": notes.PREAMBLE,
            "doc_tutorials.BOX": doc_tutorials.BOX,
        }
        name: str
        text: str
        for name, text in texts.items():
            with self.subTest(name=name):
                self.assertIn("tree_example", text)
                self.assertNotIn("easycadcam", text)

    def test_no_easycadcam_in_code(self) -> None:
        """No string in the GUI's code names `easycadcam`."""
        found: list[str] = []
        path: Path
        for path in sorted(PACKAGE.rglob("*.py")):
            relative: str = path.relative_to(PACKAGE).as_posix()
            if relative in ALLOWED or relative.startswith("tests/"):
                continue
            line: int
            text: str
            for line, text in code_strings(path):
                if "easycadcam" in text:
                    found.append(f"{relative}:{line}: {text!r}")
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
