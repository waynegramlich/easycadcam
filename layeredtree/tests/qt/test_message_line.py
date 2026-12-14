"""Tests of `layeredtree/gui/message_line.py`, alone and in the diagram
editor (`T.ge~4` #q61, #o98b)."""

import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QToolButton

from layeredtree.gui import editor_exposed
from layeredtree.gui.diagram_editor import open_diagram
from layeredtree.gui.geometry_editor import BUTTON_HELP, GeometryEditor
from layeredtree.gui.message_line import MessageLine
from layeredtree.gui.theme import colors
from layeredtree.overrides import override
from layeredtree.tab_policy import ALWAYS_ONE
from layeredtree.tests import qt_app


def rest_on(widget: QToolButton) -> None:
    """The pointer comes to rest on a widget."""
    QApplication.sendEvent(widget, QEvent(QEvent.Type.Enter))


def leave(widget: QToolButton) -> None:
    """The pointer leaves a widget."""
    QApplication.sendEvent(widget, QEvent(QEvent.Type.Leave))


class MessageLineTest(unittest.TestCase):
    """The line alone."""

    @override
    def setUp(self) -> None:
        """A line, and a button it watches."""
        self.line: MessageLine = MessageLine()
        self.line.resize(400, 20)
        self.button: QToolButton = QToolButton()
        self.line.watch(self.button, "[Go]: go somewhere.")
        self.addCleanup(self.line.deleteLater)
        self.addCleanup(self.button.deleteLater)

    def red(self) -> bool:
        """Return whether the line is drawn red."""
        return colors().problem in self.line.styleSheet()

    def test_problem_red(self) -> None:
        """A problem is red; a plain message is not."""
        self.line.say("No.", problem=True)
        self.assertEqual(self.line.text(), "No.")
        self.assertTrue(self.red())
        self.line.say("Chosen: box 1")
        self.assertFalse(self.red())

    def test_hint(self) -> None:
        """Resting on a button shows what it does, never red; leaving
        brings the message back."""
        self.line.say("No.", problem=True)
        rest_on(self.button)
        self.assertEqual(self.line.full, "[Go]: go somewhere.")
        self.assertFalse(self.red())
        self.assertEqual(self.line.text(), "No.")
        leave(self.button)
        self.assertEqual(self.line.full, "No.")
        self.assertTrue(self.red())

    def test_message_ends_hint(self) -> None:
        """A new message gives the hint way."""
        rest_on(self.button)
        self.line.say("Refused.", problem=True)
        self.assertEqual(self.line.full, "Refused.")
        self.assertEqual(self.line.hint, "")

    def test_shortened(self) -> None:
        """A long line is shortened in the middle, whole in the
        tooltip; `text()` stays whole."""
        long: str = "Start " + "x" * 400 + " end."
        self.line.say(long)
        self.assertLess(len(self.line.displayed()), len(long))
        self.assertEqual(self.line.toolTip(), long)
        self.assertEqual(self.line.text(), long)

    def test_tall_when_empty(self) -> None:
        """Empty, it keeps its line's height, so nothing jumps."""
        self.assertGreaterEqual(
            self.line.minimumHeight(), self.line.fontMetrics().height()
        )


class EditorLineTest(unittest.TestCase):
    """The diagram editor's line."""

    @override
    def setUp(self) -> None:
        """An editor on a new file in a scratch directory."""
        self.addCleanup(qt_app.close_every_window)
        scratch: tempfile.TemporaryDirectory[str] = (
            # pylint: disable-next=consider-using-with
            tempfile.TemporaryDirectory()
        )
        self.addCleanup(scratch.cleanup)
        self.editor: GeometryEditor = open_diagram(
            Path(scratch.name) / "a.diagram.toml"
        )
        self.editor.show()
        qt_app.process_events()

    def test_button_hint(self) -> None:
        """Resting on [Undo] says what it does."""
        rest_on(self.editor.buttons["Undo"])
        self.assertEqual(
            self.editor.status.full, f"[Undo]: {BUTTON_HELP['Undo']}"
        )

    def test_every_button_helped(self) -> None:
        """Every button of the diagram editor has its help."""
        self.assertEqual(set(self.editor.buttons) - set(BUTTON_HELP), set())

    def test_refusal_red(self) -> None:
        """A refused tab click is red; a chosen box is not."""
        self.editor.mode_tabs.click(0)
        self.assertEqual(self.editor.status.text(), ALWAYS_ONE)
        self.assertTrue(self.editor.status.problem)
        handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(handle, "New Box")
        self.assertFalse(self.editor.status.problem)

    def test_view_refusal_red(self) -> None:
        """The view's own refusal is red."""
        self.editor.view.message = "Nothing to delete."
        self.editor.show_message()
        self.assertTrue(self.editor.status.problem)
        self.assertEqual(self.editor.status.text(), "Nothing to delete.")


if __name__ == "__main__":
    unittest.main()
