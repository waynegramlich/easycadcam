"""Every drawing editor's functions reached over MCP (`T.ge~4` #m72):
the diagram editor's and the application's (`easycadcam`'s outline
editor) under one set of names, `editors`, `state`, `click`, `drag`,
`gesture`, `button` and `label`.

Importing this module registers them (the GUI's `window_exposed`
does).  Every one runs on Qt's main thread and names an editor by its
handle (`"GeometryEditor 1"`, `"CADEditor 1"`).  Gestures go through
Qt's own events (`QTest`), so what they hit is tested too, at targets
each editor reads itself (`GeometryEditor.exposed_point()`): `(x, y)`
in the drawing's own steps, and whatever a subclass names (`Vertex
V2`).
"""

from __future__ import annotations

# `require()` must run between `layeredtree.packages` and its Qt
# modules, which splits the package's imports (C0412).
# pylint: disable=ungrouped-imports
import math
import typing
import weakref
from collections.abc import Callable
from pathlib import Path

from ..exposed import exposed
from ..exposed.exposed import ExposedError
from ..exposed.handles import Handles
from ..packages import require
from . import gui_recorder
from .geometry_editor import (
    MADE,
    OPEN,
    GeometryEditor,
    GeometryView,
    read_spot,
    spot_text,
)
from .gui_recorder import Call
from .mode_tabs import ModeTabs

# pylint: disable=wrong-import-position,wrong-import-order
require("PySide6")
import shiboken6  # noqa: E402
from PySide6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtGui import QWheelEvent  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QToolButton,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The session's handles (reset when a replay starts).
HANDLES: Handles = Handles()

# The open editors an application adds (a tool's panel, a tutorial, a
# test); the diagram editors are in `geometry_editor.OPEN`.
EDITORS: weakref.WeakSet[object] = weakref.WeakSet()

# How many moves a gliding drag makes (`GeometryView.glide_ms`).
GLIDE_STEPS: int = 20

# Every editor named as it is made, in order (`T.ge~4` #u34).
MADE.append(HANDLES.handle)

# What gives a drawing's file its tree path (`T.ge~4` #u38h,
# `tree_paths`), "" when none: the GUI's window calls add theirs.
TREE_PATHS: list[Callable[[Path], str]] = []

# A mouse event's kinds, as `editor_mouse` takes them.
MOUSE_KINDS: tuple[str, ...] = ("press", "move", "release")


@exposed.reads
def editors() -> list[str]:
    """List the open drawing editors."""
    return sorted(editor_name(editor) for editor in live_editors())


def live_editors() -> list[GeometryEditor]:
    """Give the open drawing editors, without those Qt has deleted
    while Python still holds them (`T.mi~2` #S2).

    Returns:
    * (`list[GeometryEditor]`): the editors, in the order of their
      handles.
    """
    return sorted(
        (
            typing.cast("GeometryEditor", editor)
            for editor in {*OPEN, *EDITORS}
            # pylint: disable-next=no-member
            if not isinstance(editor, QWidget) or shiboken6.isValid(editor)
        ),
        key=HANDLES.handle,
    )


def editor_name(editor: object) -> str:
    """Give an editor's name in calls and recordings: its file's tree
    path (`T.ge~4` #u38h, `/(gui_guide)/using/_diagrams/x.diagram.toml`),
    the same on every machine; else its handle.

    Arguments:
    * `editor` (`object`):
        The editor (a `GeometryEditor`).

    Returns:
    * (`str`): the name.
    """
    path: object = getattr(editor, "path", None)
    if isinstance(path, Path):
        namer: Callable[[Path], str]
        for namer in TREE_PATHS:
            name: str = namer(path)
            if name:
                return name
    return HANDLES.handle(editor)


def editor_of(handle: str) -> GeometryEditor:
    """Give the open editor named `handle`.

    Arguments:
    * `handle` (`str`):
        Its tree path (`editor_name()`), or its handle, as
        `"GeometryEditor 1"`.

    Returns:
    * (`GeometryEditor`): the editor.

    Raises:
    * `ExposedError`: when no open editor has that name.
    """
    # By its tree path: the first open on that file.
    if handle.startswith("/("):
        named: list[GeometryEditor] = [
            editor
            for editor in live_editors()
            if editor_name(editor) == handle
        ]
        if not named:
            raise ExposedError(f"no drawing editor is open on `{handle}`")
        return named[0]

    # The class may be `__main__`'s copy, so only membership counts.
    thing: object = HANDLES.find(handle)
    if thing not in OPEN and thing not in EDITORS:
        raise ExposedError(f"`{handle}` is not a drawing editor")
    return typing.cast("GeometryEditor", thing)


