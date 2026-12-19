"""Links to another source's pages are long in git, so that they work
on GitHub (`T.d~3` #S6), and lead to pages that are there."""

import shutil
import unittest
from pathlib import Path

from layeredtree import link_filter, neighbor_links

from tests import INSTALLED, TOP


class CommittedLinksTest(unittest.TestCase):
    """The guide's and the front page's links."""

    @unittest.skipUnless(
        shutil.which("git") and (TOP.parent / ".git").exists(),
        "not in a git checkout",
    )
    def test_long_in_git(self) -> None:
        """No page of the last commit has a short link (else: turn the
        filter on, `git_hooks/setup_clone.sh`)."""
        self.assertEqual(link_filter.short_in_git(TOP, "HEAD"), [])

    @unittest.skipIf(INSTALLED, "the package is installed, not here")
    def test_neighbor(self) -> None:
        """The guide and the front page know *LayeredTree* as `LT`."""
        page: Path
        for page in (
            TOP / "easycadcam" / "README.md",
            TOP / "easycadcam" / "layers" / "guide" / "basics.md",
        ):
            with self.subTest(page=page.name):
                self.assertIn("LT", neighbor_links.neighbors_of(page))


if __name__ == "__main__":
    unittest.main()
