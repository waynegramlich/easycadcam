"""Rounded polygons modeled in SolidCraft (`T.ge~4` #S1).

`layeredtree.drawing.geometry` knows the shapes and nothing of
SolidCraft; these functions draw them into its sketches and extrude
them.
"""

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, cast

from layeredtree.drawing.geometry import (
    Hole,
    LineSegment,
    Point,
    RoundedPolygon,
    XYSegment,
)

# Only for type checking: the binding is the caller's.
if TYPE_CHECKING:
    from .pybind.scraftpybind import JSON, PyBind


# Function `model()`:
def model(
    polygon: RoundedPolygon, solidcraft: "PyBind", mm_per_unit: float = 1.0
) -> str:
    """Model a root polygon and its descendants as one body.

    Arguments:
    * `polygon` (`RoundedPolygon`): The root.
    * `solidcraft` (`PyBind`): Where to model it.
    * `mm_per_unit` (`float`):
      Scales the polygon's units to SolidCraft's millimeters.

    Returns:
    * (`str`): The name of the body, which is the polygon's name.

    Raises:
    * `ValueError`: If the root does not go up.
    """
    # Its own outline, and children sharing its extrude, as one body.
    polygon.check_root()
    solidcraft.sketch.create(
        plane="XY", offset=polygon.z_start * mm_per_unit, name=polygon.name
    )
    sketch(polygon, solidcraft, mm_per_unit)
    solidcraft.sketch.finish()
    solidcraft.solid.extrude(
        distance=(polygon.z_end - polygon.z_start) * mm_per_unit,
        body_name=polygon.name,
    )

    # Then the children that need extrudes of their own.
    _model_children(polygon, solidcraft, mm_per_unit, polygon.name)
    return polygon.name


# Function `_model_children()`:
def _model_children(
    polygon: RoundedPolygon,
    solidcraft: "PyBind",
    mm_per_unit: float,
    body: str,
) -> None:
    """Model what a polygon's own extrude did not make.

    Children that go back exactly to `z_start` were in its sketch.
    The rest with the same heights share one sketch and one extrude.

    Arguments:
    * `polygon` (`RoundedPolygon`): The polygon.
    * `solidcraft` (`PyBind`): Where to model them.
    * `mm_per_unit` (`float`):
      Scales the polygon's units to SolidCraft's millimeters.
    * `body` (`str`): The body to add to or cut from.
    """
    # The children grouped by where they end.
    ends: dict[float, list[RoundedPolygon]] = {}
    child: RoundedPolygon
    for child in polygon.children:
        if child.z_end != polygon.z_start:
            ends.setdefault(child.z_end, []).append(child)

    # One sketch and one extrude per group, joining or cutting.
    z_end: float
    group: list[RoundedPolygon]
    for z_end, group in ends.items():
        solidcraft.sketch.create(
            plane="XY",
            offset=polygon.z_end * mm_per_unit,
            name=f"{group[0].name} sketch",
        )
        for child in group:
            sketch(child, solidcraft, mm_per_unit)
        solidcraft.sketch.finish()
        solidcraft.solid.extrude(
            distance=(z_end - polygon.z_end) * mm_per_unit,
            operation="join" if z_end > polygon.z_end else "cut",
            targets=[body],
        )

    # Their own children in turn.
    for child in polygon.children:
        _model_children(child, solidcraft, mm_per_unit, body)


# Function `sketch()`:
def sketch(
    polygon: RoundedPolygon, solidcraft: "PyBind", mm_per_unit: float = 1.0
) -> list[str]:
    """Draw a polygon's outline, and children it shares an extrude with.

    A child going back exactly to `z_start` runs the whole height,
    so one extrude of the sketch makes both.  The caller creates the
    sketch first (`sketch.create`) and finishes it afterwards
    (`sketch.finish`).  Each segment's ends are sent exactly as
    computed, so SolidCraft joins them into one closed profile.

    Arguments:
    * `polygon` (`RoundedPolygon`): The polygon.
    * `solidcraft` (`PyBind`): Where to draw it.
    * `mm_per_unit` (`float`):
      SolidCraft's sketch coordinates are millimeters, whatever the
      design's units, so this scales the outline's units to them
      (25.4 for inches).

    Returns:
    * (`list[str]`):
      The ids of the curves drawn, in order: the outline's, then the
      children's.
    """
    # The outline, then the children running the whole height.
    curves: list[str] = _draw_outline(polygon, solidcraft, mm_per_unit)
    child: RoundedPolygon
    for child in polygon.children:
        if child.z_end == polygon.z_start:
            curves += _draw_outline(child, solidcraft, mm_per_unit)
    return curves


# Function `_draw_outline()`:
def _draw_outline(
    polygon: RoundedPolygon, solidcraft: "PyBind", mm_per_unit: float
) -> list[str]:
    """Draw just a polygon's outline into the open sketch.

    A `Hole` is drawn as a true circle.

    Arguments:
    * `polygon` (`RoundedPolygon`): The polygon.
    * `solidcraft` (`PyBind`): Where to draw it.
    * `mm_per_unit` (`float`):
      Scales the outline's units to SolidCraft's millimeters.

    Returns:
    * (`list[str]`): The ids of the curves drawn, in order.
    """
    # A hole: one circle.
    if isinstance(polygon, Hole):
        drawn: JSON = solidcraft.sketch.circle_center(
            center=(polygon.x * mm_per_unit, polygon.y * mm_per_unit),
            diameter=polygon.diameter * mm_per_unit,
        )
        assert isinstance(drawn, dict)
        circle: JSON = drawn["curves"]
        assert isinstance(circle, list)
        return [str(curve) for curve in circle]

    # Function `mm()`:
    def mm(point: Point) -> Point:
        """Return a point in millimeters.

        Arguments:
        * `point` (`Point`): The point in the outline's units.

        Returns:
        * (`Point`): The point in millimeters.
        """
        return point[0] * mm_per_unit, point[1] * mm_per_unit

    # Any other: its lines and arcs.
    return draw_segments(solidcraft, polygon.segments, mm)


# Function `draw_segments()`:
def draw_segments(
    solidcraft: "PyBind",
    segments: Sequence[XYSegment],
    place: Callable[[Point], Point],
) -> list[str]:
    """Draw segments, each point placed, into the open sketch.

    Arguments:
    * `solidcraft` (`PyBind`): Where to draw them.
    * `segments` (`Sequence[XYSegment]`): The lines and arcs.
    * `place` (`Callable[[Point], Point]`): Where each of their points
      goes in the sketch (millimeters).

    Returns:
    * (`list[str]`): The ids of the curves drawn, in order.
    """
    curves: list[str] = []
    segment: XYSegment
    for segment in segments:
        # SolidCraft's arcs go counter-clockwise from `start` to
        # `end`, so a clockwise arc is drawn from its end.
        result: JSON
        if isinstance(segment, LineSegment):
            # Points as tuples, which the transport sends as lists.
            line: list[Point] = [place(segment.start), place(segment.end)]
            result = solidcraft.sketch.line(points=cast("JSON", line))
        else:
            ends: tuple[Point, Point] = (segment.start, segment.end)
            if segment.sweep < 0.0:
                ends = (segment.end, segment.start)
            result = solidcraft.sketch.arc_center_point(
                center=place(segment.center),
                start=place(ends[0]),
                end=place(ends[1]),
            )

        # The ids of what was drawn.
        assert isinstance(result, dict)
        ids: JSON = result["curves"]
        assert isinstance(ids, list)
        curves += [str(curve) for curve in ids]
    return curves