def at(view: GeometryView, point: QPointF) -> QPoint:
    """Give the viewport pixel showing a drawing point.

    Arguments:
    * `view` (`GeometryView`):
        The editor's view.
    * `point` (`QPointF`):
        The point, in the drawing's steps.

    Returns:
    * (`QPoint`): the pixel.
    """
    return view.mapFromScene(point)


@exposed.reads
def state(editor: str) -> str:
    """Describe what {editor} shows."""
    return editor_of(editor).exposed_state()


@exposed.changes
def click(editor: str, target: str) -> str:
    """Click {target} in {editor}."""
    # A named part: a gesture's click (`T.ge~4` #u38m).
    shown: GeometryEditor = editor_of(editor)
    view: GeometryView = shown.view_shown()
    if view.part_point(target) is not None:
        return gesture(editor, target)

    # Else a press and release at one pixel; then the events it caused.
    QTest.mouseClick(
        view.viewport(),
        Qt.MouseButton.LeftButton,
        pos=at(view, shown.exposed_point(target)),
    )
    QTest.qWait(1)
    return state(editor)


@exposed.changes
def drag(editor: str, target: str, *, to: str) -> str:
    """Drag {target} in {editor} to {to}."""
    # A named part dropped at a spot: a gesture (`T.ge~4` #u38m).
    shown: GeometryEditor = editor_of(editor)
    view: GeometryView = shown.view_shown()
    if view.part_point(target) is not None and read_spot(to) is not None:
        return gesture(editor, target, drop=to)

    # Else pressed, moved, then released where the drop is now.
    start: QPoint = at(view, shown.exposed_point(target))
    end: QPoint = at(view, shown.exposed_drop(to))
    press_and_drop(view, start, end)
    QTest.qWait(1)
    return state(editor)


# Function `press_and_drop()`:
def press_and_drop(view: GeometryView, start: QPoint, end: QPoint) -> None:
    """Press the left button at `start` in a view, move it to `end`
    (a drag starts only once the pointer moves) and release it there;
    gliding in small steps in a shown tutorial (`T.d~8` #c98).

    Arguments:
    * `view` (`GeometryView`): The drawing.
    * `start` (`QPoint`): The press, in the viewport.
    * `end` (`QPoint`): The release.
    """
    # Through the middle, or in small steps when seen.
    port: QWidget = view.viewport()
    QTest.mousePress(port, Qt.MouseButton.LeftButton, pos=start)
    if view.glide_ms > 0:
        step: int
        for step in range(1, GLIDE_STEPS):
            QTest.qWait(view.glide_ms // GLIDE_STEPS)
            QTest.mouseMove(port, start + (end - start) * step / GLIDE_STEPS)
    else:
        QTest.mouseMove(port, (start + end) / 2)
    QTest.mouseMove(port, end)
    QTest.mouseRelease(port, Qt.MouseButton.LeftButton, pos=end)


# How a replay that checked itself and found a difference begins
# saying so (`T.ge~4` #u38k): the replay stops there.
STOPPED: str = "Replay stopped:"

# What a gesture's `bound` and `lands` are when not to be checked.
UNCHECKED: str = "*"

# How far a replayed thing may land from where it was recorded
# landing, in the drawing's units.
LANDS_TOLERANCE: float = 1e-3


@exposed.changes
def gesture(  # pylint: disable=too-many-arguments
    editor: str,
    grab: str,
    *,
    drop: str = "",
    grid: str = "1",
    bound: str = UNCHECKED,
    lands: str = UNCHECKED,
) -> str:
    """In {editor}, grab {grab} and drop it at {drop}, in the
    drawing's units from its origin, snapped to a grid of {grid} ("":
    not snapped; no drop: a click); then check that it is bound to
    {bound} and lands at {lands}, as recorded (`T.ge~4` #u38g-k), the
    same at any zoom, origin or window size."""
    # What to grab, found by its name where the view shows it now.
    shown: GeometryEditor = editor_of(editor)
    view: GeometryView = shown.view_shown()
    found: tuple[float, float] | None = view.part_point(grab)
    if found is None:
        raise ExposedError(f"{STOPPED} no `{grab}` in `{editor}`.")
    start: QPoint = at(view, QPointF(*found))

    # A click, or a drag to the drop.
    if not drop:
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=start)
    else:
        spot: tuple[float, float] | None = read_spot(drop)
        if spot is None:
            raise ExposedError(f"`{drop}` is not `(x, y)`")
        end: QPoint = at(view, QPointF(*spot))

        # Snapped to the grid recorded, not the zoom's: a pixel's
        # error, at any zoom, snaps back to the drop (`T.ge~4` #u38m).
        snapping: bool = view.snap_on
        step: float = read_step(grid)
        view.snap_on = step > 0.0
        view.step_held = step
        try:
            press_and_drop(view, start, end)
        finally:
            view.snap_on = snapping
            view.step_held = 0.0
    QTest.qWait(1)

    # The replay checks itself, and stops saying why.
    check_replay(view, grab, bound=bound, lands=lands)
    return state(editor)


