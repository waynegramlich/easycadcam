"""The one message line of a panel holding tabs (`T.ge~4` #q61,
#o98b): always there, under the open tab's controls, so that nothing
jumps.  A problem (a refusal, an error) is red; resting on a button
shows what it does there, until the pointer leaves or a new message
comes.  Long lines are shortened in the middle, the whole line in the
tooltip (as the window's top line, `undo_bar.ShortLabel`).
"""

from ..overrides import override
from ..packages import require

require("PySide6")

# PySide6 only after `require()` puts it on the path.
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QEvent, QObject  # noqa: E402
from PySide6.QtWidgets import QWidget  # noqa: E402

from .theme import colors  # noqa: E402
from .undo_bar import ShortLabel  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The dynamic property holding a widget's hint.
HINT: str = "hint"


# Class `MessageLine`:
class MessageLine(ShortLabel):
    """The message line.

    Attributes:
    * `message` (`str`): The last message, in full.
    * `problem` (`bool`): Whether it is a problem (red).
    * `hint` (`str`): What the button under the pointer does; "" for
      none.
    * `watcher` (`HintWatcher`): Shows the hints of the widgets it
      watches.
    """

    def __init__(self) -> None:
        """Make an empty line, one text line tall even when empty."""
        super().__init__()
        self.message: str = ""
        self.problem: bool = False
        self.hint: str = ""
        self.watcher: HintWatcher = HintWatcher(self)
        self.setMinimumHeight(self.fontMetrics().height())

    # Method `MessageLine.say()`:
    def say(self, text: str, *, problem: bool = False) -> None:
        """Show a message, red when a problem; a hint shown gives way.

        Arguments:
        * `text` (`str`): The message.
        * `problem` (`bool`): Whether it is a problem.
        """
        self.message = text
        self.problem = problem
        self.hint = ""
        self.redraw()

    # Method `MessageLine.show_hint()`:
    def show_hint(self, hint: str) -> None:
        """Show what a button does, or, with "", the message again.

        Arguments:
        * `hint` (`str`): The hint.
        """
        self.hint = hint
        self.redraw()

    # Method `MessageLine.redraw()`:
    def redraw(self) -> None:
        """Show the hint, else the message, red when a problem."""
        red: bool = self.problem and not self.hint
        self.show_text(self.hint or self.message)
        self.setStyleSheet(f"color: {colors().problem}" if red else "")

    # Method `MessageLine.text()`:
    @override
    def text(self) -> str:
        """Return the message in full, whatever is shown (for `state`
        and the tests).

        Returns:
        * (`str`): The message.
        """
        return self.message

    # Method `MessageLine.displayed()`:
    def displayed(self) -> str:
        """Return the line as drawn: shortened, a hint or the message.

        Returns:
        * (`str`): The line.
        """
        return super().text()

    # Method `MessageLine.watch()`:
    def watch(self, widget: QWidget, hint: str) -> None:
        """Show a hint while the pointer rests on a widget.

        Arguments:
        * `widget` (`QWidget`): The widget (a button).
        * `hint` (`str`): What it does.
        """
        widget.setProperty(HINT, hint)
        widget.installEventFilter(self.watcher)


# Class `HintWatcher`:
class HintWatcher(QObject):
    """Shows a widget's hint on its line while the pointer is on it.

    Attributes:
    * `line` (`MessageLine`): The line.
    """

    def __init__(self, line: MessageLine) -> None:
        """Make the watcher.

        Arguments:
        * `line` (`MessageLine`): The line.
        """
        super().__init__(line)
        self.line: MessageLine = line

    # Method `HintWatcher.eventFilter()`:
    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Show the hint on entering, the message again on leaving
        (Qt's override); the event goes on.

        Arguments:
        * `watched` (`QObject`): The widget.
        * `event` (`QEvent`): Its event.

        Returns:
        * (`bool`): False: never taken.
        """
        kind: QEvent.Type = event.type()
        if kind == QEvent.Type.Enter:
            self.line.show_hint(str(watched.property(HINT) or ""))
        elif kind == QEvent.Type.Leave:
            self.line.show_hint("")
        return False
