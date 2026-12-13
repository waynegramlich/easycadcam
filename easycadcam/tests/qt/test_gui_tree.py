"""Tests of `layeredtree.gui.tree`."""

import tempfile
import unittest
from pathlib import Path

from easycadcam.program.shops import EXAMPLE_SHOP
from easycadcam.tests import qt_app
from layeredtree.gui import tree
from layeredtree.overrides import override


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
        self.assertIn("drill.mechdraw.toml", under["drill"])
        self.assertIn("instances/", under["drill"])
        self.assertIn("An end mill", under["end_mill"])
        self.assertIn("What its tools are made of", under["materials"])
        self.assertIn("The stock parts are cut from", about["stock"])
        instances: tree.Node = plates.children[0]
        self.assertEqual(instances.name, "instances")  # Shown (#i99).
        grid: tree.Node = instances.children[0]
        self.assertIn("A grid plate", grid.about)
        self.assertIn("Aluminum", grid.about)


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
                "drill.mechdraw.svg (drawing)",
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
            "tools/drill/drill.mechdraw.toml",
        )


if __name__ == "__main__":
    unittest.main()