# Function `read_step()`:
def read_step(grid: str) -> float:
    """Read a gesture's grid step.

    Arguments:
    * `grid` (`str`): The step, in the drawing's units; "" for none.

    Returns:
    * (`float`): The step; 0 for none.

    Raises:
    * `ExposedError`: When it is not a number above 0, or "".
    """
    if not grid:
        return 0.0
    try:
        step: float = float(grid)
    except ValueError as error:
        raise ExposedError(f"grid `{grid}` is not a number") from error
    if step <= 0.0 or math.isnan(step):
        raise ExposedError(f"grid `{grid}` is not above 0")
    return step


# Function `check_replay()`:
def check_replay(
    view: GeometryView, grab: str, *, bound: str, lands: str
) -> None:
    """Check that a replayed gesture did what was recorded (`T.ge~4`
    #u38k): what it grabbed is bound to `bound` and lies at `lands`
    (`UNCHECKED` for either: not checked).

    Arguments:
    * `view` (`GeometryView`): The editor's view.
    * `grab` (`str`): What was grabbed.
    * `bound` (`str`): What it was bound to, as recorded.
    * `lands` (`str`): Where it landed, `(x, y)`, as recorded.

    Raises:
    * `ExposedError`: When it differs, saying how.
    """
    now: str = view.bound_of(grab)
    if bound not in (UNCHECKED, now):
        raise ExposedError(
            f"{STOPPED} `{grab}` is bound to `{now or 'nothing'}`,"
            f" recorded `{bound or 'nothing'}`."
        )
    wanted: tuple[float, float] | None = read_spot(lands)
    if lands == UNCHECKED or wanted is None:
        return
    landed: tuple[float, float] | None = view.where_of(grab)
    if landed is None or math.dist(landed, wanted) > LANDS_TOLERANCE:
        where: str = "nowhere" if landed is None else spot_text(landed)
        raise ExposedError(
            f"{STOPPED} `{grab}` landed at {where}, recorded {lands}."
        )


# Function `gesture_settled()`:
def gesture_settled(
    view: GeometryView,
    grabbed: str,
    drop: tuple[float, float] | None,
    start: tuple[float, float],
    before: tuple[float, float] | None,
) -> dict[str, object]:
    """Return what a recorded gesture did, once Qt has settled
    (`T.ge~4` #u38k): what it grabbed is bound to and where it lies,
    and its drop where it moved, snapped (an edge's, its new corner).

    Arguments:
    * `view` (`GeometryView`): The drawing.
    * `grabbed` (`str`): What was grabbed (`part_of()`).
    * `drop` (`tuple[float, float] | None`): Where it was dropped;
      None: not moved (a click).
    * `start` (`tuple[float, float]`): Where it was grabbed.
    * `before` (`tuple[float, float] | None`): Where it lay before
      (`where_of()`).

    Returns:
    * (`dict[str, object]`): The gesture's `bound` and `lands`, and
      its `drop` when moved.
    """
    # Bound and lying where Qt left it.
    lies: tuple[float, float] | None = view.where_of(grabbed)
    done: dict[str, object] = {
        "bound": view.bound_of(grabbed),
        "lands": UNCHECKED if lies is None else spot_text(lies),
    }

    # The drop moved as far as what it grabbed did.
    if drop is None:
        return done
    points: list[tuple[float, float]] = view.shown_drawing().points
    if lies is not None and before is not None:
        done["drop"] = spot_text(
            (
                start[0] + lies[0] - before[0],
                start[1] + lies[1] - before[1],
            )
        )
    elif grabbed.startswith("Edge") and points:
        done["drop"] = spot_text(points[-1])  # Made last.
    return done


