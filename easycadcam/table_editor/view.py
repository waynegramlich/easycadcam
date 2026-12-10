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
from enum import StrEnum
from pathlib import Path
from typing import assert_never

from . import qt
from .qt import CIRCLE, colors, override
from .table import LABELS, History, Place, Table

# `PySide6` is put on `sys.path` (by `qt`) before it is imported.
qt.require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    QAbstractItemModel,
    QAbstractTableModel,
    QEvent,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    Qt,
)
from PySide6.QtGui import (  # noqa: E402
    QBrush,
    QColor,
    QFont,
    QKeySequence,
    QMouseEvent,
    QPainter,
    QPen,
)
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QFrame,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableView,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# A model index, as Qt's methods are given it.
Index = QModelIndex | QPersistentModelIndex

# The table's root, the parent of every place.
ROOT: QModelIndex = QModelIndex()

# The keys that end an edit, keeping its text.
ENTER_KEYS: tuple[Qt.Key, ...] = (Qt.Key.Key_Return, Qt.Key.Key_Enter)


# What a circle says, as the window tabs' do.
SELECT: str = (
    "Click the circle to select this {line} (filled) or not (hollow); "
    "dragging a selected one takes every selected {line}, in order"
)

# The room left of a label for its circle.
CIRCLE_ROOM: int = CIRCLE + 8


# Class `Line`:
class Line(StrEnum):
    """A row or a column of the table, as its circle moves it."""

    ROW = "row"
    COLUMN = "column"


# Function `circle_of()`:
def circle_of(index: "Index") -> tuple[Line, int] | None:
    """Return the line whose circle is in a grid place, if any: every
    row's label and every column's label has one.

    Arguments:
    * `index` (`Index`): The grid place.

    Returns:
    * (`tuple[Line, int] | None`): The line and its table index.
    """
    if not index.isValid():
        return None
    if index.row() == 0 and index.column() > 0:
        return (Line.COLUMN, index.column() - 1)
    if index.column() == 0 and index.row() > 0:
        return (Line.ROW, index.row() - 1)
    return None


# Function `no_picks()`:
def no_picks() -> dict[Line, set[int]]:
    """Return a selection of no rows and no columns.

    Returns:
    * (`dict[Line, set[int]]`): An empty set for each.
    """
    return {line: set() for line in Line}


# Function `circle_rect()`:
def circle_rect(cell: QRect) -> QRectF:
    """Return where a label's circle is drawn in its cell.

    Arguments:
    * `cell` (`QRect`): The label's cell.

    Returns:
    * (`QRectF`): The circle's square.
    """
    return QRectF(
        cell.left() + 4.0, cell.center().y() - CIRCLE / 2.0, CIRCLE, CIRCLE
    )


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
    * `picked` (`dict[Line, set[int]]`): The rows and the columns
      selected by their circles.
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
        self.picked: dict[Line, set[int]] = {
            Line.ROW: set(),
            Line.COLUMN: set(),
        }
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
                found: tuple[Line, int] | None = circle_of(index)
                if found is not None:
                    tips.append(SELECT.format(line=found[0].value))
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
        self.table.rename(place, text)
        self.changed()
        return True

    # Method `TableModel.changed()`:
    def changed(self) -> None:
        """Write the file, and show the table again."""
        self.table.save(self.path)
        self.beginResetModel()
        self.work_out()
        self.endResetModel()

    # Method `TableModel.move()`:
    def move(self, line: Line, picked: list[int], to: int) -> None:
        """Move rows or columns to a gap, keeping their order (#n17);
        moved selected ones stay selected, else the selection is
        cleared.  One Undo takes it back.

        Arguments:
        * `line` (`Line`): Rows or columns.
        * `picked` (`list[int]`): The ones moved.
        * `to` (`int`): The gap, in the old order (`table.moved()`).
        """
        self.history.record()
        now: list[int]
        match line:
            case Line.ROW:
                now = self.table.move_rows(picked, to)
            case Line.COLUMN:
                now = self.table.move_columns(picked, to)
            case _:
                assert_never(line)
        # The selection follows the moved ones; others' places changed.
        moving_picked: bool = set(picked) == self.picked[line]
        self.picked[line] = set(now) if moving_picked else set()
        self.changed()

    # Method `TableModel.toggle()`:
    def toggle(self, line: Line, index: int) -> None:
        """Select a row or column by its circle, or not.

        Arguments:
        * `line` (`Line`): Rows or columns.
        * `index` (`int`): Which.
        """
        self.picked[line] ^= {index}
        place: QModelIndex = (
            self.index(index + 1, 0)
            if line is Line.ROW
            else self.index(0, index + 1)
        )
        self.dataChanged.emit(place, place)

    # Method `TableModel.undo()`:
    def undo(self) -> bool:
        """Take back the last change.

        Returns:
        * (`bool`): Whether there was one.
        """
        if not self.history.undo():
            return False
        self.picked = no_picks()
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
        self.picked = no_picks()
        self.changed()
        return True


