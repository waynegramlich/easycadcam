"""Tests of the table editor's window, drawn offscreen."""

import shutil
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from PySide6.QtCore import QModelIndex, QPoint, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit, QMessageBox

from easycadcam.table_editor import example, qt
from easycadcam.table_editor.__main__ import main
from easycadcam.table_editor.qt import override
from easycadcam.table_editor.table import LABELS, Table
from easycadcam.table_editor.tests.test_table import TEXT, positive
from easycadcam.table_editor.view import (
    Line,
    TableWindow,
    ask_update,
    open_table,
    rename_notice,
)

APPLICATION: QApplication = qt.application(headless=True)


def checkers(table: Table) -> None:
    """The test table's checkers: D above zero."""
    table.check_column("D", positive)


class WindowTest(unittest.TestCase):
    """A table in its window, for the tests below."""

    @override
    def setUp(self) -> None:
        """A table in a scratch file, in its window."""
        self.directory: str = tempfile.mkdtemp()
        self.path: Path = Path(self.directory) / "mills.csv"
        self.path.write_text(TEXT, "utf-8")
        self.window: TableWindow = open_table(self.path, checkers)

    @override
    def tearDown(self) -> None:
        """Close the window and remove the file."""
        self.window.close()
        self.window.deleteLater()
        APPLICATION.processEvents()
        shutil.rmtree(self.directory)

    def index(self, row: int, column: int) -> QModelIndex:
        """The model index of a table place (-1: the labels)."""
        return self.window.table_model.index(row + 1, column + 1)

    def edit(self, row: int, column: int) -> QLineEdit:
        """Start editing a place; return its line."""
        self.window.view.setCurrentIndex(self.index(row, column))
        self.window.view.edit(self.index(row, column))
        editor: object = self.window.view.indexWidget(self.index(row, column))
        assert isinstance(editor, QLineEdit)
        editor.selectAll()
        return editor


