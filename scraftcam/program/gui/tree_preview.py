"""The preview tab's view (`T.g~6` #g88, `T.d~8` #i39-#i70).

While "Preview ☐" is ticked, the preview tab, glued right of the tree
tab, shows the `README.md` of the node the pointer rests on in the
tree, a `.md` node itself, or "No documentation present".  Leaving
the tree keeps the last node (#i40a).  It is read only: the wheel
scrolls it, and nothing else works in it (#g88s, #g88w).  A click in
the tree, not here, opens a node's own tab (#g88q).
"""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QLabel, QStackedWidget, QWidget

from .doc_viewer import DocBrowser

# How long the pointer rests on a node before the preview shows it:
# longer the first time, shorter once it is shown (#g88m).
FIRST_MS: int = 300
NEXT_MS: int = 150

# Shown for a node with no page (#g88r).
NO_PAGE: str = "No documentation present"

# Shown before the pointer has rested on a node.
NO_NODE: str = "Rest the pointer on a tree node to preview it."


def _no_lines(_node: str) -> list[str]:
    """Return no issue lines (until the window gives its own).

    Arguments:
    * `_node` (`str`): The node's path (unused).

    Returns:
    * (`list[str]`): None.
    """
    return []


def _no_page(_node: str) -> Path | None:
    """Return no page (the default `page_of`).

    Arguments:
    * `_node` (`str`): The node's path.

    Returns:
    * (`Path | None`): Always `None`.
    """
    return None


class PreviewPage(DocBrowser):
    """A page shown read only: the wheel scrolls it, and nothing else
    works in it, links and Ctrl+wheel zoom included (#g88s, #g88w).

    Attributes: those of `DocBrowser`.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Make an empty, read only page.

        Arguments:
        * `parent` (`QWidget | None`):
          Its parent widget.
        """
        # No text selection, no links, no focus, no menu.
        super().__init__(parent)
        self.setOpenExternalLinks(False)
        self.setOpenLinks(False)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

    def wheelEvent(self, event: QWheelEvent) -> None:
        """Scroll, never zoom (Qt's override).

        Arguments:
        * `event` (`QWheelEvent`):
          The wheel's turn.
        """
        # Ctrl+wheel is dropped: the wheel only scrolls (#g88s).
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            event.accept()
            return
        super().wheelEvent(event)


# Each attribute is a part the window sets or a timer's state; fewer
# would hide them in a holder.
class TreePreview(QStackedWidget):  # pylint: disable=too-many-instance-attributes
    """The preview tab's view: a page, or "No documentation present".

    Attributes:
    * `page` (`PreviewPage`):
      The page shown.
    * `empty` (`QLabel`):
      "No documentation present", and the node's issues.
    * `lines_of` (`Callable[[str], list[str]]`):
      A node's issues, one line each (`T.d~8` #i09; the window's).
    * `node` (`str`):
      The node shown; "" before the first.
    * `pending` (`str`):
      The node the pointer rests on, shown once `settle` fires.
    * `settle` (`QTimer`):
      Fires once the pointer has rested on a node (#g88m).
    * `page_of` (`Callable[[str], Path | None]`):
      Returns a node's page, `None` for none.
    * `on_settle` (`Callable[[str], None]`):
      Called with the node the pointer rested on: the window records
      it and calls `show_node()`.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Make the view, showing no node yet.

        Arguments:
        * `parent` (`QWidget | None`):
          Its parent widget.
        """
        # The page and the words for none.
        super().__init__(parent)
        self.page: PreviewPage = PreviewPage(self)
        self.empty: QLabel = QLabel(NO_NODE, self)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setWordWrap(True)
        self.addWidget(self.page)
        self.addWidget(self.empty)
        self.setCurrentWidget(self.empty)
        self.node: str = ""
        self.pending: str = ""

        # The timer: resting on a node.
        self.settle: QTimer = QTimer(self)
        self.settle.setSingleShot(True)
        self.settle.timeout.connect(self.settled)

        # The window's part.
        self.page_of: Callable[[str], Path | None] = _no_page
        self.lines_of: Callable[[str], list[str]] = _no_lines
        self.on_settle: Callable[[str], None] = self.show_node

    def hovered(self, node: str) -> None:
        """The pointer is on a node: shown once it rests there.

        Arguments:
        * `node` (`str`): The node's path.
        """
        # Never while a button is held: a drag is under way.
        if QApplication.mouseButtons() != Qt.MouseButton.NoButton:
            return
        self.pending = node
        if node == self.node:
            self.settle.stop()
            return
        self.settle.start(NEXT_MS if self.node else FIRST_MS)

    def settled(self) -> None:
        """The pointer rested on a node: the window shows it."""
        if self.pending and self.pending != self.node:
            self.on_settle(self.pending)

    def show_node(self, node: str) -> None:
        """Show a node's page, or "No documentation present"; "" shows
        no node (a new preview, after Keep, `T.d~8` #i62).

        Arguments:
        * `node` (`str`): The node's path.
        """
        self.node = node
        if not node:
            self.empty.setText(NO_NODE)
            self.setCurrentWidget(self.empty)
            return
        page: Path | None = self.page_of(node)
        if page is None or not page.is_file():
            # Its issues under the words (`T.d~8` #i09); a page shows
            # them at its top, as notes on the whole node.
            self.empty.setText("\n\n".join([NO_PAGE, *self.lines_of(node)]))
            self.setCurrentWidget(self.empty)
            return
        self.page.show_file(page)
        self.setCurrentWidget(self.page)

    def stop(self) -> None:
        """Forget the node the pointer rests on (a click, a drag)."""
        self.settle.stop()
        self.pending = ""
