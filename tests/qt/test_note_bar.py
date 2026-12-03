"""Tests of notes in the page viewer (`T.d~8` #S6)."""

import stat
import unittest
from pathlib import Path

from scraftcam import notes
from scraftcam.gui import window, window_exposed
from scraftcam.gui.app import App
from scraftcam.gui.note_bar import NoteBar, entry_text
from scraftcam.notes import Note
from scraftcam.shops import EXAMPLE_SHOP
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


class EntryTest(unittest.TestCase):
    """A note's line in the [Notes] list."""

    def test_entry_text(self) -> None:
        """Its words, detached or not, and its text's start."""
        note: Note = Note("a.md", "", "", "drill", "", "one two\nthree")
        self.assertEqual(
            entry_text(note, detached=False), '"drill": one two three'
        )
        self.assertIn("(detached)", entry_text(note, detached=True))


class NoteBarTest(ScratchDirTest):
    """[Note], the box, underlines, [Notes] and [Edit Notes]."""

    def setUp(self) -> None:
        """A window on the example shop, notes kept in a scratch home,
        the tools' page shown."""
        super().setUp()
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.addCleanup(notes.use_notes, None)
        model: App = App(EXAMPLE_SHOP / "shop.toml", None)
        model.settings = self.top / ".scraftcam" / "settings.toml"
        model.reload_tree()
        self.top_window: window.Window = window.Window(model)
        self.top_window.show()
        self.top_window.show_page_of(EXAMPLE_SHOP / "tools", editing=False)
        qt_app.process_events()
        self.notes: NoteBar = window_exposed.shown_notes(0)
        self.file: Path = self.top / "scraftcam" / "notes.md"

    def test_note(self) -> None:
        """A note made on words, written private, underlined, listed,
        picked again; a search keeps the underline."""
        self.assertFalse(self.notes.note_button.isEnabled())
        words: str = self.notes.browser.toPlainText().split()[0]
        picked: dict[str, object] = window_exposed.page_select(words)
        self.assertTrue(picked["note"])
        self.notes.note_button.click()
        self.assertFalse(self.notes.box.isHidden())
        listed: dict[str, object] = window_exposed.note_type("Mine, qxz.")
        self.assertEqual(len(listed["notes"]), 1)  # type: ignore[arg-type]
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)
        kept: list[Note] = notes.read_notes(self.file)
        self.assertEqual([note.text for note in kept], ["Mine, qxz."])
        self.assertEqual(kept[0].words, words)
        underlines: int = len(self.notes.browser.extraSelections())
        self.assertEqual(underlines, 1)

        # A search marks its hits and keeps the underline.
        window_exposed.search(words)
        self.assertGreater(
            len(self.notes.browser.extraSelections()), underlines
        )

        # Picked from the list: its words selected, its text shown.
        window_exposed.page_select(words[:1])
        again: dict[str, object] = window_exposed.note_pick(0)
        self.assertEqual(again["words"], words)
        self.assertEqual(again["text"], "Mine, qxz.")

        # [Edit Notes] asks for the notes file.
        asked: list[str] = []
        self.notes.edit.connect(asked.append)
        self.notes.edit_button.click()
        self.assertEqual(asked, [str(self.file)])


if __name__ == "__main__":
    unittest.main()
