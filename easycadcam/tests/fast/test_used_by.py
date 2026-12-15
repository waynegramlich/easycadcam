"""The tests read a frozen guide (`T.ge~4` #s42), and a page a
test reads says so (#s49): each mark
`<!-- Used by the NAME test suite. -->` in the package names one of
its test modules, so that a test renamed or gone is found.
"""

import unittest
from pathlib import Path

import easycadcam
import layeredtree
from easycadcam.tests import FROZEN_GUIDE
from layeredtree import identity, md_comments

# The package, and its tests.
PACKAGE: Path = Path(easycadcam.__file__).resolve().parent
TESTS: Path = PACKAGE / "tests"


class UsedByTest(unittest.TestCase):
    """Every mark names a test module that exists."""

    def test_marks_name_tests(self) -> None:
        """No mark names a test module the package does not have."""
        modules: set[str] = {each.stem for each in TESTS.rglob("test_*.py")}
        stale: list[str] = [
            f"{page.relative_to(PACKAGE)}: {name}"
            for page, name in md_comments.used_by(PACKAGE)
            if name not in modules
        ]
        self.assertEqual(stale, [])


class FrozenGuideTest(unittest.TestCase):
    """The GUI's guide, in the tests, is `layeredtree`'s frozen copy
    (`T.ge~4` #s42)."""

    def test_frozen(self) -> None:
        """`GUIDE` and the shipped layer both have the copy."""
        self.assertEqual(layeredtree.GUIDE, FROZEN_GUIDE)
        shipped: dict[str, Path] = {
            each.name: each.path for each in identity.current().shipped
        }
        self.assertEqual(shipped["gui_guide"], FROZEN_GUIDE)


if __name__ == "__main__":
    unittest.main()
