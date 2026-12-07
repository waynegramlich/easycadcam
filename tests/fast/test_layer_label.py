"""A layer's top node's label, `NAME (layer TYPE)` (`T.d~8` #j50).

Run alone with `python3 -m unittest tests.fast.test_layer_label`.
"""

import unittest

from scraftcam.program.gui.tree import layer_label


class LayerLabelTest(unittest.TestCase):
    """TYPE is the first node's; `?` when they differ."""

    def test_one_type(self) -> None:
        """Every first node one type: that type."""
        self.assertEqual(layer_label("test", ["shop"]), "test (layer shop)")
        self.assertEqual(
            layer_label("mine", ["notes", "notes"]), "mine (layer notes)"
        )

    def test_mixed(self) -> None:
        """First nodes of several types: the first's, with a `?`."""
        self.assertEqual(
            layer_label("odd", ["shop", "notes"]), "odd (layer shop?)"
        )

    def test_empty(self) -> None:
        """No first nodes: `(layer)` alone."""
        self.assertEqual(layer_label("bare", []), "bare (layer)")


if __name__ == "__main__":
    unittest.main()
