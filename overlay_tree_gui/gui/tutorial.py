"""Tutorials: a recording played in one of the application's views
(`T.g~6` #j80; `T.tawg~6.12`).

A `Tutorial` holds what every tutorial does: the steps' player, the
narration panel at the bottom with [Backward]/[Forward]/[Pause], the
drawn mouse and pointer, and a check of every step's state run
offscreen, as the tests do.  What is special to the view taught (an
outline editor, later an assembly editor) is given by a subclass:
the view, its handle over MCP, its undo depth and undo, its place,
and how fast its replayed drags glide.
"""

from __future__ import annotations

import abc

from ..exposed.steps import Player, Recording, View
from ..packages import require
from .narration import NarrationPanel
from .tutorial_mouse import MouseWatcher

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QSize  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QAbstractScrollArea,
    QApplication,
    QGraphicsView,
    QLayout,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The window size every replay sees (#498).
SIZE: tuple[int, int] = (1280, 800)


# Function `scale()`:
def scale(view: QAbstractScrollArea, recorded: tuple[int, int]) -> float:
    """Give the visible view's size over the recorded one (#c97).

    Arguments:
    * `view` (`QAbstractScrollArea`):
        The view, whose viewport is measured.
    * `recorded` (`tuple[int, int]`):
        The recording's viewport, width and height; `(0, 0)` when not
        known.

    Returns:
    * (`float`): the smaller of the two ratios; 1 when either size
      is not known.
    """
    width: int
    height: int
    width, height = recorded
    shown: QSize = view.viewport().size()
    if min(width, height, shown.width(), shown.height()) <= 0:
        return 1.0
    return min(shown.width() / width, shown.height() / height)


# Class `Tutorial`:
class Tutorial(abc.ABC):
    """A recording played in one view; a subclass gives the view's
    own parts (`view()`, `handles()`, `depth()`, `undo()`, `place()`,
    `fit()`, `glide()`).

    Attributes:
    * `widget` (`QWidget`): The widget holding the view, whose layout
      gets the narration panel.
    * `recording` (`Recording`): The steps.
    """

    def __init__(self, widget: QWidget, recording: Recording) -> None:
        """Hold the widget and the steps.

        Arguments:
        * `widget` (`QWidget`): The widget holding the view, open on
          the recording's start.
        * `recording` (`Recording`): The steps.
        """
        self.widget: QWidget = widget
        self.recording: Recording = recording

    @abc.abstractmethod
    def view(self) -> QGraphicsView:
        """Return the view the steps act on (the drawn mouse follows
        its gestures)."""

    @abc.abstractmethod
    def handles(self) -> dict[str, object]:
        """Return the handles the steps reach the view by, as over
        MCP (`{"editor": "editor-1"}`)."""

    @abc.abstractmethod
    def depth(self) -> int:
        """Return the view's undo depth."""

    @abc.abstractmethod
    def undo(self) -> None:
        """Undo the view's last change."""

    @abc.abstractmethod
    def place(self, shown: View) -> None:
        """Show the view at a step's recorded place (#566).

        Arguments:
        * `shown` (`View`): The place.
        """

    @abc.abstractmethod
    def fit(self, pixel_scale: float | None) -> None:
        """Scale the view to the recording's, then fit it (#c97).

        Arguments:
        * `pixel_scale` (`float | None`): The visible size over the
          recorded one (`scale()`); `None` keeps the view's own.
        """

    @abc.abstractmethod
    def glide(self, milliseconds: int) -> None:
        """Set how long the view's replayed drags take (#c98).

        Arguments:
        * `milliseconds` (`int`): The time.
        """

    def start(self) -> Player:
        """Make the player of the steps, before the first.

        Returns:
        * (`Player`): The player.
        """
        self.fit(scale(self.view(), self.recording.viewport))
        return Player(
            self.recording, self.handles(), self.depth, self.undo, self.place
        )

    def show_panel(self) -> None:
        """Put the narration panel at the bottom of the widget."""
        # Shown at once: added to a widget already on screen (`T.d~8`
        # #D12), it would stay hidden.
        layout: QLayout | None = self.widget.layout()
        if layout is None:
            return
        panel: NarrationPanel = NarrationPanel(self.start())
        layout.addWidget(panel)
        panel.show()

        # The drawn mouse and pointer follow each gesture, a drag
        # gliding as fast as the slider says (#c98).
        def replaying() -> bool:
            """Tell whether one of the panel's steps runs now."""
            return panel.running

        MouseWatcher(self.view(), panel.mouse, replaying)
        panel.glide = self.glide
        panel.set_pace(panel.speed.value())

    def mismatches(self) -> list[str]:
        """Run every step offscreen, checking each state.

        Returns:
        * (`list[str]`): a message per step whose state differs.
        """
        # Its window shown at the one size, as a user would first see
        # it (#593).
        self.widget.window().resize(*SIZE)
        self.widget.window().show()
        self.fit(None)
        QApplication.processEvents()
        return self.start().mismatches()
