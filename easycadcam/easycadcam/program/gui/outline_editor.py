"""The 2D outline editor (`T.oe~6.2`).

A window with X and Y axes, an origin square, a grid that gets finer
as one zooms in (#12, #13), and an outline whose corners are pull
squares, dragged and snapped to the grid (Shift drags freely).  Each
edge ends in a small arrowhead showing the winding, counterclockwise
(#4).  The wheel zooms about the pointer (#3); dragging the origin or
empty space pans the view (#6).  There are no modes (#58): dragging
moves (a corner, a dimension's line); each click adds to the
selection (empty space clears it), and the bar's buttons act on it.
[Dimension] dimensions what is selected (#234): one edge's
length, the angle at one corner, the angle between two edges, or the
last two points clicked, before or after it is pressed (#60).
The buttons sit in tabs of related ones (#319); no menus (#11), and
no shortcut keys (#589: in the GUI a key can reach the wrong panel).
[Most Common]: [Undo], [Redo] (#18, a whole drag being one change),
[Delete], [Dimension], [Fit], [Rotate Diagram].  [Draw]: [Delete],
[Dimension], [Dim. Kind \u21bb], [New Letter], [Revolve].  [View]:
[Grid], [Snap], [Fit], [Overview], [Hide], [Rotate Diagram], [Font
+], [Font -] (#273), [Show Marks].  Marks (an edge level
or upright, a corner on an axis) are made by dragging, a corner
snapping onto them (`T.tfo~6.5` #451), and drawn only while [Show
Marks] is on.  The refusals and hints show under the
tabs.  Below the drawing, past a bar dragged up and down, the
letters' table (#27): letter, long name, default value with its
unit, help, each kept and checked at every keystroke.

The scene is in unitless drawing steps (letters give the real sizes,
#15), Y up.  It runs in a panel of `easycadcam.program.run` (`T.og~6.9` #S5):
`--outline FILE`, `--tutorial FILE`, `--record [FILE]`.
"""

# `require()` must run between `layeredtree.packages` and its
# Qt modules, which splits the package's imports (C0412).
# pylint: disable=ungrouped-imports
import copy
import math
import re
import threading
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from enum import StrEnum
from functools import partial
from pathlib import Path
from typing import ClassVar, assert_never

from layeredtree.overrides import override
from layeredtree.packages import require

# `PySide6` lives in `~/.easycadcam/packages/`, so it is put on
# `sys.path` (and fetched, the first time) before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from layeredtree.drawing.anchors import Anchor  # noqa: E402
from layeredtree.drawing.appearance import Color, Hatch, material_look  # noqa: E402
from layeredtree.drawing.bindings import (  # noqa: E402
    Moves,
    Point,
    locate,
    rider_shift,
)
from layeredtree.drawing.diagram import TEXT, Stroke, Weight, svg  # noqa: E402
from layeredtree.drawing.diagram_svg import (  # noqa: E402
    Mark,
    arrow_marks,
    label_marks,
)
from layeredtree.drawing.dimension_diagram import (  # noqa: E402
    Fillet,
    circle_radius,
    fillet_arcs,
    upright_text,
)
from layeredtree.drawing.dimensions import (  # noqa: E402
    ANGLE,
    AXES,
    DIAMETER,
    HORIZONTAL,
    LENGTH,
    ON_AXIS,
    ORIGIN,
    RADIUS,
    VERTICAL,
    X_AXIS,
    Y_AXIS,
    Dimension,
    Edge,
    Formula,
    Solution,
    is_mark,
    next_kind,
    placement_problem,
    snapped,
    solve,
    tip_on_origin,
    without_marks,
)
from layeredtree.drawing.geometry import LineSegment, XYSegment  # noqa: E402
from layeredtree.drawing.geometry_file import (  # noqa: E402
    ENDS,
    Circle,
    Geometry,
    letter_scope_problems,
)
from layeredtree.drawing.letters import (  # noqa: E402
    Letter,
    next_letter,
)
from layeredtree.drawing.looks import Arrow, Label  # noqa: E402
from layeredtree.drawing.values import (  # noqa: E402
    circle_in_loop,
    crossings,
    overlaps,
    placed_corners,
    poking_out,
    set_letters,
    values_cross,
)
from layeredtree.gui import theme  # noqa: E402
from layeredtree.gui.dimension_items import (  # noqa: E402
    TEXT_PEN_PIXELS,
    TEXT_PIXELS,
    DimensionHandle,
    DimensionItem,
    angle_arc,
    edge_arc,
    edge_start,
    edge_way,
    left_of,
    make_dimensions,
    middle_rays,
)
from layeredtree.gui.flow_layout import FlowLayout  # noqa: E402
from layeredtree.gui.geometry_editor import (  # noqa: E402
    BUTTON_HELP,
    CIRCLE,
    LEAST_CORNERS,
    MIRRORED,
    POLYGON,
    SQUARE_PIXELS,
    THIN_PIXELS,
    GeometryEditor,
    GeometryView,
    History,
    MiddleCircle,
    arrowhead,
    mirror_code,
    real_point,
    rides,
    snap,
    stroke_path,
)
from layeredtree.gui.geometry_editor import CornerCircle as BaseCorner  # noqa: E402
from layeredtree.gui.geometry_editor import EdgeHandle as BaseEdge  # noqa: E402
from layeredtree.history import History as ShopHistory  # noqa: E402
from PySide6.QtCore import (  # noqa: E402
    QPoint,
    QPointF,
    QRect,
    QRectF,
    Qt,
    QTimer,
)
from PySide6.QtGui import (  # noqa: E402
    QBrush,
    QColor,
    QFont,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QTransform,
)
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSceneMouseEvent,
    QLabel,
    QLineEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QStyleOptionGraphicsItem,
    QWidget,
)

from ..model import MM_PER  # noqa: E402
from ..model_cache import Cacheable  # noqa: E402
from ..shops import (  # noqa: E402
    OUTLINE_SUFFIX,
    material_looks,
    outline_stem,
    shop_of,
)
from . import outline_exposed  # noqa: E402
from .assembly_file import move_outline, used_by  # noqa: E402
from .cad_units import FIRST_UNIT  # noqa: E402
from .hides import (  # noqa: E402
    HIDE_X,
    HIDE_Y,
    Hide,
    across,
    inside_spans,
    lay,
    minus,
    strip,
)
from .outline_attachments import attachment_strokes  # noqa: E402
from .outline_cuts import cut_pieces  # noqa: E402
from .outline_diagram import (  # noqa: E402
    hatch_strokes,
    hole_sizes,
    outline_sheet,
    outline_strokes,
)
from .outline_file import (  # noqa: E402
    Attachment,
    Cut,
    Hole,
    Outline,
    outline_from_text,
    outline_text,
    writable,
)
from .outline_polygon import outline_cacheable, outline_unit  # noqa: E402
from .outline_values import (  # noqa: E402
    DEFAULT_TOOL_MATERIAL,
    ToolValues,
    ValuesTable,
)
from .solid_viewer import VIEWER, ViewerError  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# Screen sizes, in pixels: a corner circle's width, an arrowhead's length,
# the outline's and the thin lines' widths (#26), and the least gap
# between minor grid lines.

# How near a dragged corner snaps level, upright or onto an axis, on
# screen (`T.tfo~6.5` #451).
SNAP_PIXELS: float = 6.0

# A lit corner's square (#199) is this much bigger.
LIT_SCALE: float = 1.8
ARROW_PIXELS: float = 9.0


THICK_PIXELS: float = 2.0
CHOSEN_PIXELS: float = 2.5


# The note's letter (#120): "All undimensioned fillets are radius UDF",
# and its choice, standing for it before it is made.
NOTE_LETTER: str = "UDF"
NOTE_CHOICE: str = "*note*"

# A dimension's extension lines run this far past its line, and its
# letter sits this far from it (pixels); the letters' size (points).
LETTER_GAP_PIXELS: float = 4.0
LETTER_POINTS: int = 11


# Each button's word (#20); no keys (#589: a key can reach the wrong
# panel).
BUTTON_WORDS: tuple[str, ...] = (
    "Grid",
    "Snap",
    "Delete",
    "Dimension",
    "Dim. Kind",
    "Revolve",
    "Rotate Diagram",
    "Font +",
    "Font -",
    "Hide",
    "Fit",
    "Undo",
    "Redo",
    "New Letter",
    "New Polygon",
    "New Circle",
    "Cut Line",
    "New Attachment",
    "Show Marks",
    "Show Names",
    "Show Dimensions",
)

# What each button does, shown on the message line while the pointer
# rests on it (`T.ge~4` #o98b): the base's, and the outline's own.
CAD_HELP: dict[str, str] = {
    **BUTTON_HELP,
    "Delete": "delete what is chosen: corners, edges or dimensions.",
    "Dimension": "dimension the chosen corners or edges.",
    "Dim. Kind": "change the chosen dimension's kind.",
    "Revolve": "a round tool: revolve the outline about its axis.",
    "Rotate Diagram": "turn the drawing a quarter turn.",
    "Font +": "make the dimensions' text larger.",
    "Font -": "make the dimensions' text smaller.",
    "Hide": "cut a long stretch out of the drawing, with a break line.",
    "New Letter": "add a letter to the letters table.",
    "New Polygon": "add a polygon.",
    "Cut Line": "add a cut line, where the drawing is cut.",
    "New Attachment": "add an attachment point.",
    "Show Marks": "show or hide the marks that hold corners in line.",
    "Show Names": "show or hide the corners' names.",
    "Show Dimensions": "show or hide the dimensions; they still hold.",
}

# The buttons that change the outline, greyed while it is read only
# (#590b, #590c); the rest only change the view.
CHANGE_WORDS: tuple[str, ...] = (
    "Delete",
    "Dimension",
    "Dim. Kind",
    "New Letter",
    "New Polygon",
    "New Circle",
    "Cut Line",
    "New Attachment",
    "Revolve",
    "Hide",
    "Rotate Diagram",
    "Show Dimensions",
    "Undo",
    "Redo",
)


# What a refused change says, by why the outline may not be changed
# (#590b, `T.toasl~6.8` #755-#757).
READ_ONLY_MESSAGE: str = (
    "This tab only shows the outline: [Most Common] or [Draw] changes it."
)
NEWER_MESSAGE: str = (
    "A newer easycadcam wrote this outline: it is shown, never saved."
)
LOCKED_MESSAGE: str = (
    "This outline is read only: [Copy Shop] makes a shop of your own."
)
TOOL_MESSAGE: str = (
    "Only this tool's values change here; its kind's outline is "
    "changed where it is opened itself."
)


# The modes that change the outline, barred while it is locked or a
# tool's (`T.ge~4` #q79); [View] only views, its changing buttons
# greyed.
CHANGING_MODES: tuple[str, ...] = ("Most Common", "Draw")

# The least width of the outline's place, so that it reads.
FILE_FIELD_WIDTH: int = 200


# Class `ViewTab`:
class ViewTab(StrEnum):
    """The drawing's tabs (`T.toasl~6.8` #755), in their order.

    Attributes:
    * `DRAWING`: The working view, hide strips cut out; look only.
    * `LIGHT_PREVIEW`: The diagram the outline makes, as its `.svg`
      (`T.ge~4` #u17).
    * `EDIT`: The whole drawing, strips shaded; where it is changed.
    """

    DRAWING = "Drawing"
    LIGHT_PREVIEW = "Light Preview"
    EDIT = "Edit"


# The buttons in tabs of related ones (#319), the most used first; a
# button may sit on more than one tab.
BUTTON_TABS: tuple[tuple[str, tuple[str, ...]], ...] = (
    # Look only (`T.ge~4` #q79): the working view, and its `.svg`.
    ("Drawing", ()),
    (ViewTab.LIGHT_PREVIEW.value, ()),
    (
        "Most Common",
        ("Undo", "Redo", "Delete", "Dimension", "Fit", "Rotate Diagram"),
    ),
    (
        "Draw",
        (
            "Delete",
            "Dimension",
            "Dim. Kind",
            "New Letter",
            "New Polygon",
            "New Circle",
            "Cut Line",
            "New Attachment",
            "Revolve",
        ),
    ),
    (
        "View",
        (
            "Grid",
            "Snap",
            "Fit",
            "Hide",
            "Rotate Diagram",
            "Font +",
            "Font -",
            "Show Marks",
            "Show Names",
            "Show Dimensions",
        ),
    ),
)


GRIP_PIXELS: float = 11.0

# The working view (#170, #172): the gap at a cut, and a long break
# line's zigzag, half its length and its height (pixels).
GAP_PIXELS: float = 20.0
ZIG_HALF_PIXELS: float = 10.0
ZIG_HIGH_PIXELS: float = 6.0

# Half the length of the small S ending a dimension line at a cut.
ESS_PIXELS: float = 9.0


# The first outline: a triangle around the origin, counterclockwise.
TRIANGLE: tuple[tuple[float, float], ...] = (
    (-4.0, -3.0),
    (4.0, -3.0),
    (0.0, 4.0),
)


# Function `triangle()`:
def triangle() -> list[tuple[float, float]]:
    """Return a fresh copy of the first outline, `TRIANGLE`."""
    return list(TRIANGLE)


# Class `Drawing`:
# Function `_reached()`:
def _reached(edge: Edge, count: int) -> int:
    """Return the corner an angle's edge reaches, as a `Dimension`
    keeps it: -1 for an axis or the corner after it in `points`
    (#797).

    Arguments:
    * `edge` (`Edge`): The corners it leaves and reaches.
    * `count` (`int`): How many corners there are.

    Returns:
    * (`int`): `Dimension.start_to` or `end_to`.
    """
    if edge[0] in AXES or edge[1] == (edge[0] + 1) % count:
        return -1
    return edge[1]


# Class `Drawing`:
@dataclass(slots=True)
class Drawing(Outline):
    """The outline being drawn: an `Outline` (what its file holds,
    corners in drawing steps) with the editor's own state.

    Attributes:
    * `points` (`list[tuple[float, float]]`): The corners, in order,
      counterclockwise (the first triangle when none are given).
    * `letters` (`list[Letter]`): The letters naming its sizes.
    * `dimensions` (`list[Dimension]`): The dimensions, by letter.
    * `revolve` (`bool`): Whether it is revolved about the Y axis
      (#32): a round tool, drawn at X >= 0 only.
    * `note_radius` (`str`): The letter of every fillet without a
      radius of its own (#116), "" before the first fillet.
    * `hides` (`list[Hide]`): The hide strips (#157).
    * `text_height` (`float`): The diagram's letter height; 0 picks
      one (#280).
    * `turns` (`int`): Quarter turns clockwise it is shown (#300).
    * `scale` (`float`): Drawing steps per millimeter, once the
      drawing follows the values (#148); 0 before.
    * `names` (`list[str]`): Each corner's name (#787).
    * `polygons` (`list[Polygon]`): The polygons (#765).

    Constructor:
    * `Drawing(points, names, polygons, circles, text_height, turns,
      letters, dimensions, revolve, note_radius, hides, holes, cuts,
      levels, revolved, attachments)`
    """

    # Remaining attributes (alphabetized):
    scale: float = field(init=False, default=0.0)

    # Method `Drawing.__post_init__()`:
    @override
    def __post_init__(self) -> None:
        """Start from the first triangle when no corners are given."""
        if not self.points:
            self.points[:] = triangle()
        self.fill_names()
        self.fill_polygons()

    # Method `Drawing.follow_angles()`:
    def follow_angles(self) -> None:
        """Turn each angle to the side its edges are drawn on (#68):
        rays toward the edges' middles, measured counterclockwise from
        the edge that makes it under 180 degrees.  Parallel edges
        keep their rays."""
        dimension: Dimension
        for dimension in self.dimensions:
            if dimension.kind != ANGLE:
                continue
            rays: tuple[int, int] | None = middle_rays(
                self.points,
                dimension.start,
                dimension.end,
                (dimension.start_to, dimension.end_to),
            )
            if rays is None:
                continue
            dimension.rays = rays
            arc: tuple[QPointF, float, float] | None = angle_arc(
                self.points, dimension
            )
            if arc is not None and arc[2] > 180.0:
                dimension.start, dimension.end = dimension.end, dimension.start
                dimension.start_to, dimension.end_to = (
                    dimension.end_to,
                    dimension.start_to,
                )
                dimension.rays = (rays[1], rays[0])

    # Method `Drawing.new_circle()`:
    @override
    def new_circle(self, corner: int) -> str:
        """Add a circle (`Geometry.new_circle()`), none on a revolved
        outline.

        Arguments:
        * `corner` (`int`): A corner of the polygon.

        Returns:
        * (`str`): The new circle's name; "" when the outline is
          revolved or no polygon has the corner (nothing changed).
        """
        if self.revolve:
            return ""
        return Geometry.new_circle(self, corner)

    # Method `Drawing.circle_diameter()`:
    @override
    def circle_diameter(self, span: float) -> str:
        """Return a new circle's diameter in the outline's unit, at the
        drawing's scale when known.

        Arguments:
        * `span` (`float`): The diameter, in drawing steps.

        Returns:
        * (`str`): The diameter with its unit.
        """
        unit: str = outline_unit(self)
        size: float = span / self.scale if self.scale > 0.0 else span
        per: float = float(MM_PER[unit])
        return f"{size / per:.4g} {unit}"

    # Method `Drawing.circle_placed()`:
    @override
    def circle_placed(self, name: str, polygon: str) -> None:
        """Make a new circle its polygon's child.

        Arguments:
        * `name` (`str`): The circle's name.
        * `polygon` (`str`): The polygon's name.
        """
        self.set_parent(name, polygon)

    # Method `Drawing.new_attachment()`:
    def new_attachment(self, corner: int, toward: int = -1) -> str:
        """Add an attachment (`T.sa~6.11` #889) at a corner, its X axis
        toward another (-1: the outline's +X).

        Arguments:
        * `corner` (`int`): Its vertex's index.
        * `toward` (`int`): The vertex it points at, or -1.

        Returns:
        * (`str`): Its name, `attach1`, `attach2`, ... unused.
        """
        used: set[str] = {each.name for each in self.attachments}
        number: int = 1
        while f"attach{number}" in used:
            number += 1
        name: str = f"attach{number}"
        self.attachments.append(
            Attachment(
                name,
                self.names[corner],
                self.names[toward] if toward >= 0 else "",
            )
        )
        return name

    # Method `Drawing.new_cut()`:
    def new_cut(self, corner: int) -> str:
        """Add a cut line (`T.sa~6.11` #776, #861) across the middle
        of the first polygon through a corner, left to right and a
        little beyond, looking toward -Y; its three vertices are made
        last, with no dimensions.

        Arguments:
        * `corner` (`int`): A corner of the polygon.

        Returns:
        * (`str`): The cut's name; "" when the outline is revolved or
          no polygon has the corner (nothing changed).
        """
        if self.revolve:
            return ""
        loop: list[int] = self.loop_with(corner)
        if not loop:
            return ""
        xs: list[float] = [self.points[at][0] for at in loop]
        ys: list[float] = [self.points[at][1] for at in loop]
        middle: float = (min(ys) + max(ys)) / 2.0
        beyond: float = (max(xs) - min(xs)) / 8.0
        places: list[tuple[float, float]] = [
            (min(xs) - beyond, middle),
            (max(xs) + beyond, middle),
            ((min(xs) + max(xs)) / 2.0, middle - beyond),
        ]
        names: list[str] = []
        place: tuple[float, float]
        for place in places:
            self.points.append(place)
            names.append(self.new_name())
            self.names.append(names[-1])
        name: str = self.new_cut_name()
        self.cuts.append(Cut(name, names))
        return name

    # Method `Drawing.forget_vertex()`:
    @override
    def forget_vertex(self, gone: str) -> None:
        """Take away what a deleted vertex held
        (`Geometry.forget_vertex()`), and the cut lines and
        attachments through it (`T.sa~6.11` #861).

        Arguments:
        * `gone` (`str`): The vertex's name.
        """
        Geometry.forget_vertex(self, gone)
        self.cuts[:] = [cut for cut in self.cuts if gone not in cut.vertices]
        self.attachments[:] = [
            each
            for each in self.attachments
            if gone not in (each.at, each.toward)
        ]

    # Method `Drawing.remove()`:
    @override
    def remove(self, index: int) -> None:
        """Remove a corner (`Geometry.remove()`), with the hide strips
        placed from it (#446).

        Arguments:
        * `index` (`int`): The corner.
        """
        Geometry.remove(self, index)
        self.hides[:] = [
            replace(
                hide,
                below=hide.below - (hide.below > index),
                above=hide.above - (hide.above > index),
            )
            for hide in self.hides
            if index not in (hide.below, hide.above)
        ]


