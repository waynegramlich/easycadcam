"""Tests of notes in the page viewer, shown in the page but never
written into it (`T.d~8` #S6, #e55).

Run alone with `python3 -m unittest tests.qt.test_note_bar`.
"""

import stat
import unittest
from pathlib import Path

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QTextBlock, QTextCursor, QTextFormat
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from scraftcam import books, notes
from scraftcam.gui import (
    gui_recorder,
    note_bar,
    recorded_actions,
    window,
    window_exposed,
)
from scraftcam.gui.app import App
from scraftcam.gui.note_bar import NOTE_TEXT_COLOR, NoteBar, shown_line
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

    def attach(self, words: str) -> None:
        """Attach a note to words, as the user does: [Attach Private
        Note], a highlight, the mouse let go.

        Arguments:
        * `words` (`str`): The words, found once on the page.
        """
        self.notes.note_button.click()
        picked: dict[str, object] = window_exposed.page_select(words)
        self.assertEqual(picked["matches"], 1)
        self.assertTrue(window_exposed.note_release()["attached"])

    def test_attach(self) -> None:
        """[Attach Private Note] is never greyed; pressed, its guide
        says what to do and counts the places a highlight matches, red
        until only it does, then green; letting go on red attaches
        nothing, on green the note; [Cancel] and Esc stop (#e74)."""
        button = self.notes.note_button
        self.assertEqual(button.text(), "Attach Private Note")
        self.assertTrue(button.isEnabled())
        self.assertTrue(self.notes.guide_row.isHidden())
        button.click()
        self.assertFalse(self.notes.guide_row.isHidden())
        self.assertIn("highlight the text", self.notes.guide_row.guide.text())

        # A word found often: red, and letting go attaches nothing.
        many: dict[str, object] = window_exposed.page_select("the")
        self.assertGreater(int(str(many["matches"])), 1)
        self.assertIn("places match", self.notes.guide_row.guide.text())
        self.assertIn(
            note_bar.MATCH_MANY, self.notes.guide_row.guide.styleSheet()
        )
        self.assertFalse(window_exposed.note_release()["attached"])
        self.assertTrue(self.notes.card.isHidden())

        # Words found once: green, and letting go attaches the note.
        words: str = self.words()
        window_exposed.page_select(words)
        self.assertIn(
            note_bar.MATCH_ONE, self.notes.guide_row.guide.styleSheet()
        )
        self.assertTrue(window_exposed.note_release()["attached"])
        self.assertTrue(self.notes.guide_row.isHidden())
        self.assertFalse(self.notes.card.isHidden())
        window_exposed.note_close()

        # [Cancel] and Esc stop waiting, the highlight gone (#e84).
        button.click()
        window_exposed.page_select("the")
        self.notes.guide_row.cancel_button.click()
        self.assertTrue(self.notes.guide_row.isHidden())
        self.assertFalse(self.notes.browser.textCursor().hasSelection())
        button.click()
        QTest.keyClick(self.notes.browser, Qt.Key.Key_Escape)
        self.assertTrue(self.notes.guide_row.isHidden())
        self.assertFalse(self.notes.guide_row.waiting)

    def test_recorded(self) -> None:
        """While recording, each key typed in the card is a
        `key_press` step, and each note made or replaced an `observed`
        one; the keys replayed type the same note (#e82)."""
        path: Path = gui_recorder.begin(
            "", window.problems_now, shop=None, directory=self.top
        )
        self.addCleanup(gui_recorder.end)
        recorded_actions.watch(window.WINDOWS)
        self.attach(self.words())
        self.top_window.activateWindow()
        self.notes.box.setFocus()
        QApplication.setActiveWindow(self.top_window)
        QTest.keyClicks(self.notes.box, "Hi!")
        QTest.keyClick(self.notes.box, Qt.Key.Key_Backspace)
        self.notes.write_box()
        gui_recorder.end()
        steps: list[dict[str, object]] = gui_recorder.steps(path)
        keys: list[dict[str, object]] = [
            step for step in steps if step["call"] == "key_press"
        ]
        self.assertEqual(len(keys), 4)
        arguments = keys[0]["arguments"]
        assert isinstance(arguments, dict)
        self.assertEqual(arguments["target"], "noteBox")
        self.assertEqual(arguments["text"], "H")
        seen: list[str] = [
            str(dict(step["arguments"])["what"])  # type: ignore[call-overload]
            for step in steps
            if step["call"] == "observed"
        ]
        self.assertIn("note made", seen)
        self.assertIn("note replaced", seen)

        # The keys replayed into a new note's box.
        window_exposed.note_close()
        self.attach(self.words(3, 4))
        step: dict[str, object]
        typed: str = ""
        for step in keys:
            given = step["arguments"]
            assert isinstance(given, dict)
            typed = window_exposed.key_press(**given)
        self.assertEqual(typed, "Hi")
        window_exposed.note_close()  # No write left for the next test.

    def test_pause_after_space(self) -> None:
        """A pause right after a space, then more typing, is still one
        note (#e81: the file keeps no end spaces, so the note was not
        found again and a second was added)."""
        self.attach(self.words())
        QTest.keyClicks(self.notes.box, "is an ")
        self.notes.write_box()  # The pause.
        QTest.keyClicks(self.notes.box, "awe")
        self.notes.write_box()
        self.assertEqual(self.texts(), ["is an awe"])

    def test_other_file(self) -> None:
        """A write still pending when notes move to another file is
        dropped there (#e83)."""
        self.attach(self.words())
        QTest.keyClicks(self.notes.box, "mine")
        elsewhere: Path = self.top / "elsewhere"
        notes.use_notes(elsewhere)
        self.notes.write_box()
        self.assertFalse(notes.notes_file(elsewhere).exists())

    def test_card_over_buttons(self) -> None:
        """The card covers the page's buttons, not its words: they are
        scrolled to just under it, the cursor in its box (#e78)."""
        self.top_window.resize(720, 627)
        qt_app.process_events()
        words: str = self.words()
        self.attach(words)
        host = self.notes.card.parentWidget()
        assert host is not None
        self.assertIs(host, self.notes.guide_row.parentWidget())
        at: int = self.notes.browser.toPlainText().find(words)
        start: QTextCursor = QTextCursor(self.notes.browser.document())
        start.setPosition(at)
        spot = self.notes.browser.cursorRect(start)
        top: int = (
            self.notes.browser.viewport().mapTo(host, spot.topLeft()).y()
        )
        card = self.notes.card.geometry()
        if card.y() == 0:  # Over the buttons, the words under it.
            self.assertGreater(top, card.bottom())
        else:  # Near the page's top: under the words.
            self.assertGreater(card.top(), top + spot.height())
        self.assertIn("Note on:", self.notes.about.text())

        # Words further down: the card over the buttons, the page
        # scrolled to put them just under it.
        window_exposed.note_close()
        far: str = "Eventually, your viewer"
        self.notes.note_button.click()
        window_exposed.page_select(far)
        self.assertTrue(window_exposed.note_release()["attached"])
        at = self.notes.browser.toPlainText().find(far)
        start.setPosition(at)
        spot = self.notes.browser.cursorRect(start)
        top = self.notes.browser.viewport().mapTo(host, spot.topLeft()).y()
        self.assertEqual(self.notes.card.y(), 0)
        self.assertGreater(top, self.notes.card.geometry().bottom())
        self.assertLess(top, self.notes.card.geometry().bottom() + 40)
        self.assertTrue(self.notes.browser.viewport().rect().contains(spot))

    def test_not_now(self) -> None:
        """[Not Now] drops a new note, and puts an older one back as
        it was; [Delete Note] shows only for an older one (#e79a)."""
        words: str = self.words()
        self.attach(words)
        self.assertTrue(self.notes.delete_button.isHidden())
        window_exposed.note_type("kept")
        self.notes.not_now_button.click()
        self.assertEqual(notes.read_notes(self.file), [])
        self.attach(words)
        window_exposed.note_type("kept")
        self.notes.close_button.click()
        window_exposed.note_pick(0)
        self.assertFalse(self.notes.delete_button.isHidden())
        window_exposed.note_type("changed")
        self.notes.not_now_button.click()
        self.assertEqual(
            [note.text for note in notes.read_notes(self.file)], ["kept"]
        )
        window_exposed.note_pick(0)
        self.notes.delete_button.click()
        self.assertEqual(notes.read_notes(self.file), [])

    def test_note(self) -> None:
        """A note made on words is shown in the page, never written
        into it; private, marked black on yellow; a click on its line
        opens it; a search keeps the marks; [Close] keeps a note with
        text, and an empty one goes."""
        words: str = self.words()
        self.attach(words)
        self.assertFalse(self.notes.card.isHidden())
        self.assertIn(notes.EMPTY_NOTE, self.notes.browser.toPlainText())
        listed: dict[str, object] = window_exposed.note_type("Mine, qxz.")
        self.assertEqual(listed["notes"], ["Mine, qxz."])
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)
        kept: list[Note] = notes.read_notes(self.file)
        self.assertEqual([note.text for note in kept], ["Mine, qxz."])
        self.assertEqual(kept[0].words, words)

        # The card shows the note as typed; the page waits for [Close]
        # (#e72a, #e73a).
        self.assertEqual(self.notes.preview.toPlainText(), "Mine, qxz.")
        self.assertIn(notes.EMPTY_NOTE, self.notes.browser.toPlainText())

        # Medium blue, no background, in light and dark (#e89-#e91).
        marks: int = len(self.notes.browser.extraSelections())
        self.assertEqual(marks, 1)
        mark = self.notes.browser.extraSelections()[0]
        self.assertEqual(
            mark.format.foreground().color().name(), NOTE_TEXT_COLOR
        )
        self.assertFalse(
            mark.format.hasProperty(QTextFormat.Property.BackgroundBrush)
        )

        # A search marks its hits and keeps the note's mark.
        window_exposed.search(words.split()[0])
        self.assertGreater(len(self.notes.browser.extraSelections()), marks)

        # [Close]: in the page shown, not in its file; then a click on
        # the note's line opens it again.
        window_exposed.note_close()
        self.assertTrue(self.notes.card.isHidden())
        shown: str = self.notes.browser.toPlainText()
        self.assertIn("\n\nNote: Mine, qxz.\n\n", shown)  # #e87a.
        self.assertEqual(self.page.read_text(encoding="utf-8"), self.before)
        self.click_line("Note: Mine, qxz.")
        self.assertFalse(self.notes.card.isHidden())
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
        self.notes.new_note()  # Attached; matching is test_attach's.
        window_exposed.note_type("one")
        window_exposed.note_type("one two")
        self.assertEqual(self.texts(), ["one two"])

        # The typing, as one step: the box shows the note as made.
        self.press("undo")
        self.assertEqual(self.texts(), [""])
        self.assertFalse(self.notes.card.isHidden())
        self.assertEqual(self.notes.box.toPlainText(), "")
        self.assertEqual(self.notes.browser.textCursor().selectedText(), words)

        # The note itself: its box closes, its words still selected.
        self.press("undo")
        self.assertEqual(self.texts(), [])
        self.assertTrue(self.notes.card.isHidden())
        self.assertEqual(self.notes.browser.textCursor().selectedText(), words)
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)

        # [Redo] twice: back as it was, its box open again.
        self.press("redo")
        self.assertFalse(self.notes.card.isHidden())
        self.press("redo")
        self.assertEqual(self.texts(), ["one two"])
        self.assertEqual(self.notes.box.toPlainText(), "one two")
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o600)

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

        # The same note opened again: its new typing is a new step.
        window_exposed.note_pick(0)
        window_exposed.note_type("first, more")
        window_exposed.note_pick(0)
        window_exposed.note_type("first, more again")
        self.press("undo")
        self.assertEqual(self.texts(), ["first, more"])


if __name__ == "__main__":
    unittest.main()
