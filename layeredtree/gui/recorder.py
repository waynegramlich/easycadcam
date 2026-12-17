"""Recording what a user does in one of the application's views
(#21, #496; `T.g~6` #j80).

`--record` writes the user's own gestures as the steps of a
recording, so a tutorial (or a bug report) is made by doing it: a
left click or drag in the view (`click`, `drag`; in a drawing
editor's view, a `gesture` grabbing a part by name and dropping it in
the drawing's units, `T.ge~4` #u38n), a button clicked (`button`).
Each step keeps the state after it, and the file is written after
every step, so nothing is lost if the program dies.
What is special to the view (its handle, its targets, its state,
its buttons) is given by a subclass.
"""

from __future__ import annotations

import dataclasses
import time
from functools import partial
from pathlib import Path

from ..drawing.geometry import Point
from ..exposed import exposed
from ..exposed.steps import (
    Recording,
    Step,
    View,
    recording_markdown,
)
from ..overrides import override
from ..packages import require
from ..speech import Microphone, Word, split, transcribe
from .editor_exposed import UNCHECKED, gesture_settled
from .geometry_editor import GeometryView, spot_text

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
import shiboken6  # noqa: E402
from PySide6.QtCore import (  # noqa: E402
    QCoreApplication,
    QEvent,
    QObject,
    QPoint,
    QPointF,
    QSize,
    Qt,
    QTimer,
)
from PySide6.QtGui import QMouseEvent  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QGraphicsView,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The events that start a gesture.
STARTS: frozenset[QEvent.Type] = frozenset(
    (QEvent.Type.MouseButtonPress, QEvent.Type.KeyPress)
)

# Places kept in a recorded point (drawing steps).
PLACES: int = 3


