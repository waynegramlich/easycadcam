"""Which pages the GUI does not change, and why (`T.d~8` #j46).

Run alone with `python3 -m unittest tests.fast.test_page_locks`.
"""

import tempfile
import unittest
from pathlib import Path

from overlay_tree_gui import books, filters, page_locks


class PageLockTest(unittest.TestCase):
    """One's own pages may be edited; shipped and locked ones not."""

    def test_own_page(self) -> None:
        """A page outside the package and the locked trees: ""."""
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            self.assertEqual(page_locks.page_lock(top / "page.md"), "")

    def test_shipped(self) -> None:
        """A page shipped with scraftcam: read only."""
        self.assertIn(
            "Read only", page_locks.page_lock(books.DOCS / "README.md")
        )

    def test_shipped_views(self) -> None:
        """A shipped view's page: read only, offering [Copy to Mine]
        (`T.g~6` #k58)."""
        page: Path = (
            filters.places(filters.Kind.VIEWS)[0] / "tidy" / "README.md"
        )
        self.assertIn(
            "one of the shipped views; [Copy to Mine]",
            page_locks.page_lock(page),
        )

    def test_locked_tree(self) -> None:
        """A page in a locked tree: that tree's why, below it too."""
        self.addCleanup(page_locks.LOCKED_TREES.clear)
        with tempfile.TemporaryDirectory() as temporary:
            top: Path = Path(temporary)
            page_locks.LOCKED_TREES[top / "issues"] = "Read only: issues"
            self.assertEqual(
                page_locks.page_lock(top / "issues" / "a" / "README.md"),
                "Read only: issues",
            )
            self.assertEqual(page_locks.page_lock(top / "other.md"), "")


if __name__ == "__main__":
    unittest.main()
