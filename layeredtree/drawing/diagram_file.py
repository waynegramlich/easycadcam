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
format = "1.1"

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
text = "Layers"
at = [2.0, 1.0]             # its middle
height = 1.0                # a capital's height, in grid steps
color = "#000000"
width = 1.0                 # its pen, times the thin line
slant = 0.0                 # "italics": 0.2 leans it right

[[arrows]]
start = [4.0, 1.0]
end = [8.0, 1.0]
color = "#000000"
width = 1.0
heads = "end"               # "none", "both"
```

Text is Hershey's single stroke font (`hershey.py`), so a `.svg`
needs no fonts.  A circle's `diameter` is a number, in grid steps.
"""

import re
import tomllib
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import assert_never

from layeredtree import formats
from layeredtree.overrides import override

from .dimensions import Dimension
from .geometry_file import (
    Geometry,
    GeometryError,
    GeometryReader,
    dimension_lines,
    is_number,
    letter_lines,
    letter_scope_problems,
    shape_lines,
    toml_number,
    toml_string,
)
from .letters import Letter

# What the file says it is, and its format.
KIND: str = "diagram"
# 1.1 adds letters and dimensions (`T.ge~4` #m63).
FORMAT: formats.Format = formats.Format(1, 1)

# A diagram's file ends so, and its drawing `.svg`.
SUFFIX: str = ".diagram.toml"
DRAWING_SUFFIX: str = ".svg"

# A colour as written: `#` and six hexadecimal digits.
COLOR: re.Pattern[str] = re.compile(r"#[0-9a-fA-F]{6}")

# Ink unless a diagram says otherwise.
BLACK: str = "#000000"

# How far a label may lean, either way (a slant of 1 is 45 degrees).
MOST_SLANT: float = 0.5


# Class `LineStyle`:
class LineStyle(StrEnum):
    """How a shape's line is drawn.

    Attributes:
    * `SOLID`: Unbroken.
    * `DASHED`: Dashes a grid step long.
    * `DOTTED`: Dots.
    """

    SOLID = "solid"
    DASHED = "dashed"
    DOTTED = "dotted"


# Class `Heads`:
class Heads(StrEnum):
    """Which ends of an arrow have heads.

    Attributes:
    * `NONE`: Neither: a plain line.
    * `END`: Its end.
    * `BOTH`: Both ends.
    """

    NONE = "none"
    END = "end"
    BOTH = "both"


# Function `next_line()`:
def next_line(line: LineStyle) -> LineStyle:
    """Return the line style after one, in a cycle ([Line]).

    Arguments:
    * `line` (`LineStyle`): The style now.

    Returns:
    * (`LineStyle`): The next.
    """
    match line:
        case LineStyle.SOLID:
            return LineStyle.DASHED
        case LineStyle.DASHED:
            return LineStyle.DOTTED
        case LineStyle.DOTTED:
            return LineStyle.SOLID
        case _:
            assert_never(line)


# Function `next_heads()`:
def next_heads(heads: Heads) -> Heads:
    """Return the heads after one, in a cycle ([Heads]).

    Arguments:
    * `heads` (`Heads`): The heads now.

    Returns:
    * (`Heads`): The next.
    """
    match heads:
        case Heads.END:
            return Heads.BOTH
        case Heads.BOTH:
            return Heads.NONE
        case Heads.NONE:
            return Heads.END
        case _:
            assert_never(heads)


# Class `Style`:
@dataclass(slots=True)
class Style:
    """A shape's look.

    Attributes:
    * `shape` (`str`): The polygon's or circle's name.
    * `stroke` (`str`): Its line's colour (`#rrggbb`).
    * `fill` (`str`): Its inside's colour; "" for none.
    * `line` (`LineStyle`): How its line is drawn.
    * `width` (`float`): Its line's width, times the thin line.

    Constructor:
    * `Style(shape, stroke, fill, line, width)`
    """

    # Constructor arguments:
    shape: str = field(init=True)
    stroke: str = field(init=True, default=BLACK)
    fill: str = field(init=True, default="")
    line: LineStyle = field(init=True, default=LineStyle.SOLID)
    width: float = field(init=True, default=1.0)


