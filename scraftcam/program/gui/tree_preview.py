"""The [Preview] beside the tree (`T.g~6` #g88).

While the pointer is over the tree tab's pane, the [Preview] shows,
right of the tree, the `README.md` of the node the pointer rests on,
or "No documentation present".  It is read only: the wheel scrolls
it, and nothing else works in it (#g88s, #g88w).  It goes when the
pointer leaves the tree and the [Preview] both (#g88k).  A click in
the tree, not here, opens a node's own tab (#g88q).
"""

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, Qt, QTimer
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QLabel, QStackedWidget, QWidget

from .doc_viewer import DocBrowser

# How long the pointer rests on a node before the [Preview] shows it:
# longer the first time, shorter once it is shown (#g88m).
FIRST_MS: int = 300
NEXT_MS: int = 150

# How long the pointer may be outside before the [Preview] goes, so
# that a slip does not close it (#g88k).
LEAVE_MS: int = 300

# Shown for a node with no page (#g88r).
NO_PAGE: str = "No documentation present"


def _nothing() -> None:
    """Do nothing (the callbacks' default)."""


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


def _outside() -> bool:
    """Return that the pointer is outside (the default `inside`).

    Returns:
    * (`bool`): Always False.
    """
    return False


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


class TreePreview(QStackedWidget):  # pylint: disable=too-many-instance-attributes
    """The [Preview]: a page, or "No documentation present".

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
    * `clicked` (`str`):
      The node clicked last: not shown again until the pointer is on
      another (`T.g~6` #h23); "" for none.
    * `settle` (`QTimer`):
      Fires once the pointer has rested on a node (#g88m).
    * `leave` (`QTimer`):
      Fires a moment after the pointer left (#g88k).
    * `page_of` (`Callable[[str], Path | None]`):
      Returns a node's page, `None` for none.
    * `inside` (`Callable[[], bool]`):
      Returns whether the pointer is over the tree or the [Preview].
    * `on_settle` (`Callable[[str], None]`):
      Called with the node the pointer rested on: the window records
      it and calls `show_settled()`.
    * `on_show` (`Callable[[], None]`):
      Called as the [Preview] is to be shown: the window makes room.
    * `on_hide` (`Callable[[], None]`):
      Called as it is to go: the window gives the room back.
    * `column` (`QWidget`):
      The tree's column it sits beside, held at its width while the
      [Preview] shows.
    * `watcher` (`LeaveWatcher`):
      Tells it when the pointer leaves or enters the tree's pane.
    * `width_left` (`int`):
      Its width as last left; 0 before it is first shown (the
      tree's width then, #g88p).
    * `kept` (`list[int]`):
      The splitter's widths before it was shown, given back when it
      goes (#g88o).
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Make the [Preview], hidden.

        Arguments:
        * `parent` (`QWidget | None`):
          Its parent widget.
        """
        # The page and the words for none.
        super().__init__(parent)
        self.page: PreviewPage = PreviewPage(self)
        self.empty: QLabel = QLabel(NO_PAGE, self)
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.addWidget(self.page)
        self.addWidget(self.empty)
        self.node: str = ""
        self.pending: str = ""
        self.clicked: str = ""

        # The timers: resting on a node, and leaving.
        self.settle: QTimer = QTimer(self)
        self.settle.setSingleShot(True)
        self.settle.timeout.connect(self.settled)
        self.leave: QTimer = QTimer(self)
        self.leave.setSingleShot(True)
        self.leave.setInterval(LEAVE_MS)
        self.leave.timeout.connect(self.left)

        # The window's part.
        self.page_of: Callable[[str], Path | None] = _no_page
        self.lines_of: Callable[[str], list[str]] = _no_lines
        self.inside: Callable[[], bool] = _outside
        self.on_settle: Callable[[str], None] = self.show_settled
        self.on_show: Callable[[], None] = _nothing
        self.on_hide: Callable[[], None] = _nothing
        self.column: QWidget = QWidget()
        self.watcher: LeaveWatcher = LeaveWatcher(self)
        self.width_left: int = 0
        self.kept: list[int] = []
        self.hide()

    def hovered(self, node: str) -> None:
        """The pointer is on a node: shown once it rests there.

        Arguments:
        * `node` (`str`): The node's path.
        """
        # Never while a button is held: a drag is under way.  Never
        # the node just clicked: its tab is open (#h23).
        self.leave.stop()
        if QApplication.mouseButtons() != Qt.MouseButton.NoButton:
            return
        if node == self.clicked:
            return
        self.clicked = ""
        self.pending = node
        if self.isVisible() and node == self.node:
            self.settle.stop()
            return
        self.settle.start(NEXT_MS if self.isVisible() else FIRST_MS)

    def settled(self) -> None:
        """The pointer rested on a node: the window shows it."""
        if self.pending:
            self.on_settle(self.pending)

    def show_settled(self, node: str) -> None:
        """Show a node the pointer rested on, the [Preview] too.

        Arguments:
        * `node` (`str`): The node's path.
        """
        self.show_node(node)
        if not self.isVisible():
            self.on_show()

    def show_node(self, node: str) -> None:
        """Show a node's page, or "No documentation present".

        Arguments:
        * `node` (`str`): The node's path.
        """
        self.node = node
        page: Path | None = self.page_of(node)
        if page is None or not page.is_file():
            # Its issues under the words (`T.d~8` #i09); a page shows
            # them at its top, as notes on the whole node.
            self.empty.setText("\n\n".join([NO_PAGE, *self.lines_of(node)]))
            self.setCurrentWidget(self.empty)
            return
        self.page.show_file(page)
        self.setCurrentWidget(self.page)

    def went_out(self) -> None:
        """The pointer left the tree's pane: the [Preview] goes in a
        moment, unless it comes back (#g88k)."""
        self.settle.stop()
        self.pending = ""
        if self.isVisible():
            self.leave.start()

    def left(self) -> None:
        """The moment is over: the [Preview] goes, unless the pointer is
        back over the tree or it."""
        if self.isVisible() and not self.inside():
            self.on_hide()

    def stop(self, clicked: str = "") -> None:
        """Hide at once (a click in the tree, a drag): the window gives
        the room back.

        Arguments:
        * `clicked` (`str`): The node clicked, not shown again until
          the pointer is on another (#h23); "" for none.
        """
        self.clicked = clicked
        self.settle.stop()
        self.leave.stop()
        self.pending = ""
        if self.isVisible():
            self.on_hide()


class LeaveWatcher(QObject):
    """Tells the [Preview] when the pointer leaves or enters the tree's
    pane, which holds the tree and the [Preview] both.

    Attributes:
    * `preview` (`TreePreview`):
      The [Preview] told.
    """

    def __init__(self, preview: TreePreview) -> None:
        """Watch for the [Preview].

        Arguments:
        * `preview` (`TreePreview`):
          The [Preview] to tell.
        """
        super().__init__(preview)
        self.preview: TreePreview = preview

    def eventFilter(  # pylint: disable=invalid-name
        self, watched: QObject, event: QEvent
    ) -> bool:
        """Pass on the pane's leaving and entering (Qt's override).

        Arguments:
        * `watched` (`QObject`):
          The pane.
        * `event` (`QEvent`):
          Its event.

        Returns:
        * (`bool`): False: the event goes on as usual.
        """
        match event.type():
            case QEvent.Type.Leave:
                self.preview.went_out()
            case QEvent.Type.Enter:
                self.preview.leave.stop()
            case _:
                pass
        return super().eventFilter(watched, event)
