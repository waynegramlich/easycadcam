"""Tests of `layeredtree.gui.tree`."""

import tempfile
import unittest
from pathlib import Path

from layeredtree import filters
from layeredtree.gui import tree
from layeredtree.gui.views import item_text
from layeredtree.overrides import override
from layeredtree.seen import Fresh


# Function `labels()`:
def labels(node: tree.Node) -> list[object]:
    """Return a tree's labels, nested as the tree is.

    Arguments:
    * `node` (`tree.Node`): The root.

    Returns:
    * (`list[object]`): Its label, then a list per child.
    """
    return [node.label(), *[labels(child) for child in node.children]]


class ShopTreeTest(unittest.TestCase):
    """Tests of `shop_tree()`."""

    @override
    def setUp(self) -> None:
        """Leave the Guide and the library out of the trees compared."""

    def test_shop(self) -> None:
        """Directories first; names from `name`; errors kept, with
        lines; every other file shown (`T.d~8` #i99)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "shop.toml").write_text('name = "Home"\n')
            (top / "machines").mkdir()
            (top / "machines" / "mill.toml").write_text('name = "Mill"\n')
            (top / "a.toml").write_text("x = 1\n")
            (top / "Bad.toml").write_text("x = \n")
            (top / "notes.txt").write_text("shown\n")
            (top / ".hidden").mkdir()
            root: tree.Node = tree.shop_tree(top / "shop.toml")
            self.assertEqual(
                labels(root),
                [
                    "Home (shop)",
                    ["machines (directory)", ["Mill (file)"]],
                    ["a (file)"],
                    ["Bad.toml (error)"],
                    ["notes.txt (other)"],
                ],
            )
            self.assertIn("syntax error", root.children[2].error)
            self.assertIn("line 1", root.children[2].error)

    def test_catalog_pages(self) -> None:
        """A catalog's `pages/` is shown, as any `pages/` is (`T.d~8`
        #i99)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "shop.toml").write_text('name = "Home"\n')
            edition: Path = top / "catalogs" / "shars" / "2026"
            (edition / "pages").mkdir(parents=True)
            (edition / "catalog.toml").write_text('name = "Shars 2026"\n')
            (top / "catalogs" / "pages").mkdir()
            root: tree.Node = tree.shop_tree(top / "shop.toml")
            self.assertEqual(
                labels(root),
                [
                    "Home (shop)",
                    [
                        "catalogs (directory)",
                        ["pages (empty directory)"],
                        [
                            "shars (directory)",
                            [
                                "2026 (directory)",
                                ["pages (empty directory)"],
                                ["Shars 2026 (file)"],
                            ],
                        ],
                    ],
                ],
            )

    def test_schema_file(self) -> None:
        """`SCHEMA.toml` and `SOURCE.toml` are shown as files, not as
        items named "SCHEMA" or "SOURCE" (`T.g~6` #S3, `T.was~7`)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "shop.toml").write_text('name = "Home"\n')
            (top / "tools").mkdir()
            (top / "tools" / "SCHEMA.toml").write_text('format = "1.0"\n')
            (top / "tools" / "SOURCE.toml").write_text('format = "1.0"\n')
            root: tree.Node = tree.shop_tree(top / "shop.toml")
            self.assertEqual(
                [child.label() for child in root.children[0].children],
                ["SCHEMA.toml (other)", "SOURCE.toml (other)"],
            )


class OtherFileTest(unittest.TestCase):
    """Any other file is shown as it is (`T.d~8` #i99)."""

    def test_other_text(self) -> None:
        """Its panel shows its text, or its size when it has none."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            text: Path = top / "a.svg"
            text.write_text("<svg/>\n", encoding="utf-8")
            binary: Path = top / "b.png"
            binary.write_bytes(b"\x89PNG\xff\xfe")
            nodes: list[tree.Node] = tree.shop_children(top)
            self.assertEqual(
                [node.label() for node in nodes],
                ["a.svg (other)", "b.png (other)"],
            )
            self.assertEqual(item_text(nodes[0]), "<svg/>\n")
            self.assertEqual(item_text(nodes[1]), f"{binary}\n6 bytes.")


class CarryFreshTest(unittest.TestCase):
    """New and Changed marks of hidden nodes (`T.d~8` #j18)."""

    def test_carry_fresh(self) -> None:
        """Counted on the nearest shown ancestor, in its label and its
        ancestors'; the tree before filtering unchanged."""
        top: tree.Node = tree.Node("top", tree.DIRECTORY, Path("/s"))
        item: tree.Node = tree.Node("a", tree.DIRECTORY, Path("/s/a"))
        new: tree.Node = tree.Node("n", tree.OTHER, Path("/s/a/n"))
        new.fresh = Fresh.NEW
        changed: tree.Node = tree.Node("c", tree.OTHER, Path("/s/a/c"))
        changed.fresh = Fresh.CHANGED
        seen: tree.Node = tree.Node("s", tree.OTHER, Path("/s/a/s"))
        kept: tree.Node = tree.Node("k", tree.OTHER, Path("/s/a/k"))
        item.children = [new, changed, seen, kept]

        # A node left with no children shows them too.
        lone: tree.Node = tree.Node("f", tree.FILE, Path("/s/f"))
        under: tree.Node = tree.Node("n", tree.OTHER, Path("/s/f/n"))
        under.fresh = Fresh.NEW
        lone.children = [under]
        top.children = [item, lone]
        hide: filters.Filter = filters.Filter(
            "H", "", filters.Verb.HIDE, glob=("[ncs]",)
        )
        shown: filters.Filtered[tree.Node] = filters.apply(top, [hide])
        tree.carry_fresh(top, shown.root, shown.marks_to)
        holder: tree.Node = shown.root.children[0]
        self.assertEqual([each.name for each in holder.children], ["k"])
        self.assertEqual(holder.label(), "a (directory) (1 new, 1 changed)")
        self.assertEqual(shown.root.children[1].label(), "f (file) (1 new)")
        self.assertEqual(shown.root.fresh_count(Fresh.NEW), 2)
        self.assertEqual(item.fresh_hidden, [])


class PythonFilesTest(unittest.TestCase):
    """Python files in a source (`T.was~7` #w75, #w88), and
    `docstring()`."""

    def test_designs(self) -> None:
        """`main()` makes a design, any other file "(python)"; a syntax
        error is an error; docstrings."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            designs: Path = top / "designs"
            designs.mkdir()
            design: Path = designs / "plate.py"
            design.write_text(
                '"""A plate."""\n\ndef main() -> int:\n    return 0\n'
            )
            (designs / "helpers.py").write_text("X = 1\n")
            (designs / "broken.py").write_text("def (\n")
            (designs / "parts").mkdir()
            (designs / "parts" / "__init__.py").write_text('"""Parts."""\n')
            nodes: list[tree.Node] = tree.shop_children(designs)
            self.assertEqual(
                [node.label() for node in nodes],
                [
                    "parts (directory)",
                    "broken (error)",
                    "helpers (python)",
                    "plate (design)",
                ],
            )
            self.assertEqual(
                [child.label() for child in nodes[0].children],
                ["__init__ (python)"],
            )
            self.assertEqual(nodes[1].error[:23], "syntax error at line 1:")
            self.assertEqual(tree.docstring(design), "A plate.")
            self.assertEqual(tree.docstring(designs / "parts"), "Parts.")
            self.assertEqual(
                tree.docstring(designs / "helpers.py"), "(no docstring)"
            )


if __name__ == "__main__":
    unittest.main()
