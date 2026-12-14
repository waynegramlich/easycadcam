"""Generic copying between trees (`layeredtree.copying`, `T.t~5`
#S12, #q08)."""

import datetime
from pathlib import Path
from unittest import mock

from layeredtree import application, copying
from layeredtree.copies import COPIES, Origin, origins
from layeredtree.overrides import override
from layeredtree.tests.scratch_dir import ScratchDirTest

# The example's root file.
ROOT: str = "tree.toml"


class CopyingTest(ScratchDirTest):
    """Two scratch trees, `from` and `to`."""

    @override
    def setUp(self) -> None:
        """The two trees, `from` holding a few notes."""
        super().setUp()
        self.source: Path = self.top / "from"
        self.target: Path = self.top / "to"
        self.write(f"from/{ROOT}", 'name = "From"\n')
        self.write(f"to/{ROOT}", 'name = "To"\n')
        self.write("from/notes/a.md", "A\n")
        self.write("from/notes/deep/b.md", "B\n")
        self.write("from/notes/_order.toml", "order\n")
        self.write("from/notes/.hidden", "h\n")

    def test_title(self) -> None:
        """A tree's name, else its directory's."""
        self.assertEqual(copying.tree_title(self.source), "From")
        self.assertEqual(copying.tree_title(self.top / "none"), "none")

    def test_drop_files(self) -> None:
        """A file is itself; a directory every file under it but
        bookkeeping and hidden ones; plus what the application says it
        brings."""
        self.assertEqual(
            copying.drop_files(Path("notes/a.md"), self.source),
            [Path("notes/a.md")],
        )
        self.assertEqual(
            copying.drop_files(Path("notes"), self.source),
            [Path("notes/a.md"), Path("notes/deep/b.md")],
        )
        brings: list[Path] = [
            self.source / "notes/deep/b.md",
            Path("x"),
            Path("notes/a.md"),  # Already listed: once only.
        ]
        with mock.patch.object(
            application.current(), "copy_brings", return_value=brings
        ):
            self.assertEqual(
                copying.drop_files(Path("notes/a.md"), self.source),
                [Path("notes/a.md"), Path("notes/deep/b.md"), Path("x")],
            )

    def test_copy(self) -> None:
        """Copied to the same relative path, its origin recorded; the
        same drop again is "the same"; nothing written over."""
        day: datetime.date = datetime.date(2026, 12, 13)
        self.assertEqual(
            copying.files_problem(Path("notes"), self.source, self.target), ""
        )
        self.assertEqual(
            copying.written(Path("notes"), self.source, self.target),
            [self.target / "notes/a.md", self.target / "notes/deep/b.md"],
        )
        copied: list[Path] = copying.copy_files(
            Path("notes"), self.source, self.target, today=day
        )
        self.assertEqual(copied, [Path("notes/a.md"), Path("notes/deep/b.md")])
        self.assertEqual((self.target / "notes/deep/b.md").read_text(), "B\n")
        self.assertFalse((self.target / "notes/_order.toml").exists())
        found: dict[str, Origin] = origins(self.target)
        self.assertEqual(found["notes/a.md"].from_shop, "From")
        self.assertEqual(found["notes/a.md"].date, "2026-12-13")
        self.assertEqual(
            found["notes/a.md"].sha256,
            copying.digest(self.source / "notes/a.md"),
        )
        self.assertTrue((self.target / COPIES).is_file())
        self.assertEqual(
            copying.files_problem(Path("notes"), self.source, self.target),
            "Already here, the same.",
        )
        with self.assertRaises(ValueError):
            copying.copy_files(Path("notes"), self.source, self.target)

        # Partly there, the same: only the rest is copied.
        self.write("from/notes/c.md", "C\n")
        self.assertEqual(
            copying.copy_files(Path("notes"), self.source, self.target),
            [Path("notes/c.md")],
        )

    def test_refused(self) -> None:
        """The same tree, a gone item, a different file there (all or
        nothing), a read only tree, the application's reason."""
        notes: Path = Path("notes")
        self.assertEqual(
            copying.files_problem(notes, self.source, self.source),
            "It is already in this tree.",
        )
        self.assertIn(
            "is not in From",
            copying.files_problem(Path("gone"), self.source, self.target),
        )
        self.write("to/notes/deep/b.md", "Mine\n")
        self.assertEqual(
            copying.files_problem(notes, self.source, self.target),
            "notes/deep/b.md is already here and different; nothing copied.",
        )
        with self.assertRaises(ValueError):
            copying.copy_files(notes, self.source, self.target)
        self.assertFalse((self.target / "notes/a.md").exists())
        self.write("to/notes/a.md", "Other\n")
        self.assertIn(
            ", ...", copying.files_problem(notes, self.source, self.target)
        )
        hook: application.Application = application.current()
        with mock.patch.object(hook, "read_only", return_value="Locked"):
            self.assertEqual(
                copying.files_problem(notes, self.source, self.target),
                "To is read only: Locked",
            )
        with mock.patch.object(hook, "copy_problem", return_value="No."):
            self.assertEqual(
                copying.files_problem(notes, self.source, self.target), "No."
            )
        self.write("from/empty/_x.toml", "x\n")
        self.assertEqual(
            copying.files_problem(Path("empty"), self.source, self.target),
            "There is nothing in it to copy.",
        )