# Class `CornerCircle`:
class CornerCircle(BaseCorner):
    """A corner's circle (`geometry_editor.CornerCircle`): where it
    sits (on a corner, mid-edge) tells it from an edge's smaller
    circle.

    A click while a fillet letter is armed fillets its corner (#214).
    A revolved outline's mirrored half has circles too (#474): one
    moves its corner as the mirror image of the drag, and acts on
    that corner (#476).

    Attributes:
    * `editor` (`OutlineView`): The view it is drawn in.
    * `mirrored` (`bool`): Whether it sits on the corner's mirror
      image across the Y axis.
    """

    # Method `CornerCircle.__init__()`:
    def __init__(
        self, editor: "OutlineView", index: int, mirrored: bool = False
    ) -> None:
        """Make the circle of one corner.

        Arguments:
        * `editor` (`OutlineView`): The view it is drawn in.
        * `index` (`int`): Its corner's index in the drawing.
        * `mirrored` (`bool`): Whether it sits on the corner's mirror
          image (#474).
        """
        self.editor: OutlineView = editor
        self.mirrored: bool = mirrored
        super().__init__(editor, index)

    # Method `CornerCircle.code()`:
    @override
    def code(self) -> int:
        """Return what selecting it puts in the selection: its corner,
        or a mirrored one's `mirror_code()` (#478).

        Returns:
        * (`int`): The code.
        """
        return mirror_code(self.index) if self.mirrored else self.index

    # Method `CornerCircle.to_corner()`:
    @override
    def to_corner(self, at: QPointF) -> QPointF:
        """Return where its corner goes: a mirrored one's mirror image;
        a revolved outline keeps to X >= 0.

        Arguments:
        * `at` (`QPointF`): Where it is.

        Returns:
        * (`QPointF`): Where its corner is.
        """
        return _real_half(self.editor, at, self.mirrored)

    # Method `CornerCircle.from_corner()`:
    @override
    def from_corner(self, at: QPointF) -> QPointF:
        """Return where it sits: a mirrored one on the mirror image.

        Arguments:
        * `at` (`QPointF`): Its corner.

        Returns:
        * (`QPointF`): Where it sits.
        """
        return QPointF(-at.x(), at.y()) if self.mirrored else QPointF(at)

    # Method `CornerCircle.shown()`:
    @override
    def shown(self) -> bool:
        """Tell whether it is shown: a mirrored one only on a revolved
        outline, and not where it would cover its corner's own circle
        (#477).

        Returns:
        * (`bool`): True when shown.
        """
        if not self.mirrored:
            return True
        x: float = self.editor.drawing.points[self.index][0]
        return (
            self.editor.drawing.revolve
            and 2.0 * abs(x) * self.editor.zoom() >= SQUARE_PIXELS
        )

    # Method `CornerCircle.remark()`:
    def remark(self) -> None:
        """Remake its corner's marks where it was dropped (#451),
        after the release, as it remakes the squares."""
        self.editor.remark(self.index)

    # Method `CornerCircle.paint_fillet()`:
    def paint_fillet(self) -> None:
        """Fillet its corner by the armed letter: one undo step."""
        if self.editor.armed is not None:
            self.editor.set_fillets([self.index], self.editor.armed)


# Function `_real_half()`:
def _real_half(editor: "OutlineView", at: QPointF, mirrored: bool) -> QPointF:
    """Return the real half's point for a point on screen: a mirrored
    circle's is its mirror image (#475); a revolved outline keeps to
    X >= 0.

    Arguments:
    * `editor` (`OutlineView`): The view.
    * `at` (`QPointF`): The point on screen.
    * `mirrored` (`bool`): Whether it is on the mirrored half.

    Returns:
    * (`QPointF`): The real half's point.
    """
    real: QPointF = QPointF(-at.x(), at.y()) if mirrored else QPointF(at)
    if editor.drawing.revolve and real.x() < 0.0:
        real.setX(0.0)
    return real


# The hatch angles Qt draws, and their brushes (#810), by the set of
# angles, each turned to 0, 45, 90 or 135 degrees.
HATCH_STYLES: dict[frozenset[int], Qt.BrushStyle] = {
    frozenset({0}): Qt.BrushStyle.HorPattern,
    frozenset({90}): Qt.BrushStyle.VerPattern,
    frozenset({45}): Qt.BrushStyle.BDiagPattern,
    frozenset({135}): Qt.BrushStyle.FDiagPattern,
    frozenset({0, 90}): Qt.BrushStyle.CrossPattern,
    frozenset({45, 135}): Qt.BrushStyle.DiagCrossPattern,
}


# Function `hatch_style()`:
def hatch_style(hatch: Hatch) -> Qt.BrushStyle:
    """Return the Qt brush nearest a hatch, for the screen (#810).

    Arguments:
    * `hatch` (`Hatch`): The hatch.

    Returns:
    * (`Qt.BrushStyle`): Its lines' angles, each to the nearest 45
      degrees; a pair Qt has no brush for takes its first set's.
    """
    angles: list[int] = [
        round(lines.angle / 45.0) * 45 % 180 for lines in hatch.lines
    ]
    return HATCH_STYLES.get(
        frozenset(angles), HATCH_STYLES[frozenset(angles[:1])]
    )


# Class `OutlineItem`:
class OutlineItem(QGraphicsItem):
    """The outline: thick edges, each ending in a small arrowhead,
    each polygon hatched by its material (`T.sa~6.11` #808, #812).

    Attributes:
    * `drawing` (`Drawing`): What it draws.
    * `hatch` (`Hatch | None`): The hatch of the material it is
      drawn for (a tool's, `appearance.material_look()`), over every
      polygon; `None` (a bare outline) hatches nothing (#840).
    """

    # Method `OutlineItem.__init__()`:
    def __init__(self, drawing: Drawing) -> None:
        """Make the outline of a drawing.

        Arguments:
        * `drawing` (`Drawing`): What it draws.
        """
        super().__init__()
        self.drawing: Drawing = drawing
        self.hatch: Hatch | None = None
        self.setZValue(1.0)

    # Method `OutlineItem.refresh()`:
    def refresh(self) -> None:
        """Draw again after the corners moved."""
        self.prepareGeometryChange()
        self.update()

    # Method `OutlineItem.boundingRect()`:
    @override
    def boundingRect(self) -> QRectF:
        """Return a box around the corners, with room for the arrows."""
        xs: list[float] = [x for x, _ in self.drawing.points]
        ys: list[float] = [y for _, y in self.drawing.points]
        if self.drawing.revolve:
            xs += [-x for x in xs]
        box: QRectF = QRectF(
            min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
        )
        margin: float = 0.05 * max(box.width(), box.height(), 1.0)
        return box.adjusted(-margin, -margin, margin, margin)

    # Method `OutlineItem.paint_crossings()`:
    def paint_crossings(
        self, painter: QPainter, corners: list[QPointF]
    ) -> None:
        """Draw the edges that cross (#242) red and thick, over the
        outline.

        Arguments:
        * `painter` (`QPainter`): What draws, in drawing steps.
        * `corners` (`list[QPointF]`): The corners.
        """
        crossed: set[Edge] = {
            edge
            for pair in crossings(self.drawing.points, self.drawing.loops())
            for edge in pair
        }
        bad: QPen = QPen(QColor(theme.colors().problem), 2 * THICK_PIXELS)
        bad.setCosmetic(True)
        painter.setPen(bad)
        start: int
        end: int
        for start, end in sorted(crossed):
            painter.drawLine(corners[start], corners[end])

    # Method `OutlineItem.paint_hatch()`:
    def paint_hatch(
        self, painter: QPainter, fillets: dict[int, Fillet]
    ) -> None:
        """Hatch every polygon by the material it is drawn for, in ink,
        under the outline: drawings are monochrome (#812, #840).  The
        hatch is Qt's, its spacing fixed on screen at any zoom (#810).

        Arguments:
        * `painter` (`QPainter`): What draws, in drawing steps.
        * `fillets` (`dict[int, Fillet]`): From `fillet_arcs()`.
        """
        if self.hatch is None:
            return
        # The hatch's pattern is kept in screen pixels.
        brush: QBrush = QBrush(
            QColor(theme.colors().ink), hatch_style(self.hatch)
        )
        brush.setTransform(painter.worldTransform().inverted()[0])
        area: Stroke
        for area in hatch_strokes(self.drawing, fillets, self.hatch):
            path: QPainterPath = stroke_path(area)
            path.closeSubpath()
            painter.fillPath(path, brush)

    # Method `OutlineItem.paint_thin()`:
    def paint_thin(self, painter: QPainter, strokes: list[Stroke]) -> None:
        """Draw the thin strokes: a shared edge in ink (#845); revolved,
        the mirror half, faint and dashed.

        Arguments:
        * `painter` (`QPainter`): What draws, in drawing steps.
        * `strokes` (`list[Stroke]`): The outline's strokes.
        """
        thin: QPen = QPen(QColor(theme.colors().ink), THIN_PIXELS)
        thin.setCosmetic(True)
        ghost: QPen = QPen(QColor(theme.colors().quiet), THIN_PIXELS)
        ghost.setCosmetic(True)
        ghost.setStyle(Qt.PenStyle.DashLine)
        stroke: Stroke
        for stroke in strokes:
            if stroke.weight != Weight.THICK:
                painter.setPen(ghost if stroke.dashed else thin)
                painter.drawPath(stroke_path(stroke))

    # Method `OutlineItem.paint()`:
    @override
    def paint(
        self,
        painter: QPainter,
        _option: QStyleOptionGraphicsItem,
        _widget: QWidget | None = None,
    ) -> None:
        """Draw the outline's strokes (`outline_strokes()`, the SVG's
        own, #S4) with pens of fixed pixel widths (#302), then the
        editing aids: crossings and an arrowhead along each edge (a
        fillet's dashes to its sharp corner are its own, #117)."""
        # Pens are cosmetic: their widths are pixels at any zoom.
        ink: QColor = QColor(theme.colors().ink)
        pen: QPen = QPen(ink, THICK_PIXELS)
        pen.setCosmetic(True)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        fillets: dict[int, Fillet] = fillet_arcs(
            self.drawing, self.drawing.scale
        )
        # In [Edit] an edge two polygons share is thick, for editing;
        # in [Drawing] it is thin, as on the diagram (#851).
        scene: QGraphicsScene | None = self.scene()
        editing: bool = scene is not None and any(
            isinstance(view, OutlineView) and view.overview
            for view in scene.views()
        )
        strokes: list[Stroke] = outline_strokes(
            self.drawing, fillets, thin_shared=not editing
        )
        thick: list[Stroke] = [
            stroke for stroke in strokes if stroke.weight == Weight.THICK
        ]
        self.paint_hatch(painter, fillets)
        painter.setPen(pen)
        stroke: Stroke
        for stroke in thick:
            painter.drawPath(stroke_path(stroke))

        self.paint_thin(painter, strokes)

        corners: list[QPointF] = [
            QPointF(x, y) for x, y in self.drawing.points
        ]
        self.paint_crossings(painter, corners)

        # Each arrowhead is `ARROW_PIXELS` long on screen, pointing
        # along its edge to where it ends.
        painter.setPen(pen)
        world: QTransform = painter.worldTransform()
        # A quarter turn moves the scale off the diagonal (#300).
        scale: float = math.hypot(world.m11(), world.m12())
        length: float = ARROW_PIXELS / max(scale, 1e-12)
        painter.setBrush(ink)
        segment: XYSegment
        for segment in (
            segment for stroke in thick for segment in stroke.segments
        ):
            if isinstance(segment, LineSegment):
                painter.drawPath(
                    arrowhead(
                        QPointF(*segment.start), QPointF(*segment.end), length
                    )
                )
        self.paint_attachments(painter, scale)

    # Method `OutlineItem.paint_attachments()`:
    def paint_attachments(self, painter: QPainter, scale: float) -> None:
        """Draw each attachment's symbol (`T.sa~6.11` #889, #895b),
        its letters `TEXT_PIXELS` high, upright when the view turns.

        Arguments:
        * `painter` (`QPainter`): What draws, in drawing steps.
        * `scale` (`float`): Pixels per drawing step.
        """
        ink: QColor = QColor(theme.colors().ink)
        pen: QPen = QPen(ink, THIN_PIXELS)
        pen.setCosmetic(True)
        letter: QPen = QPen(ink, max(THIN_PIXELS, TEXT_PEN_PIXELS))
        letter.setCosmetic(True)
        painter.setBrush(ink)
        stroke: Stroke
        for stroke in upright_text(
            attachment_strokes(self.drawing, TEXT_PIXELS / max(scale, 1e-12)),
            self.drawing.turns,
        ):
            path: QPainterPath = stroke_path(stroke)
            if stroke.filled:
                path.closeSubpath()
                painter.setPen(pen)
                painter.drawPath(path)
            else:
                painter.strokePath(
                    path, letter if stroke.role == TEXT else pen
                )


# Function `tool_drawing()`:
def tool_drawing(drawing: Drawing, values: dict[str, str]) -> Drawing:
    """Return an outline drawn for one tool, in its true proportions.

    The tool's values go into the letters, and the corners go where
    they put them, at the outline's own scale, so a tool and its
    kind's diagram are drawn alike (`T.toasl~6.8` #737a, #737b).  A
    tool bigger than its kind's outline is shrunk into the same box
    (#737c); a smaller one keeps its size.

    Arguments:
    * `drawing` (`Drawing`): The kind's outline (not changed).
    * `values` (`dict[str, str]`): The tool's values, by letter.

    Returns:
    * (`Drawing`): A new drawing; the outline's corners when the
      values can not be drawn.
    """
    # The outline's own scale, from its defaults.
    scale: float = placed_corners(
        drawing.points,
        drawing.letters,
        drawing.dimensions,
        drawing.scale,
        drawing.loops(),
    )[1]
    tool: Drawing = copy.deepcopy(drawing)
    set_letters(tool.letters, values)
    points: list[tuple[float, float]] = placed_corners(
        tool.points, tool.letters, tool.dimensions, scale, tool.loops()
    )[0]

    # Into the outline's box, never bigger.
    factor: float = 1.0
    axis: int
    for axis in (0, 1):
        old: float = _extent(drawing.points, axis)
        new: float = _extent(points, axis)
        if new > old > 0.0:
            factor = min(factor, old / new)
    tool.points = [(x * factor, y * factor) for x, y in points]
    tool.scale = scale * factor
    return tool


# Function `_extent()`:
def _extent(points: list[tuple[float, float]], axis: int) -> float:
    """Return how far the corners spread along one axis.

    Arguments:
    * `points` (`list[tuple[float, float]]`): The corners.
    * `axis` (`int`): 0 for X, 1 for Y.

    Returns:
    * (`float`): The spread; 0 for no corners.
    """
    coordinates: list[float] = [point[axis] for point in points]
    return max(coordinates) - min(coordinates) if coordinates else 0.0


# Function `tool_svg()`:
def tool_svg(outline: Path, values: dict[str, str], material: str = "") -> str:
    """Return a tool's diagram: its kind's outline, drawn for it and
    hatched by its material (`T.sa~6.11` #840).

    Arguments:
    * `outline` (`Path`): The kind's `.mechdraw.toml`.
    * `values` (`dict[str, str]`): The tool's values, by letter.
    * `material` (`str`): The tool's material ("": HSS, #821).

    Returns:
    * (`str`): The `.svg`, as the outline's own is written.
    """
    return svg(
        outline_sheet(
            tool_drawing(drawing_from(outline), values),
            hatch=tool_hatch(outline, material),
        )
    )


# Function `tool_hatch()`:
def tool_hatch(outline: Path | None, material: str) -> Hatch | None:
    """Return the hatch of a tool's material, from the outline's own
    shop (the example shop's for one in none, #809).

    Arguments:
    * `outline` (`Path | None`): The kind's outline file, if any.
    * `material` (`str`): The tool's material ("": HSS, #821).

    Returns:
    * (`Hatch | None`): Its hatch.
    """
    return material_look(
        material or DEFAULT_TOOL_MATERIAL,
        material_looks(shop_of(outline)),
    ).hatch


# Function `svg_path()`:
def svg_path(path: Path) -> Path:
    """Return where an outline file's diagram is written (#248):
    beside it, `NAME.mechdraw.svg` for `NAME.mechdraw.toml`.

    Arguments:
    * `path` (`Path`): The outline file.

    Returns:
    * (`Path`): Its `.svg`, which follows the viewer's theme.
    """
    # The same name, its last suffix `.svg`.
    return path.with_suffix(".svg")


# Function `shift_at()`:
def shift_at(pieces: list[tuple[float, float, float]], at: float) -> float:
    """Return how far the working view shifts a place: by its piece.

    Arguments:
    * `pieces` (`list[tuple[float, float, float]]`): From
      `OutlineView.cut_offsets()`.
    * `at` (`float`): The place.

    Returns:
    * (`float`): The shift (0 inside a cut, or past every piece).
    """
    low: float
    high: float
    shift: float
    for low, high, shift in pieces:
        if low <= at <= high:
            return shift
    return 0.0


