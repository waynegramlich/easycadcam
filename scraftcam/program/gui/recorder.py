"""Recording what a user does in the outline editor (#21, #496).

The recorder is the GUI's (`overlay_tree_gui.gui.recorder`, `T.g~6`
#j80); `OutlineRecorder` gives the editor's parts: its handle, its
outline as the recording's start, what is under the mouse, the
state after each step, its buttons (the editor has no shortcut keys,
#589), and where a dropped vertex snapped.

Not recorded yet: the letters table's edits, the wheel and panning
(points are kept in drawing steps, so a replay hits the same thing
at any zoom), modifier keys held while clicking.
"""

from __future__ import annotations

import typing
from functools import partial

from overlay_tree_gui.exposed.steps import View
from overlay_tree_gui.gui.recorder import PLACES, Recorder
from overlay_tree_gui.overrides import override
from overlay_tree_gui.packages import require

from . import outline_exposed
from .outline_file import outline_text

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtGui import QAction  # noqa: E402
from PySide6.QtWidgets import QGraphicsView, QToolButton  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

if typing.TYPE_CHECKING:
    from .outline_editor import OutlineEditor


# Class `OutlineRecorder`:
class OutlineRecorder(Recorder):
    """Writes an outline editor's gestures to a recording.

    Attributes:
    * `editor` (`OutlineEditor`): The editor watched (`widget`).
    """

    HANDLE_ARGUMENT: str = "editor"
    HANDLE_WORDS: str = "the editor"

    @property
    def editor(self) -> OutlineEditor:
        """Return the editor watched."""
        return typing.cast("OutlineEditor", self.widget)

    @override
    def register(self) -> str:
        """Register the editor for MCP; return its handle."""
        outline_exposed.EDITORS.add(self.editor)
        return outline_exposed.HANDLES.handle(self.editor)

    @override
    def start_text(self) -> str:
        """Return the outline file as it is now."""
        return outline_text(self.editor.view.drawing)

    @override
    def view(self) -> QGraphicsView:
        """Return the editor's view."""
        return self.editor.view

    @override
    def view_now(self) -> View:
        """Return the editor's view's place now (#566)."""
        return outline_exposed.view_of(self.editor.view)

    @override
    def target_at(
        self, x: float, y: float, skip: int | None = None
    ) -> tuple[str, int | None]:
        """Name the corner, edge or background at a point (#550)."""
        return outline_exposed.target_at(self.editor.view, x, y, skip=skip)

    @override
    def state(self) -> str:
        """Return the editor's state, as its replay checks it."""
        return outline_exposed.state(self.handle)

    @override
    def watch_buttons(self) -> None:
        """Make each of the editor's buttons a `button` step."""
        words: dict[QAction, str] = {
            action: word for word, action in self.editor.button_actions.items()
        }
        button: QToolButton
        for button in self.editor.findChildren(QToolButton):
            word: str | None = words.get(button.defaultAction())
            if word is not None:
                button.clicked.connect(
                    partial(self.later, "button", {"word": word})
                )

    @override
    def snapped(
        self, call: str, arguments: dict[str, object]
    ) -> dict[str, object]:
        """Give a vertex dropped on nothing the point it snapped to
        (#550), once Qt has handled the drop.

        Arguments:
        * `call` (`str`):
            The step's exposed function.
        * `arguments` (`dict[str, object]`):
            Its arguments.

        Returns:
        * (`dict[str, object]`): them, a drop's `to` the vertex's
          place now.
        """
        # Only a drag of a vertex (code >= 0) to a bare spot.
        to: object = arguments.get("to")
        code: int | None = self.code
        points: list[tuple[float, float]] = self.editor.view.drawing.points
        if (
            call != "drag"
            or not isinstance(to, str)
            or not to.startswith("(")
            or code is None
            or not 0 <= code < len(points)
        ):
            return arguments
        x: float
        y: float
        x, y = points[code]
        spot: str = self.target_at(
            round(x, PLACES), round(y, PLACES), skip=code
        )[0]
        return {**arguments, "to": spot.removeprefix("background ")}
