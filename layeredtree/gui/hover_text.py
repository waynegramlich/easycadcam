"""Hover text: what shows while the pointer is parked on something, on
the message line instead of in a pop-up over what the user is looking
at (`T.d~3` #w02-#w05).

One watcher on the whole application takes each tooltip Qt is about
to show (after its usual wait, so that a pointer passing over things
changes nothing, #w02a) and puts its text on a message line: the
drawing editor's own in a drawing editor, else the window's top line
(#w05).  Once the pointer is off that thing, an error the text covered
comes back; without one, the text stays, dimmed (#w04).

The one pop-up left is the message line's own, with a message too long
for it, whole (#w02).  A widget with no message line above it (a form
in a window of its own) keeps its pop-ups too.

A widget whose hover text depends on the place in it, but that is not
a list, a table, a drawing or a menu, has a method `hover_text(QPoint)
-> str` on its scroll area (`doc_viewer.DocBrowser`).
"""

from collections.abc import Callable
from typing import cast

from ..overrides import override
from ..packages import require

require("PySide6")

# PySide6 only after `require()` puts it on the path.
# pylint: disable=wrong-import-position,wrong-import-order
import shiboken6  # noqa: E402
from PySide6.QtCore import QEvent, QObject, QPoint, Qt, QTimer  # noqa: E402
from PySide6.QtGui import QHelpEvent, QMouseEvent  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QAbstractItemView,
    QAbstractScrollArea,
    QApplication,
    QGraphicsView,
    QHeaderView,
    QMenu,
    QWidget,
)

from .message_line import HINT, MessageLine  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The attributes a message line is found by, nearest first: a drawing
# editor's, then a window's.
LINES: tuple[str, ...] = ("status", "message_label")


# Function `line_of()`:
def line_of(widget: QWidget | None) -> MessageLine | None:
    """Return the message line a widget's hover text goes to.

    Arguments:
    * `widget` (`QWidget | None`): The widget.

    Returns:
    * (`MessageLine | None`): The nearest one above it; `None` for
      none.
    """
    while widget is not None:
        name: str
        for name in LINES:
            line: object = getattr(widget, name, None)
            if isinstance(line, MessageLine):
                return line
        widget = widget.parentWidget()
    return None


# Function `item_text()`:
def item_text(view: QAbstractItemView, at: QPoint) -> str:
    """Return the hover text of a list's, table's or tree's item, or
    of its header's section.

    Arguments:
    * `view` (`QAbstractItemView`): The view.
    * `at` (`QPoint`): The point, in its viewport.

    Returns:
    * (`str`): The text; "" for none.
    """
    role: Qt.ItemDataRole = Qt.ItemDataRole.ToolTipRole
    if isinstance(view, QHeaderView):
        section: int = view.logicalIndexAt(at)
        if section < 0 or view.model() is None:
            return ""
        return str(
            view.model().headerData(section, view.orientation(), role) or ""
        )
    return str(view.indexAt(at).data(role) or "")


# Function `place_text()`:
def place_text(widget: QWidget, at: QPoint) -> str:
    """Return the hover text of what is at a place in a widget that
    holds many things.

    Arguments:
    * `widget` (`QWidget`): The widget: a menu, or a scroll area's
      viewport.
    * `at` (`QPoint`): The point in it.

    Returns:
    * (`str`): The text; "" for none.
    """
    if isinstance(widget, QMenu):
        action: object = widget.actionAt(at)
        shown: bool = action is not None and widget.toolTipsVisible()
        return widget.actionAt(at).toolTip() if shown else ""
    area: QWidget | None = widget.parentWidget()
    if not isinstance(area, QAbstractScrollArea) or (
        area.viewport() is not widget
    ):
        return ""
    if isinstance(area, QAbstractItemView):
        return item_text(area, at)
    if isinstance(area, QGraphicsView):
        return next(
            (item.toolTip() for item in area.items(at) if item.toolTip()), ""
        )
    asked: object = getattr(area, "hover_text", None)
    if callable(asked):
        return cast(Callable[[QPoint], str], asked)(at)
    return ""


# Function `own_text()`:
def own_text(widget: QWidget) -> str:
    """Return a widget's own hover text: its tooltip, with what its
    button does (`MessageLine.watch()`); why it is greyed first.

    Arguments:
    * `widget` (`QWidget`): The widget.

    Returns:
    * (`str`): The text; "" for none.
    """
    tip: str = widget.toolTip()
    does: str = str(widget.property(HINT) or "")
    if not does:
        return tip
    # A tool button's tooltip is its own label until one is set.
    if not tip or f"[{tip}]" in does or widget.isEnabled():
        return does
    return f"{tip}  {does}"