# Class `Label`:
@dataclass(slots=True)
class Label:
    """A line of text.

    Attributes:
    * `text` (`str`): What it says.
    * `at` (`tuple[float, float]`): Its middle, in grid steps.
    * `height` (`float`): A capital letter's height, in grid steps.
    * `color` (`str`): Its colour (`#rrggbb`).
    * `width` (`float`): Its pen's width, times the thin line.
    * `slant` (`float`): How far it leans right, per its height
      (`-MOST_SLANT` to `MOST_SLANT`; 0 upright).

    Constructor:
    * `Label(text, at, height, color, width, slant)`
    """

    # Constructor arguments:
    text: str = field(init=True)
    at: tuple[float, float] = field(init=True)
    height: float = field(init=True, default=1.0)
    color: str = field(init=True, default=BLACK)
    width: float = field(init=True, default=1.0)
    slant: float = field(init=True, default=0.0)


# Class `Arrow`:
@dataclass(slots=True)
class Arrow:
    """A straight arrow (or line).

    Attributes:
    * `start` (`tuple[float, float]`): Where it starts, in grid steps.
    * `end` (`tuple[float, float]`): Where it ends.
    * `color` (`str`): Its colour (`#rrggbb`).
    * `width` (`float`): Its line's width, times the thin line.
    * `heads` (`Heads`): Which ends have heads.

    Constructor:
    * `Arrow(start, end, color, width, heads)`
    """

    # Constructor arguments:
    start: tuple[float, float] = field(init=True)
    end: tuple[float, float] = field(init=True)
    color: str = field(init=True, default=BLACK)
    width: float = field(init=True, default=1.0)
    heads: Heads = field(init=True, default=Heads.END)


# Class `Diagram`:
@dataclass(slots=True)
class Diagram(Geometry):
    """What a diagram file holds: a `Geometry` (`points`, `names`,
    `polygons`, `circles`, `text_height`, `turns`, `letters`,
    `dimensions`, `note_radius`) with its shapes' looks, its labels
    and its arrows.

    Attributes:
    * `styles` (`list[Style]`): The shapes' looks, one per shape at
      most; a shape with none is black, unfilled.
    * `labels` (`list[Label]`): The text.
    * `arrows` (`list[Arrow]`): The arrows.

    Constructor:
    * `Diagram(points, names, polygons, circles, text_height, turns,
      letters, dimensions, note_radius, styles, labels, arrows)`
    """

    # Constructor arguments:
    styles: list[Style] = field(init=True, default_factory=list)
    labels: list[Label] = field(init=True, default_factory=list)
    arrows: list[Arrow] = field(init=True, default_factory=list)

    # Method `Diagram.fill_polygons()`:
    @override
    def fill_polygons(self) -> None:
        """Make no polygon: a diagram's polygons are only those drawn
        (its corners may be only circles' centers)."""

    # Method `Diagram.style_of()`:
    def style_of(self, shape: str) -> Style:
        """Return a shape's look, made (and kept) if it has none.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.

        Returns:
        * (`Style`): Its look, which may be changed in place.
        """
        style: Style
        for style in self.styles:
            if style.shape == shape:
                return style
        style = Style(shape)
        self.styles.append(style)
        return style

    # Method `Diagram.look_of()`:
    def look_of(self, shape: str) -> Style:
        """Return a shape's look without keeping a new one.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.

        Returns:
        * (`Style`): Its look (the default when it has none).
        """
        style: Style
        for style in self.styles:
            if style.shape == shape:
                return style
        return Style(shape)

    # Method `Diagram.rename_shape()`:
    @override
    def rename_shape(self, old: str, new: str) -> None:
        """Follow a shape's new name in its look.

        Arguments:
        * `old` (`str`): Its name before.
        * `new` (`str`): Its name now.
        """
        style: Style
        for style in self.styles:
            if style.shape == old:
                style.shape = new

    # Method `Diagram.drop_shape()`:
    @override
    def drop_shape(self, shape: str) -> None:
        """Forget a deleted shape's look.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.
        """
        self.styles = [style for style in self.styles if style.shape != shape]


