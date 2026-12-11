"""A drawing's letters as a table (`T.ge~4` #m81): a row per letter,
its name, its value or formula, and its help, every change kept at
once.

The base editor's table: values are plain numbers (grid steps) or
formulas (`= W / 2`).  An application's editor subclasses it for its
own columns and checks (`easycadcam`'s `ValuesTable`: units, fillets,
scopes, a tool's own values), through the hooks `light()`,
`value_problem()`, `row_problems()` and `carry_rename()`.
"""

import re
from collections.abc import Callable
from typing import ClassVar

from ..drawing.dimensions import Dimension
from ..drawing.geometry_file import Geometry
from ..drawing.letters import (
    Letter,
    letter_problem,
    next_letter,
    value_problem,
)
from ..drawing.values import formula_problem, refresh_formulas
from ..overrides import override
from ..packages import require

# PySide6 is importable only once `require()` has run.
# pylint: disable=wrong-import-position,wrong-import-order
require("PySide6")
from PySide6.QtCore import QEvent, QObject  # noqa: E402
from PySide6.QtGui import QColor  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QAbstractItemView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from . import theme  # noqa: E402

# The base table's columns, each with its `Letter` field: a value is
# `default` in files, or `= W / 2`, a formula (`T.tfo~6.5` #430).
COLUMNS: tuple[tuple[str, str], ...] = (
    ("Letter", "letter"),
    ("Name", "name"),
    ("Value", "default"),
    ("Help", "help"),
)

# The columns every table has, by field.
LETTER_COLUMN: int = 0
VALUE_COLUMN: int = 2


# Function `_nothing()`:
def _nothing() -> None:
    """Do nothing: the default `save` and `show_message`."""


