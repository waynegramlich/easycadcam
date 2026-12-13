"""Tests of notes in the page viewer, shown in the page but never
written into it (`T.d~8` #S6, #e55).

Run alone with `python3 -m unittest layeredtree.tests.qt.test_note_bar`.
"""

import stat
import unittest
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QTextBlock, QTextCursor
from PySide6.QtTest import QTest

from layeredtree import books, identity, notes
from layeredtree.example import TREE
from layeredtree.gui import (
    notes_manager,
    window,
    window_exposed,
)
from layeredtree.gui.app import App
from layeredtree.gui.note_bar import NoteBar, shown_line
from layeredtree.gui.note_edit import NoteEdit
from layeredtree.notes import Note
from layeredtree.overrides import override
from layeredtree.tests import qt_app
from layeredtree.tests.scratch_dir import ScratchDirTest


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

    @override
    def setUp(self) -> None:
        """A window on the example shop, notes kept in a scratch home,
        the Guide's basics page shown."""
        super().setUp()
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.addCleanup(qt_app.close_every_window)
        self.addCleanup(notes.use_notes, None)
        model: App = App(TREE / "tree.toml", None)
        model.settings = (
            self.top / f".{identity.current().name}" / "settings.toml"
        )
        model.reload_tree()
        self.top_window: window.Window = window.Window(model)
        self.top_window.show()
        self.page: Path = books.DOCS / "using_the_tree.md"
        self.before: str = self.page.read_text(encoding="utf-8")
        window_exposed.select(str(self.page))
        qt_app.process_events()
        self.notes: NoteBar = window_exposed.shown_notes(0)
        self.file: Path = self.top / identity.current().name / "notes"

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

    def attach(self, words: str) -> NoteEdit:
        """Attach a note to words, as the user does: a highlight, then
        [Private Notes] (#f04).

        Arguments:
        * `words` (`str`): The words, found once on the page.

        Returns:
        * (`NoteEdit`): The note editor it opened (#f19).
        """
        picked: dict[str, object] = window_exposed.page_select(words)
        self.assertEqual(picked["matches"], 1)
        self.assertTrue(window_exposed.notes_press()["editing"])
        return window_exposed.shown_note_edit(0)

    def test_attach(self) -> None:
        """[Private Notes] is never greyed; with nothing highlighted
        the manager opens saying what to do; words in several places,
        or on another note, are refused there, saying why; words found
        once get a note, the note editor open on it (#e93, #e97,
        #e98)."""
        button = self.notes.note_button
        self.assertEqual(button.text(), "Private Notes")
        self.assertTrue(button.isEnabled())
        pressed: dict[str, object] = window_exposed.notes_press()
        self.assertFalse(pressed["editing"])
        manager = pressed["manager"]
        assert isinstance(manager, dict)
        self.assertTrue(manager["shown"])
        self.assertEqual(manager["said"], notes_manager.HIGHLIGHT_FIRST)
        self.assertFalse(window_exposed.notes_done()["shown"])

        # A word found often: the live count says so (#e93), and the
        # press is refused, saying so.
        window_exposed.page_select("the")
        self.assertFalse(self.notes.guide_row.isHidden())
        self.assertIn("places match", self.notes.guide_row.guide.text())
        pressed = window_exposed.notes_press()
        self.assertFalse(pressed["editing"])
        manager = pressed["manager"]
        assert isinstance(manager, dict)
        self.assertIn("places", str(manager["said"]))
        window_exposed.notes_done()

        # Words found once: a note, the editor open.
        words: str = self.words(3, 1)
        self.attach(words)
        window_exposed.note_type("One.")
        window_exposed.note_close()
        self.notes = window_exposed.shown_notes(0)

        # Words overlapping it: refused, naming its words.
        window_exposed.page_select(words.split()[1])
        pressed = window_exposed.notes_press()
        manager = pressed["manager"]
        assert isinstance(manager, dict)
        self.assertIn("overlap", str(manager["said"]))
        self.assertIn(words, str(manager["said"]))

    def _assert_private(self) -> None:
        """The notes tree is the user's alone (#e24): its directory
        700, whatever [Undo] and [Redo] put back in it."""
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o700)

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
        """[Undo] takes back typing, one pause at a time (#f22), then
        the note; the editor shows the file as it is then; [Redo]
        puts them back; the file stays private."""
        words: str = self.words()
        window_exposed.page_select(words)
        self.notes.new_note()  # Attached; matching is test_attach's.
        window_exposed.note_type("one")
        window_exposed.note_type("one two")
        self.assertEqual(self.texts(), ["one two"])
        self.press("undo")
        self.assertEqual(self.texts(), ["one"])
        edit: NoteEdit | None = self.top_window.panels[0].note_edit
        if edit is not None:
            self.assertIn("Note: one\n", edit.text.toPlainText())
        self.press("undo")
        self.press("undo")
        self.assertEqual(self.texts(), [])
        self._assert_private()
        self.press("redo")
        self.press("redo")
        self.press("redo")
        self.assertEqual(self.texts(), ["one two"])
        self._assert_private()

    def test_undo_steps(self) -> None:
        """A second note is a step of its own, and so is typing in a
        note opened again."""
        window_exposed.page_select(self.words(1, 1))
        self.notes.new_note()
        window_exposed.note_type("first")
        window_exposed.page_select(self.words(1, 0))
        self.notes.new_note()
        self.assertEqual(self.texts(), ["first", ""])
        self.press("undo")
        self.assertEqual(self.texts(), ["first"])
        self.top_window.panels[0].drop_note_edit()

        # The same note opened again: its new typing is a new step.
        window_exposed.note_pick(0)
        window_exposed.note_type("first, more")
        window_exposed.note_pick(0)
        window_exposed.note_type("first, more again")
        self.press("undo")
        self.assertEqual(self.texts(), ["first, more"])

    def kept(self) -> list[Note]:
        """Return the notes as written.

        Returns:
        * (`list[Note]`): Every note.
        """
        return notes.read_notes(self.file)


if __name__ == "__main__":
    unittest.main()
