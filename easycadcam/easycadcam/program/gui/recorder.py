"""Recording what a user does in the outline editor (#21, #496).

The recorder is the GUI's (`layeredtree.gui.recorder`, `T.g~6`
#j80); `OutlineRecorder` gives the editor's parts: its handle, its
outline as the recording's start, what is under the mouse, the
state after each step, and its buttons (the editor has no shortcut
keys, #589).  Its view is a drawing editor's, so a press and its drop
are a `gesture` step, naming the part grabbed (`T.ge~4` #u38n).

Not recorded yet: the letters table's edits, the wheel and panning
(each step keeps its view, restored before it is replayed).
"""

from __future__ import annotations

import typing
from functools import partial

from layeredtree.exposed.steps import View
from layeredtree.gui.recorder import Recorder
from layeredtree.overrides import override
from layeredtree.packages import require

from . import outline_exposed
from .outline_file import outline_text

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtGui import QAction  # noqa: E402
from PySide6.QtWidgets import QGraphicsView, QToolButton  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

if typing.TYPE_CHECKING:
    from .outline_editor import CADEditor


# Class `OutlineRecorder`:
class OutlineRecorder(Recorder):
    """Writes an outline editor's gestures to a recording.

    Attributes:
    * `editor` (`CADEditor`): The editor watched (`widget`).
    """

    HANDLE_ARGUMENT: str = "editor"
    HANDLE_WORDS: str = "the editor"

    @property
    def editor(self) -> CADEditor:
        """Return the editor watched."""
        return typing.cast("CADEditor", self.widget)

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
