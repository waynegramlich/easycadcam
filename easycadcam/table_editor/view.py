"""The table editor's window (`T.te~1`).

The `.csv`'s labels are shown as the first row and column of the
grid, so that they are edited like any cell.  A cell being edited is
red whenever its text is not right, saying why; when the focus
leaves it, a bad text reverts to the last valid one, and only valid
ones are written (#n21).  Every change is written at once, and Undo
(Ctrl+Z) and Redo (Ctrl+Shift+Z) take it back (no [Save]).

`open_table()` brings up one table in a window of its own (#n19).
"""

from collections.abc import Callable
from pathlib import Path

# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (
    QAbstractItemModel,
    QAbstractTableModel,
    QEvent,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    Qt,
)
from PySide6.QtGui import QBrush, QColor, QFont, QKeySequence
from PySide6.QtWidgets import (
    QLineEdit,
    QMainWindow,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableView,
    QWidget,
)

from . import qt
from .qt import colors, override
from .table import LABELS, History, Place, Table

# pylint: enable=wrong-import-position,wrong-import-order

# A model index, as Qt's methods are given it.
Index = QModelIndex | QPersistentModelIndex

# The table's root, the parent of every place.
ROOT: QModelIndex = QModelIndex()

# The keys that end an edit, keeping its text.
ENTER_KEYS: tuple[Qt.Key, ...] = (Qt.Key.Key_Return, Qt.Key.Key_Enter)


# Function `shown()`:
def shown(value: float) -> str:
    """Return a formula's value as a cell shows it.

    Arguments:
    * `value` (`float`): The value.

    Returns:
    * (`str`): Up to 6 significant digits.
    """
    return f"{value:.6g}"


# Class `TableModel`:
class TableModel(QAbstractTableModel):
    """The table, as Qt's model: row 0 and column 0 are the labels.

    Attributes:
    * `table` (`Table`): The table.
    * `path` (`Path`): Its `.csv` file, written at every change.
    * `history` (`History`): Its Undo and Redo.
    * `values` (`dict[Place, float]`): Each cell's value.
    * `problems` (`dict[Place, str]`): Each place's problem.
    """

    def __init__(self, table: Table, path: Path) -> None:
        """Make the model.

        Arguments:
        * `table` (`Table`): The table.
        * `path` (`Path`): Its `.csv` file.
        """
        super().__init__()
        self.table: Table = table
        self.path: Path = path
        self.history: History = History(table)
        self.values: dict[Place, float] = {}
        self.problems: dict[Place, str] = {}
        self.work_out()

    # Method `TableModel.work_out()`:
    def work_out(self) -> None:
        """Work out every value and problem again."""
        self.values, self.problems = self.table.values()

    # Method `TableModel.place()`:
    @staticmethod
    def place(index: Index) -> Place:
        """Return the table place of a model index.

        Arguments:
        * `index` (`Index`): The index.

        Returns:
        * (`Place`): Its place; -1 is the labels.
        """
        return (index.row() - 1, index.column() - 1)

    @override
    def rowCount(self, parent: Index = ROOT) -> int:
        """The labels' row and the table's rows (Qt's override).

        Arguments:
        * `parent` (`Index`): None, for a table.

        Returns:
        * (`int`): The count.
        """
        return 0 if parent.isValid() else len(self.table.rows) + 1

    @override
    def columnCount(self, parent: Index = ROOT) -> int:
        """The labels' column and the table's columns (Qt's override).

        Arguments:
        * `parent` (`Index`): None, for a table.

        Returns:
        * (`int`): The count.
        """
        return 0 if parent.isValid() else len(self.table.columns) + 1

    @override
    def data(self, index: Index, role: int = 0) -> object:
        """A place's text, value, look and problem (Qt's override).

        Arguments:
        * `index` (`Index`): The place.
        * `role` (`int`): What is asked for.

        Returns:
        * (`object`): The answer, `None` for none.
        """
        place: Place = self.place(index)
        text: str = self.table.text(place)
        label: bool = LABELS in place
        match role:
            case Qt.ItemDataRole.DisplayRole:
                if place in self.values and text.strip().startswith("="):
                    return shown(self.values[place])
                return text
            case Qt.ItemDataRole.EditRole:
                return text
            case Qt.ItemDataRole.ToolTipRole:
                tips: list[str] = [self.problems.get(place, "")]
                if not label and text.strip().startswith("="):
                    tips.append(text)
                return "\n".join(tip for tip in tips if tip) or None
            case _:
                return self.look(place, role)

    # Method `TableModel.look()`:
    def look(self, place: Place, role: int) -> object:
        """A place's look: a problem's background, the labels' bold.

        Arguments:
        * `place` (`Place`): The place.
        * `role` (`int`): What is asked for.

        Returns:
        * (`object`): The answer, `None` for none.
        """
        label: bool = LABELS in place
        brush: QBrush | None = None
        font: QFont | None = None
        if role == Qt.ItemDataRole.BackgroundRole:
            if place in self.problems:
                brush = QBrush(QColor(colors().bad))
            elif label:
                brush = QBrush(QColor(colors().tool))
        elif role == Qt.ItemDataRole.FontRole and label:
            font = QFont()
            font.setBold(True)
        return brush or font

    @override
    def flags(self, index: Index) -> Qt.ItemFlag:
        """Every place is editable (Qt's override).

        Arguments:
        * `index` (`Index`): The place.

        Returns:
        * (`Qt.ItemFlag`): Its flags.
        """
        return super().flags(index) | Qt.ItemFlag.ItemIsEditable

    @override
    def setData(self, index: Index, value: object, role: int = 2) -> bool:
        """Change a place's text, if it is right, and write the file
        (Qt's override).

        Arguments:
        * `index` (`Index`): The place.
        * `value` (`object`): Its new text.
        * `role` (`int`): Only `EditRole` changes it.

        Returns:
        * (`bool`): Whether it was changed.
        """
        place: Place = self.place(index)
        text: str = str(value)
        if role != Qt.ItemDataRole.EditRole or text == self.table.text(place):
            return False
        if self.table.problem(place, text):
            return False
        self.history.record()
        self.table.set_text(place, text)
        self.changed()
        return True

    # Method `TableModel.changed()`:
    def changed(self) -> None:
        """Write the file, and show the table again."""
        self.table.save(self.path)
        self.beginResetModel()
        self.work_out()
        self.endResetModel()

    # Method `TableModel.undo()`:
    def undo(self) -> bool:
        """Take back the last change.

        Returns:
        * (`bool`): Whether there was one.
        """
        if not self.history.undo():
            return False
        self.changed()
        return True

    # Method `TableModel.redo()`:
    def redo(self) -> bool:
        """Make the last change taken back again.

        Returns:
        * (`bool`): Whether there was one.
        """
        if not self.history.redo():
            return False
        self.changed()
        return True


