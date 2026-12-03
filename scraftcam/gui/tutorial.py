"""Tutorials: a recording played in the outline editor (#19).

`--tutorial FILE` opens the recording's starting outline with the
narration panel at the bottom; with `--headless` too it runs every
step and checks each state instead, as the tests do.  The editor is
passed in, never imported: run with `-m`, its module is `__main__`.
"""

from __future__ import annotations

import typing

from scraftcam.exposed.steps import Player, Recording, View
from scraftcam.gui import outline_exposed
from scraftcam.gui.narration import NarrationPanel
from scraftcam.gui.tutorial_mouse import MouseWatcher
from scraftcam.packages import require

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QSize  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QAbstractScrollArea,
    QApplication,
    QLayout,
)

# pylint: enable=wrong-import-position,wrong-import-order

if typing.TYPE_CHECKING:
    from scraftcam.gui.outline_editor import OutlineEditor

# The window size every replay sees (#498).
SIZE: tuple[int, int] = (1280, 800)


def start(editor: OutlineEditor, recording: Recording) -> Player:
    """Make the player of `recording`'s steps on `editor`.

    Arguments:
    * `editor` (`OutlineEditor`):
        The editor, open on the recording's starting outline.
    * `recording` (`Recording`):
        The steps.

    Returns:
    * (`Player`): its player, before the first step.
    """
    # Scaled to the view it was recorded in (#c97), then fitted
    # again; the steps reach the editor by its handle, as over MCP.
    editor.view.pixel_scale = scale(editor.view, recording.viewport)
    editor.view.fit()
    outline_exposed.EDITORS.add(editor)
    handle: str = outline_exposed.HANDLES.handle(editor)

    def depth() -> int:
        """Give the editor's undo depth."""
        return len(editor.view.history.done)

    def place(shown: View) -> None:
        """Show the editor at a step's recorded view (#566)."""
        outline_exposed.place_view(editor.view, shown)

    return Player(
        recording, {"editor": handle}, depth, editor.view.undo, place
    )


def scale(view: QAbstractScrollArea, recorded: tuple[int, int]) -> float:
    """Give the visible view's size over the recorded one (#c97).

    Arguments:
    * `view` (`QAbstractScrollArea`):
        The editor's view, whose viewport is measured.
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


def show_panel(editor: OutlineEditor, recording: Recording) -> None:
    """Put the narration panel at the bottom of `editor`.

    Arguments:
    * `editor` (`OutlineEditor`):
        The editor, open on the recording's starting outline.
    * `recording` (`Recording`):
        The steps.
    """
    # Shown at once: added to an editor already on screen (`T.d~8`
    # #D12), it would stay hidden.
    layout: QLayout | None = editor.layout()
    if layout is not None:
        panel: NarrationPanel = NarrationPanel(start(editor, recording))
        layout.addWidget(panel)
        panel.show()

        # The drawn mouse and pointer follow each gesture, a drag
        # gliding as fast as the slider says (#c98).
        def replaying() -> bool:
            """Tell whether one of the panel's steps runs now."""
            return panel.running

        MouseWatcher(editor.view, panel.mouse, replaying)

        def glide(milliseconds: int) -> None:
            """Set how long the editor's replayed drags take."""
            editor.view.glide_ms = milliseconds

        panel.glide = glide
        panel.set_pace(panel.speed.value())


def mismatches(editor: OutlineEditor, recording: Recording) -> list[str]:
    """Run every step on `editor` (offscreen), checking each state.

    Arguments:
    * `editor` (`OutlineEditor`):
        The editor, open on the recording's starting outline.
    * `recording` (`Recording`):
        The steps.

    Returns:
    * (`list[str]`): a message per step whose state differs.
    """
    # Its window (itself, or the panel's window it sits in, #593)
    # shown at the one size and fitted, as a user would first see it.
    editor.window().resize(*SIZE)
    editor.window().show()
    editor.view.fit()
    QApplication.processEvents()
    return start(editor, recording).mismatches()
