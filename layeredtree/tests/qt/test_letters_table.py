"""`layeredtree`'s letters table (`T.ge~4` #m81): letter, name, value
or formula, help; plain numbers; in the diagram editor."""

import tempfile
import unittest
from pathlib import Path

from PySide6.QtGui import QColor

from layeredtree.drawing.diagram_file import Diagram, diagram_from_text
from layeredtree.drawing.dimensions import HORIZONTAL, Dimension
from layeredtree.drawing.letters import Letter
from layeredtree.gui import diagram_exposed, theme
from layeredtree.gui.diagram_editor import open_diagram
from layeredtree.gui.geometry_editor import GeometryEditor
from layeredtree.gui.letters_table import LettersTable
from layeredtree.overrides import override
from layeredtree.tests import qt_app


class LettersTableTest(unittest.TestCase):
    """The base table on a diagram of its own."""

    @override
    def setUp(self) -> None:
        """A diagram with `W` used by one dimension and `H` a formula of
        it; a table on it counting saves."""
        self.drawing: Diagram = Diagram(
            points=[(0.0, 0.0), (4.0, 0.0)],
            letters=[
                Letter("W", "Width", "4", "The width."),
                Letter("H", "Half", "", "Half the width.", formula="W / 2"),
            ],
            dimensions=[Dimension("W", HORIZONTAL, 0, 1)],
        )
        self.saves: list[int] = []
        self.table: LettersTable = LettersTable(self.drawing, save=self.saved)
        self.addCleanup(self.table.deleteLater)
        self.table.fill_table()

    def saved(self) -> None:
        """Count a save."""
        self.saves.append(1)

    def text(self, row: int, column: int) -> str:
        """Return a cell's text."""
        item = self.table.table.item(row, column)
        return "" if item is None else item.text()

    def test_rows(self) -> None:
        """A row a letter: letter, name, value (a formula as `= `),
        help; a formula's worked out value its tip."""
        self.assertEqual(self.table.table.columnCount(), 4)
        self.assertEqual(
            [self.text(0, column) for column in range(4)],
            ["W", "Width", "4", "The width."],
        )
        self.assertEqual(self.text(1, 2), "= W / 2")
        item = self.table.table.item(1, 2)
        assert item is not None
        self.assertEqual(item.toolTip(), "= 2")
        self.assertEqual(self.table.letter_lines, [])

    def test_values(self) -> None:
        """A plain number is kept, a formula updated; a bad value is
        marked and said, and saved as typed (the file shows it)."""
        self.table.keep(0, 2, "6")
        self.assertEqual(self.drawing.letters[0].default, "6")
        self.assertEqual(self.drawing.letters[1].default, "3")
        self.assertEqual(len(self.saves), 1)
        self.table.keep(0, 2, "six")
        self.assertTrue(self.table.letter_lines[0].startswith("W"))
        item = self.table.table.item(0, 2)
        assert item is not None
        self.assertEqual(item.background().color(), QColor(theme.colors().bad))
        self.table.keep(1, 2, "= W * 2")
        self.assertEqual(self.drawing.letters[1].formula, "W * 2")

    def test_rename(self) -> None:
        """A rename carries to the dimensions and formulas, but only a
        good name: a half typed one that is taken is not carried."""
        self.table.keep(0, 0, "H")
        self.assertEqual(self.drawing.dimensions[0].letter, "W")
        self.table.keep(0, 0, "D")
        self.assertEqual(self.drawing.dimensions[0].letter, "D")
        self.assertEqual(self.drawing.letters[1].formula, "D / 2")

    def test_new_and_delete(self) -> None:
        """A new letter is the first free one with a plain value; one in
        use is not deleted, its uses said; one unused is."""
        self.table.new_letter()
        self.assertEqual(
            [letter.letter for letter in self.drawing.letters],
            ["W", "H", "A"],
        )
        self.assertEqual(self.table.table.rowCount(), 3)
        self.assertIn("1 dimension", self.table.delete_letter("W"))
        self.assertEqual(self.table.delete_letter("A"), "")
        self.assertEqual(len(self.drawing.letters), 2)


class DiagramLettersTest(unittest.TestCase):
    """The diagram editor's letters, under its drawing."""

    def test_new_letter_saved(self) -> None:
        """[New Letter] adds a row, written to the file at once; a
        value typed into the table is saved too."""
        self.addCleanup(qt_app.close_every_window)
        with tempfile.TemporaryDirectory() as scratch:
            path: Path = Path(scratch) / "d.diagram.toml"
            editor: GeometryEditor = open_diagram(path)
            editor.show()
            qt_app.process_events()
            handle: str = diagram_exposed.HANDLES.handle(editor)
            diagram_exposed.diagram_button(handle, "New Letter")
            self.assertEqual(editor.letters.table.rowCount(), 1)
            saved: Diagram = diagram_from_text(path.read_text("utf-8"))
            self.assertEqual([each.letter for each in saved.letters], ["A"])
            item = editor.letters.table.item(0, 2)
            assert item is not None
            item.setText("7")
            saved = diagram_from_text(path.read_text("utf-8"))
            self.assertEqual(saved.letters[0].default, "7")
            self.assertTrue(
                editor.letters.table.editTriggers()
                & editor.letters.table.EditTrigger.DoubleClicked
            )
            header = editor.letters.table.horizontalHeaderItem(2)
            assert header is not None
            self.assertEqual(header.text(), "Value")


if __name__ == "__main__":
    unittest.main()
