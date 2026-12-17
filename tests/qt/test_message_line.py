"""Tests of `layeredtree/gui/message_line.py`, alone and in the diagram
editor (`T.ge~4` #q61, #o98b)."""

import unittest
from pathlib import Path

from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QAction, QColor, QHelpEvent, QMouseEvent, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
    QMenu,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QToolTip,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

from layeredtree.gui import editor_exposed, hover_text
from layeredtree.gui.diagram_editor import open_diagram
from layeredtree.gui.geometry_editor import (
    BUTTON_HELP,
    DARK_MODE,
    GeometryEditor,
)
from layeredtree.gui.message_line import (
    DIMMED,
    FADE_END,
    FADE_LEAST,
    MessageLine,
    contrast_at,
    faded,
)
from layeredtree.gui.theme import colors
from layeredtree.overrides import override
from tests import qt_app

# A place in every widget here.
MIDDLE: QPoint = QPoint(5, 5)


def rest_on(widget: QWidget, at: QPoint = MIDDLE) -> None:
    """The pointer comes to rest on a widget: Qt asks for its
    tooltip."""
    qt_app.process_events()  # What was asked before is done with.
    QApplication.sendEvent(
        widget, QHelpEvent(QEvent.Type.ToolTip, at, widget.mapToGlobal(at))
    )


def leave(widget: QWidget) -> None:
    """The pointer leaves a widget."""
    QApplication.sendEvent(widget, QEvent(QEvent.Type.Leave))


class Holder(QWidget):
    """A widget with a message line, as a drawing editor has."""

    def __init__(self) -> None:
        """Make it, its line 400 pixels wide."""
        super().__init__()
        self.resize(400, 300)
        self.status: MessageLine = MessageLine()
        self.status.setParent(self)
        self.status.setGeometry(0, 270, 400, 20)


class MessageLineTest(unittest.TestCase):
    """The line alone."""

    @override
    def setUp(self) -> None:
        """A holder's line, and a button it watches."""
        self.holder: Holder = Holder()
        self.addCleanup(self.holder.deleteLater)
        self.line: MessageLine = self.holder.status
        self.button: QToolButton = QToolButton(self.holder)
        self.line.watch(self.button, "[Go]: go somewhere.")
        hover_text.watch()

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

    def test_stays_dimmed(self) -> None:
        """Without a problem, the text stays once the pointer left,
        dimmed; resting again, it is not; the same message said again
        (a redraw) leaves it (`T.d~3` #w04)."""
        self.line.say("Chosen: box 1")
        rest_on(self.button)
        self.assertEqual(self.line.styleSheet(), "")
        leave(self.button)
        self.assertEqual(self.line.full, "[Go]: go somewhere.")
        background: QColor = self.line.palette().color(
            QPalette.ColorRole.Window
        )
        ink: QColor = QApplication.palette().color(
            QPalette.ColorRole.WindowText
        )
        self.assertEqual(
            self.line.styleSheet(),
            f"color: {faded(ink, background, DIMMED).name()}",
        )
        self.line.say("Chosen: box 1")
        self.assertEqual(self.line.full, "[Go]: go somewhere.")
        rest_on(self.button)
        self.assertEqual(self.line.styleSheet(), "")
        leave(self.button)
        self.line.say("Chosen: box 2")
        self.assertEqual(self.line.full, "Chosen: box 2")
        self.assertEqual(self.line.styleSheet(), "")

    def test_passing_changes_nothing(self) -> None:
        """A pointer passing over a button says nothing: only resting
        does (#w02a)."""
        QApplication.sendEvent(self.button, QEvent(QEvent.Type.Enter))
        self.assertEqual(self.line.full, "")

    def test_no_text(self) -> None:
        """Resting on what has no hover text leaves the last one,
        dimmed."""
        rest_on(self.button)
        rest_on(self.holder)
        self.assertEqual(self.line.hint, "[Go]: go somewhere.")
        self.assertFalse(self.line.resting)

    def test_greyed(self) -> None:
        """A greyed button says why first, then what it does."""
        self.button.setToolTip("Choose a box first.")
        rest_on(self.button)
        self.assertEqual(self.line.hint, "[Go]: go somewhere.")
        self.button.setEnabled(False)
        rest_on(self.button)
        self.assertEqual(
            self.line.hint, "Choose a box first.  [Go]: go somewhere."
        )

    def test_holders(self) -> None:
        """A widget without hover text shows its holder's, as Qt
        does; Qt's next question, to the holder, changes nothing."""
        outer: QWidget = QWidget(self.holder)
        outer.setToolTip("Outer")
        inner: QWidget = QWidget(outer)
        rest_on(inner)
        self.assertEqual(self.line.hint, "Outer")
        rest_on(self.button)
        self.holder.setToolTip("Holder")
        middle: QPoint = QPoint(1, 1)
        event: QHelpEvent = QHelpEvent(
            QEvent.Type.ToolTip, middle, self.holder.mapToGlobal(middle)
        )
        QApplication.sendEvent(self.holder, event)
        self.assertEqual(self.line.hint, "[Go]: go somewhere.")
        self.assertFalse(event.isAccepted())

    def test_rows(self) -> None:
        """A tree's rows each have their own; moving to another row
        dims the first's."""
        tree: QTreeWidget = QTreeWidget(self.holder)
        tree.resize(200, 200)
        name: str
        for name in ("a", "b"):
            QTreeWidgetItem(tree, [name]).setToolTip(0, f"Row {name}\n\nMore")
        self.holder.show()
        self.addCleanup(self.holder.close)
        qt_app.process_events()
        first: QPoint
        second: QPoint
        first, second = (
            tree.visualItemRect(item).center()
            for item in (tree.topLevelItem(0), tree.topLevelItem(1))
            if item is not None
        )
        rest_on(tree.viewport(), first)
        self.assertEqual(self.line.full, "Row a More")
        self.assertEqual(self.line.toolTip(), "Row a\n\nMore")
        self.move(tree.viewport(), first + QPoint(1, 0))
        self.assertTrue(self.line.resting)
        self.move(tree.viewport(), second)
        self.assertFalse(self.line.resting)
        self.assertEqual(self.line.full, "Row a More")
        rest_on(tree.viewport(), second)
        self.assertEqual(self.line.full, "Row b More")

    def move(self, widget: QWidget, at: QPoint) -> None:
        """Move the pointer to a point of a widget."""
        QApplication.sendEvent(
            widget,
            QMouseEvent(
                QEvent.Type.MouseMove,
                QPointF(at),
                QPointF(widget.mapToGlobal(at)),
                Qt.MouseButton.NoButton,
                Qt.MouseButton.NoButton,
                Qt.KeyboardModifier.NoModifier,
            ),
        )

    def test_refused_drop(self) -> None:
        """Why a drop would be refused is red, and goes after it."""
        self.line.show_hint("Can not drop here: x", refused=True)
        self.assertTrue(self.red())
        self.line.leave_hint()
        self.assertEqual(self.line.full, "")

    def test_own_popup(self) -> None:
        """The line's own pop-up shows a message too long for it, and
        only that; nothing else has one."""
        self.addCleanup(QToolTip.hideText)
        self.holder.show()
        self.addCleanup(self.holder.close)
        self.line.say("Short.")
        rest_on(self.line)
        self.assertEqual(QToolTip.text(), "")
        self.button.setToolTip("Go")
        rest_on(self.button)
        self.assertEqual(QToolTip.text(), "")
        long: str = "Start " + "x" * 400 + " end."
        self.line.say(long)
        rest_on(self.line)
        self.assertEqual(QToolTip.text(), long)

    def test_line_gone(self) -> None:
        """A line deleted while it shows a hover text (its tab closed)
        is left alone."""
        rest_on(self.button)
        self.line.deleteLater()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        leave(self.button)
        self.assertIsNone(hover_text.WATCHERS[0].line)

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


