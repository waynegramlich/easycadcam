"""A layer's top node's label, `NAME (source TYPE)` (`T.d~8` #j50).

Run alone with `python3 -m unittest tests.fast.test_layer_label`.
"""

import unittest
from pathlib import Path

from layeredtree.gui.tree import (
    DIRECTORY,
    LayerState,
    Node,
    layer_label,
    layer_node,
    mark_layer,
)


class LayerLabelTest(unittest.TestCase):
    """TYPE is the first node's; `?` when they differ."""

    def test_one_type(self) -> None:
        """Every first node one type: that type."""
        self.assertEqual(layer_label("test", ["shop"]), "test (source shop)")
        self.assertEqual(
            layer_label("mine", ["notes", "notes"]), "mine (source notes)"
        )

    def test_mixed(self) -> None:
        """First nodes of several types: the first's, with a `?`."""
        self.assertEqual(
            layer_label("odd", ["shop", "notes"]), "odd (source shop?)"
        )

    def test_empty(self) -> None:
        """No first nodes: `(source)` alone."""
        self.assertEqual(layer_label("bare", []), "bare (source)")


class LayerStateTest(unittest.TestCase):
    """A layer that shows nothing says why (`T.d~8` #j62)."""

    def test_off_and_empty(self) -> None:
        """Switched off: "off"; on with nothing: "empty"; on with
        something: no word; each tooltip says what to do."""
        full: Node = Node("test", DIRECTORY, Path("/t"))
        full.children.append(Node("a", DIRECTORY, Path("/t/a")))
        off: Node = layer_node(full, "test", ["shop"], switched_on=False)
        self.assertEqual(off.shown, "test (source shop, off)")
        self.assertIn("tick its box", off.about)
        empty: Node = layer_node(
            Node("mine", DIRECTORY, Path("/m")),
            "mine",
            ["notes"],
            switched_on=True,
        )
        self.assertEqual(empty.shown, "mine (source notes, empty)")
        self.assertEqual(empty.about, "Nothing here yet.")
        shown: Node = layer_node(full, "test", ["shop"], switched_on=True)
        self.assertEqual(shown.shown, "test (source shop)")

    def test_filtered(self) -> None:
        """All filtered out: said, with the fix."""
        node: Node = Node("test", DIRECTORY, Path("/t"))
        node.shown = "test (source shop)"
        mark_layer(node, LayerState.FILTERED)
        self.assertEqual(
            node.shown, "test (source shop, all hidden by the view)"
        )
        self.assertIn("untick", node.about)


if __name__ == "__main__":
    unittest.main()
