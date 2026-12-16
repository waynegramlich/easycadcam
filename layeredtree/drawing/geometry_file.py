"""Geometry files: named corners, polygons and circles, no Qt
(`T.ge~4` #S2).

The common part of every file a `GeometryEditor` draws: the corners
(`[[vertices]]`, each a `name` and `at = [x, y]`, in unitless grid
steps), the polygons through them (`[[polygons]]`, a `name` and its
`vertices` by name, which polygons may share) and the circles
(`[[circles]]`, a `name`, a `center` vertex and a `diameter`).  An
application's files extend it (`Geometry` subclassed, the reader's
hooks overridden), keeping their own order of fields, so a `git
diff` shows only what changed.
"""

import copy
import json
import math
import re
from dataclasses import Field, dataclass, field, fields, replace
from typing import Self

from .anchors import Anchor, BindingError, Place
from .dimensions import (
    ANGLE,
    DIAMETER,
    HORIZONTAL,
    LENGTH,
    ORIGIN,
    RADIUS,
    VERTICAL,
    X_AXIS,
    Y_AXIS,
    Dimension,
    Edge,
    angle_edges,
    mark_edge,
)
from .letters import Letter
from .looks import (
    BLACK,
    COLOR,
    MOST_SLANT,
    Arrow,
    Heads,
    Label,
    LineStyle,
    Style,
)
from .values import formula_names, refresh_formulas

# A vertex's name: a letter, then letters, digits or `_`.
VERTEX_NAME: re.Pattern[str] = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

# The polygon a new drawing is given, through every corner (an
# application may name it otherwise, `Geometry.first_polygon()`).
FIRST_POLYGON: str = "P1"

# The words a file uses for the points that are not corners.
ENDS: dict[int, str] = {
    ORIGIN: "origin",
    X_AXIS: "x_axis",
    Y_AXIS: "y_axis",
}


# The kinds of dimension a file may hold.
KINDS: tuple[str, ...] = (
    HORIZONTAL,
    VERTICAL,
    LENGTH,
    ANGLE,
    RADIUS,
    DIAMETER,
)


# Class `GeometryError`:
class GeometryError(ValueError):
    """A geometry file that cannot be read, with every problem found."""


