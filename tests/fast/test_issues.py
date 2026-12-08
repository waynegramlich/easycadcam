"""Tests of the issues layers (`T.d~8` #S3, `issues.py`)."""

import shutil
import tempfile
import time
import unittest
from pathlib import Path, PurePosixPath

from overlay_tree_gui import books, notes
from overlay_tree_gui.issues import (
    Checker,
    broken,
    issue_notes,
    node_page,
    write_issues,
)
from overlay_tree_gui.layers import Layer, LayerKind, package_layers
from overlay_tree_gui.overlay.checks import Issue, Severity
from overlay_tree_gui.overrides import override
from scraftcam.program.shop_checks import CHECKS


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
        self.shop: Layer = Layer("garage", root, LayerKind.SHOP, True)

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
        guide: Layer = Layer("guide", books.DOCS, LayerKind.SHOP, False)
        self.assertEqual(
            node_page(guide, PurePosixPath("basics.md")),
            ("guide/basics.md", ""),
        )
        mine: Layer = Layer("notes", self.top, LayerKind.NOTES, True)
        self.assertEqual(
            node_page(mine, PurePosixPath("guide/basics.md")),
            ("guide/basics.md", ""),
        )

    def test_layer_named(self) -> None:
        """An issue in a layer not the user's names it."""
        other: Layer = Layer("Pat", self.shop.root, LayerKind.SHOP, False)
        issue: Issue = Issue("Pat", PurePosixPath("."), Severity.OTHER, "X.")
        found: dict[Severity, dict[str, list[notes.Note]]] = issue_notes(
            [issue], [other]
        )
        self.assertEqual(
            [note.text for note in found[Severity.OTHER]["garage/README.md"]],
            ["In Pat: X."],
        )
        self.assertTrue(found[Severity.OTHER]["garage/README.md"][0].node)

    def test_write(self) -> None:
        """Written by severity; unchanged files left alone; gone ones
        and empty directories removed."""
        one: Issue = Issue(
            "garage", PurePosixPath("tools/drill"), Severity.IMPORTANT, "A."
        )
        two: Issue = Issue(
            "garage", PurePosixPath("tools"), Severity.OTHER, "B."
        )
        written: list[Path] = write_issues(self.home, [one, two], [self.shop])
        important: Path = (
            self.home / "issues/important/garage/tools/drill/README.md"
        )
        other: Path = self.home / "issues/other/garage/tools/README.md"
        self.assertEqual(sorted(written), sorted([important, other]))
        self.assertEqual(
            notes.read_notes(important),
            [
                notes.Note(
                    "garage/tools/drill/README.md", "", "", "", "", "A.", True
                )
            ],
        )
        self.assertEqual(write_issues(self.home, [one, two], [self.shop]), [])
        self.assertEqual(
            write_issues(self.home, [two], [self.shop]), [important]
        )
        self.assertFalse((self.home / "issues/important/shop").exists())
        self.assertTrue(other.is_file())

    def test_followed_first(self) -> None:
        """The issues layers are read first: Important, Other, then
        Internal."""
        issue: Issue = Issue(
            "guide", PurePosixPath("basics.md"), Severity.OTHER, "Look."
        )
        guide: Layer = Layer("guide", books.DOCS, LayerKind.SHOP, False)
        write_issues(self.home, [issue], [guide])
        found: list[tuple[str, notes.Note]] = notes.followed_notes(
            books.DOCS / "basics.md", self.home
        )
        self.assertEqual(found[0][0], "Other")
        self.assertEqual(found[0][1].text, "In guide: Look.")

    def test_broken(self) -> None:
        """An issues file that does not read is said."""
        self.assertEqual(broken(self.home), "")
        bad: Path = self.home / "issues/other/guide/basics.md"
        bad.parent.mkdir(parents=True)
        bad.write_bytes(b"\xff\xfe\xfa")
        self.assertIn("The Other issues can not be read", broken(self.home))

    def test_checker_caches_read_only(self) -> None:
        """A read only layer is checked once (until forgotten); a
        written one at every run."""
        root: Path = self.top / "theirs"
        root.mkdir()
        (root / "README.md").write_text("# T\n", encoding="utf-8")
        theirs: Layer = Layer("theirs", root, LayerKind.SHOP, False)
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
