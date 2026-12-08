"""Outline files (`T.oe~6.2` #S4): an outline as TOML, no Qt.

An outline drawn in the editor is kept in the shop as
`tools/NAME.outline.toml` (#31), under version control, so each field
always comes out in the same order and a `git diff` shows only what
changed (#92).  The layout (#91):

```toml
kind = "outline"
revolve = true

[letters.A]
name = "Half point angle"
default = "59 deg"
help = ""

[[vertices]]
name = "V1"
at = [0.0, 0.0]

[[dimensions]]
letter = "A"
kind = "angle"
from = "V1"
to = "y_axis"
offset = 0.6
along = 0.5
rays = [1, 1]
```

Positions (`at`, `offset`, `along`) are as drawn, in unitless grid
steps; sizes come from the letters.  Since version 3 (`T.sfoe~6.4`
#280) a `text_height` (grid steps) sets the diagram's lettering,
written once [All Fonts +] or [All Fonts -] sets it (absent: picked
from the outline's size), and a dimension's `font_step` its own
letter's ([Font +], [Font -]; absent: 0).  A mark's `moved`
(`[dx, dy]`, #317; absent: `[0, 0]`) is how far the user dragged
its box.  `turns` (#300, 1 to 3;
absent: 0) shows the drawing turned that many quarter turns
clockwise, its letters upright; the file keeps the tool's axis
along Y.  Since version 4 (#290) `[[holes]]` hold round holes:
`kind` `"plain"` (`letter` its diameter) or `"counterbored"`
(`letter` its socket head cap screw's size, the holes from
`screws.py`, #328), `at` its center as drawn, and, written only
when they differ from the table, `clearance`, `counterbore` and
`depth` (lengths with units).  Since version 5 (`T.sa~6.11`
#787) the corners are `[[vertices]]`, each with a `name` (earlier
files had `[[points]]`, by index).  A dimension's `from` and `to`
are a corner's name or `"origin"`, and for an angle an edge (by the
corner it leaves) or `"x_axis"` / `"y_axis"`; a hide strip's `below`
and `above` are corners' names.  For a flat outline (`T.sa~6.11`
#766, #789) a polygon may name its `parent` polygon and its `z`, the
height it ends at (a formula in the letters): it is extruded from its
parent's `z` to its own, up to add material, down to cut it away,
and lies wholly inside its parent (#790).  `[[circles]]` are round
polygons for holes and pegs: a `name`, a `role`, a `center` vertex,
a `diameter` (a formula) and, like a polygon, a `parent` and `z`.
`[[cuts]]` are cut lines (#776, #861): a `name` (`A` for "SECTION
A-A") and three `vertices`, its two ends and a point on the side the
section looks toward; they need no dimensions.
"""

import json
import re
import tomllib
from dataclasses import dataclass, field
from enum import StrEnum

from overlay_tree_gui import formats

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
)
from .hides import Hide
from .letters import Letter
from .values import formula_names, refresh_formulas

# The words a file uses for the points that are not corners.
ENDS: dict[int, str] = {
    ORIGIN: "origin",
    X_AXIS: "x_axis",
    Y_AXIS: "y_axis",
}


# A hide strip's axis, as written (`HIDE_X`, `HIDE_Y`).
AXES: tuple[str, ...] = ("x", "y")

# The file format's version: 2 since marks (#233), 3 since text sizes
# (`T.sfoe~6.4` #280), 4 since holes (#290), 5 since named vertices
# (`T.sa~6.11` #787), 6 since several polygons (#765), 7 since levels
# (#905: shapes are 2D, their heights and roles in `[[levels]]` and
# `[[revolved]]`).  Only the latest is read: the shipped outlines are
# converted once (#773, `outline_convert.py`).
VERSION: int = 7

# Written as `format = "7.0"` (`T.d~8` #f73a).
FORMAT: formats.Format = formats.Format(VERSION, 0)