# Function `drawing_path()`:
def drawing_path(path: Path) -> Path:
    """Return where a diagram's drawing goes: `NAME.svg` beside
    `NAME.diagram.toml`.

    Arguments:
    * `path` (`Path`): The diagram's file.

    Returns:
    * (`Path`): Its `.svg`.
    """
    name: str = path.name
    name = name.removesuffix(SUFFIX)
    return path.with_name(name + DRAWING_SUFFIX)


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
def diagram_text(diagram: Diagram) -> str:
    """Return a diagram as TOML text, its fields in a fixed order.

    Arguments:
    * `diagram` (`Diagram`): The diagram.

    Returns:
    * (`str`): The file's text.
    """
    # The header, then the shapes.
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
    letter: Letter
    for letter in diagram.letters:
        lines += letter_lines(letter)
    lines += shape_lines(diagram)

    # The looks, the labels and the arrows.
    style: Style
    for style in diagram.styles:
        lines += [
            "",
            "[[styles]]",
            f"shape = {toml_string(style.shape)}",
            f"stroke = {toml_string(style.stroke)}",
            f"fill = {toml_string(style.fill)}",
            f"line = {toml_string(style.line.value)}",
            f"width = {toml_number(style.width)}",
        ]
    label: Label
    for label in diagram.labels:
        lines += [
            "",
            "[[labels]]",
            f"text = {toml_string(label.text)}",
            f"at = {_pair(label.at)}",
            f"height = {toml_number(label.height)}",
            f"color = {toml_string(label.color)}",
            f"width = {toml_number(label.width)}",
            f"slant = {toml_number(label.slant)}",
        ]
    arrow: Arrow
    for arrow in diagram.arrows:
        lines += [
            "",
            "[[arrows]]",
            f"start = {_pair(arrow.start)}",
            f"end = {_pair(arrow.end)}",
            f"color = {toml_string(arrow.color)}",
            f"width = {toml_number(arrow.width)}",
            f"heads = {toml_string(arrow.heads.value)}",
        ]

    # The dimensions, last.
    dimension: Dimension
    for dimension in diagram.dimensions:
        lines += dimension_lines(dimension, diagram)
    return "\n".join(lines) + "\n"


