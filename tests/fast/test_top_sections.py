"""The tree's top sections (`T.d~8` #j54-#j56): Layers, the lines,
Designs.

Run alone with `python3 -m unittest tests.fast.test_top_sections`.
"""

import unittest
from pathlib import Path

from scraftcam.program.gui.tree import (
    DESIGN,
    DIRECTORY,
    Kind,
    Node,
    designs_node,
    layers_node,
    rule_node,
)


class SectionsTest(unittest.TestCase):
    """Each section's label and children; a line has no words."""

    def test_layers(self) -> None:
        """Layers holds the layers given, in order."""
        shop: Node = Node("garage", DIRECTORY, Path("/g"))
        node: Node = layers_node([shop])
        self.assertEqual(node.label(), "Layers (layers)")
        self.assertEqual(node.children, [shop])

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
