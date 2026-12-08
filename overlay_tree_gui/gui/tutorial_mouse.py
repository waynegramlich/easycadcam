"""The mouse a played tutorial shows (`T.d~8` #c98, #951, #546).

Two things show what each replayed gesture does:

* `MouseFigure`, a drawing of a mouse that stays put in the
  narration panel: three rectangles for the left, middle and right
  buttons, the middle one being the wheel, with a small square above
  it marked "^^" and one below marked "vv".  A click lights its
  button briefly; a button held through a move stays lit until it is
  let go; rolling the wheel forward (up) lights the upper square and
  the middle button, backward the middle button and the lower square.
* `Pointer`, a triangle over the outline editor's drawing, which
  goes where each gesture is and lights while a button is held.

`MouseWatcher` feeds both from the editor's viewport.  It heeds only
the events that come while a step runs (Qt 6's `QTest` sends a
replay's through the window system, so they can not be told apart
otherwise), so the user's own mouse never lights them.
"""

from __future__ import annotations

from collections.abc import Callable
from enum import StrEnum

from ..gui.theme import colors
from ..overrides import override
from ..packages import require

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import (  # noqa: E402
    QEvent,
    QObject,
    QPointF,
    QRectF,
    Qt,
    QTimer,
)
from PySide6.QtGui import (  # noqa: E402
    QBrush,
    QColor,
    QFont,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPen,
    QPolygonF,
    QWheelEvent,
)
from PySide6.QtWidgets import (  # noqa: E402
    QGraphicsView,
    QSizePolicy,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# How long a click or a wheel roll stays lit, in milliseconds.
FLASH_MS: int = 350

# The pointer's corners, in pixels, its tip at the gesture's spot.
POINTER: tuple[tuple[float, float], ...] = ((1, 1), (1, 21), (14, 15))


class Part(StrEnum):
    """A part of the drawn mouse that lights.

    Attributes:
    * `LEFT`: The left button.
    * `MIDDLE`: The middle button, which is the wheel.
    * `RIGHT`: The right button.
    * `UP`: The square above the wheel ("^^"): rolled forward.
    * `DOWN`: The square below the wheel ("vv"): rolled backward.
    """

    LEFT = "left"
    MIDDLE = "middle"
    RIGHT = "right"
    UP = "up"
    DOWN = "down"


# Each Qt button's part.
BUTTONS: dict[Qt.MouseButton, Part] = {
    Qt.MouseButton.LeftButton: Part.LEFT,
    Qt.MouseButton.MiddleButton: Part.MIDDLE,
    Qt.MouseButton.RightButton: Part.RIGHT,
}


class MouseFigure(QWidget):
    """The drawn mouse; it never moves.

    Attributes:
    * `held` (`set[Part]`):
      The parts lit while held (a button pressed and not let go).
    * `flashed` (`set[Part]`):
      The parts lit for a moment (`FLASH_MS`).
    * `timer` (`QTimer`):
      Puts the flashed parts out; each flash starts it again, so
      that an earlier flash never cuts a later one short.
    """

    def __init__(self) -> None:
        """Make the mouse, nothing lit."""
        super().__init__()
        self.held: set[Part] = set()
        self.flashed: set[Part] = set()
        self.timer: QTimer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(FLASH_MS)
        self.timer.timeout.connect(self.unflash)
        self.setFixedSize(66, 96)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setToolTip("The mouse the tutorial uses")

    def lit(self) -> set[Part]:
        """Return the parts lit now.

        Returns:
        * (`set[Part]`): those held and those flashed.
        """
        return self.held | self.flashed

    def press(self, part: Part) -> None:
        """Light a part until `release()`.

        Arguments:
        * `part` (`Part`): The button pressed.
        """
        self.held.add(part)
        self.update()

    def release(self, part: Part) -> None:
        """Let a held part go, lit a moment longer.

        Arguments:
        * `part` (`Part`): The button let go.
        """
        self.held.discard(part)
        self.flash(part)

    def flash(self, *parts: Part) -> None:
        """Light parts for a moment.

        Arguments:
        * `parts` (`Part`): The parts.
        """
        self.flashed.update(parts)
        self.update()
        self.timer.start()

    def unflash(self) -> None:
        """Put out the parts flashed."""
        self.flashed.clear()
        self.update()

    def rects(self) -> dict[Part, QRectF]:
        """Return where each part is drawn.

        Returns:
        * (`dict[Part, QRectF]`): each part's rectangle.
        """
        return {
            Part.LEFT: QRectF(2, 2, 20, 40),
            Part.MIDDLE: QRectF(25, 14, 16, 16),
            Part.RIGHT: QRectF(44, 2, 20, 40),
            Part.UP: QRectF(27, 2, 12, 10),
            Part.DOWN: QRectF(27, 32, 12, 10),
        }

    @override
    def paintEvent(self, _event: QPaintEvent) -> None:
        """Draw the body and each part, lit or not (Qt's override).

        Arguments:
        * `_event` (`QPaintEvent`): The paint (unused).
        """
        painter: QPainter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        ink: QColor = QColor(colors().ink)
        painter.setPen(QPen(ink, 1.5))
        painter.setBrush(QBrush(QColor(colors().paper)))
        painter.drawRoundedRect(QRectF(1, 1, 64, 94), 14, 14)
        lit: set[Part] = self.lit()
        part: Part
        place: QRectF
        for part, place in self.rects().items():
            painter.setBrush(
                QBrush(
                    QColor(colors().handle if part in lit else colors().paper)
                )
            )
            painter.drawRect(place)
            if part in (Part.UP, Part.DOWN):
                mark: str = "^\n^" if part == Part.UP else "v\nv"
                font: QFont = painter.font()
                font.setPixelSize(5)
                painter.setFont(font)
                painter.drawText(place, Qt.AlignmentFlag.AlignCenter, mark)
        painter.end()


class Pointer(QWidget):
    """The tutorial's pointer: a triangle over the editor's view, its
    tip where the last gesture was, lit while a button is held.  The
    mouse passes through it, so that it is never what a click hits.

    Attributes:
    * `lit` (`bool`): True while a button is held.
    """

    def __init__(self, parent: QWidget) -> None:
        """Make the pointer over `parent`, hidden until a gesture.

        Arguments:
        * `parent` (`QWidget`): The view's viewport.
        """
        super().__init__(parent)
        self.lit: bool = False
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setFixedSize(16, 24)
        self.hide()

    def point_at(self, spot: QPointF) -> None:
        """Put the tip at a spot and show it.

        Arguments:
        * `spot` (`QPointF`): The spot, in the parent's pixels.
        """
        self.move(spot.toPoint())
        self.show()
        self.raise_()

    def light(self, lit: bool) -> None:
        """Colour the pointer lit or not.

        Arguments:
        * `lit` (`bool`): True while a button is held.
        """
        if lit != self.lit:
            self.lit = lit
            self.update()

    @override
    def paintEvent(self, _event: QPaintEvent) -> None:
        """Draw the triangle (Qt's override).

        Arguments:
        * `_event` (`QPaintEvent`): The paint (unused).
        """
        painter: QPainter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(colors().ink), 1.0))
        painter.setBrush(
            QBrush(QColor(colors().handle if self.lit else colors().paper))
        )
        painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in POINTER]))
        painter.end()


