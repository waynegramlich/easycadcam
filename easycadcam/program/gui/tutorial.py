"""Tutorials: a recording played in the outline editor (#19).

`--tutorial FILE` opens the recording's starting outline with the
narration panel at the bottom; with `--headless` too it runs every
step and checks each state instead, as the tests do.  The editor is
passed in, never imported: run with `-m`, its module is `__main__`.
The player itself is the GUI's (`layeredtree.gui.tutorial`,
`T.g~6` #j80); `OutlineTutorial` gives the editor's parts.
"""

from __future__ import annotations

import typing

from layeredtree.exposed.steps import Player, Recording, View
from layeredtree.gui.tutorial import SIZE, Tutorial, scale
from layeredtree.overrides import override

from . import outline_exposed

if typing.TYPE_CHECKING:
    from PySide6.QtWidgets import QGraphicsView

    from .outline_editor import DimensionedEditor

# The names kept for the callers (tests resize to `SIZE`).
__all__ = [
    "SIZE",
    "OutlineTutorial",
    "mismatches",
    "scale",
    "show_panel",
    "start",
]


# Class `OutlineTutorial`:
class OutlineTutorial(Tutorial):
    """A recording played in an outline editor.

    Attributes:
    * `editor` (`DimensionedEditor`): The editor, open on the recording's
      starting outline.
    """

    def __init__(
        self, editor: DimensionedEditor, recording: Recording
    ) -> None:
        """Play `recording` in `editor`.

        Arguments:
        * `editor` (`DimensionedEditor`): The editor.
        * `recording` (`Recording`): The steps.
        """
        super().__init__(editor, recording)
        self.editor: DimensionedEditor = editor

    @override
    def view(self) -> QGraphicsView:
        """Return the editor's view."""
        return self.editor.view

    @override
    def handles(self) -> dict[str, object]:
        """Register the editor for the steps, as over MCP."""
        outline_exposed.EDITORS.add(self.editor)
        return {"editor": outline_exposed.HANDLES.handle(self.editor)}

    @override
    def depth(self) -> int:
        """Return the editor's undo depth."""
        return len(self.editor.view.history.done)

    @override
    def undo(self) -> None:
        """Undo the editor's last change."""
        self.editor.view.undo()

    @override
    def place(self, shown: View) -> None:
        """Show the editor at a step's recorded view (#566)."""
        outline_exposed.place_view(self.editor.view, shown)

    @override
    def fit(self, pixel_scale: float | None) -> None:
        """Scale the editor's view (when given), then fit it (#c97)."""
        if pixel_scale is not None:
            self.editor.view.pixel_scale = pixel_scale
        self.editor.view.fit()

    @override
    def glide(self, milliseconds: int) -> None:
        """Set how long the editor's replayed drags take (#c98)."""
        self.editor.view.glide_ms = milliseconds


# Function `start()`:
def start(editor: DimensionedEditor, recording: Recording) -> Player:
    """Make the player of `recording`'s steps on `editor`.

    Arguments:
    * `editor` (`DimensionedEditor`):
        The editor, open on the recording's starting outline.
    * `recording` (`Recording`):
        The steps.

    Returns:
    * (`Player`): its player, before the first step.
    """
    return OutlineTutorial(editor, recording).start()


# Function `show_panel()`:
def show_panel(editor: DimensionedEditor, recording: Recording) -> None:
    """Put the narration panel at the bottom of `editor`.

    Arguments:
    * `editor` (`DimensionedEditor`):
        The editor, open on the recording's starting outline.
    * `recording` (`Recording`):
        The steps.
    """
    OutlineTutorial(editor, recording).show_panel()


# Function `mismatches()`:
def mismatches(editor: DimensionedEditor, recording: Recording) -> list[str]:
    """Run every step on `editor` (offscreen), checking each state.

    Arguments:
    * `editor` (`DimensionedEditor`):
        The editor, open on the recording's starting outline.
    * `recording` (`Recording`):
        The steps.

    Returns:
    * (`list[str]`): a message per step whose state differs.
    """
    return OutlineTutorial(editor, recording).mismatches()