@exposed.changes
def editor_mouse(editor: str, kind: str, x: int, y: int) -> str:
    """{kind} the mouse at pixel ({x}, {y}) of {editor}'s drawing, as
    the recorder records a person's presses, drags and releases there
    (`T.ge~4` #u34)."""
    # A move holds the left button down, as a drag's moves do.
    shown: GeometryEditor = editor_of(editor)
    port: QWidget = shown.view_shown().viewport()
    spot: QPoint = QPoint(x, y)
    match kind:
        case "press":
            QTest.mousePress(port, Qt.MouseButton.LeftButton, pos=spot)
        case "move":
            QTest.mouseMove(port, spot)
        case "release":
            QTest.mouseRelease(port, Qt.MouseButton.LeftButton, pos=spot)
        case _:
            kinds: str = ", ".join(MOUSE_KINDS)
            raise ExposedError(f"no mouse kind `{kind}`; there are: {kinds}")
    QTest.qWait(1)
    return state(editor)


@exposed.changes
def editor_view(editor: str, shows: str) -> str:
    """Show the box {shows} of {editor}'s drawing whole, as a
    recording's pan or zoom left it (`T.ge~4` #u38l), at any window
    size."""
    view: GeometryView = editor_of(editor).view_shown()
    with gui_recorder.step(
        Call.EDITOR_VIEW, lambda: {"editor": editor, "shows": shows}
    ):
        shown: bool = view.show_box(shows)
    if not shown:
        raise ExposedError(f"`{shows}` is not `(x0, y0) (x1, y1)`")
    QTest.qWait(1)
    return state(editor)


@exposed.changes
def editor_wheel(editor: str, x: int, y: int, delta: int) -> str:
    """Turn the wheel by {delta} (120 a notch) at pixel ({x}, {y}) of
    {editor}'s drawing: it zooms about there (`T.ge~4` #u34)."""
    turn_wheel(editor_of(editor).view_shown().viewport(), x, y, delta)
    QTest.qWait(1)
    return state(editor)


