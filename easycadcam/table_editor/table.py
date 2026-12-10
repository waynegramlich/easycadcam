"""A table of numbers and formulas, kept in a `.csv` file (`T.te~1`),
no Qt.

The file's first row holds the column labels, its first column the
row labels (#n20); the first row's first cell is the corner, kept as
it is.  A cell is empty, a number, a formula (`=D/2`, `formulas`), or
text (a note), which is a problem only in a checked row or column.

Checkers (#n18) apply to a row or a column, named by its label, and
never to the labels: each looks at a cell's value and returns a
problem, or `""`.  A change is offered first to `problem()`, which
says what it would break, so that nothing bad is ever written (#n21).
A label renamed renames it in every formula naming it too
(`rename()`, #n26), so a rename breaks no formula.

Places: rows and columns count from 0; -1 is the labels (`LABELS`),
so `(-1, 2)` is the third column's label and `(-1, -1)` the corner.
"""

import csv
import io
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from .formulas import (
    FormulaError,
    Label,
    Reference,
    evaluate,
    parse,
    renamed,
)

# A checker: a cell's value, and its problem (`""` for none).
Checker = Callable[[float], str]

# A cell's place: (row, column); -1 is the labels.
Place = tuple[int, int]

# The row or column index of the labels.
LABELS: int = -1

# What `snapshot()` keeps: the corner, the column labels, the row
# labels and the cells.
Snapshot = tuple[
    str, tuple[str, ...], tuple[str, ...], tuple[tuple[str, ...], ...]
]


# Function `moved()`:
def moved(count: int, picked: list[int], to: int) -> list[int]:
    """Return the order after moving some of `count` things to a gap.

    The picked ones land side by side at the gap, in their original
    order (#n17), whether or not they were next to each other.

    Arguments:
    * `count` (`int`): How many there are.
    * `picked` (`list[int]`): The ones moved.
    * `to` (`int`): The gap they go to, in the old order: 0 is before
      the first, `count` after the last.

    Returns:
    * (`list[int]`): The old index of each, in the new order.
    """
    chosen: list[int] = sorted(set(picked))
    rest: list[int] = [index for index in range(count) if index not in chosen]
    place: int = to - sum(1 for index in chosen if index < to)
    return rest[:place] + chosen + rest[place:]


