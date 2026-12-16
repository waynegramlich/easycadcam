"""Tests of `layeredtree.tree_paths`: a file named by its layer and
its path inside it, the same on every machine (`T.ge~4` #u38h)."""

import tempfile
import unittest
from pathlib import Path

from layeredtree.tree_paths import file_path, tree_path


class TreePathTest(unittest.TestCase):
    """Two layers, one inside the other."""

    def test_both_ways(self) -> None:
        """A file is named by its nearest layer, and found again; a
        file in no layer, or a path naming no layer, is not."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            roots: dict[str, Path] = {
                "guide": top / "guide",
                "inner": top / "guide" / "inner",
            }
            page: Path = top / "guide" / "using" / "trees.md"
            deep: Path = top / "guide" / "inner" / "a.md"
            self.assertEqual(tree_path(page, roots), "/(guide)/using/trees.md")
            self.assertEqual(tree_path(deep, roots), "/(inner)/a.md")
            self.assertEqual(tree_path(top / "guide", roots), "/(guide)")
            self.assertEqual(tree_path(top / "else.md", roots), "")
            self.assertEqual(file_path("/(guide)/using/trees.md", roots), page)
            self.assertEqual(file_path("/(guide)", roots), top / "guide")
            bad: str
            for bad in ("/(none)/a.md", "guide/a.md", "/(guide)x", "/(guide"):
                self.assertIsNone(file_path(bad, roots), bad)