# Class `LettersTable`:
# One attribute per part of the table, each documented (R0902).
class LettersTable(QWidget):  # pylint: disable=too-many-instance-attributes
    """A drawing's letters, a row each, and their problems under them.

    Attributes:
    * `columns` (`tuple[tuple[str, str], ...]`): The columns' titles
      and the `Letter` field each shows (a class attribute).
    * `first_row` (`int`): The table row of the first letter (a class
      attribute; a subclass may put fixed rows above).
    * `first_unit` (`str`): A new letter's unit when no length has
      one: "" (a plain number) here (a class attribute).
    * `drawing` (`Geometry`): The drawing whose letters it shows.
    * `save` (`Callable[[], None]`): Called after every change kept.
    * `show_message` (`Callable[[], None]`): Shows `letter_lines`.
    * `read_only` (`bool`): True while nothing may be changed.
    * `table` (`QTableWidget`): The letters, a row each.
    * `stack` (`QVBoxLayout`): The widget's column: the table, then
      what a subclass adds.
    * `problems` (`QLabel`): The problems, red, under the table.
    * `letter_lines` (`list[str]`): The letters' problems, a line
      each.
    * `renaming` (`dict[int, str]`): By table row, a letter's last good
      name while a new one is typed that is not good yet: the name its
      uses still carry (`T.tfo~6.5` #441).
    """

    columns: ClassVar[tuple[tuple[str, str], ...]] = COLUMNS
    first_row: ClassVar[int] = 0
    first_unit: ClassVar[str] = ""

    # Method `LettersTable.__init__()`:
    def __init__(
        self,
        drawing: Geometry,
        *,
        save: Callable[[], None] = _nothing,
        show_message: Callable[[], None] | None = None,
    ) -> None:
        """Make the table and its problem line.

        Arguments:
        * `drawing` (`Geometry`): The drawing.
        * `save` (`Callable[[], None]`): Called after every change.
        * `show_message` (`Callable[[], None] | None`): Shows the
          problems; `None` for the line under the table.
        """
        super().__init__()
        self.drawing: Geometry = drawing
        self.save: Callable[[], None] = save
        self.show_message: Callable[[], None] = (
            self.show_problems if show_message is None else show_message
        )
        self.read_only: bool = False
        self.table: QTableWidget = QTableWidget(0, len(self.columns))
        self.problems: QLabel = QLabel("")
        self.renaming: dict[int, str] = {}
        self.letter_lines: list[str] = []

        # The table, the problems under it (#141).
        self.table.setHorizontalHeaderLabels(
            [title for title, _ in self.columns]
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        # One click on a cell edits it, so typing goes into the cell.
        triggers: type[QAbstractItemView.EditTrigger] = (
            QAbstractItemView.EditTrigger
        )
        self.table.setEditTriggers(
            triggers.CurrentChanged
            | triggers.SelectedClicked
            | triggers.DoubleClicked
            | triggers.EditKeyPressed
        )
        self.problems.setWordWrap(True)
        self.problems.setStyleSheet(f"color: {theme.colors().problem}")
        self.stack: QVBoxLayout = QVBoxLayout(self)
        self.stack.setContentsMargins(0, 0, 0, 0)
        self.stack.addWidget(self.table)

        # A finished cell is kept; pointing at a row lights its
        # letter's uses (#224), leaving the table puts them out.
        self.table.itemChanged.connect(self.letter_edited)
        self.table.setMouseTracking(True)
        self.table.cellEntered.connect(self.hover_row)
        self.table.viewport().installEventFilter(self)

    # Method `LettersTable.show_problems()`:
    def show_problems(self) -> None:
        """Show the letters' problems on the line under the table,
        which is added under it the first time."""
        if self.stack.indexOf(self.problems) < 0:
            self.stack.addWidget(self.problems)
        self.problems.setText("\n".join(self.letter_lines))

    # Method `LettersTable.light()`:
    def light(self, letter: str) -> None:
        """Light a letter's uses in the drawing ("" for none): nothing
        here; a subclass lights its view's.

        Arguments:
        * `letter` (`str`): The letter.
        """

    # Method `LettersTable.value_problem()`:
    def value_problem(self, text: str) -> str:
        """Return what is wrong with a value typed: here a plain number
        (grid steps) or a value with a unit `units` knows.

        Arguments:
        * `text` (`str`): The value.

        Returns:
        * (`str`): The problem; "" for none.
        """
        return value_problem(text)

    # Method `LettersTable.letter_at()`:
    def letter_at(self, row: int) -> Letter | None:
        """Return the letter of a table row.

        Arguments:
        * `row` (`int`): The row.

        Returns:
        * (`Letter | None`): Its letter; `None` above the letters.
        """
        index: int = row - self.first_row
        if 0 <= index < len(self.drawing.letters):
            return self.drawing.letters[index]
        return None

    # Method `LettersTable.eventFilter()`:
    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Put the lit letter out when the pointer leaves the table.

        Arguments:
        * `watched` (`QObject`): The table's viewport.
        * `event` (`QEvent`): What happened to it.

        Returns:
        * (`bool`): Never taken: `False`.
        """
        if (
            watched is self.table.viewport()
            and event.type() == QEvent.Type.Leave
        ):
            self.light("")
        return False

    # Method `LettersTable.hover_row()`:
    def hover_row(self, row: int, _column: int) -> None:
        """Light the uses of the letter pointed at (#224).

        Arguments:
        * `row` (`int`): The table row.
        """
        letter: Letter | None = self.letter_at(row)
        self.light("" if letter is None else letter.letter)

    # Method `LettersTable.fill_rows()`:
    def fill_rows(self) -> None:
        """Show every letter, a row each from `first_row`, no cell left
        current (a click edits: one would take the buttons' keys)."""
        self.table.blockSignals(True)
        self.renaming.clear()
        self.table.setRowCount(self.first_row + len(self.drawing.letters))
        index: int
        letter: Letter
        for index, letter in enumerate(self.drawing.letters):
            column: int
            attribute: str
            for column, (_, attribute) in enumerate(self.columns):
                self.table.setItem(
                    self.first_row + index,
                    column,
                    self.cell(letter, attribute),
                )
        self.table.setCurrentCell(-1, -1)
        self.table.blockSignals(False)

    # Method `LettersTable.fill_table()`:
    def fill_table(self) -> None:
        """Show every letter, formulas worked out, its problems
        marked."""
        refresh_formulas(self.drawing.letters)
        self.fill_rows()
        self.check_letters()

    # Method `LettersTable.cell()`:
    def cell(self, letter: Letter, attribute: str) -> QTableWidgetItem:
        """Return a letter's cell: its text; a formula letter's value
        cell shows `= ` and its formula (#430).

        Arguments:
        * `letter` (`Letter`): The letter.
        * `attribute` (`str`): Its field shown (see `columns`).

        Returns:
        * (`QTableWidgetItem`): The cell.
        """
        if attribute == "default" and letter.formula:
            return QTableWidgetItem(f"= {letter.formula}")
        return QTableWidgetItem(str(getattr(letter, attribute)))

    # Method `LettersTable.new_letter()`:
    def new_letter(self) -> None:
        """Add a row for the first free letter, ready to be named."""
        if self.read_only:
            return
        self.drawing.letters.append(
            next_letter(self.drawing.letters, self.first_unit)
        )
        self.fill_table()
        self.table.setCurrentCell(
            self.first_row + len(self.drawing.letters) - 1, 1
        )
        self.save()

    # Method `LettersTable.letter_edited()`:
    def letter_edited(self, item: QTableWidgetItem) -> None:
        """Keep a finished cell's text in its letter.

        Arguments:
        * `item` (`QTableWidgetItem`): The cell.
        """
        if item.row() >= self.first_row:
            self.keep(item.row(), item.column(), item.text())

    # Method `LettersTable.keep()`:
    def keep(self, row: int, column: int, text: str) -> None:
        """Keep a cell's text in its letter, then check the letters.

        A value starting `=` makes a formula letter (#430); any other
        makes it a letter given a value.  Formula letters' values are
        worked out again after every change.

        Arguments:
        * `row` (`int`): The letter's table row.
        * `column` (`int`): The cell's column (see `columns`).
        * `text` (`str`): The cell's text so far.
        """
        letter: Letter | None = self.letter_at(row)
        if letter is None:
            return
        attribute: str = self.columns[column][1]
        kept: str = text.strip()
        if attribute == "letter":
            self.rename(row, kept)
        else:
            if attribute == "default":
                letter.formula = (
                    kept[1:].strip() if kept.startswith("=") else ""
                )
                if letter.formula:
                    kept = ""
            setattr(letter, attribute, kept)
        refresh_formulas(self.drawing.letters)
        self.check_letters()
        self.save()

    # Method `LettersTable.rename()`:
    def rename(self, row: int, name: str) -> None:
        """Rename a letter, and what uses it with it (#441,
        `carry_rename()`).  Its uses follow only a good name, one not
        taken (`letter_problem()`), so that typing `OAL` through `O`
        and `OA`, or a name half typed, never leaves them blank.

        Arguments:
        * `row` (`int`): The letter's table row.
        * `name` (`str`): Its new name, as typed so far.
        """
        index: int = row - self.first_row
        letter: Letter = self.drawing.letters[index]
        carried: str = self.renaming.get(row, letter.letter)
        letter.letter = name
        taken: bool = any(
            other.letter.lower() == name.lower()
            for place, other in enumerate(self.drawing.letters)
            if place != index
        )
        if taken or letter_problem(self.drawing.letters, index):
            self.renaming[row] = carried
            return
        self.renaming.pop(row, None)
        if carried != name:
            self.carry_rename(carried, name)

    # Method `LettersTable.carry_rename()`:
    def carry_rename(self, carried: str, name: str) -> None:
        """Rename what uses a letter: its dimensions, the fillets'
        note letter, and the formulas that name it.

        Arguments:
        * `carried` (`str`): Its old name.
        * `name` (`str`): Its new one.
        """
        dimension: Dimension
        for dimension in self.drawing.dimensions:
            if dimension.letter == carried:
                dimension.letter = name
        if self.drawing.note_radius == carried:
            self.drawing.note_radius = name
        pattern: re.Pattern[str] = re.compile(rf"\b{re.escape(carried)}\b")
        other: Letter
        for other in self.drawing.letters:
            if other.formula:
                other.formula = pattern.sub(name, other.formula)

    # Method `LettersTable.letter_uses()`:
    def letter_uses(self, letter: str) -> str:
        """Return what uses a letter, in words ("" for nothing).

        Arguments:
        * `letter` (`str`): The letter.

        Returns:
        * (`str`): E.g. "2 dimensions".
        """
        count: int = sum(
            1
            for dimension in self.drawing.dimensions
            if dimension.letter == letter
        )
        return f"{count} dimension{'' if count == 1 else 's'}" if count else ""

    # Method `LettersTable.delete_letter()`:
    def delete_letter(self, letter: str) -> str:
        """Delete a letter, refused while something uses it.

        Arguments:
        * `letter` (`str`): The letter.

        Returns:
        * (`str`): Why not, naming its uses; "" when deleted.
        """
        used: str = self.letter_uses(letter)
        if used:
            self.light(letter)  # Its uses shown (#245).
            return f"{letter} is used by {used}: not deleted."
        self.drawing.letters[:] = [
            each for each in self.drawing.letters if each.letter != letter
        ]
        if self.drawing.note_radius == letter:
            self.drawing.note_radius = ""
        self.fill_table()
        self.save()
        return ""

    # Method `LettersTable.row_problems()`:
    def row_problems(self, index: int) -> list[tuple[str, int]]:
        """Return a letter's problems, each with its column: its name,
        and its formula or value.

        Arguments:
        * `index` (`int`): The letter's place in the drawing's.

        Returns:
        * (`list[tuple[str, int]]`): Each problem ("" for none) and
          the column it marks.
        """
        letter: Letter = self.drawing.letters[index]
        return [
            (letter_problem(self.drawing.letters, index), LETTER_COLUMN),
            (
                formula_problem(self.drawing.letters, index)
                or self.value_problem(letter.default),
                VALUE_COLUMN,
            ),
        ]

    # Method `LettersTable.check_letters()`:
    def check_letters(self) -> None:
        """Mark each bad letter or value, and show the problems."""
        self.table.blockSignals(True)
        bad: QColor = QColor(theme.colors().bad)
        problems: list[str] = []
        index: int
        letter: Letter
        for index, letter in enumerate(self.drawing.letters):
            found: str
            column: int
            for found, column in self.row_problems(index):
                cell: QTableWidgetItem | None = self.table.item(
                    self.first_row + index, column
                )
                if cell is not None:
                    cell.setBackground(bad if found else QColor(0, 0, 0, 0))
                    # A good formula letter's tip is its value (#430).
                    cell.setToolTip(
                        found
                        or (
                            f"= {letter.default}"
                            if column == VALUE_COLUMN and letter.formula
                            else ""
                        )
                    )
                if found:
                    # A message naming its letter first is not given
                    # it twice (#143).
                    problems.append(
                        found
                        if found.startswith(f"{letter.letter} ")
                        else f"{letter.letter}: {found}"
                    )
        self.table.blockSignals(False)
        self.letter_lines = problems
        self.show_message()