# Class `Table`:
@dataclass(slots=True)
class Table:
    """A table of labelled rows and columns of numbers and formulas.

    Attributes:
    * `corner` (`str`): The first row's first cell, kept as it is.
    * `columns` (`list[str]`): The column labels.
    * `rows` (`list[str]`): The row labels.
    * `cells` (`list[list[str]]`): Each row's cells' text, one per
      column.
    * `column_checkers` (`dict[str, list[Checker]]`): The checkers of
      each column, by label.
    * `row_checkers` (`dict[str, list[Checker]]`): The checkers of
      each row, by label.

    Constructor:
    * `Table(corner, columns, rows, cells)`
    """

    # Constructor arguments:
    corner: str = field(init=True)
    columns: list[str] = field(init=True)
    rows: list[str] = field(init=True)
    cells: list[list[str]] = field(init=True)

    # The checkers (alphabetized):
    column_checkers: dict[str, list[Checker]] = field(
        init=False, default_factory=dict
    )
    row_checkers: dict[str, list[Checker]] = field(
        init=False, default_factory=dict
    )

    def __post_init__(self) -> None:
        """Check that every row has a label and a cell per column.

        Raises:
        * `ValueError`: When they do not match.
        """
        if len(self.cells) != len(self.rows) or any(
            len(row) != len(self.columns) for row in self.cells
        ):
            raise ValueError("A cell per row and column is needed")

    # Method `Table.from_csv()`:
    @staticmethod
    def from_csv(text: str) -> "Table":
        """Read a table from a `.csv` file's text; short rows are
        filled out with empty cells.

        Arguments:
        * `text` (`str`): The text.

        Returns:
        * (`Table`): The table.
        """
        lines: list[list[str]] = [
            line for line in csv.reader(io.StringIO(text)) if line
        ]
        if not lines:
            return Table("", [], [], [])
        width: int = max(len(line) for line in lines)
        padded: list[list[str]] = [
            line + [""] * (width - len(line)) for line in lines
        ]
        return Table(
            padded[0][0],
            padded[0][1:],
            [line[0] for line in padded[1:]],
            [line[1:] for line in padded[1:]],
        )

    # Method `Table.to_csv()`:
    def to_csv(self) -> str:
        """Return the table as a `.csv` file's text.

        Returns:
        * (`str`): The text, `\\n` ending each line.
        """
        out: io.StringIO = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow([self.corner, *self.columns])
        label: str
        row: list[str]
        for label, row in zip(self.rows, self.cells, strict=True):
            writer.writerow([label, *row])
        return out.getvalue()

    # Method `Table.load()`:
    @staticmethod
    def load(path: Path) -> "Table":
        """Read a table from a `.csv` file.

        Arguments:
        * `path` (`Path`): The file.

        Returns:
        * (`Table`): The table.
        """
        return Table.from_csv(path.read_text("utf-8"))

    # Method `Table.save()`:
    def save(self, path: Path) -> None:
        """Write the table to a `.csv` file.

        Arguments:
        * `path` (`Path`): The file.
        """
        path.write_text(self.to_csv(), "utf-8")

    # Method `Table.check_column()`:
    def check_column(self, label: str, checker: Checker) -> None:
        """Add a checker to a column, by its label.

        Arguments:
        * `label` (`str`): The column's label.
        * `checker` (`Checker`): The checker.
        """
        self.column_checkers.setdefault(label, []).append(checker)

    # Method `Table.check_row()`:
    def check_row(self, label: str, checker: Checker) -> None:
        """Add a checker to a row, by its label.

        Arguments:
        * `label` (`str`): The row's label.
        * `checker` (`Checker`): The checker.
        """
        self.row_checkers.setdefault(label, []).append(checker)

    # Method `Table.text()`:
    def text(self, place: Place) -> str:
        """Return the text at a place: a cell, a label or the corner.

        Arguments:
        * `place` (`Place`): The place.

        Returns:
        * (`str`): Its text.
        """
        row: int
        column: int
        row, column = place
        if row == LABELS and column == LABELS:
            return self.corner
        if row == LABELS:
            return self.columns[column]
        if column == LABELS:
            return self.rows[row]
        return self.cells[row][column]

    # Method `Table.set_text()`:
    def set_text(self, place: Place, text: str) -> None:
        """Change the text at a place, unchecked (see `problem()`).

        Arguments:
        * `place` (`Place`): The place.
        * `text` (`str`): Its new text.
        """
        row: int
        column: int
        row, column = place
        if row == LABELS and column == LABELS:
            self.corner = text
        elif row == LABELS:
            self.columns[column] = text
        elif column == LABELS:
            self.rows[row] = text
        else:
            self.cells[row][column] = text

    # Method `Table.values()`:
    def values(self) -> tuple[dict[Place, float], dict[Place, str]]:
        """Work out every cell: its value, or its problem.

        Returns:
        * (`tuple[dict[Place, float], dict[Place, str]]`): The values
          of the cells that have one, and the problems of every place
          that has one, labels included (an empty cell has neither).
        """
        found: dict[Place, float] = {}
        problems: dict[Place, str] = self._label_problems()
        working: set[Place] = set()
        known: set[str] = set(self.columns)

        # One cell's value, working out the cells it names first.
        def value_of(place: Place) -> float:
            if place in found:
                return found[place]
            if place in problems:
                raise FormulaError(f"{self._name(place)} is not right")
            if place in working:
                raise FormulaError(f"{self._name(place)} uses itself")
            text: str = self.text(place).strip()
            if not text:
                raise FormulaError(f"{self._name(place)} is empty")
            working.add(place)
            try:
                result: float
                if text.startswith("="):
                    result = evaluate(
                        parse(text[1:]),
                        lambda reference: value_of(
                            self._find(reference, place[0])
                        ),
                        known,
                    )
                else:
                    result = _number(text, self._name(place))
            finally:
                working.discard(place)
            found[place] = result
            return result

        # Every cell, then its checkers; text is a problem only where
        # a checker expects a number.
        place: Place
        for place in self._cell_places():
            text: str = self.text(place).strip()
            if not text or place in problems:
                continue
            if not text.startswith("=") and not _is_number(text):
                if self._checkers(place):
                    problems[place] = f"Not a number: {text}"
                continue
            try:
                value_of(place)
            except FormulaError as error:
                problems[place] = str(error)
                continue
            problem: str = self._checked(place, found[place])
            if problem:
                problems[place] = problem
        return found, problems

    # Method `Table.problem()`:
    def problem(self, place: Place, text: str) -> str:
        """Say what is wrong with putting `text` at a place, if
        anything: its own problem, else the first problem it would
        cause elsewhere.  A label is taken as renamed in the formulas
        too (`rename()`).  The table is not changed.

        Arguments:
        * `place` (`Place`): The place.
        * `text` (`str`): The text it would hold.

        Returns:
        * (`str`): The problem, `""` for none.
        """
        before: dict[Place, str] = self.values()[1]
        saved: Snapshot = self.snapshot()
        self.rename(place, text)
        try:
            after: dict[Place, str] = self.values()[1]
        finally:
            self.restore(saved)
        if place in after:
            return after[place]
        other: Place
        for other, problem in after.items():
            if before.get(other) != problem:
                return f"Makes {self._name(other)} wrong: {problem}"
        return ""

    # Method `Table.rename_changes()`:
    def rename_changes(self, place: Place, text: str) -> dict[Place, str]:
        """Return the formulas that putting `text` at a label's place
        would rewrite (#n26): those naming the label's old text.

        Arguments:
        * `place` (`Place`): The place: a row's or column's label
          (any other has no changes).
        * `text` (`str`): The label's new text.

        Returns:
        * (`dict[Place, str]`): Each changed cell's new text.
        """
        # Which label, and its old text.
        row: int
        column: int
        row, column = place
        if (row == LABELS) == (column == LABELS):
            return {}
        label: Label = Label.COLUMN if row == LABELS else Label.ROW
        old: str = self.text(place)

        # Every formula naming it, rewritten.
        known: set[str] = set(self.columns)
        changes: dict[Place, str] = {}
        cell: Place
        for cell in self._cell_places():
            formula: str = self.text(cell)
            body: str = formula.lstrip()
            if not body.startswith("="):
                continue
            new: str = (
                formula[: len(formula) - len(body)]
                + "="
                + renamed(body[1:], label, old, text, known)
            )
            if new != formula:
                changes[cell] = new
        return changes

    # Method `Table.rename()`:
    def rename(self, place: Place, text: str) -> int:
        """Change the text at a place, unchecked (see `problem()`); a
        label is renamed in the formulas naming it too (#n26).

        Arguments:
        * `place` (`Place`): The place.
        * `text` (`str`): Its new text.

        Returns:
        * (`int`): How many formulas were rewritten.
        """
        changes: dict[Place, str] = self.rename_changes(place, text)
        self.set_text(place, text)
        cell: Place
        formula: str
        for cell, formula in changes.items():
            self.set_text(cell, formula)
        return len(changes)

    # Method `Table.move_rows()`:
    def move_rows(self, picked: list[int], to: int) -> list[int]:
        """Move rows to a gap, keeping their order (#n17).

        Arguments:
        * `picked` (`list[int]`): The rows moved.
        * `to` (`int`): The gap, in the old order (see `moved()`).

        Returns:
        * (`list[int]`): Where the moved rows are now.
        """
        order: list[int] = moved(len(self.rows), picked, to)
        self.rows = [self.rows[index] for index in order]
        self.cells = [self.cells[index] for index in order]
        return [order.index(index) for index in sorted(set(picked))]

    # Method `Table.move_columns()`:
    def move_columns(self, picked: list[int], to: int) -> list[int]:
        """Move columns to a gap, keeping their order (#n17).

        Arguments:
        * `picked` (`list[int]`): The columns moved.
        * `to` (`int`): The gap, in the old order (see `moved()`).

        Returns:
        * (`list[int]`): Where the moved columns are now.
        """
        order: list[int] = moved(len(self.columns), picked, to)
        self.columns = [self.columns[index] for index in order]
        self.cells = [[row[index] for index in order] for row in self.cells]
        return [order.index(index) for index in sorted(set(picked))]

    # Method `Table.snapshot()`:
    def snapshot(self) -> Snapshot:
        """Return the table's text, for Undo.

        Returns:
        * (`Snapshot`): The corner, labels and cells.
        """
        return (
            self.corner,
            tuple(self.columns),
            tuple(self.rows),
            tuple(tuple(row) for row in self.cells),
        )

    # Method `Table.restore()`:
    def restore(self, snapshot: Snapshot) -> None:
        """Put back a table's text from `snapshot()`.

        Arguments:
        * `snapshot` (`Snapshot`): What to put back.
        """
        self.corner = snapshot[0]
        self.columns = list(snapshot[1])
        self.rows = list(snapshot[2])
        self.cells = [list(row) for row in snapshot[3]]

    # Method `Table._cell_places()`:
    def _cell_places(self) -> list[Place]:
        """Return every cell's place, row by row.

        Returns:
        * (`list[Place]`): The places.
        """
        return [
            (row, column)
            for row in range(len(self.rows))
            for column in range(len(self.columns))
        ]

    # Method `Table._label_problems()`:
    def _label_problems(self) -> dict[Place, str]:
        """Find labels used twice, which formulas could not tell apart.

        Returns:
        * (`dict[Place, str]`): Each such label's problem.
        """
        problems: dict[Place, str] = {}
        index: int
        label: str
        for index, label in enumerate(self.columns):
            if label.strip() and self.columns.index(label) != index:
                problems[(LABELS, index)] = f"Column {label} is used twice"
        for index, label in enumerate(self.rows):
            if label.strip() and self.rows.index(label) != index:
                problems[(index, LABELS)] = f"Row {label} is used twice"
        return problems

    # Method `Table._find()`:
    def _find(self, reference: Reference, row: int) -> Place:
        """Find the cell a formula names.

        Arguments:
        * `reference` (`Reference`): What it names.
        * `row` (`int`): The formula's own row.

        Returns:
        * (`Place`): The cell.

        Raises:
        * `FormulaError`: When no such column or row exists.
        """
        if reference.column not in self.columns:
            raise FormulaError(f"No column {reference.column}")
        column: int = self.columns.index(reference.column)
        if reference.row is None:
            return (row, column)
        if reference.row not in self.rows:
            raise FormulaError(f"No row {reference.row}")
        return (self.rows.index(reference.row), column)

    # Method `Table._checked()`:
    def _checked(self, place: Place, value: float) -> str:
        """Run a cell's row and column checkers on its value.

        Arguments:
        * `place` (`Place`): The cell.
        * `value` (`float`): Its value.

        Returns:
        * (`str`): The first problem, `""` for none.
        """
        checker: Checker
        for checker in self._checkers(place):
            problem: str = checker(value)
            if problem:
                return problem
        return ""

    # Method `Table._checkers()`:
    def _checkers(self, place: Place) -> list[Checker]:
        """Return a cell's row and column checkers.

        Arguments:
        * `place` (`Place`): The cell.

        Returns:
        * (`list[Checker]`): Its row's, then its column's.
        """
        return self.row_checkers.get(
            self.rows[place[0]], []
        ) + self.column_checkers.get(self.columns[place[1]], [])

    # Method `Table._name()`:
    def _name(self, place: Place) -> str:
        """Name a cell for the user, by its labels.

        Arguments:
        * `place` (`Place`): The cell.

        Returns:
        * (`str`): Its name, as a formula would write it.
        """
        return f'{self.columns[place[1]]}@"{self.rows[place[0]]}"'


