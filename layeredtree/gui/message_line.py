"""The one message line of a panel holding tabs (`T.ge~4` #q61,
#o98b): always there, under the open tab's controls, so that nothing
jumps.  A problem (a refusal, an error) is red; resting on a button
shows what it does there, until the pointer leaves or a new message
comes.  Long lines are shortened in the middle, the whole line in the
tooltip (as the window's top line, `undo_bar.ShortLabel`).

A problem goes at the next action that works (`clear_problem()`, the
caller's to call); else it fades from `FADE_START` seconds on, to
`FADE_LEAST` of its contrast at `FADE_END` (#q78).
"""

import time
from collections.abc import Callable

from ..overrides import override
from ..packages import require

require("PySide6")

# PySide6 only after `require()` puts it on the path.
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QEvent, QObject, QTimer  # noqa: E402
from PySide6.QtGui import QColor, QPalette  # noqa: E402
from PySide6.QtWidgets import QWidget  # noqa: E402

from .theme import colors  # noqa: E402
from .undo_bar import ShortLabel  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The dynamic property holding a widget's hint.
HINT: str = "hint"

# A problem's fading (`T.ge~4` #q78): from `FADE_START` seconds after
# it is said to `FADE_END`, down to `FADE_LEAST` of its contrast with
# the background, redrawn every `FADE_TICK_MS`.
FADE_START: float = 60.0
FADE_END: float = 120.0
FADE_LEAST: float = 0.25
FADE_TICK_MS: int = 2000


# Function `faded()`:
def faded(colour: QColor, background: QColor, contrast: float) -> QColor:
    """Return a colour blended toward a background, keeping a share
    of its contrast.

    Arguments:
    * `colour` (`QColor`): The colour.
    * `background` (`QColor`): The background.
    * `contrast` (`float`): The share kept, 0 to 1.

    Returns:
    * (`QColor`): The blend.
    """
    return QColor(
        round(background.red() + (colour.red() - background.red()) * contrast),
        round(
            background.green()
            + (colour.green() - background.green()) * contrast
        ),
        round(
            background.blue() + (colour.blue() - background.blue()) * contrast
        ),
    )


# Function `contrast_at()`:
def contrast_at(age: float) -> float:
    """Return the share of its contrast a problem keeps at an age.

    Arguments:
    * `age` (`float`): Seconds since it was said.

    Returns:
    * (`float`): 1 until `FADE_START`, down to `FADE_LEAST` at
      `FADE_END`, then that.
    """
    part: float = min(max((age - FADE_START) / (FADE_END - FADE_START), 0), 1)
    return 1.0 - (1.0 - FADE_LEAST) * part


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
    * `clock` (`Callable[[], float]`): The time in seconds
      (`time.monotonic`; a test's own).
    * `since` (`float`): When the problem shown was said.
    * `fader` (`QTimer`): Redraws a problem as it fades.
    """

    def __init__(self) -> None:
        """Make an empty line, one text line tall even when empty."""
        super().__init__()
        self.message: str = ""
        self.problem: bool = False
        self.hint: str = ""
        self.watcher: HintWatcher = HintWatcher(self)
        self.clock: Callable[[], float] = time.monotonic
        self.since: float = 0.0
        self.fader: QTimer = QTimer(self)
        self.fader.setInterval(FADE_TICK_MS)
        self.fader.timeout.connect(self.redraw)
        self.setMinimumHeight(self.fontMetrics().height())

    # Method `MessageLine.say()`:
    def say(self, text: str, *, problem: bool = False) -> None:
        """Show a message, red when a problem; a hint shown gives way.
        The same problem said again keeps its age, so that a redraw
        does not make it new.

        Arguments:
        * `text` (`str`): The message.
        * `problem` (`bool`): Whether it is a problem.
        """
        if (text, problem) != (self.message, self.problem):
            self.since = self.clock()
        self.message = text
        self.problem = problem
        self.hint = ""
        if problem:
            self.fader.start()
        else:
            self.fader.stop()
        self.redraw()

    # Method `MessageLine.clear_problem()`:
    def clear_problem(self) -> None:
        """An action worked: a problem shown goes."""
        if self.problem:
            self.say("")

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
        """Show the hint, else the message, red when a problem, faded
        by its age."""
        red: bool = self.problem and not self.hint
        self.show_text(self.hint or self.message)
        if not red:
            self.setStyleSheet("")
            return
        age: float = self.clock() - self.since
        if age >= FADE_END:
            self.fader.stop()
        colour: QColor = faded(
            QColor(colors().problem),
            self.palette().color(QPalette.ColorRole.Window),
            contrast_at(age),
        )
        self.setStyleSheet(f"color: {colour.name()}")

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
