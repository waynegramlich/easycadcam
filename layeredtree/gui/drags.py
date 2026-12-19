"""What drags carry, and small widget helpers shared by the panels,
the tab bars and the [Undo] bar (`T.g~6` #a98, #b43, #181).
"""

from ..identity import current
from ..packages import require

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtWidgets import QPushButton  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The dragged items' paths, one a line, for copying into a shop.
ITEM_MIME: str = f"application/x-{current().name}-item"

# Every dragged node's path, one a line, for a tab bar (`T.g~6` #a98).
NODE_MIME: str = f"application/x-{current().name}-node"

# Whether the drag under way was taken by a drop on one of our own
# windows: its own tab bar, tree or window, accepted or refused.  Only
# a drag no window took, let go outside them, makes a new window
# (#b43: on Wayland a drop on our own bar can still be reported as
# not taken).
DROP_TAKEN: list[bool] = [False]

# Whether a tree took the latest drop, copying what was dropped
# (`T.was~7` #w95).
DROP_COPIED: list[bool] = [False]


# Function `narrow()`:
def narrow(button: QPushButton, longest: str = "") -> None:
    """Make a button only as wide as its text (#181).

    Qt's buttons are at least 80 pixels wide, however short their
    text.

    Arguments:
    * `button` (`QPushButton`): The button.
    * `longest` (`str`): The longest text it will show, if not its
      text now.
    """
    text: str = longest or button.text()
    button.setMaximumWidth(
        button.fontMetrics().horizontalAdvance(f"  {text}  ")
    )
