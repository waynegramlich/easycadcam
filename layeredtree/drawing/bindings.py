"""What a thing in a drawing is bound to, and what moves with what
(`T.ge~4` #q92-#q97): no Qt, the same for the diagram editor and the
CAD outline editor, where polygons share corners.

A thing that rides (a label, an arrow's end, a hole, a shape) is
bound to an `Anchor`: a corner, an edge (by its two corners, and how
far along it), a shape, or nothing.  `locate()` says where a point
is, most exact first; a thing is bound only when it is itself dropped
or made there, never when something is moved over it (#q86).

When things move, `moves()` says which corners move and which shapes
move whole (the chosen ones and what stands on them); a polygon not
chosen that shares a moving corner stretches (#q93 A).  `shift()`
says how far a rider moves with its anchor.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import assert_never

from .geometry_file import Circle, Geometry
from .values import edge_distance, strictly_inside

# A point, in the drawing's units.
Point = tuple[float, float]


# The words that start an anchor's text, never a shape's name.
KEYWORDS: tuple[str, ...] = ("corner", "edge")


# Class `BindingError`:
class BindingError(ValueError):
    """An anchor's text that can not be read."""


# Class `Place`:
class Place(StrEnum):
    """What kind of place an anchor is."""

    NONE = "none"
    CORNER = "corner"
    EDGE = "edge"
    SHAPE = "shape"


# Class `Anchor`:
@dataclass(frozen=True, slots=True)
class Anchor:
    """What a thing is bound to.

    Attributes:
    * `place` (`Place`): What kind of place.
    * `name` (`str`): The corner's (an edge's first corner's) or the
      shape's name; "" for none.
    * `to` (`str`): An edge's other corner's name.
    * `along` (`float`): How far along an edge, 0 at `name`, 1 at
      `to`.

    Constructor:
    * `Anchor(place, name, to, along)`
    """

    # Constructor arguments:
    place: Place = field(init=True, default=Place.NONE)
    name: str = field(init=True, default="")
    to: str = field(init=True, default="")
    along: float = field(init=True, default=0.0)

    # Method `Anchor.text()`:
    def text(self) -> str:
        """Return the anchor as a file says it: "" for none, a shape's
        bare name (as `inside`, `start_on` and `end_on` always were),
        `corner NAME`, or `edge NAME TO ALONG`.

        Returns:
        * (`str`): The text.
        """
        match self.place:
            case Place.NONE:
                return ""
            case Place.SHAPE:
                return self.name
            case Place.CORNER:
                return f"corner {self.name}"
            case Place.EDGE:
                return f"edge {self.name} {self.to} {self.along:g}"
            case _:
                assert_never(self.place)

    # Method `Anchor.parse()`:
    @staticmethod
    def parse(text: str) -> "Anchor":
        """Read an anchor as `text()` writes it.

        Arguments:
        * `text` (`str`): The text.

        Returns:
        * (`Anchor`): The anchor.

        Raises:
        * `BindingError`: When it can not be read.
        """
        words: list[str] = text.split()
        if not words:
            return Anchor()
        if len(words) == 1 and words[0] not in KEYWORDS:
            return Anchor(Place.SHAPE, words[0])
        if words[0] == "corner" and len(words) == 2:
            return Anchor(Place.CORNER, words[1])
        if words[0] == "edge" and len(words) == 4:
            try:
                along: float = float(words[3])
            except ValueError as error:
                raise BindingError(f"Not a fraction: {text!r}.") from error
            if 0.0 <= along <= 1.0:
                return Anchor(Place.EDGE, words[1], words[2], along)
        raise BindingError(f"Not an anchor: {text!r}.")


