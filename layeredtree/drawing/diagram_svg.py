"""A diagram's marks, and its drawing as SVG (`T.ge~4` #S4), no Qt.

Everything a `Geometry` shows is first made into `Mark`s: polylines,
each with its colour, fill, width and line style.  The same marks are
written as SVG here and painted by the `GeometryEditor`, so the two
never differ.  Sizes are in grid steps; a printed step is `STEP_MM`.
"""

import colorsys
import math
from dataclasses import dataclass, field
from html import escape
from typing import assert_never

from . import hershey
from .geometry import Point
from .geometry_file import Geometry
from .looks import (
    Arrow,
    Heads,
    Label,
    LineStyle,
)

# A thin line's width, an arrowhead's length per unit of width, and the
# margin around a drawing (grid steps); how long a step prints (mm).
THIN: float = 0.08
HEAD: float = 0.5
MARGIN: float = 1.0
STEP_MM: float = 4.0

# A circle is drawn with this many straight pieces.
CIRCLE_PIECES: int = 72

# Dashes and dots, as SVG's `stroke-dasharray` in grid steps.
DASHES: dict[LineStyle, tuple[float, ...]] = {
    LineStyle.SOLID: (),
    LineStyle.DASHED: (0.6, 0.3),
    LineStyle.DOTTED: (0.01, 0.25),
}


# How many straight pieces draw a rounded corner (`T.ge~4` #m55).
ROUND_STEPS: int = 8

# The backgrounds of the light and the dark drawing (`T.ge~4` #s35):
# the dark one's is GitHub's dark page, so the drawing sits on it.
LIGHT_PAPER: str = "white"
DARK_PAPER: str = "#0d1117"

# A dark drawing's colours keep their hue, their lightness turned
# around and kept within these bounds, so that no line vanishes into
# the paper and no fill glares (`T.ge~4` #s35).
DARK_LIGHTNESS: tuple[float, float] = (0.12, 0.92)


# Function `dark_color()`:
def dark_color(color: str) -> str:
    """Return a colour for the dark drawing (`T.ge~4` #s35): the same
    hue, its lightness turned around (black becomes near white, a pale
    fill a deep one).

    Arguments:
    * `color` (`str`): A `#rrggbb` colour; anything else (`""`, a
      name) is kept.

    Returns:
    * (`str`): Its dark drawing's `#rrggbb`.
    """
    # Only `#rrggbb`: a colour by name is left as it is.
    if len(color) != 7 or not color.startswith("#"):
        return color
    try:
        red, green, blue = (
            int(color[at : at + 2], 16) / 255.0 for at in (1, 3, 5)
        )
    except ValueError:
        return color

    # The lightness turned around, within the bounds.
    hue: float
    lightness: float
    saturation: float
    hue, lightness, saturation = colorsys.rgb_to_hls(red, green, blue)
    low: float
    high: float
    low, high = DARK_LIGHTNESS
    turned: float = min(high, max(low, 1.0 - lightness))
    channels: tuple[float, float, float] = colorsys.hls_to_rgb(
        hue, turned, saturation
    )
    return "#" + "".join(f"{round(each * 255):02x}" for each in channels)


# Class `Mark`:
@dataclass(frozen=True, slots=True)
class Mark:
    """One run of straight pieces, drawn in one pen stroke.

    Attributes:
    * `points` (`tuple[Point, ...]`): Its corners, in order.
    * `closed` (`bool`): Whether it closes back to its first point.
    * `color` (`str`): Its line's colour; "" for no line.
    * `fill` (`str`): Its inside's colour; "" for none.
    * `width` (`float`): Its line's width (grid steps).
    * `line` (`LineStyle`): How its line is drawn.

    Constructor:
    * `Mark(points, closed, color, fill, width, line)`
    """

    # Constructor arguments:
    points: tuple[Point, ...] = field(init=True)
    closed: bool = field(init=True)
    color: str = field(init=True)
    fill: str = field(init=True, default="")
    width: float = field(init=True, default=THIN)
    line: LineStyle = field(init=True, default=LineStyle.SOLID)


