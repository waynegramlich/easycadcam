"""Paths in the XY plane: lines and arcs between points stored once.

A `Path2D` (`T.sa~6.11` #879) is a run of segments, each from a start
to an end.  The points are stored once, so a segment's end is the
next one's start by construction, and a closed path's last segment
returns to its first point (#884): no two coordinates are ever
compared to decide whether the path joins up.  Each segment is a
`Line` or an `Arc`; an arc is given by its bulge (#885), so it needs
no center that would have to be the same distance from both ends.
Splines are to come.  A rounded polygon's outline is a closed path of
lines and arcs (`solid.RoundedPolygon.path()`); a Hershey glyph is a
few open ones.  Lengths are in millimeters.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import TypeAlias, assert_never

from layeredtree.drawing.geometry import (
    ArcSegment,
    LineSegment,
    Point,
    XYSegment,
)


# Class `Line`:
@dataclass(frozen=True, slots=True)
class Line:
    """A straight segment of a `Path2D`, between two of its points.

    Constructor:
    * `Line()`
    """


# Class `Arc`:
@dataclass(frozen=True, slots=True)
class Arc:
    """A circular segment of a `Path2D`, between two of its points.

    Its bulge is the tangent of a quarter of the angle it sweeps
    (DXF's): positive turns counter-clockwise, negative clockwise, 1
    is a half circle.  With its two ends, that is all an arc needs.

    Attributes:
    * `bulge` (`float`): Its bulge (not 0, which is a `Line`).

    Constructor:
    * `Arc(bulge)`
    """

    # Constructor arguments:
    bulge: float = field(init=True)

    # Method `Arc.__post_init__()`:
    def __post_init__(self) -> None:
        """Check the bulge.

        Raises:
        * `ValueError`: If it is 0 or not finite.
        """
        if self.bulge == 0.0 or not math.isfinite(self.bulge):
            raise ValueError(f"an arc's bulge must not be {self.bulge}")

    # Method `Arc.of()`:
    @staticmethod
    def of(sweep: float) -> "Arc":
        """Return the arc that sweeps an angle.

        Arguments:
        * `sweep` (`float`): The angle (radians), positive
          counter-clockwise, short of a whole turn.

        Returns:
        * (`Arc`): The arc.
        """
        return Arc(math.tan(sweep / 4.0))

    # Method `Arc.sweep()`:
    def sweep(self) -> float:
        """Return the angle the arc sweeps.

        Returns:
        * (`float`): The angle (radians), positive counter-clockwise.
        """
        return 4.0 * math.atan(self.bulge)


# One segment's kind.
Step: TypeAlias = Line | Arc


# Class `Path2D`:
@dataclass(frozen=True, slots=True)
class Path2D:
    """Lines and arcs through points stored once (#884).

    Segment `i` runs from `points[i]` to `points[i + 1]`; in a closed
    path the last one runs back to `points[0]`, so a closed path has as
    many segments as points, an open one one fewer.

    Attributes:
    * `points` (`Sequence[Point]`):
      The points, in millimeters (stored as a tuple).
    * `steps` (`Sequence[Step]`):
      Each segment's kind, in order (stored as a tuple).
    * `closed` (`bool`): True when the last segment returns to the
      first point.

    Constructor:
    * `Path2D(points, steps, closed)`
    """

    # Constructor arguments:
    points: Sequence[Point] = field(init=True)
    steps: Sequence[Step] = field(init=True)
    closed: bool = field(init=True, default=False)

    # Method `Path2D.__post_init__()`:
    def __post_init__(self) -> None:
        """Store the points and steps as tuples, and check them.

        Raises:
        * `ValueError`: If there are no segments, the counts do not
          match, or a segment starts where it ends.
        """
        points: tuple[Point, ...] = tuple(
            (float(x), float(y)) for x, y in self.points
        )
        steps: tuple[Step, ...] = tuple(self.steps)
        object.__setattr__(self, "points", points)
        object.__setattr__(self, "steps", steps)
        wanted: int = len(points) if self.closed else len(points) - 1
        if not steps:
            raise ValueError("a path needs at least one segment")
        if len(steps) != wanted:
            kind: str = "closed" if self.closed else "open"
            raise ValueError(
                f"an {kind} path of {len(points)} points has {wanted} "
                f"segments, not {len(steps)}"
            )
        index: int
        for index in range(len(steps)):
            start: Point
            end: Point
            start, end = self.ends(index)
            if start == end:
                raise ValueError(f"segment {index} starts where it ends")

    # Method `Path2D.ends()`:
    def ends(self, index: int) -> tuple[Point, Point]:
        """Return where a segment starts and ends.

        Arguments:
        * `index` (`int`): The segment's index.

        Returns:
        * (`tuple[Point, Point]`): Its start and end.
        """
        return (
            self.points[index],
            self.points[(index + 1) % len(self.points)],
        )

    # Method `Path2D.segments()`:
    def segments(self) -> tuple[XYSegment, ...]:
        """Return the path as `geometry`'s lines and arcs.

        Returns:
        * (`tuple[XYSegment, ...]`): One per segment, in order, each
          ending exactly where the next starts.
        """
        found: list[XYSegment] = []
        index: int
        step: Step
        for index, step in enumerate(self.steps):
            start: Point
            end: Point
            start, end = self.ends(index)
            match step:
                case Line():
                    found.append(LineSegment(start, end))
                case Arc():
                    found.append(_arc_segment(start, end, step))
                case _:
                    assert_never(step)
        return tuple(found)

    # Method `Path2D.length()`:
    def length(self) -> float:
        """Return the path's length.

        Returns:
        * (`float`): The sum of its segments' lengths.
        """
        return sum(segment.length() for segment in self.segments())

    # Method `Path2D.of()`:
    @staticmethod
    def of(segments: Sequence[XYSegment], *, closed: bool) -> "Path2D":
        """Return the path through `geometry`'s lines and arcs.

        Each segment's start is kept; its end is taken to be the next
        one's start (the first's when `closed`), as
        `geometry.RoundedPolygon` shares them.

        Arguments:
        * `segments` (`Sequence[XYSegment]`): The lines and arcs.
        * `closed` (`bool`): True when the last returns to the first.

        Returns:
        * (`Path2D`): The path.
        """
        points: list[Point] = [segment.start for segment in segments]
        if not closed and segments:
            points.append(segments[-1].end)
        steps: list[Step] = [
            Arc.of(segment.sweep)
            if isinstance(segment, ArcSegment)
            else Line()
            for segment in segments
        ]
        return Path2D(points, steps, closed)


# Function `_arc_segment()`:
def _arc_segment(start: Point, end: Point, arc: Arc) -> ArcSegment:
    """Return the arc from `start` to `end` with `arc`'s bulge.

    Arguments:
    * `start` (`Point`): Where it starts.
    * `end` (`Point`): Where it ends.
    * `arc` (`Arc`): Its bulge.

    Returns:
    * (`ArcSegment`): The arc, its center and radius worked out.
    """
    # The center is off the chord's middle, to its left when the arc
    # turns counter-clockwise, by `chord * (1 - b^2) / (4 b)`.
    dx: float = end[0] - start[0]
    dy: float = end[1] - start[1]
    chord: float = math.hypot(dx, dy)
    bulge: float = arc.bulge
    off: float = (1.0 - bulge * bulge) / (4.0 * bulge)
    center: Point = (
        (start[0] + end[0]) / 2.0 - dy * off,
        (start[1] + end[1]) / 2.0 + dx * off,
    )
    sweep: float = arc.sweep()
    radius: float = chord / (2.0 * abs(math.sin(sweep / 2.0)))
    return ArcSegment(start, end, center, radius, sweep)
