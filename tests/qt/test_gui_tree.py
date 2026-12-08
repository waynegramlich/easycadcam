"""Tests of `overlay_tree_gui.gui.tree`."""

import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui import filters
from overlay_tree_gui.gui import tree
from overlay_tree_gui.gui.views import item_text
from overlay_tree_gui.overrides import override
from overlay_tree_gui.seen import Fresh
from scraftcam.program.shops import EXAMPLE_SHOP
from tests import qt_app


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
        qt_app.shop_alone(self)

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

    def test_tools(self) -> None:
        """Tools show their function and sizes, sorted by them (#21)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "shop.toml").write_text('name = "Home"\n')
            tools: Path = top / "tools"
            tools.mkdir()
            for name, text in (
                ("a.toml", 'D = "1/2 in"\nend = "ball"\n'),
                ("b.toml", 'D = "1/8 in"\nend = "ball"\n'),
                ("c.toml", 'D = "1/4 in"\nend = "square"\n'),
            ):
                (tools / name).write_text(
                    f'kind = "end_mill"\n{text}flutes = 2\nmaterial = "HSS"\n'
                )
            root: tree.Node = tree.shop_tree(top / "shop.toml")
            self.assertEqual(
                labels(root.children[0])[1:],
                [
                    ["Ball end mill (1/8in 2-flute HSS)"],
                    ["Ball end mill (1/2in 2-flute HSS)"],
                    ["End mill (1/4in 2-flute HSS)"],
                ],
            )

    def test_order_file(self) -> None:
        """`_order.toml` puts its names first, and is shown with the
        files (`T.d~8` #i99); tools keep their order (#c70, #c83a)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "shop.toml").write_text('name = "Home"\n')
            for name in ("alpha", "zeta"):
                (top / name).mkdir()
                (top / name / "x.toml").write_text(f'name = "{name} x"\n')
            (top / "a.toml").write_text("x = 1\n")
            (top / "m").mkdir()  # An item, named by its directory.
            (top / "m" / "m.toml").write_text("x = 1\n")
            (top / "_order.toml").write_text('first = ["m", "zeta"]\n')
            tools: Path = top / "tools"
            tools.mkdir()
            for name, size in (("a", "1/2 in"), ("b", "1/8 in")):
                (tools / name).mkdir()
                (tools / name / f"{name}.toml").write_text(
                    f'kind = "end_mill"\nD = "{size}"\nend = "square"\n'
                    'flutes = 2\nmaterial = "HSS"\n'
                )
            (tools / "_order.toml").write_text('first = ["a"]\n')
            root: tree.Node = tree.shop_tree(top / "shop.toml")
            self.assertEqual(
                [child.label() for child in root.children],
                [
                    "m (file)",
                    "zeta (directory)",
                    "alpha (directory)",
                    "tools (directory)",
                    "_order.toml (other)",
                    "a (file)",
                ],
            )
            self.assertEqual(
                [child.label() for child in root.children[3].children],
                [
                    "_order.toml (other)",
                    "End mill (1/8in 2-flute HSS)",
                    "End mill (1/2in 2-flute HSS)",
                ],
            )

    def test_schema_file(self) -> None:
        """`SCHEMA.toml` is shown as a file, not as an item named
        "SCHEMA" (`T.g~6` #S3)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "shop.toml").write_text('name = "Home"\n')
            (top / "tools").mkdir()
            (top / "tools" / "SCHEMA.toml").write_text('format = "1.0"\n')
            root: tree.Node = tree.shop_tree(top / "shop.toml")
            self.assertEqual(
                [child.label() for child in root.children[0].children],
                ["SCHEMA.toml (other)"],
            )

    def test_schema_words(self) -> None:
        """A schema's label, else a file's role, is the word in
        "NAME (WORD)"; without one, the kind's (`T.g~6` #S4)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "shop.toml").write_text('name = "Home"\n')
            family: Path = top / "tools" / "mill"
            (family / "instances").mkdir(parents=True)
            (family / "mill.svg").write_text("<svg/>\n")
            (family / "notes.txt").write_text("x\n")
            (top / "tools" / "SCHEMA.toml").write_text(
                'format = "1.0"\nlabel = "tool families"\n'
                '[[child]]\nglob = "*/"\nlabel = "tool family"\n'
                '[[child]]\nglob = "*/*.svg"\nrole = "drawing"\n'
            )
            root: tree.Node = tree.shop_tree(top / "shop.toml")
            tools: tree.Node = root.children[0]
            mill: tree.Node = tools.children[0]
            self.assertEqual(tools.label(), "tools (tool families)")
            self.assertEqual(mill.label(), "mill (tool family)")
            self.assertEqual(
                [child.label() for child in mill.children],
                [
                    "instances (empty directory)",
                    "mill.svg (drawing)",
                    "notes.txt (other)",
                ],
            )

    def test_about(self) -> None:
        """Directories and items say what they are, for tooltips (#80)."""
        shop: Path = EXAMPLE_SHOP
        root: tree.Node = tree.shop_tree(shop / "shop.toml")
        about: dict[str, str] = {
            child.name: child.about for child in root.children
        }
        self.assertIn("The tools on hand", about["tools"])
        self.assertIn("controller", about["controllers"])
        self.assertNotIn("`", about["tools"])
        plates: tree.Node = next(
            child for child in root.children if child.name == "tooling"
        ).children[0]
        self.assertEqual(plates.name, "grid_plate")
        self.assertIn("A grid plate", plates.about)

        # A kind's directory, `stock/` and the materials (#749).
        tools: tree.Node = next(
            child for child in root.children if child.name == "tools"
        )
        under: dict[str, str] = {
            child.name: child.about for child in tools.children
        }
        self.assertIn("A twist drill", under["drill"])
        self.assertIn("drill.outline.toml", under["drill"])
        self.assertIn("instances/", under["drill"])
        self.assertIn("An end mill", under["end_mill"])
        self.assertIn("What its tools are made of", under["materials"])
        self.assertIn("The stock parts are cut from", about["stock"])
        instances: tree.Node = plates.children[0]
        self.assertEqual(instances.name, "instances")  # Shown (#i99).
        grid: tree.Node = instances.children[0]
        self.assertIn("A grid plate", grid.about)
        self.assertIn("Aluminum", grid.about)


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
            "H",
            "",
            False,
            (filters.Hide(None, "[ncs]", filters.Children.PRUNE),),
            Path("h.filter.toml"),
        )
        shown: filters.Filtered[tree.Node] = filters.apply(top, [hide])
        tree.carry_fresh(top, shown.root, shown.marks_to)
        holder: tree.Node = shown.root.children[0]
        self.assertEqual([each.name for each in holder.children], ["k"])
        self.assertEqual(holder.label(), "a (directory) (1 new, 1 changed)")
        self.assertEqual(shown.root.children[1].label(), "f (file) (1 new)")
        self.assertEqual(shown.root.fresh_count(Fresh.NEW), 2)
        self.assertEqual(item.fresh_hidden, [])


