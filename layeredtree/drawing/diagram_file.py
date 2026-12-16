"""Diagram files (`T.ge~4` #S4): overview drawings for the
documents, as TOML, no Qt.

A diagram is drawn in the `DiagramEditor` and kept as
`NAME.diagram.toml`; its drawing, `NAME.svg`, is made beside it (by
the editor at every change, and by `docs_html` when stale) and shown
in a page as `![label](NAME.svg)`.  It is a `Geometry` (corners,
polygons, circles) with what overview diagrams need and dimensioned
drawings do not: colour, text and arrows.

```toml
kind = "diagram"
format = "1.5"
names_given = { A = 1, L = 1, P = 1, V = 4 }   # never given again

[letters.W]                 # sizes, in grid steps (`T.ge~4` #m63)
name = "Width"
default = "4"
help = "The box's width."

[[vertices]]
name = "V1"
at = [0.0, 0.0]
...

[[polygons]]
name = "P1"
vertices = ["V1", "V2", "V3", "V4"]

[[styles]]                  # a shape's look; absent: black, no fill
shape = "P1"
stroke = "#1f5fbf"
fill = "#dce8ff"            # "" for none
line = "solid"              # "dashed", "dotted"
width = 1.0                 # times the thin line

[[labels]]
name = "L1"
text = "Layers"
at = [2.0, 1.0]             # its middle
height = 1.0                # a capital's height, in grid steps
color = "#000000"
width = 1.0                 # its pen, times the thin line
slant = 0.0                 # "italics": 0.2 leans it right

[[arrows]]
name = "A1"
start = [4.0, 1.0]
end = [8.0, 1.0]
color = "#000000"
width = 1.0
heads = "end"               # "none", "both"
```

Text is Hershey's single stroke font (`hershey.py`), so a `.svg`
needs no fonts.  A circle's `diameter` is a number, in grid steps.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from layeredtree import formats
from layeredtree.overrides import override

from .dimensions import Dimension
from .geometry_file import (
    Geometry,
    GeometryError,
    GeometryReader,
    dimension_lines,
    given_lines,
    is_number,
    letter_lines,
    letter_scope_problems,
    look_lines,
    shape_lines,
    toml_number,
    toml_string,
)
from .letters import Letter

# What the file says it is, and its format.
KIND: str = "diagram"
# 1.1 adds letters and dimensions (`T.ge~4` #m63); 1.2 the looks
# (`styles`, `rounding`), `labels`, `arrows` and `show_dimensions`
# (#m78).
# 1.3: a shape's `on`, the shape it stands on (`T.ge~4` #q97).
# 1.4: `dark_image`, whether its dark drawing is made (#s36); since
# #u35 every diagram has its dark drawing, and the key is ignored.
# 1.5: each label's and arrow's `name`, and `names_given`, so that no
# name is given twice (#u43a).
FORMAT: formats.Format = formats.Format(1, 5)

# A diagram's file ends so, and its drawing `.svg`.
SUFFIX: str = ".diagram.toml"
DRAWING_SUFFIX: str = ".svg"
# A dark drawing's, `NAME.dark.svg` beside `NAME.svg` (`T.ge~4` #s33).
DARK_DRAWING_SUFFIX: str = ".dark.svg"

# A node's diagrams are in its directory's `_diagrams/` (`T.ge~4` #m60,
# #m61, #s45a), their drawings beside the pages showing them as
# `![text](NAME.svg)`; a program's directory starts with `_` (#s45).
DIAGRAMS: str = "_diagrams"


# Class `Diagram`:
@dataclass(slots=True)
class Diagram(Geometry):
    """What a diagram file holds: a `Geometry`, whose polygons are
    only those drawn (`T.ge~4` #S7: the looks, labels and arrows are
    every geometry's now).

    Attributes:
    * As `Geometry`'s.  Every diagram has a light and a dark drawing
      (`T.ge~4` #u35).

    Constructor:
    * `Diagram(points, names, polygons, circles, text_height, turns,
      letters, dimensions, note_radius, show_dimensions, styles,
      labels, arrows, names_given)`
    """

    # Method `Diagram.fill_polygons()`:
    @override
    def fill_polygons(self) -> None:
        """Make no polygon: a diagram's polygons are only those drawn
        (its corners may be only circles' centers)."""


# Function `drawing_path()`:
def drawing_path(path: Path) -> Path:
    """Return where a diagram's drawing goes: `NAME.svg` beside the
    pages, for `_diagrams/NAME.diagram.toml` (`T.ge~4` #s45a); else
    beside `NAME.diagram.toml`.

    Arguments:
    * `path` (`Path`): The diagram's file.

    Returns:
    * (`Path`): Its `.svg`.
    """
    name: str = path.name
    name = name.removesuffix(SUFFIX)
    if path.parent.name == DIAGRAMS:
        return path.parent.parent / (name + DRAWING_SUFFIX)
    return path.with_name(name + DRAWING_SUFFIX)


# Function `dark_drawing_path()`:
def dark_drawing_path(path: Path) -> Path:
    """Return where a diagram's dark drawing goes: `NAME.dark.svg`
    beside its light `NAME.svg` (`T.ge~4` #s33).

    Arguments:
    * `path` (`Path`): The diagram's file.

    Returns:
    * (`Path`): Its dark `.svg`.
    """
    light: Path = drawing_path(path)
    return light.with_name(light.stem + DARK_DRAWING_SUFFIX)


# Function `source_path()`:
def source_path(drawing: Path) -> Path:
    """Return where a page's drawing's diagram is: `NAME.svg`'s (and
    `NAME.dark.svg`'s) is `_diagrams/NAME.diagram.toml` beside it
    (`T.ge~4` #s45a, #s38).

    Arguments:
    * `drawing` (`Path`): The drawing, `NAME.svg`.

    Returns:
    * (`Path`): Its diagram's file, there or not.
    """
    name: str = drawing.stem.removesuffix(".dark")
    return drawing.parent / DIAGRAMS / (name + SUFFIX)


# Function `is_diagram()`:
def is_diagram(path: Path) -> bool:
    """Return whether a file is a diagram's, by its name.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`bool`): Whether its name ends `.diagram.toml`.
    """
    return path.name.endswith(SUFFIX)


# Function `diagram_text()`:
def diagram_text(diagram: Geometry) -> str:
    """Return a diagram as TOML text, its fields in a fixed order.

    Arguments:
    * `diagram` (`Diagram`): The diagram.

    Returns:
    * (`str`): The file's text.
    """
    # The header, then the shapes; every thing named first, so that
    # `names_given` counts them all (`T.ge~4` #u43a).
    diagram.fill_names()
    lines: list[str] = [
        f"kind = {toml_string(KIND)}",
        f'{formats.KEY} = "{FORMAT}"',
    ]
    if diagram.note_radius:
        lines.append(f"note_radius = {toml_string(diagram.note_radius)}")
    if diagram.text_height > 0.0:
        lines.append(f"text_height = {toml_number(diagram.text_height)}")
    if not diagram.show_dimensions:
        lines.append("show_dimensions = false")
    lines += given_lines(diagram)
    letter: Letter
    for letter in diagram.letters:
        lines += letter_lines(letter)
    lines += shape_lines(diagram)

    # The looks, the labels and the arrows.
    lines += look_lines(diagram)

    # The dimensions, last.
    dimension: Dimension
    for dimension in diagram.dimensions:
        lines += dimension_lines(dimension, diagram)
    return "\n".join(lines) + "\n"


# Function `writable()`:
def writable(text: str) -> bool:
    """Return whether a diagram file's text may be written over: not
    when a newer program wrote it.

    Arguments:
    * `text` (`str`): The file's text as read.

    Returns:
    * (`bool`): False for a newer M of our format.
    """
    try:
        data: dict[str, object] = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return True  # Not ours to judge: the reader reports it.
    return formats.problem(data, FORMAT) != "" or formats.may_write(
        data, FORMAT
    )


# Function `diagram_from_text()`:
def diagram_from_text(text: str, source: str = "") -> Diagram:
    """Read a diagram from TOML text.

    Arguments:
    * `text` (`str`): The file's text.
    * `source` (`str`): The file's name, for messages.

    Returns:
    * (`Diagram`): The diagram.

    Raises:
    * `GeometryError`: Every problem found, a line each, naming the
      file and the entry.
    """
    # TOML first, then every table.
    try:
        data: dict[str, object] = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise GeometryError(f"{source}: {error}") from error
    reader: _Reader = _Reader(source)
    diagram: Diagram = reader.diagram(data)
    if reader.problems:
        raise GeometryError("\n".join(reader.problems))
    return diagram


# Class `_Reader`:
@dataclass(slots=True)
class _Reader(GeometryReader):
    """Reads a file's tables into a `Diagram`, noting each problem;
    the corners, polygons and circles as `GeometryReader` does, but
    none of them is needed (a diagram may be only text and arrows).

    Attributes:
    * `source` (`str`): The file's name, for messages.
    * `corners` (`dict[str, int]`): Each corner's index by its name.
    * `problems` (`list[str]`): What is wrong, a line each.

    Constructor:
    * `_Reader(source)`
    """

    # Method `_Reader.diagram()`:
    def diagram(self, data: dict[str, object]) -> Diagram:
        """Read the whole file.

        Arguments:
        * `data` (`dict[str, object]`): What `tomllib` read.

        Returns:
        * (`Diagram`): As much as could be read.
        """
        # The header.
        if data.get("kind") != KIND:
            self.note("kind", f"is not {toml_string(KIND)}")
        unreadable: str = formats.problem(data, FORMAT)
        if unreadable:
            self.note(formats.KEY, unreadable)
        height: object = data.get("text_height", 0.0)
        if not is_number(height) or float(height) < 0.0:  # type: ignore[arg-type]  # Checked.
            self.note("text_height", "is not a number, 0 or more")
            height = 0.0
        note: object = data.get("note_radius", "")
        if not isinstance(note, str):
            self.note("note_radius", "is not a letter")
            note = ""

        # The shapes, none needed.
        names: list[str] = []
        found: object = data.get("vertices", [])
        points: list[tuple[float, float]] = (
            self.vertices(found, names) if found != [] else []
        )
        diagram: Diagram = Diagram(
            points,
            names,
            text_height=float(height),  # type: ignore[arg-type]  # Checked.
            letters=self.letters(data.get("letters", {})),
            note_radius=note,
            show_dimensions=self.shown_dimensions(data),
            names_given=self.names_given(data.get("names_given", {})),
        )
        diagram.polygons.clear()
        polygons: object = data.get("polygons", [])
        if polygons != []:
            self.polygons(polygons, diagram)
        self.circles(data.get("circles", []), diagram)
        self.parents_check(diagram)
        self.circle_sizes(diagram)

        # Their looks, the labels and the arrows.
        self.styles(data.get("styles", []), diagram)
        self.labels(data.get("labels", []), diagram)
        self.arrows(data.get("arrows", []), diagram)

        # The dimensions, after the corners and letters they name.
        self.dimensions(data.get("dimensions", []), diagram)
        problem: str
        for problem in letter_scope_problems(diagram):
            self.note("letters", problem)
        self.angle_edges(diagram)
        return diagram

    # Method `_Reader.circle_sizes()`:
    def circle_sizes(self, diagram: Diagram) -> None:
        """Check that each circle's diameter is a positive number.

        Arguments:
        * `diagram` (`Diagram`): Its circles.
        """
        index: int
        for index, circle in enumerate(diagram.circles):
            try:
                good: bool = float(circle.diameter) > 0.0
            except ValueError:
                good = False
            if not good:
                self.note(
                    f"circles[{index}]",
                    f"diameter = {circle.diameter!r}: is not a number above 0",
                )