class MouseWatcher(QObject):
    """Lights the drawn mouse and moves the pointer from a view's
    mouse events while a step runs.

    Attributes:
    * `view` (`QGraphicsView`):
      The outline editor's view.
    * `figure` (`MouseFigure`):
      The drawn mouse.
    * `pointer` (`Pointer`):
      The pointer, over the view's viewport.
    * `replaying` (`Callable[[], bool]`):
      Tells whether a step runs now.
    """

    def __init__(
        self,
        view: QGraphicsView,
        figure: MouseFigure,
        replaying: Callable[[], bool],
    ) -> None:
        """Watch a view's viewport.

        Arguments:
        * `view` (`QGraphicsView`): The view.
        * `figure` (`MouseFigure`): The drawn mouse.
        * `replaying` (`Callable[[], bool]`): Tells whether a step
          runs now.
        """
        super().__init__(view)
        self.replaying: Callable[[], bool] = replaying
        self.view: QGraphicsView = view
        self.figure: MouseFigure = figure
        self.pointer: Pointer = Pointer(view.viewport())
        view.viewport().installEventFilter(self)

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Follow a replayed gesture; let every event through (Qt's
        override).

        Arguments:
        * `watched` (`QObject`): The viewport.
        * `event` (`QEvent`): The event.

        Returns:
        * (`bool`): False: nothing is taken.
        """
        if not self.replaying():
            return False
        kind: QEvent.Type = event.type()
        if isinstance(event, QMouseEvent) and kind in (
            QEvent.Type.MouseButtonPress,
            QEvent.Type.MouseButtonRelease,
            QEvent.Type.MouseMove,
        ):
            self.point_at(event.position())
            part: Part | None = BUTTONS.get(event.button())
            if kind == QEvent.Type.MouseButtonPress and part is not None:
                self.figure.press(part)
            elif kind == QEvent.Type.MouseButtonRelease and part is not None:
                self.figure.release(part)
            self.pointer.light(bool(self.figure.held))
        elif isinstance(event, QWheelEvent):
            self.point_at(event.position())
            forward: bool = event.angleDelta().y() > 0
            self.figure.flash(Part.UP if forward else Part.DOWN, Part.MIDDLE)
        return super().eventFilter(watched, event)

    def point_at(self, spot: QPointF) -> None:
        """Put the pointer at a viewport spot.

        Arguments:
        * `spot` (`QPointF`): The spot, in viewport pixels.
        """
        self.pointer.point_at(spot)