# Function `rename_notice()`:
def rename_notice(count: int) -> str:
    """Say how many formulas a rename rewrites (#n26).

    Arguments:
    * `count` (`int`): How many.

    Returns:
    * (`str`): The notice.
    """
    changes: str = "change" if count == 1 else "changes"
    return f"Rename needs {count} additional {changes} to remain consistent."


# Function `ask_update()`:
def ask_update(count: int, parent: QWidget | None = None) -> bool:
    """Ask whether a rename rewrites the formulas naming the label
    (#n26): [Update All] or [Undo].

    Arguments:
    * `count` (`int`): How many formulas it rewrites.
    * `parent` (`QWidget | None`): The window it is over; `None` for
      the active one.

    Returns:
    * (`bool`): True for [Update All], False for [Undo].
    """
    box: QMessageBox = QMessageBox(parent or QApplication.activeWindow())
    box.setWindowTitle("Rename")
    box.setText(rename_notice(count))
    update = box.addButton("Update All", QMessageBox.ButtonRole.AcceptRole)
    box.addButton("Undo", QMessageBox.ButtonRole.RejectRole)
    box.exec()
    return box.clickedButton() is update


# Class `CellDelegate`:
class CellDelegate(QStyledItemDelegate):
    """Edits a place in a line, red while its text is not right.

    Attributes:
    * `model` (`TableModel`): The table's model.
    * `on_problem` (`Callable[[str], None]`): Told the problem of the
      text being typed, or how many formulas a rename rewrites
      (#n28), `""` when there is nothing to say.
    * `ask` (`Callable[[int], bool]`): Asks whether a rename rewrites
      that many formulas (#n26): `ask_update()`, replaced in tests.
    * `asking` (`bool`): Whether it is asking now.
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
        self.ask: Callable[[int], bool] = ask_update
        self.asking: bool = False

    @override
    def paint(
        self, painter: QPainter, option: QStyleOptionViewItem, index: Index
    ) -> None:
        """Draw a place; a label with its circle at its left, hollow,
        or filled when selected (Qt's override).

        Arguments:
        * `painter` (`QPainter`): The painter.
        * `option` (`QStyleOptionViewItem`): Where and how.
        * `index` (`Index`): The place.
        """
        found: tuple[Line, int] | None = circle_of(index)
        if found is None:
            super().paint(painter, option, index)
            return
        cell: QRect = QRect(option.rect)
        brush: object = index.data(Qt.ItemDataRole.BackgroundRole)
        if isinstance(brush, QBrush):
            painter.fillRect(cell, brush)
        shifted: QStyleOptionViewItem = QStyleOptionViewItem(option)
        shifted.rect = cell.adjusted(CIRCLE_ROOM, 0, 0, 0)
        super().paint(painter, shifted, index)

        # The circle, as the window tabs draw theirs.
        selected: bool = found[1] in self.model.picked[found[0]]
        colour: QColor = QColor(colors().handle)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(colors().ink) if selected else colour, 1.5))
        painter.setBrush(QBrush(colour) if selected else Qt.BrushStyle.NoBrush)
        painter.drawEllipse(circle_rect(cell))
        painter.restore()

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
        """Colour the line red, saying why, when its text is not right;
        a rename that rewrites formulas is right, its count said
        (#n28).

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
        count: int = (
            0 if problem else len(self.model.table.rename_changes(place, text))
        )
        self.on_problem(problem or (rename_notice(count) if count else ""))
        return problem

    @override
    def setModelData(
        self, editor: QWidget, model: QAbstractItemModel, index: Index
    ) -> None:
        """Keep the text when it is right; else it reverts (Qt's
        override).  A rename that rewrites formulas, on Enter or the
        focus leaving, asks first: [Update All] keeps it, [Undo]
        reverts it (#n26, #n29).

        Arguments:
        * `editor` (`QWidget`): The line.
        * `model` (`QAbstractItemModel`): The table's model.
        * `index` (`Index`): The place.
        """
        self.on_problem("")
        if not isinstance(editor, QLineEdit):
            return
        place: Place = TableModel.place(index)
        count: int = len(self.model.table.rename_changes(place, editor.text()))
        if count and not editor.property("problem"):
            # The pop-up takes the focus, which commits again: ignored.
            if self.asking:
                return
            self.asking = True
            try:
                update: bool = self.ask(count)
            finally:
                self.asking = False

            # [Undo]: nothing is written, so the cell reverts.
            if not update:
                return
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
class TableView(QTableView):  # pylint: disable=too-many-instance-attributes
    """The grid of a table, its labels as the first row and column,
    each with its circle: a click selects the row or column, or not; a
    press and move drags it, with every selected one if it is
    selected, to the gap shown by the marker (#n16, #n17).

    Attributes:
    * `table_model` (`TableModel`): Its model.
    * `held` (`tuple[Line, int, QPoint] | None`): The circle the
      left button went down on, and where, until it is released.
    * `dragging` (`bool`): Whether that press became a drag.
    * `gap` (`int`): The gap a drag would land in.
    * `marker` (`QFrame`): The line showing that gap.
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
        self.held: tuple[Line, int, QPoint] | None = None
        self.dragging: bool = False
        self.gap: int = 0
        self.marker: QFrame = QFrame(self.viewport())
        self.marker.setStyleSheet(f"background: {colors().handle};")
        self.marker.hide()

    # Method `TableView.circle_at()`:
    def circle_at(self, point: QPoint) -> tuple[Line, int] | None:
        """Return the line whose circle is under a point, if any.

        Arguments:
        * `point` (`QPoint`): The point, in the viewport.

        Returns:
        * (`tuple[Line, int] | None`): The line and its index.
        """
        index: QModelIndex = self.indexAt(point)
        found: tuple[Line, int] | None = circle_of(index)
        if found is None:
            return None
        near: QRectF = circle_rect(self.visualRect(index)).adjusted(
            -3.0, -3.0, 3.0, 3.0
        )
        return found if near.contains(QPointF(point)) else None

    # Method `TableView.circle_point()`:
    def circle_point(self, line: Line, index: int) -> QPoint:
        """Return the centre of a line's circle, in the viewport.

        Arguments:
        * `line` (`Line`): Rows or columns.
        * `index` (`int`): Which.

        Returns:
        * (`QPoint`): Its centre.
        """
        cell: QModelIndex
        match line:
            case Line.ROW:
                cell = self.table_model.index(index + 1, 0)
            case Line.COLUMN:
                cell = self.table_model.index(0, index + 1)
            case _:
                assert_never(line)
        return circle_rect(self.visualRect(cell)).center().toPoint()

    # Method `TableView.gap_at()`:
    def gap_at(self, line: Line, point: QPoint) -> int:
        """Return the gap between rows or columns nearest a point.

        Arguments:
        * `line` (`Line`): Rows or columns.
        * `point` (`QPoint`): The point, in the viewport.

        Returns:
        * (`int`): The gap: 0 before the first, the count after the
          last.
        """
        count: int
        at: int
        start: int
        size: int
        match line:
            case Line.ROW:
                count = len(self.table_model.table.rows)
                at = self.rowAt(point.y())
                start = self.rowViewportPosition(at)
                size = self.rowHeight(at)
                where: int = point.y()
            case Line.COLUMN:
                count = len(self.table_model.table.columns)
                at = self.columnAt(point.x())
                start = self.columnViewportPosition(at)
                size = self.columnWidth(at)
                where = point.x()
            case _:
                assert_never(line)
        if at < 0:
            return count if where > 0 else 0
        if at == 0:
            return 0
        return at - 1 + (1 if where > start + size // 2 else 0)

    # Method `TableView.show_marker()`:
    def show_marker(self, line: Line, gap: int) -> None:
        """Show the marker at a gap.

        Arguments:
        * `line` (`Line`): Rows or columns.
        * `gap` (`int`): The gap.
        """
        match line:
            case Line.ROW:
                y: int = self.rowViewportPosition(gap + 1)
                if gap + 1 >= self.table_model.rowCount():
                    last: int = self.table_model.rowCount() - 1
                    y = self.rowViewportPosition(last) + self.rowHeight(last)
                self.marker.setGeometry(0, y - 1, self.viewport().width(), 3)
            case Line.COLUMN:
                x: int = self.columnViewportPosition(gap + 1)
                if gap + 1 >= self.table_model.columnCount():
                    end: int = self.table_model.columnCount() - 1
                    x = self.columnViewportPosition(end) + self.columnWidth(
                        end
                    )
                self.marker.setGeometry(x - 1, 0, 3, self.viewport().height())
            case _:
                assert_never(line)
        self.marker.show()
        self.marker.raise_()

    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        """A press on a circle is noted; elsewhere, as usual (Qt's
        override).

        Arguments:
        * `event` (`QMouseEvent`): The press.
        """
        point: QPoint = event.position().toPoint()
        found: tuple[Line, int] | None = (
            self.circle_at(point)
            if event.button() == Qt.MouseButton.LeftButton
            else None
        )
        if found is None:
            super().mousePressEvent(event)
            return
        self.held = (found[0], found[1], point)
        self.dragging = False
        event.accept()

    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Drag a pressed circle once the pointer has moved far
        enough, showing the gap it would land in (Qt's override).

        Arguments:
        * `event` (`QMouseEvent`): The move.
        """
        if self.held is None:
            super().mouseMoveEvent(event)
            return
        point: QPoint = event.position().toPoint()
        moved: QPoint = point - self.held[2]
        if moved.manhattanLength() >= QApplication.startDragDistance():
            self.dragging = True
        if self.dragging:
            self.gap = self.gap_at(self.held[0], point)
            self.show_marker(self.held[0], self.gap)
        event.accept()

    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """A click toggles the circle's selection; a drag moves its
        line, with every selected one if it is selected (Qt's
        override).

        Arguments:
        * `event` (`QMouseEvent`): The release.
        """
        if self.held is None:
            super().mouseReleaseEvent(event)
            return
        line: Line
        index: int
        line, index, _ = self.held
        self.held = None
        self.marker.hide()
        if not self.dragging:
            self.table_model.toggle(line, index)
        else:
            self.dragging = False
            picked: set[int] = self.table_model.picked[line]
            self.table_model.move(
                line, sorted(picked) if index in picked else [index], self.gap
            )
        event.accept()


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
