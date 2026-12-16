"""Every drawing editor's functions reached over MCP (`T.ge~4` #m72):
the diagram editor's and the application's (`easycadcam`'s outline
editor) under one set of names, `editors`, `state`, `click`, `drag`,
`button` and `label`.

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
import typing
import weakref
from collections.abc import Callable
from pathlib import Path

from ..exposed import exposed
from ..exposed.exposed import ExposedError
from ..exposed.handles import Handles
from ..packages import require
from .geometry_editor import MADE, OPEN, GeometryEditor, GeometryView

# pylint: disable=wrong-import-position,wrong-import-order
require("PySide6")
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
    return sorted(editor_name(editor) for editor in {*OPEN, *EDITORS})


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
        named: list[object] = sorted(
            (
                editor
                for editor in {*OPEN, *EDITORS}
                if editor_name(editor) == handle
            ),
            key=HANDLES.handle,
        )
        if not named:
            raise ExposedError(f"no drawing editor is open on `{handle}`")
        return typing.cast("GeometryEditor", named[0])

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
    # A press and release at one pixel; then the events it caused.
    shown: GeometryEditor = editor_of(editor)
    view: GeometryView = shown.view_shown()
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
    # Pressed, moved through the middle (a drag starts only once the
    # pointer moves), then released where the drop is now.
    shown: GeometryEditor = editor_of(editor)
    view: GeometryView = shown.view_shown()
    start: QPoint = at(view, shown.exposed_point(target))
    end: QPoint = at(view, shown.exposed_drop(to))
    port: QWidget = view.viewport()
    QTest.mousePress(port, Qt.MouseButton.LeftButton, pos=start)
    if view.glide_ms > 0:
        # Seen in a shown tutorial (`T.d~8` #c98): in small steps.
        step: int
        for step in range(1, GLIDE_STEPS):
            QTest.qWait(view.glide_ms // GLIDE_STEPS)
            QTest.mouseMove(port, start + (end - start) * step / GLIDE_STEPS)
    else:
        QTest.mouseMove(port, (start + end) / 2)
    QTest.mouseMove(port, end)
    QTest.mouseRelease(port, Qt.MouseButton.LeftButton, pos=end)
    QTest.qWait(1)
    return state(editor)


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
    found.click()
    QTest.qWait(1)
    return state(editor)


@exposed.changes
def label(editor: str, text: str) -> str:
    """Type "{text}" into {editor}'s label field and press Enter."""
    shown: GeometryEditor = editor_of(editor)
    if shown.draws_itself or not shown.text.isEnabled():
        raise ExposedError("the label field is not enabled now")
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
    refused: str = shown.mode_tabs.click_name(name)
    if refused:
        raise ExposedError(refused)
    QTest.qWait(1)
    return state(editor)