# Function `text_at()`:
def text_at(widget: QWidget, at: QPoint) -> str:
    """Return the hover text at a point: the thing's there, else the
    widget's, else that of the nearest widget holding it.

    Arguments:
    * `widget` (`QWidget`): The widget under the pointer.
    * `at` (`QPoint`): The point in it.

    Returns:
    * (`str`): The text; "" for none.
    """
    place: QWidget | None = widget
    while place is not None:
        found: str = place_text(place, at) or own_text(place)
        if found or place.isWindow():
            return found
        at = place.mapToParent(at)
        place = place.parentWidget()
    return ""


# Function `alive()`:
def alive(line: MessageLine) -> bool:
    """Tell whether Qt still has a message line (its window, or its
    editor's tab, may have closed).

    Arguments:
    * `line` (`MessageLine`): The line.

    Returns:
    * (`bool`): False once it is deleted.
    """
    # (`shiboken6` is compiled: pylint cannot see its members.)
    return bool(shiboken6.isValid(line))  # pylint: disable=no-member


# Class `HoverWatcher`:
class HoverWatcher(QObject):
    """Puts hover text on the message lines.

    Attributes:
    * `asked` (`QWidget | None`): The widget a tooltip was just asked
      for: Qt asks those holding it next, which are not answered.
    * `line` (`MessageLine | None`): The line showing the hover text
      of what the pointer is on; `None` while it shows none.
    """

    def __init__(self) -> None:
        """Make a watcher showing nothing."""
        super().__init__()
        self.asked: QWidget | None = None
        self.line: MessageLine | None = None

    # Method `HoverWatcher.eventFilter()`:
    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Take a tooltip; see the pointer leave what has one (Qt's
        override).

        Arguments:
        * `watched` (`QObject`): What the event is for.
        * `event` (`QEvent`): The event.

        Returns:
        * (`bool`): True when a tooltip was taken.
        """
        kind: QEvent.Type = event.type()
        if kind == QEvent.Type.ToolTip:
            return (
                isinstance(watched, QWidget)
                and isinstance(event, QHelpEvent)
                and self.take(watched, event)
            )
        if self.line is not None:
            if kind == QEvent.Type.MouseMove:
                if isinstance(watched, QWidget) and isinstance(
                    event, QMouseEvent
                ):
                    self.moved(watched, event.position().toPoint())
            elif kind in (QEvent.Type.Leave, QEvent.Type.WindowDeactivate):
                self.left()
        return False

    # Method `HoverWatcher.take()`:
    def take(self, widget: QWidget, event: QHelpEvent) -> bool:
        """Show a tooltip's text on its message line.

        Arguments:
        * `widget` (`QWidget`): The widget the tooltip is asked for.
        * `event` (`QHelpEvent`): Qt's question.

        Returns:
        * (`bool`): True when it was taken; False leaves it to Qt.
        """
        # A message line shows its own whole message, in a pop-up.
        if isinstance(widget, MessageLine):
            return not widget.shortened()
        line: MessageLine | None = line_of(widget)
        if line is None:
            return False

        # Ignored, so that Qt waits as long before the next one; it
        # then asks each widget holding this one, already looked at.
        event.ignore()
        if self.asked is not None and widget.isAncestorOf(self.asked):
            return True
        self.asked = widget
        QTimer.singleShot(0, self, self.forget)
        text: str = text_at(widget, event.pos())
        if not text:
            self.left()
            return True
        if self.line is not line:
            self.left()
        self.line = line
        line.show_hint(text)
        return True

    # Method `HoverWatcher.forget()`:
    def forget(self) -> None:
        """Qt has asked every widget: the next question is new."""
        self.asked = None

    # Method `HoverWatcher.moved()`:
    def moved(self, widget: QWidget, at: QPoint) -> None:
        """See whether the pointer is still on the same thing.

        Arguments:
        * `widget` (`QWidget`): The widget the pointer is on.
        * `at` (`QPoint`): Where in it.
        """
        if self.line is not None and text_at(widget, at) != self.line.hint:
            self.left()

    # Method `HoverWatcher.left()`:
    def left(self) -> None:
        """The pointer is off what had the hover text."""
        line: MessageLine | None = self.line
        self.line = None
        if line is not None and alive(line):
            line.leave_hint()


# The one watcher, once installed.
WATCHERS: list[HoverWatcher] = []


# Function `watch()`:
def watch() -> None:
    """Install the watcher on the application, once."""
    application: object = QApplication.instance()
    if not WATCHERS and isinstance(application, QApplication):
        watcher: HoverWatcher = HoverWatcher()
        application.installEventFilter(watcher)
        WATCHERS.append(watcher)