class OutlineItemTest(unittest.TestCase):
    """A kind's outline file is an item, first in its directory."""

    def test_outline_items(self) -> None:
        """Listed first of the files, by its kind; every file shown,
        `instances/` too, a tool's own files under it (#615, #731,
        `T.d~8` #i99)."""
        drills: list[tree.Node] = tree.shop_children(
            EXAMPLE_SHOP / "tools" / "drill"
        )
        self.assertEqual(
            [node.label() for node in drills],
            [
                "instances (tools)",
                "Drill outline",
                "drill.kind.toml (declaration)",
                "drill.outline.svg (drawing)",
                "README.html (other)",
                "README (page)",
            ],
        )
        tools: list[tree.Node] = drills[0].children
        # Each with its page, `instances/` too (`T.d~8` #j69).
        self.assertEqual(
            [node.label() for node in tools],
            [
                "Drill (1/8in cobalt)",
                "Drill (15/64in HSS)",
                "README.html (other)",
                "README (document)",
            ],
        )
        self.assertEqual(
            [node.label() for node in tools[0].children],
            [
                "1_8_in_cobalt_jobber_drill.svg (other)",
                "README.html (other)",
                "README (document)",
            ],
        )
        outline: tree.Node = drills[1]
        self.assertEqual(outline.kind, tree.OUTLINE)
        self.assertEqual(tree.edit_path(outline), outline.path)
        self.assertEqual(
            tree.shop_relative(outline.path),
            "tools/drill/drill.outline.toml",
        )


class DesignTreeTest(unittest.TestCase):
    """Tests of `design_tree()` and `docstring()`."""

    def test_design(self) -> None:
        """`main()` makes a design; packages; syntax errors; docstrings."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            design: Path = top / "plate.py"
            design.write_text(
                '"""A plate."""\n\ndef main() -> int:\n    return 0\n'
            )
            (top / "helpers.py").write_text("X = 1\n")
            (top / "broken.py").write_text("def (\n")
            (top / "parts").mkdir()
            (top / "parts" / "__init__.py").write_text('"""Parts."""\n')
            (top / "empty").mkdir()
            (top / "__pycache__").mkdir()
            (top / "__pycache__" / "x.py").write_text("")
            root: tree.Node
            clipped: bool
            root, clipped = tree.design_tree(design)
            self.assertFalse(clipped)
            self.assertEqual(
                labels(root),
                [
                    "plate (design)",
                    ["parts (package)", ["__init__ (python)"]],
                    ["broken (error)"],
                    ["helpers (python)"],
                ],
            )
            self.assertEqual(
                root.children[1].error[:23], "syntax error at line 1:"
            )
            self.assertEqual(tree.docstring(design), "A plate.")
            self.assertEqual(tree.docstring(top / "parts"), "Parts.")
            self.assertEqual(
                tree.docstring(top / "helpers.py"), "(no docstring)"
            )

            # A package as the design: what is in it.
            package: tree.Node = tree.design_tree(top / "parts")[0]
            self.assertEqual(
                labels(package), ["parts (package)", ["__init__ (python)"]]
            )

    def test_limit(self) -> None:
        """At most `limit` items, and it says so (#126)."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            index: int
            for index in range(10):
                (top / f"m{index}.py").write_text("")
            root: tree.Node
            clipped: bool
            root, clipped = tree.design_tree(top / "m0.py", limit=5)
            self.assertTrue(clipped)
            self.assertEqual(len(root.children), 5)
            root, clipped = tree.design_tree(top / "m0.py", limit=9)
            self.assertFalse(clipped)


if __name__ == "__main__":
    unittest.main()
