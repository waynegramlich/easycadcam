"""The tree's top sections (`T.d~8` #j54-#j56, `T.g~6` #m06-#m10):
Sources (a switch per source), Tree (the enabled sources' content), the
lines, Designs.
"""

import unittest
from pathlib import Path

from layeredtree.gui.tree import (
    DESIGN,
    DIRECTORY,
    FILE,
    LAYERS_PATH,
    Kind,
    Node,
    designs_node,
    rule_node,
    switches_node,
    tree_label,
    tree_node,
)
from layeredtree.seen import Fresh


class SectionsTest(unittest.TestCase):
    """Each section's label and children; a line has no words."""

    def test_layers(self) -> None:
        """Sources: a row per source, its box and label, nothing under
        it; its line counts those enabled (#m06, #m10)."""
        shop: Node = Node("garage", DIRECTORY, Path("/g"))
        shop.shown = "Garage (source shop)"
        shop.switch = "garage"
        shop.children = [Node("a.toml", FILE, Path("/g/a.toml"))]
        notes: Node = Node("notes", DIRECTORY, Path("/n"))
        notes.shown = "mine (source notes, off)"
        notes.switch = "mine"
        node: Node = switches_node([shop, notes], [True, False])
        self.assertEqual(node.label(), "Sources (1 of 2 enabled)")
        self.assertEqual(
            [row.label() for row in node.children],
            ["Garage (source shop)", "mine (source notes, off)"],
        )
        self.assertEqual(
            [row.switch for row in node.children], ["garage", "mine"]
        )
        self.assertEqual([row.children for row in node.children], [[], []])
        self.assertEqual(node.children[0].path, LAYERS_PATH / "garage")

    def test_tree(self) -> None:
        """Tree holds the layers given, its counts on its line, no
        others added (#m06a, #m07, #m08)."""
        shop: Node = Node("garage", DIRECTORY, Path("/g"))
        new: Node = Node("a.toml", FILE, Path("/g/a.toml"))
        new.fresh = Fresh.NEW
        sub: Node = Node("tools", DIRECTORY, Path("/g/tools"))
        changed: Node = Node("b.toml", FILE, Path("/g/tools/b.toml"))
        changed.fresh = Fresh.CHANGED
        sub.children = [changed]
        shop.children = [new, sub]
        node: Node = tree_node([shop])
        self.assertEqual(node.children, [shop])
        self.assertEqual(node.label(), tree_label(2, 0, 4))
        self.assertEqual(
            node.label(), "Tree (root) (2 modified; 0 visible; 4 total)"
        )

    def test_designs(self) -> None:
        """Designs says "(none)" with none open, "(designs)" else."""
        self.assertEqual(designs_node([]).label(), "Designs (none)")
        plate: Node = Node("plate", DESIGN, Path("/plate.py"))
        node: Node = designs_node([plate])
        self.assertEqual(node.label(), "Designs (designs)")
        self.assertEqual(node.children, [plate])

    def test_rule(self) -> None:
        """A line: kind `RULE`, no words, a path of its own each."""
        first: Node = rule_node(1)
        self.assertEqual(first.kind, Kind.RULE)
        self.assertEqual(first.label(), "")
        self.assertNotEqual(first.path, rule_node(2).path)


if __name__ == "__main__":
    unittest.main()