# Class `Polygon`:
@dataclass(slots=True)
class Polygon:
    """One named polygon, drawn through vertices of its drawing's one
    pool, which polygons may share.

    Attributes:
    * `name` (`str`): Its name, unique in its drawing.
    * `vertices` (`list[str]`): Its corners' names, in order.
    * `on` (`str`): The shape it stands on, moving with it (`T.ge~4`
      #q97); "" for none.

    Constructor:
    * `Polygon(name, vertices, on)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    vertices: list[str] = field(init=True, default_factory=list)
    on: str = field(init=True, default="")


# Class `Circle`:
@dataclass(slots=True)
class Circle:
    """A round shape about a center vertex.

    Attributes:
    * `name` (`str`): Its name, unique among the drawing's polygons
      and circles.
    * `center` (`str`): Its center vertex's name.
    * `diameter` (`str`): Its diameter: a number, or what the
      application reads (a formula in the letters).
    * `on` (`str`): The shape it stands on, moving with it (`T.ge~4`
      #q97); "" for none.

    Constructor:
    * `Circle(name, center, diameter, on)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    center: str = field(init=True)
    diameter: str = field(init=True)
    on: str = field(init=True, default="")


# Class `Geometry`:
# A file format's fields, one attribute each (R0902), and the edits
# every editor makes to them (R0904).
@dataclass(slots=True)
class Geometry:  # pylint: disable=too-many-instance-attributes,too-many-public-methods
    """What every geometry file holds.

    Attributes:
    * `points` (`list[tuple[float, float]]`): The corners, as drawn.
    * `names` (`list[str]`): Each corner's name, beside `points`;
      missing ones are given `V1`, `V2`, ... unused.
    * `polygons` (`list[Polygon]`): The polygons; with none given,
      one through every corner in order.
    * `circles` (`list[Circle]`): The round shapes.
    * `text_height` (`float`): The lettering's height (drawing
      steps); 0 picks one from the drawing's size.
    * `turns` (`int`): How many quarter turns clockwise it is shown
      turned, 0 to 3, its text upright.
    * `letters` (`list[Letter]`): The letters, in table order
      (`T.ge~4` #m63).
    * `dimensions` (`list[Dimension]`): The dimensions, each sized by
      a letter, or a letterless mark.
    * `note_radius` (`str`): The letter of every fillet without a
      radius of its own ("" for none, #116).
    * `show_dimensions` (`bool`): Whether the dimensions are drawn in
      the `.svg`; kept, and still constraining, either way (`T.ge~4`
      #m58).
    * `styles` (`list[Style]`): The shapes' looks, one per shape at
      most; a shape with none is black, unfilled (`T.ge~4` #S7).
    * `labels` (`list[Label]`): The text.
    * `arrows` (`list[Arrow]`): The arrows.
    * `names_given` (`dict[str, int]`): The highest number given so
      far to a name of each letter (`V`, `P`, `C`, `L`, `A`), so that
      a deleted thing's name is never given again (`T.ge~4` #u43a).

    Constructor:
    * `Geometry(points, names, polygons, circles, text_height, turns,
      letters, dimensions, note_radius, show_dimensions, styles,
      labels, arrows, names_given)`
    """

    # Constructor arguments:
    points: list[tuple[float, float]] = field(init=True, default_factory=list)
    names: list[str] = field(init=True, default_factory=list)
    polygons: list[Polygon] = field(init=True, default_factory=list)
    circles: list[Circle] = field(init=True, default_factory=list)
    text_height: float = field(init=True, default=0.0)
    turns: int = field(init=True, default=0)
    letters: list[Letter] = field(init=True, default_factory=list)
    dimensions: list[Dimension] = field(init=True, default_factory=list)
    note_radius: str = field(init=True, default="")
    show_dimensions: bool = field(init=True, default=True)
    styles: list[Style] = field(init=True, default_factory=list)
    labels: list[Label] = field(init=True, default_factory=list)
    arrows: list[Arrow] = field(init=True, default_factory=list)
    names_given: dict[str, int] = field(init=True, default_factory=dict)

    # Method `Geometry.__post_init__()`:
    def __post_init__(self) -> None:
        """Name the corners that have no name yet; with no polygons,
        make one through every corner."""
        self.fill_names()
        self.fill_polygons()

    # Method `Geometry.fill_polygons()`:
    def fill_polygons(self) -> None:
        """With corners but no polygons, make one through them all,
        in order."""
        if self.points and not self.polygons:
            self.polygons.append(
                Polygon(self.first_polygon(), list(self.names))
            )

    # Method `Geometry.first_polygon()`:
    def first_polygon(self) -> str:
        """Return the name of the polygon a new drawing is given.

        Returns:
        * (`str`): `FIRST_POLYGON`.
        """
        return FIRST_POLYGON

    # Method `Geometry.fill_names()`:
    def fill_names(self) -> None:
        """Make `names` as long as `points`: extra names go, and each
        corner without one gets the next `V` number above every name
        used, so a deleted corner's name is not given again.
        """
        del self.names[len(self.points) :]
        name: str
        for name in [*self.names, *self.shape_names()]:
            self.given(name)
        while len(self.names) < len(self.points):
            self.names.append(self.new_name())

        # The labels and arrows: each a name of its own (`T.ge~4`
        # #u43a), a copy's taken again.
        prefix: str
        things: list[Label] | list[Arrow]
        for prefix, things in (("L", self.labels), ("A", self.arrows)):
            seen: set[str] = set()
            thing: Label | Arrow
            for thing in things:
                self.given(thing.name)
            for thing in things:
                if not thing.name or thing.name in seen:
                    thing.name = self.next_name(prefix)
                seen.add(thing.name)

    # Method `Geometry.reset_corners()`:
    def reset_corners(self, points: list[tuple[float, float]]) -> None:
        """Start over with new corners: fresh names and one polygon
        through them all, in order.

        Arguments:
        * `points` (`list[tuple[float, float]]`): The corners.
        """
        self.points[:] = points
        self.names.clear()
        self.polygons.clear()
        self.names_given.pop("V", None)  # A new start (`T.ge~4` #u43a).
        self.fill_names()
        self.fill_polygons()

    # Method `Geometry.loops()`:
    def loops(self) -> list[list[int]]:
        """Return each polygon's corners, as indices into `points`, in
        its own order.

        Returns:
        * (`list[list[int]]`): A list of corners per polygon.
        """
        self.fill_polygons()
        where: dict[str, int] = {
            name: index for index, name in enumerate(self.names)
        }
        return [
            [where[name] for name in polygon.vertices if name in where]
            for polygon in self.polygons
        ]

    # Method `Geometry.sharing()`:
    def sharing(self, corner: int) -> list[str]:
        """Return the names of the polygons through a corner.

        Arguments:
        * `corner` (`int`): The corner's index.

        Returns:
        * (`list[str]`): The polygons' names, in order.
        """
        name: str = self.names[corner]
        return [
            polygon.name
            for polygon in self.polygons
            if name in polygon.vertices
        ]

    # Method `Geometry.edges()`:
    def edges(self) -> list[tuple[int, int]]:
        """Return every polygon's edges, a shared one once.

        Returns:
        * (`list[tuple[int, int]]`): Each edge's corners, as walked.
        """
        edges: list[tuple[int, int]] = []
        seen: set[frozenset[int]] = set()
        loop: list[int]
        for loop in self.loops():
            spot: int
            corner: int
            for spot, corner in enumerate(loop):
                edge: tuple[int, int] = (corner, loop[(spot + 1) % len(loop)])
                if frozenset(edge) not in seen:
                    seen.add(frozenset(edge))
                    edges.append(edge)
        return edges

    # Method `Geometry.new_polygon_name()`:
    def new_polygon_name(self) -> str:
        """Return a name for a new polygon: `P2`, `P3`, ... unused.

        Returns:
        * (`str`): The name.
        """
        return self._new_name("P")

    # Method `Geometry.new_circle_name()`:
    def new_circle_name(self) -> str:
        """Return a name for a new circle: `C2`, `C3`, ... unused by
        any polygon or circle.

        Returns:
        * (`str`): The name.
        """
        return self._new_name("C")

    # Method `Geometry._new_name()`:
    def _new_name(self, prefix: str) -> str:
        """Return `PREFIX2`, `PREFIX3`, ... above every one given
        (`T.ge~4` #u43a) and not used by a polygon or circle.

        Arguments:
        * `prefix` (`str`): The name's letter.

        Returns:
        * (`str`): The name.
        """
        used: set[str] = self.shape_names()
        name: str
        for name in used:
            self.given(name)
        number: int = max(2, self.names_given.get(prefix, 0) + 1)
        while f"{prefix}{number}" in used:
            number += 1
        self.names_given[prefix] = number
        return f"{prefix}{number}"

    # Method `Geometry.given()`:
    def given(self, name: str) -> None:
        """Count a name as given (`T.ge~4` #u43a): a letter and a
        number raise its letter's count; any other name is left be.

        Arguments:
        * `name` (`str`): The name, as `V7`.
        """
        prefix: str = name[:1]
        if prefix.isalpha() and name[1:].isdigit():
            self.names_given[prefix] = max(
                self.names_given.get(prefix, 0), int(name[1:])
            )

    # Method `Geometry.next_name()`:
    def next_name(self, prefix: str) -> str:
        """Return a new name of a letter, above every one given
        (`T.ge~4` #u43a), and count it given.

        Arguments:
        * `prefix` (`str`): The name's letter.

        Returns:
        * (`str`): The name, as `L3`.
        """
        number: int = self.names_given.get(prefix, 0) + 1
        self.names_given[prefix] = number
        return f"{prefix}{number}"

    # Method `Geometry.shape_names()`:
    def shape_names(self) -> set[str]:
        """Return the names of every polygon and circle.

        Returns:
        * (`set[str]`): The names.
        """
        return {polygon.name for polygon in self.polygons} | {
            circle.name for circle in self.circles
        }

    # Method `Geometry.shapes()`:
    def shapes(self) -> list[Polygon | Circle]:
        """Return every polygon, then every circle.

        Returns:
        * (`list[Polygon | Circle]`): The shapes.
        """
        found: list[Polygon | Circle] = [*self.polygons]
        found.extend(self.circles)
        return found

    # Method `Geometry.shape_named()`:
    def shape_named(self, name: str) -> Polygon | Circle | None:
        """Return a polygon or circle by its name.

        Arguments:
        * `name` (`str`): Its name.

        Returns:
        * (`Polygon | Circle | None`): It, or `None` for none.
        """
        shape: Polygon | Circle
        for shape in self.shapes():
            if shape.name == name:
                return shape
        return None

    # Method `Geometry.parent_of()`:
    def parent_of(self, shape: str) -> str:
        """Return the shape one stands on (`T.ge~4` #q97).

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.

        Returns:
        * (`str`): Its parent's name; "" for a root or none.
        """
        found: Polygon | Circle | None = self.shape_named(shape)
        return found.on if found is not None else ""

    # Method `Geometry.set_parent()`:
    def set_parent(self, shape: str, parent: str) -> None:
        """Stand a shape on another ("" for a root).

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.
        * `parent` (`str`): The shape it stands on.
        """
        found: Polygon | Circle | None = self.shape_named(shape)
        if found is not None:
            found.on = parent

    # Method `Geometry.parents()`:
    def parents(self) -> dict[str, str]:
        """Return each polygon's and circle's parent ("" for none).

        Returns:
        * (`dict[str, str]`): The parent's name, by name.
        """
        return {shape.name: shape.on for shape in self.shapes()}

    # Method `Geometry.solid_corners()`:
    def solid_corners(self) -> set[int]:
        """Return the corners the shapes are made from: the polygons'
        and the circles' centers.

        Returns:
        * (`set[int]`): Their indices.
        """
        found: set[int] = {at for loop in self.loops() for at in loop}
        found.update(
            self.names.index(circle.center)
            for circle in self.circles
            if circle.center in self.names
        )
        return found

    # Method `Geometry.style_of()`:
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

    # Method `Geometry.look_of()`:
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

    # Method `Geometry.rename_shape()`:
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
        shape: Polygon | Circle
        for shape in self.shapes():
            if shape.on == old:
                shape.on = new
        label: Label
        for label in self.labels:
            if label.inside == old:
                label.inside = new
        arrow: Arrow
        for arrow in self.arrows:
            if arrow.start_on == old:
                arrow.start_on = new
            if arrow.end_on == old:
                arrow.end_on = new

    # Method `Geometry.drop_shape()`:
    def drop_shape(self, shape: str, parent: str = "") -> None:
        """Forget a deleted shape's look; those standing on it stand on
        its parent instead.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name, gone.
        * `parent` (`str`): What it stood on (its `on`).
        """
        self.styles = [style for style in self.styles if style.shape != shape]
        child: Polygon | Circle
        for child in self.shapes():
            if child.on == shape:
                child.on = parent
        label: Label
        for label in self.labels:
            if label.inside == shape:
                label.inside = ""
        arrow: Arrow
        for arrow in self.arrows:
            if arrow.start_on == shape:
                arrow.start_on = ""
            if arrow.end_on == shape:
                arrow.end_on = ""

    # Method `Geometry.rename_vertex()`:
    def rename_vertex(self, old: str, new: str) -> None:
        """Follow a vertex's new name in the polygons and circles.

        Arguments:
        * `old` (`str`): Its name before.
        * `new` (`str`): Its name now.
        """
        polygon: Polygon
        for polygon in self.polygons:
            polygon.vertices[:] = [
                new if each == old else each for each in polygon.vertices
            ]
        circle: Circle
        for circle in self.circles:
            if circle.center == old:
                circle.center = new

        # What is bound to it (`T.ge~4` #q96).
        self.change_anchors(old, new)

    # Method `Geometry.change_anchors()`:
    def change_anchors(self, old: str, new: str) -> None:
        """Follow a corner's new name in what is bound to it, or bind
        it to nothing ("" for `new`: the corner is gone).

        Arguments:
        * `old` (`str`): The corner's name.
        * `new` (`str`): Its name now; "" when gone.
        """

        # Function `moved()`:
        def moved(text: str) -> str:
            """Return an anchor's text with the corner followed."""
            anchor: Anchor = Anchor.parse(text)
            if anchor.place not in (Place.CORNER, Place.EDGE):
                return text
            if old not in (anchor.name, anchor.to):
                return text
            if not new:
                return ""
            return replace(
                anchor,
                name=new if anchor.name == old else anchor.name,
                to=new if anchor.to == old else anchor.to,
            ).text()

        label: Label
        for label in self.labels:
            label.inside = moved(label.inside)
        arrow: Arrow
        for arrow in self.arrows:
            arrow.start_on = moved(arrow.start_on)
            arrow.end_on = moved(arrow.end_on)

    # Method `Geometry.name()`:
    def name(self, index: int) -> str:
        """Return a dimension end's or corner's name in file form.

        Arguments:
        * `index` (`int`): A corner's index, or `ORIGIN`, `X_AXIS`,
          `Y_AXIS`.

        Returns:
        * (`str`): Its name.
        """
        return ENDS[index] if index in ENDS else self.names[index]

    # Method `Geometry.snapshot()`:
    def snapshot(self) -> Self:
        """Return a copy of everything its file holds, for undo
        (`T.ge~4` #m48d): a deep copy, so later changes leave it be.

        Returns:
        * (`Self`): The copy.
        """
        return copy.deepcopy(self)

    # Method `Geometry.restore()`:
    def restore(self, saved: Self) -> None:
        """Go back to a snapshot, in place: every field its file holds
        (its constructor's), not an editor's own state; lists keep
        their identity, so views holding them see the change.

        Arguments:
        * `saved` (`Self`): What to go back to.
        """
        each: Field[object]
        for each in fields(self):
            if not each.init:
                continue
            value: object = copy.deepcopy(getattr(saved, each.name))
            mine: object = getattr(self, each.name)
            if isinstance(mine, list) and isinstance(value, list):
                mine[:] = value
            else:
                setattr(self, each.name, value)
        self.fill_names()

    # Method `Geometry.insert()`:
    def insert(self, point: tuple[float, float], edge: Edge) -> int:
        """Add a corner splitting an edge: it goes last in `points`,
        in the order made (`T.sa~6.11` #799), so no other corner is
        renumbered; it joins each polygon with the edge, a mark on
        the edge goes (#233), and an angle on it reaches the new
        corner (#797).

        Arguments:
        * `point` (`tuple[float, float]`): The new corner.
        * `edge` (`Edge`): The edge it splits.

        Returns:
        * (`int`): The new corner's index.
        """
        # A mark on the split edge goes (#233).
        self.explicit_angles()
        loops: list[list[int]] = self.loops()
        self.dimensions[:] = [
            dimension
            for dimension in self.dimensions
            if (found := mark_edge(dimension, len(self.points), loops)) is None
            or frozenset(found) != frozenset(edge)
        ]
        before: str = self.names[edge[0]]
        after: str = self.names[edge[1]]
        index: int = len(self.points)
        self.points.append(point)
        name: str = self.new_name()
        self.names.append(name)

        # Into each polygon with the split edge, between its ends.
        polygon: Polygon
        for polygon in self.polygons:
            corners: list[str] = polygon.vertices
            spot: int
            corner: str
            for spot, corner in enumerate(corners):
                if {corner, corners[spot - 1]} == {before, after}:
                    corners.insert(spot, name)
                    break

        # An angle along the split edge now reaches the new corner.
        dimension: Dimension
        for dimension in self.dimensions:
            if dimension.kind != ANGLE:
                continue
            if {dimension.start, dimension.start_to} == set(edge):
                dimension.start_to = index
            if {dimension.end, dimension.end_to} == set(edge):
                dimension.end_to = index
        return index

    # Method `Geometry.new_triangle()`:
    def new_triangle(self, first: int, second: int) -> str:
        """Add a polygon (`T.sa~6.11` #772): an equilateral triangle on
        the edge between two corners, outside the one polygon that has
        the edge, sharing the two; its third corner made last.

        Arguments:
        * `first` (`int`): One corner of the edge.
        * `second` (`int`): The other.

        Returns:
        * (`str`): The new polygon's name; "" when the two are not an
          edge of exactly one polygon (nothing is changed).
        """
        # The one polygon with the edge, and the edge as it walks it.
        found: list[tuple[list[int], Edge]] = [
            (loop, (corner, loop[(spot + 1) % len(loop)]))
            for loop in self.loops()
            for spot, corner in enumerate(loop)
            if {corner, loop[(spot + 1) % len(loop)]} == {first, second}
        ]
        if len(found) != 1:
            return ""
        loop: list[int]
        edge: Edge
        loop, edge = found[0]

        # Outside: right of the edge as a counterclockwise polygon walks
        # it (left for a clockwise one), at the equilateral height.
        ring: list[tuple[float, float]] = [self.points[at] for at in loop]
        area: float = sum(
            here[0] * there[1] - there[0] * here[1]
            for here, there in zip(ring, ring[1:] + ring[:1], strict=True)
        )
        start: tuple[float, float] = self.points[edge[0]]
        end: tuple[float, float] = self.points[edge[1]]
        side: float = (1.0 if area > 0.0 else -1.0) * math.sqrt(3.0) / 2.0
        apex: tuple[float, float] = (
            (start[0] + end[0]) / 2.0 + side * (end[1] - start[1]),
            (start[1] + end[1]) / 2.0 - side * (end[0] - start[0]),
        )
        self.points.append(apex)
        name: str = self.new_name()
        self.names.append(name)
        polygon: str = self.new_polygon_name()
        self.polygons.append(
            Polygon(polygon, [self.names[edge[1]], self.names[edge[0]], name])
        )
        return polygon

    # Method `Geometry.loop_with()`:
    def loop_with(self, corner: int) -> list[int]:
        """Return the first polygon's corners that has a corner.

        Arguments:
        * `corner` (`int`): The corner.

        Returns:
        * (`list[int]`): Its polygon's corners, in order; empty when
          no polygon has it.
        """
        return next((loop for loop in self.loops() if corner in loop), [])

    # Method `Geometry.new_circle()`:
    def new_circle(self, corner: int) -> str:
        """Add a circle (`T.sa~6.11` #789) standing on the first
        polygon through a corner: its center a new vertex at the
        polygon's middle, its diameter a sixth of the polygon's
        smaller side as drawn (`circle_diameter()`).

        Arguments:
        * `corner` (`int`): A corner of the polygon.

        Returns:
        * (`str`): The new circle's name; "" when no polygon has the
          corner (nothing changed).
        """
        loop: list[int] = self.loop_with(corner)
        if not loop:
            return ""
        ring: list[tuple[float, float]] = [self.points[at] for at in loop]
        xs: list[float] = [x for x, _ in ring]
        ys: list[float] = [y for _, y in ring]
        self.points.append((sum(xs) / len(xs), sum(ys) / len(ys)))
        center: str = self.new_name()
        self.names.append(center)
        span: float = min(max(xs) - min(xs), max(ys) - min(ys)) / 6.0
        name: str = self.new_circle_name()
        self.circles.append(Circle(name, center, self.circle_diameter(span)))
        self.circle_placed(name, self.polygons[self.loops().index(loop)].name)
        return name

    # Method `Geometry.circle_diameter()`:
    def circle_diameter(self, span: float) -> str:
        """Return a new circle's diameter as its file writes it: grid
        steps here; an application's own units in its subclass.

        Arguments:
        * `span` (`float`): The diameter, in drawing steps.

        Returns:
        * (`str`): The diameter's text.
        """
        return f"{span:.4g}"

    # Method `Geometry.circle_placed()`:
    def circle_placed(self, name: str, polygon: str) -> None:
        """Note that a new circle stands on a polygon (nothing here; an
        application may make it the polygon's child).

        Arguments:
        * `name` (`str`): The circle's name.
        * `polygon` (`str`): The polygon's name.
        """

    # Method `Geometry.forget_vertex()`:
    def forget_vertex(self, gone: str) -> None:
        """Take away the circles about a deleted vertex, what stood on
        them standing on their parents (`T.sa~6.11` #861); an
        application drops its own things too.

        Arguments:
        * `gone` (`str`): The vertex's name.
        """
        circle: Circle
        for circle in [each for each in self.circles if each.center == gone]:
            self.circles.remove(circle)
            self.drop_shape(circle.name, circle.on)
        self.change_anchors(gone, "")

    # Method `Geometry.explicit_angles()`:
    def explicit_angles(self) -> None:
        """Give every angle's edges both their corners, so that none
        relies on the next corner in `points` while corners come and
        go (#799)."""
        count: int = len(self.points)
        dimension: Dimension
        for dimension in self.dimensions:
            if dimension.kind != ANGLE:
                continue
            first: Edge
            second: Edge
            first, second = angle_edges(dimension, count)
            dimension.start_to = first[1]
            dimension.end_to = second[1]

    # Method `Geometry.remove()`:
    def remove(self, index: int) -> None:
        """Remove a corner, with the dimensions that measure it, and
        what `forget_vertex()` drops with it.

        Arguments:
        * `index` (`int`): The corner.
        """
        # An angle's edge reaching the corner reaches on, to the
        # corner after it in its polygon (#45, #797).
        self.explicit_angles()
        ahead: int = self.neighbours(index)[1]
        dimension: Dimension
        for dimension in self.dimensions:
            if dimension.kind == ANGLE:
                if dimension.start_to == index:
                    dimension.start_to = ahead
                if dimension.end_to == index:
                    dimension.end_to = ahead
        # An edge shrunk to a corner goes, as one measuring the corner.
        self.dimensions[:] = [
            dimension
            for dimension in self.dimensions
            if dimension.kind != ANGLE
            or (
                dimension.start != dimension.start_to
                and dimension.end != dimension.end_to
            )
        ]
        del self.points[index]
        gone: str = self.names.pop(index)
        polygon: Polygon
        for polygon in self.polygons:
            if gone in polygon.vertices:
                polygon.vertices.remove(gone)
        self.forget_vertex(gone)
        self.dimensions[:] = [
            dimension
            for dimension in self.dimensions
            if index
            not in (
                dimension.start,
                dimension.end,
                dimension.start_to,
                dimension.end_to,
            )
        ]
        for dimension in self.dimensions:
            if dimension.start > index:
                dimension.start -= 1
            if dimension.end > index:
                dimension.end -= 1
            if dimension.start_to > index:
                dimension.start_to -= 1
            if dimension.end_to > index:
                dimension.end_to -= 1

    # Method `Geometry.neighbours()`:
    def neighbours(self, corner: int) -> tuple[int, int]:
        """Return the corners before and after one, in the first
        polygon through it.

        Arguments:
        * `corner` (`int`): The corner's index.

        Returns:
        * (`tuple[int, int]`): The corners before and after it; the
          neighbours in `points` when no polygon has it.
        """
        loop: list[int]
        for loop in self.loops():
            if corner in loop:
                spot: int = loop.index(corner)
                return loop[spot - 1], loop[(spot + 1) % len(loop)]
        count: int = len(self.points)
        return (corner - 1) % count, (corner + 1) % count

    # Method `Geometry.new_name()`:
    def new_name(self) -> str:
        """Return a name for a new corner.

        Returns:
        * (`str`): The next `V` number above every one given
          (`T.ge~4` #u43a).
        """
        name: str
        for name in self.names:
            self.given(name)
        return self.next_name("V")

    # Method `Geometry.mirrored()`:
    def mirrored(self) -> bool:
        """Return whether the drawing has a mirror half about the Y
        axis (`T.ge~4` #S6): never in the base; a subclass that
        revolves says so.

        Returns:
        * (`bool`): `False`.
        """
        return False


# Function `look_lines()`:
def look_lines(geometry: Geometry) -> list[str]:
    """Return the TOML lines of a drawing's looks, labels and arrows
    (`T.ge~4` #S7); none when it has none.

    Arguments:
    * `geometry` (`Geometry`): The drawing.

    Returns:
    * (`list[str]`): The lines.
    """
    lines: list[str] = []
    style: Style
    for style in geometry.styles:
        lines += [
            "",
            "[[styles]]",
            f"shape = {toml_string(style.shape)}",
            f"stroke = {toml_string(style.stroke)}",
            f"fill = {toml_string(style.fill)}",
            f"line = {toml_string(style.line.value)}",
            f"width = {toml_number(style.width)}",
        ]
        if style.rounding > 0.0:
            lines.append(f"rounding = {toml_number(style.rounding)}")
    label: Label
    for label in geometry.labels:
        lines += [
            "",
            "[[labels]]",
            f"name = {toml_string(label.name)}",
            f"text = {toml_string(label.text)}",
            f"at = {toml_pair(label.at)}",
            f"height = {toml_number(label.height)}",
            f"color = {toml_string(label.color)}",
            f"width = {toml_number(label.width)}",
            f"slant = {toml_number(label.slant)}",
        ]
        if label.inside:
            lines.append(f"inside = {toml_string(label.inside)}")
    arrow: Arrow
    for arrow in geometry.arrows:
        lines += [
            "",
            "[[arrows]]",
            f"name = {toml_string(arrow.name)}",
            f"start = {toml_pair(arrow.start)}",
            f"end = {toml_pair(arrow.end)}",
            f"color = {toml_string(arrow.color)}",
            f"width = {toml_number(arrow.width)}",
            f"heads = {toml_string(arrow.heads.value)}",
        ]
        end: str
        shape: str
        for end, shape in (
            ("start_on", arrow.start_on),
            ("end_on", arrow.end_on),
        ):
            if shape:
                lines.append(f"{end} = {toml_string(shape)}")
    return lines


# Function `given_lines()`:
def given_lines(geometry: Geometry) -> list[str]:
    """Return the TOML line of a drawing's `names_given` (`T.ge~4`
    #u43a); none when nothing was named.

    Arguments:
    * `geometry` (`Geometry`): The drawing, every thing named.

    Returns:
    * (`list[str]`): The line, or none.
    """
    if not geometry.names_given:
        return []
    counts: str = ", ".join(
        f"{prefix} = {number}"
        for prefix, number in sorted(geometry.names_given.items())
    )
    return [f"names_given = {{ {counts} }}"]


# Function `toml_pair()`:
def toml_pair(point: tuple[float, float]) -> str:
    """Return a point as a TOML array.

    Arguments:
    * `point` (`tuple[float, float]`): The point.

    Returns:
    * (`str`): `[x, y]`.
    """
    return f"[{toml_number(point[0])}, {toml_number(point[1])}]"


# Function `shape_lines()`:
def shape_lines(geometry: Geometry) -> list[str]:
    """Return the corners, polygons and circles as TOML lines, in a
    fixed order.

    Arguments:
    * `geometry` (`Geometry`): The drawing.

    Returns:
    * (`list[str]`): The lines, each table after a blank line.
    """
    # The corners, by name.
    lines: list[str] = []
    geometry.fill_names()
    name: str
    x: float
    y: float
    for name, (x, y) in zip(geometry.names, geometry.points, strict=True):
        lines += [
            "",
            "[[vertices]]",
            f"name = {toml_string(name)}",
            f"at = [{toml_number(x)}, {toml_number(y)}]",
        ]

    # The polygons, then the circles.
    geometry.fill_polygons()
    polygon: Polygon
    for polygon in geometry.polygons:
        lines += [
            "",
            "[[polygons]]",
            f"name = {toml_string(polygon.name)}",
            "vertices = ["
            + ", ".join(toml_string(name) for name in polygon.vertices)
            + "]",
        ]
        if polygon.on:
            lines.append(f"on = {toml_string(polygon.on)}")
    circle: Circle
    for circle in geometry.circles:
        lines += [
            "",
            "[[circles]]",
            f"name = {toml_string(circle.name)}",
            f"center = {toml_string(circle.center)}",
            f"diameter = {toml_string(circle.diameter)}",
        ]
        if circle.on:
            lines.append(f"on = {toml_string(circle.on)}")
    return lines


# Function `letter_scope_problems()`:
def letter_scope_problems(geometry: Geometry) -> list[str]:
    """Return what breaks the letters' scopes (`T.sa~6.11` #783b): a
    polygon's letter is seen only by its own polygon's corners,
    dimensions and letters; a drawing's own formula never uses one;
    a tool's field (`key`) is never internal.

    Arguments:
    * `geometry` (`Geometry`): The drawing.

    Returns:
    * (`list[str]`): The problems, a line each.
    """
    owners: dict[str, str] = {
        letter.letter: letter.polygon for letter in geometry.letters
    }
    problems: list[str] = _letter_problems(geometry.letters, owners)
    corners: dict[str, set[int]] = {
        polygon.name: set(loop)
        for polygon, loop in zip(
            geometry.polygons, geometry.loops(), strict=True
        )
    }
    letter: Letter
    for letter in geometry.letters:
        if letter.polygon and letter.polygon not in corners:
            problems.append(
                f"{letter.letter}: polygon {letter.polygon!r} is not one"
            )
    dimension: Dimension
    for dimension in geometry.dimensions:
        owner: str = owners.get(dimension.letter, "")
        if not owner or owner not in corners:
            continue
        ends: set[int] = {
            end
            for end in (
                dimension.start,
                dimension.end,
                dimension.start_to,
                dimension.end_to,
            )
            if end >= 0
        }
        if not ends <= corners[owner]:
            problems.append(
                f"{dimension.letter}: polygon {owner}'s letter measures"
                " corners of another"
            )
    return problems


# Function `_letter_problems()`:
def _letter_problems(
    letters: list[Letter], owners: dict[str, str]
) -> list[str]:
    """Return what breaks the letters' own scopes (#783b): a tool's
    field never internal, a formula never using another polygon's
    letter.

    Arguments:
    * `letters` (`list[Letter]`): The letters.
    * `owners` (`dict[str, str]`): Each letter's polygon ("" for the
      drawing's own).

    Returns:
    * (`list[str]`): The problems, a line each.
    """
    problems: list[str] = []
    letter: Letter
    for letter in letters:
        if letter.key and (letter.internal or letter.polygon):
            problems.append(
                f"{letter.letter}: a tool's field ({letter.key}) is never"
                " internal"
            )
        name: str
        for name in formula_names(letter.formula):
            if owners.get(name, "") not in ("", letter.polygon):
                problems.append(
                    f"{letter.letter}: its formula uses {name}, polygon"
                    f" {owners[name]}'s"
                )
    return problems


# Function `letter_lines()`:
def letter_lines(letter: Letter) -> list[str]:
    """Return a letter's table, its optional fields only when set.

    Arguments:
    * `letter` (`Letter`): The letter.

    Returns:
    * (`list[str]`): Its lines, a blank one first.
    """
    lines: list[str] = ["", f"[letters.{letter.letter}]"]
    if letter.key:
        lines.append(f"key = {toml_string(letter.key)}")
    lines += [
        f"name = {toml_string(letter.name)}",
        (
            f"formula = {toml_string(letter.formula)}"
            if letter.formula
            else f"default = {toml_string(letter.default)}"
        ),
        f"help = {toml_string(letter.help)}",
    ]
    if letter.fillet:
        lines.append("fillet = true")
    if letter.polygon:
        lines.append(f"polygon = {toml_string(letter.polygon)}")
    elif letter.internal:
        lines.append("internal = true")
    return lines


# Function `dimension_lines()`:
def dimension_lines(dimension: Dimension, geometry: Geometry) -> list[str]:
    """Return a dimension's table, its optional fields only when set.

    Arguments:
    * `dimension` (`Dimension`): The dimension.
    * `geometry` (`Geometry`): Its drawing, for the corners' names.

    Returns:
    * (`list[str]`): Its lines, a blank one first.
    """
    lines: list[str] = [
        "",
        "[[dimensions]]",
        f"letter = {toml_string(dimension.letter)}",
        f"kind = {toml_string(dimension.kind)}",
        f"from = {toml_string(end_name(geometry, dimension, 0))}",
        f"to = {toml_string(end_name(geometry, dimension, 1))}",
        f"offset = {toml_number(dimension.offset)}",
        f"along = {toml_number(dimension.along)}",
    ]
    if dimension.kind == ANGLE:
        lines.append(f"rays = [{dimension.rays[0]}, {dimension.rays[1]}]")
    if dimension.font_step:
        lines.append(f"font_step = {dimension.font_step}")
    if dimension.moved != (0.0, 0.0):
        lines.append(
            f"moved = [{toml_number(dimension.moved[0])},"
            f" {toml_number(dimension.moved[1])}]"
        )
    if dimension.places:
        places: str = ", ".join(
            f"[{toml_string(kind)}, {toml_number(offset)},"
            f" {toml_number(along)}]"
            for kind, offset, along in dimension.places
        )
        lines.append(f"places = [{places}]")
    return lines


# Function `end_name()`:
def end_name(geometry: Geometry, dimension: Dimension, which: int) -> str:
    """Return a dimension's end as a file names it: a corner, or for
    an angle an edge as `V2-V3` (#797), or a word.

    Arguments:
    * `geometry` (`Geometry`): Its drawing, for the corners' names.
    * `dimension` (`Dimension`): The dimension.
    * `which` (`int`): 0 for `from`, 1 for `to`.

    Returns:
    * (`str`): The name.
    """
    end: int = (dimension.start, dimension.end)[which]
    if dimension.kind != ANGLE or end in ENDS:
        return geometry.name(end)
    reached: int = (dimension.start_to, dimension.end_to)[which]
    if reached < 0:
        reached = (end + 1) % len(geometry.points)
    return f"{geometry.name(end)}-{geometry.name(reached)}"


# Class `GeometryReader`:
@dataclass(slots=True)
# A reader keeps a method per part of a file it reads.
# pylint: disable-next=too-many-public-methods
class GeometryReader:
    """Reads a file's corners, polygons and circles, noting each
    problem; an application's reader extends it.

    Attributes:
    * `source` (`str`): The file's name, for messages.
    * `corners` (`dict[str, int]`): Each corner's index by its name.
    * `problems` (`list[str]`): What is wrong, a line each.

    Constructor:
    * `GeometryReader(source)`
    """

    # Constructor arguments:
    source: str = field(init=True)

    # Remaining attributes (alphabetized):
    corners: dict[str, int] = field(init=False, default_factory=dict)
    problems: list[str] = field(init=False, default_factory=list)

    # Method `GeometryReader.shown_dimensions()`:
    def shown_dimensions(self, data: dict[str, object]) -> bool:
        """Read whether the dimensions are drawn in the `.svg`
        (`show_dimensions`, `T.ge~4` #m58; shown when not said).

        Arguments:
        * `data` (`dict[str, object]`): The file's top table.

        Returns:
        * (`bool`): Whether they are shown.
        """
        shown: object = data.get("show_dimensions", True)
        if not isinstance(shown, bool):
            self.note("show_dimensions", "is not true or false")
            return True
        return shown

    # Method `GeometryReader.tables()`:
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

    # Method `GeometryReader.color()`:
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

    # Method `GeometryReader.positive()`:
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

    # Method `GeometryReader.point()`:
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

    # Method `GeometryReader.styles()`:
    def styles(self, found: object, geometry: Geometry) -> None:
        """Read the shapes' looks: each a shape that exists, once.

        Arguments:
        * `found` (`object`): The file's `styles`.
        * `geometry` (`Geometry`): Given the good ones.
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
                geometry.shape_names()
            ):
                self.note(where, f"shape = {shape!r}: is not a shape")
            elif any(each.shape == shape for each in geometry.styles):
                self.note(where, f"shape = {shape!r}: is styled twice")
            elif line not in [each.value for each in LineStyle]:
                self.note(
                    where,
                    f"line = {line!r}: is not "
                    + ", ".join(each.value for each in LineStyle),
                )
            else:
                geometry.styles.append(
                    Style(
                        shape,
                        self.color(where, table, "stroke", empty=False),
                        self.color(where, table, "fill", empty=True),
                        LineStyle(line),
                        self.positive(where, table, "width"),
                        self.rounding(where, table),
                    )
                )

    # Method `GeometryReader.labels()`:
    def labels(self, found: object, geometry: Geometry) -> None:
        """Read the labels: each its `text` and `at`.

        Arguments:
        * `found` (`object`): The file's `labels`.
        * `geometry` (`Geometry`): Given the good ones.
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
                geometry.labels.append(
                    Label(
                        text,
                        at,
                        self.positive(where, table, "height"),
                        self.color(where, table, "color", empty=False),
                        self.positive(where, table, "width"),
                        float(slant),  # type: ignore[arg-type]  # Checked.
                        self.shape(where, table, "inside", geometry),
                        self.thing_name(where, table),
                    )
                )
        geometry.fill_names()  # Counted, a copy renamed (`T.ge~4` #u43a).

    # Method `GeometryReader.arrows()`:
    def arrows(self, found: object, geometry: Geometry) -> None:
        """Read the arrows: each its `start` and `end`.

        Arguments:
        * `found` (`object`): The file's `arrows`.
        * `geometry` (`Geometry`): Given the good ones.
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
                geometry.arrows.append(
                    Arrow(
                        start,
                        end,
                        self.color(where, table, "color", empty=False),
                        self.positive(where, table, "width"),
                        Heads(heads),
                        self.shape(where, table, "start_on", geometry),
                        self.shape(where, table, "end_on", geometry),
                        self.thing_name(where, table),
                    )
                )
        geometry.fill_names()  # Counted, a copy renamed (`T.ge~4` #u43a).

    # Method `GeometryReader.thing_name()`:
    def thing_name(self, where: str, table: dict[str, object]) -> str:
        """Return a label's or an arrow's `name` (`T.ge~4` #u43a; ""
        when absent, given one when the drawing is made), noting one
        that is not text.

        Arguments:
        * `where` (`str`): The entry, for messages.
        * `table` (`dict[str, object]`): Its table.

        Returns:
        * (`str`): The name, or "".
        """
        name: object = table.get("name", "")
        if not isinstance(name, str):
            self.note(where, f"name = {name!r}: is not text")
            return ""
        return name.strip()

    # Method `GeometryReader.names_given()`:
    def names_given(self, found: object) -> dict[str, int]:
        """Read `names_given` (`T.ge~4` #u43a): each letter's highest
        number given; a bad entry is noted and left out.

        Arguments:
        * `found` (`object`): The file's `names_given`.

        Returns:
        * (`dict[str, int]`): The counts.
        """
        given: dict[str, int] = {}
        if not isinstance(found, dict):
            self.note("names_given", "is not a table")
            return given
        prefix: object
        number: object
        for prefix, number in found.items():
            if (
                not isinstance(number, int)
                or isinstance(number, bool)
                or number < 0
            ):
                self.note(
                    "names_given", f"{prefix} = {number!r}: is not a count"
                )
            else:
                given[str(prefix)] = number
        return given

    # Method `GeometryReader.rounding()`:
    def rounding(self, where: str, table: dict[str, object]) -> float:
        """Return how far a shape's corners are rounded (`T.ge~4`
        #m55; 0 when absent), noting a bad one.

        Arguments:
        * `where` (`str`): The entry (`styles[1]`).
        * `table` (`dict[str, object]`): Its table.

        Returns:
        * (`float`): The rounding, 0 or more (0 when bad).
        """
        value: object = table.get("rounding", 0.0)
        if is_number(value) and float(value) >= 0.0:  # type: ignore[arg-type]  # Checked.
            return float(value)  # type: ignore[arg-type]  # Checked.
        self.note(where, f"rounding = {value!r}: is not a number, 0 or more")
        return 0.0

    # Method `GeometryReader.shape()`:
    def shape(
        self,
        where: str,
        table: dict[str, object],
        key: str,
        geometry: Geometry,
    ) -> str:
        """Return the shape a label or an arrow's end is on (`T.ge~4`
        #m50, #m51), noting one that is not a shape.

        Arguments:
        * `where` (`str`): The entry (`arrows[2]`).
        * `table` (`dict[str, object]`): Its table.
        * `key` (`str`): The key (`inside`, `start_on`, `end_on`).
        * `geometry` (`Geometry`): Its shapes, read already.

        Returns:
        * (`str`): The shape's name; "" for none, or a bad one.
        """
        value: object = table.get(key, "")
        if value == "":
            return ""
        anchor: Anchor = Anchor()
        if isinstance(value, str):
            try:
                anchor = Anchor.parse(value)
            except BindingError:
                pass
        match anchor.place:
            case Place.SHAPE if anchor.name in geometry.shape_names():
                return anchor.text()
            case Place.CORNER if anchor.name in geometry.names:
                return anchor.text()
            case Place.EDGE if {anchor.name, anchor.to} <= set(geometry.names):
                return anchor.text()
            case _:
                pass
        self.note(where, f"{key} = {value!r}: is not a shape, corner or edge")
        return ""

    # Method `GeometryReader.note()`:
    def note(self, where: str, problem: str) -> None:
        """Note one problem.

        Arguments:
        * `where` (`str`): The entry (`polygons[2]`).
        * `problem` (`str`): What is wrong with it.
        """
        self.problems.append(f"{self.source}: {where}: {problem}")

    # Method `GeometryReader.reserved()`:
    def reserved(self) -> tuple[str, ...]:
        """Return the words a vertex may not be named (none here).

        Returns:
        * (`tuple[str, ...]`): The words.
        """
        return ()

    # Method `GeometryReader.shape_refused()`:
    def shape_refused(
        self, _kind: str, _where: str, _table: dict[str, object]
    ) -> bool:
        """Return whether a shape's table is refused by the
        application, its problem noted (none here).

        Arguments:
        * `_kind` (`str`): `"polygons"` or `"circles"`.
        * `_where` (`str`): The entry (`polygons[2]`).
        * `_table` (`dict[str, object]`): Its table.

        Returns:
        * (`bool`): Whether it is refused.
        """
        return False

    # Method `GeometryReader.vertices()`:
    def vertices(
        self, found: object, names: list[str]
    ) -> list[tuple[float, float]]:
        """Read the named corners: at least 3, each `name` (unique,
        not a reserved word) and `at = [x, y]`.

        Arguments:
        * `found` (`object`): The file's `vertices`.
        * `names` (`list[str]`): Given the good ones' names.

        Returns:
        * (`list[tuple[float, float]]`): The good ones' places.
        """
        points: list[tuple[float, float]] = []
        if not isinstance(found, list):
            self.note("vertices", "is not a list of tables")
            return points
        index: int
        table: object
        for index, table in enumerate(found):
            where: str = f"vertices[{index}]"
            if not isinstance(table, dict):
                self.note(where, "is not a table")
                continue
            name: object = table.get("name")
            at: object = table.get("at")
            if not (
                isinstance(at, list)
                and len(at) == 2
                and all(is_number(value) for value in at)
            ):
                self.note(where, "needs at = [x, y]")
            elif not isinstance(name, str) or not VERTEX_NAME.fullmatch(name):
                self.note(
                    where,
                    f"name = {name!r}: not a letter, then"
                    " letters, digits or _",
                )
            elif name in self.reserved():
                self.note(where, f"name = {name!r}: is an end's word")
            elif name in self.corners:
                self.note(where, f"name = {name!r}: is used twice")
            else:
                self.corners[name] = len(points)
                names.append(name)
                points.append((float(at[0]), float(at[1])))
        if len(found) < 3:
            self.note("vertices", f"has {len(found)} corners; 3 at least")
        return points

    # Method `GeometryReader.polygons()`:
    def polygons(self, found: object, geometry: Geometry) -> None:
        """Read the polygons: at least one; each a unique `name` and 3
        or more of the vertices by name, none twice.

        Arguments:
        * `found` (`object`): The file's `polygons`.
        * `geometry` (`Geometry`): Given the good ones.
        """
        if not isinstance(found, list) or not found:
            self.note("polygons", "needs at least one [[polygons]] table")
            return
        index: int
        table: object
        for index, table in enumerate(found):
            where: str = f"polygons[{index}]"
            if not isinstance(table, dict):
                self.note(where, "is not a table")
                continue
            name: object = table.get("name")
            vertices: object = table.get("vertices")
            if not isinstance(name, str) or not VERTEX_NAME.fullmatch(name):
                self.note(
                    where,
                    f"name = {name!r}: not a letter, then"
                    " letters, digits or _",
                )
            elif any(each.name == name for each in geometry.polygons):
                self.note(where, f"name = {name!r}: is used twice")
            elif self.shape_refused("polygons", where, table):
                pass
            elif not (
                isinstance(vertices, list)
                and len(vertices) >= 3
                and all(vertex in self.corners for vertex in vertices)
                and len(set(vertices)) == len(vertices)
            ):
                self.note(
                    where,
                    "needs vertices: 3 or more of the"
                    " vertices' names, none twice",
                )
            else:
                geometry.polygons.append(
                    Polygon(
                        name, list(vertices), self.parent_named(where, table)
                    )
                )

    # Method `GeometryReader.circles()`:
    def circles(self, found: object, geometry: Geometry) -> None:
        """Read the circles: each a unique `name`, a `center` vertex
        and a `diameter`.

        Arguments:
        * `found` (`object`): The file's `circles`.
        * `geometry` (`Geometry`): Given the good ones.
        """
        if not isinstance(found, list):
            self.note("circles", "is not a list of tables")
            return
        index: int
        table: object
        for index, table in enumerate(found):
            where: str = f"circles[{index}]"
            if not isinstance(table, dict):
                self.note(where, "is not a table")
                continue
            name: object = table.get("name")
            center: object = table.get("center")
            diameter: object = table.get("diameter")
            if not isinstance(name, str) or not VERTEX_NAME.fullmatch(name):
                self.note(
                    where,
                    f"name = {name!r}: not a letter, then"
                    " letters, digits or _",
                )
            elif name in geometry.shape_names():
                self.note(where, f"name = {name!r}: is used twice")
            elif self.shape_refused("circles", where, table):
                pass
            elif not isinstance(center, str) or center not in self.corners:
                self.note(where, f"center = {center!r}: is not a vertex")
            elif not isinstance(diameter, str) or not diameter.strip():
                self.note(where, f"diameter = {diameter!r}: is not a formula")
            else:
                geometry.circles.append(
                    Circle(
                        name, center, diameter, self.parent_named(where, table)
                    )
                )

    # Method `GeometryReader.parent_named()`:
    def parent_named(self, where: str, table: dict[str, object]) -> str:
        """Read the shape a shape stands on, `on` (checked against the
        shapes by `parents_check()`, once all are read).

        Arguments:
        * `where` (`str`): The shape's table, for messages.
        * `table` (`dict[str, object]`): Its table.

        Returns:
        * (`str`): The parent's name; "" for none or a bad one (noted).
        """
        on: object = table.get("on", "")
        if not isinstance(on, str):
            self.note(where, f"on = {on!r}: is not a shape's name")
            return ""
        return on

    # Method `GeometryReader.parents_check()`:
    def parents_check(self, geometry: Geometry) -> None:
        """Check what the shapes stand on: each a shape, never in a
        loop; a bad one is noted and dropped.

        Arguments:
        * `geometry` (`Geometry`): The drawing, its shapes read.
        """
        shapes: set[str] = geometry.shape_names()
        shape: Polygon | Circle
        for shape in geometry.shapes():
            if shape.on and shape.on not in shapes:
                self.note(shape.name, f"on = {shape.on!r}: is not a shape")
                shape.on = ""
        parents: dict[str, str] = geometry.parents()
        name: str
        parent: str
        for name, parent in parents.items():
            seen: set[str] = {name}
            while parent:
                if parent in seen:
                    self.note(name, "its parents go round in a loop")
                    geometry.set_parent(name, "")
                    break
                seen.add(parent)
                parent = parents[parent]

    # Method `GeometryReader.letters()`:
    def letters(self, found: object) -> list[Letter]:
        """Read the letters: `name`, `default` (or `formula`, #430),
        `help`, maybe `fillet`.  Formula letters' values are worked
        out.

        Arguments:
        * `found` (`object`): The file's `letters`.

        Returns:
        * (`list[Letter]`): The good ones, in the file's order.
        """
        letters: list[Letter] = []
        if not isinstance(found, dict):
            self.note("letters", "is not a table of tables")
            return letters
        name: str
        table: object
        for name, table in found.items():
            # A formula letter has a `formula` in place of `default`.
            formula: object = (
                table.get("formula", "") if isinstance(table, dict) else ""
            )
            texts: list[object] = [
                table.get(key) if isinstance(table, dict) else None
                for key in ("name", "default", "help")
            ]
            if isinstance(formula, str) and formula and texts[1] is None:
                texts[1] = ""
            fillet: object = (
                table.get("fillet", False)
                if isinstance(table, dict)
                else False
            )
            key: object = (
                table.get("key", "") if isinstance(table, dict) else ""
            )
            polygon: object = (
                table.get("polygon", "") if isinstance(table, dict) else ""
            )
            internal: object = (
                table.get("internal", False)
                if isinstance(table, dict)
                else False
            )
            if not isinstance(polygon, str):
                self.note(f"letters.{name}.polygon", "is not a name")
            elif not isinstance(internal, bool):
                self.note(f"letters.{name}.internal", "is not true or false")
            elif not isinstance(key, str) or (
                key and not re.fullmatch("[a-z][a-z0-9_]*", key)
            ):
                self.note(f"letters.{name}.key", "is not a field's name")
            elif not isinstance(fillet, bool):
                self.note(f"letters.{name}.fillet", "is not true or false")
            elif not isinstance(formula, str):
                self.note(f"letters.{name}.formula", "is not text")
            elif all(isinstance(text, str) for text in texts):
                letters.append(
                    Letter(
                        name,
                        str(texts[0]),
                        str(texts[1]),
                        str(texts[2]),
                        fillet,
                        formula,
                        key=key,
                        polygon=polygon,
                        internal=internal or bool(polygon),
                    )
                )
            else:
                self.note(
                    f"letters.{name}",
                    "needs name, default (or formula) and help (text)",
                )
        refresh_formulas(letters)
        return letters

    # Method `GeometryReader.dimension()`:
    def dimension(
        self, where: str, table: object, geometry: Geometry
    ) -> Dimension | None:
        """Read one dimension, its ends checked against the corners.

        Arguments:
        * `where` (`str`): The entry, for messages.
        * `table` (`object`): Its table.
        * `geometry` (`Geometry`): The corners and letters read so far.

        Returns:
        * (`Dimension | None`): It, or `None` when it is bad.
        """
        if not isinstance(table, dict):
            self.note(where, "is not a table")
            return None
        count: int = len(self.problems)
        kind: object = table.get("kind")
        if kind not in KINDS:
            self.note(where, f"kind {kind!r} is not one of {', '.join(KINDS)}")
        letter: object = table.get("letter")
        if letter != "" and letter not in {
            each.letter for each in geometry.letters
        }:
            # A mark is letterless (#233).
            self.note(where, f"letter {letter!r} is not in [letters]")
        ends: list[tuple[int, int]] = [
            self.end(where, key, table.get(key), kind == ANGLE)
            for key in ("from", "to")
        ]
        numbers: list[object] = [table.get("offset"), table.get("along")]
        if not all(is_number(value) for value in numbers):
            self.note(where, "needs numbers for offset and along")
        rays: object = table.get("rays", [1, 1])
        if not (
            isinstance(rays, list)
            and len(rays) == 2
            and all(ray in (1, -1) for ray in rays)
        ):
            self.note(where, "rays must be two of 1 and -1")
        step: object = table.get("font_step", 0)
        if not isinstance(step, int) or isinstance(step, bool):
            self.note(where, "font_step is not a whole number")
        moved: object = table.get("moved", [0.0, 0.0])
        if not (
            isinstance(moved, list)
            and len(moved) == 2
            and all(is_number(value) for value in moved)
        ):
            self.note(where, "moved must be two numbers")
            moved = [0.0, 0.0]
        places: tuple[tuple[str, float, float], ...] = self.places(
            where, table.get("places", [])
        )
        if len(self.problems) > count:
            return None
        return Dimension(
            str(letter),
            str(kind),
            ends[0][0],
            ends[1][0],
            float(numbers[0]),  # type: ignore[arg-type]  # Checked.
            float(numbers[1]),  # type: ignore[arg-type]  # Checked.
            places,
            (int(rays[0]), int(rays[1])),  # type: ignore[index]  # Checked.
            int(step),  # type: ignore[call-overload]  # Checked.
            (float(moved[0]), float(moved[1])),
            ends[0][1],
            ends[1][1],
        )

    # Method `GeometryReader.end()`:
    def end(
        self,
        where: str,
        key: str,
        value: object,
        angle: bool,
    ) -> tuple[int, int]:
        """Read one end of a dimension: a corner by name or
        `"origin"`; for an angle, an edge by its corners' names,
        `"V2-V3"` (#797), or an axis.

        Arguments:
        * `where` (`str`): The entry, for messages.
        * `key` (`str`): `from` or `to`.
        * `value` (`object`): What the file has.
        * `angle` (`bool`): Whether the dimension is an angle.

        Returns:
        * (`tuple[int, int]`): The end, and for an angle's edge the
          corner it reaches (else -1); `ORIGIN` when bad (the problem
          is noted).
        """
        allowed: tuple[str, ...] = (
            ("x_axis", "y_axis") if angle else ("origin",)
        )
        if isinstance(value, str) and value in allowed:
            return {word: end for end, word in ENDS.items()}[value], -1
        if angle:
            names: list[str] = (
                value.split("-") if isinstance(value, str) else []
            )
            corners: list[int] = [
                self.corners[name] for name in names if name in self.corners
            ]
            if len(names) == 2 and len(corners) == 2:
                return corners[0], corners[1]
        else:
            corner: int | None = self.corner(value)
            if corner is not None:
                return corner, -1
        self.note(
            where,
            f"{key} = {value!r}: not "
            + ("an edge's corners, V1-V2," if angle else "a corner's name")
            + f" or {' or '.join(allowed)}",
        )
        return ORIGIN, -1

    # Method `GeometryReader.places()`:
    def places(
        self, where: str, found: object
    ) -> tuple[tuple[str, float, float], ...]:
        """Read a dimension's remembered places, `[kind, offset, along]`.

        Arguments:
        * `where` (`str`): The entry, for messages.
        * `found` (`object`): What the file has.

        Returns:
        * (`tuple[tuple[str, float, float], ...]`): The places.
        """
        places: list[tuple[str, float, float]] = []
        if not isinstance(found, list):
            found = [found]
        place: object
        for place in found:
            if (
                isinstance(place, list)
                and len(place) == 3
                and place[0] in KINDS
                and is_number(place[1])
                and is_number(place[2])
            ):
                places.append((place[0], float(place[1]), float(place[2])))
            else:
                self.note(
                    where, f"places: {place!r} is not [kind, offset, along]"
                )
        return tuple(places)

    # Method `GeometryReader.dimensions()`:
    def dimensions(self, found: object, geometry: Geometry) -> None:
        """Read the dimensions, after the letters and corners, then
        keep each angle's edge as the editor makes it.

        Arguments:
        * `found` (`object`): The file's `dimensions`.
        * `geometry` (`Geometry`): Given them.
        """
        if not isinstance(found, list):
            self.note("dimensions", "is not a list of tables")
            found = []
        index: int
        table: object
        for index, table in enumerate(found):
            dimension: Dimension | None = self.dimension(
                f"dimensions[{index}]", table, geometry
            )
            if dimension is not None:
                geometry.dimensions.append(dimension)

    # Method `GeometryReader.angle_edges()`:
    @staticmethod
    def angle_edges(geometry: Geometry) -> None:
        """Keep an angle's edge to the corner after it in `points` as
        -1, as the editor makes it and draws it (#797).

        Arguments:
        * `geometry` (`Geometry`): Its angles changed in place.
        """
        count: int = len(geometry.points)
        dimension: Dimension
        for dimension in geometry.dimensions:
            if dimension.kind == ANGLE and count:
                if dimension.start_to == (dimension.start + 1) % count:
                    dimension.start_to = -1
                if dimension.end_to == (dimension.end + 1) % count:
                    dimension.end_to = -1

    # Method `GeometryReader.corner()`:
    def corner(self, value: object) -> int | None:
        """Return the corner a file names, by its name.

        Arguments:
        * `value` (`object`): What the file has.

        Returns:
        * (`int | None`): Its index, or `None` when it is not one.
        """
        return self.corners.get(value) if isinstance(value, str) else None


# Function `is_number()`:
def is_number(value: object) -> bool:
    """Return whether a TOML value is a number (not a flag).

    Arguments:
    * `value` (`object`): The value.

    Returns:
    * (`bool`): Whether it is an `int` or a `float`.
    """
    return isinstance(value, (int, float)) and not isinstance(value, bool)


# Function `toml_string()`:
def toml_string(text: str) -> str:
    """Return text as a TOML basic string (JSON's escapes suit it).

    Arguments:
    * `text` (`str`): The text.

    Returns:
    * (`str`): The quoted string.
    """
    return json.dumps(text, ensure_ascii=False)


# Function `toml_number()`:
def toml_number(value: float) -> str:
    """Return a float as TOML, the shortest that reads back the same.

    Arguments:
    * `value` (`float`): The number.

    Returns:
    * (`str`): Its text.
    """
    return repr(float(value))