class FadeTest(unittest.TestCase):
    """A stale problem fades, then goes at the next action that works
    (`T.ge~4` #q78)."""

    @override
    def setUp(self) -> None:
        """A line on a clock of the test's own."""
        self.line: MessageLine = MessageLine()
        self.addCleanup(self.line.deleteLater)
        self.now: float = 1000.0
        self.line.clock = self.clock

    def clock(self) -> float:
        """Return the test's time."""
        return self.now

    def colour_at(self, age: float) -> str:
        """Return the line's colour after a wait, redrawn."""
        self.now = 1000.0 + age
        self.line.redraw()
        return self.line.styleSheet()

    def expected(self, contrast: float) -> str:
        """Return the style of the problem colour at a contrast."""
        background: QColor = self.line.palette().color(
            QPalette.ColorRole.Window
        )
        colour: QColor = faded(QColor(colors().problem), background, contrast)
        return f"color: {colour.name()}"

    def test_contrast(self) -> None:
        """Whole until 60 s, a quarter from 120 s, straight between."""
        cases: list[tuple[float, float]] = [
            (0.0, 1.0),
            (60.0, 1.0),
            (90.0, 0.625),
            (120.0, FADE_LEAST),
            (500.0, FADE_LEAST),
        ]
        age: float
        share: float
        for age, share in cases:
            with self.subTest(age=age):
                self.assertAlmostEqual(contrast_at(age), share)

    def test_faded(self) -> None:
        """A blend keeps its share of each channel's difference."""
        self.assertEqual(
            faded(QColor(200, 0, 100), QColor(0, 200, 100), 0.25).name(),
            QColor(50, 150, 100).name(),
        )

    def test_fades(self) -> None:
        """Said at 0 s, the problem fades with its age; the timer runs
        until it has faded."""
        self.line.say("No.", problem=True)
        self.assertTrue(self.line.fader.isActive())
        self.assertEqual(self.colour_at(30.0), self.expected(1.0))
        self.assertEqual(self.colour_at(90.0), self.expected(0.625))
        self.assertTrue(self.line.fader.isActive())
        self.assertEqual(self.colour_at(FADE_END), self.expected(FADE_LEAST))
        self.assertFalse(self.line.fader.isActive())

    def test_said_again_keeps_age(self) -> None:
        """The same problem said again stays as old; a new one is
        new."""
        self.line.say("No.", problem=True)
        self.now += 90.0
        self.line.say("No.", problem=True)
        self.assertEqual(self.line.styleSheet(), self.expected(0.625))
        self.line.say("Not that.", problem=True)
        self.assertEqual(self.line.styleSheet(), self.expected(1.0))

    def test_plain_message_stops(self) -> None:
        """A plain message stops the fading."""
        self.line.say("No.", problem=True)
        self.line.say("Chosen: box 1")
        self.assertFalse(self.line.fader.isActive())
        self.assertEqual(self.line.styleSheet(), "")

    def test_clear_problem(self) -> None:
        """An action that works clears a problem, never a plain
        message."""
        self.line.say("Chosen: box 1")
        self.line.clear_problem()
        self.assertEqual(self.line.text(), "Chosen: box 1")
        self.line.say("No.", problem=True)
        self.line.clear_problem()
        self.assertEqual(self.line.text(), "")
        self.assertFalse(self.line.problem)


