"""Tests of notes in the page viewer, shown in the page but never
written into it (`T.d~8` #S6, #e55).

Run alone with `python3 -m unittest tests.qt.test_note_bar`.
"""


# Its page helpers are also in `layeredtree`'s `test_note_bar`, which
# these tests can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import stat
import time
import unittest
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QTextBlock, QTextCursor, QTextFormat
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from easycadcam.program.gui.shop_app import ShopApp
from easycadcam.program.shops import EXAMPLE_SHOP
from easycadcam.tests import qt_app
from easycadcam.tests.scratch_dir import ScratchDirTest
from layeredtree import books, notes
from layeredtree.gui import (
    gui_recorder,
    note_edit,
    recorded_actions,
    window,
    window_exposed,
)
from layeredtree.gui.app import App
from layeredtree.gui.note_bar import NOTE_TEXT_COLOR, NoteBar
from layeredtree.gui.note_edit import NoteEdit
from layeredtree.notes import Note
from layeredtree.overrides import override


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
        model.settings = self.top / ".easycadcam" / "settings.toml"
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

    def test_page_never_moves(self) -> None:
        """The line under the buttons is always shown, so a highlight
        made or taken away never moves the page under the mouse
        (#f28a); with nothing highlighted it says what to do."""
        browser = self.notes.browser
        line = self.notes.guide_row
        self.assertFalse(line.isHidden())
        self.assertIn("press [Private Notes]", line.guide.text())
        top: int = browser.mapTo(self.top_window, QPoint(0, 0)).y()
        window_exposed.page_select(self.words())
        qt_app.process_events()
        self.assertIn("Only this place", line.guide.text())
        self.assertEqual(browser.mapTo(self.top_window, QPoint(0, 0)).y(), top)
        cursor: QTextCursor = browser.textCursor()
        cursor.clearSelection()
        browser.setTextCursor(cursor)
        qt_app.process_events()
        self.assertFalse(line.isHidden())
        self.assertEqual(browser.mapTo(self.top_window, QPoint(0, 0)).y(), top)

    def test_new_note_shown(self) -> None:
        """A new note far down a page opens in view on both sides, its
        placeholder selected so the first key replaces it; left as is,
        the note goes (#f30-#f32)."""
        self.top_window.resize(720, 480)
        qt_app.process_events()
        text: str = self.notes.browser.toPlainText()
        words: str = " ".join(text.split()[-30:-27])
        self.attach(words)
        # The sides lined up once the knots are made
        # (`page_edit.KNOTS_MS`): later when the suite has slowed.
        edit: NoteEdit = window_exposed.shown_note_edit(0)
        deadline: float = time.monotonic() + 3
        while (
            not edit.made or edit.remake.isActive()
        ) and time.monotonic() < deadline:
            QTest.qWait(50)
        state: dict[str, object] = window_exposed.note_editor()
        self.assertTrue(state["left_in_view"])
        self.assertTrue(state["right_in_view"])
        self.assertEqual(state["selected"], notes.placeholder(words))
        self.assertEqual(state["text"], "")
        QTest.keyClicks(edit.text, "Mine")
        self.assertEqual(edit.note_text(), "Mine")
        window_exposed.note_type("")
        window_exposed.note_close()
        self.assertEqual(self.texts(), [])

    def test_keys_on_the_right(self) -> None:
        """A key typed on the right blinks a red message and moves
        nothing; a key typed on the left takes it away (#f33)."""
        edit: NoteEdit = self.attach(self.words())
        before: object = window_exposed.note_editor()["cursor"]
        QTest.keyClicks(edit.shown, "x")
        state: dict[str, object] = window_exposed.note_editor()
        self.assertEqual(state["said"], note_edit.LEFT_ONLY)
        self.assertEqual(state["cursor"], before)
        self.assertNotIn("x", str(state["text"]))
        QTest.keyClicks(edit.text, "y")
        self.assertNotEqual(
            window_exposed.note_editor()["said"], note_edit.LEFT_ONLY
        )

    def test_manager(self) -> None:
        """The manager lists the page's notes in page order, narrows
        them by a filter, [→] edits one, [Delete] and [Undelete]
        until dismissed, [Change Words] moves one, Esc dismisses
        (#e95-#e97, #f01-#f03, #f09, #f23)."""
        later: str = self.words(2, 6)
        self.attach(later)
        window_exposed.note_type("Later.")
        window_exposed.note_close()
        self.notes = window_exposed.shown_notes(0)
        earlier: str = self.words(2, 1)
        self.attach(earlier)
        window_exposed.note_type("Earlier.")
        window_exposed.note_close()
        self.notes = window_exposed.shown_notes(0)
        rows = window_exposed.notes_press()["manager"]
        assert isinstance(rows, dict)
        self.assertEqual(
            [row["words"] for row in rows["rows"]], [earlier, later]
        )

        # The filter narrows the rows.
        filtered = window_exposed.notes_filter("lat*")["rows"]
        assert isinstance(filtered, list)
        self.assertEqual([row["visible"] for row in filtered], [False, True])
        window_exposed.notes_filter("")

        # [Delete], then [Undelete]: back as it was.
        window_exposed.notes_row(1, "delete")
        self.assertEqual(self.texts(), ["Earlier."])
        window_exposed.notes_row(1, "delete")
        self.assertEqual(sorted(self.texts()), ["Earlier.", "Later."])

        # [→]: the note editor on it.
        window_exposed.notes_row(0, "go")
        self.assertEqual(window_exposed.note_editor()["text"], "Earlier.")
        window_exposed.note_close()
        self.notes = window_exposed.shown_notes(0)

        # [Change Words]: the next highlight found once gets the note.
        window_exposed.notes_press()
        window_exposed.notes_row(1, "change")
        moved: str = self.words(3, 10)
        window_exposed.page_select(moved)
        self.assertTrue(window_exposed.note_release()["attached"])
        self.assertIn(
            moved, [note.words for note in notes.read_notes(self.file)]
        )
        self.assertNotIn(
            later, [note.words for note in notes.read_notes(self.file)]
        )

        # Esc dismisses the manager.
        self.assertTrue(self.notes.manager.isVisible())
        QTest.keyClick(self.notes.manager.filter, Qt.Key.Key_Escape)
        self.assertFalse(self.notes.manager.isVisible())

    def test_recorded(self) -> None:
        """While recording, each key typed in the note editor is a
        `key_press` step, and each note made or replaced an `observed`
        one; the keys replayed type the same note (#e82, #S2)."""
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.top
        )
        self.addCleanup(gui_recorder.end)
        recorded_actions.watch(window.WINDOWS)
        edit: NoteEdit = self.attach(self.words())
        self.top_window.activateWindow()
        edit.text.setFocus()
        QApplication.setActiveWindow(self.top_window)
        QTest.keyClicks(edit.text, "Hi!")
        QTest.keyClick(edit.text, Qt.Key.Key_Backspace)
        edit.write()
        gui_recorder.end()
        steps: list[dict[str, object]] = gui_recorder.steps(path)
        keys: list[dict[str, object]] = [
            step for step in steps if step["call"] == "key_press"
        ]
        self.assertEqual(len(keys), 4)
        arguments = keys[0]["arguments"]
        assert isinstance(arguments, dict)
        self.assertEqual(arguments["target"], "noteMarkdown")
        self.assertEqual(arguments["text"], "H")
        seen: list[str] = [
            str(dict(step["arguments"])["what"])  # type: ignore[call-overload]
            for step in steps
            if step["call"] == "observed"
        ]
        self.assertIn("note made", seen)
        self.assertIn("note replaced", seen)

        # The keys replayed into a new note.
        window_exposed.note_type("")
        window_exposed.note_close()
        self.notes = window_exposed.shown_notes(0)
        edit = self.attach(self.words(3, 4))
        step: dict[str, object]
        for step in keys:
            given = step["arguments"]
            assert isinstance(given, dict)
            window_exposed.key_press(**given)
        self.assertEqual(edit.note_text(), "Hi")
        window_exposed.note_close()  # No write left for the next test.

    def test_pause_after_space(self) -> None:
        """A pause right after a space, then more typing, is still one
        note (#e81)."""
        edit: NoteEdit = self.attach(self.words())
        QTest.keyClicks(edit.text, "is an ")
        edit.write()  # The pause.
        QTest.keyClicks(edit.text, "awe")
        edit.write()
        self.assertEqual(self.texts(), ["is an awe"])

    def _assert_private(self) -> None:
        """The notes tree is the user's alone (#e24): its directory
        700, whatever [Undo] and [Redo] put back in it."""
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o700)

    def test_other_file(self) -> None:
        """A write still pending when notes move to another file is
        not written there (#e83)."""
        edit: NoteEdit = self.attach(self.words())
        QTest.keyClicks(edit.text, "mine")
        elsewhere: Path = self.top / "elsewhere"
        notes.use_notes(elsewhere)
        edit.write()
        self.assertNotIn(
            "mine",
            [
                note.text
                for note in notes.read_notes(notes.notes_file(elsewhere))
            ],
        )

    def test_note(self) -> None:
        """A note made on words is shown in the page, never written
        into it; private, in medium blue without a background; a
        search keeps the marks; a click on its line opens the editor
        on it; emptied and [Done], it goes."""
        words: str = self.words()
        self.attach(words)
        listed: dict[str, object] = window_exposed.note_type("Mine, qxz.")
        self.assertEqual(listed["notes"], ["Mine, qxz."])
        self._assert_private()
        kept: list[Note] = notes.read_notes(self.file)
        self.assertEqual([note.text for note in kept], ["Mine, qxz."])
        self.assertEqual(kept[0].words, words)
        window_exposed.note_close()
        self.notes = window_exposed.shown_notes(0)

        # In the page after its paragraph, blue (#e87a, #e89-#e91).
        shown: str = self.notes.browser.toPlainText()
        self.assertIn("\n\nNote: Mine, qxz.\n\n", shown)
        self.assertEqual(self.page.read_text(encoding="utf-8"), self.before)
        marks = [
            mark
            for mark in self.notes.browser.extraSelections()
            if mark.format.foreground().color().name() == NOTE_TEXT_COLOR
        ]
        self.assertEqual(len(marks), 2)  # The words and the note.
        self.assertEqual(
            marks[0].format.foreground().color().name(), NOTE_TEXT_COLOR
        )
        self.assertFalse(
            marks[0].format.hasProperty(QTextFormat.Property.BackgroundBrush)
        )

        # A search marks its hits and keeps the notes' marks.
        window_exposed.search(words.split()[0])
        self.assertGreater(len(self.notes.browser.extraSelections()), 2)

        # A click on the note's line: the editor, on it.
        self.click_line("Note: Mine, qxz.")
        edit: NoteEdit | None = self.top_window.panels[0].note_edit
        assert edit is not None
        self.assertEqual(edit.note_text(), "Mine, qxz.")

        # Emptied and [Done], it goes.
        window_exposed.note_type("")
        window_exposed.note_close()
        self.assertEqual(notes.read_notes(self.file), [])
        self.notes = window_exposed.shown_notes(0)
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
