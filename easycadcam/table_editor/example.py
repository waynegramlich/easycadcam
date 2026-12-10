"""`python3 -m easycadcam.table_editor.example`: a table of end mills
with checkers, to try the editor on (`T.te~1` #S4).

The shipped `example.csv` is copied to `~/.easycadcam/` first (its
path is printed), so the shipped one is never changed.  Columns D,
R, LOC and OAL must be above zero, Flutes a whole number from 1 to
8, and LOC shorter than OAL is not checked (a checker sees one cell).
"""

import shutil
import sys
from pathlib import Path

from . import qt
from .table import Table
from .view import open_table

# The shipped table, and where its copy goes.
SHIPPED: Path = Path(__file__).with_name("example.csv")
COPY: Path = Path.home() / ".easycadcam" / "table_editor_example.csv"


# Function `positive()`:
def positive(value: float) -> str:
    """A checker: above zero.

    Arguments:
    * `value` (`float`): The cell's value.

    Returns:
    * (`str`): The problem, `""` for none.
    """
    return "" if value > 0 else "Must be above zero"


# Function `flutes()`:
def flutes(value: float) -> str:
    """A checker: a whole number from 1 to 8.

    Arguments:
    * `value` (`float`): The cell's value.

    Returns:
    * (`str`): The problem, `""` for none.
    """
    if value != int(value) or not 1 <= value <= 8:
        return "Flutes is a whole number from 1 to 8"
    return ""


# Function `checkers()`:
def checkers(table: Table) -> None:
    """Add the example's checkers.

    Arguments:
    * `table` (`Table`): The table.
    """
    label: str
    for label in ("D", "R", "LOC", "OAL"):
        table.check_column(label, positive)
    table.check_column("Flutes", flutes)


# Function `main()`:
def main() -> int:
    """Copy the example and open it.

    Returns:
    * (`int`): The exit status.
    """
    COPY.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SHIPPED, COPY)
    print(f"Editing {COPY}")
    application = qt.application()
    window = open_table(COPY, checkers)
    window.raise_()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