# Class `CellDelegate`:
class CellDelegate(QStyledItemDelegate):
    """Edits a place in a line, red while its text is not right.

    Attributes:
    * `model` (`TableModel`): The table's model.
    * `on_problem` (`Callable[[str], None]`): Told the problem of the
      text being typed, `""` when it is right.
    """

    def __init__(
        self, model: TableModel, on_problem: Callable[[str], None]
    ) -> None:
        """Make the delegate.

        Arguments:
        * `model` (`TableModel`): The table's model.
        * `on_problem` (`Callable[[str], None]`): Told each problem.
        """
        super().__init__()
        self.model: TableModel = model
        self.on_problem: Callable[[str], None] = on_problem

    @override
    def createEditor(
        self, parent: QWidget, _option: QStyleOptionViewItem, index: Index
    ) -> QWidget:
        """Make the line, checked as it is typed (Qt's override).

        Arguments:
        * `parent` (`QWidget`): The view's viewport.
        * `_option` (`QStyleOptionViewItem`): Unused.
        * `index` (`Index`): The place.

        Returns:
        * (`QWidget`): The line.
        """
        editor: QLineEdit = QLineEdit(parent)
        place: Place = TableModel.place(index)
        editor.textChanged.connect(
            lambda text: self.check(editor, place, text)
        )
        return editor

    # Method `CellDelegate.check()`:
    def check(self, editor: QLineEdit, place: Place, text: str) -> str:
        """Colour the line red, saying why, when its text is not right.

        Arguments:
        * `editor` (`QLineEdit`): The line.
        * `place` (`Place`): Its place.
        * `text` (`str`): Its text.

        Returns:
        * (`str`): The problem, `""` for none.
        """
        problem: str = (
            ""
            if text == self.model.table.text(place)
            else self.model.table.problem(place, text)
        )
        editor.setProperty("problem", problem)
        editor.setStyleSheet(
            f"background: {colors().bad}; color: {colors().problem};"
            if problem
            else ""
        )
        editor.setToolTip(problem)
        self.on_problem(problem)
        return problem

    @override
    def setModelData(
        self, editor: QWidget, model: QAbstractItemModel, index: Index
    ) -> None:
        """Keep the text when it is right; else it reverts (Qt's
        override).

        Arguments:
        * `editor` (`QWidget`): The line.
        * `model` (`QAbstractItemModel`): The table's model.
        * `index` (`Index`): The place.
        """
        self.on_problem("")
        if isinstance(editor, QLineEdit):
            model.setData(index, editor.text(), Qt.ItemDataRole.EditRole)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Enter does not end an edit whose text is not right; the
        focus leaving does, reverting it (Qt's override).

        Arguments:
        * `watched` (`QObject`): The line.
        * `event` (`QEvent`): The event.

        Returns:
        * (`bool`): Whether the event was taken.
        """
        if (
            event.type() == QEvent.Type.KeyPress
            and isinstance(watched, QLineEdit)
            and watched.property("problem")
            and getattr(event, "key", lambda: None)() in ENTER_KEYS
        ):
            return True
        return super().eventFilter(watched, event)


# Class `TableView`:
class TableView(QTableView):
    """The grid of a table, its labels as the first row and column.

    Attributes:
    * `table_model` (`TableModel`): Its model.
    """

    def __init__(self, table_model: TableModel) -> None:
        """Make the view.

        Arguments:
        * `table_model` (`TableModel`): Its model.
        """
        super().__init__()
        self.table_model: TableModel = table_model
        self.setModel(table_model)
        self.horizontalHeader().hide()
        self.verticalHeader().hide()
        self.setEditTriggers(
            QTableView.EditTrigger.DoubleClicked
            | QTableView.EditTrigger.EditKeyPressed
            | QTableView.EditTrigger.AnyKeyPressed
        )


# Class `TableWindow`:
class TableWindow(QMainWindow):
    """One table in a window of its own (#n19).

    Attributes:
    * `table_model` (`TableModel`): The table's model.
    * `view` (`TableView`): Its grid.
    * `delegate` (`CellDelegate`): Its cells' editor.
    """

    def __init__(self, table: Table, path: Path) -> None:
        """Make the window.

        Arguments:
        * `table` (`Table`): The table.
        * `path` (`Path`): Its `.csv` file.
        """
        super().__init__()
        self.setWindowTitle(f"{path.name} (table editor)")
        self.table_model: TableModel = TableModel(table, path)
        self.view: TableView = TableView(self.table_model)
        self.delegate: CellDelegate = CellDelegate(
            self.table_model, self.show_problem
        )
        self.view.setItemDelegate(self.delegate)
        self.setCentralWidget(self.view)
        self.statusBar()

        # Undo and Redo, for the whole table.
        undo = self.addAction("Undo")
        undo.setShortcut(QKeySequence.StandardKey.Undo)
        undo.triggered.connect(self.undo)
        redo = self.addAction("Redo")
        redo.setShortcuts(
            [
                QKeySequence(QKeySequence.StandardKey.Redo),
                QKeySequence("Ctrl+Shift+Z"),
            ]
        )
        redo.triggered.connect(self.redo)
        self.resize(640, 400)

    # Method `TableWindow.show_problem()`:
    def show_problem(self, problem: str) -> None:
        """Say the problem of the text being typed, or nothing.

        Arguments:
        * `problem` (`str`): The problem, `""` for none.
        """
        self.statusBar().showMessage(problem)

    # Method `TableWindow.undo()`:
    def undo(self) -> None:
        """Take back the last change, unless a cell is being edited."""
        if self.view.state() != QTableView.State.EditingState:
            self.table_model.undo()

    # Method `TableWindow.redo()`:
    def redo(self) -> None:
        """Make the last change taken back again, unless a cell is
        being edited."""
        if self.view.state() != QTableView.State.EditingState:
            self.table_model.redo()


# Function `open_table()`:
def open_table(
    path: Path, setup: Callable[[Table], None] | None = None
) -> TableWindow:
    """Bring up one `.csv` table in a window of its own (#n19).

    Arguments:
    * `path` (`Path`): The `.csv` file.
    * `setup` (`Callable[[Table], None] | None`): Adds the table's
      checkers, if any.

    Returns:
    * (`TableWindow`): The window, shown.
    """
    qt.application()
    table: Table = Table.load(path)
    if setup is not None:
        setup(table)
    window: TableWindow = TableWindow(table, path)
    window.show()
    return window