class Page(QScrollArea):
    """A scroll area whose hover text depends on the place."""

    def hover_text(self, at: QPoint) -> str:
        """Return the place, as its hover text."""
        return f"At {at.x()}"


class TextAtTest(unittest.TestCase):
    """The hover text of each kind of widget holding many things."""

    def test_menu(self) -> None:
        """A menu's choice, when the menu shows tooltips."""
        menu: QMenu = QMenu()
        self.addCleanup(menu.deleteLater)
        action: QAction = menu.addAction("Copy")
        action.setToolTip("Why not")
        at: QPoint = menu.actionGeometry(action).center()
        self.assertEqual(hover_text.text_at(menu, at), "")
        menu.setToolTipsVisible(True)
        self.assertEqual(hover_text.text_at(menu, at), "Why not")
        self.assertEqual(hover_text.text_at(menu, QPoint(-9, -9)), "")

    def test_drawing(self) -> None:
        """A drawing's topmost thing that has one."""
        scene: QGraphicsScene = QGraphicsScene(0, 0, 100, 100)
        low: QGraphicsRectItem = scene.addRect(0, 0, 100, 100)
        low.setToolTip("Low")
        scene.addRect(0, 0, 100, 100)
        view: QGraphicsView = QGraphicsView(scene)
        self.addCleanup(view.deleteLater)
        at: QPoint = view.mapFromScene(50, 50)
        self.assertEqual(hover_text.text_at(view.viewport(), at), "Low")

    def test_header(self) -> None:
        """A table's column header."""
        table: QTableWidget = QTableWidget(1, 1)
        self.addCleanup(table.deleteLater)
        head: QTableWidgetItem = QTableWidgetItem("A")
        head.setToolTip("Column A")
        table.setHorizontalHeaderItem(0, head)
        port: QWidget = table.horizontalHeader().viewport()
        self.assertEqual(hover_text.text_at(port, MIDDLE), "Column A")
        self.assertEqual(hover_text.text_at(port, QPoint(5000, 5)), "")

    def test_page(self) -> None:
        """A page says it by place; a widget on it, by its own place
        on the page."""
        page: Page = Page()
        self.addCleanup(page.deleteLater)
        self.assertEqual(hover_text.text_at(page.viewport(), MIDDLE), "At 5")
        button: QToolButton = QToolButton(page.viewport())
        button.move(40, 0)
        self.assertEqual(hover_text.text_at(button, MIDDLE), "At 45")


class EditorLineTest(unittest.TestCase):
    """The diagram editor's line."""

    @override
    def setUp(self) -> None:
        """An editor on a new file in a scratch directory."""
        scratch: Path = qt_app.scratch_top(self)
        self.editor: GeometryEditor = open_diagram(scratch / "a.diagram.toml")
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
        """A refused tab click (a barred tab) is red; a chosen box is
        not."""
        self.editor.mode_tabs.set_barred(DARK_MODE, "Barred: test")
        self.editor.mode_tabs.click_name(DARK_MODE)
        self.assertEqual(self.editor.status.text(), "Barred: test")
        self.assertTrue(self.editor.status.problem)
        handle: str = editor_exposed.HANDLES.handle(self.editor)
        editor_exposed.button(handle, "New Box")
        self.assertFalse(self.editor.status.problem)

    def test_tab_click_clears(self) -> None:
        """A tab click that works clears a refused one's message."""
        self.editor.mode_tabs.set_barred(DARK_MODE, "Barred: test")
        self.editor.mode_tabs.click_name(DARK_MODE)
        self.assertTrue(self.editor.status.problem)
        self.editor.mode_tabs.click_name("Draw")
        self.assertFalse(self.editor.status.problem)
        self.assertEqual(self.editor.status.text(), "")

    def test_view_refusal_red(self) -> None:
        """The view's own refusal is red."""
        self.editor.view.message = "Nothing to delete."
        self.editor.show_message()
        self.assertTrue(self.editor.status.problem)
        self.assertEqual(self.editor.status.text(), "Nothing to delete.")


if __name__ == "__main__":
    unittest.main()
