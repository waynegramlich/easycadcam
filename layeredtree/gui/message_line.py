"""The one message line of a panel holding tabs (`T.ge~4` #q61,
#o98b): always there, under the open tab's controls, so that nothing
jumps.  A problem (a refusal, an error) is red; the hover text of what
the pointer rests on shows there (`hover_text.py`, `T.d~3` #w02), until
a new message comes: once the pointer leaves, a problem it covered
comes back, else it stays, dimmed (#w04).  Long lines are shortened in
the middle, the whole line in the line's own pop-up.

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
from PySide6.QtCore import QTimer  # noqa: E402
from PySide6.QtGui import QColor, QPalette  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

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

# The share of its contrast a hover text keeps once the pointer has
# left what it is about (`T.d~3` #w04).
DIMMED: float = 0.5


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
# One attribute per thing said of the message and of the hover text.
class MessageLine(ShortLabel):  # pylint: disable=too-many-instance-attributes
    """The message line.

    Attributes:
    * `message` (`str`): The last message, in full.
    * `problem` (`bool`): Whether it is a problem (red).
    * `hint` (`str`): The hover text shown, or left there dimmed; ""
      for none.
    * `resting` (`bool`): Whether the pointer is still on what `hint`
      is about.
    * `refused` (`bool`): Whether `hint` is why a drop here would be
      refused (red).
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
        self.resting: bool = False
        self.refused: bool = False
        self.clock: Callable[[], float] = time.monotonic
        self.since: float = 0.0
        self.fader: QTimer = QTimer(self)
        self.fader.setInterval(FADE_TICK_MS)
        self.fader.timeout.connect(self.redraw)
        self.setMinimumHeight(self.fontMetrics().height())

    # Method `MessageLine.say()`:
    def say(self, text: str, *, problem: bool = False) -> None:
        """Show a message, red when a problem; a hover text shown gives
        way to a new one.  The same one said again changes nothing (a
        redraw says it again): a problem keeps its age, a hover text
        stays.

        Arguments:
        * `text` (`str`): The message.
        * `problem` (`bool`): Whether it is a problem.
        """
        if (text, problem) != (self.message, self.problem):
            self.since = self.clock()
            self.hint = ""
        self.message = text
        self.problem = problem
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
    def show_hint(self, hint: str, *, refused: bool = False) -> None:
        """Show the hover text of what the pointer is on, or, with "",
        the message again.

        Arguments:
        * `hint` (`str`): The text.
        * `refused` (`bool`): Whether it is why a drop here would be
          refused (red).
        """
        self.hint = hint
        self.resting = bool(hint)
        self.refused = refused
        self.redraw()

    # Method `MessageLine.leave_hint()`:
    def leave_hint(self) -> None:
        """The pointer left what the hover text is about: a problem
        comes back; else the text stays, dimmed (`T.d~3` #w04)."""
        self.resting = False
        if self.problem or self.refused:
            self.hint = ""
        self.redraw()

    # Method `MessageLine.redraw()`:
    def redraw(self) -> None:
        """Show the hover text, dimmed once the pointer left, else the
        message, red when a problem, faded by its age."""
        # All on one line; as written in the pop-up.
        text: str = self.hint or self.message
        self.show_text(" ".join(text.split()))
        self.setToolTip(text)
        if self.hint or not self.problem:
            self.setStyleSheet(self.hint_style())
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

    # Method `MessageLine.hint_style()`:
    def hint_style(self) -> str:
        """Return the style of a hover text, or of a plain message.

        Returns:
        * (`str`): Red for a refusal, dimmed once the pointer left,
          else "" (the GUI's own).
        """
        if self.hint and self.refused:
            return f"color: {colors().problem}"
        if not self.hint or self.resting:
            return ""
        dimmed: QColor = faded(
            QApplication.palette().color(QPalette.ColorRole.WindowText),
            self.palette().color(QPalette.ColorRole.Window),
            DIMMED,
        )
        return f"color: {dimmed.name()}"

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

    # Method `MessageLine.shortened()`:
    def shortened(self) -> bool:
        """Tell whether some of what is shown does not fit the line.

        Returns:
        * (`bool`): True when its pop-up shows more than the line.
        """
        return self.displayed() != self.toolTip()

    # Method `MessageLine.watch()`:
    def watch(self, widget: QWidget, hint: str) -> None:
        """Show a hint while the pointer rests on a widget
        (`hover_text.py`).

        Arguments:
        * `widget` (`QWidget`): The widget (a button).
        * `hint` (`str`): What it does.
        """
        widget.setProperty(HINT, hint)
