"""The tests read a frozen copy of the GUI's guide, never the one the
user edits (`T.ge~4` #s42), and a page a test reads says so
(#s49).
"""

import os
import tempfile
import unittest
from pathlib import Path

import layeredtree
from layeredtree import identity, md_comments
from tests import FROZEN_GUIDE

# The package, and its tests beside it, at the top (`T.pr~6` #s77).
PACKAGE: Path = Path(layeredtree.__file__).resolve().parent
TESTS: Path = Path(__file__).resolve().parents[1]


class FrozenGuideTest(unittest.TestCase):
    """The GUI's guide, in the tests, is the frozen copy."""

    def test_frozen(self) -> None:
        """`GUIDE`, the shipped layer and the programs the tests start
        all have the copy."""
        self.assertEqual(layeredtree.GUIDE, FROZEN_GUIDE)
        self.assertEqual(os.environ["LAYEREDTREE_GUIDE"], str(FROZEN_GUIDE))
        shipped: dict[str, Path] = {
            each.name: each.path for each in identity.current().shipped
        }
        self.assertEqual(shipped["gui_guide"], FROZEN_GUIDE)
        self.assertTrue((FROZEN_GUIDE / "README.md").is_file())

    def test_move_shipped(self) -> None:
        """A layer moved, then back; an unknown one refused."""
        identity.move_shipped("gui_guide", Path("/elsewhere"))
        try:
            shipped: dict[str, Path] = {
                each.name: each.path for each in identity.current().shipped
            }
            self.assertEqual(shipped["gui_guide"], Path("/elsewhere"))
            self.assertEqual(shipped["guide"], layeredtree.example.GUIDE)
        finally:
            identity.move_shipped("gui_guide", FROZEN_GUIDE)
        with self.assertRaises(ValueError):
            identity.move_shipped("no_such_layer", FROZEN_GUIDE)


class UsedByTest(unittest.TestCase):
    """A page's mark names a test that exists (#s49c)."""

    def test_found(self) -> None:
        """Marks are found on every level, one per test."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            (top / "deep").mkdir()
            (top / "deep" / "page.md").write_text(
                "<!-- Used by the test_one test suite. -->\n# Page\n"
                "<!--  Used by the test_two test suite.  -->\n",
                encoding="utf-8",
            )
            (top / "plain.md").write_text("# No mark\n", encoding="utf-8")
            self.assertEqual(
                md_comments.used_by(top),
                [
                    (top / "deep" / "page.md", "test_one"),
                    (top / "deep" / "page.md", "test_two"),
                ],
            )

    def test_marks_name_tests(self) -> None:
        """Every mark in the package names one of its test modules."""
        modules: set[str] = {each.stem for each in TESTS.rglob("test_*.py")}
        marks: list[tuple[Path, str]] = md_comments.used_by(PACKAGE)
        self.assertIn(
            (
                PACKAGE / "example" / "guide" / "using_the_tree.md",
                "test_example_tree",
            ),
            marks,
        )
        stale: list[str] = [
            f"{page.relative_to(PACKAGE)}: {name}"
            for page, name in marks
            if name not in modules
        ]
        self.assertEqual(stale, [])


if __name__ == "__main__":
    unittest.main()
