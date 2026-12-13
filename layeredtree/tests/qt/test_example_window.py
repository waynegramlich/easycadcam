"""The test bench for `layeredtree`'s own Qt tests (`T.t~5` #S5): a
window on a scratch copy of `layeredtree.example`'s tree."""

import unittest
from pathlib import Path

from layeredtree.gui import window, window_exposed
from layeredtree.tests import qt_app


class ExampleWindowTest(unittest.TestCase):
    """A window on the example tree."""

    def test_window(self) -> None:
        """The copy is the window's tree, its food groups and foods
        shown, nothing of `easycadcam`."""
        place: Path
        top: window.Window
        place, top = qt_app.example_window(self)
        self.assertTrue((place / "tree.toml").is_file())
        self.assertIn(top, window.WINDOWS)
        self.assertEqual(top.model.shop, place / "tree.toml")
        roots: list[object] = qt_app.unwrapped(window_exposed.tree())
        text: str = str(roots)
        self.assertIn("fruit", text)
        self.assertIn("apple", text)
        self.assertNotIn("easycadcam", text)

    def test_unwrapped(self) -> None:
        """The sections that are not the tree go; the tree's and the
        designs' roots stay, each whole."""
        labels: list[object] = [
            ["Views", ["Tidy"]],
            [""],
            ["Layers (2 of 2 enabled)", ["a"], ["b"]],
            ["Tree (root) (0 modified)", ["shop", ["x"]], ["notes"]],
            ["Designs (none)"],
            ["loose"],
        ]
        self.assertEqual(
            qt_app.unwrapped(labels),
            [["shop", ["x"]], ["notes"], ["loose"]],
        )


if __name__ == "__main__":
    unittest.main()