# Class `EdgeHandle`:
class EdgeHandle(BaseEdge):
    """An edge's handle (`geometry_editor.EdgeHandle`).  A revolved
    outline's mirrored edges have them too (#475): the corner is
    pulled out of the real edge as the mirror image of the drag.

    Attributes:
    * `editor` (`OutlineView`): The view it is drawn in.
    * `mirrored` (`bool`): Whether it sits on the edge's mirror image
      across the Y axis.
    """

    # Method `EdgeHandle.__init__()`:
    def __init__(
        self,
        editor: "OutlineView",
        edge: Edge,
        mirrored: bool = False,
    ) -> None:
        """Make the handle of one edge.

        Arguments:
        * `editor` (`OutlineView`): The view it is drawn in.
        * `edge` (`Edge`): The corners it leaves and reaches (#797).
        * `mirrored` (`bool`): Whether it sits on the edge's mirror
          image (#475).
        """
        self.editor: OutlineView = editor
        self.mirrored: bool = mirrored
        super().__init__(editor, edge)

    # Method `EdgeHandle.to_corner()`:
    @override
    def to_corner(self, at: QPointF) -> QPointF:
        """Return the real half's corner for a pull (#475).

        Arguments:
        * `at` (`QPointF`): Where it is pulled.

        Returns:
        * (`QPointF`): Where the corner is.
        """
        return _real_half(self.editor, at, self.mirrored)

    # Method `EdgeHandle.from_corner()`:
    @override
    def from_corner(self, at: QPointF) -> QPointF:
        """Return where it sits: a mirrored one on the mirror image.

        Arguments:
        * `at` (`QPointF`): A point of its edge.

        Returns:
        * (`QPointF`): Where it sits.
        """
        return QPointF(-at.x(), at.y()) if self.mirrored else QPointF(at)

    # Method `EdgeHandle.shown()`:
    @override
    def shown(self, length: float, middle: QPointF) -> bool:
        """Tell whether it is shown: on a long enough edge; a mirrored
        one only on a revolved outline, off the axis (#477).

        Arguments:
        * `length` (`float`): The edge's length on screen (pixels).
        * `middle` (`QPointF`): The edge's middle.

        Returns:
        * (`bool`): True when shown.
        """
        shown: bool = BaseEdge.shown(self, length, middle)
        if self.mirrored:
            shown = (
                shown
                and self.editor.drawing.revolve
                and 2.0 * abs(middle.x()) * self.editor.zoom() >= SQUARE_PIXELS
            )
        return shown