# Function `marks()`:
def marks(diagram: Geometry) -> list[Mark]:
    """Return everything a diagram shows, in drawing order: shapes
    (filled first, so lines stay on top), arrows, then labels.

    Arguments:
    * `diagram` (`Geometry`): The diagram.

    Returns:
    * (`list[Mark]`): Its marks.
    """
    # The polygons, then the circles, each in its look.
    found: list[Mark] = []
    loop: list[int]
    for loop, polygon in zip(diagram.loops(), diagram.polygons, strict=True):
        found.append(
            _shape_mark(
                diagram,
                polygon.name,
                rounded(
                    tuple(diagram.points[corner] for corner in loop),
                    diagram.look_of(polygon.name).rounding,
                ),
            )
        )
    for circle in diagram.circles:
        if circle.center not in diagram.names:
            continue
        center: Point = diagram.points[diagram.names.index(circle.center)]
        try:
            radius: float = float(circle.diameter) / 2.0
        except ValueError:
            continue
        found.append(
            _shape_mark(diagram, circle.name, circle_points(center, radius))
        )

    # The arrows and labels over them.
    arrow: Arrow
    for arrow in diagram.arrows:
        found += arrow_marks(arrow)
    label: Label
    for label in diagram.labels:
        found += label_marks(label)
    return found


# Function `_shape_mark()`:
def _shape_mark(
    diagram: Geometry, shape: str, points: tuple[Point, ...]
) -> Mark:
    """Return a shape's closed mark, in its look.

    Arguments:
    * `diagram` (`Geometry`): Its diagram.
    * `shape` (`str`): Its name.
    * `points` (`tuple[Point, ...]`): Its corners.

    Returns:
    * (`Mark`): The mark.
    """
    look = diagram.look_of(shape)
    return Mark(
        points,
        True,
        look.stroke,
        look.fill,
        look.width * THIN,
        look.line,
    )


# Function `rounded()`:
def rounded(points: tuple[Point, ...], rounding: float) -> tuple[Point, ...]:
    """Return a closed polygon's corners rounded (`T.ge~4` #m55): each
    corner cut back `rounding` along both its edges (at most half of
    either), the two cut points joined by a curve through
    `ROUND_STEPS` points bent toward the corner.

    Arguments:
    * `points` (`tuple[Point, ...]`): The corners, in order.
    * `rounding` (`float`): How far back (grid steps); 0 leaves them
      sharp.

    Returns:
    * (`tuple[Point, ...]`): The outline's points.
    """
    count: int = len(points)
    if rounding <= 0.0 or count < 3:
        return points
    found: list[Point] = []
    at: int
    for at in range(count):
        corner: Point = points[at]
        before: Point = points[at - 1]
        after: Point = points[(at + 1) % count]
        back: float = min(
            rounding,
            math.dist(corner, before) / 2.0,
            math.dist(corner, after) / 2.0,
        )
        if back <= 0.0:
            found.append(corner)
            continue
        start: Point = _toward(corner, before, back)
        end: Point = _toward(corner, after, back)

        # A quadratic curve from `start` to `end`, the corner its pull.
        step: int
        for step in range(ROUND_STEPS + 1):
            share: float = step / ROUND_STEPS
            found.append(
                (
                    (1 - share) ** 2 * start[0]
                    + 2 * (1 - share) * share * corner[0]
                    + share**2 * end[0],
                    (1 - share) ** 2 * start[1]
                    + 2 * (1 - share) * share * corner[1]
                    + share**2 * end[1],
                )
            )
    return tuple(found)


# Function `circle_points()`:
def circle_points(center: Point, radius: float) -> tuple[Point, ...]:
    """Return a circle as `CIRCLE_PIECES` corners.

    Arguments:
    * `center` (`Point`): Its center.
    * `radius` (`float`): Its radius.

    Returns:
    * (`tuple[Point, ...]`): Its corners, counterclockwise.
    """
    return tuple(
        (
            center[0]
            + radius * math.cos(2.0 * math.pi * step / CIRCLE_PIECES),
            center[1]
            + radius * math.sin(2.0 * math.pi * step / CIRCLE_PIECES),
        )
        for step in range(CIRCLE_PIECES)
    )


