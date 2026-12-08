"""The narration panel: a recording's steps, played (#S4, #499;
`T.d~8` #951, #D12).

A panel at the bottom of a window, never a pop-up: the steps' lines,
the next one picked out, its text, and [⏮ Start], [◀ Prev],
[▶ Play] / [■ Stop], [Next ▶], [End ⏭] and a speed slider.
[Next ▶] runs the next step's real call (a gesture goes through Qt's
events); [◀ Prev] undoes it.  A step with no text yet shows as
"Step N" (#c93b).  The user may use the window themselves at any
time.
"""

from __future__ import annotations

from collections.abc import Callable

from overlay_tree_gui.exposed.exposed import ExposedError
from overlay_tree_gui.exposed.steps import Player, Recording, Step
from overlay_tree_gui.packages import require

from .tutorial_mouse import MouseFigure

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QSlider,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# Milliseconds between steps while playing at speed 1.
PACE: int = 1500

# How long a drag glides at speed 1 (`T.d~8` #c98).
GLIDE_MS: int = 800

# The speeds the slider offers, and the one it starts at.
SPEEDS: tuple[float, ...] = (0.25, 0.5, 1.0, 2.0, 4.0)
NORMAL: int = SPEEDS.index(1.0)

# The buttons' labels.
START: str = "⏮ Start"
PREV: str = "◀ Prev"
PLAY: str = "▶ Play"
STOP: str = "■ Stop"
NEXT: str = "Next ▶"
END: str = "End ⏭"


def no_glide(_milliseconds: int) -> None:
    """Do nothing: a panel's `glide` until its tutorial's.

    Arguments:
    * `_milliseconds` (`int`): How long a drag would take (unused).
    """


