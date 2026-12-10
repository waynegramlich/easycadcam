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

import json
import re
from dataclasses import dataclass, field

# A vertex's name: a letter, then letters, digits or `_`.
VERTEX_NAME: re.Pattern[str] = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

# The polygon a new drawing is given, through every corner (an
# application may name it otherwise, `Geometry.first_polygon()`).
FIRST_POLYGON: str = "P1"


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

    Constructor:
    * `Polygon(name, vertices)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    vertices: list[str] = field(init=True, default_factory=list)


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

    Constructor:
    * `Circle(name, center, diameter)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    center: str = field(init=True)
    diameter: str = field(init=True)


# Class `Geometry`:
@dataclass(slots=True)
class Geometry:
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

    Constructor:
    * `Geometry(points, names, polygons, circles, text_height, turns)`
    """

    # Constructor arguments:
    points: list[tuple[float, float]] = field(init=True, default_factory=list)
    names: list[str] = field(init=True, default_factory=list)
    polygons: list[Polygon] = field(init=True, default_factory=list)
    circles: list[Circle] = field(init=True, default_factory=list)
    text_height: float = field(init=True, default=0.0)
    turns: int = field(init=True, default=0)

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
        while len(self.names) < len(self.points):
            self.names.append(self.new_name())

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
        """Return `PREFIX2`, `PREFIX3`, ... the first not used by a
        polygon or circle.

        Arguments:
        * `prefix` (`str`): The name's letter.

        Returns:
        * (`str`): The name.
        """
        used: set[str] = self.shape_names()
        number: int = 2
        while f"{prefix}{number}" in used:
            number += 1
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

    # Method `Geometry.rename_shape()`:
    def rename_shape(self, old: str, new: str) -> None:
        """Follow a shape's new name in what refers to it (nothing
        here; a subclass adds its own).

        Arguments:
        * `old` (`str`): Its name before.
        * `new` (`str`): Its name now.
        """

    # Method `Geometry.drop_shape()`:
    def drop_shape(self, shape: str) -> None:
        """Forget what refers to a deleted shape (nothing here; a
        subclass adds its own).

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.
        """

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
        * (`str`): The next `V` number above every name used.
        """
        number: int = max(
            (
                int(name[1:])
                for name in self.names
                if name[:1] == "V" and name[1:].isdigit()
            ),
            default=0,
        )
        return f"V{number + 1}"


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
    circle: Circle
    for circle in geometry.circles:
        lines += [
            "",
            "[[circles]]",
            f"name = {toml_string(circle.name)}",
            f"center = {toml_string(circle.center)}",
            f"diameter = {toml_string(circle.diameter)}",
        ]
    return lines


# Class `GeometryReader`:
@dataclass(slots=True)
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
                geometry.polygons.append(Polygon(name, list(vertices)))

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
                geometry.circles.append(Circle(name, center, diameter))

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