class ViewTest(WindowTest):
    """The window, its cells and their editing."""

    def test_shown(self) -> None:
        """Labels and values are shown; a formula's text is edited."""
        model = self.window.table_model
        self.assertEqual(model.data(self.index(-1, 0)), "D")
        self.assertEqual(model.data(self.index(0, -1)), "small")
        self.assertEqual(model.data(self.index(0, 1)), "0.125")
        self.assertEqual(
            model.data(self.index(0, 1), Qt.ItemDataRole.EditRole), "=D/2"
        )
        self.assertEqual(model.rowCount(), 3)
        self.assertEqual(model.columnCount(), 5)

    def test_good_edit_written_and_undone(self) -> None:
        """A right text is written at once; Undo takes it back."""
        editor: QLineEdit = self.edit(0, 0)
        QTest.keyClicks(editor, "0.3")
        QTest.keyClick(editor, Qt.Key.Key_Return)
        APPLICATION.processEvents()
        self.assertIn("small,0.3,=D/2", self.path.read_text("utf-8"))
        self.assertEqual(
            self.window.table_model.data(self.index(0, 1)), "0.15"
        )
        self.window.undo()
        self.assertEqual(self.path.read_text("utf-8"), TEXT)
        self.window.redo()
        self.assertIn("small,0.3,", self.path.read_text("utf-8"))

    def test_bad_edit_red_then_reverts(self) -> None:
        """A wrong text is red, saying why; Enter keeps the edit open;
        leaving the cell reverts it, and nothing is written."""
        editor: QLineEdit = self.edit(0, 0)
        QTest.keyClicks(editor, "-1")
        self.assertEqual(editor.toolTip(), "Must be above zero")
        self.assertIn(qt.colors().bad, editor.styleSheet())
        self.assertEqual(
            self.window.statusBar().currentMessage(), "Must be above zero"
        )
        QTest.keyClick(editor, Qt.Key.Key_Return)
        APPLICATION.processEvents()
        self.assertEqual(self.path.read_text("utf-8"), TEXT)
        self.assertIs(self.window.view.findChild(QLineEdit), editor)

        # Right again: no longer red.
        QTest.keyClick(editor, Qt.Key.Key_Backspace)
        QTest.keyClick(editor, Qt.Key.Key_Backspace)
        QTest.keyClicks(editor, "x")
        self.assertIn("Not a number", editor.toolTip())
        editor.setText("0.25")
        self.assertEqual(editor.styleSheet(), "")
        editor.setText("-2")

        # The focus leaves: it reverts.
        self.window.view.setCurrentIndex(self.index(1, 0))
        APPLICATION.processEvents()
        self.assertEqual(self.window.table_model.table.text((0, 0)), "0.25")
        self.assertEqual(self.path.read_text("utf-8"), TEXT)
        self.assertEqual(self.window.statusBar().currentMessage(), "")

    def click(self, line: Line, index: int) -> None:
        """Click a line's circle."""
        QTest.mouseClick(
            self.window.view.viewport(),
            Qt.MouseButton.LeftButton,
            pos=self.window.view.circle_point(line, index),
        )

    def drag(self, line: Line, index: int, to: QPoint) -> None:
        """Drag a line's circle to a point."""
        view = self.window.view
        viewport = view.viewport()
        start: QPoint = view.circle_point(line, index)
        QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(viewport, start + QPoint(3, 3))
        QTest.mouseMove(viewport, to)
        self.assertTrue(view.marker.isVisible())
        QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=to)
        self.assertFalse(view.marker.isVisible())

    def test_circles_select(self) -> None:
        """A click on a circle selects its line, or not; a click on
        the label's text does not; labels say what circles do."""
        model = self.window.table_model
        self.click(Line.COLUMN, 0)
        self.click(Line.COLUMN, 2)
        self.click(Line.ROW, 1)
        self.assertEqual(model.picked, {Line.ROW: {1}, Line.COLUMN: {0, 2}})
        self.click(Line.COLUMN, 0)
        self.assertEqual(model.picked[Line.COLUMN], {2})
        label = self.window.view.visualRect(self.index(-1, 1))
        QTest.mouseClick(
            self.window.view.viewport(),
            Qt.MouseButton.LeftButton,
            pos=label.center() + QPoint(label.width() // 4, 0),
        )
        self.assertEqual(model.picked[Line.COLUMN], {2})
        self.assertIn(
            "select this column",
            str(model.data(self.index(-1, 1), Qt.ItemDataRole.ToolTipRole)),
        )
        self.assertEqual(self.path.read_text("utf-8"), TEXT)

    def test_drag_selected_columns_keep_order(self) -> None:
        """Dragging a selected column takes every selected one; they
        land together in their order, written at once; one Undo."""
        view = self.window.view
        model = self.window.table_model
        before = dict(model.values)
        self.click(Line.COLUMN, 2)
        self.click(Line.COLUMN, 0)
        end: QPoint = QPoint(
            view.columnViewportPosition(4) + view.columnWidth(4) - 3,
            view.rowViewportPosition(1) + 3,
        )
        self.drag(Line.COLUMN, 2, end)
        self.assertEqual(model.table.columns, ["R", "Note", "D", "LOC"])
        self.assertEqual(model.picked[Line.COLUMN], {2, 3})
        self.assertIn("size,R,Note,D,LOC\n", self.path.read_text("utf-8"))
        self.assertEqual(model.values[(0, 0)], before[(0, 1)])
        self.window.undo()
        self.assertEqual(self.path.read_text("utf-8"), TEXT)

    def test_drag_unselected_row(self) -> None:
        """Dragging an unselected row takes it alone."""
        view = self.window.view
        model = self.window.table_model
        self.click(Line.COLUMN, 0)
        self.click(Line.ROW, 0)
        top: QPoint = QPoint(
            view.columnViewportPosition(2) + 5, view.rowViewportPosition(1) + 2
        )
        self.drag(Line.ROW, 1, top)
        self.assertEqual(model.table.rows, ["big", "small"])
        self.assertEqual(model.table.columns, ["D", "R", "LOC", "Note"])
        self.assertEqual(model.values[(0, 2)], 1.5)
        self.assertEqual(model.picked, {Line.ROW: set(), Line.COLUMN: {0}})

    def test_example_table(self) -> None:
        """The shipped example has no problems under its checkers."""
        table: Table = Table.load(example.SHIPPED)
        example.checkers(table)
        values, problems = table.values()
        self.assertEqual(problems, {})
        self.assertEqual(values[(3, 3)], 3.5)
        self.assertIn("whole number", table.problem((0, 4), "2.5"))

    def test_main_usage(self) -> None:
        """The command line wants one existing file."""
        with unittest.mock.patch("sys.stderr"):
            self.assertEqual(main([]), 2)
            self.assertEqual(main([str(self.path) + ".none"]), 2)


class RenameTest(WindowTest):
    """Renaming a label renames it in the formulas (#n26)."""

    def test_label_renamed_in_formulas(self) -> None:
        """Renaming a label renames it in the formulas too, in one
        Undo; a label used twice is refused."""
        model = self.window.table_model
        self.assertFalse(model.setData(self.index(-1, 0), "LOC", 2))
        self.assertTrue(model.setData(self.index(-1, 0), "Dia", 2))
        self.assertIn(
            "size,Dia,R,LOC,Note\nsmall,0.25,=Dia/2,",
            self.path.read_text("utf-8"),
        )
        self.window.undo()
        self.assertEqual(self.path.read_text("utf-8"), TEXT)

    def answer(self, update: bool) -> list[int]:
        """Answer the rename pop-up, [Update All] or [Undo]; return
        the counts it was asked with."""
        asked: list[int] = []

        def ask(count: int) -> bool:
            asked.append(count)
            return update

        self.window.delegate.ask = ask
        return asked

    def test_rename_asks(self) -> None:
        """A rename that rewrites formulas is not red, its count said;
        Enter asks: [Undo] reverts, [Update All] writes it all, in
        one Undo (#n26, #n28-#n30)."""
        asked: list[int] = self.answer(False)
        editor: QLineEdit = self.edit(-1, 0)
        QTest.keyClicks(editor, "Dia")
        self.assertEqual(editor.styleSheet(), "")
        self.assertEqual(
            self.window.statusBar().currentMessage(),
            "Rename needs 2 additional changes to remain consistent.",
        )
        QTest.keyClick(editor, Qt.Key.Key_Return)
        APPLICATION.processEvents()
        self.assertEqual(asked, [2])
        self.assertEqual(self.path.read_text("utf-8"), TEXT)
        self.assertEqual(self.window.table_model.table.columns[0], "D")

        asked = self.answer(True)
        editor = self.edit(-1, 0)
        QTest.keyClicks(editor, "Dia")
        QTest.keyClick(editor, Qt.Key.Key_Return)
        APPLICATION.processEvents()
        self.assertEqual(asked, [2])
        self.assertIn(
            "Dia,R,LOC,Note\nsmall,0.25,=Dia/2,", self.path.read_text("utf-8")
        )
        self.window.undo()
        self.assertEqual(self.path.read_text("utf-8"), TEXT)

    def test_rename_asks_on_leaving(self) -> None:
        """Leaving the cell asks too; Escape reverts without asking; a
        name used twice is red, and reverts without asking (#n29)."""
        asked: list[int] = self.answer(True)
        editor: QLineEdit = self.edit(0, LABELS)
        QTest.keyClicks(editor, "1/4 in")
        QTest.keyClick(editor, Qt.Key.Key_Escape)
        APPLICATION.processEvents()
        self.assertEqual(asked, [])

        editor = self.edit(-1, 2)
        QTest.keyClicks(editor, "D")
        self.assertIn("used twice", editor.toolTip())
        self.window.view.setCurrentIndex(self.index(1, 1))
        APPLICATION.processEvents()
        self.assertEqual(asked, [])
        self.assertEqual(self.path.read_text("utf-8"), TEXT)

        editor = self.edit(0, LABELS)
        QTest.keyClicks(editor, "1/4 in")
        self.window.view.setCurrentIndex(self.index(1, 1))
        APPLICATION.processEvents()
        self.assertEqual(asked, [1])
        self.assertIn('"=LOC@""1/4 in""*2"', self.path.read_text("utf-8"))
        self.assertEqual(
            rename_notice(1),
            "Rename needs 1 additional change to remain consistent.",
        )

    def test_real_pop_up_on_leaving(self) -> None:
        """The real pop-up, on leaving the cell: asked once; [Undo]
        reverts, [Update All] writes."""
        self.window.delegate.ask = lambda count: ask_update(count, self.window)
        button: str
        for button, expected in (("Undo", TEXT), ("Update All", "=Dia/2")):
            with self.subTest(button=button):
                editor: QLineEdit = self.edit(-1, 0)
                QTest.keyClicks(editor, "Dia")
                seen: list[str] = self.press_later(button)
                self.window.view.setCurrentIndex(self.index(1, 1))
                APPLICATION.processEvents()
                self.assertEqual(seen, [rename_notice(2)])
                self.assertIn(expected, self.path.read_text("utf-8"))

    def test_rename_asks_once(self) -> None:
        """A commit while the pop-up is up (it takes the focus) does
        not ask again."""
        delegate = self.window.delegate
        editor: QLineEdit = self.edit(-1, 0)
        asked: list[int] = []

        def ask(count: int) -> bool:
            asked.append(count)
            delegate.setModelData(
                editor, self.window.table_model, self.index(-1, 0)
            )
            return True

        delegate.ask = ask
        QTest.keyClicks(editor, "Dia")
        QTest.keyClick(editor, Qt.Key.Key_Return)
        APPLICATION.processEvents()
        self.assertEqual(asked, [2])
        self.assertIn("=Dia/2", self.path.read_text("utf-8"))

    def press_later(self, name: str) -> list[str]:
        """Press a pop-up's button once it is up; return what it
        said."""
        seen: list[str] = []

        def press() -> None:
            box = APPLICATION.activeModalWidget()
            assert isinstance(box, QMessageBox)
            seen.append(box.text())
            for choice in box.buttons():
                if choice.text() == name:
                    choice.click()

        QTimer.singleShot(0, press)
        return seen

    def test_pop_up(self) -> None:
        """The pop-up says the count; [Update All] is True, [Undo]
        False."""
        button: str
        for button, expected in (("Update All", True), ("Undo", False)):
            with self.subTest(button=button):
                seen: list[str] = self.press_later(button)
                self.assertIs(ask_update(3, self.window), expected)
                self.assertEqual(seen, [rename_notice(3)])


if __name__ == "__main__":
    unittest.main()