# Its widgets and their state are its attributes, one each.
class NarrationPanel(QWidget):  # pylint: disable=too-many-instance-attributes
    """Shows a recording's steps and plays them.

    Attributes:
    * `player` (`Player`):
        Runs the steps.
    * `title` (`QLabel`):
        The recording's title, then any step's error.
    * `lines` (`QListWidget`):
        One row per step (its first line); the next to run is the
        current row.
    * `text` (`QTextBrowser`):
        The next step's Markdown (#520), shown as Markdown.
    * `first` (`QPushButton`):
        [⏮ Start]: undoes every step run, back to the start.
    * `backward` (`QPushButton`):
        [◀ Prev]: undoes the last step run.
    * `play` (`QPushButton`):
        [▶ Play] runs a step every `PACE` ms (over the speed);
        [■ Stop] stops it.
    * `forward` (`QPushButton`):
        [Next ▶]: runs the next step.
    * `last` (`QPushButton`):
        [End ⏭]: runs every step left.
    * `speed` (`QSlider`):
        How fast [▶ Play] goes, an index into `SPEEDS`.
    * `timer` (`QTimer`):
        Drives [▶ Play].
    * `mouse` (`MouseFigure`):
        The drawn mouse, lit by the gestures (#c98).
    * `glide` (`Callable[[int], None]`):
        Sets how long a drag takes, in milliseconds, from the speed
        (set by `tutorial.show_panel()`).
    * `running` (`bool`):
        True while a step runs, so that [▶ Play] never starts the
        next one inside it (a gliding drag waits).
    """

    def __init__(self, player: Player) -> None:
        """Make the panel, before the first step.

        Arguments:
        * `player` (`Player`):
            Runs the recording's steps.
        """
        # The title and a row for each step.
        super().__init__()
        self.player: Player = player
        self.title: QLabel = QLabel(player.recording.title)
        self.lines: QListWidget = QListWidget()
        index: int
        for index in range(len(player.recording.steps)):
            first: str = self.narration(index).partition("\n")[0]
            self.lines.addItem(f"{index + 1}. {first}")
        self.lines.setMaximumHeight(120)
        self.text: QTextBrowser = QTextBrowser()
        self.text.setMaximumHeight(140)

        # The buttons and the speed, under the lines.
        self.first: QPushButton = QPushButton(START)
        self.backward: QPushButton = QPushButton(PREV)
        self.play: QPushButton = QPushButton(PLAY)
        self.forward: QPushButton = QPushButton(NEXT)
        self.last: QPushButton = QPushButton(END)
        self.first.clicked.connect(self.to_start)
        self.backward.clicked.connect(self.step_backward)
        self.play.clicked.connect(self.toggle_play)
        self.forward.clicked.connect(self.step_forward)
        self.last.clicked.connect(self.to_end)
        self.timer: QTimer = QTimer(self)
        self.timer.timeout.connect(self.step_forward)
        self.mouse: MouseFigure = MouseFigure()
        self.glide: Callable[[int], None] = no_glide
        self.running: bool = False
        self.speed: QSlider = QSlider(Qt.Orientation.Horizontal)
        self.speed.setRange(0, len(SPEEDS) - 1)
        self.speed.setValue(NORMAL)
        self.speed.setMaximumWidth(120)
        self.speed.valueChanged.connect(self.set_pace)
        self.set_pace(NORMAL)
        buttons: QHBoxLayout = QHBoxLayout()
        button: QPushButton
        for button in (
            self.first,
            self.backward,
            self.play,
            self.forward,
            self.last,
        ):
            buttons.addWidget(button)
        buttons.addWidget(QLabel("Speed"))
        buttons.addWidget(self.speed)
        buttons.addStretch()
        buttons.addWidget(self.mouse)
        layout: QVBoxLayout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.title)
        layout.addWidget(self.lines)
        layout.addWidget(self.text)
        layout.addLayout(buttons)
        self.refresh()

    def narration(self, index: int) -> str:
        """Give a step's own text, "Step N" while it has none
        (#c93b).

        Arguments:
        * `index` (`int`):
            The step, from 0.

        Returns:
        * (`str`): its text.
        """
        own: str = self.player.recording.steps[index].narration
        return own or f"Step {index + 1}"

    def set_pace(self, value: int) -> None:
        """Set how fast [▶ Play] goes, from the slider.

        Arguments:
        * `value` (`int`):
            An index into `SPEEDS`.
        """
        speed: float = SPEEDS[value]
        self.timer.setInterval(round(PACE / speed))
        self.glide(round(GLIDE_MS / speed))
        self.speed.setToolTip(f"{speed:g}× speed")

    def refresh(self) -> None:
        """Pick out the next step and enable the buttons that apply."""
        steps: int = len(self.player.recording.steps)
        self.lines.setCurrentRow(min(self.player.done, steps - 1))
        self.text.setMarkdown(self.shown())
        if self.player.done >= steps:
            self.timer.stop()
        started: bool = self.player.done > 0
        left: bool = self.player.done < steps
        self.first.setEnabled(started)
        self.backward.setEnabled(started)
        self.forward.setEnabled(left)
        self.last.setEnabled(left)
        self.play.setText(STOP if self.timer.isActive() else PLAY)
        self.play.setEnabled(left)

    def shown(self) -> str:
        """Give the Markdown for the next step: its section and text,
        after the introduction before the first step.

        Returns:
        * (`str`): the Markdown.
        """
        recording: Recording = self.player.recording
        if self.player.done >= len(recording.steps):
            return "*The end.*"
        step: Step = recording.steps[self.player.done]
        parts: list[str] = [step.section, self.narration(self.player.done)]
        if self.player.done == 0:
            parts.insert(0, recording.intro)
        return "\n\n".join(part for part in parts if part)

    def run_next(self) -> bool:
        """Run the next step, showing any error in the title.

        Returns:
        * (`bool`): True when it ran.
        """
        self.running = True
        try:
            self.player.forward()
        except ExposedError as error:
            self.timer.stop()
            self.title.setText(f"Step {self.player.done + 1}: {error}")
            return False
        finally:
            self.running = False
        self.title.setText(self.player.recording.title)
        return True

    def step_forward(self) -> None:
        """Run the next step ([Next ▶], and each tick of [▶ Play]);
        nothing while one runs."""
        if self.running:
            return
        self.run_next()
        self.refresh()

    def to_end(self) -> None:
        """Run every step left ([End ⏭]), stopping at an error."""
        self.timer.stop()
        steps: int = len(self.player.recording.steps)
        while self.player.done < steps and self.run_next():
            pass
        self.refresh()

    def undo_one(self) -> bool:
        """Undo the last step run, showing any error in the title.

        Returns:
        * (`bool`): True when it was undone.
        """
        try:
            self.player.backward()
        except ExposedError as error:
            self.title.setText(str(error))
            return False
        return True

    def step_backward(self) -> None:
        """Undo the last step run ([◀ Prev])."""
        self.timer.stop()
        self.undo_one()
        self.refresh()

    def to_start(self) -> None:
        """Undo every step run ([⏮ Start])."""
        self.timer.stop()
        while self.player.done > 0 and self.undo_one():
            pass
        self.refresh()

    def toggle_play(self) -> None:
        """Start or stop running a step every interval."""
        if self.timer.isActive():
            self.timer.stop()
        else:
            self.timer.start()
        self.refresh()