# Function `arrow_marks()`:
def arrow_marks(arrow: Arrow) -> list[Mark]:
    """Return an arrow's line and its filled heads.

    Arguments:
    * `arrow` (`Arrow`): The arrow.

    Returns:
    * (`list[Mark]`): Its marks.
    """
    # The line, stopped short of each head so its end stays sharp.
    width: float = arrow.width * THIN
    length: float = HEAD * math.sqrt(arrow.width)
    found: list[Mark] = []
    tips: list[tuple[Point, Point]]
    match arrow.heads:
        case Heads.NONE:
            tips = []
        case Heads.END:
            tips = [(arrow.end, arrow.start)]
        case Heads.BOTH:
            tips = [(arrow.end, arrow.start), (arrow.start, arrow.end)]
        case _:
            assert_never(arrow.heads)
    start: Point = arrow.start
    end: Point = arrow.end
    if (arrow.end, arrow.start) in tips:
        end = _toward(arrow.end, arrow.start, length * 0.8)
    if (arrow.start, arrow.end) in tips:
        start = _toward(arrow.start, arrow.end, length * 0.8)
    found.append(Mark((start, end), False, arrow.color, "", width))

    # A filled triangle at each tip.
    tip: Point
    back: Point
    for tip, back in tips:
        found.append(
            Mark(
                head_points(tip, back, length),
                True,
                arrow.color,
                arrow.color,
                width,
            )
        )
    return found


# Function `head_points()`:
def head_points(tip: Point, back: Point, length: float) -> tuple[Point, ...]:
    """Return an arrowhead's three corners.

    Arguments:
    * `tip` (`Point`): Where it points.
    * `back` (`Point`): A point along its line, behind it.
    * `length` (`float`): Its length; it is two fifths as wide.

    Returns:
    * (`tuple[Point, ...]`): The tip, then the two back corners.
    """
    base: Point = _toward(tip, back, length)
    dx: float = tip[0] - back[0]
    dy: float = tip[1] - back[1]
    size: float = math.hypot(dx, dy) or 1.0
    across: Point = (-dy / size * length * 0.2, dx / size * length * 0.2)
    return (
        tip,
        (base[0] + across[0], base[1] + across[1]),
        (base[0] - across[0], base[1] - across[1]),
    )


# Function `_toward()`:
def _toward(start: Point, toward: Point, distance: float) -> Point:
    """Return the point a distance from `start` toward another.

    Arguments:
    * `start` (`Point`): Where to start.
    * `toward` (`Point`): Which way.
    * `distance` (`float`): How far.

    Returns:
    * (`Point`): The point (`start` when the two are one).
    """
    dx: float = toward[0] - start[0]
    dy: float = toward[1] - start[1]
    size: float = math.hypot(dx, dy)
    if size == 0.0:
        return start
    return (start[0] + dx / size * distance, start[1] + dy / size * distance)


# Function `label_marks()`:
def label_marks(label: Label) -> list[Mark]:
    """Return a label's pen strokes, centered on its point, leaning by
    its slant.

    Arguments:
    * `label` (`Label`): The label.

    Returns:
    * (`list[Mark]`): One mark per pen stroke.
    """
    # Its base line's left end, half its box from its middle.
    base: float = label.at[1] - label.height / 2.0
    origin: Point = (
        label.at[0] - hershey.width(label.text, label.height) / 2.0,
        base,
    )
    width: float = label.width * THIN
    return [
        Mark(
            tuple((x + (y - base) * label.slant, y) for x, y in stroke),
            False,
            label.color,
            "",
            width,
        )
        for stroke in hershey.strokes(label.text, origin, label.height)
        if len(stroke) > 1
    ]


# Function `label_box()`:
def label_box(label: Label) -> tuple[Point, Point]:
    """Return a label's box: its lower left and upper right corners.

    Arguments:
    * `label` (`Label`): The label.

    Returns:
    * (`tuple[Point, Point]`): The corners.
    """
    half: float = hershey.width(label.text, label.height) / 2.0
    lean: float = abs(label.slant) * label.height
    return (
        (label.at[0] - half - lean, label.at[1] - label.height),
        (label.at[0] + half + lean, label.at[1] + label.height),
    )