# Function `_pair()`:
def _pair(point: tuple[float, float]) -> str:
    """Return a point as a TOML array.

    Arguments:
    * `point` (`tuple[float, float]`): The point.

    Returns:
    * (`str`): `[x, y]`.
    """
    return f"[{toml_number(point[0])}, {toml_number(point[1])}]"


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
        )
        diagram.polygons.clear()
        polygons: object = data.get("polygons", [])
        if polygons != []:
            self.polygons(polygons, diagram)
        self.circles(data.get("circles", []), diagram)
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

    # Method `_Reader.tables()`:
    def tables(self, found: object, name: str) -> list[dict[str, object]]:
        """Return a list of tables, noting what is not one.

        Arguments:
        * `found` (`object`): What the file has.
        * `name` (`str`): Its key (`labels`).

        Returns:
        * (`list[dict[str, object]]`): The tables (`{}` for a bad
          one, so that indices still match).
        """
        if not isinstance(found, list):
            self.note(name, "is not a list of tables")
            return []
        tables: list[dict[str, object]] = []
        index: int
        table: object
        for index, table in enumerate(found):
            if isinstance(table, dict):
                tables.append(table)
            else:
                self.note(f"{name}[{index}]", "is not a table")
                tables.append({})
        return tables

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

    # Method `_Reader.color()`:
    def color(
        self, where: str, table: dict[str, object], key: str, empty: bool
    ) -> str:
        """Return a colour from a table, noting a bad one.

        Arguments:
        * `where` (`str`): The entry (`labels[2]`).
        * `table` (`dict[str, object]`): Its table.
        * `key` (`str`): The colour's key.
        * `empty` (`bool`): Whether "" (none) may be given; it is then
          the default.

        Returns:
        * (`str`): The colour (the default when bad or absent).
        """
        default: str = "" if empty else BLACK
        value: object = table.get(key, default)
        if value == "" and empty:
            return ""
        if isinstance(value, str) and COLOR.fullmatch(value):
            return value.lower()
        self.note(where, f"{key} = {value!r}: is not #rrggbb")
        return default

    # Method `_Reader.positive()`:
    def positive(
        self, where: str, table: dict[str, object], key: str
    ) -> float:
        """Return a number above 0 from a table (1 when absent),
        noting a bad one.

        Arguments:
        * `where` (`str`): The entry.
        * `table` (`dict[str, object]`): Its table.
        * `key` (`str`): The number's key.

        Returns:
        * (`float`): The number (1 when bad or absent).
        """
        value: object = table.get(key, 1.0)
        if is_number(value) and float(value) > 0.0:  # type: ignore[arg-type]  # Checked.
            return float(value)  # type: ignore[arg-type]  # Checked.
        self.note(where, f"{key} = {value!r}: is not a number above 0")
        return 1.0

    # Method `_Reader.point()`:
    def point(
        self, where: str, table: dict[str, object], key: str
    ) -> tuple[float, float] | None:
        """Return a point from a table, noting a bad or missing one.

        Arguments:
        * `where` (`str`): The entry.
        * `table` (`dict[str, object]`): Its table.
        * `key` (`str`): The point's key.

        Returns:
        * (`tuple[float, float] | None`): The point; `None` when bad.
        """
        value: object = table.get(key)
        if (
            isinstance(value, list)
            and len(value) == 2
            and all(is_number(each) for each in value)
        ):
            return float(value[0]), float(value[1])
        self.note(where, f"needs {key} = [x, y]")
        return None

    # Method `_Reader.styles()`:
    def styles(self, found: object, diagram: Diagram) -> None:
        """Read the shapes' looks: each a shape that exists, once.

        Arguments:
        * `found` (`object`): The file's `styles`.
        * `diagram` (`Diagram`): Given the good ones.
        """
        index: int
        table: dict[str, object]
        for index, table in enumerate(self.tables(found, "styles")):
            where: str = f"styles[{index}]"
            shape: object = table.get("shape")
            line: object = table.get("line", LineStyle.SOLID.value)
            if not table:
                continue
            if not isinstance(shape, str) or shape not in (
                diagram.shape_names()
            ):
                self.note(where, f"shape = {shape!r}: is not a shape")
            elif any(each.shape == shape for each in diagram.styles):
                self.note(where, f"shape = {shape!r}: is styled twice")
            elif line not in [each.value for each in LineStyle]:
                self.note(
                    where,
                    f"line = {line!r}: is not "
                    + ", ".join(each.value for each in LineStyle),
                )
            else:
                diagram.styles.append(
                    Style(
                        shape,
                        self.color(where, table, "stroke", empty=False),
                        self.color(where, table, "fill", empty=True),
                        LineStyle(line),
                        self.positive(where, table, "width"),
                    )
                )

    # Method `_Reader.labels()`:
    def labels(self, found: object, diagram: Diagram) -> None:
        """Read the labels: each its `text` and `at`.

        Arguments:
        * `found` (`object`): The file's `labels`.
        * `diagram` (`Diagram`): Given the good ones.
        """
        index: int
        table: dict[str, object]
        for index, table in enumerate(self.tables(found, "labels")):
            where: str = f"labels[{index}]"
            if not table:
                continue
            text: object = table.get("text")
            at: tuple[float, float] | None = self.point(where, table, "at")
            slant: object = table.get("slant", 0.0)
            if not isinstance(text, str) or not text.strip():
                self.note(where, "needs text")
            elif not is_number(slant) or abs(float(slant)) > MOST_SLANT:  # type: ignore[arg-type]  # Checked.
                self.note(
                    where,
                    f"slant = {slant!r}: is not a number from"
                    f" -{MOST_SLANT} to {MOST_SLANT}",
                )
            elif at is not None:
                diagram.labels.append(
                    Label(
                        text,
                        at,
                        self.positive(where, table, "height"),
                        self.color(where, table, "color", empty=False),
                        self.positive(where, table, "width"),
                        float(slant),  # type: ignore[arg-type]  # Checked.
                    )
                )

    # Method `_Reader.arrows()`:
    def arrows(self, found: object, diagram: Diagram) -> None:
        """Read the arrows: each its `start` and `end`.

        Arguments:
        * `found` (`object`): The file's `arrows`.
        * `diagram` (`Diagram`): Given the good ones.
        """
        index: int
        table: dict[str, object]
        for index, table in enumerate(self.tables(found, "arrows")):
            where: str = f"arrows[{index}]"
            if not table:
                continue
            start: tuple[float, float] | None = self.point(
                where, table, "start"
            )
            end: tuple[float, float] | None = self.point(where, table, "end")
            heads: object = table.get("heads", Heads.END.value)
            if heads not in [each.value for each in Heads]:
                self.note(
                    where,
                    f"heads = {heads!r}: is not "
                    + ", ".join(each.value for each in Heads),
                )
            elif start is not None and end is not None:
                diagram.arrows.append(
                    Arrow(
                        start,
                        end,
                        self.color(where, table, "color", empty=False),
                        self.positive(where, table, "width"),
                        Heads(heads),
                    )
                )