# Its widgets and their state are its attributes, one each.
class Recorder(QObject):  # pylint: disable=too-many-instance-attributes
    """Writes a view's gestures to a recording as they happen; a
    subclass gives the view's own parts (`register()`, `start_text()`,
    `view()`, `view_now()`, `target_at()`, `state()`,
    `watch_buttons()`, and `snapped()` when drops snap).

    Attributes:
    * `widget` (`QWidget`):
        The widget watched (an editor), holding the view.
    * `handle` (`str`):
        Its handle, for the state after each step.
    * `path` (`Path`):
        The `.steps.md` file written.
    * `title` (`str`):
        The recording's title.
    * `outline` (`str`):
        The file the view showed when recording started (the
        recording's start).
    * `steps` (`list[Step]`):
        The steps so far.
    * `port` (`QWidget`):
        The view's viewport, whose mouse is recorded.
    * `pressed` (`QPoint | None`):
        Where the left button went down in the viewport, while held.
    * `waiting` (`tuple[str, dict[str, object], float, View] | None`):
        The step whose gesture is being handled (its call, arguments,
        time and view), filed with its state when the next gesture starts
        or Qt is idle.
    * `microphone` (`Microphone | None`):
        The microphone being recorded, if any.
    * `started` (`float`):
        When recording started (`time.monotonic()`).
    * `began` (`float`):
        When the latest gesture began, in seconds from `started`
        (#522): a step's time, to match it with what was said.
    * `target` (`str`):
        What the held press is on (#550): `Vertex V3`, or
        `background (x, y)`.
    * `code` (`int | None`):
        That point's code, or `None` for the background.
    * `seen` (`View`):
        The view when the latest gesture began (#566), restored
        before its step is replayed.
    * `grabbing` (`tuple[str, Point, Point | None] | None`):
        In a drawing editor's view, what the held press grabs
        (`part_at()`), where the part is grabbed, and where it lay
        (`where_of()`); None for a subclass's own circle, or no press
        held.
    * `free` (`bool`):
        Shift was held during the gesture: not snapped, no grid.
    * `settling` (`tuple[str, Point | None, Point, Point | None] |
      None`):
        The waiting `gesture` step's part, drop, grab and place
        before, for `gesture_settled()` once Qt has settled.
    """

    # The argument the steps reach the widget by, and how a step's
    # placeholder names it ("the editor").
    HANDLE_ARGUMENT: str = "widget"
    HANDLE_WORDS: str = "the widget"

    def __init__(
        self,
        widget: QWidget,
        path: Path,
        title: str,
        *,
        speech: bool = False,
    ) -> None:
        """Start recording `widget` into `path` (written at once).

        Arguments:
        * `widget` (`QWidget`):
            The widget (an editor), as it is to start.
        * `path` (`Path`):
            The `.steps.md` file to write.
        * `title` (`str`):
            The recording's title.
        * `speech` (`bool`):
            True to record the microphone too (beside `path`, as a
            `.wav`), for `finish()` to turn into each step's draft.

        Raises:
        * `OSError`: when the microphone cannot be started.
        """
        # The widget by handle, as replays reach it.
        super().__init__(widget)
        self.widget: QWidget = widget
        self.handle: str = self.register()
        self.path: Path = path
        self.title: str = title
        self.outline: str = self.start_text()
        self.steps: list[Step] = []
        self.pressed: QPoint | None = None
        self.waiting: tuple[str, dict[str, object], float, View] | None = None
        self.seen: View = ()
        self.target: str = ""
        self.code: int | None = None
        self.grabbing: tuple[str, Point, Point | None] | None = None
        self.free: bool = False
        self.settling: tuple[str, Point | None, Point, Point | None] | None = (
            None
        )
        # The microphone and the steps share time 0 (#532).
        self.microphone: Microphone | None = (
            Microphone(path.with_suffix(".wav")) if speech else None
        )
        self.started: float = time.monotonic()
        self.began: float = 0.0

        # Every event (a new gesture files the last step), the view's
        # mouse and each button.
        self.port: QWidget = self.view().viewport()
        application: QCoreApplication | None = QApplication.instance()
        if application is not None:
            application.installEventFilter(self)
            widget.destroyed.connect(
                partial(application.removeEventFilter, self)
            )
        self.watch_buttons()
        self.write()

    def register(self) -> str:
        """Register the widget for MCP; return its handle."""
        raise NotImplementedError

    def start_text(self) -> str:
        """Return the file the view shows now: the recording's start."""
        raise NotImplementedError

    def view(self) -> QGraphicsView:
        """Return the view whose mouse is recorded."""
        raise NotImplementedError

    def view_now(self) -> View:
        """Return the view's place now (#566)."""
        raise NotImplementedError

    def target_at(
        self, x: float, y: float, skip: int | None = None
    ) -> tuple[str, int | None]:
        """Name what is at a point of the view (#550).

        Arguments:
        * `x` (`float`): The point's X, in the view's scene.
        * `y` (`float`): Its Y.
        * `skip` (`int | None`): A thing never named (the one dragged).

        Returns:
        * (`tuple[str, int | None]`): Its name (`Vertex V3`, or
          `background (x, y)`) and its code (`None`: the background).
        """
        raise NotImplementedError

    def state(self) -> str:
        """Return the state after a step, as its replay checks it."""
        raise NotImplementedError

    def watch_buttons(self) -> None:
        """Connect the widget's buttons to steps: `self.later("button",
        {"word": WORD})`; none by default."""

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """File the waiting step as a new gesture starts; turn the
        drawing's left button press and release into a step.

        Arguments:
        * `watched` (`QObject`):
            Whatever the event is for.
        * `event` (`QEvent`):
            The event, which the view still gets.

        Returns:
        * (`bool`): False: nothing is taken from the view.
        """
        # Nothing once Qt has deleted the view.
        # (`shiboken6` is compiled: pylint cannot see its members.)
        if not shiboken6.isValid(self.port):  # pylint: disable=no-member
            return False

        # A new gesture starts after the last one was handled whole.
        if event.type() in STARTS:
            self.file()
            self.began = time.monotonic() - self.started
            self.seen = self.view_now()

        # A press is held until its release says click or drag.
        if (
            watched is self.port
            and isinstance(event, QMouseEvent)
            and event.button() == Qt.MouseButton.LeftButton
        ):
            at: QPoint = event.position().toPoint()
            view: QGraphicsView = self.view()
            if isinstance(view, GeometryView) and self.gesture_event(
                view, event, at
            ):
                pass
            elif event.type() == QEvent.Type.MouseButtonPress:
                # Named before the press can move or renumber it.
                self.pressed = at
                x: float
                y: float
                x, y = self.scene(at)
                self.target, self.code = self.target_at(x, y)
            elif (
                event.type() == QEvent.Type.MouseButtonRelease
                and self.pressed is not None
            ):
                start: QPoint = self.pressed
                self.pressed = None
                moved: int = (at - start).manhattanLength()
                if moved <= QApplication.startDragDistance():
                    self.later("click", {"target": self.target})
                else:
                    # The drop names another point, never the one
                    # dragged there.
                    to_x: float
                    to_y: float
                    to_x, to_y = self.scene(at)
                    to: str = self.target_at(to_x, to_y, skip=self.code)[0]
                    self.later(
                        "drag",
                        {
                            "target": self.target,
                            "to": to.removeprefix("background "),
                        },
                    )
        return super().eventFilter(watched, event)

    def gesture_event(
        self, view: GeometryView, event: QMouseEvent, at: QPoint
    ) -> bool:
        """Turn a drawing editor's press and release into a `gesture`
        step (`T.ge~4` #u38n), as the GUI recorder does
        (`recorded_actions`): the part pressed, by name, dropped in
        the drawing's units, at any zoom; empty space dragged pans,
        which the next step's view (`seen`) keeps.

        Arguments:
        * `view` (`GeometryView`): The drawing.
        * `event` (`QMouseEvent`): The left button's press or release.
        * `at` (`QPoint`): Where, in the viewport.

        Returns:
        * (`bool`): False when the press grabs nothing named (a
          subclass's own circle): a `click` or `drag` step then.
        """
        # A press names what it grabs, before it can move.
        x: float
        y: float
        x, y = self.scene(at)
        shift: bool = bool(
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        )
        if event.type() == QEvent.Type.MouseButtonPress:
            self.pressed = at
            self.free = shift
            part: str = view.part_at((x, y))
            grab: Point | None = view.part_point(part)
            if grab is None:
                self.grabbing = None
                return False
            self.grabbing = (part, grab, view.where_of(part))
            return True
        if self.grabbing is None:
            return False
        if (
            event.type() != QEvent.Type.MouseButtonRelease
            or self.pressed is None
        ):
            return True

        # A click, a drag of a part, or a pan (no step).
        self.free = self.free or shift
        before: Point | None
        part, grab, before = self.grabbing
        self.grabbing = None
        moved: bool = (
            at - self.pressed
        ).manhattanLength() > QApplication.startDragDistance()
        self.pressed = None
        if moved and part.startswith("Empty"):
            return True
        # Where it is dropped, `gesture_settled()` giving it exactly.
        drop: Point | None = (x, y) if moved else None
        snapped: bool = view.snap_on and not self.free
        grid: str = f"{view.step():g}" if snapped else ""
        self.later(
            "gesture",
            {
                "grab": part,
                "drop": "" if drop is None else spot_text(drop),
                "grid": grid,
                "bound": UNCHECKED,
                "lands": UNCHECKED,
            },
        )
        self.settling = (part, drop, grab, before)
        return True

    def scene(self, pixel: QPoint) -> tuple[float, float]:
        """Give the scene point under a viewport pixel.

        Arguments:
        * `pixel` (`QPoint`):
            The pixel.

        Returns:
        * (`tuple[float, float]`): the point, to `PLACES` places.
        """
        point: QPointF = self.view().mapToScene(pixel)
        return round(point.x(), PLACES), round(point.y(), PLACES)

    def later(self, call: str, arguments: dict[str, object]) -> None:
        """Add a step once Qt has finished handling its gesture: when
        the next gesture starts, or Qt is idle, whichever is first.

        Arguments:
        * `call` (`str`):
            The exposed function that replays it.
        * `arguments` (`dict[str, object]`):
            Its arguments, but for the widget's handle.
        """
        self.file()
        self.waiting = (call, dict(arguments), self.began, self.seen)
        QTimer.singleShot(0, self.file)

    def file(self) -> None:
        """Add the waiting step, if any, with the state now, and write
        the file."""
        if self.waiting is not None:
            call: str
            arguments: dict[str, object]
            began: float
            seen: View
            call, arguments, began, seen = self.waiting
            self.waiting = None
            arguments = self.snapped(call, arguments)

            # A gesture's drop, binding and place once Qt has settled.
            view: QGraphicsView = self.view()
            if (
                call == "gesture"
                and self.settling is not None
                and isinstance(view, GeometryView)
            ):
                part: str
                drop: Point | None
                grab: Point
                before: Point | None
                part, drop, grab, before = self.settling
                arguments = {
                    **arguments,
                    **gesture_settled(view, part, drop, grab, before),
                }
            state: str = self.state()
            # A placeholder for the person to rewrite (#520).
            placeholder: str = self.placeholder(call, arguments)
            self.steps.append(
                Step(call, arguments, placeholder, state, "", began, seen)
            )
            self.write()

    def placeholder(self, call: str, arguments: dict[str, object]) -> str:
        """Give a step's draft narration, for the person to rewrite
        (#520): a gesture's as the click or drag it is.

        Arguments:
        * `call` (`str`):
            The step's exposed function.
        * `arguments` (`dict[str, object]`):
            Its arguments, but for the widget's handle.

        Returns:
        * (`str`): The draft (`Drag Corner V3 to (1, 6) in the
          editor.`).
        """
        # A gesture reads as what the person did.
        if call == "gesture":
            drop: object = arguments.get("drop")
            grab: object = arguments.get("grab")
            call, arguments = (
                ("drag", {"target": grab, "to": drop})
                if drop
                else ("click", {"target": grab})
            )
        return exposed.narration(
            call, {**arguments, self.HANDLE_ARGUMENT: self.HANDLE_WORDS}
        )

    def snapped(
        self, _call: str, arguments: dict[str, object]
    ) -> dict[str, object]:
        """Give a step's arguments as they are once Qt has handled its
        gesture (a drop that snapped, #550); unchanged by default.

        Arguments:
        * `_call` (`str`):
            The step's exposed function.
        * `arguments` (`dict[str, object]`):
            Its arguments.

        Returns:
        * (`dict[str, object]`): them.
        """
        return arguments

    def finish(self) -> str:
        """Stop the microphone, if any, and give each step the words
        spoken since the step before it as its draft (#532).

        Returns:
        * (`str`): what was done, for the person.
        """
        # A step with nothing said keeps its placeholder.
        self.file()
        if self.microphone is None:
            return f"Recorded {len(self.steps)} steps into {self.path}"
        self.microphone.stop()
        sound: Path = self.microphone.path
        words: list[Word] = transcribe(sound)
        texts: list[str] = split(words, [step.time for step in self.steps])
        index: int
        text: str
        for index, text in enumerate(texts):
            if text:
                self.steps[index] = dataclasses.replace(
                    self.steps[index], narration=text
                )
        self.write()
        return (
            f"Recorded {len(self.steps)} steps and {len(words)} words "
            f"into {self.path} (the sound is in {sound.name})"
        )

    def write(self) -> None:
        """Write the recording as it is now."""
        # The view's size, so that a replay may scale to it (#c97).
        size: QSize = self.view().viewport().size()
        recording: Recording = Recording(
            self.title,
            "",
            self.outline,
            tuple(self.steps),
            viewport=(size.width(), size.height()),
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            recording_markdown(recording), encoding="utf-8", newline="\n"
        )
