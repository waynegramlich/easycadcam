"""Tests of the user's notes on pages (`T.d~8` #S5)."""

import stat
import sys
import unittest
from pathlib import Path

from overlay_tree_gui import notes
from overlay_tree_gui.notes import Note
from overlay_tree_gui.overrides import override
from overlay_tree_gui.page_search import Glob, shown_text
from tests.scratch_dir import ScratchDirTest

# A page with the same words twice, under different headings.
PAGE: str = """\
# Drills

A jobber drill is long.

## Center drills

A center drill is short and stiff, so it starts a hole.

## Spot drills

A spot drill is short too.
"""


class NotesTest(ScratchDirTest):
    """The notes file, notes held by their words, renames."""

    @override
    def setUp(self) -> None:
        """A page and a notes file's place in a scratch home."""
        super().setUp()
        self.page: Path = self.write("docs/drills.md", PAGE)
        self.file: Path = notes.notes_file(self.top)

    def note_on(self, words: str, occurrence: int, text: str) -> Note:
        """Make a note on the `occurrence`th place of some words.

        Arguments:
        * `words` (`str`): The words.
        * `occurrence` (`int`): Which place, from 0.
        * `text` (`str`): The note.

        Returns:
        * (`Note`): The note.
        """
        shown: str = shown_text(PAGE)
        start: int = -1
        for _ in range(occurrence + 1):
            start = shown.index(words, start + 1)
        return notes.make_note(
            notes.page_key(self.page, self.top),
            PAGE,
            (start, start + len(words)),
            text,
        )

    def test_make_and_find(self) -> None:
        """A note keeps its words, those around and its heading, and is
        found at the same place, not at the same words elsewhere."""
        note: Note = self.note_on("is short", 1, "Spot drills!")
        self.assertEqual(note.page, "docs/drills.md")
        self.assertEqual(note.heading, "Spot drills")
        self.assertEqual(note.before, "A spot drill")
        self.assertEqual(note.after, "too.")
        shown: str = shown_text(PAGE)
        span: tuple[int, int] | None = notes.find_note(note, shown)
        assert span is not None
        self.assertEqual(span[0], shown.rindex("is short"))
        self.assertFalse(notes.is_detached(note, self.top))

        # Gone from the page: detached, not dropped.
        self.page.write_text("# Drills\n", encoding="utf-8", newline="\n")
        self.assertTrue(notes.is_detached(note, self.top))

    def test_file(self) -> None:
        """Written private, read back the same, edits made meanwhile
        kept; a text with globs' characters is found literally."""
        first: Note = self.note_on("jobber drill", 0, "Long.\n\n* a list")
        notes.add_note(self.file, first)
        # Windows has no such mode bits (a profile is private to its user).
        written: Path = self.file / "docs" / "drills.md"
        if sys.platform != "win32":
            self.assertEqual(stat.S_IMODE(written.stat().st_mode), 0o600)
        self.assertEqual(notes.read_notes(self.file), [first])
        self.assertIn(
            "## [jobber drill](docs/drills.md)",
            (written.read_text(encoding="utf-8")),
        )

        # The user's edit in their editor is kept by the next write.
        edited: str = written.read_text(encoding="utf-8").replace(
            "Long.", "Very long."
        )
        written.write_text(edited, encoding="utf-8", newline="\n")
        second: Note = self.note_on("center drill", 0, "Stiff.")
        both: list[Note] = notes.add_note(self.file, second)
        self.assertEqual(both[0].text, "Very long.\n\n* a list")
        self.assertEqual(notes.read_notes(self.file), both)
        self.assertEqual(notes.literal_glob("a*b?[c"), "a[*]b[?][[]c")

    def test_rename(self) -> None:
        """Renamed in the GUI: paths rewritten, a directory's too;
        renamed outside: found again by its words."""
        notes.add_note(self.file, self.note_on("jobber", 0, "x"))
        moved: Path = self.top / "docs" / "holes.md"
        self.page.rename(moved)
        self.assertEqual(notes.rename_page(self.file, self.page, moved), 1)
        self.assertEqual(notes.read_notes(self.file)[0].page, "docs/holes.md")
        self.assertEqual(
            notes.rename_page(self.file, self.top / "docs", self.top / "d"),
            1,
        )
        self.assertEqual(notes.read_notes(self.file)[0].page, "d/holes.md")

        # Outside: the page is gone from where the note says.
        other: Path = self.write("other.md", "# Other\n\nNothing here.\n")
        self.assertEqual(notes.refind_moved(self.file, [other, moved]), 1)
        self.assertEqual(notes.read_notes(self.file)[0].page, "docs/holes.md")
        self.assertEqual(notes.refind_moved(self.file, [other, moved]), 0)

    def test_refind_notes(self) -> None:
        """At start, every page under the home is looked in."""
        self.assertEqual(notes.refind_notes(self.top), 0)  # No notes.
        notes.add_note(self.file, self.note_on("jobber", 0, "x"))
        self.page.rename(self.top / "drills.md")
        self.assertEqual(notes.refind_notes(self.top), 1)
        self.assertEqual(notes.read_notes(self.file)[0].page, "drills.md")

    def test_note_hits(self) -> None:
        """A search finds the notes' text, counted by page."""
        found: dict[str, int] = notes.note_hits(
            Glob("stiff"),
            [
                self.note_on("center drill", 0, "Stiff, stiff."),
                self.note_on("jobber", 0, "Long."),
            ],
        )
        self.assertEqual(found, {"docs/drills.md": 2})

    def test_damaged(self) -> None:
        """A section with no readable anchor is kept, detached."""
        self.file.write_text(
            "# Notes\n\n## [docs/drills.md](docs/drills.md)\n\nMine.\n",
            encoding="utf-8",
            newline="\n",
        )
        kept: list[Note] = notes.read_notes(self.file)
        self.assertEqual([note.text for note in kept], ["Mine."])
        self.assertTrue(notes.is_detached(kept[0], self.top))


if __name__ == "__main__":
    unittest.main()
