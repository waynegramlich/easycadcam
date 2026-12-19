"""Small functions of `layeredtree` that only `easycadcam`'s tests
reached before (`T.t~5` #S7): the layers' checker as a command, two
versions side by side, a triangle on an edge."""

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

from layeredtree import check_layers
from layeredtree.copies import side_by_side
from layeredtree.drawing.geometry_file import Geometry
from layeredtree.example import TREE
from layeredtree.overrides import override


class SmallFunctionsTest(unittest.TestCase):
    """Each against a scratch directory."""

    @override
    def setUp(self) -> None:
        """The scratch directory."""
        # pylint: disable-next=consider-using-with
        self.top: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_check_layers(self) -> None:
        """A clean copy of the example: 0; a badly named file in it:
        1, the issue printed."""
        tree: Path = self.top / "tree"
        shutil.copytree(TREE, tree)
        printed: io.StringIO = io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.assertEqual(check_layers.main([str(tree)]), 0)
        (tree / "bad?.md").write_text("# Bad\n", encoding="utf-8")
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.assertEqual(check_layers.main([str(tree)]), 1)
        self.assertIn("Bad name", printed.getvalue())

    def test_side_by_side(self) -> None:
        """Line against line, differences marked, a missing line
        blank."""
        self.assertEqual(
            side_by_side("a\nb\nc\n", "a\nx\n"),
            [("a", "a", False), ("b", "x", True), ("c", "", True)],
        )

    def test_new_triangle(self) -> None:
        """A triangle on a square's edge shares its two corners and
        adds a third; corners that are no edge add nothing."""
        square: Geometry = Geometry(
            points=[(0.0, 0.0), (2.0, 0.0), (2.0, 2.0), (0.0, 2.0)]
        )
        name: str = square.new_triangle(0, 1)
        self.assertNotEqual(name, "")
        self.assertEqual(len(square.polygons), 2)
        self.assertEqual(len(square.points), 5)
        self.assertLess(square.points[-1][1], 0.0)
        self.assertEqual(square.new_triangle(0, 2), "")
        self.assertEqual(len(square.polygons), 2)


if __name__ == "__main__":
    unittest.main()