# Class `Layout`:
@dataclass(slots=True)
class Layout:
    """The shapes of a drawing, as drawn, for finding places.

    Attributes:
    * `points` (`list[Point]`): The corners.
    * `names` (`list[str]`): Each corner's name, beside `points`.
    * `polygons` (`dict[str, list[int]]`): Each polygon's corners, by
      its name, in drawing order.
    * `circles` (`dict[str, tuple[int, float]]`): Each circle's center
      corner and radius, by its name.
    * `parents` (`dict[str, str]`): The shape each stands on, by name
      (none: a root).

    Constructor:
    * `Layout(points, names, polygons, circles, parents)`
    """

    # Constructor arguments:
    points: list[Point] = field(init=True)
    names: list[str] = field(init=True)
    polygons: dict[str, list[int]] = field(init=True, default_factory=dict)
    circles: dict[str, tuple[int, float]] = field(
        init=True, default_factory=dict
    )
    parents: dict[str, str] = field(init=True, default_factory=dict)

    # Method `Layout.corner()`:
    def corner(self, name: str) -> Point:
        """Return where a corner is.

        Arguments:
        * `name` (`str`): Its name.

        Returns:
        * (`Point`): Where.
        """
        return self.points[self.names.index(name)]

    # Method `Layout.corners_of()`:
    def corners_of(self, shape: str) -> list[str]:
        """Return a shape's corners' names: a polygon's, or a circle's
        center.

        Arguments:
        * `shape` (`str`): The shape's name.

        Returns:
        * (`list[str]`): The names.
        """
        if shape in self.polygons:
            return [self.names[at] for at in self.polygons[shape]]
        if shape in self.circles:
            return [self.names[self.circles[shape][0]]]
        return []

    # Method `Layout.edges()`:
    def edges(self) -> list[tuple[str, str]]:
        """Return every polygon's edges, each once (an edge two
        polygons share is one edge), by its corners' names.

        Returns:
        * (`list[tuple[str, str]]`): The edges, in drawing order.
        """
        seen: set[frozenset[str]] = set()
        found: list[tuple[str, str]] = []
        loop: list[int]
        for loop in self.polygons.values():
            start: int
            end: int
            for start, end in zip(loop, loop[1:] + loop[:1], strict=True):
                edge: tuple[str, str] = (self.names[start], self.names[end])
                if frozenset(edge) not in seen:
                    seen.add(frozenset(edge))
                    found.append(edge)
        return found

    # Method `Layout.area()`:
    def area(self, shape: str) -> float:
        """Return how big a shape is.

        Arguments:
        * `shape` (`str`): Its name.

        Returns:
        * (`float`): Its area.
        """
        if shape in self.circles:
            return math.pi * self.circles[shape][1] ** 2
        corners: list[Point] = [self.points[at] for at in self.polygons[shape]]
        return (
            abs(
                sum(
                    start[0] * end[1] - end[0] * start[1]
                    for start, end in zip(
                        corners, corners[1:] + corners[:1], strict=True
                    )
                )
            )
            / 2.0
        )

    # Method `Layout.holds()`:
    def holds(self, shape: str, point: Point, reach: float = 0.0) -> bool:
        """Tell whether a point is inside a shape or on its edge.

        Arguments:
        * `shape` (`str`): The shape's name.
        * `point` (`Point`): The point.
        * `reach` (`float`): How near an edge counts as on it.

        Returns:
        * (`bool`): Whether it is.
        """
        if shape in self.circles:
            center: int
            radius: float
            center, radius = self.circles[shape]
            return math.dist(self.points[center], point) <= radius + reach
        loop: list[int] = self.polygons[shape]
        if strictly_inside(point, self.points, loop):
            return True
        return any(
            edge_distance(
                point,
                self.points[loop[spot]],
                self.points[loop[(spot + 1) % len(loop)]],
            )
            <= reach + 1e-9
            for spot in range(len(loop))
        )

    # Method `Layout.shapes()`:
    def shapes(self) -> list[str]:
        """Return every shape's name: the polygons, then the circles.

        Returns:
        * (`list[str]`): The names.
        """
        return [*self.polygons, *self.circles]


# Function `layout_of()`:
def layout_of(
    drawing: Geometry,
    radius: Callable[[Circle], float] | None = None,
    parents: dict[str, str] | None = None,
) -> Layout:
    """Return a drawing's layout.

    Arguments:
    * `drawing` (`Geometry`): The drawing.
    * `radius` (`Callable[[Circle], float] | None`): A circle's radius
      as drawn; `None` for half its diameter read as a number.
    * `parents` (`dict[str, str] | None`): What each shape stands on.

    Returns:
    * (`Layout`): Its layout.
    """

    # Function `half()`:
    def half(circle: Circle) -> float:
        """Return half a circle's diameter, read as a number."""
        return float(circle.diameter) / 2.0

    sized: Callable[[Circle], float] = half if radius is None else radius
    loops: list[list[int]] = drawing.loops()
    return Layout(
        list(drawing.points),
        list(drawing.names),
        {
            polygon.name: loops[index]
            for index, polygon in enumerate(drawing.polygons)
        },
        {
            circle.name: (drawing.names.index(circle.center), sized(circle))
            for circle in drawing.circles
        },
        dict(parents or {}),
    )


