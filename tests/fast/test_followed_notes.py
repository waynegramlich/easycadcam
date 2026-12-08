"""The notes of a followed layer on a page (`T.d~8` #h33c, #h74)."""

import unittest
from pathlib import Path

from overlay_tree_gui import books
from overlay_tree_gui.page_search import shown_text
from scraftcam.program import notes
from scraftcam.program.notes import Note


class FollowedNotesTest(unittest.TestCase):
    """The package's own notes layer, followed as "scraftcam"."""

    def test_example_notes(self) -> None:
        """The Guide's basics page has the example notes, each named
        "scraftcam" and each found on the page; another page none."""
        home: Path = Path("/no/such/home")
        page: Path = books.DOCS / "basics.md"
        found: list[tuple[str, Note]] = notes.followed_notes(page, home)
        self.assertGreaterEqual(len(found), 3)
        shown: str = shown_text(page.read_text(encoding="utf-8"))
        name: str
        note: Note
        for name, note in found:
            self.assertEqual(name, "scraftcam")
            self.assertIsNotNone(notes.find_note(note, shown))
        self.assertEqual(
            notes.followed_notes(books.DOCS / "downloading.md", home), []
        )


if __name__ == "__main__":
    unittest.main()
