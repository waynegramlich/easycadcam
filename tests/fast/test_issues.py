"""Tests of the issues layers (`T.d~8` #S3, `issues.py`)."""

import shutil
import tempfile
import unittest
from pathlib import Path, PurePosixPath

from layeredtree import notes
from layeredtree.application import tree_flavor
from layeredtree.issues import (
    broken,
    issue_notes,
    write_issues,
)
from layeredtree.layers import Layer, Mode
from layeredtree.overlay.checks import Issue, Severity
from layeredtree.overrides import override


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

    def test_layer_named(self) -> None:
        """An issue in a layer not the user's names it."""
        other: Layer = Layer(
            "Pat", self.shop.root, tree_flavor(), Mode.READ_ONLY
        )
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

    def test_broken(self) -> None:
        """An issues file that does not read is said."""
        self.assertEqual(broken(self.home), "")
        bad: Path = self.home / "issues/other/guide/basics.md"
        bad.parent.mkdir(parents=True)
        bad.write_bytes(b"\xff\xfe\xfa")
        self.assertIn("The Other issues can not be read", broken(self.home))


if __name__ == "__main__":
    unittest.main()
