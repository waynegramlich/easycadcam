"""`python3 -m easycadcam.table_editor FILE.csv`: one table in its
own window (`T.te~1` #n19)."""

import sys
from pathlib import Path

from . import qt
from .view import open_table


# Function `main()`:
def main(arguments: list[str]) -> int:
    """Open the table named, and run until its window closes.

    Arguments:
    * `arguments` (`list[str]`): The command line, without the
      program's name.

    Returns:
    * (`int`): The exit status.
    """
    if len(arguments) != 1 or not Path(arguments[0]).is_file():
        print(
            "Usage: python3 -m easycadcam.table_editor FILE.csv "
            "(an existing file)",
            file=sys.stderr,
        )
        return 2
    application = qt.application()
    window = open_table(Path(arguments[0]))
    window.raise_()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