# Function `_is_number()`:
def _is_number(text: str) -> bool:
    """Whether a cell's text is a number.

    Arguments:
    * `text` (`str`): The text.

    Returns:
    * (`bool`): Whether `float()` reads it.
    """
    try:
        float(text)
    except ValueError:
        return False
    return True


# Function `_number()`:
def _number(text: str, name: str) -> float:
    """Read a cell's number, for a formula naming it.

    Arguments:
    * `text` (`str`): The cell's text, not a formula.
    * `name` (`str`): The cell's name, for the problem.

    Returns:
    * (`float`): Its value.

    Raises:
    * `FormulaError`: When it is not a number.
    """
    if not _is_number(text):
        raise FormulaError(f"{name} is not a number")
    return float(text)


# Class `History`:
@dataclass(slots=True)
class History:
    """The Undo and Redo of a table, by snapshots.

    Attributes:
    * `table` (`Table`): The table.
    * `undos` (`list[Snapshot]`): The states Undo goes back to, the
      latest last.
    * `redos` (`list[Snapshot]`): The states Redo goes forward to,
      the next last.

    Constructor:
    * `History(table)`
    """

    # Constructor arguments:
    table: Table = field(init=True)

    # The stacks (alphabetized):
    redos: list[Snapshot] = field(init=False, default_factory=list)
    undos: list[Snapshot] = field(init=False, default_factory=list)

    # Method `History.record()`:
    def record(self) -> None:
        """Note the table's state before a change."""
        self.undos.append(self.table.snapshot())
        self.redos.clear()

    # Method `History.undo()`:
    def undo(self) -> bool:
        """Go back one change.

        Returns:
        * (`bool`): Whether there was one.
        """
        if not self.undos:
            return False
        self.redos.append(self.table.snapshot())
        self.table.restore(self.undos.pop())
        return True

    # Method `History.redo()`:
    def redo(self) -> bool:
        """Go forward one change.

        Returns:
        * (`bool`): Whether there was one.
        """
        if not self.redos:
            return False
        self.undos.append(self.table.snapshot())
        self.table.restore(self.redos.pop())
        return True
