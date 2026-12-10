"""Tests of the table editor's window, drawn offscreen."""

import shutil
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from PySide6.QtCore import QModelIndex, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLineEdit

from easycadcam.table_editor import qt
from easycadcam.table_editor.__main__ import main
from easycadcam.table_editor.qt import override
from easycadcam.table_editor.table import Table
from easycadcam.table_editor.tests.test_table import TEXT, positive
from easycadcam.table_editor.view import TableWindow, open_table

APPLICATION: QApplication = qt.application(headless=True)


def checkers(table: Table) -> None:
    """The test table's checkers: D above zero."""
    table.check_column("D", positive)


class ViewTest(unittest.TestCase):
    """The window, its cells and their editing."""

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
        editor: QLineEdit | None = self.window.view.findChild(QLineEdit)
        assert editor is not None
        editor.selectAll()
        return editor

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

    def test_label_breaking_formula_refused(self) -> None:
        """Renaming a label a formula uses is refused."""
        model = self.window.table_model
        self.assertFalse(model.setData(self.index(-1, 0), "Dia", 2))
        self.assertTrue(model.setData(self.index(-1, 3), "Notes", 2))
        self.assertIn("size,D,R,LOC,Notes", self.path.read_text("utf-8"))

    def test_main_usage(self) -> None:
        """The command line wants one existing file."""
        with unittest.mock.patch("sys.stderr"):
            self.assertEqual(main([]), 2)
            self.assertEqual(main([str(self.path) + ".none"]), 2)


if __name__ == "__main__":
    unittest.main()