# Function `writable()`:
def writable(text: str) -> bool:
    """Return whether an outline file's text may be written over: not
    when a newer scraftcam wrote it (`T.d~8` #f73a, #f77).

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


# A vertex's name (#787): a letter, then letters, digits or `_`.
VERTEX_NAME: re.Pattern[str] = re.compile(r"[A-Za-z][A-Za-z0-9_]*")

# The kinds of hole (#290): a plain one is sized by its letter, a
# counterbored one by its screw's.
# Closed set: a `StrEnum` with `match`/`assert_never()` would let
# mypy catch a missed value (#762).
PLAIN: str = "plain"
COUNTERBORED: str = "counterbored"
HOLE_KINDS: tuple[str, ...] = (PLAIN, COUNTERBORED)

# A counterbored hole's sizes that may differ from `screws.py`'s.
HOLE_SIZES: tuple[str, ...] = ("clearance", "counterbore", "depth")

# The kinds of dimension a file may hold.
KINDS: tuple[str, ...] = (
    HORIZONTAL,
    VERTICAL,
    LENGTH,
    ANGLE,
    RADIUS,
    DIAMETER,
)


# Class `OutlineError`:
class OutlineError(ValueError):
    """An outline file that cannot be read, with every problem found."""


# Class `Hole`:
@dataclass(slots=True)
class Hole:
    """A round hole through the outline (#290).

    Attributes:
    * `kind` (`str`): `PLAIN` or `COUNTERBORED`.
    * `at` (`tuple[float, float]`): Its center, as drawn.
    * `letter` (`str`): A plain hole's diameter, or a counterbored
      one's screw size (Shars's E).
    * `clearance` (`str`): The clearance hole's diameter, a length
      with its unit; "" takes the screw's.
    * `counterbore` (`str`): The counterbore's diameter; "" takes the
      screw's.
    * `depth` (`str`): The counterbore's depth; "" takes the screw's
      head height.

    Constructor:
    * `Hole(kind, at, letter, clearance, counterbore, depth)`
    """

    # Constructor arguments:
    kind: str = field(init=True)
    at: tuple[float, float] = field(init=True)
    letter: str = field(init=True)
    clearance: str = field(init=True, default="")
    counterbore: str = field(init=True, default="")
    depth: str = field(init=True, default="")


# Class `Role`:
class Role(StrEnum):
    """What a polygon is for (`T.sa~6.11` #767a).

    Attributes:
    * `CUTTING`: It cuts (a tool's flutes).
    * `SUPPORT`: It holds (a shank, a body).
    * `KEEP_OUT`: Where no cutter may go (#783g).
    * `OTHER`: Anything else.
    """

    CUTTING = "cutting"
    SUPPORT = "support"
    KEEP_OUT = "keep_out"
    OTHER = "other"


# Class `Polygon`:
@dataclass(slots=True)
class Polygon:
    """One named polygon of an outline (`T.sa~6.11` #765), drawn
    through vertices of the outline's one pool, which polygons may
    share (#787).  It is 2D only (#879): its height, the shape it
    stands on and its role are its region's, in `Outline.levels`, or
    in `Outline.revolved` (#905-#907).

    A polygon has no material or colour: whatever uses the outline
    gives one, as a tool its `material` (`T.sa~6.11` #838, #840).

    Attributes:
    * `name` (`str`): Its name, unique in its outline (#767).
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
    """A round shape of a flat outline, for a hole or a peg
    (`T.sa~6.11` #789): a counterbore is two, nested.  It is 2D only,
    as a `Polygon` is.

    Attributes:
    * `name` (`str`): Its name, unique among the outline's polygons
      and circles.
    * `center` (`str`): Its center vertex's name (placed by the
      dimensions, as a corner is).
    * `diameter` (`str`): Its diameter, a formula in the letters.

    Constructor:
    * `Circle(name, center, diameter)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    center: str = field(init=True)
    diameter: str = field(init=True)


# Class `RegionEntry`:
@dataclass(slots=True)
class RegionEntry:
    """One shape of a level (`T.sa~6.11` #905, #906).

    Attributes:
    * `shape` (`str`): The polygon's or circle's name.
    * `on` (`str`): The shape it stands on, "" for a root.
    * `role` (`Role`): What it is for.

    Constructor:
    * `RegionEntry(shape, on, role)`
    """

    # Constructor arguments:
    shape: str = field(init=True)
    on: str = field(init=True, default="")
    role: Role = field(init=True, default=Role.OTHER)


# Class `LevelEntry`:
@dataclass(slots=True)
class LevelEntry:
    """A height of a flat outline, given once, and the shapes that
    end at it (`T.sa~6.11` #905): each is extruded from the height of
    the shape it stands on (0 for a root), up to add material, down to
    cut it away.

    Attributes:
    * `name` (`str`): Its name, unique among the levels.
    * `z` (`str`): Its height, a formula in the letters.
    * `regions` (`list[RegionEntry]`): Its shapes.

    Constructor:
    * `LevelEntry(name, z, regions)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    z: str = field(init=True)
    regions: list[RegionEntry] = field(init=True, default_factory=list)


# Class `RevolvedEntry`:
@dataclass(slots=True)
class RevolvedEntry:
    """One polygon of a revolved outline and its role (`T.sa~6.11`
    #907).

    Attributes:
    * `shape` (`str`): The polygon's name.
    * `role` (`Role`): What it is for.

    Constructor:
    * `RevolvedEntry(shape, role)`
    """

    # Constructor arguments:
    shape: str = field(init=True)
    role: Role = field(init=True, default=Role.OTHER)


# Class `Cut`:
@dataclass(slots=True)
class Cut:
    """A cut line of a flat outline (`T.sa~6.11` #776, #861): the
    section through it is drawn beside the outline.

    Attributes:
    * `name` (`str`): Its letter, `A` for "SECTION A-A".
    * `vertices` (`list[str]`): Its two ends' names, then a point's
      on the side the section looks toward; dragged as corners, and
      not dimensioned.

    Constructor:
    * `Cut(name, vertices)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    vertices: list[str] = field(init=True, default_factory=list)


# Class `Attachment`:
@dataclass(slots=True)
class Attachment:
    """A point where another part may be attached (`T.sa~6.11` #889):
    a vertex and a direction in the outline's plane, its X axis; the
    height and the side it faces are the mate's.  In a revolved
    outline it lies on the axis, and its direction is a turn about it
    (#897).

    Attributes:
    * `name` (`str`): Its name, unique among the attachments.
    * `at` (`str`): Its vertex's name.
    * `toward` (`str`): The vertex its X axis points at, "" for the
      outline's +X (always "" when revolved).
    * `angle` (`str`): A turn of its X axis beyond that, a formula,
      "" for none.

    Constructor:
    * `Attachment(name, at, toward, angle)`
    """

    # Constructor arguments:
    name: str = field(init=True)
    at: str = field(init=True)
    toward: str = field(init=True, default="")
    angle: str = field(init=True, default="")


# A cut line's name: capital letters (#776).
CUT_NAME: re.Pattern[str] = re.compile(r"[A-Z]+")


# The name of the polygon a drawing starts with.
FIRST_POLYGON: str = "outline"


# Class `Outline`:
# One attribute per field of the file, which has sixteen; its methods
# are the editor's and the levels' accessors (#905), each small.
@dataclass(slots=True)
class Outline:  # pylint: disable=too-many-instance-attributes,too-many-public-methods
    """What an outline file holds.

    Attributes:
    * `points` (`list[tuple[float, float]]`): The corners, as drawn.
    * `letters` (`list[Letter]`): The letters, in table order.
    * `dimensions` (`list[Dimension]`): The dimensions.
    * `revolve` (`bool`): Whether it is revolved about the Y axis.
    * `note_radius` (`str`): The letter of every fillet without a
      radius of its own ("" for none, #116).
    * `hides` (`list[Hide]`): The hide strips (#157).
    * `holes` (`list[Hole]`): The holes (#290).
    * `text_height` (`float`): The diagram's letter height (drawing
      steps); 0 picks one from the outline's size (`T.sfoe~6.4`
      #280).
    * `turns` (`int`): How many quarter turns clockwise its diagram
      is shown turned, 0 to 3, letters upright (#300).
    * `names` (`list[str]`): Each corner's name, beside `points`
      (#787); missing ones are given `V1`, `V2`, ... unused.
    * `polygons` (`list[Polygon]`): The polygons (#765); with none
      given, one through every corner in order.
    * `circles` (`list[Circle]`): The round polygons (`T.sa~6.11`
      #789).
    * `cuts` (`list[Cut]`): The cut lines (#776, #861).
    * `levels` (`list[LevelEntry]`): A flat outline's heights and
      the shapes ending at each (`T.sa~6.11` #905).
    * `revolved` (`list[RevolvedEntry]`): A revolved outline's
      polygons' roles (#907).
    * `attachments` (`list[Attachment]`): Where other parts may be
      attached (#889).

    Constructor:
    * `Outline(points, letters, dimensions, revolve, note_radius,
      hides, text_height, turns, holes, names, polygons, circles,
      cuts, levels, revolved, attachments)`
    """

    # Constructor arguments:
    points: list[tuple[float, float]] = field(init=True, default_factory=list)
    letters: list[Letter] = field(init=True, default_factory=list)
    dimensions: list[Dimension] = field(init=True, default_factory=list)
    revolve: bool = field(init=True, default=False)
    note_radius: str = field(init=True, default="")
    hides: list[Hide] = field(init=True, default_factory=list)
    text_height: float = field(init=True, default=0.0)
    turns: int = field(init=True, default=0)
    holes: list[Hole] = field(init=True, default_factory=list)
    names: list[str] = field(init=True, default_factory=list)
    polygons: list[Polygon] = field(init=True, default_factory=list)
    circles: list[Circle] = field(init=True, default_factory=list)
    cuts: list[Cut] = field(init=True, default_factory=list)
    levels: list[LevelEntry] = field(init=True, default_factory=list)
    revolved: list[RevolvedEntry] = field(init=True, default_factory=list)
    attachments: list[Attachment] = field(init=True, default_factory=list)

    # Method `Outline.__post_init__()`:
    def __post_init__(self) -> None:
        """Name the corners that have no name yet; with no polygons,
        make one through every corner."""
        self.fill_names()
        self.fill_polygons()

    # Method `Outline.fill_polygons()`:
    def fill_polygons(self) -> None:
        """With corners but no polygons, make one through them all,
        in order (#765)."""
        if self.points and not self.polygons:
            self.polygons.append(Polygon(FIRST_POLYGON, list(self.names)))

    # Method `Outline.fill_names()`:
    def fill_names(self) -> None:
        """Make `names` as long as `points`: extra names go, and each
        corner without one gets the next `V` number above every name
        used (#787), so a deleted corner's name is not given again.
        """
        del self.names[len(self.points) :]
        while len(self.names) < len(self.points):
            self.names.append(self.new_name())

    # Method `Outline.reset_corners()`:
    def reset_corners(self, points: list[tuple[float, float]]) -> None:
        """Start over with new corners: fresh names and one polygon
        through them all, in order (#765).

        Arguments:
        * `points` (`list[tuple[float, float]]`): The corners.
        """
        self.points[:] = points
        self.names.clear()
        self.polygons.clear()
        self.fill_names()
        self.fill_polygons()

    # Method `Outline.loops()`:
    def loops(self) -> list[list[int]]:
        """Return each polygon's corners, as indices into `points`, in
        its own order (#765, #799).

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

    # Method `Outline.sharing()`:
    def sharing(self, corner: int) -> list[str]:
        """Return the names of the polygons through a corner (#777,
        #798).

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

    # Method `Outline.edges()`:
    def edges(self) -> list[tuple[int, int]]:
        """Return every polygon's edges, a shared one once (#797).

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

    # Method `Outline.new_polygon_name()`:
    def new_polygon_name(self) -> str:
        """Return a name for a new polygon: `P2`, `P3`, ... unused.

        Returns:
        * (`str`): The name.
        """
        return self._new_name("P")

    # Method `Outline.new_circle_name()`:
    def new_circle_name(self) -> str:
        """Return a name for a new circle: `C2`, `C3`, ... unused by
        any polygon or circle.

        Returns:
        * (`str`): The name.
        """
        return self._new_name("C")

    # Method `Outline._new_name()`:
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

    # Method `Outline.shape_names()`:
    def shape_names(self) -> set[str]:
        """Return the names of every polygon and circle.

        Returns:
        * (`set[str]`): The names.
        """
        return {polygon.name for polygon in self.polygons} | {
            circle.name for circle in self.circles
        }

    # Method `Outline.solid_corners()`:
    def solid_corners(self) -> set[int]:
        """Return the corners a solid is made from: its polygons' and
        its circles' centers, not the cut lines' (#861).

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

    # Method `Outline.new_cut_name()`:
    def new_cut_name(self) -> str:
        """Return a name for a new cut line: `A`, `B`, ... unused.

        Returns:
        * (`str`): The name.
        """
        used: set[str] = {cut.name for cut in self.cuts}
        letter: str = "A"
        while letter in used:
            letter = chr(ord(letter) + 1) if letter < "Z" else letter + "A"
        return letter

    # Method `Outline.nested()`:
    def nested(self, one: str, other: str) -> bool:
        """Return whether one polygon (or circle) stands on the other,
        or the other on it, through any chain of parents: such a pair
        overlaps by design (`T.sa~6.11` #790).

        Arguments:
        * `one` (`str`): A polygon's or circle's name.
        * `other` (`str`): Another's.

        Returns:
        * (`bool`): True when either is an ancestor of the other.
        """
        parents: dict[str, str] = self.parents()

        # Function `above()`:
        def above(low: str, high: str) -> bool:
            """Return whether `high` is among `low`'s parents."""
            seen: set[str] = set()
            here: str = parents.get(low, "")
            while here and here not in seen:
                if here == high:
                    return True
                seen.add(here)
                here = parents.get(here, "")
            return False

        return above(one, other) or above(other, one)

    # Method `Outline.parents()`:
    def parents(self) -> dict[str, str]:
        """Return each polygon's and circle's parent ("" for none).

        Returns:
        * (`dict[str, str]`): The parent's name, by name.
        """
        return {
            shape: self.parent_of(shape)
            for shape in [
                *(polygon.name for polygon in self.polygons),
                *(circle.name for circle in self.circles),
            ]
        }

    # Method `Outline.region_of()`:
    def region_of(self, shape: str) -> tuple[LevelEntry, RegionEntry] | None:
        """Return the level and region a shape ends at.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.

        Returns:
        * (`tuple[LevelEntry, RegionEntry] | None`): Its level and
          region, or `None` when it has none.
        """
        level: LevelEntry
        region: RegionEntry
        for level in self.levels:
            for region in level.regions:
                if region.shape == shape:
                    return level, region
        return None

    # Method `Outline.parent_of()`:
    def parent_of(self, shape: str) -> str:
        """Return the shape one stands on ("" for a root or none).

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.

        Returns:
        * (`str`): Its parent's name.
        """
        found: tuple[LevelEntry, RegionEntry] | None = self.region_of(shape)
        return found[1].on if found else ""

    # Method `Outline.z_of()`:
    def z_of(self, shape: str) -> str:
        """Return the formula of the height a shape ends at.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.

        Returns:
        * (`str`): Its level's `z`, "" when it has none.
        """
        found: tuple[LevelEntry, RegionEntry] | None = self.region_of(shape)
        return found[0].z if found else ""

    # Method `Outline.role_of()`:
    def role_of(self, shape: str) -> Role:
        """Return a shape's role.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.

        Returns:
        * (`Role`): Its region's (or revolved entry's) role,
          `Role.OTHER` when it has none.
        """
        entry: RevolvedEntry
        for entry in self.revolved:
            if entry.shape == shape:
                return entry.role
        found: tuple[LevelEntry, RegionEntry] | None = self.region_of(shape)
        return found[1].role if found else Role.OTHER

    # Method `Outline.set_role()`:
    def set_role(self, shape: str, role: Role) -> None:
        """Give a shape a role, making its entry if need be.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.
        * `role` (`Role`): Its role.
        """
        if self.revolve:
            entry: RevolvedEntry
            for entry in self.revolved:
                if entry.shape == shape:
                    entry.role = role
                    return
            self.revolved.append(RevolvedEntry(shape, role))
            return
        self.place(shape, role=role)

    # Method `Outline.set_parent()`:
    def set_parent(self, shape: str, parent: str) -> None:
        """Stand a shape on another ("" for a root).

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.
        * `parent` (`str`): The shape it stands on.
        """
        self.place(shape, on=parent)

    # Method `Outline.set_z()`:
    def set_z(self, shape: str, z: str) -> None:
        """Move a shape to the level of a height ("" for none).

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.
        * `z` (`str`): The height's formula.
        """
        self.place(shape, z=z)

    # Method `Outline.place()`:
    def place(
        self,
        shape: str,
        *,
        on: str | None = None,
        z: str | None = None,
        role: Role | None = None,
    ) -> None:
        """Change a shape's region: what it stands on, its height and
        its role, each kept when `None`.

        A height is a level's: a shape moved to a height joins the
        level whose `z` is that text, or a new one; a level left with
        no shapes goes (#905).  A shape with no height keeps its other
        two in a level with an empty `z`.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.
        * `on` (`str | None`): The shape it stands on.
        * `z` (`str | None`): Its height's formula.
        * `role` (`Role | None`): Its role.
        """
        found: tuple[LevelEntry, RegionEntry] | None = self.region_of(shape)
        region: RegionEntry = found[1] if found else RegionEntry(shape)
        if on is not None:
            region.on = on
        if role is not None:
            region.role = role
        height: str = z if z is not None else (found[0].z if found else "")
        if found and found[0].z == height:
            return
        if found:
            found[0].regions.remove(region)
            if not found[0].regions:
                self.levels.remove(found[0])
        level: LevelEntry
        for level in self.levels:
            if level.z == height:
                level.regions.append(region)
                return
        self.levels.append(LevelEntry(self.new_level_name(), height, [region]))

    # Method `Outline.move_to_level()`:
    def move_to_level(
        self, shape: str, level: str, *, new: bool = False
    ) -> None:
        """Move a shape's region to a level (`T.sa~6.11` #916), keeping
        what it stands on and its role; a level left with no shapes
        goes.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.
        * `level` (`str`): The level's name; "" for no height (a level
          whose `z` is empty).
        * `new` (`bool`): True for a new level of its own, its height
          the old one's.
        """
        found: tuple[LevelEntry, RegionEntry] | None = self.region_of(shape)
        if found and found[0].name == level and not new:
            return
        region: RegionEntry = found[1] if found else RegionEntry(shape)
        height: str = found[0].z if found else ""
        if found:
            found[0].regions.remove(region)
            if not found[0].regions:
                self.levels.remove(found[0])
        target: list[LevelEntry] = [
            each
            for each in self.levels
            if not new and (each.name == level or (not level and not each.z))
        ]
        if target:
            target[0].regions.append(region)
            return
        self.levels.append(
            LevelEntry(self.new_level_name(), height if new else "", [region])
        )

    # Method `Outline.new_level_name()`:
    def new_level_name(self) -> str:
        """Return a level name not yet used: `L1`, `L2`, ...

        Returns:
        * (`str`): The name.
        """
        used: set[str] = {level.name for level in self.levels}
        number: int = 1
        while f"L{number}" in used:
            number += 1
        return f"L{number}"

    # Method `Outline.rename_shape()`:
    def rename_shape(self, old: str, new: str) -> None:
        """Follow a shape's new name in the levels and revolved entries.

        Arguments:
        * `old` (`str`): Its name before.
        * `new` (`str`): Its name now.
        """
        level: LevelEntry
        region: RegionEntry
        for level in self.levels:
            for region in level.regions:
                if region.shape == old:
                    region.shape = new
                if region.on == old:
                    region.on = new
        entry: RevolvedEntry
        for entry in self.revolved:
            if entry.shape == old:
                entry.shape = new

    # Method `Outline.drop_shape()`:
    def drop_shape(self, shape: str) -> None:
        """Forget a deleted shape's region: those standing on it stand
        on its parent instead.

        Arguments:
        * `shape` (`str`): The polygon's or circle's name.
        """
        parent: str = self.parent_of(shape)
        level: LevelEntry
        for level in list(self.levels):
            level.regions = [
                region for region in level.regions if region.shape != shape
            ]
            region: RegionEntry
            for region in level.regions:
                if region.on == shape:
                    region.on = parent
            if not level.regions:
                self.levels.remove(level)
        self.revolved = [
            entry for entry in self.revolved if entry.shape != shape
        ]

    # Method `Outline.rename_vertex()`:
    def rename_vertex(self, old: str, new: str) -> None:
        """Follow a vertex's new name in the polygons, circles, cut
        lines and attachments.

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
        cut: Cut
        for cut in self.cuts:
            cut.vertices[:] = [
                new if each == old else each for each in cut.vertices
            ]
        attachment: Attachment
        for attachment in self.attachments:
            if attachment.at == old:
                attachment.at = new
            if attachment.toward == old:
                attachment.toward = new

    # Method `Outline.neighbours()`:
    def neighbours(self, corner: int) -> tuple[int, int]:
        """Return the corners before and after one, in the first
        polygon through it (a fillet's corner is in only one, #798).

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

    # Method `Outline.new_name()`:
    def new_name(self) -> str:
        """Return a name for a new corner (#787).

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

    # Method `Outline.name()`:
    def name(self, index: int) -> str:
        """Return a dimension end's or corner's name in file form.

        Arguments:
        * `index` (`int`): A corner's index, or `ORIGIN`, `X_AXIS`,
          `Y_AXIS`.

        Returns:
        * (`str`): Its name.
        """
        return ENDS[index] if index in ENDS else self.names[index]


# Function `letter_scope_problems()`:
def letter_scope_problems(outline: Outline) -> list[str]:
    """Return what breaks the letters' scopes (`T.sa~6.11` #783b): a
    polygon's letter is seen only by its own polygon's corners,
    dimensions and letters; an outline's own formula never uses one;
    a tool's field (`key`) is never internal.

    Arguments:
    * `outline` (`Outline`): The outline.

    Returns:
    * (`list[str]`): The problems, a line each.
    """
    owners: dict[str, str] = {
        letter.letter: letter.polygon for letter in outline.letters
    }
    problems: list[str] = _letter_problems(outline.letters, owners)
    corners: dict[str, set[int]] = {
        polygon.name: set(loop)
        for polygon, loop in zip(
            outline.polygons, outline.loops(), strict=True
        )
    }
    letter: Letter
    for letter in outline.letters:
        if letter.polygon and letter.polygon not in corners:
            problems.append(
                f"{letter.letter}: polygon {letter.polygon!r} is not one"
            )
    dimension: Dimension
    for dimension in outline.dimensions:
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
      outline's own).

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


# Function `outline_text()`:
def outline_text(outline: Outline) -> str:
    """Return an outline as TOML text, its fields in a fixed order.

    Arguments:
    * `outline` (`Outline`): The outline.

    Returns:
    * (`str`): The file's text.
    """
    lines: list[str] = [
        'kind = "outline"',
        f'{formats.KEY} = "{FORMAT}"',
        f"revolve = {'true' if outline.revolve else 'false'}",
    ]
    if outline.note_radius:
        lines.append(f"note_radius = {_string(outline.note_radius)}")
    if outline.text_height > 0.0:
        lines.append(f"text_height = {_number(outline.text_height)}")
    if outline.turns:
        lines.append(f"turns = {outline.turns}")

    # The letters, a table each, in the order of the table.
    letter: Letter
    for letter in outline.letters:
        lines += _letter_lines(letter)

    # The corners, named (#787), then the dimensions.
    outline.fill_names()
    name: str
    x: float
    y: float
    for name, (x, y) in zip(outline.names, outline.points, strict=True):
        lines += [
            "",
            "[[vertices]]",
            f"name = {_string(name)}",
            f"at = [{_number(x)}, {_number(y)}]",
        ]
    outline.fill_polygons()
    polygon: Polygon
    for polygon in outline.polygons:
        lines += [
            "",
            "[[polygons]]",
            f"name = {_string(polygon.name)}",
        ]
        lines.append(
            "vertices = ["
            + ", ".join(_string(name) for name in polygon.vertices)
            + "]"
        )
    circle: Circle
    for circle in outline.circles:
        lines += [
            "",
            "[[circles]]",
            f"name = {_string(circle.name)}",
            f"center = {_string(circle.center)}",
            f"diameter = {_string(circle.diameter)}",
        ]
    lines += _level_lines(outline)
    cut: Cut
    for cut in outline.cuts:
        lines += [
            "",
            "[[cuts]]",
            f"name = {_string(cut.name)}",
            "vertices = ["
            + ", ".join(_string(name) for name in cut.vertices)
            + "]",
        ]
    attachment: Attachment
    for attachment in outline.attachments:
        lines += _attachment_lines(attachment)
    dimension: Dimension
    for dimension in outline.dimensions:
        lines += _dimension_lines(dimension, outline)
    hide: Hide
    for hide in outline.hides:
        lines += _hide_lines(hide, outline)
    hole: Hole
    for hole in outline.holes:
        lines += _hole_lines(hole)
    return "\n".join(lines) + "\n"


# Function `_attachment_lines()`:
def _attachment_lines(attachment: Attachment) -> list[str]:
    """Return an attachment's table (#889), `toward` and `angle` only
    when given.

    Arguments:
    * `attachment` (`Attachment`): The attachment.

    Returns:
    * (`list[str]`): The lines.
    """
    lines: list[str] = [
        "",
        "[[attachments]]",
        f"name = {_string(attachment.name)}",
        f"at = {_string(attachment.at)}",
    ]
    if attachment.toward:
        lines.append(f"toward = {_string(attachment.toward)}")
    if attachment.angle:
        lines.append(f"angle = {_string(attachment.angle)}")
    return lines


# Function `_level_lines()`:
def _level_lines(outline: Outline) -> list[str]:
    """Return the `[[levels]]` and `[[revolved]]` tables (#905, #907).

    Arguments:
    * `outline` (`Outline`): The outline.

    Returns:
    * (`list[str]`): The lines: levels only for a flat outline,
      revolved entries only for a revolved one; a region's `on` and
      `role` only when not "" and `other`.
    """
    lines: list[str] = []
    level: LevelEntry
    for level in [] if outline.revolve else outline.levels:
        lines += [
            "",
            "[[levels]]",
            f"name = {_string(level.name)}",
            f"z = {_string(level.z)}",
            "regions = [",
        ]
        region: RegionEntry
        for region in level.regions:
            parts: list[str] = [f"shape = {_string(region.shape)}"]
            if region.on:
                parts.append(f"on = {_string(region.on)}")
            if region.role is not Role.OTHER:
                parts.append(f"role = {_string(region.role.value)}")
            lines.append("    { " + ", ".join(parts) + " },")
        lines.append("]")
    entry: RevolvedEntry
    for entry in outline.revolved if outline.revolve else []:
        lines += [
            "",
            "[[revolved]]",
            f"shape = {_string(entry.shape)}",
            f"role = {_string(entry.role.value)}",
        ]
    return lines


# Function `_letter_lines()`:
def _letter_lines(letter: Letter) -> list[str]:
    """Return a letter's table, its optional fields only when set.

    Arguments:
    * `letter` (`Letter`): The letter.

    Returns:
    * (`list[str]`): Its lines, a blank one first.
    """
    lines: list[str] = ["", f"[letters.{letter.letter}]"]
    if letter.key:
        lines.append(f"key = {_string(letter.key)}")
    lines += [
        f"name = {_string(letter.name)}",
        (
            f"formula = {_string(letter.formula)}"
            if letter.formula
            else f"default = {_string(letter.default)}"
        ),
        f"help = {_string(letter.help)}",
    ]
    if letter.fillet:
        lines.append("fillet = true")
    if letter.polygon:
        lines.append(f"polygon = {_string(letter.polygon)}")
    elif letter.internal:
        lines.append("internal = true")
    return lines


# Function `_dimension_lines()`:
def _dimension_lines(dimension: Dimension, outline: Outline) -> list[str]:
    """Return a dimension's table, its optional fields only when set.

    Arguments:
    * `dimension` (`Dimension`): The dimension.
    * `outline` (`Outline`): Its outline, for the corners' names.

    Returns:
    * (`list[str]`): Its lines, a blank one first.
    """
    lines: list[str] = [
        "",
        "[[dimensions]]",
        f"letter = {_string(dimension.letter)}",
        f"kind = {_string(dimension.kind)}",
        f"from = {_string(_end_name(outline, dimension, 0))}",
        f"to = {_string(_end_name(outline, dimension, 1))}",
        f"offset = {_number(dimension.offset)}",
        f"along = {_number(dimension.along)}",
    ]
    if dimension.kind == ANGLE:
        lines.append(f"rays = [{dimension.rays[0]}, {dimension.rays[1]}]")
    if dimension.font_step:
        lines.append(f"font_step = {dimension.font_step}")
    if dimension.moved != (0.0, 0.0):
        lines.append(
            f"moved = [{_number(dimension.moved[0])},"
            f" {_number(dimension.moved[1])}]"
        )
    if dimension.places:
        places: str = ", ".join(
            f"[{_string(kind)}, {_number(offset)}, {_number(along)}]"
            for kind, offset, along in dimension.places
        )
        lines.append(f"places = [{places}]")
    return lines


# Function `_end_name()`:
def _end_name(outline: Outline, dimension: Dimension, which: int) -> str:
    """Return a dimension's end as a file names it: a corner, or for
    an angle an edge as `V2-V3` (#797), or a word.

    Arguments:
    * `outline` (`Outline`): Its outline, for the corners' names.
    * `dimension` (`Dimension`): The dimension.
    * `which` (`int`): 0 for `from`, 1 for `to`.

    Returns:
    * (`str`): The name.
    """
    end: int = (dimension.start, dimension.end)[which]
    if dimension.kind != ANGLE or end in ENDS:
        return outline.name(end)
    reached: int = (dimension.start_to, dimension.end_to)[which]
    if reached < 0:
        reached = (end + 1) % len(outline.points)
    return f"{outline.name(end)}-{outline.name(reached)}"


# Function `_hide_lines()`:
def _hide_lines(hide: Hide, outline: Outline) -> list[str]:
    """Return a hide strip's table.

    Arguments:
    * `hide` (`Hide`): The strip.
    * `outline` (`Outline`): Its outline, for the corners' names.

    Returns:
    * (`list[str]`): Its lines, a blank one first.
    """
    return [
        "",
        "[[hides]]",
        f"axis = {_string(AXES[hide.axis])}",
        f"below = {_string(outline.name(hide.below))}",
        f"above = {_string(outline.name(hide.above))}",
        f"low = {_number(hide.low)}",
        f"high = {_number(hide.high)}",
        f"under = {_number(hide.under)}",
        f"over = {_number(hide.over)}",
    ]


# Function `_hole_lines()`:
def _hole_lines(hole: Hole) -> list[str]:
    """Return a hole's table, its sizes only when set.

    Arguments:
    * `hole` (`Hole`): The hole.

    Returns:
    * (`list[str]`): Its lines, a blank one first.
    """
    return [
        "",
        "[[holes]]",
        f"kind = {_string(hole.kind)}",
        f"at = [{_number(hole.at[0])}, {_number(hole.at[1])}]",
        f"letter = {_string(hole.letter)}",
    ] + [
        f"{size} = {_string(getattr(hole, size))}"
        for size in HOLE_SIZES
        if getattr(hole, size)
    ]


# Function `outline_from_text()`:
def outline_from_text(text: str, source: str = "") -> Outline:
    """Read an outline from TOML text, checking that it can be drawn
    (#93); the letters' names and values are left to the editor's
    table, which marks them (#96).

    Arguments:
    * `text` (`str`): The file's text.
    * `source` (`str`): The file's name, for messages.

    Returns:
    * (`Outline`): The outline.

    Raises:
    * `OutlineError`: Every problem found, a line each, naming the
      file and the entry.
    """
    data: dict[str, object]
    data, _ = toml_reader(text, source)
    return outline_from_data(data, source)


# Function `outline_from_data()`:
def outline_from_data(data: dict[str, object], source: str = "") -> Outline:
    """Read an outline from the tables `tomllib` read.

    Arguments:
    * `data` (`dict[str, object]`): The file's tables.
    * `source` (`str`): Where they came from, for messages.

    Returns:
    * (`Outline`): The outline.

    Raises:
    * `OutlineError`: As `outline_from_text()`.
    """
    reader: _Reader = _Reader(source)
    outline: Outline = reader.outline(data)
    if reader.problems:
        raise OutlineError("\n".join(reader.problems))
    return outline


# Function `toml_reader()`:
def toml_reader(text: str, source: str) -> tuple[dict[str, object], "_Reader"]:
    """Return a file's TOML tables and a reader to note problems in
    them (for outline and assembly files, `T.sa~6.11` #S6).

    Arguments:
    * `text` (`str`): The file's text.
    * `source` (`str`): The file's name, for messages.

    Returns:
    * (`tuple[dict[str, object], _Reader]`): The tables and the reader.

    Raises:
    * `OutlineError`: When the text is not TOML.
    """
    try:
        data: dict[str, object] = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise OutlineError(f"{source}: {error}") from error
    return data, _Reader(source)


# Class `_Reader`:
@dataclass(slots=True)
class _Reader:
    """Reads a file's tables into an `Outline`, noting each problem.

    Attributes:
    * `source` (`str`): The file's name, for messages.
    * `corners` (`dict[str, int]`): Each corner's index by its name
      (#787).
    * `problems` (`list[str]`): What is wrong, a line each.

    Constructor:
    * `_Reader(source)`
    """

    # Constructor arguments:
    source: str = field(init=True)

    # Remaining attributes (alphabetized):
    corners: dict[str, int] = field(init=False, default_factory=dict)
    problems: list[str] = field(init=False, default_factory=list)

    # Method `_Reader.note()`:
    def note(self, where: str, problem: str) -> None:
        """Note one problem.

        Arguments:
        * `where` (`str`): The entry (`dimensions[2]`).
        * `problem` (`str`): What is wrong with it.
        """
        self.problems.append(f"{self.source}: {where}: {problem}")

    # Method `_Reader.outline()`:
    def outline(self, data: dict[str, object]) -> Outline:
        """Read the whole file.

        Arguments:
        * `data` (`dict[str, object]`): What `tomllib` read.

        Returns:
        * (`Outline`): As much as could be read.
        """
        if data.get("kind") != "outline":
            self.note("kind", 'is not "outline"')
        revolve: object = data.get("revolve", False)
        if not isinstance(revolve, bool):
            self.note("revolve", "is not true or false")
            revolve = False
        note: object = data.get("note_radius", "")
        if not isinstance(note, str):
            self.note("note_radius", "is not a letter")
            note = ""
        turns: object = data.get("turns", 0)
        if isinstance(turns, bool) or turns not in (0, 1, 2, 3):
            self.note("turns", "is not 0, 1, 2 or 3")
            turns = 0
        height: object = data.get("text_height", 0.0)
        if not _is_number(height) or float(height) < 0.0:  # type: ignore[arg-type]  # Checked.
            self.note("text_height", "is not a number, 0 or more")
            height = 0.0
        unreadable: str = formats.problem(data, FORMAT)
        if unreadable:
            self.note(formats.KEY, f"{unreadable} (#773)")
        names: list[str] = []
        points: list[tuple[float, float]] = self.vertices(
            data.get("vertices", []), names
        )
        outline: Outline = Outline(
            points,
            self.letters(data.get("letters", {})),
            [],
            revolve,
            note,
            text_height=float(height),  # type: ignore[arg-type]  # Checked.
            turns=turns,
            names=names,
        )
        if revolve and any(x < 0.0 for x, _ in outline.points):
            self.note("points", "a revolved outline has a corner at X < 0")
        found: object = data.get("dimensions", [])
        if not isinstance(found, list):
            self.note("dimensions", "is not a list of tables")
            found = []
        index: int
        table: object
        for index, table in enumerate(found):
            dimension: Dimension | None = self.dimension(
                f"dimensions[{index}]", table, outline
            )
            if dimension is not None:
                outline.dimensions.append(dimension)
        self.hides(data.get("hides", []), outline)
        self.holes(data.get("holes", []), outline)
        # The file's polygons, not the one a new outline is given.
        outline.polygons.clear()
        self.polygons(data.get("polygons"), outline)
        self.circles(data.get("circles", []), outline)
        self.cuts(data.get("cuts", []), outline)
        self.levels(data.get("levels", []), outline)
        self.revolved(data.get("revolved", []), outline)
        self.attachments(data.get("attachments", []), outline)
        self.tree(outline)
        problem: str
        for problem in letter_scope_problems(outline):
            self.note("letters", problem)

        self.angle_edges(outline)

        return outline

    # Method `_Reader.hides()`:
    def hides(self, found: object, outline: Outline) -> None:
        """Read the hide strips, their corners checked.

        Arguments:
        * `found` (`object`): The file's `hides`.
        * `outline` (`Outline`): Given the good ones.
        """
        if not isinstance(found, list):
            self.note("hides", "is not a list of tables")
            return
        index: int
        table: object
        for index, table in enumerate(found):
            where: str = f"hides[{index}]"
            if not isinstance(table, dict) or table.get("axis") not in AXES:
                self.note(where, 'needs axis = "x" or "y"')
                continue
            corners: list[int | None] = [
                self.corner(table.get("below")),
                self.corner(table.get("above")),
            ]
            sides: list[object] = [
                table.get(key, 1.0) for key in ("low", "high", "under", "over")
            ]
            sides[:2] = [table.get("low"), table.get("high")]
            below: int | None = corners[0]
            above: int | None = corners[1]
            if (
                below is None
                or above is None
                or not all(_is_number(side) for side in sides)
            ):
                self.note(where, "needs corners below, above and numbers")
                continue
            outline.hides.append(
                Hide(
                    AXES.index(str(table["axis"])),
                    below,
                    above,
                    float(table["low"]),
                    float(table["high"]),
                    float(table.get("under", 1.0)),
                    float(table.get("over", 1.0)),
                )
            )

    # Method `_Reader.angle_edges()`:
    @staticmethod
    def angle_edges(outline: Outline) -> None:
        """Keep an angle's edge to the corner after it in `points` as
        -1, as the editor makes it and draws it (#797).

        Arguments:
        * `outline` (`Outline`): Its angles changed in place.
        """
        count: int = len(outline.points)
        dimension: Dimension
        for dimension in outline.dimensions:
            if dimension.kind == ANGLE and count:
                if dimension.start_to == (dimension.start + 1) % count:
                    dimension.start_to = -1
                if dimension.end_to == (dimension.end + 1) % count:
                    dimension.end_to = -1

    # Method `_Reader.polygons()`:
    def polygons(self, found: object, outline: Outline) -> None:
        """Read the polygons (#765): at least one; each a unique
        `name` and 3 or more of the outline's vertices by name, none
        twice.

        Arguments:
        * `found` (`object`): The file's `polygons`.
        * `outline` (`Outline`): Given the good ones.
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
            elif any(each.name == name for each in outline.polygons):
                self.note(where, f"name = {name!r}: is used twice")
            elif self.flat_only(where, table):
                pass
            elif "material" in table or "color" in table:
                self.note(
                    where,
                    "a polygon has no material or color: what uses the"
                    " outline gives one (#840)",
                )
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
                outline.polygons.append(Polygon(name, list(vertices)))

    # Method `_Reader.flat_only()`:
    def flat_only(self, where: str, table: dict[str, object]) -> bool:
        """Note a shape's `role`, `parent` or `z`, which are its
        region's since format 7 (`T.sa~6.11` #879, #905).

        Arguments:
        * `where` (`str`): The entry, for messages.
        * `table` (`dict[str, object]`): Its table.

        Returns:
        * (`bool`): True when it has one (and was noted).
        """
        keys: list[str] = [
            key for key in ("role", "parent", "z") if key in table
        ]
        if keys:
            self.note(
                where,
                f"{', '.join(keys)}: a shape is 2D; its height, parent"
                " and role go in [[levels]] or [[revolved]] (#905)",
            )
        return bool(keys)

    # Method `_Reader.levels()`:
    def levels(self, found: object, outline: Outline) -> None:
        """Read the levels (#905): each a unique `name`, a `z` formula
        ("" while a shape's height is not given yet) and `regions`,
        each a table with a `shape` and an optional `on` and `role`.

        Arguments:
        * `found` (`object`): The file's `levels`.
        * `outline` (`Outline`): Given the good ones.
        """
        if not isinstance(found, list):
            self.note("levels", "is not a list of tables")
            return
        index: int
        table: object
        for index, table in enumerate(found):
            where: str = f"levels[{index}]"
            if not isinstance(table, dict):
                self.note(where, "is not a table")
                continue
            name: object = table.get("name")
            z: object = table.get("z")
            regions: object = table.get("regions")
            if not isinstance(name, str) or not VERTEX_NAME.fullmatch(name):
                self.note(
                    where,
                    f"name = {name!r}: not a letter, then"
                    " letters, digits or _",
                )
            elif any(level.name == name for level in outline.levels):
                self.note(where, f"name = {name!r}: is used twice")
            elif not isinstance(z, str):
                self.note(where, f"z = {z!r}: is not a formula")
            elif not isinstance(regions, list) or not regions:
                self.note(where, "needs regions: a list of tables")
            else:
                level: LevelEntry = LevelEntry(name, z)
                spot: int
                entry: object
                for spot, entry in enumerate(regions):
                    region: RegionEntry | None = self.region(
                        f"{where}.regions[{spot}]", entry
                    )
                    if region is not None:
                        level.regions.append(region)
                outline.levels.append(level)

    # Method `_Reader.region()`:
    def region(self, where: str, entry: object) -> RegionEntry | None:
        """Read one region of a level.

        Arguments:
        * `where` (`str`): The entry, for messages.
        * `entry` (`object`): Its table.

        Returns:
        * (`RegionEntry | None`): The region, or `None` (noted).
        """
        roles: str = ", ".join(role.value for role in Role)
        if not isinstance(entry, dict):
            self.note(where, "is not a table")
            return None
        shape: object = entry.get("shape")
        on: object = entry.get("on", "")
        role: object = entry.get("role", Role.OTHER.value)
        if not isinstance(shape, str) or not shape:
            self.note(where, f"shape = {shape!r}: is not a shape's name")
        elif not isinstance(on, str):
            self.note(where, f"on = {on!r}: is not a shape's name")
        elif not isinstance(role, str) or role not in tuple(Role):
            self.note(where, f"role = {role!r}: not one of {roles}")
        else:
            return RegionEntry(shape, on, Role(role))
        return None

    # Method `_Reader.attachments()`:
    def attachments(self, found: object, outline: Outline) -> None:
        """Read the attachments (#889): each a unique `name`, an `at`
        vertex, an optional `toward` vertex (not `at`) and `angle`
        formula; in a revolved outline, on the axis and with no
        `toward` (#897).

        Arguments:
        * `found` (`object`): The file's `attachments`.
        * `outline` (`Outline`): Given the good ones.
        """
        if not isinstance(found, list):
            self.note("attachments", "is not a list of tables")
            return
        index: int
        table: object
        for index, table in enumerate(found):
            where: str = f"attachments[{index}]"
            if not isinstance(table, dict):
                self.note(where, "is not a table")
                continue
            name: object = table.get("name")
            at: object = table.get("at")
            toward: object = table.get("toward", "")
            angle: object = table.get("angle", "")
            if not isinstance(name, str) or not VERTEX_NAME.fullmatch(name):
                self.note(
                    where,
                    f"name = {name!r}: not a letter, then"
                    " letters, digits or _",
                )
            elif any(each.name == name for each in outline.attachments):
                self.note(where, f"name = {name!r}: is used twice")
            elif not isinstance(at, str) or at not in outline.names:
                self.note(where, f"at = {at!r}: is not a vertex")
            elif not isinstance(toward, str) or (
                toward and (toward not in outline.names or toward == at)
            ):
                self.note(where, f"toward = {toward!r}: is not another vertex")
            elif not isinstance(angle, str):
                self.note(where, f"angle = {angle!r}: is not a formula")
            elif outline.revolve and toward:
                self.note(
                    where,
                    "a revolved outline's attachment turns about its"
                    " axis by its angle alone: no toward (#897)",
                )
            elif (
                outline.revolve
                and outline.points[outline.names.index(at)][0] != 0.0
            ):
                self.note(where, f"at = {at!r}: is not on the revolved axis")
            else:
                outline.attachments.append(Attachment(name, at, toward, angle))

    # Method `_Reader.revolved()`:
    def revolved(self, found: object, outline: Outline) -> None:
        """Read a revolved outline's polygons' roles (#907): each a
        `shape` and a `role`.

        Arguments:
        * `found` (`object`): The file's `revolved`.
        * `outline` (`Outline`): Given the good ones.
        """
        if not isinstance(found, list):
            self.note("revolved", "is not a list of tables")
            return
        roles: str = ", ".join(role.value for role in Role)
        index: int
        table: object
        for index, table in enumerate(found):
            where: str = f"revolved[{index}]"
            if not isinstance(table, dict):
                self.note(where, "is not a table")
                continue
            shape: object = table.get("shape")
            role: object = table.get("role")
            if not isinstance(shape, str) or not any(
                polygon.name == shape for polygon in outline.polygons
            ):
                self.note(where, f"shape = {shape!r}: is not a polygon")
            elif not isinstance(role, str) or role not in tuple(Role):
                self.note(where, f"role = {role!r}: not one of {roles}")
            else:
                outline.revolved.append(RevolvedEntry(shape, Role(role)))

    # Method `_Reader.circles()`:
    def circles(self, found: object, outline: Outline) -> None:
        """Read the circles (`T.sa~6.11` #789): each a unique `name`,
        a `center` vertex and a `diameter`.

        Arguments:
        * `found` (`object`): The file's `circles`.
        * `outline` (`Outline`): Given the good ones.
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
            elif name in outline.shape_names():
                self.note(where, f"name = {name!r}: is used twice")
            elif self.flat_only(where, table):
                pass
            elif not isinstance(center, str) or center not in self.corners:
                self.note(where, f"center = {center!r}: is not a vertex")
            elif not isinstance(diameter, str) or not diameter.strip():
                self.note(where, f"diameter = {diameter!r}: is not a formula")
            else:
                outline.circles.append(Circle(name, center, diameter))

    # Method `_Reader.cuts()`:
    def cuts(self, found: object, outline: Outline) -> None:
        """Read the cut lines (#776, #861): each a unique name of
        capital letters and three different vertices; none in a
        revolved outline (its drawing is its own section, #782).

        Arguments:
        * `found` (`object`): The file's `cuts`.
        * `outline` (`Outline`): Given the good ones.
        """
        if not isinstance(found, list):
            self.note("cuts", "is not a list of tables")
            return
        if found and outline.revolve:
            self.note("cuts", "a revolved outline is its own section")
            return
        index: int
        table: object
        for index, table in enumerate(found):
            where: str = f"cuts[{index}]"
            if not isinstance(table, dict):
                self.note(where, "is not a table")
                continue
            name: object = table.get("name")
            vertices: object = table.get("vertices")
            if not isinstance(name, str) or not CUT_NAME.fullmatch(name):
                self.note(where, f"name = {name!r}: not capital letters")
            elif any(cut.name == name for cut in outline.cuts):
                self.note(where, f"name = {name!r}: is used twice")
            elif not (
                isinstance(vertices, list)
                and len(vertices) == 3
                and all(vertex in self.corners for vertex in vertices)
                and len(set(vertices)) == 3
            ):
                self.note(
                    where,
                    "needs vertices: its two ends and a point on the"
                    " side it looks toward, three different vertices",
                )
            else:
                outline.cuts.append(Cut(name, list(vertices)))

    # Method `_Reader.tree()`:
    def tree(self, outline: Outline) -> None:
        """Check the levels' tree (`T.sa~6.11` #766, #905): each
        region a shape, each shape in at most one region, each `on`
        another shape, and no chain of parents looping; a revolved
        outline has neither levels nor circles.

        Arguments:
        * `outline` (`Outline`): The outline read so far.
        """
        if outline.revolve:
            if outline.circles:
                self.note("circles", "a revolved outline has no circles")
            if outline.levels:
                self.note("levels", "a revolved outline has no levels")
            return
        shapes: set[str] = outline.shape_names()
        seen_shapes: set[str] = set()
        level: LevelEntry
        region: RegionEntry
        for level in outline.levels:
            for region in level.regions:
                where: str = f"levels {level.name}"
                if region.shape not in shapes:
                    self.note(where, f"{region.shape!r}: is not a shape")
                elif region.shape in seen_shapes:
                    self.note(where, f"{region.shape!r}: is in two levels")
                elif region.on and region.on not in shapes:
                    self.note(where, f"on = {region.on!r}: is not a shape")
                seen_shapes.add(region.shape)
        parents: dict[str, str] = outline.parents()
        name: str
        parent: str
        for name, parent in parents.items():
            seen: set[str] = {name}
            while parent in parents and parent:
                if parent in seen:
                    self.note(name, "its parents go round in a loop")
                    break
                seen.add(parent)
                parent = parents[parent]

    # Method `_Reader.holes()`:
    def holes(self, found: object, outline: Outline) -> None:
        """Read the holes, their kinds, centers and sizes checked.

        Arguments:
        * `found` (`object`): The file's `holes`.
        * `outline` (`Outline`): Given the good ones.
        """
        if not isinstance(found, list):
            self.note("holes", "is not a list of tables")
            return
        index: int
        table: object
        for index, table in enumerate(found):
            where: str = f"holes[{index}]"
            if not isinstance(table, dict):
                self.note(where, "is not a table")
                continue
            kind: object = table.get("kind")
            at: object = table.get("at")
            letter: object = table.get("letter")
            sizes: list[object] = [table.get(size, "") for size in HOLE_SIZES]
            if kind not in HOLE_KINDS:
                self.note(where, f"kind is not one of {', '.join(HOLE_KINDS)}")
            elif not (
                isinstance(at, list)
                and len(at) == 2
                and all(_is_number(number) for number in at)
            ):
                self.note(where, "at is not [x, y]")
            elif not isinstance(letter, str) or not letter:
                self.note(where, "needs a letter")
            elif not all(isinstance(size, str) for size in sizes):
                self.note(where, f"{', '.join(HOLE_SIZES)} must be text")
            elif kind == PLAIN and any(sizes):
                self.note(where, "a plain hole has only its letter's size")
            else:
                outline.holes.append(
                    Hole(
                        str(kind),
                        (float(at[0]), float(at[1])),
                        letter,
                        *(str(size) for size in sizes),
                    )
                )

    # Method `_Reader.vertices()`:
    def vertices(
        self, found: object, names: list[str]
    ) -> list[tuple[float, float]]:
        """Read the named corners (version 5 on, #787): at least 3,
        each `name` (unique, not an end's word) and `at = [x, y]`.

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
                and all(_is_number(value) for value in at)
            ):
                self.note(where, "needs at = [x, y]")
            elif not isinstance(name, str) or not VERTEX_NAME.fullmatch(name):
                self.note(
                    where,
                    f"name = {name!r}: not a letter, then"
                    " letters, digits or _",
                )
            elif name in ENDS.values():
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

    # Method `_Reader.letters()`:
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

    # Method `_Reader.dimension()`:
    def dimension(
        self, where: str, table: object, outline: Outline
    ) -> Dimension | None:
        """Read one dimension, its ends checked against the corners.

        Arguments:
        * `where` (`str`): The entry, for messages.
        * `table` (`object`): Its table.
        * `outline` (`Outline`): The corners and letters read so far.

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
            each.letter for each in outline.letters
        }:
            # A mark is letterless (#233).
            self.note(where, f"letter {letter!r} is not in [letters]")
        ends: list[tuple[int, int]] = [
            self.end(where, key, table.get(key), kind == ANGLE)
            for key in ("from", "to")
        ]
        numbers: list[object] = [table.get("offset"), table.get("along")]
        if not all(_is_number(value) for value in numbers):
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
            and all(_is_number(value) for value in moved)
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

    # Method `_Reader.end()`:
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

    # Method `_Reader.corner()`:
    def corner(self, value: object) -> int | None:
        """Return the corner a file names, by its name (#787).

        Arguments:
        * `value` (`object`): What the file has.

        Returns:
        * (`int | None`): Its index, or `None` when it is not one.
        """
        return self.corners.get(value) if isinstance(value, str) else None

    # Method `_Reader.places()`:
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
                and _is_number(place[1])
                and _is_number(place[2])
            ):
                places.append((place[0], float(place[1]), float(place[2])))
            else:
                self.note(
                    where, f"places: {place!r} is not [kind, offset, along]"
                )
        return tuple(places)


# Function `_is_number()`:
def _is_number(value: object) -> bool:
    """Return whether a TOML value is a number (not a flag).

    Arguments:
    * `value` (`object`): The value.

    Returns:
    * (`bool`): Whether it is an `int` or a `float`.
    """
    return isinstance(value, (int, float)) and not isinstance(value, bool)


# Function `_string()`:
def _string(text: str) -> str:
    """Return text as a TOML basic string (JSON's escapes suit it).

    Arguments:
    * `text` (`str`): The text.

    Returns:
    * (`str`): The quoted string.
    """
    return json.dumps(text, ensure_ascii=False)


# Function `_number()`:
def _number(value: float) -> str:
    """Return a float as TOML, the shortest that reads back the same.

    Arguments:
    * `value` (`float`): The number.

    Returns:
    * (`str`): Its text.
    """
    return repr(float(value))