# Function `turn_wheel()`:
def turn_wheel(port: QWidget, x: int, y: int, delta: int) -> None:
    """Turn the wheel over a widget, as a person does.

    Arguments:
    * `port` (`QWidget`): The widget (a drawing's viewport).
    * `x` (`int`): Where, across, in its pixels.
    * `y` (`int`): Where, down.
    * `delta` (`int`): How far (120 a notch; up is more).
    """
    spot: QPointF = QPointF(x, y)
    turned: QWheelEvent = QWheelEvent(
        spot,
        QPointF(port.mapToGlobal(spot.toPoint())),
        QPoint(0, 0),
        QPoint(0, delta),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(port, turned)


@exposed.changes
def button(editor: str, word: str) -> str:
    """Press [{word}] in {editor}."""
    # Clicked as a user clicks it, so a hidden or disabled one fails
    # as it would for them.
    shown: GeometryEditor = editor_of(editor)
    found: QToolButton | None = shown.buttons.get(word)
    if found is None:
        words: str = ", ".join(sorted(shown.buttons))
        raise ExposedError(f"no button [{word}]; there are: {words}")
    if not found.isEnabled():
        raise ExposedError(f"[{word}] is not enabled now")
    with gui_recorder.step(
        Call.EDITOR_BUTTON, lambda: {"editor": editor, "word": word}
    ):
        found.click()  # No mouse event: recorded here (`T.ge~4` #u52).
    QTest.qWait(1)
    return state(editor)


@exposed.changes
def label(editor: str, text: str) -> str:
    """Type "{text}" into {editor}'s label field and press Enter."""
    shown: GeometryEditor = editor_of(editor)
    if shown.draws_itself or not shown.text.isEnabled():
        raise ExposedError("the label field is not enabled now")
    with gui_recorder.step(
        Call.EDITOR_LABEL, lambda: {"editor": editor, "text": text}
    ):
        shown.text.setText(text)
        shown.text.returnPressed.emit()
    QTest.qWait(1)
    return state(editor)


@exposed.changes
def editor_tab(editor: str, name: str) -> str:
    """Click {editor}'s mode tab [{name}] (`T.ge~4` #q65)."""
    shown: GeometryEditor = editor_of(editor)
    if name not in shown.mode_tabs.strip.names:
        names: str = ", ".join(shown.mode_tabs.strip.names)
        raise ExposedError(f"no tab [{name}]; there are: {names}")
    with gui_recorder.step(
        Call.EDITOR_TAB, lambda: {"editor": editor, "name": name}
    ):
        refused: str = shown.mode_tabs.click_name(name)
    if refused:
        raise ExposedError(refused)
    QTest.qWait(1)
    return state(editor)


@exposed.changes
def editor_tab_choose(editor: str, name: str, on: bool) -> str:
    """Choose {editor}'s mode tab [{name}] by its circle ({on}: true),
    or let it go (false); already so, nothing changes (`T.ge~4` #u37,
    `T.mi~2` #y07)."""
    row: ModeTabs = editor_of(editor).mode_tabs
    place: int = tab_place(row, name)
    with gui_recorder.step(
        Call.EDITOR_TAB_CHOOSE,
        lambda: {"editor": editor, "name": name, "on": on},
    ):
        row.set_chosen(place, on=on)
    QTest.qWait(1)
    return state(editor)


@exposed.changes
def editor_tab_move(editor: str, names: list[str], to: int) -> str:
    """Drag {editor}'s mode tabs {names}, just these, to place {to}
    (from 0, counted before they leave; `T.ge~4` #u37, `T.mi~2`
    #y08)."""
    row: ModeTabs = editor_of(editor).mode_tabs
    check_move(row, names, to)
    with gui_recorder.step(
        Call.EDITOR_TAB_MOVE,
        lambda: {"editor": editor, "names": names, "to": to},
    ):
        row.move_names(names, to)
    QTest.qWait(1)
    return state(editor)


@exposed.changes
def editor_tabs_let_go(editor: str) -> str:
    """Click the empty space beside {editor}'s mode tabs: every chosen
    one is let go (`T.was~7` #w95)."""
    row: ModeTabs = editor_of(editor).mode_tabs
    with gui_recorder.step(
        Call.EDITOR_TABS_LET_GO, lambda: {"editor": editor}
    ):
        row.let_go()
    QTest.qWait(1)
    return state(editor)


# Function `tab_place()`:
def tab_place(row: ModeTabs, name: str) -> int:
    """Give a tab's place in a row of one-open tabs.

    Arguments:
    * `row` (`ModeTabs`): The row.
    * `name` (`str`): The tab's name.

    Returns:
    * (`int`): Its place.

    Raises:
    * `ExposedError`: when no tab has that name.
    """
    try:
        return row.place_named(name)
    except ValueError as error:
        raise ExposedError(str(error)) from error


# Function `check_move()`:
def check_move(row: ModeTabs, names: list[str], place: int) -> None:
    """Check the tabs moved in a row of one-open tabs, and where they
    are dropped.

    Arguments:
    * `row` (`ModeTabs`): The row.
    * `names` (`list[str]`): The tabs, at least one.
    * `place` (`int`): The place, from 0 to the number of tabs.

    Raises:
    * `ExposedError`: when there are none, one is not there, or the
      place is outside the row.
    """
    if not names:
        raise ExposedError("no tab is named")
    name: str
    for name in names:
        tab_place(row, name)
    if not 0 <= place <= len(row.strip.names):
        raise ExposedError(
            f"place {place} is not from 0 to {len(row.strip.names)}"
        )
