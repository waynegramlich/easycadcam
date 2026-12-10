"""PySide6 and the GUI's colours: the scaffolding until the table
editor moves to `layeredtree` (`T.te~1` #n23).

This is the only module of the table editor that touches
`layeredtree`: PySide6 is put on `sys.path` by its
`packages.require()`, and the colours come from its theme, so that
the circles match the window tabs'.  Every other module imports this
one before PySide6.  On the move it is replaced by `layeredtree`'s
own.
"""

import os

from layeredtree.overrides import override
from layeredtree.packages import require

require("PySide6")

# pylint: disable=wrong-import-position,wrong-import-order
# pylint: disable=ungrouped-imports
from PySide6.QtWidgets import QApplication  # noqa: E402

from layeredtree.gui.theme import colors  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order
# pylint: enable=ungrouped-imports

__all__ = ["CIRCLE", "application", "colors", "override", "require"]

# A circle's diameter, as the window tabs' (`gui/tab_bar.py`).
CIRCLE: int = 9


# Function `application()`:
def application(*, headless: bool = False) -> QApplication:
    """Make the one `QApplication`, or return the one already made.

    Arguments:
    * `headless` (`bool`): True to draw offscreen (tests).

    Returns:
    * (`QApplication`): The application.
    """
    existing: object = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing
    if headless:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    return QApplication(["table_editor"])