# Class `StripHandle`:
class StripHandle(QGraphicsEllipseItem):
    """A hide strip's circle, in the overview (#173, #178): one on each
    of its four sides resizes it, the middle one moves it; snapped; a
    strip that would cover a corner or a fillet, or not reach right
    across the part, stays put (#165, #180).

    Attributes:
    * `editor` (`OutlineView`): The view it is drawn in.
    * `index` (`int`): Its strip's index in the drawing.
    * `part` (`str`): `"low"`, `"high"` (its sides along the axis),
      `"under"`, `"over"` (across it) or `"whole"`.
    * `before` (`Drawing | None`): The drawing when a drag began.
    * `grabbed` (`tuple[float, float]`): Where the drag began, along
      the axis and across it.
    """

    # Method `StripHandle.__init__()`:
    def __init__(self, editor: "OutlineView", index: int, part: str) -> None:
        """Make one circle of a strip.

        Arguments:
        * `editor` (`OutlineView`): The view it is drawn in.
        * `index` (`int`): Its strip's index in the drawing.
        * `part` (`str`): `"low"`, `"high"` or `"whole"`.
        """
        half: float = GRIP_PIXELS / 2.0
        super().__init__(-half, -half, GRIP_PIXELS, GRIP_PIXELS)
        self.editor: OutlineView = editor
        self.index: int = index
        # Closed set: a `StrEnum` with `match`/`assert_never()`
        # would let mypy catch a missed value (#762).
        self.part: str = part
        self.before: Drawing | None = None
        self.grabbed: tuple[float, float] = (0.0, 0.0)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
        self.setZValue(2.5)

    # Method `StripHandle.place()`:
    def place(self) -> None:
        """Sit in the middle of its side of the strip's rectangle, or
        in its middle (#178); shown in the overview only."""
        hide: Hide = self.editor.drawing.hides[self.index]
        points: list[tuple[float, float]] = self.editor.drawing.points
        low: float
        high: float
        low, high = strip(points, hide)
        near: float
        far: float
        near, far = across(points, hide)
        along: float = {"low": low, "high": high}.get(
            self.part, (low + high) / 2.0
        )
        side: float = {"under": near, "over": far}.get(
            self.part, (near + far) / 2.0
        )
        self.setPos(
            QPointF(side, along)
            if hide.axis == HIDE_Y
            else QPointF(along, side)
        )
        self.setVisible(self.editor.overview)

    # Method `StripHandle.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Get ready to resize or move the strip."""
        self.before = self.editor.drawing.snapshot()
        hide: Hide = self.editor.drawing.hides[self.index]
        at: QPointF = event.scenePos()
        self.grabbed = (
            (at.y(), at.x()) if hide.axis == HIDE_Y else (at.x(), at.y())
        )
        event.accept()

    # Method `StripHandle.mouseMoveEvent()`:
    @override
    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Resize the strip from a side, or move it, if it may go
        there: never over a corner or a fillet (#165), and past the
        part and its dimensions (#180)."""
        assert self.before is not None
        axis: int = self.before.hides[self.index].axis
        low: float
        high: float
        under: float
        over: float
        low, high, under, over = self.proposed(event.scenePos())
        laid: Hide | str = lay(
            self.editor.drawing.points,
            axis,
            low,
            high,
            self.editor.fillet_arcs(axis),
        )
        other: list[float] = [
            point[1 - axis] for point in self.editor.drawing.points
        ]
        least: tuple[float, float] = self.editor.reach(axis)
        if isinstance(laid, Hide) and (
            min(other) - under > least[0] or max(other) + over < least[1]
        ):
            laid = "A hide must reach past the part and its dimensions."
        if isinstance(laid, str):
            self.editor.message = laid
        else:
            laid.under, laid.over = under, over
            self.editor.drawing.hides[self.index] = laid
            self.editor.message = ""
        self.editor.place_handles()
        self.editor.viewport().update()
        self.editor.scene().update()

    # Method `StripHandle.proposed()`:
    def proposed(self, at: QPointF) -> tuple[float, float, float, float]:
        """Return where the strip would go with this circle dragged to
        a point: its two sides along the axis, and how far it reaches
        past the outline on each side across it.

        Arguments:
        * `at` (`QPointF`): The pointer, in the scene.

        Returns:
        * (`tuple[float, float, float, float]`): Low, high, under,
          over.
        """
        assert self.before is not None
        old: Hide = self.before.hides[self.index]
        low: float
        high: float
        low, high = strip(list(self.before.points), old)
        under: float = old.under
        over: float = old.over
        along: float = at.y() if old.axis == HIDE_Y else at.x()
        side: float = at.x() if old.axis == HIDE_Y else at.y()
        other: list[float] = [
            point[1 - old.axis] for point in self.editor.drawing.points
        ]
        if self.part == "whole":
            # Moved: its low side snapped, its size kept.
            width: float = high - low
            low = self._snapped(low + along - self.grabbed[0])
            high = low + width
            shift: float = self._snapped(side - self.grabbed[1])
            under, over = under - shift, over + shift
        elif self.part == "low":
            low = self._snapped(along)
        elif self.part == "high":
            high = self._snapped(along)
        elif self.part == "under":
            under = min(other) - self._snapped(side)
        else:
            over = self._snapped(side) - max(other)
        return low, high, under, over

    # Method `StripHandle.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, _event: QGraphicsSceneMouseEvent) -> None:
        """End the drag: remember it, if it changed the strip."""
        if self.before is not None and self.before.hides != (
            self.editor.drawing.hides
        ):
            self.editor.history.remember(self.before)
        self.before = None

    # Method `StripHandle._snapped()`:
    def _snapped(self, along: float) -> float:
        """Return a place along the axis, snapped when [Snap] is on.

        Arguments:
        * `along` (`float`): The place.

        Returns:
        * (`float`): It, on the grid if snapping.
        """
        if not self.editor.snap_on:
            return along
        return snap(QPointF(along, along), self.editor.step()).x()


# Class `DimensionHandle`:
# A circle keeps its own drag state beside which part of which
# Class `OutlineView`:
# A view holds the drawing's state as well as its items, and Qt's
# event handlers count as public methods.
# pylint: disable-next=too-many-instance-attributes,too-many-public-methods
class OutlineView(GeometryView):
    """The drawing area: a `GeometryView` (grid, zoom, pan; with its
    `grid_shown`, `message`, `pixel_scale`, `glide_ms`, `read_only`,
    `read_only_message` (`READ_ONLY_MESSAGE`, `LOCKED_MESSAGE`,
    `TOOL_MESSAGE`), `snap_on` and `pan_from`; `T.ge~4` #S3) with the
    axes, origin, outline, squares and dimensions.

    Attributes:
    * `drawing` (`Drawing`): The outline being drawn.
    * `history` (`History[Drawing]`): What undo and redo go back and
      forth in.
    * `chosen_points` (`list[int]`):
      The selected points (`ORIGIN` or corners), in the order clicked.
    * `chosen_dimensions` (`list[int]`): The selected dimensions.
    * `chosen_edges` (`list[Edge]`): The selected edges, each by the
      corners it leaves and reaches (an axis as `(X_AXIS, -1)`,
      `T.sa~6.11` #797), in the order clicked.
    * `monochrome` (`bool`): Whether the labels and arrows are drawn
      in the ink alone (`T.ge~4` #S8; True at first).
    * `wanted` (`bool`): Whether [Dimension] waits for points.
    * `letters_changed` (`Callable[[], None]`):
      Called after a new dimension adds a letter (the window sets it).
    * `armed` (`str | None`): The fillet letter a corner clicked takes
      ("" makes it sharp), armed in [Fillets] (#214); `None`: none.
    * `names_shown` (`bool`): Whether [Edit] writes the corners'
      names beside them, [Show Names] (#796).
    * `released` (`Callable[[], None]`):
      Called after a mouse button comes up (the window saves).
    * `overview` (`bool`): Whether the whole drawing is shown, its
      hide strips shaded (#168), not cut out.
    * `hiding` (`bool`): Whether [Hide] waits for a drag (#164).
    * `hide_from` (`QPointF | None`): Where that drag began.
    * `band` (`QGraphicsRectItem`): The rectangle being dragged.
    * `cleared` (`Callable[[], None]`): Called when the selection is
      cleared (the window clears the table's, #125).
    * `restyled` (`Callable[[], None]`): Called after `restyle()`, so
      the window can follow the selection ([Fillets], #142.2).
    * `lit` (`int`): The corner pointed at, on the drawing or by its
      [Fillets] row (-1 for none, #199): drawn bigger and thicker.
    * `lighted` (`Callable[[int], None]`): Called with `lit` when it
      changes (the window frames the row).
    * `lit_letter` (`str`): The letter whose row is pointed at, or
      whose uses a refusal shows ("" for none, #224, #245): its
      dimensions and the corners it rounds are lit.
    * `trouble` (`dict[int, str]`): Fillets too big for their edges,
      by corner (#127; the window finds them).
    * `origin` (`QGraphicsRectItem`): The origin's square.
    * `outline` (`OutlineItem`): The outline.
    * `squares` (`list[CornerCircle]`): The corners' squares.
    * `measures` (`list[DimensionItem]`): The dimensions' items.
    * `handles` (`list[EdgeHandle]`): The edges' handles.
    * `mirror_squares` (`list[CornerCircle]`): The corners' circles on
      a revolved outline's mirrored half (#474).
    * `mirror_handles` (`list[EdgeHandle]`): The mirrored edges'
      handles (#475).
    * `placing` (`bool`): Whether a circle is being put on its corner
      (its move is not a drag).
    * `moving` (`CornerCircle | None`): The circle whose own drag is
      being followed, which Qt places itself.
    * `circles` (`list[DimensionHandle]`): The dimensions' middle
      circles, one per dimension, in order.
    * `tips` (`list[DimensionHandle]`): The dimensions' end circles
      (#470).
    * `grips` (`list[StripHandle]`): The hide strips' circles.
    * `solution` (`Solution`): The corners' formulas, and what is
      amiss.

    Shapes are chosen and dragged as in every view (`T.ge~4` #S15):
    a press inside one, or on a polygon's ⊕ (`middle_circles`), adds
    it to `chosen` and `also`; a drag moves all that is chosen and
    what is bound to it (the holes too, #s04), and a dropped shape
    stands on the smallest shape holding it (`settle()`).
    """

    keys_taken: ClassVar[bool] = False  # No keys (#589).
    # Labels and arrows are only drawn here (`T.ge~4` #s06, #m76).
    looks_chosen: ClassVar[bool] = False

    # Method `OutlineView.__init__()`:
    # Every attribute of the view is set up here, in one place.
    # pylint: disable-next=too-many-statements
    def __init__(self, drawing: Drawing) -> None:
        """Make the view of a drawing, fitted to it.

        Arguments:
        * `drawing` (`Drawing`): The outline being drawn.
        """
        # The drawing first: the base's view turns by its `turns`.
        self.drawing: Drawing = drawing
        super().__init__(read_only_message=READ_ONLY_MESSAGE)
        self.names_shown: bool = False
        # The corner being dragged, whose own marks are left out until
        # it is dropped (#451), or -1.
        self.history: History[Drawing] = History()
        self.monochrome: bool = True
        self.wanted: bool = False
        self.letters_changed: Callable[[], None] = self.update
        self.released: Callable[[], None] = self.update
        self.overview: bool = False
        self.hiding: bool = False
        self.hide_from: QPointF | None = None
        self.band: QGraphicsRectItem = QGraphicsRectItem()
        self.band.setVisible(False)
        self.band.setZValue(3.0)
        self.cleared: Callable[[], None] = self.update
        self.restyled: Callable[[], None] = self.update
        self.armed: str | None = None
        self.lighted: Callable[[int], None] = self.lit_nothing
        scene: QGraphicsScene = self.scene()

        # The origin's square does not move: dragging it pans (#6).
        half: float = SQUARE_PIXELS / 2.0
        self.origin: QGraphicsRectItem = QGraphicsRectItem(
            -half, -half, SQUARE_PIXELS, SQUARE_PIXELS
        )
        self.origin.setFlag(
            QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations
        )
        scene.addItem(self.origin)

        # The outline, then a square on each corner.
        self.outline: OutlineItem = OutlineItem(drawing)
        scene.addItem(self.outline)
        scene.addItem(self.band)
        self.squares: list[CornerCircle] = []
        self.handles: list[EdgeHandle] = []
        self.mirror_squares: list[CornerCircle] = []
        self.mirror_handles: list[EdgeHandle] = []
        self.grips: list[StripHandle] = []
        self.solution: Solution = solve(
            drawing.points, drawing.dimensions, drawing.loops()
        )
        self.make_squares()
        self.resize(800, 600)
        self.fit()
        self.bind_holes()

    # Method `OutlineView.bind_holes()`:
    def bind_holes(self) -> None:
        """Bind each hole bound to nothing to where it is (`T.ge~4`
        #s04): files written before holes said what they ride with."""
        hole: Hole
        for hole in self.drawing.holes:
            if not hole.on:
                hole.on = locate(
                    self.shape_layout(), hole.at, self.bind_reach()
                ).text()

    # Method `OutlineView.circle_radius()`:
    @override
    def circle_radius(self, circle: Circle) -> float:
        """Return a circle's radius as drawn: its diameter's formula
        at the drawing's scale (`T.ge~4` #S15).

        Arguments:
        * `circle` (`Circle`): The circle.

        Returns:
        * (`float`): Its radius, in drawing steps.
        """
        return circle_radius(self.drawing, circle, self.drawing.scale)

    # Method `OutlineView.choose()`:
    @override
    def choose(
        self, thing: tuple[str, int] | None, *, add: bool = False
    ) -> None:
        """Choose a shape as every view does, then draw the circles
        anew (`restyle()` fills the chosen ones' ⊕).

        Arguments:
        * `thing` (`tuple[str, int] | None`): Its kind and index.
        * `add` (`bool`): Whether to keep what was chosen.
        """
        super().choose(thing, add=add)
        self.restyle()

    # Method `OutlineView.move_chosen()`:
    @override
    def move_chosen(self, by: Point) -> None:
        """Move all that is chosen as every view does; then the outline
        and its dimensions follow (#q93 A: a shape sharing a corner
        stretches).

        Arguments:
        * `by` (`Point`): How far.
        """
        super().move_chosen(by)
        self.outline.refresh()
        self.follow()

    # Method `OutlineView.move_riders()`:
    @override
    def move_riders(self, moved: Moves, by: Point) -> None:
        """Move the labels and arrows, then each hole with what it is
        bound to (`T.ge~4` #s04).

        Arguments:
        * `moved` (`Moves`): What moves.
        * `by` (`Point`): How far the moving corners move.
        """
        super().move_riders(moved, by)
        hole: Hole
        for hole in self.drawing.holes:
            shift: Point = rider_shift(Anchor.parse(hole.on), moved, by)
            hole.at = (hole.at[0] + shift[0], hole.at[1] + shift[1])

    # Method `OutlineView.rider_paths()`:
    @override
    def rider_paths(self, moved: Moves) -> list[QPainterPath]:
        """Return the outlines of the labels and arrows, then of the
        holes, that ride with what moves (`T.ge~4` #q91, #s04): each
        hole its widest circle.

        Arguments:
        * `moved` (`Moves`): What moves with what is chosen.

        Returns:
        * (`list[QPainterPath]`): Their outlines.
        """
        found: list[QPainterPath] = super().rider_paths(moved)
        hole: Hole
        for hole in self.drawing.holes:
            if rides(hole.on, moved):
                radius: float = (
                    max(
                        (
                            size.mm() * self.drawing.scale / 2.0
                            for size in hole_sizes(self.drawing, hole)
                        ),
                        default=0.0,
                    )
                    or self.bind_reach()
                )
                path: QPainterPath = QPainterPath()
                path.addEllipse(QPointF(*hole.at), radius, radius)
                found.append(path)
        return found

    # Method `OutlineView.shown_drawing()`:
    @override
    def shown_drawing(self) -> Geometry:
        """Return the outline drawn.

        Returns:
        * (`Geometry`): It.
        """
        return self.drawing

    # Method `OutlineView.remember_before()`:
    @override
    def remember_before(self, before: Geometry) -> None:
        """Keep the outline as it was before a change, for undo.

        Arguments:
        * `before` (`Geometry`): Its snapshot.
        """
        assert isinstance(before, Drawing)
        self.history.remember(before)

    # Method `OutlineView.corner_moved()`:
    @override
    def corner_moved(self, corner: int, moved: QPointF) -> None:
        """Move a dragged corner: it snaps level, upright or onto an
        axis (#451), nothing pins it (#457), and the dimensions
        follow.

        A chosen corner takes all that is chosen with it, as in every
        view (`T.ge~4` #s01): it snaps first, the rest by as much.

        Arguments:
        * `corner` (`int`): The corner.
        * `moved` (`QPointF`): Where the drag puts it; changed to where
          it goes.
        """
        if corner not in self.chosen_points:
            self.drag_corner(corner, moved)
            self.outline.refresh()
            self.follow()
            return
        x: float
        y: float
        x, y = self.drawing.points[corner]
        here: Point = self.snapped_corner(corner, moved)
        moved.setX(here[0])
        moved.setY(here[1])
        self.move_chosen((here[0] - x, here[1] - y))

    # Method `OutlineView.corner_dropped()`:
    @override
    def corner_dropped(self, circle: BaseCorner) -> None:
        """Remake a dropped corner's marks, after the release, as that
        remakes the circles.

        Arguments:
        * `circle` (`BaseCorner`): The circle dropped.
        """
        if isinstance(circle, CornerCircle):
            QTimer.singleShot(0, circle.remark)

    # Method `OutlineView.corner_clicked()`:
    @override
    def corner_clicked(self, circle: BaseCorner) -> None:
        """A click while a letter is armed fillets the corner by it
        (#214, #227), after the click, as that remakes the circles.

        Arguments:
        * `circle` (`BaseCorner`): The circle clicked.
        """
        if self.armed is not None and isinstance(circle, CornerCircle):
            QTimer.singleShot(0, circle.paint_fillet)

    # Method `OutlineView.pull_corner()`:
    @override
    def pull_corner(self, corner: int, moved: QPointF) -> None:
        """Move a corner pulled out of an edge: it snaps as a dragged
        corner does (#451).

        Arguments:
        * `corner` (`int`): The new corner.
        * `moved` (`QPointF`): Where the pull puts it; changed to
          where it goes.
        """
        self.drag_corner(corner, moved)
        self.outline.refresh()
        measure: DimensionItem
        for measure in self.measures:
            measure.prepareGeometryChange()
            measure.update()

    # Method `OutlineView.corner_added()`:
    @override
    def corner_added(self, corner: int) -> None:
        """Give a corner pulled out of an edge its marks and circle.

        Arguments:
        * `corner` (`int`): The new corner.
        """
        self.remark(corner)

    # Method `OutlineView.make_squares()`:
    def make_squares(self) -> None:
        """Put a square on each corner, in place of any there were.

        The selection is cleared, as the indices may have changed.
        """
        self.chosen_points = []
        self.chosen_dimensions = []
        self.chosen_edges = []
        square: CornerCircle
        for square in self.squares + self.mirror_squares:
            self.scene().removeItem(square)
        corners: range = range(len(self.drawing.points))
        self.squares = [CornerCircle(self, index) for index in corners]
        self.mirror_squares = [
            CornerCircle(self, index, mirrored=True) for index in corners
        ]
        for square in self.squares + self.mirror_squares:
            self.scene().addItem(square)
            square.place()
        handle: EdgeHandle
        for handle in self.handles + self.mirror_handles:
            self.scene().removeItem(handle)
        edges: list[Edge] = self.drawing.edges()
        self.handles = [EdgeHandle(self, edge) for edge in edges]
        self.mirror_handles = [
            EdgeHandle(self, edge, mirrored=True) for edge in edges
        ]
        for handle in self.handles + self.mirror_handles:
            self.scene().addItem(handle)
        self.make_middles()
        make_dimensions(self)
        grip: StripHandle
        for grip in self.grips:
            self.scene().removeItem(grip)
        self.grips = [
            StripHandle(self, index, part)
            for index in range(len(self.drawing.hides))
            for part in ("low", "high", "under", "over", "whole")
        ]
        for grip in self.grips:
            self.scene().addItem(grip)
        self.outline.refresh()
        self.follow()

    # Method `OutlineView.make_middles()`:
    def make_middles(self) -> None:
        """Put a ⊕ in each polygon, which drags it whole (`T.ge~4`
        #s08), in place of any there were; a chosen shape gone is let
        go."""
        middle: MiddleCircle
        for middle in self.middle_circles:
            self.scene().removeItem(middle)
        self.middle_circles = [
            MiddleCircle(self, index)
            for index in range(len(self.drawing.polygons))
        ]
        for middle in self.middle_circles:
            self.scene().addItem(middle)
        counts: dict[str, int] = {
            POLYGON: len(self.drawing.polygons),
            CIRCLE: len(self.drawing.circles),
        }
        kept: list[tuple[str, int]] = [
            (kind, index)
            for kind, index in self.everything_chosen()
            if index < counts.get(kind, 0)
        ]
        self.chosen = kept[-1] if kept else None
        self.also = kept[:-1]
        self.place_middles()

    # Method `OutlineView.select_point()`:
    @override
    def select_point(self, which: int) -> None:
        """Add a point to the selection (as the latest, if it was in).

        When [Dimension] is waiting for points and two are now
        selected, the dimension is made.

        Arguments:
        * `which` (`int`): `ORIGIN` or a corner's index.
        """
        if which in self.chosen_points:
            self.chosen_points.remove(which)
        self.chosen_points.append(which)
        self.message = ""
        if self.wanted:
            self.dimension_points()
        self.restyle()

    # Method `OutlineView.selection_changed()`:
    @override
    def selection_changed(self) -> None:
        """Show the selection anew."""
        self.restyle()

    # Method `OutlineView.dimension_reattached()`:
    @override
    def dimension_reattached(self, index: int) -> None:
        """Draw everything again after a dimension's end moved to
        another corner (#470).

        Arguments:
        * `index` (`int`): The dimension, selected again.
        """
        self.make_squares()
        self.select_dimension(index)
        self.letters_changed()
        self.follow()

    # Method `OutlineView.fillet_scale()`:
    @override
    def fillet_scale(self) -> float | None:
        """Return the scale fillets are drawn at: the drawing's.

        Returns:
        * (`float | None`): `Drawing.scale`.
        """
        return self.drawing.scale

    # Method `OutlineView.select_edge()`:
    @override
    def select_edge(self, edge: Edge) -> None:
        """Add an edge to the selection (as the latest, if it was in).

        Arguments:
        * `edge` (`Edge`): The corners it leaves and reaches, or an
          axis and -1.
        """
        if edge in self.chosen_edges:
            self.chosen_edges.remove(edge)
        self.chosen_edges.append(edge)
        self.message = ""
        self.restyle()

    # Method `OutlineView.clear_selection()`:
    @override
    def clear_selection(self) -> None:
        """Select nothing, and stop waiting for points to dimension."""
        self.chosen_points = []
        self.chosen_dimensions = []
        self.chosen_edges = []
        self.chosen = None
        self.also = []
        self.wanted = False
        self.cleared()
        self.restyle()

    # Method `OutlineView.dimension_between()`:
    def dimension_between(
        self, first: int, second: int, kind: str = ""
    ) -> None:
        """Add a dimension with a new letter between two points.

        Unless given, it is horizontal when the points are further
        apart in X than in Y, else vertical; its line sits two grid
        steps past them.

        Arguments:
        * `first` (`int`): `ORIGIN` or a corner's index.
        * `second` (`int`): The other point.
        * `kind` (`str`): `HORIZONTAL` or `VERTICAL`; empty to choose.
        """
        start: QPointF = self.point(first)
        end: QPointF = self.point(second)
        wide: float = abs(end.x() - start.x())
        up: float = abs(end.y() - start.y())
        if not kind:
            kind = HORIZONTAL if wide >= up else VERTICAL
        letter: Letter = next_letter(self.drawing.letters, FIRST_UNIT)
        self.history.remember(self.drawing.snapshot())
        self.drawing.letters.append(letter)
        self.drawing.dimensions.append(
            Dimension(
                letter.letter,
                kind,
                first,
                second,
                self.offset_for(kind, first, second),
            )
        )
        self.message = ""
        self.make_squares()
        # Selected, so [Dim. Kind] acts on it straight away.
        self.chosen_dimensions = [len(self.drawing.dimensions) - 1]
        self.restyle()
        self.letters_changed()

    # Method `OutlineView.offset_for()`:
    def offset_for(self, kind: str, first: int, second: int) -> float:
        """Return where a new dimension's line goes: two grid steps
        below its points (horizontal), right of them (vertical), or
        aside from them, away from the outline (length).

        Arguments:
        * `kind` (`str`): `HORIZONTAL`, `VERTICAL` or `LENGTH`.
        * `first` (`int`): `ORIGIN` or a corner's index.
        * `second` (`int`): The other point.

        Returns:
        * (`float`): The line's Y (horizontal) or X (vertical).
        """
        start: QPointF = self.point(first)
        end: QPointF = self.point(second)
        gap: float = 2.0 * self.step()
        if kind in (HORIZONTAL, DIAMETER):
            return min(start.y(), end.y()) - gap
        if kind == LENGTH:
            # On the side away from the outline's middle.
            xs: list[float] = [x for x, _ in self.drawing.points]
            ys: list[float] = [y for _, y in self.drawing.points]
            middle: QPointF = QPointF(
                (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0
            )
            away: QPointF = (start + end) / 2.0 - middle
            left: float = QPointF.dotProduct(away, left_of(end - start))
            return gap if left >= 0.0 else -gap
        return max(start.x(), end.x()) + gap

    # Method `OutlineView.cycle_kind()`:
    def cycle_kind(self) -> None:
        """[Dim. Kind]: turn each selected dimension to its next kind
        (horizontal, length, vertical, then horizontal again; on a
        revolved outline, from the origin, a diameter after horizontal,
        #437), as one change.  Each kind keeps its own place: the line
        and letter go back to where they were last time it was that
        kind, or the first time to where a new one would go (#29)."""
        if not self.chosen_dimensions:
            self.message = "Select dimensions to change their kind."
            self.scene().update()
            return
        self.history.remember(self.drawing.snapshot())
        index: int
        for index in self.chosen_dimensions:
            dimension: Dimension = self.drawing.dimensions[index]
            if dimension.kind in (ANGLE, RADIUS) or is_mark(dimension):
                continue  # Not cycled.
            self.measures[index].prepareGeometryChange()
            kind: str = next_kind(dimension, self.drawing.revolve)
            dimension.become(
                kind, self.offset_for(kind, dimension.start, dimension.end)
            )
        self.message = ""
        chosen: list[int] = list(self.chosen_dimensions)
        self.make_squares()
        self.chosen_dimensions = chosen
        self.restyle()

    # Method `OutlineView.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        """After [Hide], start the rectangle; else as every view does
        (`GeometryView.mousePressEvent()`)."""
        if self.hiding and event.button() == Qt.MouseButton.LeftButton:
            self.hide_from = self.mapToScene(event.position().toPoint())
            self.band.setRect(QRectF(self.hide_from, self.hide_from))
            self.band.setVisible(True)
            return
        GeometryView.mousePressEvent(self, event)

    # Method `OutlineView.press_empty()`:
    @override
    def press_empty(self, where: QPoint) -> None:
        """A press no circle took: select the origin or an axis, and
        pan; else as every view does (`T.ge~4` #S15): a shape there is
        added to what is chosen, to drag, and empty space lets all go
        and pans.  The working view with cuts only pans: its shapes are
        not where they are drawn (#171).

        Arguments:
        * `where` (`QPoint`): The press, in the view.
        """
        axis: int = self.axis_at(where)
        if self.origin in self.items(where):
            self.select_point(ORIGIN)
        elif axis in AXES:
            self.select_edge((axis, -1))
        elif self.isInteractive():
            GeometryView.press_empty(self, where)
            return
        else:
            self.clear_selection()
        self.start_pan(where)

    # Method `OutlineView.axis_at()`:
    def axis_at(self, where: QPoint) -> int:
        """Return the axis a click is on, within half a square.

        Arguments:
        * `where` (`QPoint`): The click, in the view.

        Returns:
        * (`int`): `X_AXIS`, `Y_AXIS`, or `ORIGIN` for neither.
        """
        point: QPointF = self.mapToScene(where)
        near: float = SQUARE_PIXELS / 2.0 / max(self.zoom(), 1e-12)
        if abs(point.y()) <= near:
            return X_AXIS
        if abs(point.x()) <= near:
            return Y_AXIS
        return ORIGIN

    # Method `OutlineView.mouseMoveEvent()`:
    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """While hiding, stretch the rectangle; else as every view
        does."""
        if self.hide_from is not None:
            self.band.setRect(
                QRectF(
                    self.hide_from,
                    self.mapToScene(event.position().toPoint()),
                ).normalized()
            )
            return
        GeometryView.mouseMoveEvent(self, event)

    # Method `OutlineView.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """End the [Hide] rectangle; else as every view does."""
        if self.hide_from is not None:
            self.lay_hide(self.band.rect())
            self.hide_from = None
            self.hiding = False
            self.band.setVisible(False)
            self.released()
            return
        GeometryView.mouseReleaseEvent(self, event)

    # Method `OutlineView.after_release()`:
    @override
    def after_release(self) -> None:
        """End a drag of what is chosen as every view does, then tell
        the window (`T.ge~4` #S15)."""
        GeometryView.after_release(self)
        self.released()

    # Method `OutlineView.add_dimension()`:
    def add_dimension(self, dimension: Dimension) -> None:
        """Add a dimension (undone as one change).

        Arguments:
        * `dimension` (`Dimension`): The new dimension.
        """
        self.history.remember(self.drawing.snapshot())
        self.drawing.dimensions.append(dimension)
        self.make_squares()

    # Method `OutlineView.follow()`:
    def follow(self) -> None:
        """Take the scale from the values, solve again, then draw the
        dimensions and squares to match.  The corners stay as drawn:
        an outline file is a template (#457)."""
        self.apply_values()
        self.outline.refresh()
        self.solution = solve(
            self.drawing.points, self.working(), self.drawing.loops()
        )
        measure: DimensionItem
        for measure in self.measures:
            measure.prepareGeometryChange()
        self.drawing.follow_angles()
        for measure in self.measures:
            measure.update()
        self.place_handles()
        self.restyle()

    # Method `OutlineView.working()`:
    def working(self) -> list[Dimension]:
        """Return the dimensions to place corners by: all of them, but
        a dragged corner's own marks, which it may be dragged off
        (#451).

        Returns:
        * (`list[Dimension]`): The dimensions.
        """
        if self.dragged < 0:
            return self.drawing.dimensions
        return without_marks(
            self.drawing.dimensions,
            self.dragged,
            len(self.drawing.points),
            self.drawing.loops(),
        )

    # Method `OutlineView.apply_values()`:
    def apply_values(self) -> None:
        """Take the drawing's scale (drawing steps per mm) from the
        letters' values (`values.placed_corners()`, #148), leaving the
        corners where they are drawn (#457)."""
        self.drawing.scale = placed_corners(
            self.drawing.points,
            self.drawing.letters,
            self.working(),
            self.drawing.scale,
            self.drawing.loops(),
        )[1]

    # Method `OutlineView.place_handles()`:
    @override
    def place_handles(self) -> None:
        """Put each edge's handle in its middle (shown if long enough),
        and each corner's circles on it and its mirror image (#474)."""
        handle: EdgeHandle
        for handle in self.handles + self.mirror_handles:
            handle.place()
        square: CornerCircle
        for square in self.squares + self.mirror_squares:
            square.place()
        circle: DimensionHandle
        for circle in self.circles + self.tips:
            circle.place()
        grip: StripHandle
        for grip in self.grips:
            grip.place()
        self.place_middles()
        self.spread_circles()

    # Method `OutlineView.fixed_circles()`:
    @override
    def fixed_circles(self) -> list[QGraphicsEllipseItem]:
        """Return the circles never nudged: the corners' (on both
        halves), the dimensions' and the hide strips'.

        Returns:
        * (`list[QGraphicsEllipseItem]`): Them.
        """
        return [
            *self.squares,
            *self.mirror_squares,
            *self.circles,
            *self.tips,
            *self.grips,
        ]

    # Method `OutlineView.nudged_circles()`:
    @override
    def nudged_circles(self) -> list[QGraphicsEllipseItem]:
        """Return the circles that may be nudged off others: the edges'
        middles, then the ⊕ (`T.ge~4` #q89).

        Returns:
        * (`list[QGraphicsEllipseItem]`): Them.
        """
        return [*self.handles, *self.mirror_handles, *self.middle_circles]

    # Method `OutlineView.add_after()`:
    def add_after(self, index: int) -> None:
        """Add a corner in the middle of the edge leaving a corner.

        Arguments:
        * `index` (`int`): The corner the edge leaves.
        """
        points: list[tuple[float, float]] = self.drawing.points
        x0: float
        y0: float
        x1: float
        y1: float
        end: int = self.drawing.neighbours(index)[1]
        x0, y0 = points[index]
        x1, y1 = points[end]
        self.history.remember(self.drawing.snapshot())
        self.drawing.insert(((x0 + x1) / 2.0, (y0 + y1) / 2.0), (index, end))
        self.message = ""
        self.make_squares()

    # Method `OutlineView.delete()`:
    def delete(self, index: int) -> None:
        """Delete a corner, unless only `LEAST_CORNERS` are left.

        Arguments:
        * `index` (`int`): The corner.
        """
        if len(self.drawing.points) <= LEAST_CORNERS:
            self.message = (
                f"An outline needs at least {LEAST_CORNERS} corners."
            )
            return
        problem: str = self.removal_problem([index])
        if problem:
            self.message = problem
            return
        self.history.remember(self.drawing.snapshot())
        self.drawing.remove(index)
        self.message = ""
        self.make_squares()

    # Method `OutlineView.delete_selected()`:
    def delete_selected(self) -> None:
        """Delete the selected corners and dimensions, as one change.

        A letter goes with its dimension, unless another one still
        uses it.  An outline keeps at least `LEAST_CORNERS` corners.
        """
        corners: list[int] = sorted(
            {
                real_point(point)
                for point in self.chosen_points
                if point != ORIGIN
            },
            reverse=True,
        )
        if not corners and not self.chosen_dimensions:
            self.message = "Select corners or dimensions to delete."
            self.scene().update()
            return
        if len(self.drawing.points) - len(corners) < LEAST_CORNERS:
            self.message = (
                f"An outline needs at least {LEAST_CORNERS} corners."
            )
            self.scene().update()
            return
        problem: str = self.removal_problem(corners)
        if problem:
            self.message = problem
            self.scene().update()
            return
        self.history.remember(self.drawing.snapshot())
        gone: set[str] = {
            self.drawing.dimensions[index].letter
            for index in self.chosen_dimensions
        }
        index: int
        for index in sorted(self.chosen_dimensions, reverse=True):
            del self.drawing.dimensions[index]
        for index in corners:
            gone |= {
                dimension.letter
                for dimension in self.drawing.dimensions
                if index in (dimension.start, dimension.end)
            }
            self.drawing.remove(index)
        used: set[str] = {
            dimension.letter for dimension in self.drawing.dimensions
        }
        self.drawing.letters[:] = [
            letter
            for letter in self.drawing.letters
            if letter.letter not in gone or letter.letter in used
        ]
        self.message = ""
        self.make_squares()
        self.letters_changed()

    # Method `OutlineView.dimension_selected()`:
    def dimension_selected(self) -> None:
        """[Dimension]: dimension what is selected (#234): two edges
        (or an axis and an edge) give the angle between them; one edge
        alone its length (#231); one corner alone the angle there,
        between its two edges (#232); else points (`dimension_points()`).
        """
        edges: list[Edge] = self.chosen_edges
        points: list[int] = self.chosen_points
        if len(edges) >= 2:
            self.angle_selected()
            return
        if len(edges) == 1 and edges[0][0] not in AXES and not points:
            self.dimension_between(edges[0][0], edges[0][1], LENGTH)
            return
        if not edges and len(points) == 1 and points[0] != ORIGIN:
            # The corner's two edges in its polygon (#797).
            corner: int = real_point(points[0])
            back: int
            ahead: int
            back, ahead = self.drawing.neighbours(corner)
            self.chosen_edges = [(back, corner), (corner, ahead)]
            self.angle_selected()
            return
        self.dimension_points()

    # Method `OutlineView.dimension_points()`:
    def dimension_points(self) -> None:
        """Dimension the last two points clicked, in that order.

        With fewer, wait for the rest: the next clicks make it.  An
        axis and a corner (#80): a dimension from the axis, that is,
        from the origin across it (vertical from the X axis).
        """
        axes: list[int] = [
            edge[0] for edge in self.chosen_edges if edge[0] in AXES
        ]
        corners: list[int] = [
            real_point(point)
            for point in self.chosen_points
            if point != ORIGIN
        ]
        if axes and corners and len(self.chosen_points) < 2:
            self.wanted = False
            self.dimension_between(
                ORIGIN,
                corners[-1],
                VERTICAL if axes[-1] == X_AXIS else HORIZONTAL,
            )
            return
        if len(self.chosen_points) < 2:
            self.wanted = True
            self.message = (
                "Click a second point."
                if self.chosen_points
                else "Select an edge, a corner, two edges or two points."
            )
            self.scene().update()
            return
        self.wanted = False
        first: int
        second: int
        first, second = self.chosen_points[-2:]
        self.dimension_codes(first, second)

    # Method `OutlineView.dimension_codes()`:
    def dimension_codes(self, first: int, second: int) -> None:
        """Dimension two selected points, either of which may be a
        mirrored corner (#478), as the kinds the solver knows: a
        corner and its own mirror image give its diameter; two mirror
        images, or one and the origin, what their corners give; one
        and another corner a vertical, or a horizontal across the axis
        when wider than tall (#479).

        Arguments:
        * `first` (`int`): The first point's code.
        * `second` (`int`): The second point's code.
        """
        mirrored: tuple[bool, bool] = (first <= MIRRORED, second <= MIRRORED)
        start: int = real_point(first)
        end: int = real_point(second)
        kind: str = ""
        if mirrored[0] != mirrored[1] and ORIGIN not in (start, end):
            if start == end:
                self.dimension_between(ORIGIN, start, DIAMETER)
                return

            # Across the axis (#479): horizontal from the mirrored
            # one's image (stored as `start`) when wider than tall.
            if mirrored[1]:
                start, end = end, start
            wide: float = abs(self.point(start).x() + self.point(end).x())
            up: float = abs(self.point(start).y() - self.point(end).y())
            if wide >= up:
                self.dimension_between(start, end, DIAMETER)
                return
            kind = VERTICAL
        if self.point(start) == self.point(end):
            self.message = "Those two points are in the same place."
            self.scene().update()
            return
        self.dimension_between(start, end, kind)

    # Method `OutlineView.angle_selected()`:
    def angle_selected(self) -> None:
        """[Angle]: an angle between the last two edges clicked, its
        letter's default the angle as drawn, to a whole degree."""
        if len(self.chosen_edges) < 2:
            self.message = "Select two edges' circles for an angle."
            self.scene().update()
            return
        first: Edge
        second: Edge
        first, second = self.chosen_edges[-2:]
        if first[0] in AXES and second[0] in AXES:
            self.message = "The axes are 90 deg apart: pick an edge."
            self.scene().update()
            return
        points: list[tuple[float, float]] = self.drawing.points
        rays: tuple[int, int] | None = middle_rays(
            points, first[0], second[0], (first[1], second[1])
        )
        if rays is None:
            self.message = "Those edges are parallel: no angle."
            self.scene().update()
            return

        # The rays toward the edges' middles fix the sector (#53);
        # measured counterclockwise from the edge that makes it under
        # 180 degrees, so the value is positive (#57).
        arc: tuple[QPointF, float, float] | None = edge_arc(
            points, first[0], second[0], rays, (first[1], second[1])
        )
        assert arc is not None  # Not parallel: `rays` were found.
        turn: float = arc[2]
        if turn > 180.0:
            first, second = second, first
            rays = (rays[1], rays[0])
            turn = 360.0 - turn
        # The arc halfway to the nearer edge's middle.
        reach: float = min(
            math.hypot(middle.x(), middle.y())
            for middle in (
                edge_start(points, edge[0])
                + edge_way(points, edge[0], edge[1]) / 2.0
                - arc[0]
                for edge in (first, second)
                if edge[0] not in AXES
            )
        )
        letter: Letter = replace(
            next_letter(self.drawing.letters, FIRST_UNIT),
            default=f"{round(turn)} deg",
        )
        self.history.remember(self.drawing.snapshot())
        self.drawing.letters.append(letter)
        self.drawing.dimensions.append(
            Dimension(
                letter.letter,
                ANGLE,
                first[0],
                second[0],
                max(reach / 2.0, 2.0 * self.step()),
                rays=rays,
                start_to=_reached(first, len(points)),
                end_to=_reached(second, len(points)),
            )
        )
        self.message = ""
        self.make_squares()
        self.chosen_dimensions = [len(self.drawing.dimensions) - 1]
        self.restyle()
        self.letters_changed()

    # Method `OutlineView.light()`:
    @override
    def light(self, corner: int) -> None:
        """Light a corner (none for -1), here and in [Fillets] (#199).

        Arguments:
        * `corner` (`int`): The corner, or -1.
        """
        if corner == self.lit:
            return
        self.lit = corner
        self.restyle()
        self.lighted(corner)

    # Method `OutlineView.corner_lit()`:
    def corner_lit(self, corner: int) -> bool:
        """Return whether a corner is lit: pointed at (#199), or
        rounded by the lit letter (#224).

        Arguments:
        * `corner` (`int`): The corner.

        Returns:
        * (`bool`): Whether it is lit.
        """
        return corner == self.lit or bool(
            self.lit_letter and self.fillets().get(corner) == self.lit_letter
        )

    # Method `OutlineView.light_letter()`:
    def light_letter(self, letter: str) -> None:
        """Light a letter's uses: its dimensions and the corners it
        rounds (#224, #245); "" for none.

        Arguments:
        * `letter` (`str`): The letter.
        """
        if letter == self.lit_letter:
            return
        self.lit_letter = letter
        self.restyle()
        measure: DimensionItem
        for measure in self.measures:
            measure.update()

    # Method `OutlineView.lit_nothing()`:
    def lit_nothing(self, _corner: int) -> None:
        """Do nothing: `lighted` until the window sets it."""

    # Method `OutlineView.fillets()`:
    def fillets(self) -> dict[int, str]:
        """Return each rounded corner's letter.

        Returns:
        * (`dict[int, str]`): Letter by corner.
        """
        return {
            dimension.start: dimension.letter
            for dimension in self.drawing.dimensions
            if dimension.kind == RADIUS
        }

    # Method `OutlineView.fillet_letters()`:
    def fillet_letters(self) -> list[str]:
        """Return the letters fillets use, in table order.

        Returns:
        * (`list[str]`): The letters.
        """
        used: set[str] = set(self.fillets().values())
        return [
            letter.letter
            for letter in self.drawing.letters
            if letter.letter in used
        ]

    # Method `OutlineView.set_fillets()`:
    def set_fillets(self, corners: list[int], choice: str) -> None:
        """Give corners a fillet by a letter, or make them sharp; one
        change (none if nothing would change).

        Arguments:
        * `corners` (`list[int]`): The corners.
        * `choice` (`str`): The letter; `NOTE_CHOICE` for the note
          letter (made the first time: "All undimensioned fillets are
          radius UDF", #116, #120); "" for sharp.  Refused, saying why,
          for a corner of more than one polygon (#798).
        """
        # A shared corner stays sharp, or its polygons would part
        # (`T.sa~6.11` #798).
        shared: list[str] = [
            self.drawing.names[corner]
            for corner in corners
            if choice and len(self.drawing.sharing(corner)) > 1
        ]
        if shared:
            self.message = (
                f"{', '.join(shared)}: a corner of more than one polygon"
                " can not be filleted."
            )
            self.scene().update()
            return
        now: dict[int, str] = self.fillets()
        target: str = (
            self.drawing.note_radius or NOTE_CHOICE
            if choice == NOTE_CHOICE
            else choice
        )
        if all(now.get(corner, "") == target for corner in corners):
            return
        self.history.remember(self.drawing.snapshot())
        if choice == NOTE_CHOICE:
            target = self.note_letter()
        self.drawing.dimensions[:] = [
            dimension
            for dimension in self.drawing.dimensions
            if not (dimension.kind == RADIUS and dimension.start in corners)
        ]
        if target:
            corner: int
            for corner in corners:
                self.drawing.dimensions.append(
                    Dimension(target, RADIUS, corner, corner)
                )
        chosen: list[int] = list(self.chosen_points)
        self.message = ""
        self.make_squares()
        self.chosen_points = chosen
        self.letters_changed()
        self.restyle()

    # Method `OutlineView.drag_corner()`:
    def drag_corner(self, corner: int, moved: QPointF) -> None:
        """Move a dragged corner (#451): it snaps to its neighbors'
        X or Y, or onto an axis, within `SNAP_PIXELS`.  Nothing holds
        it (#457): the values never place a template's corners.

        Arguments:
        * `corner` (`int`): The corner dragged.
        * `moved` (`QPointF`): Where the drag puts it; changed to where
          it may go.
        """
        here: Point = self.snapped_corner(corner, moved)
        moved.setX(here[0])
        moved.setY(here[1])
        self.drawing.points[corner] = here

    # Method `OutlineView.snapped_corner()`:
    def snapped_corner(self, corner: int, moved: QPointF) -> Point:
        """Return where a dragged corner goes (#451): snapped to its
        neighbors' X or Y, or onto an axis, within `SNAP_PIXELS`.

        Arguments:
        * `corner` (`int`): The corner dragged.
        * `moved` (`QPointF`): Where the drag puts it.

        Returns:
        * (`Point`): Where it goes.
        """
        trial: list[tuple[float, float]] = list(self.drawing.points)
        trial[corner] = (moved.x(), moved.y())
        here: tuple[float, float]
        here, _ = snapped(
            trial,
            self.drawing.dimensions,
            corner,
            SNAP_PIXELS / max(self.zoom(), 1e-9),
            self.drawing.loops(),
        )
        return here

    # Method `OutlineView.remark()`:
    def remark(self, corner: int) -> None:
        """Remake a dropped corner's marks from where it is drawn
        (#451): its edges level or upright, it on an axis.

        Arguments:
        * `corner` (`int`): The corner.
        """
        self.dragged = -1
        if not 0 <= corner < len(self.drawing.points):
            return
        self.drawing.dimensions[:] = snapped(
            self.drawing.points,
            self.drawing.dimensions,
            corner,
            0.0,
            self.drawing.loops(),
        )[1]
        points: list[int] = list(self.chosen_points)
        self.make_squares()
        self.chosen_points = points
        self.letters_changed()
        self.restyle()

    # Method `OutlineView.note_letter()`:
    def note_letter(self) -> str:
        """Return the note letter, making it the first time (`UDF`, or
        the next free letter if `UDF` is taken).

        Returns:
        * (`str`): The letter.
        """
        if self.drawing.note_radius:
            return self.drawing.note_radius
        letter: Letter = replace(
            next_letter(self.drawing.letters, FIRST_UNIT),
            name="Undimensioned fillet radius",
            default="1/16 in",
            help="Every fillet without a radius of its own.",
            fillet=True,
        )
        if not any(
            each.letter == NOTE_LETTER for each in self.drawing.letters
        ):
            letter = replace(letter, letter=NOTE_LETTER)
        self.drawing.letters.append(letter)
        self.drawing.note_radius = letter.letter
        return letter.letter

    # Method `OutlineView.is_angle()`:
    def is_angle(self, letter: str) -> bool:
        """Return whether a letter is an angle: used by an angle, or
        its default in degrees or radians.

        Arguments:
        * `letter` (`str`): The letter.

        Returns:
        * (`bool`): Whether it is.
        """
        if any(
            dimension.kind == ANGLE and dimension.letter == letter
            for dimension in self.drawing.dimensions
        ):
            return True
        return any(
            each.letter == letter
            and each.default.split()[-1:] in (["deg"], ["rad"])
            for each in self.drawing.letters
        )

    # Method `OutlineView.start_hide()`:
    def start_hide(self) -> None:
        """[Hide]: wait for a rectangle dragged over a boring stretch,
        in the overview (#164, #168)."""
        self.overview = True
        self.hiding = True
        self.place_handles()
        self.restyle()
        self.message = "Drag a rectangle over the stretch to hide."
        self.viewport().update()
        self.scene().update()

    # Method `OutlineView.lay_hide()`:
    def lay_hide(self, rectangle: QRectF) -> None:
        """Lay a strip from a dragged rectangle: one reaching across the
        part's width hides a stretch of height, one reaching top to
        bottom a stretch of width (else a wide one hides height); not
        over a corner or a fillet (#165).  One change.

        Arguments:
        * `rectangle` (`QRectF`): The rectangle, in the scene.
        """
        # Hiding height if it reaches across the part's width, width if
        # top to bottom; when both or neither, a wide one hides height.
        xs: list[float] = [x for x, _ in self.drawing.points]
        ys: list[float] = [y for _, y in self.drawing.points]
        wide: bool = rectangle.left() <= min(xs) and rectangle.right() >= max(
            xs
        )
        tall: bool = rectangle.top() <= min(ys) and rectangle.bottom() >= max(
            ys
        )
        axis: int = (
            (HIDE_Y if wide else HIDE_X)
            if wide != tall
            else (
                HIDE_Y if rectangle.width() >= rectangle.height() else HIDE_X
            )
        )
        low: float = rectangle.top() if axis == HIDE_Y else rectangle.left()
        high: float = (
            rectangle.bottom() if axis == HIDE_Y else rectangle.right()
        )
        laid: Hide | str = lay(
            self.drawing.points, axis, low, high, self.fillet_arcs(axis)
        )
        if isinstance(laid, str):
            self.message = laid
            self.scene().update()
            return
        # It reaches across as far as dragged, and at least a step
        # past the outline and its dimensions (#180).
        other: list[float] = [point[1 - axis] for point in self.drawing.points]
        near: float = rectangle.left() if axis == HIDE_Y else rectangle.top()
        far: float = (
            rectangle.right() if axis == HIDE_Y else rectangle.bottom()
        )
        least: tuple[float, float] = self.reach(axis)
        laid.under = min(other) - min(near, least[0] - self.step())
        laid.over = max(far, least[1] + self.step()) - max(other)
        self.history.remember(self.drawing.snapshot())
        self.drawing.hides.append(laid)
        self.message = ""
        self.make_squares()
        self.viewport().update()
        self.scene().update()

    # Method `OutlineView.reach()`:
    def reach(self, axis: int) -> tuple[float, float]:
        """Return how far the outline and its dimensions reach across a
        strip's axis: a strip must reach past both (#180).

        Arguments:
        * `axis` (`int`): The strip's axis, `HIDE_X` or `HIDE_Y`.

        Returns:
        * (`tuple[float, float]`): The low and high ends, across.
        """
        box: QRectF = self.outline.boundingRect()
        measure: DimensionItem
        for measure in self.measures:
            if self.drawing.dimensions[
                measure.index
            ].kind == RADIUS or is_mark(
                self.drawing.dimensions[measure.index]
            ):
                continue
            if self.drawing.dimensions[measure.index].kind == ANGLE:
                box = box.united(measure.arc_path().boundingRect())
            else:
                corner: QPointF
                for corner in measure.ends():
                    box = box.united(QRectF(corner, corner))
        return (
            (box.left(), box.right())
            if axis == HIDE_Y
            else (box.top(), box.bottom())
        )

    # Method `OutlineView.fillet_arcs()`:
    def fillet_arcs(self, axis: int) -> list[tuple[float, float]]:
        """Return where along an axis each fillet's arc runs, as drawn.

        Arguments:
        * `axis` (`int`): `HIDE_X` or `HIDE_Y`.

        Returns:
        * (`list[tuple[float, float]]`): Each arc's two ends.
        """
        return [
            (
                (fillet.arc.start[1], fillet.arc.end[1])
                if axis == HIDE_Y
                else (fillet.arc.start[0], fillet.arc.end[0])
            )
            for fillet in fillet_arcs(
                self.drawing, self.drawing.scale
            ).values()
        ]

    # Method `OutlineView.toggle_overview()`:
    def toggle_overview(self) -> None:
        """[Overview]: the whole drawing, strips shaded, or the working
        view, strips cut out (#168)."""
        self.overview = not self.overview
        self.hiding = False
        self.place_handles()
        self.restyle()
        self.viewport().update()
        self.scene().update()

    # Method `OutlineView.toggle_revolve()`:
    def toggle_revolve(self) -> None:
        """[Revolve]: turn revolving about the Y axis on or off, as one
        change; refused while a corner is left of the axis.  Turned on,
        a corner drawn on the origin is marked onto both axes: the
        tool's tip (`T.tfo~6.5` #448)."""
        if not self.drawing.revolve and any(
            x < 0.0 for x, _ in self.drawing.points
        ):
            self.message = (
                "A revolved outline is drawn at X >= 0: move the "
                "corners left of the Y axis first."
            )
            self.scene().update()
            return
        self.history.remember(self.drawing.snapshot())
        self.drawing.revolve = not self.drawing.revolve
        tip: int = next(
            (
                corner
                for corner, (x, y) in enumerate(self.drawing.points)
                if abs(x) <= ON_AXIS and abs(y) <= ON_AXIS
            ),
            -1,
        )
        if (
            self.drawing.revolve
            and tip >= 0
            and not tip_on_origin(self.drawing.dimensions)
        ):
            kind: str
            for kind in (HORIZONTAL, VERTICAL):
                self.drawing.dimensions.append(
                    Dimension("", kind, ORIGIN, tip)
                )
            self.make_squares()
        self.message = ""
        self.outline.refresh()
        self.resetCachedContent()
        self.follow()

    # Method `OutlineView.reserved_names()`:
    @override
    def reserved_names(self) -> tuple[str, ...]:
        """Return the words a corner may not be named: the dimensions'
        ends (`origin`, the axes).

        Returns:
        * (`tuple[str, ...]`): The words.
        """
        return tuple(ENDS.values())

    # Method `OutlineView.look_marks()`:
    @override
    def look_marks(self) -> list[Mark]:
        """Return the labels' and arrows' marks (`T.ge~4` #S7), in the
        ink alone while `monochrome` (#S8); the outline draws its own
        shapes (`OutlineItem`).

        Returns:
        * (`list[Mark]`): The marks.
        """
        found: list[Mark] = []
        label: Label
        for label in self.drawing.labels:
            found += label_marks(label)
        arrow: Arrow
        for arrow in self.drawing.arrows:
            found += arrow_marks(arrow)
        if not self.monochrome:
            return found

        # Monochrome (`T.ge~4` #S8): every line and fill in the ink.
        ink: str = QColor(theme.colors().ink).name()
        return [
            replace(
                mark,
                color=ink if mark.color else "",
                fill=ink if mark.fill else "",
            )
            for mark in found
        ]

    # Method `OutlineView.natural_text_height()`:
    @override
    def natural_text_height(self) -> float:
        """Return the lettering's height the diagram picks when none is
        set: the sheet's.

        Returns:
        * (`float`): Drawing steps.
        """
        return outline_sheet(self.drawing).text_height

    # Method `OutlineView.drawing_changed()`:
    @override
    def drawing_changed(self) -> None:
        """Let the dimensions follow a change made here."""
        self.follow()

    # Method `OutlineView.quarter_turns()`:
    @override
    def quarter_turns(self) -> int:
        """Return how many quarter turns clockwise the drawing is
        shown (#300).

        Returns:
        * (`int`): Its `turns`.
        """
        return self.drawing.turns

    # Method `OutlineView.undo()`:
    @override
    def undo(self) -> None:
        """Go back to the corners before the last change, if any."""
        self.show_snapshot(self.history.undo(self.drawing.snapshot()))

    # Method `OutlineView.redo()`:
    @override
    def redo(self) -> None:
        """Do the last undone change again, if any."""
        self.show_snapshot(self.history.redo(self.drawing.snapshot()))

    # Method `OutlineView.show_snapshot()`:
    def show_snapshot(self, snapshot: Drawing | None) -> None:
        """Show a snapshot (`None`: leave things as they are).

        Arguments:
        * `snapshot` (`Drawing | None`): The drawing to show.
        """
        if snapshot is not None:
            self.drawing.restore(snapshot)
            self.message = ""
            self.turn_view()
            self.make_squares()
            self.letters_changed()

    # Method `OutlineView.loose_corners()`:
    def loose_corners(self) -> set[int]:
        """Return the corners a solid needs that are not dimensioned
        yet; a cut line's need none (`T.sa~6.11` #861).

        Returns:
        * (`set[int]`): Their indices.
        """
        needed: set[int] = self.drawing.solid_corners()
        return {
            corner
            for corner, _ in self.solution.missing(len(self.drawing.points))
            if corner in needed
        }

    # Method `OutlineView.restyle()`:
    def restyle(self) -> None:
        """Color everything for the scheme in use (light or dark)."""
        scheme: theme.Colors = theme.colors()
        self.setBackgroundBrush(QColor(scheme.paper))
        pen: QPen = QPen(QColor(scheme.ink), THIN_PIXELS)
        pen.setCosmetic(True)
        # Every circle alike, in the handle color (yellow, #237): hollow,
        # so the edges show through; filled when selected, not told by
        # color alone (#124, #129).  A corner not dimensioned yet has a
        # thick ring in the warning color (orange; dashes left gaps on
        # so small a circle, #133).
        ring: QPen = QPen(QColor(scheme.handle), 2.0)
        ring.setCosmetic(True)
        warned: QPen = QPen(QColor(scheme.warning), 3.0)
        bad: QPen = QPen(QColor(scheme.problem), 3.0)
        bad.setCosmetic(True)
        warned.setCosmetic(True)
        warned.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
        chosen: QBrush = QBrush(QColor(scheme.handle))
        hollow: QBrush = QBrush(Qt.BrushStyle.NoBrush)

        # The origin is a filled square, a fixed point; selected, its
        # ring is thick.
        thick: QPen = QPen(QColor(scheme.ink), 3.0)
        thick.setCosmetic(True)
        self.origin.setPen(thick if ORIGIN in self.chosen_points else pen)
        self.origin.setBrush(QBrush(QColor(scheme.ink)))
        missing: set[int] = self.loose_corners()
        square: CornerCircle
        for square in self.squares + self.mirror_squares:
            loose: bool = bool(self.drawing.dimensions) and (
                square.index in missing
            )
            square.setPen(
                bad
                if square.index in self.trouble
                else warned
                if loose
                else ring
            )
            square.setBrush(
                chosen if square.code() in self.chosen_points else hollow
            )
            # Lit (#199, #224): bigger, its ring thick; not by color
            # alone.
            if self.corner_lit(square.index):
                square.setPen(thick)
            square.setScale(
                LIT_SCALE if self.corner_lit(square.index) else 1.0
            )
            square.setToolTip(self.corner_tip(square.index))
        self.origin.setToolTip("The origin: (0, 0)")
        handle: EdgeHandle
        for handle in self.handles + self.mirror_handles:
            handle.setPen(ring)
            handle.setBrush(
                chosen
                if (handle.index, handle.end) in self.chosen_edges
                else hollow
            )
        # A strip's circles have a paper inside, so the hatching does
        # not run through them (#177); they look hollow all the same.
        grip: StripHandle
        for grip in self.grips:
            grip.setPen(ring)
            grip.setBrush(QBrush(QColor(scheme.paper)))
        circle: DimensionHandle
        for circle in self.circles + self.tips:
            circle.setPen(ring)
            circle.setBrush(
                chosen if circle.index in self.chosen_dimensions else hollow
            )
        self.style_middles(ring, chosen, hollow)
        # The working view with cuts: look and pan only (#171), since
        # its items are not where they are drawn.
        self.setInteractive(self.overview or not self.drawing.hides)
        self.viewport().update()
        self.restyled()

    # Method `OutlineView.style_middles()`:
    def style_middles(
        self, ring: QPen, chosen: QBrush, hollow: QBrush
    ) -> None:
        """Draw each polygon's ⊕ as every circle here: filled when its
        polygon is chosen.

        Arguments:
        * `ring` (`QPen`): The circles' ring.
        * `chosen` (`QBrush`): A chosen one's inside.
        * `hollow` (`QBrush`): Any other's.
        """
        shapes: list[tuple[str, int]] = self.everything_chosen()
        middle: MiddleCircle
        for middle in self.middle_circles:
            middle.setPen(ring)
            middle.setBrush(
                chosen if (POLYGON, middle.index) in shapes else hollow
            )

    # Method `OutlineView.circle_look()`:
    # The explicit `None` is the hook's answer (R1711 wants it bare).
    @override
    def circle_look(  # pylint: disable=useless-return
        self, item: QGraphicsEllipseItem
    ) -> tuple[str, bool] | None:
        """Leave every circle to `restyle()`, which already draws them
        as `R.ldr` says (hollow, filled when chosen) with its own marks
        (loose, in trouble, lit).

        Arguments:
        * `item` (`QGraphicsEllipseItem`): A circle.

        Returns:
        * (`tuple[str, bool] | None`): `None`: its own pen and brush.
        """
        del item
        return None

    # Method `OutlineView.corner_tip()`:
    def corner_tip(self, index: int) -> str:
        """Return a corner's tooltip: its formulas, `(W - T, H)`.

        A coordinate not reached by a chain of dimensions from the
        origin is under-constrained, shown as `X-Floating` or
        `Y-Floating`.

        Arguments:
        * `index` (`int`): The corner.

        Returns:
        * (`str`): The tooltip's text.
        """
        x: Formula | None = self.solution.x.get(index)
        y: Formula | None = self.solution.y.get(index)
        x_text: str = "X-Floating" if x is None else str(x)
        y_text: str = "Y-Floating" if y is None else str(y)
        return f"({x_text}, {y_text})"

    # Method `OutlineView.content_box()`:
    @override
    def content_box(self) -> QRectF:
        """Return what `fit()` shows: the outline, the origin and the
        dimensions shown, with their letters (#572).

        Returns:
        * (`QRectF`): The box, in drawing steps.
        """
        box: QRectF = self.outline.boundingRect().united(
            QRectF(-1.0, -1.0, 2.0, 2.0)
        )
        measure: DimensionItem
        for measure in self.measures:
            if measure.isVisible():
                box = box.united(measure.boundingRect())
        return box

    # Method `OutlineView.new_polygon()`:
    def new_polygon(self) -> None:
        """[New Polygon] (`T.sa~6.11` #772): on the edge between the
        last two corners chosen, an equilateral triangle outside its
        polygon, sharing the two; one change."""
        corners: list[int] = [
            real_point(code)
            for code in self.chosen_points
            if real_point(code) >= 0
        ]
        problem: str = ""
        if self.read_only:
            problem = self.read_only_message
        elif len(corners) < 2:
            problem = "Choose the two corners of an edge for [New Polygon]."
        if not problem:
            before: Drawing = self.drawing.snapshot()
            if self.drawing.new_triangle(corners[-2], corners[-1]):
                self.history.remember(before)
            else:
                problem = (
                    "Those two corners are not an edge of one polygon,"
                    " outside every other: choose the ends of an edge."
                )
        self.message = problem
        if not problem:
            self.make_squares()
            self.restyle()
        self.scene().update()

    # Method `OutlineView.new_circle()`:
    @override
    def new_circle(self) -> None:
        """[New Circle] (`T.sa~6.11` #789): a circle in the middle of
        the polygon through the last corner chosen, standing on it;
        one change.  Its `z` and diameter are set in [Polygons]."""
        corners: list[int] = [
            real_point(code)
            for code in self.chosen_points
            if real_point(code) >= 0
        ]
        problem: str = ""
        if self.read_only:
            problem = self.read_only_message
        elif self.drawing.revolve:
            problem = "A revolved outline has no circles."
        elif not corners:
            problem = "Choose a corner of the polygon for [New Circle]."
        if not problem:
            before: Drawing = self.drawing.snapshot()
            if self.drawing.new_circle(corners[-1]):
                self.history.remember(before)
            else:
                problem = "That corner is in no polygon."
        self.message = problem
        if not problem:
            self.make_squares()
            self.restyle()
        self.scene().update()

    # Method `OutlineView.new_cut()`:
    def new_cut(self) -> None:
        """[Cut Line] (`T.sa~6.11` #776, #861): a cut line across the
        polygon through the last corner chosen; one change.  Its ends
        and side point are dragged like corners."""
        corners: list[int] = [
            real_point(code)
            for code in self.chosen_points
            if real_point(code) >= 0
        ]
        problem: str = ""
        if self.read_only:
            problem = self.read_only_message
        elif self.drawing.revolve:
            problem = "A revolved outline is its own section."
        elif not corners:
            problem = "Choose a corner of the polygon for [Cut Line]."
        if not problem:
            before: Drawing = self.drawing.snapshot()
            if self.drawing.new_cut(corners[-1]):
                self.history.remember(before)
            else:
                problem = "That corner is in no polygon."
        self.message = problem
        if not problem:
            self.make_squares()
            self.restyle()
        self.scene().update()

    # Method `OutlineView.new_attachment()`:
    def new_attachment(self) -> None:
        """[New Attachment] (`T.sa~6.11` #889, #894): an attachment at
        the first corner chosen, its X axis toward the second when two
        are chosen (else +X); one change.  A revolved outline's is on
        its axis and points along it (#897)."""
        corners: list[int] = [
            real_point(code)
            for code in self.chosen_points
            if real_point(code) >= 0
        ]
        problem: str = ""
        if self.read_only:
            problem = self.read_only_message
        elif not corners:
            problem = (
                "Choose a corner for [New Attachment], then (not when"
                " revolved) the corner its X axis points at."
            )
        elif self.drawing.revolve and (
            self.drawing.points[corners[0]][0] != 0.0
        ):
            problem = "A revolved outline's attachment is on its axis."
        if not problem:
            self.history.remember(self.drawing.snapshot())
            toward: int = (
                corners[1]
                if len(corners) > 1 and not self.drawing.revolve
                else -1
            )
            self.drawing.new_attachment(corners[0], toward)
        self.message = problem
        self.scene().update()

    # Method `OutlineView.drawForeground()`:
    @override
    def drawForeground(
        self, painter: QPainter, exposed: QRectF | QRect
    ) -> None:
        """Shade the hide strips in the overview (#168), or cut them out
        in the working view (#170); in the overview, the corners' names
        under [Show Names] (#796); write the fillets' note in the
        lower left, when any fillet has no radius of its own (#118)."""
        if self.overview:
            self.shade_hides(painter, QRectF(exposed))
            if self.names_shown:
                self.draw_names(painter)
        elif self.drawing.hides:
            self.draw_cut(painter, QRectF(exposed))
        note: str = self.drawing.note_radius
        if not any(
            dimension.kind == RADIUS and dimension.letter == note
            for dimension in self.drawing.dimensions
        ):
            return
        painter.save()
        painter.resetTransform()
        painter.setPen(QColor(theme.colors().ink))
        painter.setFont(QFont("sans-serif", LETTER_POINTS))
        painter.drawText(
            QRectF(
                LETTER_GAP_PIXELS * 2,
                0.0,
                self.viewport().width(),
                self.viewport().height() - LETTER_GAP_PIXELS * 2,
            ),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom,
            f"All undimensioned fillets are radius {note}",
        )
        painter.restore()

    # Method `OutlineView.cut_offsets()`:
    def cut_offsets(self, axis: int) -> list[tuple[float, float, float]]:
        """Return the working view's pieces along an axis: each from
        one cut to the next, and how far it is drawn shifted (#170).

        Arguments:
        * `axis` (`int`): `HIDE_X` or `HIDE_Y` (cuts across X, or Y).

        Returns:
        * (`list[tuple[float, float, float]]`): Each piece's low and
          high ends, and its shift (drawing steps).
        """
        gap: float = GAP_PIXELS / max(self.zoom(), 1e-12)
        return cut_pieces(self.drawing.points, self.drawing.hides, axis, gap)

    # Method `OutlineView.draw_cut()`:
    def draw_cut(self, painter: QPainter, exposed: QRectF) -> None:
        """Draw the working view: the drawing again, piece by piece, each
        shifted to close up the hidden stretches, a gap at each cut with
        a long break line on each side (#170).

        Arguments:
        * `painter` (`QPainter`): What draws, in scene coordinates.
        * `exposed` (`QRectF`): What is shown (cleared first).
        """
        painter.fillRect(exposed, QColor(theme.colors().paper))

        # The grid stays under the pieces (#443): clearing hid it.
        if self.grid_shown:
            pen: QPen = QPen(QColor(theme.colors().quiet), THIN_PIXELS)
            pen.setCosmetic(True)
            self.draw_grid(painter, exposed, pen)
        across_x: list[tuple[float, float, float]] = self.cut_offsets(HIDE_X)
        across_y: list[tuple[float, float, float]] = self.cut_offsets(HIDE_Y)

        # The end pieces reach `FAR`: trimmed to what is drawn, or
        # zoomed in they overflow Qt's clipping and draw nothing
        # (`T.toasl~6.8` #743, an upright drill with strips across).
        box: QRectF = self.scene().itemsBoundingRect().adjusted(-1, -1, 1, 1)
        left: float
        right: float
        dx: float
        for left, right, dx in across_x:
            bottom: float
            top: float
            dy: float
            for bottom, top, dy in across_y:
                source: QRectF = QRectF(
                    left, bottom, right - left, top - bottom
                ).intersected(box)
                if source.isEmpty():
                    continue
                # Clipped to its piece: items reaching into a hidden
                # stretch are cut there, not drawn on across the gap.
                painter.save()
                painter.setClipRect(source.translated(dx, dy))
                self.scene().render(
                    painter,
                    source.translated(dx, dy),
                    source,
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                )
                painter.restore()
        self.draw_breaks(painter, across_x, across_y)

    # Method `OutlineView.draw_breaks()`:
    def draw_breaks(
        self,
        painter: QPainter,
        across_x: list[tuple[float, float, float]],
        across_y: list[tuple[float, float, float]],
    ) -> None:
        """Draw a long break line on each side of every cut: straight,
        with a zigzag in its middle, the two meshing (#170); only where
        the cut crosses the part, edge to edge, stopping at another
        cut's gap (#185).

        Arguments:
        * `painter` (`QPainter`): What draws, in scene coordinates.
        * `across_x` (`list[tuple[float, float, float]]`): The pieces
          along X, from `cut_offsets()`.
        * `across_y` (`list[tuple[float, float, float]]`): Along Y.
        """
        pen: QPen = QPen(QColor(theme.colors().ink), THIN_PIXELS)
        pen.setCosmetic(True)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        hide: Hide
        for hide in self.drawing.hides:
            pieces: list[tuple[float, float, float]] = (
                across_y if hide.axis == HIDE_Y else across_x
            )
            others: list[tuple[float, float, float]] = (
                across_x if hide.axis == HIDE_Y else across_y
            )
            holes: list[tuple[float, float]] = [
                strip(self.drawing.points, other)
                for other in self.drawing.hides
                if other.axis != hide.axis
            ]
            # Each side of the cut where it really is, then shifted
            # with its piece.
            side: float
            for side in strip(self.drawing.points, hide):
                at: float = side + shift_at(pieces, side)
                start: float
                end: float
                for start, end in minus(
                    inside_spans(
                        self.drawing.points,
                        hide.axis,
                        side,
                        self.drawing.revolve,
                        self.drawing.loops(),
                    ),
                    holes,
                ):
                    shift: float = shift_at(others, (start + end) / 2.0)
                    painter.drawPath(
                        self.zigzag(hide.axis, at, start + shift, end + shift)
                    )
            self.draw_esses(painter, hide, pieces, others)

    # Method `OutlineView.draw_esses()`:
    def draw_esses(
        self,
        painter: QPainter,
        hide: Hide,
        pieces: list[tuple[float, float, float]],
        others: list[tuple[float, float, float]],
    ) -> None:
        """End each dimension line a cut chops with a small S on each
        side of the gap, the same way round, so the hump of one matches
        the valley of the other (#185).

        Arguments:
        * `painter` (`QPainter`): What draws, pen set.
        * `hide` (`Hide`): The cut.
        * `pieces` (`list[tuple[float, float, float]]`): The pieces
          along the cut's axis.
        * `others` (`list[tuple[float, float, float]]`): Across it.
        """
        measure: DimensionItem
        for measure in self.measures:
            dimension: Dimension = self.drawing.dimensions[measure.index]
            if dimension.kind in (ANGLE, RADIUS) or is_mark(dimension):
                continue
            start: QPointF
            end: QPointF
            _, _, start, end = measure.ends()
            first: float = start.y() if hide.axis == HIDE_Y else start.x()
            last: float = end.y() if hide.axis == HIDE_Y else end.x()
            side: float
            for side in strip(self.drawing.points, hide):
                if (first - side) * (last - side) >= 0.0:
                    continue  # The line does not cross this side.
                meets: QPointF = start + (end - start) * (
                    (side - first) / (last - first)
                )
                across_at: float = (
                    meets.x() if hide.axis == HIDE_Y else meets.y()
                )
                painter.drawPath(
                    self.ess(
                        hide.axis,
                        side + shift_at(pieces, side),
                        across_at + shift_at(others, across_at),
                    )
                )

    # Method `OutlineView.ess()`:
    def ess(self, axis: int, at: float, across_at: float) -> QPainterPath:
        """Return a small S ending a dimension line at a cut's side: it
        lies across the line (#187), its middle exactly at the line's
        end (#188); the same shape on both sides, so the hump of one
        faces the valley of the other.

        Arguments:
        * `axis` (`int`): The cut's axis (`HIDE_Y`: the dimension line
          runs along Y, the S lies along X).
        * `at` (`float`): The cut's side, along the axis.
        * `across_at` (`float`): The dimension line, across it.

        Returns:
        * (`QPainterPath`): The S.
        """
        long: float = ESS_PIXELS / max(self.zoom(), 1e-12)
        wide: float = long / 2.0

        # Function `point()`:
        def point(along: float, off: float) -> QPointF:
            """Return a point along the line and off to its side."""
            return (
                QPointF(across_at + off, at + along)
                if axis == HIDE_Y
                else QPointF(at + along, across_at + off)
            )

        # Across the line, like a small break line (#187), its middle
        # exactly at the line's end (#188): the same way round on either
        # side.
        path: QPainterPath = QPainterPath(point(0.0, -long))
        path.cubicTo(
            point(wide, -long / 3.0),
            point(-wide, long / 3.0),
            point(0.0, long),
        )
        return path

    # Method `OutlineView.zigzag()`:
    def zigzag(
        self, axis: int, at: float, near: float, far: float
    ) -> QPainterPath:
        """Return a long break line: straight across, with a zigzag in
        its middle that goes the same way on both sides of a cut, so
        the two mesh (#170), as the grid plate's sketch does.

        Arguments:
        * `axis` (`int`): The cut's axis (`HIDE_Y`: a line along X).
        * `at` (`float`): Where the line is, along the axis.
        * `near` (`float`): Where it starts, across.
        * `far` (`float`): Where it ends.

        Returns:
        * (`QPainterPath`): The line.
        """
        half: float = ZIG_HALF_PIXELS / max(self.zoom(), 1e-12)
        high: float = ZIG_HIGH_PIXELS / max(self.zoom(), 1e-12)
        middle: float = (near + far) / 2.0
        steps: list[tuple[float, float]] = [
            (near, 0.0),
            (middle - half, 0.0),
            (middle - half / 3.0, high),
            (middle + half / 3.0, -high),
            (middle + half, 0.0),
            (far, 0.0),
        ]
        path: QPainterPath = QPainterPath()
        index: int
        along: float
        off: float
        for index, (along, off) in enumerate(steps):
            point: QPointF = (
                QPointF(along, at + off)
                if axis == HIDE_Y
                else QPointF(at + off, along)
            )
            if index == 0:
                path.moveTo(point)
            else:
                path.lineTo(point)
        return path

    # Method `OutlineView.covering()`:
    def covering(self) -> set[int]:
        """Return the hide strips that cover a dimension's letter (#182):
        the working view would leave it out.  A strip cuts its stretch
        out of the whole drawing, so a letter anywhere along that
        stretch is covered, beside the outline too (`T.toasl~6.8`
        #742).  The user moves the strip or the letter.  Marks are not
        in the diagram (#451), so a strip may cover them.

        Returns:
        * (`set[int]`): The strips, by index.
        """
        boxes: list[QRectF] = [
            box
            for measure in self.measures
            if measure.index < len(self.drawing.dimensions)
            and not is_mark(self.drawing.dimensions[measure.index])
            and (box := measure.letter_box()) is not None
        ]
        found: set[int] = set()
        index: int
        hide: Hide
        for index, hide in enumerate(self.drawing.hides):
            low: float
            high: float
            low, high = strip(self.drawing.points, hide)
            # Any part of a letter in the stretch counts (#322, #742):
            # its box overlaps the strip along it, wherever across.
            letter: QRectF
            for letter in boxes:
                ends: tuple[float, float] = (
                    (letter.top(), letter.bottom())
                    if hide.axis == HIDE_Y
                    else (letter.left(), letter.right())
                )
                if ends[0] < high and ends[1] > low:
                    found.add(index)
        return found

    # Method `OutlineView.shade_hides()`:
    def shade_hides(self, painter: QPainter, _rect: QRectF) -> None:
        """Shade each hide strip across the outline, with a margin, so
        its sides can be reached (#173): hatched, so it is told by more
        than its color.

        Arguments:
        * `painter` (`QPainter`): What draws, in scene coordinates.
        * `_rect` (`QRectF`): What is shown.
        """
        quiet: QColor = QColor(theme.colors().quiet)
        pen: QPen = QPen(quiet, THIN_PIXELS)
        pen.setCosmetic(True)
        painter.save()
        painter.setPen(pen)
        painter.setBrush(QBrush(quiet, Qt.BrushStyle.BDiagPattern))
        # A strip covering a letter or glyph is red (#182).
        red: QPen = QPen(QColor(theme.colors().problem), THICK_PIXELS)
        red.setCosmetic(True)
        covering: set[int] = self.covering()
        index: int
        hide: Hide
        for index, hide in enumerate(self.drawing.hides):
            painter.setPen(red if index in covering else pen)
            painter.setBrush(
                QBrush(
                    QColor(theme.colors().problem)
                    if index in covering
                    else quiet,
                    Qt.BrushStyle.BDiagPattern,
                )
            )
            low: float
            high: float
            low, high = strip(self.drawing.points, hide)
            near: float
            far: float
            near, far = across(self.drawing.points, hide)
            painter.drawRect(
                QRectF(near, low, far - near, high - low)
                if hide.axis == HIDE_Y
                else QRectF(low, near, high - low, far - near)
            )
        painter.restore()

    # Method `OutlineView.draw_axes()`:
    @override
    def draw_axes(self, painter: QPainter, rect: QRectF, pen: QPen) -> None:
        """Draw the axes over the grid.

        Arguments:
        * `painter` (`QPainter`): What draws.
        * `rect` (`QRectF`): The part of the scene to draw.
        * `pen` (`QPen`): A thin cosmetic pen, recolored here.
        """
        scheme: theme.Colors = theme.colors()

        # The axes, through the origin, past the window's edges: X
        # light red, Y light green, apart from the grid.
        # A selected axis (#63) in the highlight color, thicker.
        lit: QColor = self.palette().highlight().color()
        axis: int
        color: str
        for axis, color in ((X_AXIS, scheme.x_axis), (Y_AXIS, scheme.y_axis)):
            chosen: bool = (axis, -1) in self.chosen_edges
            pen.setColor(lit if chosen else QColor(color))
            pen.setWidthF(3.0 if chosen else THIN_PIXELS)
            # Revolved: the Y axis is the center line, dash-dot.
            pen.setStyle(
                Qt.PenStyle.DashDotLine
                if axis == Y_AXIS and self.drawing.revolve
                else Qt.PenStyle.SolidLine
            )
            painter.setPen(pen)
            if axis == X_AXIS:
                painter.drawLine(
                    QPointF(rect.left(), 0.0), QPointF(rect.right(), 0.0)
                )
            else:
                painter.drawLine(
                    QPointF(0.0, rect.top()), QPointF(0.0, rect.bottom())
                )


# Class `CADEditor`:
# A window holds its parts and the letters' state, and answers each of
# its buttons and the table's signals with a method of its own.
# pylint: disable-next=too-many-instance-attributes,too-many-public-methods
class CADEditor(GeometryEditor):
    """The outline editor's window: a `GeometryEditor` (its buttons
    in tabs, #319, `button_actions`, `buttons`, `button_tabs`,
    `status`; `T.ge~4` #S3) with the drawing and the letters.

    Attributes:
    * `drawing` (`Drawing`): The outline being drawn.
    * `shop_history` (`ShopHistory`): The GUI's History, where its
      saves are recorded, all of one visit merged into one entry
      (`T.g~6` #a29); the panel's, once in one.  (Its own fine undo
      is its view's `history`.)
    * `read_only` (`bool`): True while the outline may not be changed
      (locked, a tool's values, or a look only mode, #590, #755): the
      view
      still zooms, pans and chooses.
    * `locked` (`bool`): True when its owner forbids changes (a read
      only shop, #756), so the changing modes are greyed.
    * `tool_values` (`bool`): True while it shows one tool's values
      (`show_tool()`), so the outline is never saved.
    * `edit_outline` (`Callable[[], None] | None`): Opens a tool's
      kind's outline, from the link beside the tabs (#757).
    * `views` (`QWidget`): The drawing's tabs over what they show.
    * `stack` (`QStackedWidget`): The view or the diagram.
    * `outline_link` (`QLabel`): "Edit the Drill outline", for a tool.
    * `users_link` (`QLabel`): "Used by:" the assemblies using the
      outline, each a link (`T.sa~6.11` #783h).
    * `open_user` (`Callable[[str], None] | None`): Opens one of them,
      by its path.
    * `file_field` (`QLineEdit`): The outline's place in its shop,
      typed over to move or rename it, on [Drawing] (`T.sa~6.11`
      #783h, `T.ge~4` #q79).
    * `moved` (`Callable[[Path], None] | None`): Shows the outline at
      its new place.
    * `picture` (`QSvgWidget`): The diagram, in [Light Preview].
    * `splitter` (`QSplitter`): The drawing over the table.
    * `letters` (`ValuesTable`): The letters' table, its tabs and
      problems (`outline_values.py`).
    * `view` (`OutlineView`): The drawing area.
    """

    button_words: ClassVar[tuple[str, ...]] = BUTTON_WORDS
    button_tabs_words: ClassVar[tuple[tuple[str, tuple[str, ...]], ...]] = (
        BUTTON_TABS
    )
    checkable_words: ClassVar[tuple[str, ...]] = (
        "Grid",
        "Snap",
        "Revolve",
        "Show Marks",
        "Show Names",
        "Show Dimensions",
    )
    checked_words: ClassVar[tuple[str, ...]] = ("Grid", "Snap")
    change_words: ClassVar[tuple[str, ...]] = CHANGE_WORDS
    draws_itself: ClassVar[bool] = True
    editor_kind: ClassVar[str] = "mechdraw"
    button_help: ClassVar[dict[str, str]] = CAD_HELP

    # Method `CADEditor.__init__()`:
    def __init__(
        self, drawing: Drawing | None = None, *, path: Path | None = None
    ) -> None:
        """Make the window.

        Arguments:
        * `drawing` (`Drawing | None`):
          The outline to edit (the first triangle when `None`).
        * `path` (`Path | None`): The file it is kept in, rewritten
          after every change (#90); `None` keeps nothing.
        """
        super().__init__()
        self.drawing: Drawing = Drawing() if drawing is None else drawing
        self.path: Path | None = path
        self.locked: bool = False
        self.tool_values: bool = False
        self.tool_material: str = ""
        self.tool_name: str = ""
        self.edit_outline: Callable[[], None] | None = None
        self.open_user: Callable[[str], None] | None = None
        self.moved: Callable[[Path], None] | None = None
        self.saved: str = file_text(path)
        self.as_loaded = (outline_text(self.drawing), self.saved)
        self.shop_history: ShopHistory = ShopHistory()
        self.setWindowTitle(
            "Outline Editor" if path is None else f"Outline Editor: {path}"
        )
        self.view: OutlineView = OutlineView(self.drawing)

        # The drawing over the letters, a bar between them (#27); the
        # drawing in two tabs: the working view, and the diagram it
        # makes as SVG, redrawn each time it is shown (`T.sfoe~6.4`
        # #248, #189).
        self.splitter: QSplitter = QSplitter(Qt.Orientation.Vertical)
        self.views: QWidget = self.drawing_tabs()
        self.splitter.addWidget(self.views)
        self.values: ValuesTable = ValuesTable(
            self.drawing,
            self.view,
            save=self.save,
            show_message=self.show_message,
            arm=self.arm,
        )
        self.splitter.addWidget(self.values)
        self.splitter.setSizes([450, 150])
        self.layout_box.addWidget(self.splitter)
        self.make_buttons()
        self.hook_view()
        self.values.fill_table()
        self.apply_mode()
        self.resize(800, 600)

    # Method `CADEditor.view_shown()`:
    @override
    def view_shown(self) -> GeometryView:
        """Return the outline's view.

        Returns:
        * (`GeometryView`): It.
        """
        return self.view

    # Method `CADEditor.exposed_state()`:
    @override
    def exposed_state(self) -> str:
        """Return what the outline holds, for MCP's `state` (`T.ge~4`
        #m72, `outline_exposed.describe()`).

        Returns:
        * (`str`): The lines.
        """
        return outline_exposed.describe(self)

    # Method `CADEditor.exposed_point()`:
    @override
    def exposed_point(self, target: str) -> QPointF:
        """Return where a gesture's target is, checking that it is what
        is there (`Vertex V2`, `Mirror V2`, `Origin`, `(x, y)`;
        `outline_exposed.hit()`).

        Arguments:
        * `target` (`str`): The target.

        Returns:
        * (`QPointF`): Its drawing point.
        """
        return outline_exposed.hit(self.view, target)

    # Method `CADEditor.exposed_drop()`:
    @override
    def exposed_drop(self, target: str) -> QPointF:
        """Return where a drag's drop is (`outline_exposed.place()`).

        Arguments:
        * `target` (`str`): The drop.

        Returns:
        * (`QPointF`): Its drawing point.
        """
        return outline_exposed.place(self.view, target)[0]

    # Method `CADEditor.button_label()`:
    @override
    def button_label(self, word: str) -> str:
        """Return the text a button shows: its word, [Dim. Kind] with a
        cycle arrow (U+21BB), as it cycles.

        Arguments:
        * `word` (`str`): The button's word.

        Returns:
        * (`str`): Its text.
        """
        return f"{word} \u21bb" if word == "Dim. Kind" else word

    # Method `CADEditor.button_does()`:
    @override
    def button_does(self) -> dict[str, Callable[[], None]]:
        """Return what each button does, by its word.

        Returns:
        * (`dict[str, Callable[[], None]]`): The actions.
        """
        return {
            "Grid": self.view.toggle_grid,
            "Snap": self.toggle_snap,
            "Fit": self.view.fit,
            "Delete": self.values.delete,
            "Dimension": self.view.dimension_selected,
            "Dim. Kind": self.view.cycle_kind,
            "Show Marks": self.view.toggle_marks,
            "Show Names": self.view.toggle_names,
            "Show Dimensions": self.toggle_dimensions,
            "Revolve": self.toggle_revolve,
            "Rotate Diagram": self.view.rotate_diagram,
            "Font +": partial(self.view.step_font, 1),
            "Font -": partial(self.view.step_font, -1),
            "Hide": self.view.start_hide,
            "Undo": self.view.undo,
            "Redo": self.view.redo,
            "New Letter": self.values.new_letter,
            "New Polygon": self.view.new_polygon,
            "New Circle": self.view.new_circle,
            "Cut Line": self.view.new_cut,
            "New Attachment": self.view.new_attachment,
        }

    # Method `CADEditor.fill_tab()`:
    @override
    def fill_tab(self, title: str, row: FlowLayout) -> None:
        """Add the chosen corner's name to [Draw]'s row (#795); [Solid],
        the links and the outline's place to [Drawing]'s (`T.ge~4`
        #q79).

        Arguments:
        * `title` (`str`): The tab's title.
        * `row` (`FlowLayout`): Its row.
        """
        if title == "Draw":
            self.add_vertex_name(row)
        elif title == ViewTab.DRAWING.value:
            row.addWidget(self.solid_button)
            row.addWidget(self.outline_link)
            row.addWidget(self.users_link)
            row.addWidget(self.file_field)

    # Method `CADEditor.chosen_corner()`:
    @override
    def chosen_corner(self) -> int:
        """Return the one corner chosen (its mirror counts), else -1.

        Returns:
        * (`int`): Its index, or -1 unless one corner is chosen.
        """
        corners: set[int] = {
            real_point(code)
            for code in self.view.chosen_points
            if real_point(code) >= 0
        }
        return corners.pop() if len(corners) == 1 else -1

    # Method `CADEditor.drawing_tabs()`:
    def drawing_tabs(self) -> QWidget:
        """Return the drawing's view and its SVG, one shown by the mode
        (`ViewTab`, #755, `T.ge~4` #q79): [Drawing] the working view,
        cut out; [Light Preview] the diagram it makes; the changing modes the
        whole view.  [Drawing]'s controls (`fill_tab()`): [Solid], the
        link to a tool's kind's outline (#757), its users, its place.

        Returns:
        * (`QWidget`): What the modes show.
        """
        self.outline_link: QLabel = QLabel("")
        self.outline_link.setVisible(False)
        self.outline_link.linkActivated.connect(self.follow_outline_link)
        self.users_link: QLabel = QLabel("")
        self.users_link.setVisible(False)
        self.users_link.linkActivated.connect(self.follow_user_link)
        self.file_field: QLineEdit = QLineEdit()
        self.file_field.setToolTip(
            "This outline's place in the shop: type a new one and press"
            " Enter to move or rename it; the assemblies using it follow"
        )
        self.file_field.setMinimumWidth(FILE_FIELD_WIDTH)
        self.file_field.setVisible(False)
        self.file_field.returnPressed.connect(self.move_file)
        # [Solid] shows a round tool in SolidCraft (`T.sa~6.11` #819).
        self.solid_button: QPushButton = QPushButton("Solid")
        self.solid_button.setToolTip("Show this as a solid in SolidCraft")
        self.solid_button.clicked.connect(self.show_solid)
        self.stack: QStackedWidget = QStackedWidget()
        self.stack.addWidget(self.view)
        self.stack.addWidget(self.picture)
        return self.stack

    # Method `CADEditor.tab()`:
    def tab(self) -> ViewTab:
        """Return what the mode shows: [Drawing], [Light Preview], or the whole
        drawing to change ([Edit]: the other modes).

        Returns:
        * (`ViewTab`): It.
        """
        mode: str = self.mode()
        return (
            ViewTab.DRAWING
            if mode == ViewTab.DRAWING.value
            else ViewTab.LIGHT_PREVIEW
            if mode == ViewTab.LIGHT_PREVIEW.value
            else ViewTab.EDIT
        )

    # Method `CADEditor.show_tab()`:
    def show_tab(self, tab: ViewTab) -> None:
        """Change to the mode showing a tab: [Edit] is the first
        changing mode (`CHANGING_MODES`) not barred, else [Drawing]; a
        mode shown already stays.

        Arguments:
        * `tab` (`ViewTab`): The tab.
        """
        if tab is self.tab():
            self.apply_mode()
            return
        name: str = tab.value
        if tab is ViewTab.EDIT:
            name = ViewTab.DRAWING.value
            for title in CHANGING_MODES:
                if not self.mode_tabs.policy.click_problem(
                    self.mode_tabs.strip, self.mode_tabs.strip.place(title)
                ):
                    name = title
                    break
        if name != self.mode():
            self.mode_tabs.click_name(name)

    # Method `CADEditor.apply_mode()`:
    @override
    def apply_mode(self) -> None:
        """Show what the mode shows: the view, cut out or whole, or
        the diagram; changes only in a changing mode (#755, #759)."""
        tab: ViewTab = self.tab()
        match tab:
            case ViewTab.LIGHT_PREVIEW:
                self.stack.setCurrentWidget(self.picture)
                self.show_svg()
            case ViewTab.DRAWING | ViewTab.EDIT:
                self.stack.setCurrentWidget(self.view)
                if self.view.overview != (tab is ViewTab.EDIT):
                    self.view.toggle_overview()
            case _:
                assert_never(tab)
        self.apply_read_only()

    # Method `CADEditor.offer_outline()`:
    def offer_outline(self, kind: str, edit: Callable[[], None]) -> None:
        """For a tool: a link to its kind's outline, in place of the
        [Edit] tab (#757).

        Arguments:
        * `kind` (`str`): The kind's name, as "Drill".
        * `edit` (`Callable[[], None]`): Opens the kind's outline.
        """
        self.edit_outline = edit
        self.outline_link.setText(
            f'<a href="edit">Edit the {kind} outline</a>'
        )
        self.outline_link.setToolTip(
            f"This tool's values change here; the {kind.lower()} "
            "outline every one of them shares is changed there, opened "
            "by this link."
        )
        self.outline_link.setVisible(True)

    # Method `CADEditor.offer_users()`:
    def offer_users(
        self, users: list[tuple[str, str]], open_user: Callable[[str], None]
    ) -> None:
        """Say which assemblies use this outline, each a link that opens
        it (`T.sa~6.11` #783h); nothing when none do.

        Arguments:
        * `users` (`list[tuple[str, str]]`): Each one's name, as "Z
          setter assembly", and its path.
        * `open_user` (`Callable[[str], None]`): Opens one, by path.
        """
        self.open_user = open_user
        self.users_link.setText(
            "Used by: "
            + ", ".join(f'<a href="{path}">{name}</a>' for name, path in users)
        )
        self.users_link.setToolTip(
            "Changing this outline changes these assemblies too."
        )
        self.users_link.setVisible(bool(users))

    # Method `CADEditor.follow_user_link()`:
    def follow_user_link(self, link: str) -> None:
        """Open an assembly using this outline (its link's path)."""
        if self.open_user is not None:
            self.open_user(link)

    # Method `CADEditor.follow_outline_link()`:
    def follow_outline_link(self, _link: str) -> None:
        """Open the kind's outline (the link beside the tabs)."""
        if self.edit_outline is not None:
            self.edit_outline()

    # Method `CADEditor.show_svg()`:
    @override
    def show_svg(self) -> None:
        """Draw the [Light Preview] tab again when it is chosen: the outline's
        diagram (`outline_sheet()`), in the theme's ink and paper."""
        colors: theme.Colors = theme.colors()
        self.picture.load(
            svg(
                outline_sheet(self.drawing, hatch=self.view.outline.hatch),
                colors.ink,
                colors.paper,
            ).encode("utf-8")
        )
        # Kept to its shape: each load resets this.
        self.picture.renderer().setAspectRatioMode(
            Qt.AspectRatioMode.KeepAspectRatio
        )

    # Method `CADEditor.hook_view()`:
    def hook_view(self) -> None:
        """Have the view tell the window what changed."""
        self.view.scene().changed.connect(self.show_message)
        self.view.letters_changed = self.values.fill_table
        self.view.released = self.save
        self.view.cleared = self.cleared
        self.view.lighted = self.values.frame_row

    # Method `CADEditor.cleared()`:
    def cleared(self) -> None:
        """The drawing's selection is cleared: the table's too, and
        any armed letter (#214)."""
        self.values.table.clearSelection()
        self.arm(None)

    # Method `CADEditor.arm()`:
    def arm(self, letter: str | None) -> None:
        """Arm a fillet letter ("" for "No fillet"), or disarm (`None`);
        arming also fillets the corners already selected (#218).

        Arguments:
        * `letter` (`str | None`): The letter.
        """
        # Read only, arming would fillet the chosen corners (#590b).
        if self.read_only and letter is not None:
            self.view.message = self.view.read_only_message
            letter = None
        self.view.armed = letter
        if letter is not None:
            corners: list[int] = list(
                dict.fromkeys(
                    real_point(point)
                    for point in self.view.chosen_points
                    if point != ORIGIN
                )
            )
            if corners:
                self.view.set_fillets(corners, letter)
        self.values.light_armed()
        self.show_message()

    # Method `CADEditor.toggle_snap()`:
    @override
    def toggle_snap(self) -> None:
        """Turn snapping on or off, as [Snap] now shows."""
        self.view.snap_on = self.button_actions["Snap"].isChecked()

    # Method `CADEditor.toggle_revolve()`:
    def toggle_revolve(self) -> None:
        """[Revolve]: revolve or not, the button showing the result
        (a refusal leaves it as it was)."""
        self.view.toggle_revolve()
        self.button_actions["Revolve"].setChecked(self.view.drawing.revolve)

    # Method `CADEditor.toggle_dimensions()`:
    def toggle_dimensions(self) -> None:
        """[Show Dimensions] (`T.ge~4` #m58): the dimensions in the
        `.svg` or not, the button showing the result."""
        self.view.toggle_dimensions()
        self.button_actions["Show Dimensions"].setChecked(
            self.view.drawing.show_dimensions
        )

    # Method `CADEditor.show_tool()`:
    def show_tool(self, tool: ToolValues) -> None:
        """Show one tool of the outline's kind: its values drawn and in
        the table beside the defaults (`T.toasl~6.8` #735, #736).

        The outline itself is never changed or saved from here; only
        the tool's values may be typed in, into the tool's file.

        Arguments:
        * `tool` (`ToolValues`): The tool's values, and how to write
          them.
        """
        self.tool_values = True
        self.tool_material = tool.material
        self.tool_name = tool.name
        self.view.outline.hatch = tool_hatch(self.path, tool.material)
        template: Drawing = copy.deepcopy(self.drawing)

        # Function `redraw()`:
        def redraw() -> None:
            """Draw the outline for the tool's values as they are now."""
            drawn: Drawing = tool_drawing(template, tool.values)
            self.drawing.letters[:] = drawn.letters
            self.drawing.points[:] = drawn.points
            self.drawing.scale = drawn.scale
            self.view.follow()

        tool.redraw = redraw
        redraw()
        self.prepare_solid()
        self.set_read_only(True)
        self.values.show_tool(tool)

    # Method `CADEditor.solid_model()`:
    def solid_model(self) -> Cacheable:
        """Return the solid this drawing makes, for the cache: a tool's
        named after it, in its material's colour; a bare outline's
        after its file, in HSS (`T.sa~6.11` #827, #846).

        Returns:
        * (`Cacheable`): The solid.

        Raises:
        * `ValueError`: If the drawing makes no solid.
        """
        kind: str = (
            outline_stem(self.path.name)
            if self.path is not None
            else "outline"
        )
        name: str = re.sub(r"\W", "_", self.tool_name or kind)
        if not name[:1].isalpha():
            name = f"{kind}_{name}"
        color: Color | None = material_look(
            self.tool_material or DEFAULT_TOOL_MATERIAL,
            material_looks(shop_of(self.path)),
        ).color
        return outline_cacheable(self.drawing, name, color=color)

    # Method `CADEditor.prepare_solid()`:
    def prepare_solid(self) -> None:
        """Make the solid's `.step` in the background, so that [Solid]
        finds it made (`T.sa~6.11` #843); a failure is left for [Solid]
        to say."""
        try:
            model: Cacheable = self.solid_model()
        except ValueError:
            return
        path: Path = VIEWER.cache.path(model)
        if path.exists():
            return

        # Function `make()`:
        def make() -> None:
            """Make the file headless (whole or not at all)."""
            try:
                VIEWER.cache.sweep()
                VIEWER.cache.create_headless(model, path)
            except OSError:
                pass

        threading.Thread(target=make, daemon=True).start()

    # Method `CADEditor.show_solid()`:
    def show_solid(self) -> None:
        """[Solid]: show the drawing's solid in SolidCraft, started if
        need be, saying so in the message line (#819, #843)."""
        self.view.message = "Building the solid..."
        self.show_message()
        QApplication.processEvents()
        try:
            VIEWER.show(self.solid_model())
        except (ValueError, ViewerError) as error:
            self.view.message = f"No solid: {error}"
        else:
            self.view.message = ""
        self.show_message()

    # Method `CADEditor.set_read_only()`:
    @override
    def set_read_only(self, read_only: bool) -> None:
        """Lock the outline, or let it be changed in the changing modes
        (#590, #756, `T.ge~4` #q79).

        Locked, the changing modes are greyed, their tooltips saying
        why, and an open one hands over to [Drawing].

        Arguments:
        * `read_only` (`bool`): True to lock it.
        """
        self.locked = read_only
        why: str = (
            TOOL_MESSAGE
            if self.tool_values
            else LOCKED_MESSAGE
            if read_only
            else ""
        )
        title: str
        for title in CHANGING_MODES:
            self.mode_tabs.set_barred(title, why)
        self.apply_read_only()

    # Method `CADEditor.apply_read_only()`:
    def apply_read_only(self) -> None:
        """Refuse every change unless a changing mode is open and
        allowed.

        Read only, the buttons that change the outline are greyed,
        the letters table cannot be typed in, and drags go nowhere;
        zooming, panning, choosing and the view's buttons still work.
        A refusal says why (`read_only_message`).
        """
        read_only: bool = (
            self.locked or self.tool_values or self.tab() is not ViewTab.EDIT
        )
        self.view.read_only_message = (
            TOOL_MESSAGE
            if self.tool_values
            else LOCKED_MESSAGE
            if self.locked
            else READ_ONLY_MESSAGE
        )
        self.lock_changes(read_only)
        self.values.new_fillet.setEnabled(not read_only)
        if read_only:
            self.values.table.setCurrentCell(-1, -1)
            self.arm(None)
        self.values.show_rows()
        self.show_file_field()
        self.show_message()

    # Method `CADEditor.show_file_field()`:
    def show_file_field(self) -> None:
        """Show the outline's place in its shop, to move it, unless
        the outline is locked or a tool's (`T.sa~6.11` #783h)."""
        place: str = self.shop_place()
        shown: bool = bool(place) and not (self.locked or self.tool_values)
        self.file_field.setVisible(shown)
        if shown:
            self.file_field.setText(place)

    # Method `CADEditor.shop_place()`:
    def shop_place(self) -> str:
        """Return the outline's place from its shop's top, without
        `.mechdraw.toml`; "" when it has no file or is in no shop.

        Returns:
        * (`str`): The place, as `tooling/z_setter/z_setter_block`.
        """
        if self.path is None:
            return ""
        try:
            return outline_stem(
                self.path.resolve().relative_to(shop_of(self.path)).as_posix()
            )
        except ValueError:
            return ""

    # Method `CADEditor.move_file()`:
    def move_file(self) -> None:
        """Move or rename the outline to the place typed (from the
        shop's top, without `.mechdraw.toml`), its `.svg` and the
        assemblies using it following; a bad place is refused."""
        # The place is the file's, not the drawing's: moved from
        # [Drawing] too, unless the outline is locked (`T.ge~4` #q79).
        locked: bool = self.locked or self.tool_values
        if self.path is None or locked or not self.shop_place():
            return
        shop: Path = shop_of(self.path)
        text: str = self.file_field.text().strip().strip("/")
        new: Path = shop / f"{text}{OUTLINE_SUFFIX}"
        if new.resolve() == self.path.resolve():
            return
        problem: str = ""
        if not re.fullmatch(r"[A-Za-z0-9_]+(/[A-Za-z0-9_]+)*", text):
            problem = (
                f"{text!r} is not a place for an outline: names of"
                " letters, digits and _, joined by /."
            )
        else:
            try:
                # Recorded, with the assemblies that follow (#G10).
                old: Path = self.path
                with self.shop_history.action(
                    f"moved {old.name.split('.')[0]} to {text}"
                ) as action:
                    action.touch(
                        old,
                        old.with_suffix(".svg"),
                        new,
                        new.with_suffix(".svg"),
                        *used_by(old, shop),
                    )
                    move_outline(old, new, shop)
            except OSError as error:
                problem = f"Not moved: {error}"
        if problem:
            self.view.message = problem
            self.show_file_field()
            self.show_message()
            return
        self.path = new
        self.saved = new.read_text(encoding="utf-8")
        self.as_loaded = (outline_text(self.drawing), self.saved)
        self.view.message = ""
        self.show_message()
        if self.moved is not None:
            self.moved(new)

    # Method `CADEditor.save()`:
    @override
    def save(self) -> None:
        """Rewrite the file if the outline changed (not mid-drag: the
        view saves again when the mouse button comes up), and its
        diagram beside it (`svg_path()`, #248), written too when
        missing."""
        if (
            self.path is None
            or self.tool_values
            or QApplication.mouseButtons() != Qt.MouseButton.NoButton
        ):
            return

        # A file a newer easycadcam wrote is read, never written over.
        if self.saved and not writable(self.saved):
            self.view.message = NEWER_MESSAGE
            self.show_message()
            return
        text: str = outline_text(self.drawing)
        picture: Path = svg_path(self.path)
        # Only a real change: not the same outline in a newer format
        # (`T.ge~4` #u51).
        as_opened: bool = bool(self.saved) and (
            (text, self.saved) == self.as_loaded
        )
        changed: bool = text != self.saved and not as_opened
        if changed or (self.path.exists() and not picture.exists()):
            # One visit's saves are one entry in the History (#a29).
            with self.shop_history.action(
                f"edited outline {self.path.name.split('.')[0]}",
                key=f"outline {self.path}",
            ) as action:
                action.touch(self.path, picture)
                self.path.write_text(text, encoding="utf-8", newline="\n")
                self.saved = text
                picture.write_text(
                    svg(outline_sheet(self.drawing)),
                    encoding="utf-8",
                    newline="\n",
                )

    # Method `CADEditor.overlap_problem()`:
    def overlap_problem(self) -> str:
        """Say which polygons overlap (`T.sa~6.11` #790), or "".

        Returns:
        * (`str`): The problem, naming the first pair.
        """
        drawing: Drawing = self.view.drawing
        names: list[str] = [polygon.name for polygon in drawing.polygons]
        found: list[tuple[int, int]] = [
            (one, other)
            for one, other in overlaps(drawing.points, drawing.loops())
            if not drawing.nested(names[one], names[other])
        ]
        if not found:
            return self.parent_problem()
        first: str = names[found[0][0]]
        second: str = names[found[0][1]]
        return (
            f"Polygons {first} and {second} overlap: move a corner so"
            " they only touch."
        )

    # Method `CADEditor.parent_problem()`:
    def parent_problem(self) -> str:
        """Say which polygon or circle is not wholly inside its parent
        (`T.sa~6.11` #790, #868), as drawn, or "".

        Returns:
        * (`str`): The problem, naming the first.
        """
        drawing: Drawing = self.view.drawing
        loops: dict[str, list[int]] = dict(
            zip(
                [polygon.name for polygon in drawing.polygons],
                drawing.loops(),
                strict=True,
            )
        )
        circles: dict[str, tuple[tuple[float, float], float]] = {
            circle.name: (
                drawing.points[drawing.names.index(circle.center)],
                circle_radius(drawing, circle, drawing.scale),
            )
            for circle in drawing.circles
        }
        child: str
        parent: str
        for child, parent in drawing.parents().items():
            if parent and not self.inside(child, parent, loops, circles):
                return (
                    f"{child} is not wholly inside its parent {parent}:"
                    " move it in, or choose another parent."
                )
        return ""

    # Method `CADEditor.inside()`:
    def inside(
        self,
        child: str,
        parent: str,
        loops: dict[str, list[int]],
        circles: dict[str, tuple[tuple[float, float], float]],
    ) -> bool:
        """Return whether a polygon or circle lies wholly inside
        another, as drawn, touching allowed (#868).

        Arguments:
        * `child` (`str`): Its name.
        * `parent` (`str`): The other's name.
        * `loops` (`dict[str, list[int]]`): Each polygon's corners.
        * `circles` (`dict[str, tuple[tuple[float, float], float]]`):
          Each circle's center and radius, as drawn.

        Returns:
        * (`bool`): Whether it is inside (True when either is unknown).
        """
        points: list[tuple[float, float]] = self.view.drawing.points
        slack: float = 1e-9
        if child in loops and parent in loops:
            return not poking_out(points, loops[child], loops[parent])
        if child in circles and parent in loops:
            return circle_in_loop(*circles[child], points, loops[parent])
        if child in circles and parent in circles:
            (center, radius), (outer, room) = circles[child], circles[parent]
            return math.dist(center, outer) + radius <= room + slack
        if child in loops and parent in circles:
            outer, room = circles[parent]
            return all(
                math.dist(points[corner], outer) <= room + slack
                for corner in loops[child]
            )
        return True

    # Method `CADEditor.show_message()`:
    @override
    def show_message(self, *_regions: object) -> None:
        """Show the view's last refusal (or nothing) in the mode bar.

        [Undo] and [Redo] are enabled only when there is something to
        undo or redo.
        """
        history: History[Drawing] = self.view.history
        changes: bool = not self.read_only
        self.button_actions["Undo"].setEnabled(changes and bool(history.done))
        self.button_actions["Redo"].setEnabled(
            changes and bool(history.undone)
        )
        # [Revolve] and [Show Dimensions] show the drawing's state (a
        # refusal, an undo).
        self.button_actions["Revolve"].setChecked(self.view.drawing.revolve)
        self.button_actions["Show Dimensions"].setChecked(
            self.view.drawing.show_dimensions
        )
        self.show_vertex_name()
        self.save()
        # A refusal in red; else the armed letter's hint (#214).
        hint: str = ""
        if self.view.armed == "":
            hint = "Click corners to make them sharp"
        elif self.view.armed is not None:
            hint = f"Click corners to fillet them by {self.view.armed}"
        # Crossing edges (#242) and overlapping polygons (#790) are
        # problems too, until undone.
        covered: str = (
            "A hide strip hides a letter (red in the Overview): "
            "move the strip or the letter."
            if self.view.covering()
            else ""
        )
        problem: str = (
            self.view.message
            or (
                "Edges cross (drawn red): move a corner to uncross them."
                if crossings(
                    self.view.drawing.points, self.view.drawing.loops()
                )
                else ""
            )
            or self.overlap_problem()
            or covered
        )
        self.status.say(problem or hint, problem=bool(problem))
        self.show_problems()

    # Method `CADEditor.show_problems()`:
    def show_problems(self) -> None:
        """Show the letters' problems under the table, then what keeps
        the outline from its real sizes (#445, #448), then any edges
        that the default values make cross (#457)."""
        drawing: Drawing = self.view.drawing
        lines: list[str] = list(self.values.letter_lines)
        placed: str = placement_problem(
            drawing.points,
            drawing.dimensions,
            drawing.revolve,
            free=frozenset(
                drawing.names.index(name)
                for cut in drawing.cuts
                for name in cut.vertices
                if name in drawing.names
            ),
        )
        if placed:
            lines.append(placed)
        crossed: list[tuple[Edge, Edge]] = values_cross(
            drawing.points,
            drawing.letters,
            drawing.dimensions,
            drawing.loops(),
        )
        if crossed:
            lines.append(crossing_problem(crossed, drawing.names))
        lines += letter_scope_problems(drawing)
        self.values.problems.setText("\n".join(lines))


# Function `crossing_problem()`:
def crossing_problem(
    crossed: list[tuple[Edge, Edge]], names: list[str]
) -> str:
    """Return the problem shown when the default values make edges
    cross (#457), each edge named by its corners, `V1-V2` (#797).

    Arguments:
    * `crossed` (`list[tuple[Edge, Edge]]`): Each pair of edges that
      cross.
    * `names` (`list[str]`): The corners' names.

    Returns:
    * (`str`): The problem.
    """
    pairs: str = "; ".join(
        f"{names[one[0]]}-{names[one[1]]} and"
        f" {names[other[0]]}-{names[other[1]]}"
        for one, other in crossed
    )
    return (
        f"The default values make edges cross (the edges {pairs}): "
        "change a default, or drag a corner so the template looks "
        "like them."
    )


# Function `file_text()`:
def file_text(path: Path | None) -> str:
    """Return what a file holds ("" for none, or none yet).

    Arguments:
    * `path` (`Path | None`): The file.

    Returns:
    * (`str`): Its text.
    """
    if path is None or not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


# Function `drawing_from()`:
def drawing_from(path: Path) -> Drawing:
    """Read a drawing from an outline file.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`Drawing`): Its drawing.

    Raises:
    * `OutlineError`: When the file cannot be read as an outline.
    * `OSError`: When the file cannot be read at all.
    """
    return drawing_from_text(path.read_text(encoding="utf-8"), str(path))


# Function `drawing_from_text()`:
def drawing_from_text(text: str, source: str = "") -> Drawing:
    """Read a drawing from an outline file's text.

    Arguments:
    * `text` (`str`): The file's text.
    * `source` (`str`): Where it came from, for the messages.

    Returns:
    * (`Drawing`): Its drawing.

    Raises:
    * `OutlineError`: When the text cannot be read as an outline.
    """
    outline: Outline = outline_from_text(text, source)
    return Drawing(
        points=outline.points,
        names=outline.names,
        polygons=outline.polygons,
        circles=outline.circles,
        text_height=outline.text_height,
        turns=outline.turns,
        letters=outline.letters,
        dimensions=outline.dimensions,
        revolve=outline.revolve,
        note_radius=outline.note_radius,
        hides=outline.hides,
        holes=outline.holes,
        cuts=outline.cuts,
        levels=outline.levels,
        revolved=outline.revolved,
        attachments=outline.attachments,
    )
