"""Tests of the issues layers (`T.d~8` #S3, `issues.py`)."""


# Its set-up is also in `layeredtree`'s `test_issues`, which these tests
# can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import shutil
import tempfile
import time
import unittest
from pathlib import Path, PurePosixPath

from layeredtree import books, notes
from layeredtree.application import tree_flavor
from layeredtree.issues import (
    Checker,
    node_page,
    write_issues,
)
from layeredtree.layers import Flavor, Layer, Mode, package_layers
from layeredtree.overlay.checks import Issue, Severity
from layeredtree.overrides import override

from easycadcam.program.shop_checks import CHECKS


class IssuesTest(unittest.TestCase):
    """Issues as node notes, written, cached and read."""

    @override
    def setUp(self) -> None:
        """Make a scratch home and a scratch shop layer."""
        self.top: Path = Path(tempfile.mkdtemp())
        self.home: Path = self.top / "home"
        self.home.mkdir()
        root: Path = self.top / "garage"
        (root / "tools/drill").mkdir(parents=True)
        (root / "shop.toml").write_text("x", encoding="utf-8")
        self.shop: Layer = Layer(
            "garage", root, tree_flavor(), Mode.READ_WRITE
        )

    @override
    def tearDown(self) -> None:
        """Remove the scratch directories."""
        shutil.rmtree(self.top)

    def test_node_page(self) -> None:
        """A directory's page is its `README.md`, a page itself,
        another file its item's, naming the file; the Guide's are
        `guide/`, a notes layer's paths are keys already."""
        self.assertEqual(
            node_page(self.shop, PurePosixPath("tools/drill")),
            ("garage/tools/drill/README.md", ""),
        )
        self.assertEqual(
            node_page(self.shop, PurePosixPath(".")),
            ("garage/README.md", ""),
        )
        self.assertEqual(
            node_page(self.shop, PurePosixPath("tools/drill/a.md")),
            ("garage/tools/drill/a.md", ""),
        )
        self.assertEqual(
            node_page(self.shop, PurePosixPath("tools/drill/drill.toml")),
            ("garage/tools/drill/README.md", "`drill.toml`: "),
        )
        guide: Layer = Layer(
            "guide", books.DOCS, tree_flavor(), Mode.READ_ONLY
        )
        self.assertEqual(
            node_page(guide, PurePosixPath("basics.md")),
            ("guide/basics.md", ""),
        )
        mine: Layer = Layer("notes", self.top, Flavor.NOTES, Mode.READ_WRITE)
        self.assertEqual(
            node_page(mine, PurePosixPath("guide/basics.md")),
            ("guide/basics.md", ""),
        )

    def test_followed_first(self) -> None:
        """The issues layers are read first: Important, Other, then
        Internal."""
        issue: Issue = Issue(
            "guide", PurePosixPath("basics.md"), Severity.OTHER, "Look."
        )
        guide: Layer = Layer(
            "guide", books.DOCS, tree_flavor(), Mode.READ_ONLY
        )
        write_issues(self.home, [issue], [guide])
        found: list[tuple[str, notes.Note]] = notes.followed_notes(
            books.DOCS / "basics.md", self.home
        )
        self.assertEqual(found[0][0], "Other")
        self.assertEqual(found[0][1].text, "In guide: Look.")

    def test_checker_caches_read_only(self) -> None:
        """A read only layer is checked once (until forgotten); a
        written one at every run."""
        root: Path = self.top / "theirs"
        root.mkdir()
        (root / "README.md").write_text("# T\n", encoding="utf-8")
        theirs: Layer = Layer("theirs", root, tree_flavor(), Mode.READ_ONLY)
        (self.shop.root / "README.md").write_text("# G\n", encoding="utf-8")
        checker: Checker = Checker(self.home, CHECKS)
        self.assertEqual(checker.run([self.shop, theirs]), "")
        before: int = len(checker.last)
        (root / "page.md~").write_text("x", encoding="utf-8")
        (self.shop.root / "mine.md~").write_text("x", encoding="utf-8")
        checker.run([self.shop, theirs])
        self.assertEqual(len(checker.last), before + 1)
        checker.forget(root)
        checker.run([self.shop, theirs])
        self.assertEqual(len(checker.last), before + 2)

    def test_package_once_is_quick(self) -> None:
        """The package's layers are checked once: a second run with
        them takes little time."""
        checker: Checker = Checker(self.home, CHECKS)
        checker.run(package_layers())
        start: float = time.monotonic()
        checker.run(package_layers())
        self.assertLess(time.monotonic() - start, 0.2)


if __name__ == "__main__":
    unittest.main()
