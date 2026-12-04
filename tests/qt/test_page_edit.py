"""Tests of the built-in [Edit] tab (`T.d~8` #e59a).

Run alone with `python3 -m unittest tests.qt.test_page_edit`: the
Markdown typed on the left is written at once, and the page shown on
the right follows it; [Fixed Pitch] switches the typing's font.
"""

import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QFontInfo, QTextCursor
from PySide6.QtTest import QTest

from scraftcam import lock_step
from scraftcam.doc_editor import BUILT_IN, BUILT_IN_NAME
from scraftcam.gui import prompt, window
from scraftcam.gui.doc_viewer import SETTLE_MS
from scraftcam.gui.page_edit import PageEdit
from tests import qt_app


class PageEditTest(unittest.TestCase):
    """A page edited beside the page as shown."""

    def setUp(self) -> None:
        """A page of our own, in its tab."""
        # `enterContext()` closes it; pylint does not know that.
        folder: str = self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.addCleanup(qt_app.process_events)  # Deleted before.
        self.page: Path = Path(folder) / "README.md"
        self.page.write_text("# Before\n", encoding="utf-8")
        self.edit: PageEdit = PageEdit(self.page)
        self.addCleanup(self.edit.deleteLater)

    def test_shown_follows(self) -> None:
        """Typing writes the page, and the right side shows it."""
        self.assertIn("Before", self.edit.shown.toPlainText())
        self.edit.text.setPlainText("# After\n\nSome *words*.\n")
        self.assertEqual(
            self.page.read_text(encoding="utf-8"),
            "# After\n\nSome *words*.\n",
        )

        # The file is watched; the page is read again once settled.
        deadline: float = time.monotonic() + 3
        while "After" not in self.edit.shown.toPlainText():
            if time.monotonic() > deadline:
                break
            qt_app.process_events()
            time.sleep(SETTLE_MS / 1000 / 5)
        shown: str = self.edit.shown.toPlainText()
        self.assertIn("After", shown)
        self.assertIn("Some words.", shown)  # Markdown, not its marks.

    def test_emacs_keys(self) -> None:
        """Ctrl+A, E, F, B, N, P and D do what Emacs does (#e66)."""
        text = self.edit.text
        self.edit.show()
        text.setPlainText("abc\ndef\n")
        control: Qt.KeyboardModifier = Qt.KeyboardModifier.ControlModifier

        def press(key: Qt.Key) -> int:
            """Press Ctrl and a key; return where the cursor is."""
            QTest.keyClick(text, key, control)
            return text.textCursor().position()

        text.moveCursor(QTextCursor.MoveOperation.Start)
        self.assertEqual(press(Qt.Key.Key_E), 3)
        self.assertEqual(press(Qt.Key.Key_A), 0)
        self.assertEqual(press(Qt.Key.Key_F), 1)
        self.assertEqual(press(Qt.Key.Key_N), 5)
        self.assertEqual(press(Qt.Key.Key_B), 4)
        self.assertEqual(press(Qt.Key.Key_P), 0)
        press(Qt.Key.Key_D)
        self.assertEqual(text.toPlainText(), "bc\ndef\n")

    def test_lock_step(self) -> None:
        """One bar between the sides; at a chunk's start both show
        the same text at their tops (#e64)."""
        chunks: list[str] = [
            f"## Part {number}\n\n" + "Words. " * 60 for number in range(12)
        ]
        self.edit.resize(600, 300)
        self.edit.show()
        self.edit.text.setPlainText("\n\n".join(chunks) + "\n")
        deadline: float = time.monotonic() + 3
        while "Part 11" not in self.edit.shown.toPlainText():
            if time.monotonic() > deadline:
                break
            qt_app.process_events()
            time.sleep(0.02)
        self.edit.make_knots()
        self.assertFalse(self.edit.text.verticalScrollBar().isVisible())
        self.assertGreater(self.edit.one_bar.maximum(), 0)

        # Each knot's place: both sides' tops show the same part.
        knot = self.edit.made[len(self.edit.made) // 2]
        self.edit.one_bar.setValue(round(knot.u))
        left: str = (
            self.edit.text.cursorForPosition(QPoint(4, 8)).block().text()
        )
        right: str = (
            self.edit.shown.cursorForPosition(QPoint(4, 8)).block().text()
        )
        self.assertTrue(left.strip(), "a chunk's first line at the top")
        self.assertEqual(lock_step.key_of(left), lock_step.key_of(right))

    def test_note_from_edit(self) -> None:
        """[Attach Private Note] is on the [Edit] tab's row, never
        greyed, its guide under the row (#e68a, #e74)."""
        button = self.edit.notes.note_button
        self.assertTrue(button.isEnabled())
        self.assertIs(button.parentWidget(), self.edit)
        self.assertIs(self.edit.notes.guide_row.parentWidget(), self.edit)
        button.click()
        self.assertTrue(self.edit.notes.guide_row.waiting)

    def test_fixed_pitch(self) -> None:
        """[Fixed Pitch] is on at first, and switches the font."""
        self.assertTrue(self.edit.fixed.isChecked())
        self.assertTrue(QFontInfo(self.edit.text.font()).fixedPitch())
        self.edit.fixed.setChecked(False)
        self.assertEqual(
            self.edit.text.font().family(), self.edit.font().family()
        )


class ChooseEditorTest(unittest.TestCase):
    """The editor asked for once, in the tab (#e60b)."""

    def test_built_in_first(self) -> None:
        """The built-in tab is offered first, recommended, inside the
        focused tab's panel."""
        top: window.Window = qt_app.example_window(self)
        with (
            mock.patch.object(top.model, "settings", None),
            mock.patch.object(
                prompt, "ask_radio", return_value=BUILT_IN_NAME
            ) as asked,
        ):
            self.assertEqual(top.choose_editor(), BUILT_IN)
        host: object = asked.call_args.args[0]
        offered: list[tuple[str, str]] = asked.call_args.args[3]
        self.assertIs(host, top.here())
        self.assertEqual(offered[0][0], BUILT_IN_NAME)
        self.assertIn("Recommended", offered[0][1])


if __name__ == "__main__":
    unittest.main()
