"""The diagram editor's functions reached over MCP (`T.ge~4` #S4).

Importing this module registers them (the GUI's `window_exposed`
does).  Every one runs on Qt's main thread and names an editor by its
handle (`"GeometryEditor 1"`).  Gestures go through Qt's own events
(`QTest`), at points in the diagram's own grid steps, so what they
hit is tested too.
"""

from __future__ import annotations

# `require()` must run between `layeredtree.packages` and its Qt
# modules, which splits the package's imports (C0412).
# pylint: disable=ungrouped-imports
import typing

from ..drawing.diagram_file import diagram_text
from ..exposed import exposed
from ..exposed.exposed import ExposedError
from ..exposed.handles import Handles
from ..packages import require
from .geometry_editor import OPEN, GeometryEditor, GeometryView

# pylint: disable=wrong-import-position,wrong-import-order
require("PySide6")
from PySide6.QtCore import QPoint, QPointF, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QToolButton, QWidget  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The handles of the editors named.
HANDLES: Handles = Handles()


@exposed.reads
def diagram_editors() -> list[str]:
    """List the open diagram editors."""
    return sorted(HANDLES.handle(editor) for editor in OPEN)


def _editor(handle: str) -> GeometryEditor:
    """Give the open diagram editor named `handle`.

    Arguments:
    * `handle` (`str`):
        Its handle, as `"GeometryEditor 1"`.

    Returns:
    * (`GeometryEditor`): the editor.

    Raises:
    * `ExposedError`: when no open editor has that handle.
    """
    thing: object = HANDLES.find(handle)
    if thing not in OPEN:
        raise ExposedError(f"`{handle}` is not a diagram editor")
    return typing.cast("GeometryEditor", thing)


@exposed.reads
def diagram_state(editor: str) -> str:
    """Show what {editor} holds, what is chosen and its status."""
    shown: GeometryEditor = _editor(editor)
    chosen: tuple[str, int] | None = shown.view.chosen
    return "\n".join(
        [
            "chosen: "
            + (
                "nothing" if chosen is None else f"{chosen[0]} {chosen[1] + 1}"
            ),
            f"status: {shown.status.text()}",
            f"read only: {'yes' if shown.read_only else 'no'}",
            diagram_text(shown.drawing),
        ]
    )


def _at(view: GeometryView, x: float, y: float) -> QPoint:
    """Give the viewport pixel showing the diagram's point (`x`, `y`).

    Arguments:
    * `view` (`GeometryView`):
        The editor's view.
    * `x` (`float`):
        Across, in grid steps.
    * `y` (`float`):
        Up, in grid steps.

    Returns:
    * (`QPoint`): the pixel.
    """
    return view.mapFromScene(QPointF(x, y))


@exposed.changes
def diagram_button(editor: str, word: str) -> str:
    """Press [{word}] in {editor}."""
    # Clicked as a user clicks it, so a disabled one fails as it would
    # for them.
    shown: GeometryEditor = _editor(editor)
    found: QToolButton | None = shown.buttons.get(word)
    if found is None:
        words: str = ", ".join(sorted(shown.buttons))
        raise ExposedError(f"no button [{word}]; there are: {words}")
    if not found.isEnabled():
        raise ExposedError(f"[{word}] is not enabled now")
    found.click()
    QTest.qWait(1)
    return diagram_state(editor)


@exposed.changes
def diagram_click(editor: str, x: float, y: float) -> str:
    """Click ({x}, {y}) in {editor}."""
    view: GeometryView = _editor(editor).view
    QTest.mouseClick(
        view.viewport(), Qt.MouseButton.LeftButton, pos=_at(view, x, y)
    )
    QTest.qWait(1)
    return diagram_state(editor)


@exposed.changes
def diagram_drag(
    editor: str, x: float, y: float, *, to_x: float, to_y: float
) -> str:
    """Drag ({x}, {y}) in {editor} to ({to_x}, {to_y})."""
    # Pressed, moved through the middle (a drag starts only once the
    # pointer moves), then released at the drop.
    view: GeometryView = _editor(editor).view
    start: QPoint = _at(view, x, y)
    end: QPoint = _at(view, to_x, to_y)
    port: QWidget = view.viewport()
    QTest.mousePress(port, Qt.MouseButton.LeftButton, pos=start)
    QTest.mouseMove(port, (start + end) / 2)
    QTest.mouseMove(port, end)
    QTest.mouseRelease(port, Qt.MouseButton.LeftButton, pos=end)
    QTest.qWait(1)
    return diagram_state(editor)


@exposed.changes
def diagram_type(editor: str, text: str) -> str:
    """Type "{text}" into {editor}'s label field and press Enter."""
    shown: GeometryEditor = _editor(editor)
    if not shown.text.isEnabled():
        raise ExposedError("the label field is not enabled now")
    shown.text.setText(text)
    shown.text.returnPressed.emit()
    QTest.qWait(1)
    return diagram_state(editor)
