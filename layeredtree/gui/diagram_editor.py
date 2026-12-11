"""The diagram editor (`T.ge~4` #S4): overview diagrams for the
documents, in colour, with text and arrows.

A `GeometryEditor` whose view draws a `Diagram`'s marks
(`diagram_svg.marks()`, the same ones its `.svg` is made of) and lets
them be changed with no modes: each click adds a box, circle, label
or arrow to what is chosen (again, takes it away; empty space,
nothing, `T.ge~4` #m80), a drag moves all of it (snapped to the grid
unless Shift is held),
and a drag of a circle on a corner, a label's middle or an arrow's
end moves just that.  The buttons add shapes, colour what is chosen
(ink and fill), and change its line, heads, width, text size and
slant.  Every change is saved at once, with its `.svg` beside it; one
[Undo] steps back through them.
"""

import sys
import typing
from collections.abc import Sequence
from pathlib import Path

from layeredtree.drawing.diagram_file import (
    Diagram,
    diagram_from_text,
    is_diagram,
)
from layeredtree.drawing.geometry_file import (
    GeometryError,
)
from layeredtree.packages import require

# pylint: disable=wrong-import-position,wrong-import-order
require("PySide6")
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
)

from .geometry_editor import (  # noqa: E402
    GeometryEditor,
)

# pylint: enable=wrong-import-position,wrong-import-order


# Function `open_diagram()`:
def open_diagram(path: Path, *, read_only: bool = False) -> GeometryEditor:
    """Return an editor on a diagram's file (an empty diagram when the
    file is not there yet).

    Arguments:
    * `path` (`Path`): The `.diagram.toml`.
    * `read_only` (`bool`): Whether it may not be changed.

    Returns:
    * (`GeometryEditor`): The editor.

    Raises:
    * `GeometryError`: When the file can not be read.
    """
    diagram: Diagram = (
        diagram_from_text(path.read_text(encoding="utf-8"), str(path))
        if path.is_file()
        else Diagram()
    )
    return GeometryEditor(diagram, path=path, read_only=read_only)


# Function `main()`:
def main(arguments: Sequence[str]) -> int:
    """Edit a diagram in a window of its own: `python3 -m APPLICATION
    diagram NAME.diagram.toml` (made when it is not there yet).

    Arguments:
    * `arguments` (`Sequence[str]`): The command line's words after
      the command: the diagram's file.

    Returns:
    * (`int`): 0 when the window was closed; 2 for a bad command line
      or a file that can not be read.
    """
    # One file, named as a diagram's.
    if len(arguments) != 1 or not is_diagram(Path(arguments[0])):
        print(
            "usage: python3 -m APPLICATION diagram NAME.diagram.toml",
            file=sys.stderr,
        )
        return 2
    application: QApplication = typing.cast(
        "QApplication", QApplication.instance() or QApplication(sys.argv)
    )
    try:
        editor: GeometryEditor = open_diagram(Path(arguments[0]))
    except GeometryError as error:
        print(error, file=sys.stderr)
        return 2
    editor.save()
    editor.show()
    application.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