# Function `locate()`:
def locate(layout: Layout, point: Point, reach: float) -> Anchor:
    """Return where a point is, most exact first (`T.ge~4` #q96): on a
    corner; on an edge (named by its corners, so an edge two polygons
    share belongs to neither); on a circle's rim (the circle); inside
    shapes (the smallest, the innermost); else nowhere.

    Arguments:
    * `layout` (`Layout`): The drawing's layout.
    * `point` (`Point`): The point.
    * `reach` (`float`): How near counts as on (a few pixels, in the
      drawing's units).

    Returns:
    * (`Anchor`): The place.
    """

    # On a corner of a shape: the nearest within reach.
    used: set[str] = {
        name for shape in layout.shapes() for name in layout.corners_of(shape)
    }
    near: list[tuple[float, str]] = sorted(
        (math.dist(at, point), name)
        for name, at in zip(layout.names, layout.points, strict=True)
        if name in used
    )
    if near and near[0][0] <= reach:
        return Anchor(Place.CORNER, near[0][1])

    # On an edge: the nearest within reach, with how far along.
    best: tuple[float, str, str] | None = None
    start: str
    end: str
    for start, end in layout.edges():
        gap: float = edge_distance(
            point, layout.corner(start), layout.corner(end)
        )
        if gap <= reach and (best is None or gap < best[0]):
            best = (gap, start, end)
    if best is not None:
        return Anchor(
            Place.EDGE,
            best[1],
            best[2],
            fraction_along(layout, point, *best[1:]),
        )

    # On a circle's rim, or inside shapes: the smallest holding it.
    holding: list[str] = [
        shape for shape in layout.shapes() if layout.holds(shape, point, reach)
    ]
    if holding:
        return Anchor(Place.SHAPE, min(holding, key=layout.area))
    return Anchor()


# Function `fraction_along()`:
def fraction_along(
    layout: Layout, point: Point, start: str, end: str
) -> float:
    """Return how far along an edge a point's nearest spot is.

    Arguments:
    * `layout` (`Layout`): The drawing's layout.
    * `point` (`Point`): The point.
    * `start` (`str`): The edge's first corner.
    * `end` (`str`): Its other.

    Returns:
    * (`float`): 0 at `start` to 1 at `end`.
    """
    first: Point = layout.corner(start)
    last: Point = layout.corner(end)
    dx: float = last[0] - first[0]
    dy: float = last[1] - first[1]
    length: float = dx * dx + dy * dy
    if length == 0.0:
        return 0.0
    fraction: float = (
        (point[0] - first[0]) * dx + (point[1] - first[1]) * dy
    ) / length
    return min(max(fraction, 0.0), 1.0)


# Function `standing_on()`:
def standing_on(layout: Layout, shapes: set[str]) -> set[str]:
    """Return the shapes standing on some, at any depth (a loop in
    the parents is followed once).

    Arguments:
    * `layout` (`Layout`): The drawing's layout.
    * `shapes` (`set[str]`): The shapes.

    Returns:
    * (`set[str]`): Those standing on them, not themselves.
    """
    found: set[str] = set()
    grown: bool = True
    while grown:
        grown = False
        child: str
        parent: str
        for child, parent in layout.parents.items():
            if (
                parent in shapes | found
                and child not in found
                and child not in shapes
            ):
                found.add(child)
                grown = True
    return found


# Class `Moves`:
@dataclass(frozen=True, slots=True)
class Moves:
    """What moves when things are dragged.

    Attributes:
    * `corners` (`frozenset[str]`): The corners that move.
    * `whole` (`frozenset[str]`): The shapes that move whole: what
      rides on them moves too.

    Constructor:
    * `Moves(corners, whole)`
    """

    # Constructor arguments:
    corners: frozenset[str] = field(init=True)
    whole: frozenset[str] = field(init=True)


# Function `moves()`:
def moves(layout: Layout, shapes: set[str], corners: set[str]) -> Moves:
    """Return what moves when shapes and corners are dragged: the
    shapes and those standing on them move whole, with their corners;
    a polygon sharing a moving corner, not itself moving, stretches
    (`T.ge~4` #q93 A).

    Arguments:
    * `layout` (`Layout`): The drawing's layout.
    * `shapes` (`set[str]`): The shapes chosen.
    * `corners` (`set[str]`): The corners chosen.

    Returns:
    * (`Moves`): What moves.
    """
    whole: set[str] = shapes | standing_on(layout, shapes)
    moving: set[str] = set(corners)
    shape: str
    for shape in whole:
        moving |= set(layout.corners_of(shape))
    return Moves(frozenset(moving), frozenset(whole))


# Function `shift()`:
def shift(anchor: Anchor, moved: Moves, by: Point) -> Point:
    """Return how far a thing bound to an anchor moves: all the way
    with a moving corner or a shape moving whole; along an edge, as
    much as its spot there moves; else not at all.

    Arguments:
    * `anchor` (`Anchor`): What it is bound to.
    * `moved` (`Moves`): What moves.
    * `by` (`Point`): How far the moving corners move.

    Returns:
    * (`Point`): How far it moves.
    """
    share: float
    match anchor.place:
        case Place.NONE:
            share = 0.0
        case Place.SHAPE:
            share = 1.0 if anchor.name in moved.whole else 0.0
        case Place.CORNER:
            share = 1.0 if anchor.name in moved.corners else 0.0
        case Place.EDGE:
            share = (1.0 - anchor.along) * (
                anchor.name in moved.corners
            ) + anchor.along * (anchor.to in moved.corners)
        case _:
            assert_never(anchor.place)
    return by[0] * share, by[1] * share
