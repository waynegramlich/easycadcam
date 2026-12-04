"""Tests of notes in the page viewer, shown in the page but never
written into it (`T.d~8` #S6, #e55).

Run alone with `python3 -m unittest tests.qt.test_note_bar`.
"""

import stat
import unittest
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QTextBlock, QTextCursor
from PySide6.QtTest import QTest

from scraftcam import books, notes
from scraftcam.gui import window, window_exposed
from scraftcam.gui.app import App
from scraftcam.gui.note_bar import NoteBar, shown_line
from scraftcam.notes import Note
from scraftcam.shops import EXAMPLE_SHOP
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


class ShownLineTest(unittest.TestCase):
    """The line a note shows in its page."""

    def test_shown_line(self) -> None:
        """Its text's first line; an empty note says so."""
        note: Note = Note("a.md", "", "", "drill", "", "one two\nthree")
        self.assertEqual(shown_line(note), "one two")
        self.assertEqual(
            shown_line(Note("a.md", "", "", "drill", "", "")),
            notes.EMPTY_NOTE,
        )


class NoteBarTest(ScratchDirTest):
    """[Note], the box, the note in the page, [Close], [Undo]."""

    def setUp(self) -> None:
        """A window on the example shop, notes kept in a scratch home,
        the Guide's basics page shown."""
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
        self.page: Path = books.DOCS / "docs" / "basics.md"
        self.before: str = self.page.read_text(encoding="utf-8")
        window_exposed.select(str(self.page))
        qt_app.process_events()
        self.notes: NoteBar = window_exposed.shown_notes(0)
        self.file: Path = self.top / "scraftcam" / "notes.md"

    def words(self, count: int = 2, skip: int = 1) -> str:
        """Return some words of the page's first paragraph, as shown.

        Arguments:
        * `count` (`int`): How many.
        * `skip` (`int`): How many to pass first.

        Returns:
        * (`str`): The words.
        """
        block: QTextBlock = self.notes.browser.document().begin()
        while block.isValid():
            found: list[str] = block.text().split()
            if (
                block.blockFormat().headingLevel() == 0
                and block.textList() is None
                and len(found) > skip + count
            ):
                return " ".join(found[skip : skip + count])
            block = block.next()
        raise AssertionError("no paragraph on the page")

    def click_line(self, text: str) -> None:
        """Click the page's line showing a text, as the user does.

        Arguments:
        * `text` (`str`): The line's text.
        """
        browser = self.notes.browser
        block: QTextBlock = browser.document().begin()
        while block.isValid() and block.text().strip() != text:
            block = block.next()
        self.assertTrue(block.isValid(), text)
        cursor: QTextCursor = QTextCursor(block)
        browser.setTextCursor(cursor)
        place: QPoint = browser.cursorRect(cursor).center()
        QTest.mouseClick(
            browser.viewport(), Qt.MouseButton.LeftButton, pos=place
        )

    def test_note(self) -> None:
        """A note made on words is shown in the page, never written
        into it; private, marked black on yellow; a click on its line
        opens it; a search keeps the marks; [Close] keeps a note with
        text, and an empty one goes."""
        self.assertFalse(self.notes.note_button.isEnabled())
        words: str = self.words()
        picked: dict[str, object] = window_exposed.page_select(words)
        self.assertTrue(picked["note"])
        self.notes.note_button.click()
        self.assertFalse(self.notes.box.isHidden())
        self.assertIn(notes.EMPTY_NOTE, self.notes.browser.toPlainText())
        listed: dict[str, object] = window_exposed.note_type("Mine, qxz.")
        self.assertEqual(listed["notes"], ["Mine, qxz."])
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)
        kept: list[Note] = notes.read_notes(self.file)
        self.assertEqual([note.text for note in kept], ["Mine, qxz."])
        self.assertEqual(kept[0].words, words)

        # In the page shown, not in its file.
        shown: str = self.notes.browser.toPlainText()
        self.assertIn(f"{words}:\nMine, qxz.", shown)
        self.assertEqual(self.page.read_text(encoding="utf-8"), self.before)

        # Black on yellow, readable in dark mode too (the user).
        marks: int = len(self.notes.browser.extraSelections())
        self.assertEqual(marks, 1)
        mark = self.notes.browser.extraSelections()[0]
        self.assertEqual(mark.format.foreground().color().name(), "#000000")

        # A search marks its hits and keeps the note's mark.
        window_exposed.search(words.split()[0])
        self.assertGreater(len(self.notes.browser.extraSelections()), marks)

        # [Close], then a click on the note's line opens it again.
        window_exposed.note_close()
        self.assertTrue(self.notes.box.isHidden())
        self.click_line("Mine, qxz.")
        self.assertFalse(self.notes.box.isHidden())
        self.assertEqual(self.notes.box.toPlainText(), "Mine, qxz.")

        # Emptied and closed, it goes.
        window_exposed.note_type("")
        window_exposed.note_close()
        self.assertEqual(notes.read_notes(self.file), [])
        self.assertNotIn("Mine, qxz.", self.notes.browser.toPlainText())

    def press(self, button: str) -> None:
        """Press [Undo] or [Redo] on the top line.

        Arguments:
        * `button` (`str`): "undo" or "redo".
        """
        line = self.top_window.undo_bar
        (line.undo_button if button == "undo" else line.redo_button).click()
        qt_app.process_events()
        # The viewer shown now (showing the tree's focus may make one).
        self.notes = window_exposed.shown_notes(0)

    def texts(self) -> list[str]:
        """Return the notes' texts in the file."""
        return [note.text for note in notes.read_notes(self.file)]

    def test_undo(self) -> None:
        """[Undo] takes back typing (one step), then the note, each
        time with the box and the words as they were; [Redo] puts
        them back; the file stays private."""
        words: str = self.words()
        window_exposed.page_select(words)
        self.notes.note_button.click()
        window_exposed.note_type("one")
        window_exposed.note_type("one two")
        self.assertEqual(self.texts(), ["one two"])

        # The typing, as one step: the box shows the note as made.
        self.press("undo")
        self.assertEqual(self.texts(), [""])
        self.assertFalse(self.notes.box.isHidden())
        self.assertEqual(self.notes.box.toPlainText(), "")
        self.assertEqual(self.notes.browser.textCursor().selectedText(), words)

        # The note itself: its box closes, its words still selected.
        self.press("undo")
        self.assertEqual(self.texts(), [])
        self.assertTrue(self.notes.box.isHidden())
        self.assertEqual(self.notes.browser.textCursor().selectedText(), words)
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)

        # [Redo] twice: back as it was, its box open again.
        self.press("redo")
        self.assertFalse(self.notes.box.isHidden())
        self.press("redo")
        self.assertEqual(self.texts(), ["one two"])
        self.assertEqual(self.notes.box.toPlainText(), "one two")
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)

    def test_undo_steps(self) -> None:
        """A second note is a step of its own, and so is typing in a
        note opened again."""
        window_exposed.page_select(self.words(1, 1))
        self.notes.note_button.click()
        window_exposed.note_type("first")
        window_exposed.page_select(self.words(1, 0))
        self.notes.note_button.click()
        self.assertEqual(self.texts(), ["first", ""])
        self.press("undo")
        self.assertEqual(self.texts(), ["first"])

        # The same note opened again: its new typing is a new step.
        window_exposed.note_pick(0)
        window_exposed.note_type("first, more")
        window_exposed.note_pick(0)
        window_exposed.note_type("first, more again")
        self.press("undo")
        self.assertEqual(self.texts(), ["first, more"])


if __name__ == "__main__":
    unittest.main()
