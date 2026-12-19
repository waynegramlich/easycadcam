"""Tests of notes in the page viewer, shown in the page but never
written into it (`T.d~8` #S6, #e55).

Run alone with `python3 -m unittest tests.qt.test_note_bar`.
"""


# Its page helpers are also in `layeredtree`'s `test_note_bar`, which
# these tests can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import stat
import unittest
from pathlib import Path

from layeredtree import books, notes
from layeredtree.gui import (
    window,
    window_exposed,
)
from layeredtree.gui.app import App
from layeredtree.gui.note_bar import NoteBar
from layeredtree.gui.note_edit import NoteEdit
from layeredtree.notes import Note
from layeredtree.overrides import override
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QTextBlock, QTextCursor
from PySide6.QtTest import QTest

from easycadcam.program.gui.shop_app import ShopApp
from easycadcam.program.shops import EXAMPLE_SHOP
from tests import qt_app
from tests.scratch_dir import ScratchDirTest


class ShownLineTest(unittest.TestCase):
    """The line a note shows in its page."""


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
        model: App = ShopApp(EXAMPLE_SHOP / "shop.toml", None)
        model.workspace = (
            self.top / ".easycadcam" / "workspaces" / "default.toml"
        )
        model.reload_tree()
        self.top_window: window.Window = window.Window(model)
        self.top_window.show()
        self.page: Path = books.DOCS / "basics.md"
        self.before: str = self.page.read_text(encoding="utf-8")
        window_exposed.select(str(self.page))
        qt_app.process_events()
        self.notes: NoteBar = window_exposed.shown_notes(0)
        self.file: Path = self.top / "easycadcam" / "notes"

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

    def kept(self) -> list[Note]:
        """Return the notes as written.

        Returns:
        * (`list[Note]`): Every note.
        """
        return notes.read_notes(self.file)

    def test_make_type_done(self) -> None:
        """A new note opens the editor, empty, cursor in it; typed
        keys are written, the page never; a key outside the note is
        put back; [Done] leaves; emptied, the note goes (#f15, #f19,
        #f21)."""
        edit: NoteEdit = self.attach("loosely modeled")
        self.assertEqual(edit.current, 0)
        self.assertEqual(
            edit.text.textCursor().selectedText(),
            notes.placeholder("loosely modeled"),
        )
        self.assertIn("***loosely modeled***", edit.text.toPlainText())

        # Typed keys go into the note and are written.
        QTest.keyClicks(edit.text, "Hi *there*")
        edit.write()
        self.assertEqual([note.text for note in self.kept()], ["Hi *there*"])
        self.assertEqual(self.page.read_text(encoding="utf-8"), self.before)
        self.assertIn("Note: Hi *there*", edit.text.toPlainText())

        # A key outside the note is put back, and said.
        before: str = edit.text.toPlainText()
        cursor: QTextCursor = edit.text.textCursor()
        cursor.setPosition(0)
        edit.text.setTextCursor(cursor)
        QTest.keyClicks(edit.text, "X")
        self.assertEqual(edit.text.toPlainText(), before)
        self.assertIn("Only the note", edit.said.text())

        # Emptied and [Done]: the note goes, the page comes back.
        window_exposed.note_type("")
        self.assertEqual(window_exposed.note_close()["notes"], [])
        self.assertIsNone(self.top_window.panels[0].note_edit)

    def test_two_notes(self) -> None:
        """A click into another note edits it; Esc leaves (#f17,
        #f20); a click on a note in the page opens the editor on it."""
        edit: NoteEdit = self.attach("loosely modeled")
        window_exposed.note_type("First.")
        QTest.keyClick(edit.text, Qt.Key.Key_Escape)
        qt_app.process_events()
        self.assertIsNone(self.top_window.panels[0].note_edit)
        self.notes = window_exposed.shown_notes(0)
        edit = self.attach("typical web browser")
        window_exposed.note_type("Second.")
        self.assertEqual(len(edit.spans), 2)

        # Into the first note's text: it is edited now.
        first: int = next(
            index
            for index, (note, _, _) in enumerate(edit.spans)
            if note.text == "First."
        )
        cursor: QTextCursor = edit.text.textCursor()
        cursor.setPosition(edit.spans[first][1] + 2)
        edit.text.setTextCursor(cursor)
        self.assertEqual(edit.current, first)
        QTest.keyClicks(edit.text, "!")
        edit.write()
        self.assertEqual(
            sorted(note.text for note in self.kept()), ["Fi!rst.", "Second."]
        )

        # From the page: a click on a note's line opens it.
        window_exposed.note_close()
        self.notes = window_exposed.shown_notes(0)
        state: dict[str, object] = window_exposed.note_pick(0)
        self.assertIn(state["text"], ("Fi!rst.", "Second."))


if __name__ == "__main__":
    unittest.main()
