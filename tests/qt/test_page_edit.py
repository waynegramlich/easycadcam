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

from layeredtree import lock_step
from layeredtree.doc_editor import BUILT_IN, BUILT_IN_NAME, Choice
from layeredtree.gui import prompt, window
from layeredtree.gui.doc_viewer import SETTLE_MS
from layeredtree.gui.page_edit import PageEdit
from layeredtree.overrides import override
from layeredtree.workspace import (
    Preferences,
    preferences_file,
    read_preferences,
    write_preferences,
)
from tests import qt_app


class PageEditTest(unittest.TestCase):
    """A page edited beside the page as shown."""

    @override
    def setUp(self) -> None:
        """A page of our own, in its tab."""
        # `enterContext()` closes it; pylint does not know that.
        folder: str = self.enterContext(
            tempfile.TemporaryDirectory()  # pylint: disable=consider-using-with
        )
        self.addCleanup(qt_app.process_events)  # Deleted before.
        self.page: Path = Path(folder) / "README.md"
        self.page.write_text("# Before\n", encoding="utf-8", newline="\n")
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

    def test_knots_line_up(self) -> None:
        """A scroll of the Markdown before the knots are made (a new
        note's cursor, far down) is followed once they are: the knots
        bring the page shown to the Markdown's place (#f30)."""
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
        self.edit.made = []  # As before the first knots.
        self.edit.shown.verticalScrollBar().setValue(0)
        scroll = self.edit.text.verticalScrollBar()
        scroll.setValue(scroll.maximum())
        self.assertEqual(self.edit.shown.verticalScrollBar().value(), 0)
        self.edit.make_knots()
        u: float = lock_step.from_left(self.edit.made, float(scroll.value()))
        right: float = lock_step.to_sides(self.edit.made, u)[1]
        self.assertGreater(right, 0)
        self.assertEqual(
            self.edit.shown.verticalScrollBar().value(), round(right)
        )

    def test_no_notes_in_edit(self) -> None:
        """Page editing never shows private notes: no [Private Notes]
        on the [Edit] tab, none in its page as shown (`T.d~8` #f21)."""
        self.assertFalse(self.edit.notes.note_button.isVisibleTo(self.edit))
        self.assertFalse(self.edit.shown.notes_shown)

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

    def test_built_in_last(self) -> None:
        """The editors found are offered first, the first recommended;
        the built-in tab last, inside the focused tab's panel, and
        never kept (`T.ge~4` #m89)."""
        top: window.Window = qt_app.example_window(self)[1]
        found: list[Choice] = [Choice("Vim", "vim {file}")]
        with (
            mock.patch.object(top.model, "workspace", None),
            mock.patch.object(window, "choices", return_value=found),
            mock.patch.object(
                prompt, "ask_radio", return_value=BUILT_IN_NAME
            ) as asked,
        ):
            self.assertEqual(top.choose_editor(), BUILT_IN)
        host: object = asked.call_args.args[0]
        offered: list[tuple[str, str]] = asked.call_args.args[3]
        self.assertIs(host, top.here())
        self.assertEqual(offered[0][0], "Vim")
        self.assertIn("Recommended", offered[0][1])
        self.assertEqual(offered[-1][0], BUILT_IN_NAME)
        self.assertNotIn("Recommended", offered[-1][1])

    def test_built_in_not_kept(self) -> None:
        """The built-in tab chosen is not kept, and one kept by an older
        release is asked again; an editor chosen is kept (#m89)."""
        top: window.Window = qt_app.example_window(self)[1]
        # pylint: disable-next=consider-using-with
        scratch: Path = Path(self.enterContext(tempfile.TemporaryDirectory()))
        kept: Path = scratch / "workspaces" / "default.toml"
        preferences: Path = preferences_file(kept)
        write_preferences(Preferences(editor=BUILT_IN), preferences)
        with mock.patch.object(top.model, "workspace", kept):
            self.assertEqual(top.editor_command(), "")
            with mock.patch.object(
                prompt, "ask_radio", return_value=BUILT_IN_NAME
            ):
                top.choose_editor()
            self.assertEqual(read_preferences(preferences).editor, BUILT_IN)
            write_preferences(Preferences(), preferences)
            with mock.patch.object(
                prompt, "ask_radio", return_value=BUILT_IN_NAME
            ):
                top.choose_editor()
            self.assertEqual(read_preferences(preferences).editor, "")
            found: list[Choice] = [Choice("Vim", "vim {file}")]
            with (
                mock.patch.object(window, "choices", return_value=found),
                mock.patch.object(prompt, "ask_radio", return_value="Vim"),
            ):
                self.assertEqual(top.choose_editor(), "vim {file}")
            self.assertEqual(top.editor_command(), "vim {file}")


if __name__ == "__main__":
    unittest.main()