# Function `bounds()`:
def bounds(found: list[Mark]) -> tuple[Point, Point]:
    """Return the box around some marks, their widths included.

    Arguments:
    * `found` (`list[Mark]`): The marks.

    Returns:
    * (`tuple[Point, Point]`): Its lower left and upper right
      corners; a unit box about the origin for none.
    """
    if not found:
        return (-1.0, -1.0), (1.0, 1.0)
    xs: list[float] = [
        point[0] + way * mark.width
        for mark in found
        for point in mark.points
        for way in (-1.0, 1.0)
    ]
    ys: list[float] = [
        point[1] + way * mark.width
        for mark in found
        for point in mark.points
        for way in (-1.0, 1.0)
    ]
    return (min(xs), min(ys)), (max(xs), max(ys))


# Function `diagram_svg()`:
def diagram_svg(diagram: Geometry, *, dark: bool = False) -> str:
    """Return a diagram as SVG text, on white, sized in millimeters;
    or its dark drawing, on `DARK_PAPER`, each colour `dark_color()`'s
    (`T.ge~4` #s35).

    Arguments:
    * `diagram` (`Geometry`): The diagram.
    * `dark` (`bool`): True for the dark drawing.

    Returns:
    * (`str`): The SVG document.
    """
    # The view box is the marks' box plus a margin; SVG's Y runs down,
    # so each Y is negated.
    found: list[Mark] = marks(diagram)
    if dark:
        found = [
            Mark(
                mark.points,
                mark.closed,
                dark_color(mark.color),
                dark_color(mark.fill),
                mark.width,
                mark.line,
            )
            for mark in found
        ]
    paper: str = DARK_PAPER if dark else LIGHT_PAPER
    low: Point
    high: Point
    low, high = bounds(found)
    left: float = low[0] - MARGIN
    top: float = -(high[1] + MARGIN)
    width: float = high[0] - low[0] + 2.0 * MARGIN
    height: float = high[1] - low[1] + 2.0 * MARGIN
    lines: list[str] = [
        (
            '<svg xmlns="http://www.w3.org/2000/svg"'
            f' width="{_n(width * STEP_MM)}mm"'
            f' height="{_n(height * STEP_MM)}mm"'
            f' viewBox="{_n(left)} {_n(top)} {_n(width)} {_n(height)}">'
        ),
        (
            f'<rect x="{_n(left)}" y="{_n(top)}" width="{_n(width)}"'
            f' height="{_n(height)}" fill="{paper}"/>'
        ),
    ]

    # One path per mark.
    mark: Mark
    for mark in found:
        lines.append(_svg_path(mark))
    lines.append("</svg>")
    return "\n".join(lines) + "\n"


# Function `_svg_path()`:
def _svg_path(mark: Mark) -> str:
    """Return a mark as an SVG `path`.

    Arguments:
    * `mark` (`Mark`): The mark.

    Returns:
    * (`str`): The element.
    """
    # Its corners, Y negated.
    words: list[str] = [
        f"{'M' if index == 0 else 'L'}{_n(x)} {_n(-y)}"
        for index, (x, y) in enumerate(mark.points)
    ]
    if mark.closed:
        words.append("Z")
    stroke: str = mark.color or "none"
    dashes: tuple[float, ...] = DASHES[mark.line]
    return (
        f'<path d="{" ".join(words)}" fill="{escape(mark.fill or "none")}"'
        f' stroke="{escape(stroke)}" stroke-width="{_n(mark.width)}"'
        + (
            f' stroke-dasharray="{" ".join(_n(each) for each in dashes)}"'
            if dashes
            else ""
        )
        + ' stroke-linecap="round" stroke-linejoin="round"/>'
    )


# Function `_n()`:
def _n(value: float) -> str:
    """Return a number for SVG: at most four decimals, no trailing
    zeros.

    Arguments:
    * `value` (`float`): The number.

    Returns:
    * (`str`): Its text.
    """
    text: str = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text
