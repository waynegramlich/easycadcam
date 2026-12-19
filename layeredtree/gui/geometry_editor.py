"""The geometry editor's base (`T.ge~4` #S3): a drawing area with a
grid, zoom and pan, and a window of buttons in tabs.

What every 2D editor shares, whatever it draws: `GeometryView` (the
paper, the grid, the zoom about the pointer, panning by dragging
empty space, fitting) and `GeometryEditor` (its buttons, each one
`QAction` shown on every tab listing it, greyed while the drawing may
not be changed).  An application's editor subclasses both, adding
what it draws and the buttons that draw it, through the hooks named
here (`content_box()`, `place_handles()`, `draw_axes()`,
`quarter_turns()`, `button_does()`, `fill_tab()`).
"""

from __future__ import annotations

import math
import re
import weakref
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

from layeredtree.drawing.anchors import Anchor
from layeredtree.drawing.bindings import (
    Layout,
    Moves,
    layout_of,
    locate,
    moves,
    rider_shift,
)
from layeredtree.drawing.diagram import FONT_STEP, TEXT_FRACTION, Stroke
from layeredtree.drawing.diagram_file import (
    Diagram,
    dark_drawing_path,
    diagram_text,
    drawing_path,
    writable,
)
from layeredtree.drawing.diagram_svg import (
    DASHES,
    MARGIN,
    Mark,
    bounds,
    diagram_svg,
    label_box,
    label_marks,
    marks,
)
from layeredtree.drawing.dimensions import (
    ORIGIN,
    Dimension,
    Edge,
    Solution,
    is_mark,
)
from layeredtree.drawing.geometry import (
    ArcSegment,
    Point,
    XYSegment,
    polygon_middle,
)
from layeredtree.drawing.geometry_file import (
    VERTEX_NAME,
    Circle,
    Geometry,
    Polygon,
)
from layeredtree.drawing.looks import (
    Arrow,
    Label,
    Style,
    next_heads,
    next_line,
)
from layeredtree.drawing.spots import (
    Placed,
    Spot,
    Wanted,
    along,
    around,
    spread,
)
from layeredtree.exposed.exposed import ExposedError
from layeredtree.overrides import override
from layeredtree.packages import require

# pylint: disable=wrong-import-position,wrong-import-order
require("PySide6")
from PySide6.QtCore import (  # noqa: E402
    QEvent,
    QObject,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    Qt,
)
from PySide6.QtGui import (  # noqa: E402
    QAction,
    QBrush,
    QColor,
    QFont,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
    QTransform,
    QWheelEvent,
)
from PySide6.QtSvgWidgets import QSvgWidget  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsScene,
    QGraphicsSceneHoverEvent,
    QGraphicsSceneMouseEvent,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QSizePolicy,
    QStackedWidget,
    QStyleOptionGraphicsItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import kept_tabs  # noqa: E402
from . import hover_text, theme  # noqa: E402
from .flow_layout import FlowLayout, ShownStack  # noqa: E402
from .letters_table import LettersTable  # noqa: E402
from .message_line import MessageLine  # noqa: E402
from .mode_tabs import ModeTabs  # noqa: E402
from .tab_bar import paint_circle  # noqa: E402

if TYPE_CHECKING:
    from .dimension_items import DimensionHandle, DimensionItem

# pylint: enable=wrong-import-position,wrong-import-order

# The circles' and handles' colours.
HANDLE_FILL: str = "#ffd54f"
HANDLE_LINE: str = "#5d4037"

# What a refused change says, read only.
READ_ONLY_MESSAGE: str = "This drawing is read only."

# What a press on a look only mode's picture says (`R.ldr` Tabs).
LOOK_ONLY_MESSAGE: str = (
    "[{mode}] only shows the drawing: another tab changes it."
)

# The colours offered, by name: ink for lines and text, fills paler.
INKS: dict[str, str] = {
    "Black": "#000000",
    "Blue": "#1f5fbf",
    "Red": "#c0392b",
    "Green": "#2e8b57",
    "Orange": "#d68910",
    "Grey": "#7f8c8d",
}
FILLS: dict[str, str] = {
    "None": "",
    "Blue": "#dce8ff",
    "Red": "#f9dcd8",
    "Green": "#d8f0e2",
    "Orange": "#fcecc9",
    "Grey": "#eceff0",
}

# How much [Width +] and [Font +] grow what is chosen, and their
# limits; how far [Italic] leans a label.
GROW: float = 1.25
WIDTH_LIMITS: tuple[float, float] = (0.25, 8.0)
HEIGHT_LIMITS: tuple[float, float] = (0.2, 20.0)
ITALIC: float = 0.2

# A polygon's middle circle's size (pixels), bigger than a corner's.
MIDDLE_PIXELS: float = 13.0

# Room left between two circles on screen, and how many rings out a
# label's circle or a ⊕ may be nudged to keep it (`T.ge~4` #q89).
CIRCLE_GAP: float = 2.0
NUDGE_RINGS: int = 3

# The halo on what is chosen (`T.ge~4` #q91): a band this wide on
# screen each side of its thickest line, in the circles' yellow, this
# opaque (0-255); what is bound to a chosen thing gets a lighter one.
# A chosen label's text is drawn this much thicker, bold.
HALO_PIXELS: float = 12.0
HALO_ALPHA: int = 110
BOUND_ALPHA: int = 45
BOLD: float = 2.0

# The roundings [Rounded] steps through (grid steps), then sharp.
ROUNDINGS: tuple[float, ...] = (0.25, 0.5, 1.0)

# How far [Duplicate] puts a copy from its original (grid steps).
DUPLICATE_SHIFT: Point = (1.0, -1.0)

# A press this near a line (pixels) chooses it.
NEAR_PIXELS: float = 5.0

# The kinds of thing that can be chosen.
# Closed set: a `StrEnum` with `match`/`assert_never()` would let
# mypy catch a missed value; kept as strings since they are also the
# MCP state's words.
POLYGON: str = "polygon"
CIRCLE: str = "circle"
LABEL: str = "label"
ARROW: str = "arrow"

# The handles' kinds: a label's middle, an arrow's ends and its
# middle (`T.ge~4` #q51; corners and edges have the base's circles,
# #m48a).
MIDDLE: str = "middle"
START: str = "start"
END: str = "end"
LINE: str = "line"


# What a button changes: a shape's look, a label or an arrow.
Thing = Style | Label | Arrow


# Screen sizes, in pixels: a corner's circle, the thin lines' width,
# and the least gap between minor grid lines.
SQUARE_PIXELS: float = 9.0
THIN_PIXELS: float = 1.0

# A selected line's width (pixels).
CHOSEN_PIXELS: float = 2.5

# A dimension's end dropped this close to a corner (pixels) moves
# there (#470).
DROP_PIXELS: float = 12.0
GRID_PIXELS: float = 12.0

# Every `MAJOR_EVERY`th grid line is drawn darker.
MAJOR_EVERY: int = 5

# How far one wheel notch (120 eighths of a degree) zooms, and the
# zoom's limits (pixels per drawing step).
ZOOM_PER_NOTCH: float = 1.25
ZOOM_LIMITS: tuple[float, float] = (1e-3, 1e5)


# An edge handle's size, smaller than a corner's circle (#235), and
# the least length on screen of an edge that shows one (pixels).
HANDLE_PIXELS: float = 7.0
HANDLE_EDGE_PIXELS: float = 3.0 * SQUARE_PIXELS

# The corners' names' size, under [Names] (points).
NAME_POINTS: int = 11

# A polygon has at least this many corners.
LEAST_CORNERS: int = 3

# [Font +] and [Font -] stop this many steps from a letter's start
# (#273): 1.25**6 is about 3.8 times.
FONT_STEPS: int = 6

# How many straight pieces draw an angle's arc.
ARC_STEPS: int = 48


# A selected mirrored corner (#478) is `MIRRORED - index` in
# `GeometryView.chosen_points`, below `ORIGIN` and the axes.
MIRRORED: int = -10


# Function `mirror_code()`:
def mirror_code(corner: int) -> int:
    """Return the selection code of a corner's mirror image (#478).

    Arguments:
    * `corner` (`int`): The corner's index.

    Returns:
    * (`int`): Its code in `GeometryView.chosen_points`.
    """
    return MIRRORED - corner


# Function `real_point()`:
def real_point(code: int) -> int:
    """Return the point a selection code stands for: a mirrored
    corner's own corner, else the code itself (#478).

    Arguments:
    * `code` (`int`): A code in `GeometryView.chosen_points`.

    Returns:
    * (`int`): `ORIGIN` or a corner's index.
    """
    return MIRRORED - code if code <= MIRRORED else code


# Function `stroke_box()`:
def stroke_box(strokes: list[Stroke], margin: float) -> QRectF:
    """Return a box around some strokes' paths, grown by a margin.

    Arguments:
    * `strokes` (`list[Stroke]`): The strokes.
    * `margin` (`float`): How far past them (drawing steps).

    Returns:
    * (`QRectF`): The box; empty for no strokes.
    """
    # Each stroke's path box, joined.
    box: QRectF = QRectF()
    stroke: Stroke
    for stroke in strokes:
        box = box.united(stroke_path(stroke).boundingRect())
    if box.isNull():
        return box
    return box.adjusted(-margin, -margin, margin, margin)


# Function `stroke_path()`:
def stroke_path(stroke: Stroke) -> QPainterPath:
    """Return a stroke's segments as a Qt path, each arc in
    `ARC_STEPS` straight pieces.

    Arguments:
    * `stroke` (`Stroke`): Lines and arcs, in drawing steps.

    Returns:
    * (`QPainterPath`): The path, closed when the stroke is.
    """
    # Each segment from where the last one ended (or a jump to it).
    path: QPainterPath = QPainterPath()
    segment: XYSegment
    for segment in stroke.segments:
        if path.isEmpty() or path.currentPosition() != QPointF(*segment.start):
            path.moveTo(*segment.start)
        if isinstance(segment, ArcSegment):
            first: float = math.atan2(
                segment.start[1] - segment.center[1],
                segment.start[0] - segment.center[0],
            )
            step: int
            for step in range(1, ARC_STEPS + 1):
                angle: float = first + segment.sweep * step / ARC_STEPS
                path.lineTo(
                    segment.center[0] + segment.radius * math.cos(angle),
                    segment.center[1] + segment.radius * math.sin(angle),
                )
        else:
            path.lineTo(*segment.end)
    return path


# Function `arrowhead()`:
def arrowhead(start: QPointF, end: QPointF, length: float) -> QPainterPath:
    """Return a closed arrowhead at `end` of the edge from `start`.

    Arguments:
    * `start` (`QPointF`): Where the edge starts.
    * `end` (`QPointF`): Where it ends, the arrow's tip.
    * `length` (`float`): The arrowhead's length, in drawing steps.

    Returns:
    * (`QPainterPath`): The arrowhead (empty for a zero length edge).
    """
    path: QPainterPath = QPainterPath()
    dx: float = end.x() - start.x()
    dy: float = end.y() - start.y()
    edge: float = math.hypot(dx, dy)
    if edge == 0.0:
        return path
    ux: float = dx / edge
    uy: float = dy / edge
    back: QPointF = QPointF(end.x() - ux * length, end.y() - uy * length)
    side: QPointF = QPointF(-uy * length / 3.0, ux * length / 3.0)
    path.moveTo(end)
    path.lineTo(back + side)
    path.lineTo(back - side)
    path.closeSubpath()
    return path


# Function `grid_step()`:
def grid_step(pixels_per_step: float) -> float:
    """Return the finest grid step at least `GRID_PIXELS` apart.

    Steps are 1, 2 or 5 times a power of ten, so they read well.

    Arguments:
    * `pixels_per_step` (`float`): The zoom, in pixels per drawing step.

    Returns:
    * (`float`): The grid step, in drawing steps.
    """
    least: float = GRID_PIXELS / pixels_per_step
    power: float = 10.0 ** math.floor(math.log10(least))
    factor: float
    for factor in (1.0, 2.0, 5.0, 10.0):
        if factor * power >= least * (1.0 - 1e-9):
            return factor * power
    return 10.0 * power  # pragma: no cover (the loop always returns)


# Function `snap()`:
def snap(point: QPointF, step: float) -> QPointF:
    """Return `point` moved to the nearest grid crossing.

    Arguments:
    * `point` (`QPointF`): The point, in drawing steps.
    * `step` (`float`): The grid step.

    Returns:
    * (`QPointF`): The snapped point.
    """
    return QPointF(
        round(point.x() / step) * step, round(point.y() / step) * step
    )


# Class `History`:
@dataclass(slots=True)
class History[T]:
    """The drawing before each change, for undo and redo.

    Attributes (alphabetized):
    * `done` (`list[T]`):
      The drawing before each change done, the latest last.
    * `undone` (`list[T]`):
      The drawing before each change undone, the latest last.

    Constructor:
    * `History()`
    """

    # Remaining attributes (alphabetized):
    done: list[T] = field(init=False, default_factory=list)
    undone: list[T] = field(init=False, default_factory=list)

    # Method `History.remember()`:
    def remember(self, before: T) -> None:
        """Keep the drawing from before a change; nothing to redo now.

        Arguments:
        * `before` (`T`): The drawing.
        """
        self.done.append(before)
        self.undone.clear()

    # Method `History.undo()`:
    def undo(self, now: T) -> T | None:
        """Return the drawing before the last change (`None`: none).

        Arguments:
        * `now` (`T`): The drawing now, kept for redo.

        Returns:
        * (`T | None`): The drawing to show.
        """
        if not self.done:
            return None
        self.undone.append(now)
        return self.done.pop()

    # Method `History.redo()`:
    def redo(self, now: T) -> T | None:
        """Return the drawing after the last undone change.

        Arguments:
        * `now` (`T`): The drawing now, kept for undo.

        Returns:
        * (`T | None`):
          The drawing to show (`None`: nothing to redo).
        """
        if not self.undone:
            return None
        self.done.append(now)
        return self.undone.pop()


# Class `GeometryView`:
# A view keeps its zoom, pan, grid, read only and selection states
# together, and the hooks every editor's view fills in.
# pylint: disable-next=too-many-instance-attributes,too-many-public-methods
class GeometryView(QGraphicsView):
    """A drawing area: Y up, a grid, zoomed about the pointer by the
    wheel, panned by dragging empty space.

    Attributes:
    * `grid_shown` (`bool`): Whether the grid is drawn.
    * `message` (`str`): The last refusal, for the status line.
    * `pixel_scale` (`float`): The visible view's size over the one
      a tutorial was recorded in (1 but in a replay); `zoom()` is
      divided by it, so that every pixel tolerance, the grid and
      recorded zooms act as they did when recorded.
    * `glide_ms` (`int`): How long a replayed drag takes, so that it
      is seen (a shown tutorial); 0 for at once.
    * `read_only` (`bool`): True while nothing may be changed;
      presses still choose, and the view still pans.
    * `read_only_message` (`str`): What a refused change says.
    * `snap_on` (`bool`): Whether drags snap to the grid.
    * `step_held` (`float`): The grid step a replayed gesture snaps to,
      as recorded, whatever the zoom (`T.ge~4` #u38m); 0: the zoom's.
    * `chosen_points` (`list[int]`): The selected corners, latest
      last (`T.ge~4` #m48f).
    * `chosen_edges` (`list[Edge]`): The selected edges, latest last.
    * `dragged` (`int`): The corner being dragged, or -1.
    * `lit` (`int`): The corner under the pointer, or -1.
    * `moving` (`QGraphicsItem | None`): The circle whose own move is
      moving its corner, which placing leaves be.
    * `placing` (`bool`): True while circles are put on their corners
      (their moves then move no corner).
    * `names_shown` (`bool`): Whether the corners' names are written
      beside them, [Names] (#796).
    * `pan_from` (`QPoint | None`):
      Where the pointer was, while empty space is dragged.

    The drawing and its looks (`T.ge~4` #S7, from the diagram editor):
    * `drawing` (`Geometry`): The drawing shown.
    * `geometry_history` (`History[Geometry]`): Copies for undo and
      redo (a subclass may keep its own, `remember_before()`).
    * `item` (`LooksItem`): What paints its looks (`look_marks()`).
    * `look_handles` (`list[LookHandle]`): The labels' and arrows'
      points.
    * `corner_circles` (`list[CornerCircle]`): The corners' circles.
    * `edge_handles` (`list[EdgeHandle]`): The edges' handles.
    * `middle_circles` (`list[MiddleCircle]`): Each polygon's circle
      that moves it (#m64, #m68).
    * `middles_shown` (`bool`): Whether they are shown, [Middles].
    * `chosen` (`tuple[str, int] | None`): What is chosen: its kind
      (`POLYGON`, `CIRCLE`, `LABEL`, `ARROW`) and index; the latest
      when several are.
    * `also` (`list[tuple[str, int]]`): The others chosen with it, a
      click each (`T.ge~4` #m52, #m80).
    * `letting_go` (`tuple[str, int] | None`): What a press found
      already chosen: let go at the release, unless it was dragged
      (#m80).
    * `drag_from` (`QPointF | None`): Where a drag of what is chosen
      began, while dragging.
    * `drag_moved` (`Point`): How far that drag has moved it so far.
    * `dragging` (`bool`): Whether a drag has changed anything yet
      (remembered for undo once).
    * `changed` (`Callable[[], None]`): Called after every change (the
      editor saves).

    * `keys_taken` (`bool`): Whether the view takes keys (a class
      attribute; `T.ge~4` #m54).
    * `looks_chosen` (`bool`): Whether a press chooses labels and
      arrows (a class attribute; the CAD view's are only drawn,
      `T.ge~4` #s06, #m76).

    The dimensions (`T.ge~4` #S6, `dimension_items.make_dimensions()`):
    * `chosen_dimensions` (`list[int]`): The selected dimensions.
    * `circles` (`list[DimensionHandle]`): Each dimension's middle
      circle.
    * `lit_letter` (`str`): The letter whose row is pointed at, its
      dimensions drawn lit; "" for none.
    * `marks_shown` (`bool`): Whether marks are shown, [Show Marks].
    * `measures` (`list[DimensionItem]`): Each dimension's item.
    * `solution` (`Solution`): The last solve (its `extra`
      dimensions drawn red).
    * `tips` (`list[DimensionHandle]`): The dimensions' end circles.
    * `trouble` (`dict[int, str]`): The fillets too big for their
      corners, by corner, drawn red.
    """

    keys_taken: ClassVar[bool] = True
    looks_chosen: ClassVar[bool] = True

    # Method `GeometryView.__init__()`:
    # One statement per documented attribute, each set here (R0915).
    def __init__(  # pylint: disable=too-many-statements
        self,
        drawing: Geometry | None = None,
        read_only_message: str = READ_ONLY_MESSAGE,
    ) -> None:
        """Make the view, Y up: of a drawing, fitted to it, with its
        circles and handles; or, with none, of the drawing a subclass
        set as `drawing` before, which makes its own (`T.ge~4` #S7).

        Arguments:
        * `drawing` (`Geometry | None`): The drawing.
        * `read_only_message` (`str`): What a refused change says.
        """
        if drawing is not None:
            self.drawing: Geometry = drawing
        super().__init__()
        self.grid_shown: bool = True
        self.message: str = ""
        self.pixel_scale: float = 1.0
        self.glide_ms: int = 0
        self.read_only: bool = False
        self.read_only_message: str = read_only_message
        self.snap_on: bool = True
        self.step_held: float = 0.0
        self.chosen_points: list[int] = []
        self.chosen_edges: list[Edge] = []
        self.dragged: int = -1
        self.lit: int = -1
        self.moving: QGraphicsItem | None = None
        self.placing: bool = False
        self.names_shown: bool = False
        self.chosen_dimensions: list[int] = []
        self.circles: list[DimensionHandle] = []
        self.lit_letter: str = ""
        self.marks_shown: bool = False
        self.measures: list[DimensionItem] = []
        self.solution: Solution = Solution()
        self.tips: list[DimensionHandle] = []
        self.trouble: dict[int, str] = {}

        # No spatial index: a deletion changes the boxes of the items
        # it removes, so an index loses them and keeps a dangling
        # pointer (a segmentation fault after a drag).  A drawing has
        # only a few dozen items.
        scene: QGraphicsScene = QGraphicsScene(self)
        scene.setSceneRect(QRectF(-1e6, -1e6, 2e6, 2e6))
        scene.setItemIndexMethod(QGraphicsScene.ItemIndexMethod.NoIndex)
        self.setScene(scene)

        # Panned by hand (`pan_from`), so the pointer stays an arrow
        # for aiming; a closed hand only while panning.
        self.pan_from: QPoint | None = None
        self.set_up_view()

        # The drawing's looks, labels and arrows (`T.ge~4` #S7).
        self.geometry_history: History[Geometry] = History()
        self.item: LooksItem = LooksItem(self)
        scene.addItem(self.item)
        self.look_handles: list[LookHandle] = []
        self.corner_circles: list[CornerCircle] = []
        self.edge_handles: list[EdgeHandle] = []
        self.middle_circles: list[MiddleCircle] = []
        self.middles_shown: bool = True
        self.chosen: tuple[str, int] | None = None
        self.also: list[tuple[str, int]] = []
        self.letting_go: tuple[str, int] | None = None
        self.drag_from: QPointF | None = None
        self.drag_moved: Point = (0.0, 0.0)
        self.dragging: bool = False
        self.changed: Callable[[], None] = self.update
        if drawing is not None:
            self.make_handles()
            self.resize(800, 600)
            self.fit()

    # Method `GeometryView.set_up_view()`:
    def set_up_view(self) -> None:
        """Make Y point up and hide the scroll bars (empty space is
        dragged to pan).  Zooming keeps the point under the pointer
        itself (`wheelEvent()`): Qt's `AnchorUnderMouse` asks where the
        cursor is on the screen, which Wayland does not tell."""
        self.turn_view()
        anchor: QGraphicsView.ViewportAnchor = (
            QGraphicsView.ViewportAnchor.NoAnchor
        )
        self.setTransformationAnchor(anchor)
        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Method `GeometryView.quarter_turns()`:
    def quarter_turns(self) -> int:
        """Return how many quarter turns clockwise the drawing is
        shown (none here; a subclass may keep its own).

        Returns:
        * (`int`): 0 to 3.
        """
        return 0

    # Method `GeometryView.turn_view()`:
    def turn_view(self) -> None:
        """Show the drawing turned its `quarter_turns()` clockwise, Y
        up, at the zoom it has now."""
        zoom: float = self.zoom()
        turned: QTransform = QTransform()
        turned.scale(zoom, -zoom)
        # With Y flipped, a negative angle turns clockwise on screen.
        turned.rotate(-90.0 * (self.quarter_turns() % 4))
        self.setTransform(turned)

    # Method `GeometryView.zoom()`:
    def zoom(self) -> float:
        """Return the zoom, in pixels per drawing step, as a view of
        the recorded size would have it in a replay (`pixel_scale`)."""
        # A quarter turn moves the scale off the diagonal.
        shown: float = math.hypot(
            self.transform().m11(), self.transform().m12()
        )
        return shown / self.pixel_scale

    # Method `GeometryView.step()`:
    def step(self) -> float:
        """Return the grid step at the current zoom, or the one a
        replayed gesture holds (`T.ge~4` #u38m)."""
        return self.step_held or grid_step(self.zoom())

    # Method `GeometryView.content_box()`:
    def content_box(self) -> QRectF:
        """Return what `fit()` shows: everything in the scene's items
        and the origin (a subclass may say otherwise).

        Returns:
        * (`QRectF`): The box, in drawing steps.
        """
        return (
            self.scene()
            .itemsBoundingRect()
            .united(QRectF(-1.0, -1.0, 2.0, 2.0))
        )

    # Method `GeometryView.place_handles()`:
    def place_handles(self) -> None:
        """Put each circle and handle on its point."""
        circle: CornerCircle
        for circle in self.corner_circles:
            circle.place()
        edge: EdgeHandle
        for edge in self.edge_handles:
            edge.place()
        handle: LookHandle
        for handle in self.look_handles:
            x: float
            y: float
            x, y = self.handle_spot(handle)
            handle.setPos(QPointF(x, y))
        self.place_middles()
        for dimension in [*self.circles, *self.tips]:
            dimension.place()
        self.spread_circles()

    # Method `GeometryView.handle_spot()`:
    def handle_spot(self, handle: LookHandle) -> Point:
        """Return where a handle's circle prefers to be: on its point,
        but a label's left of its text, clear of it, in the middle of
        its line (`T.ge~4` #q90).

        Arguments:
        * `handle` (`LookHandle`): The handle.

        Returns:
        * (`Point`): The spot, in the drawing's units.
        """
        if handle.kind != MIDDLE:
            return self.handle_point(handle)
        label: Label = self.drawing.labels[handle.index]
        low: Point
        low, _ = label_box(label)
        room: float = (SQUARE_PIXELS / 2.0 + CIRCLE_GAP) / max(
            self.zoom(), 1e-9
        )
        return low[0] - room, label.at[1]

    # Method `GeometryView.fixed_circles()`:
    def fixed_circles(self) -> list[QGraphicsEllipseItem]:
        """Return the circles that stand exactly on their points and are
        never nudged: corners, arrows' ends, dimensions' circles.

        Returns:
        * (`list[QGraphicsEllipseItem]`): Them.
        """
        return [
            *self.corner_circles,
            *(
                handle
                for handle in self.look_handles
                if handle.kind in (START, END)
            ),
            *self.circles,
            *self.tips,
        ]

    # Method `GeometryView.nudged_circles()`:
    def nudged_circles(self) -> list[QGraphicsEllipseItem]:
        """Return the circles that may be nudged off others, the first
        keeping its spot the most: edges' middles, arrows' middles,
        labels', the ⊕ last (`T.ge~4` #q89).

        Returns:
        * (`list[QGraphicsEllipseItem]`): Them.
        """
        return [
            *self.edge_handles,
            *(handle for handle in self.look_handles if handle.kind == LINE),
            *(handle for handle in self.look_handles if handle.kind == MIDDLE),
            *self.middle_circles,
        ]

    # Method `GeometryView.spread_circles()`:
    def spread_circles(self) -> None:
        """Nudge the circles that may move so that none lies on another
        (`T.ge~4` #q89), after every change and zoom: each takes its
        first spot clear of the fixed ones and those before it
        (`spots.spread()`)."""
        screen: QTransform = self.viewportTransform()

        # Function `spot_of()`:
        def spot_of(item: QGraphicsEllipseItem) -> Spot:
            """Return where a circle is on screen."""
            at: QPointF = screen.map(item.pos())
            return at.x(), at.y()

        # Function `radius_of()`:
        def radius_of(item: QGraphicsEllipseItem) -> float:
            """Return a circle's radius on screen."""
            return item.rect().width() / 2.0 * item.scale()

        fixed: list[Placed] = [
            Placed(spot_of(item), radius_of(item))
            for item in self.fixed_circles()
            if item.isVisible()
        ]
        nudged: list[QGraphicsEllipseItem] = [
            item for item in self.nudged_circles() if item.isVisible()
        ]
        wanted: list[Wanted] = [
            Wanted(
                self.nudge_choices(item, spot_of(item), radius_of(item)),
                radius_of(item),
            )
            for item in nudged
        ]
        back: QTransform = screen.inverted()[0]
        item: QGraphicsEllipseItem
        spot: Spot
        for item, spot in zip(
            nudged, spread(fixed, wanted, CIRCLE_GAP), strict=True
        ):
            at: QPointF = back.map(QPointF(*spot))
            if at != item.pos():
                item.setPos(at)

    # Method `GeometryView.nudge_choices()`:
    def nudge_choices(
        self, item: QGraphicsEllipseItem, at: Spot, radius: float
    ) -> tuple[Spot, ...]:
        """Return the spots a circle may take, its own first: an edge's
        or an arrow's middle along its line, clear of its ends; any
        other in rings around its spot.

        Arguments:
        * `item` (`QGraphicsEllipseItem`): The circle.
        * `at` (`Spot`): Its spot, on screen.
        * `radius` (`float`): Its radius, on screen.

        Returns:
        * (`tuple[Spot, ...]`): The spots, on screen.
        """
        step: float = 2.0 * radius + CIRCLE_GAP
        end: QPointF | None = None
        if isinstance(item, EdgeHandle):
            end = item.from_corner(
                QPointF(*self.shown_drawing().points[item.end])
            )
        elif isinstance(item, LookHandle) and item.kind == LINE:
            end = QPointF(*self.drawing.arrows[item.index].end)
        if end is None:
            return around(at, step, NUDGE_RINGS)
        far: QPointF = self.viewportTransform().map(end)
        reach: float = (
            math.dist(at, (far.x(), far.y()))
            - SQUARE_PIXELS / 2.0
            - radius
            - CIRCLE_GAP
        )
        return along(at, (far.x(), far.y()), step, reach)

    # Method `GeometryView.place_middles()`:
    def place_middles(self) -> None:
        """Put each polygon's ⊕ well inside it, shown with
        [Middles]."""
        middle: MiddleCircle
        loops: list[list[int]] = self.drawing.loops()
        for middle in self.middle_circles:
            middle.setVisible(self.middles_shown)
            if middle.index < len(loops):
                x: float
                y: float
                x, y = polygon_middle(
                    [self.drawing.points[at] for at in loops[middle.index]]
                )
                middle.setPos(QPointF(x, y))

    # Method `GeometryView.toggle_middles()`:
    def toggle_middles(self) -> None:
        """[Middles] (`T.ge~4` #m64): show each polygon's middle circle,
        or hide them."""
        self.middles_shown = not self.middles_shown
        self.place_handles()

    # Method `GeometryView.shown_drawing()`:
    def shown_drawing(self) -> Geometry:
        """Return the drawing shown.

        Returns:
        * (`Geometry`): `drawing`.
        """
        return self.drawing

    # Method `GeometryView.remember_before()`:
    def remember_before(self, before: Geometry) -> None:
        """Keep the drawing as it was before a change, for undo.

        Arguments:
        * `before` (`Geometry`): Its snapshot.
        """
        self.geometry_history.remember(before)
        self.message = ""

    # Method `GeometryView.look_marks()`:
    def look_marks(self) -> list[Mark]:
        """Return the marks `item` paints: the whole diagram here (a
        view drawing its shapes itself keeps only its labels and
        arrows).

        Returns:
        * (`list[Mark]`): The marks.
        """
        return marks(self.drawing)

    # Method `GeometryView.make_handles()`:
    def make_handles(self) -> None:
        """Put a circle on every corner, a handle on every edge, label
        and arrow end, in place of any there were."""
        item: QGraphicsItem
        for item in [
            *self.look_handles,
            *self.corner_circles,
            *self.edge_handles,
            *self.middle_circles,
        ]:
            self.scene().removeItem(item)
        self.corner_circles = [
            CornerCircle(self, index)
            for index in range(len(self.drawing.points))
        ]
        self.edge_handles = [
            EdgeHandle(self, edge) for edge in self.drawing.edges()
        ]
        self.look_handles = [
            *(
                LookHandle(self, MIDDLE, index)
                for index in range(len(self.drawing.labels))
            ),
            *(
                LookHandle(self, kind, index)
                for index in range(len(self.drawing.arrows))
                for kind in (START, END, LINE)
            ),
        ]
        self.middle_circles = [
            MiddleCircle(self, index)
            for index in range(len(self.drawing.loops()))
        ]
        for item in [
            *self.middle_circles,
            *self.edge_handles,
            *self.corner_circles,
            *self.look_handles,
        ]:
            self.scene().addItem(item)

        # The dimensions' items and circles (`T.ge~4` #m58, `T.t~5`
        # #q18); imported here, as they import this module.
        from .dimension_items import (  # pylint: disable=import-outside-toplevel
            make_dimensions,
        )

        make_dimensions(self)
        self.place_handles()
        self.show_read_only()

    # Method `GeometryView.handle_point()`:
    def handle_point(self, handle: LookHandle) -> Point:
        """Return where a handle's point is.

        Arguments:
        * `handle` (`LookHandle`): The handle.

        Returns:
        * (`Point`): Its point, in grid steps.
        """
        match handle.kind:
            case "middle":
                return self.drawing.labels[handle.index].at
            case "start":
                return self.drawing.arrows[handle.index].start
            case "line":
                arrow: Arrow = self.drawing.arrows[handle.index]
                return (
                    (arrow.start[0] + arrow.end[0]) / 2.0,
                    (arrow.start[1] + arrow.end[1]) / 2.0,
                )
            case _:
                return self.drawing.arrows[handle.index].end

    # Method `GeometryView.refused()`:
    def refused(self) -> bool:
        """Return whether a change is refused (read only), saying why.

        Returns:
        * (`bool`): Whether it is.
        """
        if self.read_only:
            self.message = self.read_only_message
            self.changed()
            return True
        return False

    # Method `GeometryView.remember()`:
    def remember(self) -> None:
        """Keep the drawing as it is now, before a change."""
        self.remember_before(self.drawing.snapshot())

    # Method `GeometryView.refresh()`:
    def refresh(self, *, handles: bool = False) -> None:
        """Show a change, and tell the editor.

        Arguments:
        * `handles` (`bool`): Whether points were added or removed.
        """
        if handles:
            self.make_handles()
        else:
            self.place_handles()
        self.item.refresh()
        self.viewport().update()
        self.changed()

    # Method `GeometryView.undo()`:
    def undo(self) -> None:
        """[Undo]: the diagram before the last change."""
        before: Geometry | None = self.geometry_history.undo(
            self.drawing.snapshot()
        )
        if before is not None:
            self.drawing.restore(before)
            self.chosen = None
            self.also = []
            self.refresh(handles=True)

    # Method `GeometryView.redo()`:
    def redo(self) -> None:
        """[Redo]: the diagram after the last undone change."""
        after: Geometry | None = self.geometry_history.redo(
            self.drawing.snapshot()
        )
        if after is not None:
            self.drawing.restore(after)
            self.chosen = None
            self.also = []
            self.refresh(handles=True)

    # Method `GeometryView.middle()`:
    def middle(self) -> Point:
        """Return the middle of what is shown, on the grid.

        Returns:
        * (`Point`): The point, in grid steps.
        """
        center: QPointF = self.mapToScene(self.viewport().rect().center())
        snapped: QPointF = snap(center, 1.0)
        return snapped.x(), snapped.y()

    # Method `GeometryView.new_box()`:
    def new_box(self) -> None:
        """[New Box]: a 4 by 2 box in the middle of the view, chosen."""
        if self.refused():
            return
        self.remember()
        x: float
        y: float
        x, y = self.middle()
        names: list[str] = []
        for corner in ((-2.0, -1.0), (2.0, -1.0), (2.0, 1.0), (-2.0, 1.0)):
            self.drawing.points.append((x + corner[0], y + corner[1]))
            self.drawing.names.append(self.drawing.new_name())
            names.append(self.drawing.names[-1])
        self.drawing.polygons.append(
            Polygon(self.drawing.new_polygon_name(), names)
        )
        self.chosen = (POLYGON, len(self.drawing.polygons) - 1)
        self.also = []
        self.refresh(handles=True)

    # Method `GeometryView.new_circle()`:
    def new_circle(self) -> None:
        """[New Circle]: a circle 2 across in the middle, chosen."""
        if self.refused():
            return
        self.remember()
        self.drawing.points.append(self.middle())
        self.drawing.names.append(self.drawing.new_name())
        self.drawing.circles.append(
            Circle(self.drawing.new_circle_name(), self.drawing.names[-1], "2")
        )
        self.chosen = (CIRCLE, len(self.drawing.circles) - 1)
        self.also = []
        self.refresh(handles=True)

    # Method `GeometryView.new_label()`:
    def new_label(self, text: str) -> None:
        """[New Label]: a label in the chosen box or circle, written in
        it (`T.ge~4` #m51), else in the middle of the view; chosen.

        Arguments:
        * `text` (`str`): What it says ("Label" when blank).
        """
        if self.refused():
            return
        self.remember()
        # In the chosen box or circle, if any (`T.ge~4` #m51).
        at: Point = self.middle()
        inside: str = ""
        if self.chosen is not None and self.chosen[0] in (POLYGON, CIRCLE):
            inside = self.shape_name(*self.chosen)
            at = self.shape_middle(*self.chosen)
        self.drawing.labels.append(
            Label(text.strip() or "Label", at, inside=inside)
        )
        self.drawing.fill_names()  # Its name, at once (`T.ge~4` #u43a).
        self.chosen = (LABEL, len(self.drawing.labels) - 1)
        self.also = []
        self.refresh(handles=True)

    # Method `GeometryView.shape_middle()`:
    def shape_middle(self, kind: str, index: int) -> Point:
        """Return a polygon's middle (`polygon_middle()`) or a circle's
        center.

        Arguments:
        * `kind` (`str`): `POLYGON` or `CIRCLE`.
        * `index` (`int`): Which one.

        Returns:
        * (`Point`): The point.
        """
        if kind == POLYGON:
            return polygon_middle(
                [self.drawing.points[at] for at in self.drawing.loops()[index]]
            )
        circle: Circle = self.drawing.circles[index]
        return self.drawing.points[self.drawing.names.index(circle.center)]

    # Method `GeometryView.new_arrow()`:
    def new_arrow(self) -> None:
        """[New Arrow]: an arrow 4 long, pointing right, chosen."""
        if self.refused():
            return
        self.remember()
        x: float
        y: float
        x, y = self.middle()
        self.drawing.arrows.append(Arrow((x - 2.0, y), (x + 2.0, y)))
        self.drawing.fill_names()  # Its name, at once (`T.ge~4` #u43a).
        self.chosen = (ARROW, len(self.drawing.arrows) - 1)
        self.also = []
        self.refresh(handles=True)

    # Method `GeometryView.delete_chosen()`:
    def delete_chosen(self) -> None:
        """[Delete]: take away all that is chosen, and any corners left
        used by nothing."""
        if self.chosen is None:
            self.message = "Choose something to delete."
            self.changed()
            return
        if self.refused():
            return
        self.remember()
        # The last first, so that the indices still to go stay good.
        kind: str
        index: int
        for kind, index in sorted(self.everything_chosen(), reverse=True):
            match kind:
                case "polygon":
                    gone: Polygon | Circle = self.drawing.polygons.pop(index)
                    self.drawing.drop_shape(gone.name, gone.on)
                case "circle":
                    gone = self.drawing.circles.pop(index)
                    self.drawing.drop_shape(gone.name, gone.on)
                case "label":
                    self.drawing.labels.pop(index)
                case _:
                    self.drawing.arrows.pop(index)
        self.prune_corners()
        self.chosen = None
        self.also = []
        self.refresh(handles=True)

    # Method `GeometryView.prune_corners()`:
    def prune_corners(self) -> None:
        """Take away the corners no polygon or circle uses."""
        used: set[str] = {
            name
            for polygon in self.drawing.polygons
            for name in polygon.vertices
        } | {circle.center for circle in self.drawing.circles}
        kept: list[tuple[str, Point]] = [
            (name, point)
            for name, point in zip(
                self.drawing.names, self.drawing.points, strict=True
            )
            if name in used
        ]
        gone: str
        for gone in set(self.drawing.names) - used:
            self.drawing.change_anchors(gone, "")
        self.drawing.names[:] = [name for name, _ in kept]
        self.drawing.points[:] = [point for _, point in kept]

    # Method `GeometryView.thing_path()`:
    def thing_path(self, thing: tuple[str, int]) -> QPainterPath:
        """Return the outline of one thing, for its highlight.

        Arguments:
        * `thing` (`tuple[str, int]`): Its kind and index.

        Returns:
        * (`QPainterPath`): Its outline.
        """
        kind: str
        index: int
        kind, index = thing
        path: QPainterPath = QPainterPath()
        match kind:
            case "polygon":
                loop: list[int] = self.drawing.loops()[index]
                path.addPolygon(
                    QPolygonF(
                        [QPointF(*self.drawing.points[at]) for at in loop]
                    )
                )
                path.closeSubpath()
            case "circle":
                circle: Circle = self.drawing.circles[index]
                center: Point = self.drawing.points[
                    self.drawing.names.index(circle.center)
                ]
                radius: float = self.circle_radius(circle)
                path.addEllipse(QPointF(*center), radius, radius)
            case "label":
                low: Point
                high: Point
                low, high = label_box(self.drawing.labels[index])
                path.addRect(
                    QRectF(QPointF(*low), QPointF(*high)).normalized()
                )
            case _:
                arrow: Arrow = self.drawing.arrows[index]
                path.moveTo(QPointF(*arrow.start))
                path.lineTo(QPointF(*arrow.end))
        return path

    # Method `GeometryView.chosen_path()`:
    def chosen_path(self) -> QPainterPath | None:
        """Return the outline of all that is chosen, for its highlight.

        Returns:
        * (`QPainterPath | None`): It; `None` when nothing is.
        """
        if self.chosen is None:
            return None
        path: QPainterPath = QPainterPath()
        path.setFillRule(Qt.FillRule.WindingFill)
        thing: tuple[str, int]
        for thing in self.everything_chosen():
            path.addPath(self.thing_path(thing))
        return path

    # Method `GeometryView.bound_path()`:
    def bound_path(self) -> QPainterPath | None:
        """Return the outline of what is bound to what is chosen and
        moves with it, not chosen itself (`T.ge~4` #q91): the shapes
        standing on a chosen one, and the labels and arrows riding on
        what moves (a view with riders of its own adds them,
        `rider_paths()`).

        Returns:
        * (`QPainterPath | None`): It; `None` when nothing is.
        """
        chosen: list[tuple[str, int]] = self.everything_chosen()
        shapes: set[str] = {
            self.shape_name(kind, index)
            for kind, index in chosen
            if kind in (POLYGON, CIRCLE)
        }
        moved: Moves = moves(
            self.shape_layout(), shapes, self.chosen_corner_names()
        )
        path: QPainterPath = QPainterPath()
        path.setFillRule(Qt.FillRule.WindingFill)
        kind: str
        names: list[str]
        for kind, names in (
            (POLYGON, [polygon.name for polygon in self.drawing.polygons]),
            (CIRCLE, [circle.name for circle in self.drawing.circles]),
        ):
            index: int
            name: str
            for index, name in enumerate(names):
                if name in moved.whole - shapes:
                    path.addPath(self.thing_path((kind, index)))
        each: QPainterPath
        for each in self.rider_paths(moved):
            path.addPath(each)
        return None if path.isEmpty() else path

    # Method `GeometryView.rider_paths()`:
    def rider_paths(self, moved: Moves) -> list[QPainterPath]:
        """Return the outlines of the labels and arrows that ride with
        what moves, not chosen themselves.

        Arguments:
        * `moved` (`Moves`): What moves with what is chosen.

        Returns:
        * (`list[QPainterPath]`): Their outlines.
        """
        chosen: list[tuple[str, int]] = self.everything_chosen()
        found: list[QPainterPath] = []
        index: int
        label: Label
        for index, label in enumerate(self.drawing.labels):
            if (LABEL, index) not in chosen and rides(label.inside, moved):
                found.append(self.thing_path((LABEL, index)))
        arrow: Arrow
        for index, arrow in enumerate(self.drawing.arrows):
            if (ARROW, index) not in chosen and (
                rides(arrow.start_on, moved) or rides(arrow.end_on, moved)
            ):
                found.append(self.thing_path((ARROW, index)))
        return found

    # Method `GeometryView.thing_at()`:
    def thing_at(self, point: Point) -> tuple[str, int] | None:
        """Return what a press at a point chooses: an arrow or label
        first (they lie on top), then the last shape drawn there.

        Arguments:
        * `point` (`Point`): The press, in grid steps.

        Returns:
        * (`tuple[str, int] | None`): Its kind and index; `None`.
        """
        near: float = NEAR_PIXELS / max(self.zoom(), 1e-12)
        index: int
        arrows: list[Arrow] = self.drawing.arrows if self.looks_chosen else []
        labels: list[Label] = self.drawing.labels if self.looks_chosen else []
        for index, arrow in enumerate(arrows):
            if distance_to(point, arrow.start, arrow.end) <= near:
                return ARROW, index
        for index, label in enumerate(labels):
            low: Point
            high: Point
            low, high = label_box(label)
            if low[0] <= point[0] <= high[0] and low[1] <= point[1] <= high[1]:
                return LABEL, index
        for index in reversed(range(len(self.drawing.circles))):
            circle: Circle = self.drawing.circles[index]
            center: Point = self.drawing.points[
                self.drawing.names.index(circle.center)
            ]
            if math.dist(center, point) <= self.circle_radius(circle):
                return CIRCLE, index
        loops: list[list[int]] = self.drawing.loops()
        for index in reversed(range(len(loops))):
            shape: QPolygonF = QPolygonF(
                [QPointF(*self.drawing.points[at]) for at in loops[index]]
            )
            if shape.containsPoint(QPointF(*point), Qt.FillRule.OddEvenFill):
                return POLYGON, index
        return None

    # Method `GeometryView.choose()`:
    def choose(
        self, thing: tuple[str, int] | None, *, add: bool = False
    ) -> None:
        """Choose something (`None`: nothing); with `add` (every click
        on a thing, `T.ge~4` #m52, #m80), add it to what is chosen, or
        take it away when it was.

        Arguments:
        * `thing` (`tuple[str, int] | None`): Its kind and index.
        * `add` (`bool`): Whether to keep what was chosen.
        """
        if not add or thing is None:
            self.also = []
            self.chosen = thing
        elif thing in self.everything_chosen():
            rest: list[tuple[str, int]] = [
                each for each in self.everything_chosen() if each != thing
            ]
            self.chosen = rest[-1] if rest else None
            self.also = rest[:-1]
        else:
            if self.chosen is not None:
                self.also.append(self.chosen)
            self.chosen = thing
        self.item.refresh()
        self.viewport().update()
        self.changed()

    # Method `GeometryView.everything_chosen()`:
    def everything_chosen(self) -> list[tuple[str, int]]:
        """Return all that is chosen, the latest last.

        Returns:
        * (`list[tuple[str, int]]`): Each one's kind and index.
        """
        return [*self.also, *([] if self.chosen is None else [self.chosen])]

    # Method `GeometryView.bind_reach()`:
    def bind_reach(self) -> float:
        """Return how near counts as on a corner or an edge: a few
        pixels on the screen, whatever the zoom (`T.ge~4` #q96).

        Returns:
        * (`float`): The reach, in the drawing's units.
        """
        return REACH_PIXELS / max(self.zoom(), 1e-9)

    # Method `GeometryView.shape_layout()`:
    def shape_layout(self) -> Layout:
        """Return the drawing's shapes, for finding places and what
        moves (`bindings`), each circle's radius as drawn
        (`circle_radius()`).

        Returns:
        * (`Layout`): The layout.
        """
        return layout_of(
            self.drawing,
            radius=self.circle_radius,
            parents=self.drawing.parents(),
        )

    # Method `GeometryView.circle_radius()`:
    def circle_radius(self, circle: Circle) -> float:
        """Return a circle's radius as drawn: half its diameter, a
        number here (a view whose diameters are formulas computes it,
        `T.ge~4` #S15).

        Arguments:
        * `circle` (`Circle`): The circle.

        Returns:
        * (`float`): Its radius, in the drawing's units.
        """
        return float(circle.diameter) / 2.0

    # Method `GeometryView.chosen_corner_names()`:
    def chosen_corner_names(self) -> set[str]:
        """Return the corners chosen, and the chosen edges' (`T.ge~4`
        #s01: a drag moves them with everything else chosen).

        Returns:
        * (`set[str]`): Their names.
        """
        names: list[str] = self.drawing.names
        found: set[str] = {
            names[at] for at in self.chosen_points if 0 <= at < len(names)
        }
        edge: Edge
        for edge in self.chosen_edges:
            found |= {names[at] for at in edge if 0 <= at < len(names)}
        return found

    # Method `GeometryView.move_chosen()`:
    def move_chosen(self, by: Point) -> None:
        """Move all that is chosen (`T.ge~4` #m52, #s01) and what is
        bound to it (`bindings`, #q92): the chosen shapes and those
        standing on them whole, the chosen corners and edges, a polygon
        sharing a moving corner stretched (#q93 A); a label or an
        arrow's end by its anchor's share of the move.

        Arguments:
        * `by` (`Point`): How far.
        """
        chosen: list[tuple[str, int]] = self.everything_chosen()
        shapes: set[str] = {
            self.shape_name(kind, index)
            for kind, index in chosen
            if kind in (POLYGON, CIRCLE)
        }
        moved: Moves = moves(
            self.shape_layout(), shapes, self.chosen_corner_names()
        )
        self.drawing.points[:] = [
            shifted(point, by) if name in moved.corners else point
            for name, point in zip(
                self.drawing.names, self.drawing.points, strict=True
            )
        ]
        self.move_riders(moved, by)

    # Method `GeometryView.move_riders()`:
    def move_riders(self, moved: Moves, by: Point) -> None:
        """Move the labels and arrows with what they are bound to, or
        all the way when chosen themselves (a view with riders of its
        own moves them too).

        Arguments:
        * `moved` (`Moves`): What moves.
        * `by` (`Point`): How far the moving corners move.
        """
        chosen: list[tuple[str, int]] = self.everything_chosen()
        index: int
        label: Label
        for index, label in enumerate(self.drawing.labels):
            if (LABEL, index) in chosen:
                label.at = shifted(label.at, by)
            else:
                label.at = shifted(
                    label.at,
                    rider_shift(Anchor.parse(label.inside), moved, by),
                )
        arrow: Arrow
        for index, arrow in enumerate(self.drawing.arrows):
            whole: bool = (ARROW, index) in chosen
            start: Point = rider_shift(Anchor.parse(arrow.start_on), moved, by)
            end: Point = rider_shift(Anchor.parse(arrow.end_on), moved, by)
            arrow.start = shifted(arrow.start, by if whole else start)
            arrow.end = shifted(arrow.end, by if whole else end)

    # Method `GeometryView.shape_name()`:
    def shape_name(self, kind: str, index: int) -> str:
        """Return a polygon's or circle's name.

        Arguments:
        * `kind` (`str`): `POLYGON` or `CIRCLE`.
        * `index` (`int`): Which one.

        Returns:
        * (`str`): Its name.
        """
        if kind == POLYGON:
            return self.drawing.polygons[index].name
        return self.drawing.circles[index].name

    # Method `GeometryView.thing_name()`:
    def thing_name(self, kind: str, index: int) -> str:
        """Return the name of a thing that can be chosen.

        Arguments:
        * `kind` (`str`): `POLYGON`, `CIRCLE`, `LABEL` or `ARROW`.
        * `index` (`int`): Which one.

        Returns:
        * (`str`): Its name (e.g. `L1`).
        """
        if kind == LABEL:
            return self.drawing.labels[index].name
        if kind == ARROW:
            return self.drawing.arrows[index].name
        return self.shape_name(kind, index)

    # Method `GeometryView.container()`:
    def container(self, shape: str) -> str:
        """Return the smallest shape wholly holding another: what a
        dropped shape stands on
        (`T.ge~4` #q86, #q97).

        Arguments:
        * `shape` (`str`): The shape's name.

        Returns:
        * (`str`): The holder's name; "" for none.
        """
        layout: Layout = self.shape_layout()
        points: list[Point] = [
            layout.corner(name) for name in layout.corners_of(shape)
        ]
        if shape in layout.circles:
            x: float
            y: float
            x, y = points[0]
            radius: float = layout.circles[shape][1]
            points = [
                (x - radius, y),
                (x + radius, y),
                (x, y - radius),
                (x, y + radius),
            ]
        holders: list[str] = [
            other
            for other in layout.shapes()
            if other != shape
            and all(layout.holds(other, point) for point in points)
        ]
        return min(holders, key=layout.area) if holders else ""

    # Method `GeometryView.settle()`:
    def settle(self) -> None:
        """Bind what was just dropped where it lies (`T.ge~4` #q86: only
        what is itself dropped, never what a moved shape passes over):
        a label by its middle and an arrow by each end to a corner, an
        edge or a shape (`bindings.locate()`); a shape to the smallest
        one holding it."""
        layout: Layout = self.shape_layout()
        reach: float = self.bind_reach()
        kind: str
        index: int
        for kind, index in self.everything_chosen():
            if kind == LABEL and index < len(self.drawing.labels):
                label: Label = self.drawing.labels[index]
                label.inside = locate(layout, label.at, reach).text()
            elif kind == ARROW and index < len(self.drawing.arrows):
                arrow: Arrow = self.drawing.arrows[index]
                arrow.start_on = locate(layout, arrow.start, reach).text()
                arrow.end_on = locate(layout, arrow.end, reach).text()
            elif kind in (POLYGON, CIRCLE):
                name: str = self.shape_name(kind, index)
                self.drawing.set_parent(name, self.container(name))

    # Method `GeometryView.grab_handle()`:
    def grab_handle(self, handle: LookHandle, at: QPointF) -> None:
        """A handle is pressed (`T.ge~4` #q52).  A label's is its
        thing's circle (`press_thing()`): added to what is chosen, a
        drag moves all.  An arrow's end is a point, as a corner: its
        arrow is added to what is chosen, a drag moves that end alone;
        on an arrow already chosen, released undragged it is let go.

        Arguments:
        * `handle` (`LookHandle`): The handle.
        * `at` (`QPointF`): The press, in the scene.
        """
        if handle.kind == MIDDLE:
            self.press_thing((LABEL, handle.index), at)
            return
        if handle.kind == LINE:
            # The whole arrow, as a shape by its ⊕: its ends leave
            # their shapes and land where dropped (`settle()`, #q51).
            self.press_thing((ARROW, handle.index), at)
            return
        arrow: tuple[str, int] = (ARROW, handle.index)
        self.dragging = False
        self.letting_go = None
        if arrow in self.everything_chosen():
            self.letting_go = arrow
        else:
            self.choose(arrow, add=True)

    # Method `GeometryView.drag_handle()`:
    def drag_handle(
        self, handle: LookHandle, at: QPointF, *, free: bool = False
    ) -> None:
        """Move a handle's point to where the pointer is.

        Arguments:
        * `handle` (`LookHandle`): The handle.
        * `at` (`QPointF`): The pointer, in the scene.
        * `free` (`bool`): Whether not to snap (Shift held).
        """
        if self.snap_on and not free:
            at = snap(at, self.step())
        point: Point = (at.x(), at.y())
        if point == self.handle_point(handle):
            return
        if self.refused():
            return
        if not self.dragging:
            self.remember()
            self.dragging = True
        match handle.kind:
            case "middle":
                self.drawing.labels[handle.index].at = point
            case "start":
                self.drawing.arrows[handle.index].start = point
            case _:
                self.drawing.arrows[handle.index].end = point
        self.place_handles()
        self.item.refresh()

    # Method `GeometryView.drop()`:
    def drop(self) -> None:
        """End a drag: if it changed anything, it is saved; a press on
        an arrow already chosen, its end not dragged, lets it go."""
        self.drag_from = None
        letting_go: tuple[str, int] | None = self.letting_go
        self.letting_go = None
        if letting_go is not None and not self.dragging:
            self.choose(letting_go, add=True)
        if self.dragging:
            self.dragging = False
            self.settle()
            self.refresh()

    # Method `GeometryView.change_look()`:
    def change_look(self, change: Callable[[Thing], None]) -> None:
        """Change all that is chosen as one change: a shape's look,
        else the label or arrow itself.

        Arguments:
        * `change` (`Callable[[Thing], None]`): Does it, given the
          `Style`, `Label` or `Arrow`.
        """
        if self.chosen is None:
            self.message = "Choose something first."
            self.changed()
            return
        if self.refused():
            return
        self.remember()
        kind: str
        index: int
        for kind, index in self.everything_chosen():
            match kind:
                case "polygon":
                    change(
                        self.drawing.style_of(
                            self.drawing.polygons[index].name
                        )
                    )
                case "circle":
                    change(
                        self.drawing.style_of(self.drawing.circles[index].name)
                    )
                case "label":
                    change(self.drawing.labels[index])
                case _:
                    change(self.drawing.arrows[index])
        self.refresh()

    # Method `GeometryView.set_ink()`:
    def set_ink(self, color: str) -> None:
        """[Ink NAME]: what is chosen drawn in a colour.

        Arguments:
        * `color` (`str`): The colour.
        """

        # Function `ink()`:
        def ink(thing: Thing) -> None:
            """Set a thing's line or text colour.

            Arguments:
            * `thing` (`Thing`): A `Style`, `Label` or `Arrow`.
            """
            if isinstance(thing, Style):
                thing.stroke = color
            else:
                thing.color = color

        self.change_look(ink)

    # Method `GeometryView.set_fill()`:
    def set_fill(self, color: str) -> None:
        """[Fill NAME]: a chosen shape filled with a colour ("" none).

        Arguments:
        * `color` (`str`): The colour.
        """
        if self.chosen is not None and self.chosen[0] not in (
            POLYGON,
            CIRCLE,
        ):
            self.message = "Only a box or circle is filled."
            self.changed()
            return

        # Function `fill()`:
        def fill(thing: Thing) -> None:
            """Set a shape's fill.

            Arguments:
            * `thing` (`Thing`): Its `Style`.
            """
            if isinstance(thing, Style):
                thing.fill = color

        self.change_look(fill)

    # Method `GeometryView.cycle_line()`:
    def cycle_line(self) -> None:
        """[Line]: a chosen shape's line solid, dashed, dotted."""
        if self.chosen is not None and self.chosen[0] not in (
            POLYGON,
            CIRCLE,
        ):
            self.message = "Only a box's or circle's line is dashed."
            self.changed()
            return

        # Function `cycle()`:
        def cycle(thing: Thing) -> None:
            """Give a shape's line its next style.

            Arguments:
            * `thing` (`Thing`): Its `Style`.
            """
            if isinstance(thing, Style):
                thing.line = next_line(thing.line)

        self.change_look(cycle)

    # Method `GeometryView.cycle_rounding()`:
    def cycle_rounding(self) -> None:
        """[Rounded] (`T.ge~4` #m55): a chosen box's corners sharp,
        then rounded more each press (`ROUNDINGS`), then sharp
        again."""
        if self.chosen is None or self.chosen[0] != POLYGON:
            self.message = "Choose a box first."
            self.changed()
            return

        # Function `cycle()`:
        def cycle(thing: Thing) -> None:
            """Give a shape's corners the next rounding.

            Arguments:
            * `thing` (`Thing`): Its `Style`.
            """
            if isinstance(thing, Style):
                later: list[float] = [
                    each for each in ROUNDINGS if each > thing.rounding
                ]
                thing.rounding = later[0] if later else 0.0

        self.change_look(cycle)

    # Method `GeometryView.cycle_heads()`:
    def cycle_heads(self) -> None:
        """[Heads]: a chosen arrow's heads at its end, both, none."""
        if self.chosen is None or self.chosen[0] != ARROW:
            self.message = "Choose an arrow first."
            self.changed()
            return

        # Function `cycle()`:
        def cycle(thing: Thing) -> None:
            """Give an arrow its next heads.

            Arguments:
            * `thing` (`Thing`): The `Arrow`.
            """
            if isinstance(thing, Arrow):
                thing.heads = next_heads(thing.heads)

        self.change_look(cycle)

    # Method `GeometryView.grow_width()`:
    def grow_width(self, way: int) -> None:
        """[Width +] (`way` 1) or [Width -] (-1): what is chosen drawn
        with a wider or narrower pen.

        Arguments:
        * `way` (`int`): 1 or -1.
        """

        # Function `grow()`:
        def grow(thing: Thing) -> None:
            """Grow a thing's width, within `WIDTH_LIMITS`.

            Arguments:
            * `thing` (`Thing`): A `Style`, `Label` or `Arrow`.
            """
            width: float = thing.width * GROW**way
            thing.width = round(
                min(max(width, WIDTH_LIMITS[0]), WIDTH_LIMITS[1]), 4
            )

        self.change_look(grow)

    # Method `GeometryView.grow_text()`:
    def grow_text(self, way: int) -> None:
        """[Font +] (`way` 1) or [Font -] (-1): a chosen label bigger
        or smaller.

        Arguments:
        * `way` (`int`): 1 or -1.
        """
        if self.chosen is None or self.chosen[0] != LABEL:
            self.message = "Choose a label first."
            self.changed()
            return

        # Function `grow()`:
        def grow(thing: Thing) -> None:
            """Grow a label, within `HEIGHT_LIMITS`.

            Arguments:
            * `thing` (`Thing`): The `Label`.
            """
            if isinstance(thing, Label):
                height: float = thing.height * GROW**way
                thing.height = round(
                    min(max(height, HEIGHT_LIMITS[0]), HEIGHT_LIMITS[1]), 4
                )

        self.change_look(grow)

    # Method `GeometryView.toggle_italic()`:
    def toggle_italic(self) -> None:
        """[Italic]: a chosen label leaning, or upright again."""
        if self.chosen is None or self.chosen[0] != LABEL:
            self.message = "Choose a label first."
            self.changed()
            return

        # Function `lean()`:
        def lean(thing: Thing) -> None:
            """Lean a label, or stand it up.

            Arguments:
            * `thing` (`Thing`): The `Label`.
            """
            if isinstance(thing, Label):
                thing.slant = 0.0 if thing.slant else ITALIC

        self.change_look(lean)

    # Method `GeometryView.set_text()`:
    def set_text(self, text: str) -> None:
        """A chosen label says new text.

        Arguments:
        * `text` (`str`): Its text (blank: refused).
        """
        if self.chosen is None or self.chosen[0] != LABEL:
            self.message = "Choose a label first."
            self.changed()
            return
        if not text.strip():
            self.message = "A label needs text."
            self.changed()
            return

        # Function `say()`:
        def say(thing: Thing) -> None:
            """Give a label its text.

            Arguments:
            * `thing` (`Thing`): The `Label`.
            """
            if isinstance(thing, Label):
                thing.text = text.strip()

        self.change_look(say)

    # Method `GeometryView.duplicate()`:
    def duplicate(self) -> None:
        """[Duplicate] (`T.ge~4` #m53): a copy of all that is chosen, a
        grid step right and down, chosen in its place; one change.
        Copies keep their looks; a copied label or arrow is on no
        shape until dropped on one."""
        chosen: list[tuple[str, int]] = self.everything_chosen()
        if not chosen:
            self.message = "Choose something to duplicate."
            self.changed()
            return
        if self.refused():
            return
        self.remember()
        made: list[tuple[str, int]] = [
            self.copy_thing(thing) for thing in chosen
        ]
        self.chosen = made[-1]
        self.also = made[:-1]
        self.refresh(handles=True)

    # Method `GeometryView.copy_thing()`:
    def copy_thing(self, thing: tuple[str, int]) -> tuple[str, int]:
        """Add a copy of one thing, `DUPLICATE_SHIFT` away.

        Arguments:
        * `thing` (`tuple[str, int]`): Its kind and index.

        Returns:
        * (`tuple[str, int]`): The copy's kind and index.
        """
        drawing: Geometry = self.drawing
        kind: str
        index: int
        kind, index = thing

        # Function `corner()`:
        def corner(name: str) -> str:
            """Return a new corner copied from a corner, shifted.

            Arguments:
            * `name` (`str`): The corner's name.

            Returns:
            * (`str`): The new corner's name.
            """
            point: Point = drawing.points[drawing.names.index(name)]
            drawing.points.append(shifted(point, DUPLICATE_SHIFT))
            drawing.names.append(drawing.new_name())
            return drawing.names[-1]

        match kind:
            case "polygon":
                polygon: Polygon = drawing.polygons[index]
                name: str = drawing.new_polygon_name()
                drawing.polygons.append(
                    Polygon(name, [corner(each) for each in polygon.vertices])
                )
                self.copy_style(polygon.name, name)
                return POLYGON, len(drawing.polygons) - 1
            case "circle":
                circle: Circle = drawing.circles[index]
                name = drawing.new_circle_name()
                drawing.circles.append(
                    Circle(name, corner(circle.center), circle.diameter)
                )
                self.copy_style(circle.name, name)
                return CIRCLE, len(drawing.circles) - 1
            case "label":
                label: Label = drawing.labels[index]
                drawing.labels.append(
                    replace(
                        label,
                        at=shifted(label.at, DUPLICATE_SHIFT),
                        inside="",
                    )
                )
                return LABEL, len(drawing.labels) - 1
            case _:
                arrow: Arrow = drawing.arrows[index]
                drawing.arrows.append(
                    replace(
                        arrow,
                        start=shifted(arrow.start, DUPLICATE_SHIFT),
                        end=shifted(arrow.end, DUPLICATE_SHIFT),
                        start_on="",
                        end_on="",
                    )
                )
                return ARROW, len(drawing.arrows) - 1

    # Method `GeometryView.copy_style()`:
    def copy_style(self, shape: str, copy: str) -> None:
        """Give a copied shape its original's look, if it has one.

        Arguments:
        * `shape` (`str`): The original's name.
        * `copy` (`str`): The copy's name.
        """
        style: Style
        for style in list(self.drawing.styles):
            if style.shape == shape:
                self.drawing.styles.append(replace(style, shape=copy))

    # Method `GeometryView.keyPressEvent()`:
    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:
        """The keys, while the drawing has the focus (`T.ge~4` #m54; a
        key reaches only the view it is typed in, #589): Delete or
        Backspace, Ctrl+D duplicates, Escape chooses nothing, the
        arrows move what is chosen a grid step (Shift: a tenth),
        Ctrl+Z undoes and Ctrl+Shift+Z redoes.  A view whose subclass
        takes no keys (`keys_taken`) passes them on."""
        if not self.keys_taken:
            super().keyPressEvent(event)
            return
        key: int = event.key()
        control: bool = bool(
            event.modifiers() & Qt.KeyboardModifier.ControlModifier
        )
        shift: bool = bool(
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        )
        step: float = self.step() / (10.0 if shift else 1.0)
        ways: dict[int, Point] = {
            Qt.Key.Key_Left: (-step, 0.0),
            Qt.Key.Key_Right: (step, 0.0),
            Qt.Key.Key_Up: (0.0, step),
            Qt.Key.Key_Down: (0.0, -step),
        }
        if key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.delete_chosen()
        elif key == Qt.Key.Key_Escape:
            self.choose(None)
        elif control and key == Qt.Key.Key_D:
            self.duplicate()
        elif control and key == Qt.Key.Key_Z:
            if shift:
                self.redo()
            else:
                self.undo()
        elif key in ways and self.chosen is not None:
            if self.refused():
                return
            self.remember()
            self.move_chosen(ways[key])
            self.refresh()
        else:
            super().keyPressEvent(event)
            return
        event.accept()

    # Method `GeometryView.fillet_scale()`:
    def fillet_scale(self) -> float | None:
        """Return the scale a fillet's radius is drawn at (drawing
        steps per unit), or `None` for none yet (a share of its
        edges).

        Returns:
        * (`float | None`): `None` here.
        """
        return None

    # Method `GeometryView.point()`:
    def point(self, which: int) -> QPointF:
        """Return a point of a dimension, as drawn.

        Arguments:
        * `which` (`int`): `ORIGIN` or a corner's index.

        Returns:
        * (`QPointF`): Where it is.
        """
        if which == ORIGIN:
            return QPointF(0.0, 0.0)
        return QPointF(*self.shown_drawing().points[which])

    # Method `GeometryView.corner_near()`:
    def corner_near(self, where: QPointF) -> int | None:
        """Return the corner (or `ORIGIN`, or on a mirrored drawing a
        corner's mirror image, as its `mirror_code()`) nearest `where`,
        within `DROP_PIXELS` on screen: where a dimension's end circle
        dropped there lands (#470, #479).

        Arguments:
        * `where` (`QPointF`): The drop, in the scene.

        Returns:
        * (`int | None`): The point's code, or `None` when none is
          that close.
        """
        reach: float = DROP_PIXELS / max(self.zoom(), 1e-12)
        best: int | None = None
        drawing: Geometry = self.shown_drawing()
        corners: list[int] = list(range(len(drawing.points)))
        mirrors: list[int] = (
            [mirror_code(corner) for corner in corners]
            if drawing.mirrored()
            else []
        )
        which: int
        for which in [ORIGIN, *corners, *mirrors]:
            spot: QPointF = self.point(real_point(which))
            if which <= MIRRORED:
                spot.setX(-spot.x())
            gap: QPointF = spot - where
            far: float = math.hypot(gap.x(), gap.y())
            if far <= reach:
                reach = far
                best = which
        return best

    # Method `GeometryView.select_dimension()`:
    def select_dimension(self, index: int) -> None:
        """Add a dimension to the selection.

        Arguments:
        * `index` (`int`): The dimension.
        """
        if index not in self.chosen_dimensions:
            self.chosen_dimensions.append(index)
        self.message = ""
        self.selection_changed()

    # Method `GeometryView.dimension_reattached()`:
    def dimension_reattached(self, index: int) -> None:
        """Draw everything again after a dimension's end moved to
        another corner (#470), the dimension still chosen (a view
        drawing itself redraws its own way; `T.t~5` #q18: the base
        refused).

        Arguments:
        * `index` (`int`): The dimension, selected again.
        """
        del index  # Still chosen: `refresh()` keeps the choice.
        self.refresh(handles=True)

    # Method `GeometryView.light()`:
    def light(self, corner: int) -> None:
        """Light a corner under the pointer (none for -1).

        Arguments:
        * `corner` (`int`): The corner, or -1.
        """
        self.lit = corner

    # Method `GeometryView.select_point()`:
    def select_point(self, which: int) -> None:
        """Add a corner to the selection (as the latest, if it was in).

        Arguments:
        * `which` (`int`): The corner's index (or a view's own code).
        """
        if which in self.chosen_points:
            self.chosen_points.remove(which)
        self.chosen_points.append(which)
        self.message = ""
        self.selection_changed()

    # Method `GeometryView.select_edge()`:
    def select_edge(self, edge: Edge) -> None:
        """Add an edge to the selection (as the latest, if it was in).

        Arguments:
        * `edge` (`Edge`): The corners it leaves and reaches.
        """
        if edge in self.chosen_edges:
            self.chosen_edges.remove(edge)
        self.chosen_edges.append(edge)
        self.message = ""
        self.selection_changed()

    # Method `GeometryView.clear_selection()`:
    def let_go_point(self, which: int) -> None:
        """Take a corner out of what is chosen (`T.ge~4` #s02).

        Arguments:
        * `which` (`int`): Its code.
        """
        if which in self.chosen_points:
            self.chosen_points.remove(which)
        self.selection_changed()

    # Method `GeometryView.let_go_edge()`:
    def let_go_edge(self, edge: Edge) -> None:
        """Take an edge out of what is chosen (`T.ge~4` #s02).

        Arguments:
        * `edge` (`Edge`): Its corners.
        """
        if edge in self.chosen_edges:
            self.chosen_edges.remove(edge)
        self.selection_changed()

    # Method `GeometryView.clear_selection()`:
    def clear_selection(self) -> None:
        """Select nothing."""
        self.chosen_points = []
        self.chosen_dimensions = []
        self.chosen_edges = []
        self.selection_changed()

    # Method `GeometryView.selection_changed()`:
    def selection_changed(self) -> None:
        """Show the chosen corner's name, and the circles' fill."""
        self.viewport().update()
        self.changed()

    # Method `GeometryView.circle_look()`:
    def circle_look(
        self, item: QGraphicsEllipseItem
    ) -> tuple[str, bool] | None:
        """Return how a circle is drawn (`R.ldr`, `T.ge~4` #o81-#o93):
        yellow, filled when what it stands for is chosen; grey and
        hollow while the drawing is read only.  A subclass that styles
        its own circles returns `None`.

        Arguments:
        * `item` (`QGraphicsEllipseItem`): A corner's, edge's, label's,
          arrow's or polygon's circle.

        Returns:
        * (`tuple[str, bool] | None`): Its colour and whether it is
          filled; `None` for the item's own pen and brush.
        """
        if self.read_only:
            return theme.colors().quiet, False
        return theme.colors().handle, self.circle_chosen(item)

    # Method `GeometryView.circle_chosen()`:
    def circle_chosen(self, item: QGraphicsEllipseItem) -> bool:
        """Tell whether what a circle stands for is chosen.

        Arguments:
        * `item` (`QGraphicsEllipseItem`): The circle.

        Returns:
        * (`bool`): Whether it is chosen.
        """
        chosen: list[tuple[str, int]] = self.everything_chosen()
        if isinstance(item, CornerCircle):
            return item.code() in self.chosen_points
        if isinstance(item, EdgeHandle):
            return (item.index, item.end) in self.chosen_edges
        if isinstance(item, LookHandle):
            kind: str = LABEL if item.kind == MIDDLE else ARROW
            return (kind, item.index) in chosen
        if isinstance(item, MiddleCircle):
            return (POLYGON, item.index) in chosen
        return False

    # Method `GeometryView.show_read_only()`:
    def show_read_only(self) -> None:
        """Say on each circle why it is grey while the drawing is read
        only (`T.ge~4` #o93), and redraw them."""
        item: QGraphicsEllipseItem
        for item in [
            *self.corner_circles,
            *self.edge_handles,
            *self.look_handles,
            *self.middle_circles,
        ]:
            if self.circle_look(item) is not None:
                item.setToolTip(
                    self.read_only_message if self.read_only else ""
                )
        self.viewport().update()

    # Method `GeometryView.removal_problem()`:
    def removal_problem(self, corners: list[int]) -> str:
        """Say why corners may not be deleted: one is shared by
        polygons (`T.sa~6.11` #777), or a polygon would be left with
        fewer than `LEAST_CORNERS`.

        Arguments:
        * `corners` (`list[int]`): The corners.

        Returns:
        * (`str`): The reason, or "" when they may go.
        """
        geometry: Geometry = self.shown_drawing()
        names: list[str] = geometry.names
        corner: int
        for corner in corners:
            sharing: list[str] = geometry.sharing(corner)
            if len(sharing) > 1:
                return (
                    f"{names[corner]} is a corner of {' and '.join(sharing)}"
                    ": a shared corner can not be deleted."
                )
        going: set[str] = {names[corner] for corner in corners}
        polygon: Polygon
        for polygon in geometry.polygons:
            left: int = len(set(polygon.vertices) - going)
            if left < LEAST_CORNERS:
                return (
                    f"{polygon.name} needs at least {LEAST_CORNERS} corners."
                )
        return ""

    # Method `GeometryView.corner_moved()`:
    def corner_moved(self, corner: int, moved: QPointF) -> None:
        """Move a dragged corner where its circle goes (a view may
        hold it back or snap it, changing `moved`), and with it all
        that is chosen and what is bound to it (`T.ge~4` #s01).

        Arguments:
        * `corner` (`int`): The corner.
        * `moved` (`QPointF`): Where the drag puts it.
        """
        if corner not in self.chosen_points:
            self.set_corner(corner, moved)
            return
        x: float
        y: float
        x, y = self.drawing.points[corner]
        self.move_chosen((moved.x() - x, moved.y() - y))
        self.place_handles()
        self.item.refresh()

    # Method `GeometryView.set_corner()`:
    def set_corner(self, corner: int, moved: QPointF) -> None:
        """Move one corner alone.

        Arguments:
        * `corner` (`int`): The corner.
        * `moved` (`QPointF`): Where it goes.
        """
        self.shown_drawing().points[corner] = (moved.x(), moved.y())
        self.place_handles()
        self.item.refresh()

    # Method `GeometryView.corner_dropped()`:
    # A hook: subclasses use its argument; renaming it would rename
    # theirs (W0237).
    # pylint: disable-next=unused-argument
    def corner_dropped(self, circle: CornerCircle) -> None:
        """A drag of a corner's circle moved it (it is remembered for
        undo already): shown and saved.

        Arguments:
        * `circle` (`CornerCircle`): The circle.
        """
        self.refresh()

    # Method `GeometryView.corner_clicked()`:
    def corner_clicked(self, circle: CornerCircle) -> None:
        """A corner's circle was clicked, not dragged (it is selected
        already; nothing more here).

        Arguments:
        * `circle` (`CornerCircle`): The circle.
        """

    # Method `GeometryView.pull_corner()`:
    def pull_corner(self, corner: int, moved: QPointF) -> None:
        """Move a corner being pulled out of an edge (as a dragged
        corner, here; a view may snap it otherwise).

        Arguments:
        * `corner` (`int`): The new corner.
        * `moved` (`QPointF`): Where the pull puts it.
        """
        self.corner_moved(corner, moved)

    # Method `GeometryView.corner_added()`:
    # A hook: subclasses use its argument; renaming it would rename
    # theirs (W0237).
    # pylint: disable-next=unused-argument
    def corner_added(self, corner: int) -> None:
        """A pull out of an edge ended, its new corner remembered for
        undo: saved, with circles for the new edges.

        Arguments:
        * `corner` (`int`): The new corner.
        """
        self.refresh(handles=True)

    # Method `GeometryView.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Let a circle or handle take the press; read only, a press on
        one says why and chooses nothing (`T.ge~4` #o93); else
        `press_empty()` (`T.ge~4` #m48e)."""
        # A grey circle (a view styling its own circles keeps its own
        # refusals, made as the drag goes on).
        where: QPoint = event.position().toPoint()
        hit: QGraphicsItem | None = self.itemAt(where)
        if (
            self.read_only
            and isinstance(hit, QGraphicsEllipseItem)
            and self.circle_look(hit) is not None
        ):
            self.refuse()
            event.accept()
            return
        super().mousePressEvent(event)
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self.read_only and hit is not None:
            self.message = self.read_only_message
        if self.scene().mouseGrabberItem() is None:
            self.press_empty(where)

    # Method `GeometryView.press_empty()`:
    def press_empty(self, where: QPoint) -> None:
        """A press no circle or handle took: add what is there to what
        is chosen and start dragging all of it, or, on empty space,
        choose nothing and pan (`T.ge~4` #m80, as the outline editor:
        every click adds; Shift is not needed).  A press on something
        already chosen keeps it all, to drag; released without a drag,
        that one is let go.

        Arguments:
        * `where` (`QPoint`): The press, in the view.
        """
        at: QPointF = self.mapToScene(where)
        thing: tuple[str, int] | None = self.thing_at((at.x(), at.y()))
        shift: bool = bool(
            QApplication.keyboardModifiers()
            & Qt.KeyboardModifier.ShiftModifier
        )
        if shift and thing is None:
            return  # A slip of a Shift press keeps what is chosen.
        if thing is None:
            self.letting_go = None
            self.choose(None)
            self.clear_selection()
            self.start_pan(where)
            return
        self.press_thing(thing, at)

    # Method `GeometryView.press_thing()`:
    def press_thing(self, thing: tuple[str, int], at: QPointF) -> None:
        """A press on a thing, or on its circle (`R.ldr` Circles,
        `T.ge~4` #q52): it is added to what is chosen, and a drag moves
        all that is chosen; a press on one already chosen keeps it all
        to drag, and released undragged lets that one go
        (`after_release()`).

        Arguments:
        * `thing` (`tuple[str, int]`): Its kind and index.
        * `at` (`QPointF`): The press, in the scene.
        """
        self.letting_go = None
        if thing in self.everything_chosen():
            self.letting_go = thing
        else:
            self.choose(thing, add=True)
        self.drag_from = at
        self.drag_moved = (0.0, 0.0)
        self.dragging = False

    # Method `GeometryView.mouseMoveEvent()`:
    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Move what is chosen with the pointer; else as every view
        does (pan, or a circle's drag)."""
        if self.drag_from is None or self.chosen is None:
            if self.pan_to(event.position().toPoint()):
                return
            if self.read_only and self.scene().mouseGrabberItem() is not None:
                self.refuse()
                return
            super().mouseMoveEvent(event)
            return
        self.drag_chosen(
            self.mapToScene(event.position().toPoint()),
            free=bool(event.modifiers() & Qt.KeyboardModifier.ShiftModifier),
        )

    # Method `GeometryView.drag_chosen()`:
    def drag_chosen(self, at: QPointF, *, free: bool = False) -> None:
        """Move what is chosen with the pointer, from `drag_from`.

        Arguments:
        * `at` (`QPointF`): The pointer, in the scene.
        * `free` (`bool`): Whether not to snap (Shift held).
        """
        if self.drag_from is None:
            return
        # The whole way from the press, snapped to whole grid steps, so
        # that what is on the grid stays on it; less what has moved.
        way: QPointF = at - self.drag_from
        if self.snap_on and not free:
            way = snap(way, self.step())
        by: Point = (
            way.x() - self.drag_moved[0],
            way.y() - self.drag_moved[1],
        )
        if by == (0.0, 0.0):
            return
        if self.refused():
            self.drag_from = None
            return
        if not self.dragging:
            self.remember()
            self.dragging = True
        self.move_chosen(by)
        self.drag_moved = (way.x(), way.y())
        self.place_handles()
        self.item.refresh()

    # Method `GeometryView.refuse()`:
    def refuse(self) -> None:
        """Say that a change is refused, read only."""
        self.refused()

    # Method `GeometryView.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """End a pan (the pointer an arrow again), or pass the release
        on; then `after_release()`."""
        if self.end_pan():
            return
        super().mouseReleaseEvent(event)
        self.after_release()

    # Method `GeometryView.after_release()`:
    def after_release(self) -> None:
        """End a drag of what is chosen (saved as one change); a press
        on something already chosen, not dragged, lets it go (#m80)."""
        letting_go: tuple[str, int] | None = self.letting_go
        self.letting_go = None
        if self.drag_from is not None:
            if letting_go is not None and not self.dragging:
                self.choose(letting_go, add=True)
            self.drop()

    # Method `GeometryView.mouseDoubleClickEvent()`:
    @override
    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        """Take a quick second click as a click, so none is lost."""
        self.mousePressEvent(event)

    # Method `GeometryView.toggle_names()`:
    def toggle_names(self) -> None:
        """[Names] (#796): write each corner's, shape's, label's and
        arrow's name beside it, or not (`T.ge~4` #m48h, #u43c)."""
        self.names_shown = not self.names_shown
        self.viewport().update()

    # Method `GeometryView.draw_names()`:
    def draw_names(self, painter: QPainter) -> None:
        """Write each corner's name up and right of its circle (#796),
        and each shape's, label's and arrow's at its middle (`T.ge~4`
        #u43c), in screen pixels so they stay one size at every zoom.

        Arguments:
        * `painter` (`QPainter`): What draws, in scene coordinates.
        """
        painter.save()
        painter.resetTransform()
        painter.setPen(QColor(theme.colors().ink))
        painter.setFont(QFont("sans-serif", NAME_POINTS))
        name: str
        x: float
        y: float
        for name, (x, y) in self.named_spots():
            spot: QPoint = self.mapFromScene(QPointF(x, y))
            painter.drawText(
                QPointF(spot.x() + SQUARE_PIXELS, spot.y() - SQUARE_PIXELS),
                name,
            )
        painter.restore()

    # Method `GeometryView.named_spots()`:
    def named_spots(self) -> list[tuple[str, Point]]:
        """Return each name [Names] writes and where (`T.ge~4` #u43c):
        the corners', then the shapes' at their middles, the labels'
        at theirs, the arrows' at theirs.

        Returns:
        * (`list[tuple[str, Point]]`): The names and their points.
        """
        drawing: Geometry = self.shown_drawing()
        found: list[tuple[str, Point]] = list(
            zip(drawing.names, drawing.points, strict=True)
        )
        loops: list[list[int]] = drawing.loops()  # Polygons made first.
        loop: list[int]
        for polygon, loop in zip(drawing.polygons, loops, strict=True):
            found.append(
                (
                    polygon.name,
                    polygon_middle([drawing.points[at] for at in loop]),
                )
            )
        circle: Circle
        for circle in drawing.circles:
            if circle.center in drawing.names:
                found.append(
                    (
                        circle.name,
                        drawing.points[drawing.names.index(circle.center)],
                    )
                )
        label: Label
        for label in drawing.labels:
            found.append((label.name, label.at))
        arrow: Arrow
        for arrow in drawing.arrows:
            found.append((arrow.name, middle_of(arrow.start, arrow.end)))
        return found

    # Method `GeometryView.part_of()`:
    def part_of(  # pylint: disable=too-many-return-statements
        self, item: QGraphicsItem | None, at: Point
    ) -> str:
        """Return the name of what a press grabs (`T.ge~4` #u38i): a
        circle's part (`Corner V3`, `Edge V3-V4`, `Middle P2`, `Label
        L1`, `Arrow A1 end 2`, `Arrow A1`), else the thing under the
        press (`Shape C1`, `Label L1`, `Arrow A1`), else `Empty (x,
        y)`, from the origin in the drawing's units.

        Arguments:
        * `item` (`QGraphicsItem | None`): The item under the press.
        * `at` (`Point`): The press, in the drawing's units.

        Returns:
        * (`str`): The name; "" for an item with no name (a subclass's
          own circles).
        """
        # A circle: by its class.
        names: list[str] = self.shown_drawing().names
        if isinstance(item, CornerCircle):
            return f"Corner {names[item.index]}"
        if isinstance(item, EdgeHandle):
            return f"Edge {names[item.index]}-{names[item.end]}"
        if isinstance(item, MiddleCircle):
            return f"Middle {self.drawing.polygons[item.index].name}"
        if isinstance(item, LookHandle):
            return self.handle_part(item)
        if isinstance(item, QGraphicsEllipseItem):
            return ""

        # Else the thing under it, or nothing.
        thing: tuple[str, int] | None = self.thing_at(at)
        if thing is None:
            return f"Empty {spot_text(at)}"
        kind: str
        index: int
        kind, index = thing
        if kind == POLYGON:
            return f"Shape {self.drawing.polygons[index].name}"
        if kind == CIRCLE:
            return f"Shape {self.drawing.circles[index].name}"
        if kind == LABEL:
            return f"Label {self.drawing.labels[index].name}"
        if kind == ARROW:
            return f"Arrow {self.drawing.arrows[index].name}"
        return ""

    # Method `GeometryView.handle_part()`:
    def handle_part(self, handle: LookHandle) -> str:
        """Return the name of a label's or an arrow's handle (`T.ge~4`
        #u38i).

        Arguments:
        * `handle` (`LookHandle`): The handle.

        Returns:
        * (`str`): `Label L1`, `Arrow A1 end 1`, `Arrow A1 end 2` or
          `Arrow A1` (its middle grabs the whole arrow).
        """
        if handle.kind == MIDDLE:
            return f"Label {self.drawing.labels[handle.index].name}"
        name: str = self.drawing.arrows[handle.index].name
        if handle.kind == START:
            return f"Arrow {name} end 1"
        if handle.kind == END:
            return f"Arrow {name} end 2"
        return f"Arrow {name}"

    # Method `GeometryView.part_at()`:
    def part_at(self, at: Point) -> str:
        """Return the name of what a press at a point grabs
        (`part_of()`), as the view shows it now.

        Arguments:
        * `at` (`Point`): The point, in the drawing's units.

        Returns:
        * (`str`): The name, or "".
        """
        pixel: QPoint = self.mapFromScene(QPointF(*at))
        return self.part_of(self.itemAt(pixel), at)

    # Method `GeometryView.part_point()`:
    def part_point(self, name: str) -> Point | None:
        """Return where a press grabs a named part (`part_of()`), so
        that a replay grabs the same thing at any zoom: its circle,
        else a point of it no circle covers.

        Arguments:
        * `name` (`str`): The part's name.

        Returns:
        * (`Point | None`): The point, in the drawing's units; None
          when nothing there has that name now.
        """
        # Empty: the point itself, when still empty.
        if name.startswith("Empty"):
            spot: Point | None = read_spot(name.removeprefix("Empty"))
            if spot is None:
                return None
            return spot if self.part_at(spot).startswith("Empty") else None

        # A circle of that name, else a point of the thing's own.
        candidate: Point
        for candidate in self.part_candidates(name):
            if self.part_at(candidate) == name:
                return candidate
        return None

    # Method `GeometryView.part_candidates()`:
    def part_candidates(self, name: str) -> list[Point]:
        """Return the points where a part may be grabbed: its circles'
        places, then points of the thing (a shape's middle, around a
        circle's center, a label's middle, an arrow's middle).

        Arguments:
        * `name` (`str`): The part's name.

        Returns:
        * (`list[Point]`): The points, to be tried in order.
        """
        found: list[Point] = []
        item: QGraphicsEllipseItem
        for item in [
            *self.corner_circles,
            *self.edge_handles,
            *self.middle_circles,
            *self.look_handles,
        ]:
            if self.part_of(item, (0.0, 0.0)) == name:
                found.append((item.scenePos().x(), item.scenePos().y()))
        words: list[str] = name.split()
        if len(words) == 2:
            found.extend(self.body_points(words[1]))

        # Last, where it lies: a subclass's own circles (the CAD
        # editor's corners, `T.ge~4` #u38n) are on their points.
        lies: Point | None = self.where_of(name)
        if lies is not None:
            found.append(lies)
        return found

    # Method `GeometryView.body_points()`:
    def body_points(self, name: str) -> list[Point]:
        """Return points of a thing's own where a press may grab it: a
        polygon's middle and halfway to each corner, around a circle's
        center, a label's middle, an arrow's middle.

        Arguments:
        * `name` (`str`): The shape's, label's or arrow's name.

        Returns:
        * (`list[Point]`): The points.
        """
        found: list[Point] = []
        drawing: Geometry = self.drawing
        index: int
        loops: list[list[int]] = drawing.loops()
        for index, polygon in enumerate(drawing.polygons):
            if polygon.name == name:
                middle: Point = self.shape_middle(POLYGON, index)
                found.append(middle)
                found.extend(
                    middle_of(middle, drawing.points[corner])
                    for corner in loops[index]
                )
        circle: Circle
        for circle in drawing.circles:
            if circle.name == name and circle.center in drawing.names:
                center: Point = drawing.points[
                    drawing.names.index(circle.center)
                ]
                radius: float = self.circle_radius(circle) / 2.0
                turn: int
                for turn in range(8):
                    angle: float = turn * math.pi / 4.0
                    found.append(
                        (
                            center[0] + radius * math.cos(angle),
                            center[1] + radius * math.sin(angle),
                        )
                    )
        label: Label
        for label in drawing.labels:
            if label.name == name:
                found.append(label.at)
        arrow: Arrow
        for arrow in drawing.arrows:
            if arrow.name == name:
                found.append(middle_of(arrow.start, arrow.end))
        return found

    # Method `GeometryView.named_thing()`:
    def named_thing(
        self, name: str
    ) -> Label | Arrow | Polygon | Circle | None:
        """Return the label, arrow or shape a part's name names
        (`part_of()`).

        Arguments:
        * `name` (`str`): The part's name.

        Returns:
        * (`Label | Arrow | Polygon | Circle | None`): The thing; None
          for a corner, an edge, empty space, or one not there.
        """
        words: list[str] = name.split()
        if len(words) < 2:
            return None
        things: list[Label] | list[Arrow] | list[Polygon | Circle]
        match words[0]:
            case "Label":
                things = self.drawing.labels
            case "Arrow":
                things = self.drawing.arrows
            case "Middle" | "Shape":
                things = self.drawing.shapes()
            case _:
                return None
        thing: Label | Arrow | Polygon | Circle
        for thing in things:
            if thing.name == words[1]:
                return thing
        return None

    # Method `GeometryView.bound_of()`:
    def bound_of(self, name: str) -> str:
        """Return what a part is bound to, as its file says it
        (`T.ge~4` #u38k): a label's `inside`, an arrow end's `start_on`
        or `end_on` (a whole arrow's both, `, ` between), a shape's
        `on`; "" for anything else, or a part not there.

        Arguments:
        * `name` (`str`): The part's name (`part_of()`).

        Returns:
        * (`str`): The anchor's text.
        """
        thing: Label | Arrow | Polygon | Circle | None = self.named_thing(name)
        match thing:
            case Label():
                return thing.inside
            case Arrow():
                if name.endswith(" end 1"):
                    return thing.start_on
                if name.endswith(" end 2"):
                    return thing.end_on
                return f"{thing.start_on}, {thing.end_on}"
            case Polygon() | Circle():
                return thing.on
            case None:
                return ""

    # Method `GeometryView.where_of()`:
    def where_of(self, name: str) -> Point | None:
        """Return where a part is now (`T.ge~4` #u38k): a corner's
        point, a label's middle, an arrow end's point or an arrow's
        start, a shape's middle (a circle's center).

        Arguments:
        * `name` (`str`): The part's name (`part_of()`).

        Returns:
        * (`Point | None`): The point; None for an edge, empty space,
          or a part not there.
        """
        drawing: Geometry = self.shown_drawing()
        corner: str = name.removeprefix("Corner ")
        if corner != name:
            return (
                drawing.points[drawing.names.index(corner)]
                if corner in drawing.names
                else None
            )
        thing: Label | Arrow | Polygon | Circle | None = self.named_thing(name)
        match thing:
            case Label():
                return thing.at
            case Arrow():
                return thing.end if name.endswith(" end 2") else thing.start
            case Polygon():
                return self.shape_middle(
                    POLYGON, self.drawing.polygons.index(thing)
                )
            case Circle():
                return self.shape_middle(
                    CIRCLE, self.drawing.circles.index(thing)
                )
            case None:
                return None

    # Method `GeometryView.drawForeground()`:
    @override
    def drawForeground(
        self, painter: QPainter, _exposed: QRectF | QRect
    ) -> None:
        """Write the corners' names under [Names]."""
        if self.names_shown:
            self.draw_names(painter)

    # Method `GeometryView.reserved_names()`:
    def reserved_names(self) -> tuple[str, ...]:
        """Return the words a corner may not be named (none here).

        Returns:
        * (`tuple[str, ...]`): The words.
        """
        return ()

    # Method `GeometryView.rename_corner()`:
    def rename_corner(self, corner: int, name: str) -> bool:
        """Rename a corner, as one change (#795, `T.ge~4` #m48i);
        refused, saying why, when read only or when the name is bad or
        used (#787).

        Arguments:
        * `corner` (`int`): The corner's index.
        * `name` (`str`): Its new name.

        Returns:
        * (`bool`): Whether it was renamed.
        """
        drawing: Geometry = self.shown_drawing()
        problem: str = ""
        if self.read_only:
            problem = self.read_only_message
        elif not VERTEX_NAME.fullmatch(name):
            problem = (
                f"{name!r} is not a vertex name: a letter, then letters,"
                " digits or _."
            )
        elif name in self.reserved_names():
            problem = f"{name!r} names an end; choose another name."
        elif name in drawing.names and drawing.names.index(name) != corner:
            problem = f"{name} is already a vertex's name."
        self.message = problem
        if not problem and drawing.names[corner] != name:
            self.remember_before(drawing.snapshot())
            old: str = drawing.names[corner]
            drawing.names[corner] = name
            drawing.rename_vertex(old, name)
            self.drawing_changed()
        self.scene().update()
        return not problem

    # Method `GeometryView.rotate_diagram()`:
    def rotate_diagram(self) -> None:
        """[Rotate Diagram]: turn the drawing a quarter turn clockwise
        (#300), as one change; four turns come back to the start.  Its
        text stays upright, and only `turns` is saved (`T.ge~4`
        #m48j)."""
        drawing: Geometry = self.shown_drawing()
        self.remember_before(drawing.snapshot())
        drawing.turns = (drawing.turns + 1) % 4
        self.turn_view()
        self.fit()
        self.drawing_changed()

    # Method `GeometryView.drawing_changed()`:
    def drawing_changed(self) -> None:
        """Show a change made by the base (a rename), and save it."""
        self.refresh(handles=True)

    # Method `GeometryView.natural_text_height()`:
    def natural_text_height(self) -> float:
        """Return the lettering's height a diagram picks when none is
        set (a subclass's sheet may pick its own).

        Returns:
        * (`float`): Drawing steps.
        """
        drawing: Geometry = self.shown_drawing()
        if not drawing.points:
            return 1.0
        xs: list[float] = [x for x, _ in drawing.points]
        ys: list[float] = [y for _, y in drawing.points]
        side: float = max(max(xs) - min(xs), max(ys) - min(ys))
        return TEXT_FRACTION * side if side > 0.0 else 1.0

    # Method `GeometryView.step_font()`:
    def step_font(self, way: int) -> None:
        """[Font +] (`way` 1) or [Font -] (`way` -1) (#273): the
        selected dimensions' letters a `FONT_STEP` bigger or smaller
        (at most `FONT_STEPS` steps either way), or with none
        selected, the whole diagram's; one change each press.

        Arguments:
        * `way` (`int`): 1 bigger, -1 smaller.
        """
        drawing: Geometry = self.shown_drawing()
        self.remember_before(drawing.snapshot())
        if self.chosen_dimensions:
            index: int
            for index in self.chosen_dimensions:
                dimension: Dimension = drawing.dimensions[index]
                dimension.font_step = max(
                    -FONT_STEPS, min(FONT_STEPS, dimension.font_step + way)
                )
        else:
            # The height the diagram has now, picked when never set.
            height: float = drawing.text_height or self.natural_text_height()
            drawing.text_height = height * FONT_STEP**way
        self.message = ""
        self.drawing_changed()
        self.scene().update()

    # Method `GeometryView.toggle_marks()`:
    def toggle_marks(self) -> None:
        """[Show Marks] (#451): draw the marks, or hide them."""
        self.marks_shown = not self.marks_shown
        drawing: Geometry = self.shown_drawing()
        index: int
        measure: QGraphicsItem
        for index, measure in enumerate(self.measures):
            measure.setVisible(
                self.marks_shown or not is_mark(drawing.dimensions[index])
            )
        circle: DimensionHandle
        for circle in self.circles + self.tips:
            circle.place()
        self.viewport().update()

    # Method `GeometryView.toggle_dimensions()`:
    def toggle_dimensions(self) -> None:
        """[Show Dimensions] (`T.ge~4` #m58): the dimensions written in
        the `.svg` or left out, as one change.  Either way they are
        kept, shown here and still constrain."""
        drawing: Geometry = self.shown_drawing()
        self.remember_before(drawing.snapshot())
        drawing.show_dimensions = not drawing.show_dimensions
        self.message = ""
        self.drawing_changed()

    # Method `GeometryView.fit()`:
    def fit(self) -> None:
        """Fit `content_box()` in the window."""
        # Twice: room kept in pixels (a letter's) is known only once
        # the zoom is near its last.
        for _ in range(2):
            self.fitInView(
                self.content_box(), Qt.AspectRatioMode.KeepAspectRatio
            )
        self.place_handles()

    # Method `GeometryView.shown_box()`:
    def shown_box(self) -> str:
        """Return what the view shows (`T.ge~4` #u38l): the drawing's
        box in sight, as `(x0, y0) (x1, y1)`, its corners in the
        drawing's units, lowest first.

        Returns:
        * (`str`): The box.
        """
        box: QRectF = self.mapToScene(self.viewport().rect()).boundingRect()
        return (
            f"{spot_text((box.left(), box.top()))}"
            f" {spot_text((box.right(), box.bottom()))}"
        )

    # Method `GeometryView.show_box()`:
    def show_box(self, shows: str) -> bool:
        """Show a box of the drawing whole, as large as the window
        lets it be (`T.ge~4` #u38l): what a recording's view showed,
        at whatever size this window is.

        Arguments:
        * `shows` (`str`): The box, as `shown_box()` writes it.

        Returns:
        * (`bool`): False when `shows` is not a box.
        """
        corners: list[str] = re.findall(r"\([^()]*\)", shows)
        spots: list[Point | None] = [read_spot(each) for each in corners]
        if len(spots) != 2 or spots[0] is None or spots[1] is None:
            return False
        low: Point = spots[0]
        high: Point = spots[1]
        self.fitInView(
            QRectF(QPointF(*low), QPointF(*high)).normalized(),
            Qt.AspectRatioMode.KeepAspectRatio,
        )
        self.place_handles()
        return True

    # Method `GeometryView.wheelEvent()`:
    @override
    def wheelEvent(self, event: QWheelEvent) -> None:
        """Zoom about the pointer, within `ZOOM_LIMITS`: the point
        under it stays under it.

        Arguments:
        * `event` (`QWheelEvent`): The wheel turned, where it was.
        """
        notches: float = event.angleDelta().y() / 120.0
        factor: float = ZOOM_PER_NOTCH**notches
        low: float
        high: float
        low, high = ZOOM_LIMITS
        wanted: float = min(max(self.zoom() * factor, low), high)
        factor = wanted / self.zoom()
        pointer: QPointF = event.position()
        held: QPointF = self.mapToScene(pointer.toPoint())
        self.scale(factor, factor)

        # Scroll so that the point held is back under the pointer.
        moved: QPointF = QPointF(self.mapFromScene(held)) - pointer
        self.horizontalScrollBar().setValue(
            self.horizontalScrollBar().value() + round(moved.x())
        )
        self.verticalScrollBar().setValue(
            self.verticalScrollBar().value() + round(moved.y())
        )
        self.place_handles()
        event.accept()

    # Method `GeometryView.start_pan()`:
    def start_pan(self, where: QPoint) -> None:
        """Start panning: empty space was pressed.

        Arguments:
        * `where` (`QPoint`): The press, in the view.
        """
        self.pan_from = where
        self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)

    # Method `GeometryView.pan_to()`:
    def pan_to(self, where: QPoint) -> bool:
        """Move the view with the pointer, while panning.

        Arguments:
        * `where` (`QPoint`): The pointer, in the view.

        Returns:
        * (`bool`): Whether it was panning.
        """
        if self.pan_from is None:
            return False
        moved: QPoint = where - self.pan_from
        self.pan_from = where
        horizontal = self.horizontalScrollBar()
        vertical = self.verticalScrollBar()
        horizontal.setValue(horizontal.value() - moved.x())
        vertical.setValue(vertical.value() - moved.y())
        return True

    # Method `GeometryView.end_pan()`:
    def end_pan(self) -> bool:
        """End a pan, the pointer an arrow again.

        Returns:
        * (`bool`): Whether it was panning.
        """
        if self.pan_from is None:
            return False
        self.pan_from = None
        self.viewport().unsetCursor()
        return True

    # Method `GeometryView.toggle_grid()`:
    def toggle_grid(self) -> None:
        """Show the grid, or hide it."""
        self.grid_shown = not self.grid_shown
        self.viewport().update()

    # Method `GeometryView.drawBackground()`:
    @override
    def drawBackground(
        self, painter: QPainter, exposed: QRectF | QRect
    ) -> None:
        """Draw the paper, the grid (if shown) and the axes."""
        super().drawBackground(painter, exposed)
        rect: QRectF = QRectF(exposed)
        scheme: theme.Colors = theme.colors()
        pen: QPen = QPen(QColor(scheme.quiet), THIN_PIXELS)
        pen.setCosmetic(True)

        # The grid under the axes.
        if self.grid_shown:
            self.draw_grid(painter, rect, pen)
        self.draw_axes(painter, rect, pen)

    # Method `GeometryView.draw_axes()`:
    def draw_axes(self, painter: QPainter, rect: QRectF, pen: QPen) -> None:
        """Draw the axes over the grid (none here).

        Arguments:
        * `painter` (`QPainter`): What draws.
        * `rect` (`QRectF`): The part of the scene to draw.
        * `pen` (`QPen`): A thin cosmetic pen, to recolor.
        """

    # Method `GeometryView.draw_grid()`:
    def draw_grid(self, painter: QPainter, rect: QRectF, pen: QPen) -> None:
        """Draw the grid lines crossing `rect`.

        Minor lines are faint, every `MAJOR_EVERY`th one less so.

        Arguments:
        * `painter` (`QPainter`): What draws.
        * `rect` (`QRectF`): The part of the scene to draw.
        * `pen` (`QPen`): A thin cosmetic pen, recolored here.
        """
        step: float = self.step()
        scheme: theme.Colors = theme.colors()
        minor: QColor = QColor(scheme.quiet)
        minor.setAlphaF(0.2)
        major: QColor = QColor(scheme.quiet)
        major.setAlphaF(0.45)

        # Vertical lines, then horizontal ones.
        line: int
        for line in range(
            math.floor(rect.left() / step), math.ceil(rect.right() / step) + 1
        ):
            pen.setColor(major if line % MAJOR_EVERY == 0 else minor)
            painter.setPen(pen)
            x: float = line * step
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
        for line in range(
            math.floor(rect.top() / step), math.ceil(rect.bottom() / step) + 1
        ):
            pen.setColor(major if line % MAJOR_EVERY == 0 else minor)
            painter.setPen(pen)
            y: float = line * step
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))


# Function `shifted()`:
def shifted(point: Point, by: Point) -> Point:
    """Return a point moved.

    Arguments:
    * `point` (`Point`): The point.
    * `by` (`Point`): How far.

    Returns:
    * (`Point`): The moved point.
    """
    return point[0] + by[0], point[1] + by[1]


# Function `rides()`:
def rides(anchor: str, moved: Moves) -> bool:
    """Tell whether a thing bound to an anchor moves with what moves.

    Arguments:
    * `anchor` (`str`): Its anchor's text.
    * `moved` (`Moves`): What moves.

    Returns:
    * (`bool`): Whether it does.
    """
    return rider_shift(Anchor.parse(anchor), moved, (1.0, 1.0)) != (0.0, 0.0)


# Function `distance_to()`:
def distance_to(point: Point, start: Point, end: Point) -> float:
    """Return how far a point is from a line segment.

    Arguments:
    * `point` (`Point`): The point.
    * `start` (`Point`): The segment's start.
    * `end` (`Point`): Its end.

    Returns:
    * (`float`): The distance.
    """
    dx: float = end[0] - start[0]
    dy: float = end[1] - start[1]
    size: float = dx * dx + dy * dy
    share: float = 0.0
    if size > 0.0:
        share = (
            (point[0] - start[0]) * dx + (point[1] - start[1]) * dy
        ) / size
        share = min(max(share, 0.0), 1.0)
    return math.hypot(
        point[0] - start[0] - share * dx, point[1] - start[1] - share * dy
    )


# Function `mark_path()`:
def mark_path(mark: Mark) -> QPainterPath:
    """Return a mark as a Qt path.

    Arguments:
    * `mark` (`Mark`): The mark.

    Returns:
    * (`QPainterPath`): Its path.
    """
    path: QPainterPath = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(x, y) for x, y in mark.points]))
    if mark.closed:
        path.closeSubpath()
    return path


# Class `LooksItem`:
class LooksItem(QGraphicsItem):
    """Everything a diagram shows, painted from its marks, with what
    is chosen outlined in the highlight colour.

    Attributes:
    * `view` (`GeometryView`): Its view, whose diagram it paints.
    """

    # Method `LooksItem.__init__()`:
    def __init__(self, view: GeometryView) -> None:
        """Make the item.

        Arguments:
        * `view` (`GeometryView`): Its view.
        """
        super().__init__()
        self.view: GeometryView = view

    # Method `LooksItem.boundingRect()`:
    @override
    def boundingRect(self) -> QRectF:
        """Return the marks' box with a margin."""
        low: Point
        high: Point
        low, high = bounds(self.view.look_marks())
        box: QRectF = QRectF(
            low[0] - MARGIN,
            low[1] - MARGIN,
            high[0] - low[0] + 2.0 * MARGIN,
            high[1] - low[1] + 2.0 * MARGIN,
        )
        # The halo too, out from what is chosen (`paint_halo()`).
        out: float = MARGIN + 2.0 * HALO_PIXELS / max(self.view.zoom(), 1e-9)
        path: QPainterPath | None
        for path in (self.view.chosen_path(), self.view.bound_path()):
            if path is not None:
                box = box.united(
                    path.boundingRect().adjusted(-out, -out, out, out)
                )
        return box

    # Method `LooksItem.paint()`:
    @override
    def paint(
        self,
        painter: QPainter,
        _option: QStyleOptionGraphicsItem,
        _widget: QWidget | None = None,
    ) -> None:
        """Paint the halo under what is chosen and, lighter, under what
        is bound to it (`T.ge~4` #q91); the marks, a chosen label's text
        bold; then outline what is chosen."""
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        chosen: QPainterPath | None = self.view.chosen_path()
        self.paint_halo(painter, self.view.bound_path(), BOUND_ALPHA)
        self.paint_halo(painter, chosen, HALO_ALPHA)
        mark: Mark
        for mark in self.view.look_marks():
            pen: QPen = QPen(Qt.PenStyle.NoPen)
            if mark.color:
                pen = QPen(QColor(mark.color), mark.width)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                dashes: tuple[float, ...] = DASHES[mark.line]
                if dashes:
                    pen.setDashPattern(
                        [max(each / mark.width, 0.01) for each in dashes]
                    )
            painter.setPen(pen)
            painter.setBrush(
                QBrush(QColor(mark.fill))
                if mark.fill
                else Qt.BrushStyle.NoBrush
            )
            painter.drawPath(mark_path(mark))
        self.paint_bold(painter)

        # What is chosen, outlined thick, the same width at any zoom.
        if chosen is not None:
            lit: QPen = QPen(self.view.palette().highlight().color(), 2.0)
            lit.setCosmetic(True)
            lit.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(lit)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(chosen)

    # Method `LooksItem.paint_halo()`:
    def paint_halo(
        self, painter: QPainter, path: QPainterPath | None, alpha: int
    ) -> None:
        """Paint a band along an outline, the same width at any zoom,
        in the circles' yellow, filled lightly too.

        Arguments:
        * `painter` (`QPainter`): Where.
        * `path` (`QPainterPath | None`): The outline; `None`: none.
        * `alpha` (`int`): How opaque (0-255).
        """
        if path is None:
            return
        colour: QColor = QColor(theme.colors().handle)
        colour.setAlpha(alpha)
        # Wider than the thickest line, so that it shows beside it.
        thickest: float = max(
            (mark.width for mark in self.view.look_marks() if mark.color),
            default=0.0,
        )
        band: QPen = QPen(
            colour,
            thickest + 2.0 * HALO_PIXELS / max(self.view.zoom(), 1e-9),
        )
        band.setCapStyle(Qt.PenCapStyle.RoundCap)
        band.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        inside: QColor = QColor(colour)
        inside.setAlpha(alpha // 3)
        painter.setPen(band)
        painter.setBrush(QBrush(inside))
        painter.drawPath(path)

    # Method `LooksItem.paint_bold()`:
    def paint_bold(self, painter: QPainter) -> None:
        """Draw each chosen label's text again, thicker: bold.

        Arguments:
        * `painter` (`QPainter`): Where.
        """
        kind: str
        index: int
        for kind, index in self.view.everything_chosen():
            if kind != LABEL or index >= len(self.view.drawing.labels):
                continue
            mark: Mark
            for mark in label_marks(self.view.drawing.labels[index]):
                if mark.color and not mark.fill:
                    pen: QPen = QPen(QColor(mark.color), mark.width * BOLD)
                    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                    painter.setPen(pen)
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawPath(mark_path(mark))

    # Method `LooksItem.refresh()`:
    def refresh(self) -> None:
        """Follow a change to the diagram."""
        self.prepareGeometryChange()
        self.update()


# Function `paint_handle()`:
def paint_handle(
    item: QGraphicsEllipseItem, view: GeometryView, painter: QPainter
) -> bool:
    """Draw a circle as its view says (`GeometryView.circle_look()`).

    Arguments:
    * `item` (`QGraphicsEllipseItem`): The circle.
    * `view` (`GeometryView`): Its view.
    * `painter` (`QPainter`): Where it is drawn.

    Returns:
    * (`bool`): Whether it was drawn; else the item draws itself.
    """
    look: tuple[str, bool] | None = view.circle_look(item)
    if look is None:
        return False
    colour: str
    filled: bool
    colour, filled = look
    paint_circle(painter, item.rect(), filled=filled, colour=colour)
    return True


# Class `LookHandle`:
class LookHandle(QGraphicsEllipseItem):
    """A circle on a point that can be dragged: a label's middle, an
    arrow's end, or an arrow's middle (`LINE`, smaller, as an edge's:
    it grabs the whole arrow, `T.ge~4` #q51).  The same size on screen
    at any zoom.

    Attributes:
    * `view` (`GeometryView`): Its view.
    * `kind` (`str`): `MIDDLE`, `START`, `END` or `LINE`.
    * `index` (`int`): Its corner's, label's or arrow's index.
    """

    # Method `LookHandle.__init__()`:
    def __init__(self, view: GeometryView, kind: str, index: int) -> None:
        """Make a handle.

        Arguments:
        * `view` (`GeometryView`): Its view.
        * `kind` (`str`): What it moves.
        * `index` (`int`): Which one.
        """
        size: float = HANDLE_PIXELS if kind == LINE else SQUARE_PIXELS
        super().__init__(-size / 2.0, -size / 2.0, size, size)
        self.view: GeometryView = view
        self.kind: str = kind
        self.index: int = index
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
        self.setZValue(2.0)
        self.setCursor(Qt.CursorShape.SizeAllCursor)

    # Method `LookHandle.paint()`:
    @override
    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        """Draw it as its view says (`R.ldr`)."""
        if not paint_handle(self, self.view, painter):
            super().paint(painter, option, widget)

    # Method `LookHandle.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Take the press (`GeometryView.grab_handle()`)."""
        self.view.grab_handle(self, event.scenePos())
        event.accept()

    # Method `LookHandle.mouseMoveEvent()`:
    @override
    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Move an arrow's end with the pointer (a label or an arrow's
        middle never gets here: the view drags what is chosen first)."""
        free: bool = bool(
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        )
        self.view.drag_handle(self, event.scenePos(), free=free)

    # Method `LookHandle.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """End the drag (`GeometryView.drop()`)."""
        self.view.drop()
        event.accept()


# Class `MiddleCircle`:
class MiddleCircle(QGraphicsEllipseItem):
    """A polygon's middle circle (`T.ge~4` #m64, #m68): well inside it
    (`geometry.polygon_middle()`), drawn apart from the corners' (white,
    a thick ring, a cross); a drag moves the whole polygon, as one
    change.

    Attributes:
    * `view` (`GeometryView`): Its view.
    * `index` (`int`): Its polygon's index.
    """

    # Method `MiddleCircle.__init__()`:
    def __init__(self, view: GeometryView, index: int) -> None:
        """Make a middle circle.

        Arguments:
        * `view` (`GeometryView`): Its view.
        * `index` (`int`): Its polygon's index.
        """
        size: float = MIDDLE_PIXELS
        super().__init__(-size / 2.0, -size / 2.0, size, size)
        self.view: GeometryView = view
        self.index: int = index
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
        # Over a label's handle: a label in a box sits in its middle
        # (`T.ge~4` #m51), and is dragged by its text.
        self.setZValue(2.1)
        self.setCursor(Qt.CursorShape.SizeAllCursor)

    # Method `MiddleCircle.paint()`:
    @override
    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        """Draw the circle as its view says (`R.ldr`), then a cross in
        it."""
        if not paint_handle(self, self.view, painter):
            super().paint(painter, option, widget)
        quarter: float = MIDDLE_PIXELS / 4.0
        painter.setPen(QPen(QColor(theme.colors().ink), 1.5))
        painter.drawLine(QPointF(-quarter, 0.0), QPointF(quarter, 0.0))
        painter.drawLine(QPointF(0.0, -quarter), QPointF(0.0, quarter))

    # Method `MiddleCircle.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Add the polygon to what is chosen, to drag all of it (the
        view moves it, `GeometryView.press_thing()`, `T.ge~4` #q52)."""
        self.view.press_thing((POLYGON, self.index), event.scenePos())
        event.accept()

    # Method `MiddleCircle.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """End the press: the view's release ends the drag, or lets
        the polygon go (`GeometryView.after_release()`)."""
        event.accept()


# Class `CornerCircle`:
class CornerCircle(QGraphicsEllipseItem):
    """A corner's circle, the same size on screen at any zoom
    (`T.ge~4` #m48a).

    Dragged, it moves its corner, snapped to the grid when [Snap] is
    on and Shift is not held, the whole drag one change; a click
    selects it.  A view's subclass may put it elsewhere than its
    corner (`to_corner()`, `from_corner()`).

    Attributes:
    * `view` (`GeometryView`): The view it is drawn in.
    * `index` (`int`): Its corner's index in the drawing.
    * `before` (`Geometry | None`): The drawing when a drag began
      (`None` between drags).
    * `was_chosen` (`bool`): Whether its corner was chosen before
      the press (`T.ge~4` #s02).
    """

    # Method `CornerCircle.__init__()`:
    def __init__(self, view: GeometryView, index: int) -> None:
        """Make the circle of one corner.

        Arguments:
        * `view` (`GeometryView`): The view it is drawn in.
        * `index` (`int`): Its corner's index in the drawing.
        """
        half: float = SQUARE_PIXELS / 2.0
        super().__init__(-half, -half, SQUARE_PIXELS, SQUARE_PIXELS)
        self.view: GeometryView = view
        self.index: int = index
        self.before: Geometry | None = None
        self.was_chosen: bool = False

        # Placed before it sends its moves, so placing it never snaps
        # its corner.
        self.setPos(
            self.from_corner(QPointF(*view.shown_drawing().points[index]))
        )
        flags: type[QGraphicsItem.GraphicsItemFlag] = (
            QGraphicsItem.GraphicsItemFlag
        )
        self.setFlag(flags.ItemIgnoresTransformations)
        self.setFlag(flags.ItemIsMovable)
        self.setFlag(flags.ItemSendsGeometryChanges)
        self.setZValue(2.0)
        self.setAcceptHoverEvents(True)

    # Method `CornerCircle.paint()`:
    @override
    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        """Draw it as its view says (`R.ldr`)."""
        if not paint_handle(self, self.view, painter):
            super().paint(painter, option, widget)

    # Method `CornerCircle.code()`:
    def code(self) -> int:
        """Return what selecting it puts in the selection.

        Returns:
        * (`int`): Its corner (a subclass's own code).
        """
        return self.index

    # Method `CornerCircle.to_corner()`:
    def to_corner(self, at: QPointF) -> QPointF:
        """Return where its corner goes when it is at a point.

        Arguments:
        * `at` (`QPointF`): Where it is.

        Returns:
        * (`QPointF`): Where its corner is (the same, here).
        """
        return QPointF(at)

    # Method `CornerCircle.from_corner()`:
    def from_corner(self, at: QPointF) -> QPointF:
        """Return where it sits for its corner at a point.

        Arguments:
        * `at` (`QPointF`): Its corner.

        Returns:
        * (`QPointF`): Where it sits (the same, here).
        """
        return QPointF(at)

    # Method `CornerCircle.shown()`:
    def shown(self) -> bool:
        """Tell whether it is shown (always, here).

        Returns:
        * (`bool`): True when shown.
        """
        return True

    # Method `CornerCircle.hoverEnterEvent()`:
    @override
    def hoverEnterEvent(self, event: QGraphicsSceneHoverEvent) -> None:
        """Light its corner."""
        self.view.light(self.index)
        super().hoverEnterEvent(event)

    # Method `CornerCircle.hoverLeaveEvent()`:
    @override
    def hoverLeaveEvent(self, event: QGraphicsSceneHoverEvent) -> None:
        """Put its corner out."""
        self.view.light(-1)
        super().hoverLeaveEvent(event)

    # Method `CornerCircle.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Select its corner, then start a drag (`T.ge~4` #s02: one
        chosen already is let go at the release, if not dragged)."""
        self.was_chosen = self.code() in self.view.chosen_points
        self.view.select_point(self.code())
        self.before = self.view.shown_drawing().snapshot()
        self.view.dragged = self.index
        super().mousePressEvent(event)

    # Method `CornerCircle.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """End a drag: remember it, if it moved the corner; else it was
        a click."""
        super().mouseReleaseEvent(event)
        before: Geometry | None = self.before
        self.before = None
        now: list[tuple[float, float]] = self.view.shown_drawing().points
        if before is not None and before.points != now:
            self.view.remember_before(before)
            self.view.corner_dropped(self)
            return
        self.view.dragged = -1
        if self.was_chosen:
            self.view.let_go_point(self.code())
        self.view.corner_clicked(self)

    # Method `CornerCircle.itemChange()`:
    @override
    def itemChange(
        self, change: QGraphicsItem.GraphicsItemChange, value: object
    ) -> object:
        """Snap a move, and move the corner with it."""
        if (
            change == QGraphicsItem.GraphicsItemChange.ItemPositionChange
            and isinstance(value, QPointF)
            and not self.view.placing
        ):
            free: bool = not self.view.snap_on or bool(
                QApplication.keyboardModifiers()
                & Qt.KeyboardModifier.ShiftModifier
            )
            moved: QPointF = value if free else snap(value, self.view.step())
            corner: QPointF = self.to_corner(moved)
            self.view.moving = self
            self.view.corner_moved(self.index, corner)
            self.view.moving = None
            return self.from_corner(corner)
        return super().itemChange(change, value)

    # Method `CornerCircle.place()`:
    def place(self) -> None:
        """Sit on its corner, without moving the corner."""
        if self.view.moving is self:
            return  # Qt puts it where its own move goes.
        self.setVisible(self.shown())
        at: QPointF = self.from_corner(
            QPointF(*self.view.shown_drawing().points[self.index])
        )
        if self.pos() != at:
            self.view.placing = True
            self.setPos(at)
            self.view.placing = False


# Class `EdgeHandle`:
class EdgeHandle(QGraphicsEllipseItem):
    """A small hollow circle in the middle of an edge (#59,
    `T.ge~4` #m48b).

    Dragged, it pulls out a new corner there, snapped as corners are,
    the whole drag one change; a click that does not move selects the
    edge (#231).  A view's subclass may put it elsewhere
    (`to_corner()`, `from_corner()`).

    Attributes:
    * `view` (`GeometryView`): The view it is drawn in.
    * `index` (`int`): The corner its edge leaves.
    * `end` (`int`): The corner its edge reaches, in its polygon
      (`T.sa~6.11` #797).
    * `before` (`Geometry | None`): The drawing when a drag began.
    * `added` (`int`): The new corner's index during a drag (`-1`
      before the pointer moves).
    """

    # Method `EdgeHandle.__init__()`:
    def __init__(self, view: GeometryView, edge: Edge) -> None:
        """Make the handle of one edge.

        Arguments:
        * `view` (`GeometryView`): The view it is drawn in.
        * `edge` (`Edge`): The corners it leaves and reaches (#797).
        """
        half: float = HANDLE_PIXELS / 2.0
        super().__init__(-half, -half, HANDLE_PIXELS, HANDLE_PIXELS)
        self.view: GeometryView = view
        self.index: int = edge[0]
        self.end: int = edge[1]
        self.before: Geometry | None = None
        self.added: int = -1
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
        self.setZValue(1.5)

    # Method `EdgeHandle.paint()`:
    @override
    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionGraphicsItem,
        widget: QWidget | None = None,
    ) -> None:
        """Draw it as its view says (`R.ldr`)."""
        if not paint_handle(self, self.view, painter):
            super().paint(painter, option, widget)

    # Method `EdgeHandle.to_corner()`:
    def to_corner(self, at: QPointF) -> QPointF:
        """Return where a new corner goes when pulled to a point.

        Arguments:
        * `at` (`QPointF`): Where it is pulled.

        Returns:
        * (`QPointF`): Where the corner is (the same, here).
        """
        return QPointF(at)

    # Method `EdgeHandle.from_corner()`:
    def from_corner(self, at: QPointF) -> QPointF:
        """Return where it sits for a point of its edge.

        Arguments:
        * `at` (`QPointF`): The point.

        Returns:
        * (`QPointF`): Where it sits (the same, here).
        """
        return QPointF(at)

    # Method `EdgeHandle.shown()`:
    def shown(self, length: float, _middle: QPointF) -> bool:
        """Tell whether it is shown: on an edge long enough on screen.

        Arguments:
        * `length` (`float`): The edge's length on screen (pixels).
        * `_middle` (`QPointF`): The edge's middle.

        Returns:
        * (`bool`): True when shown.
        """
        return length >= HANDLE_EDGE_PIXELS

    # Method `EdgeHandle.place()`:
    def place(self) -> None:
        """Sit in the middle of its edge, hidden when it is short."""
        points: list[tuple[float, float]] = self.view.shown_drawing().points
        x0: float
        y0: float
        x1: float
        y1: float
        x0, y0 = points[self.index]
        x1, y1 = points[self.end]
        middle: QPointF = QPointF((x0 + x1) / 2.0, (y0 + y1) / 2.0)
        self.setPos(self.from_corner(middle))
        length: float = math.hypot(x1 - x0, y1 - y0) * self.view.zoom()
        self.setVisible(self.shown(length, middle))

    # Method `EdgeHandle.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Get ready to pull out a corner."""
        self.before = self.view.shown_drawing().snapshot()
        self.added = -1
        event.accept()

    # Method `EdgeHandle.mouseMoveEvent()`:
    @override
    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Pull out the new corner (made at the first move)."""
        where: QPointF = event.scenePos()
        free: bool = not self.view.snap_on or bool(
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        )
        if not free:
            where = snap(where, self.view.step())
        corner: QPointF = self.to_corner(where)
        if self.added < 0:
            self.added = self.view.shown_drawing().insert(
                (corner.x(), corner.y()), (self.index, self.end)
            )
        self.view.dragged = self.added
        self.view.pull_corner(self.added, corner)
        self.setPos(self.from_corner(corner))

    # Method `EdgeHandle.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, _event: QGraphicsSceneMouseEvent) -> None:
        """End the pull: remember it; or, if it never moved, choose
        the edge, or let it go if it was (`T.ge~4` #s02)."""
        before: Geometry | None = self.before
        self.before = None
        if before is not None and self.added >= 0:
            self.view.remember_before(before)
            self.view.corner_added(self.added)
        elif (self.index, self.end) in self.view.chosen_edges:
            self.view.let_go_edge((self.index, self.end))
        elif before is not None:
            self.view.select_edge((self.index, self.end))


# The buttons, each by its word, then in their tabs.
BUTTON_WORDS: tuple[str, ...] = (
    "Undo",
    "Redo",
    "Delete",
    "Fit",
    "Grid",
    "Snap",
    "Names",
    "Middles",
    "New Box",
    "New Circle",
    "New Label",
    "Set Text",
    "New Arrow",
    "Duplicate",
    "Rounded",
    "Line",
    "Heads",
    "Width +",
    "Width -",
    "Font +",
    "Font -",
    "Italic",
    "New Letter",
    "Show in Page",
    *(f"Ink {name}" for name in INKS),
    *(f"Fill {name}" for name in FILLS),
)
# The modes showing the drawing as its light and its dark `.svg`, look
# only (`T.ge~4` #q53, #s34, #s46).
LIGHT_MODE: str = "Light Preview"
DARK_MODE: str = "Dark Preview"

# [Show in Page]: the diagram's page, in its window's Preview (`T.ge~4`
# #u16), and why it is greyed for a drawing with no file.
SHOW_WORD: str = "Show in Page"
NO_FILE: str = "Not in a file: no page shows it"

BUTTON_TABS: tuple[tuple[str, tuple[str, ...]], ...] = (
    # Look only (`T.ge~4` #q53, #s34): the drawing as its `.svg`s.
    (LIGHT_MODE, (SHOW_WORD,)),
    (DARK_MODE, (SHOW_WORD,)),
    (
        "Most Common",
        (
            "Undo",
            "Redo",
            "Delete",
            "Duplicate",
            "New Box",
            "New Label",
            "New Arrow",
            "Fit",
        ),
    ),
    (
        "Draw",
        (
            "New Box",
            "New Circle",
            "New Label",
            "New Arrow",
            "Delete",
            "Duplicate",
            "Line",
            "Rounded",
            "Heads",
            "Width +",
            "Width -",
            "Font +",
            "Font -",
            "Italic",
        ),
    ),
    ("Ink", tuple(f"Ink {name}" for name in INKS)),
    ("Fill", tuple(f"Fill {name}" for name in FILLS)),
    ("View", ("Grid", "Snap", "Names", "Middles", "Fit")),
    ("Letters", ("New Letter",)),
)

# The buttons that change the diagram, greyed while it is read only.
CHANGE_WORDS: tuple[str, ...] = tuple(
    word
    for word in BUTTON_WORDS
    if word not in ("Fit", "Grid", "Snap", "Names", "Middles", SHOW_WORD)
)


# What each button does, shown on the message line while the pointer
# rests on it (`T.ge~4` #o98b).
BUTTON_HELP: dict[str, str] = {
    "Undo": "undo the last change to the drawing.",
    "Redo": "redo the change just undone.",
    "Delete": "delete what is chosen.",
    "Fit": "zoom and pan so that the whole drawing shows.",
    "Grid": "show or hide the grid.",
    "Snap": "drags snap to the grid, or move freely.",
    "Names": "show or hide the names of corners, shapes, labels and arrows.",
    "Middles": "show or hide the circle in the middle of each box.",
    "New Box": "add a box.",
    "New Circle": "add a circle.",
    "New Label": "add a label saying what the Text: field holds.",
    "Set Text": "give the chosen label the Text: field's words (Enter"
    " in the field does the same).",
    "New Arrow": "add an arrow.",
    "Duplicate": "copy what is chosen, beside it.",
    "Rounded": "change how round the chosen boxes' corners are.",
    "Line": "change the chosen lines' style: solid, dashed or dotted.",
    "Heads": "change the chosen arrows' heads.",
    "Width +": "make the chosen lines wider.",
    "Width -": "make the chosen lines narrower.",
    "Font +": "make the chosen text larger.",
    "Font -": "make the chosen text smaller.",
    "Italic": "make the chosen text italic, or upright again.",
    "New Letter": "add a letter to the letters table.",
    SHOW_WORD: "show the page this diagram belongs to, in its"
    " window's Preview, scrolled to the drawing.",
    **{
        f"Ink {name}": f"draw what is chosen in {name.lower()}."
        for name in INKS
    },
    **{
        f"Fill {name}": (
            "leave the chosen boxes unfilled."
            if name == "None"
            else f"fill the chosen boxes with {name.lower()}."
        )
        for name in FILLS
    },
}

# How near a corner or an edge counts as on it, on the screen (`T.ge~4`
# #q96).
REACH_PIXELS: float = 6.0


# The buttons every mode needs, on the tab line (`T.ge~4` #q68).
ALWAYS_WORDS: tuple[str, ...] = ("Undo", "Redo", "Delete", "Fit")

# The buttons that stay down while on.
TOGGLE_WORDS: tuple[str, ...] = (
    "Grid",
    "Snap",
    "Names",
    "Middles",
)

# A spot as a gesture names it (`T.ge~4` #m72): `(x, y)`, or
# `background (x, y)` as the outline editor's recordings write it.
SPOT: re.Pattern[str] = re.compile(
    r"^(?:background )?\((?P<x>[^,()]+),(?P<y>[^,()]+)\)$"
)

# Places kept in a spot a gesture names (`T.ge~4` #u38j).
SPOT_PLACES: int = 3


# Function `spot_text()`:
def spot_text(point: Point) -> str:
    """Return a point as a gesture names it: `(x, y)`, in the drawing's
    units from its origin, to `SPOT_PLACES` places (`T.ge~4` #u38j).

    Arguments:
    * `point` (`Point`): The point.

    Returns:
    * (`str`): The text.
    """
    x: float = round(point[0], SPOT_PLACES) + 0.0  # No `-0`.
    y: float = round(point[1], SPOT_PLACES) + 0.0
    return f"({x:g}, {y:g})"


# Function `read_spot()`:
def read_spot(text: str) -> Point | None:
    """Read a point as `spot_text()` writes it.

    Arguments:
    * `text` (`str`): The text.

    Returns:
    * (`Point | None`): The point; None when it is not one.
    """
    found: re.Match[str] | None = SPOT.match(text.strip())
    if found is None:
        return None
    try:
        return float(found.group("x")), float(found.group("y"))
    except ValueError:
        return None


# Function `middle_of()`:
def middle_of(start: Point, end: Point) -> Point:
    """Return the point halfway between two.

    Arguments:
    * `start` (`Point`): One end.
    * `end` (`Point`): The other.

    Returns:
    * (`Point`): The middle.
    """
    return (start[0] + end[0]) / 2.0, (start[1] + end[1]) / 2.0


# The letters table's most height, in pixels: the drawing takes the
# rest.
LETTERS_HEIGHT: int = 160

# The open editors, for their MCP calls (`editor_exposed.py`).
OPEN: weakref.WeakSet[GeometryEditor] = weakref.WeakSet()

# Told of each editor as it is made (`T.ge~4` #u34): MCP names it
# then, so that a replay names its editors as the run did.
MADE: list[Callable[[GeometryEditor], object]] = []


# Function `_show_nowhere()`:
def _show_nowhere(_path: Path) -> None:
    """Show no page: an editor no panel holds (`T.ge~4` #u16).

    Arguments:
    * `_path` (`Path`): The diagram's file (unused).
    """


# Class `GeometryEditor`:
# An editor holds its buttons, view, file and text field together,
# and answers MCP's calls (R0902, R0904).
# pylint: disable-next=too-many-instance-attributes,too-many-public-methods
class GeometryEditor(QWidget):
    """An editor's window: its buttons in tabs over a status line,
    then what a subclass adds (the drawing, its tables).

    The class attributes name the buttons; a subclass sets its own.

    Attributes:
    * `button_words` (`tuple[str, ...]`): Every button's word, in
      order (a class attribute).
    * `button_tabs_words` (`tuple[tuple[str, tuple[str, ...]], ...]`):
      Each tab's title and its buttons' words (a class attribute).
    * `checkable_words` (`tuple[str, ...]`): The buttons that stay
      down (a class attribute).
    * `checked_words` (`tuple[str, ...]`): Those down at first (a
      class attribute).
    * `change_words` (`tuple[str, ...]`): The buttons that change
      the drawing, greyed while it is read only (a class attribute).
    * `button_actions` (`dict[str, QAction]`): What each button does,
      by its word; its state is the buttons'.
    * `buttons` (`dict[str, QToolButton]`): Each word's first button.
    * `always_words` (`tuple[str, ...]`): The buttons every mode
      needs, on the tab line's right, never in a tab (`T.ge~4` #q68;
      a class attribute).
    * `editor_kind` (`str`): The editor's kind, for its kept tabs
      (#q73; a class attribute).
    * `first_mode` (`str`): The mode open at first, with none kept
      ("": the first tab; a class attribute).
    * `look_only_modes` (`tuple[str, ...]`): The modes in which
      nothing changes (a class attribute).
    * `picture` (`QSvgWidget`): The drawing as its `.svg`, in [Light
      Preview] or [Dark Preview] (`T.ge~4` #q53, #s34).
    * `show_in_page` (`Callable[[Path], None]`): Shows the
      diagram's page in its window's Preview ([Show in Page], set by
      the panel holding it, `T.ge~4` #u16).
    * `stack` (`QStackedWidget`): The view, or the picture (a
      subclass that `draws_itself` makes its own).
    * `held_read_only` (`bool`): Read only whatever the mode (the
      file's, or the caller's).
    * `as_loaded` (`tuple[str, str]`): The drawing's text and its
      file's as it was opened, so that a file not changed is not
      written again, an older format not upgraded by a mere choice
      (`T.ge~4` #u51).
    * `mode_tabs` (`ModeTabs`): The modes' tabs, one open (#q58).
    * `mode_pages` (`ShownStack`): Each mode's controls, the open
      one's shown.
    * `tab_row` (`FlowLayout`): The tab line: the tabs, then the
      `always_words` buttons, wrapping under them when narrow.
    * `always_row` (`QHBoxLayout`): The `always_words` buttons.
    * `status` (`MessageLine`): The message line, under the open
      mode's controls: a refusal red, what a button does while the
      pointer rests on it (`T.ge~4` #q61, #o98b).
    * `button_help` (`dict[str, str]`): What each button does, by
      its word, for the message line (a class attribute).
    * `vertex_name` (`QLineEdit`): The chosen corner's name, renamed
      by typing (#795, `T.ge~4` #m48i); a subclass puts it in a row
      (`add_vertex_name()`).
    * `read_only` (`bool`): True while nothing may be changed.
    * `layout_box` (`QVBoxLayout`): The window's column, a subclass
      adding its parts under the status line.
    * `letters` (`LettersTable`): The diagram's letters, under its
      drawing (`T.ge~4` #m81; not made when a subclass `draws_itself`,
      whose own table is a subclass of it).
    """

    button_words: ClassVar[tuple[str, ...]] = BUTTON_WORDS
    button_tabs_words: ClassVar[tuple[tuple[str, tuple[str, ...]], ...]] = (
        BUTTON_TABS
    )
    checkable_words: ClassVar[tuple[str, ...]] = TOGGLE_WORDS
    checked_words: ClassVar[tuple[str, ...]] = ("Grid", "Snap", "Middles")
    change_words: ClassVar[tuple[str, ...]] = CHANGE_WORDS
    always_words: ClassVar[tuple[str, ...]] = ALWAYS_WORDS
    button_help: ClassVar[dict[str, str]] = BUTTON_HELP
    editor_kind: ClassVar[str] = "diagram"
    first_mode: ClassVar[str] = "Most Common"
    look_only_modes: ClassVar[tuple[str, ...]] = (LIGHT_MODE, DARK_MODE)
    draws_itself: ClassVar[bool] = False

    # Method `GeometryEditor.__init__()`:
    # The editor builds all of its widgets here, in order (R0915).
    # pylint: disable-next=too-many-statements
    def __init__(
        self,
        drawing: Geometry | None = None,
        *,
        path: Path | None = None,
        read_only: bool = False,
    ) -> None:
        """Make the window's column: the button tabs (filled by
        `make_buttons()`) over the status line; then, unless a
        subclass `draws_itself`, the drawing's view (`T.ge~4` #S7: the
        diagram editor folded in).

        Arguments:
        * `drawing` (`Geometry | None`): The drawing (an empty
          diagram when `None`).
        * `path` (`Path | None`): Its file, rewritten after every
          change.
        * `read_only` (`bool`): Whether it may not be changed.
        """
        super().__init__()
        self.vertex_name: QLineEdit = QLineEdit()
        self.read_only: bool = False
        self.layout_box: QVBoxLayout = QVBoxLayout(self)
        self.layout_box.setContentsMargins(0, 0, 0, 0)

        # The tab line, then the open mode's controls (`T.ge~4` #S3).
        tab_line: QWidget = QWidget()
        self.tab_row: FlowLayout = FlowLayout(tab_line)
        self.tab_row.setContentsMargins(2, 2, 2, 0)
        self.mode_tabs: ModeTabs = ModeTabs(
            [title for title, _words in self.button_tabs_words]
        )
        self.tab_row.addWidget(self.mode_tabs)
        always: QWidget = QWidget()
        self.always_row: QHBoxLayout = QHBoxLayout(always)
        self.always_row.setContentsMargins(0, 0, 0, 0)
        self.always_row.setSpacing(2)
        self.tab_row.addWidget(always)
        self.layout_box.addWidget(tab_line)
        self.mode_pages: ShownStack = ShownStack()
        self.mode_pages.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum
        )
        self.layout_box.addWidget(self.mode_pages)
        self.status: MessageLine = MessageLine()
        hover_text.watch()
        self.layout_box.addWidget(self.status)
        self.button_actions: dict[str, QAction] = {}
        self.buttons: dict[str, QToolButton] = {}
        self.path: Path | None = path
        self.picture: QSvgWidget = QSvgWidget()
        self.picture.installEventFilter(self)
        self.held_read_only: bool = False
        self.as_loaded: tuple[str, str] = ("", "")
        if self.draws_itself:
            return

        # The drawing, its view and the label text field.
        self.drawing: Geometry = Diagram() if drawing is None else drawing
        self.setWindowTitle(
            "Diagram Editor" if path is None else f"Diagram Editor: {path}"
        )
        self.view: GeometryView = GeometryView(self.drawing)
        self.view.changed = self.save
        self.text: QLineEdit = QLineEdit()
        self.text.setPlaceholderText("Label text")
        self.text.returnPressed.connect(self.give_text)

        # Its letters, under the drawing (`T.ge~4` #m81).
        self.letters: LettersTable = LettersTable(
            self.drawing, save=self.letters_changed
        )
        self.letters.setMaximumHeight(LETTERS_HEIGHT)
        self.letters.fill_table()
        self.make_buttons()
        self.add_text_line()
        self.stack: QStackedWidget = QStackedWidget()
        self.stack.addWidget(self.view)
        self.stack.addWidget(self.picture)
        self.layout_box.addWidget(self.stack, 1)
        self.layout_box.addWidget(self.letters)
        self.set_read_only(read_only)
        self.as_loaded = (self.drawing_text(), self.file_text())

        # [Show in Page] is the panel's to wire (`T.ge~4` #u16).
        self.show_in_page: Callable[[Path], None] = _show_nowhere
        self.show_buttons()
        self.resize(800, 600)
        OPEN.add(self)
        told: Callable[[GeometryEditor], object]
        for told in MADE:
            told(self)

    # Method `GeometryEditor.exposed_state()`:
    def exposed_state(self) -> str:
        """Return what the editor holds, for MCP's `state` (`T.ge~4`
        #m72): what is chosen, its status, and the drawing's file
        text.

        Returns:
        * (`str`): The lines.
        """
        chosen: tuple[str, int] | None = self.view.chosen
        return "\n".join(
            [
                "chosen: "
                + (
                    "nothing"
                    if chosen is None
                    else f"{chosen[0]} {chosen[1] + 1}"
                ),
                f"status: {self.status.text()}",
                f"mode: {self.mode()}",
                f"read only: {'yes' if self.read_only else 'no'}",
                diagram_text(self.drawing),
            ]
        )

    # Method `GeometryEditor.exposed_point()`:
    def exposed_point(self, target: str) -> QPointF:
        """Return where a gesture's target is, for MCP's `click` and
        `drag` (#m72): here `(x, y)` (or `background (x, y)`), in the
        drawing's steps; a subclass names more, and checks that what
        is there is what is named.

        Arguments:
        * `target` (`str`): The target.

        Returns:
        * (`QPointF`): Its drawing point.

        Raises:
        * `ExposedError`: When it names nothing.
        """
        return self.exposed_drop(target)

    # Method `GeometryEditor.exposed_drop()`:
    def exposed_drop(self, target: str) -> QPointF:
        """Return where a drag's drop is (#m72), as `exposed_point()`
        reads it, but not checked against what is there.

        Arguments:
        * `target` (`str`): The drop.

        Returns:
        * (`QPointF`): Its drawing point.

        Raises:
        * `ExposedError`: When it is not `(x, y)`.
        """
        found: re.Match[str] | None = SPOT.match(target.strip())
        if found is None:
            raise ExposedError(f"`{target}` is not `(x, y)`")
        try:
            return QPointF(float(found.group("x")), float(found.group("y")))
        except ValueError as error:
            raise ExposedError(f"`{target}` has a bad number") from error

    # Method `GeometryEditor.letters_changed()`:
    def letters_changed(self) -> None:
        """A letter changed in the table: draw its dimensions again and
        save."""
        self.view.refresh()
        self.save()

    # Method `GeometryEditor.view_shown()`:
    def view_shown(self) -> GeometryView:
        """Return the editor's view.

        Returns:
        * (`GeometryView`): `view`.
        """
        return self.view

    # Method `GeometryEditor.lock_changes()`:
    def lock_changes(self, read_only: bool) -> None:
        """Refuse every change, or allow them (`T.ge~4` #m48k): the
        view refuses drags, the changing buttons and the corner's name
        are greyed.

        Arguments:
        * `read_only` (`bool`): True to refuse.
        """
        self.read_only = read_only
        self.view_shown().read_only = read_only
        self.view_shown().show_read_only()
        self.grey_changes(read_only)
        self.show_vertex_name()

    # Method `GeometryEditor.add_vertex_name()`:
    def add_vertex_name(self, row: FlowLayout) -> None:
        """Add the chosen corner's name to a row of buttons (#795):
        shown when one corner is chosen, renamed by typing a new one
        and pressing Enter.

        Arguments:
        * `row` (`FlowLayout`): The row; the label and the name wrap
          together.
        """
        pair: QWidget = QWidget()
        both: QHBoxLayout = QHBoxLayout(pair)
        both.setContentsMargins(0, 0, 0, 0)
        both.addWidget(QLabel("Vertex:"))
        self.vertex_name.setMaximumWidth(90)
        self.vertex_name.setToolTip(
            "The chosen corner's name: type a new one and press Enter."
        )
        self.vertex_name.returnPressed.connect(self.rename_vertex)
        both.addWidget(self.vertex_name)
        row.addWidget(pair)

    # Method `GeometryEditor.chosen_corner()`:
    def chosen_corner(self) -> int:
        """Return the one corner chosen, else -1.

        Returns:
        * (`int`): Its index, or -1 unless one corner is chosen.
        """
        count: int = len(self.view_shown().shown_drawing().points)
        corners: set[int] = {
            code
            for code in self.view_shown().chosen_points
            if 0 <= code < count
        }
        return corners.pop() if len(corners) == 1 else -1

    # Method `GeometryEditor.show_vertex_name()`:
    def show_vertex_name(self) -> None:
        """Show the chosen corner's name, unless it is being typed
        (#795); with no corner (or several) chosen, nothing."""
        corner: int = self.chosen_corner()
        self.vertex_name.setEnabled(corner >= 0 and not self.read_only)
        if not self.vertex_name.hasFocus() or corner < 0:
            names: list[str] = self.view_shown().shown_drawing().names
            self.vertex_name.setText(names[corner] if corner >= 0 else "")

    # Method `GeometryEditor.rename_vertex()`:
    def rename_vertex(self) -> None:
        """[Enter] in the vertex name: rename the chosen corner (#795);
        a refusal is said in the status line and the name kept to be
        fixed."""
        corner: int = self.chosen_corner()
        view: GeometryView = self.view_shown()
        if corner >= 0 and view.rename_corner(
            corner, self.vertex_name.text().strip()
        ):
            view.setFocus()
        self.show_message()

    # Method `GeometryEditor.show_message()`:
    def show_message(self) -> None:
        """Show the view's last refusal (or what is chosen) on the
        status line; [Undo] and [Redo] only when there is something to
        undo or redo."""
        history: History[Geometry] = self.view.geometry_history
        changes: bool = not self.read_only
        self.button_actions["Undo"].setEnabled(changes and bool(history.done))
        self.button_actions["Redo"].setEnabled(
            changes and bool(history.undone)
        )
        chosen: tuple[str, int] | None = self.view.chosen
        said: str = self.view.message
        if not said and chosen is not None:
            said = f"Chosen: {chosen[0]} {chosen[1] + 1}"
            if chosen[0] == LABEL:
                self.text.setText(self.drawing.labels[chosen[1]].text)
        self.status.say(said, problem=bool(self.view.message))
        if "Set Text" in self.buttons:
            self.show_set_text()
        self.show_vertex_name()

    # Method `GeometryEditor.button_label()`:
    def button_label(self, word: str) -> str:
        """Return the text a button shows (its word here).

        Arguments:
        * `word` (`str`): The button's word.

        Returns:
        * (`str`): Its text.
        """
        return word

    # Method `GeometryEditor.button_does()`:
    def button_does(self) -> dict[str, Callable[[], None]]:
        """Return what each button does, by its word.

        Returns:
        * (`dict[str, Callable[[], None]]`): The actions.
        """
        does: dict[str, Callable[[], None]] = {
            "Undo": self.view.undo,
            "Redo": self.view.redo,
            "Delete": self.view.delete_chosen,
            "Fit": self.view.fit,
            "Grid": self.view.toggle_grid,
            "Names": self.view.toggle_names,
            "Middles": self.view.toggle_middles,
            "Snap": self.toggle_snap,
            "New Box": self.view.new_box,
            "New Circle": self.view.new_circle,
            "New Label": self.new_label,
            "Set Text": self.give_text,
            "New Arrow": self.view.new_arrow,
            "Duplicate": self.view.duplicate,
            "Rounded": self.view.cycle_rounding,
            "Line": self.view.cycle_line,
            "Heads": self.view.cycle_heads,
            "Width +": partial(self.view.grow_width, 1),
            "Width -": partial(self.view.grow_width, -1),
            "Font +": partial(self.view.grow_text, 1),
            "Font -": partial(self.view.grow_text, -1),
            "Italic": self.view.toggle_italic,
            "New Letter": self.letters.new_letter,
            SHOW_WORD: self.press_show_in_page,
        }
        name: str
        color: str
        for name, color in INKS.items():
            does[f"Ink {name}"] = partial(self.view.set_ink, color)
        for name, color in FILLS.items():
            does[f"Fill {name}"] = partial(self.view.set_fill, color)
        return does

    # Method `GeometryEditor.add_text_line()`:
    def add_text_line(self) -> None:
        """Put "Text:", its field and [Set Text] on the tab line, shown
        in every mode (`T.ge~4` #q88): [New Label] and [Set Text] take
        the field's words."""
        line: QWidget = QWidget()
        row: QHBoxLayout = QHBoxLayout(line)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        row.addWidget(QLabel("Text:"))
        self.text.setMinimumWidth(120)
        row.addWidget(self.text)
        button: QToolButton = self.tool_button("Set Text")
        row.addWidget(button)
        self.buttons["Set Text"] = button
        self.tab_row.addWidget(line)

    # Method `GeometryEditor.show_set_text()`:
    def show_set_text(self) -> None:
        """Grey [Set Text] unless a label is chosen and the drawing may
        change, its tooltip saying why (`R.ldr`)."""
        why: str = ""
        if self.read_only:
            why = self.view.read_only_message
        elif all(kind != LABEL for kind, _ in self.view.everything_chosen()):
            why = "Choose a label first."
        self.button_actions["Set Text"].setEnabled(not why)
        self.buttons["Set Text"].setToolTip(why)

    # Method `GeometryEditor.fill_tab()`:
    def fill_tab(self, title: str, row: FlowLayout) -> None:
        """Add the chosen corner's name to [Draw]'s row.

        Arguments:
        * `title` (`str`): The tab's title.
        * `row` (`FlowLayout`): Its row.
        """
        if title == "Draw":
            self.add_vertex_name(row)

    # Method `GeometryEditor.make_buttons()`:
    def make_buttons(self) -> None:
        """Make the buttons: each word one `QAction`, shown as a button
        on every tab listing it, so that its checked and enabled state
        is the same on all of them; the `always_words` on the tab
        line, whatever the mode (`T.ge~4` #q68)."""
        word: str
        for word in self.button_words:
            self.button_actions[word] = QAction(self.button_label(word), self)
        for word in self.checkable_words:
            self.button_actions[word].setCheckable(True)
        for word in self.checked_words:
            self.button_actions[word].setChecked(True)

        # The buttons every mode needs, on the tab line.
        button: QToolButton
        for word in self.always_words:
            button = self.tool_button(word)
            self.always_row.addWidget(button)
            self.buttons[word] = button

        # Each mode a row of buttons, wrapping onto more lines when
        # narrow; `buttons` keeps a word's first.
        title: str
        words: tuple[str, ...]
        for title, words in self.button_tabs_words:
            page: QWidget = QWidget()
            row: FlowLayout = FlowLayout(page)
            row.setContentsMargins(2, 2, 2, 2)
            for word in words:
                if word in self.always_words:
                    continue
                button = self.tool_button(word)
                row.addWidget(button)
                self.buttons.setdefault(word, button)
            self.fill_tab(title, row)
            self.mode_pages.addWidget(page)

        # The kept order and mode (#q63); a click shows its mode's
        # controls, a refusal is said.
        self.mode_tabs.on_change = self.mode_changed
        self.mode_tabs.on_move = self.keep_tabs
        self.mode_tabs.on_refused = self.say_problem
        order: list[str]
        focus: str
        order, focus = kept_tabs.kept(self.editor_kind)
        self.mode_tabs.restore(order, focus or self.first_mode)
        self.show_mode()

        # What each button does.
        does_it: Callable[[], None]
        for word, does_it in self.button_does().items():
            self.button_actions[word].triggered.connect(does_it)

    # Method `GeometryEditor.tool_button()`:
    def tool_button(self, word: str) -> QToolButton:
        """Return a new button for a word's action.

        Arguments:
        * `word` (`str`): The button's word.

        Returns:
        * (`QToolButton`): The button, taking no keyboard focus.
        """
        button: QToolButton = QToolButton()
        button.setDefaultAction(self.button_actions[word])
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.status.watch(button, self.help_of(word))
        return button

    # Method `GeometryEditor.help_of()`:
    def help_of(self, word: str) -> str:
        """Return what a button does, as the message line shows it
        while the pointer rests on it (#o98b).

        Arguments:
        * `word` (`str`): The button's word.

        Returns:
        * (`str`): `[LABEL]: what it does`; the label alone when no
          help is written.
        """
        label: str = f"[{self.button_label(word)}]"
        does: str = self.button_help.get(word, "")
        return f"{label}: {does}" if does else label

    # Method `GeometryEditor.say_problem()`:
    def say_problem(self, problem: str) -> None:
        """Say a problem on the message line, in red (#q61).

        Arguments:
        * `problem` (`str`): The problem.
        """
        self.status.say(problem, problem=True)

    # Method `GeometryEditor.mode()`:
    def mode(self) -> str:
        """Return the mode: the open tab's name.

        Returns:
        * (`str`): Its name.
        """
        return self.mode_tabs.focused()

    # Method `GeometryEditor.show_mode()`:
    def show_mode(self) -> None:
        """Show the open mode's controls."""
        titles: list[str] = [title for title, _ in self.button_tabs_words]
        self.mode_pages.setCurrentIndex(titles.index(self.mode()))

    # Method `GeometryEditor.mode_changed()`:
    def mode_changed(self, _mode: str) -> None:
        """A tab is clicked: its controls show, and it is kept.

        Arguments:
        * `_mode` (`str`): The new mode (unused: `mode()` says it).
        """
        self.status.clear_problem()
        self.show_mode()
        self.keep_tabs()
        self.apply_mode()

    # Method `GeometryEditor.keep_tabs()`:
    def keep_tabs(self) -> None:
        """Keep the tabs' order and the mode for the next run (#q63)."""
        order: list[str]
        focus: str
        order, focus = self.mode_tabs.policy.kept(self.mode_tabs.strip)
        kept_tabs.keep(self.editor_kind, order, focus)

    # Method `GeometryEditor.grey_changes()`:
    def grey_changes(self, read_only: bool) -> None:
        """Grey the buttons that change the drawing while it is read
        only, or ungrey them.

        Arguments:
        * `read_only` (`bool`): Whether it is read only.
        """
        word: str
        for word in self.change_words:
            self.button_actions[word].setEnabled(not read_only)

    # Method `GeometryEditor.toggle_snap()`:
    def toggle_snap(self) -> None:
        """[Snap]: drags snap to the grid, or move freely."""
        self.view.snap_on = self.button_actions["Snap"].isChecked()

    # Method `GeometryEditor.new_label()`:
    def new_label(self) -> None:
        """[New Label]: a label saying what the text field holds."""
        self.view.new_label(self.text.text())

    # Method `GeometryEditor.give_text()`:
    def give_text(self) -> None:
        """Enter in the text field: the chosen label says it."""
        self.view.set_text(self.text.text())

    # Method `GeometryEditor.set_read_only()`:
    def set_read_only(self, read_only: bool) -> None:
        """Refuse every change, or allow them.

        Arguments:
        * `read_only` (`bool`): Whether it is read only.
        """
        if self.path is not None and self.path.is_file():
            read_only = read_only or not writable(
                self.path.read_text(encoding="utf-8")
            )
        self.held_read_only = read_only
        self.apply_mode()

    # Method `GeometryEditor.apply_mode()`:
    def apply_mode(self) -> None:
        """Show what the mode shows: the drawing, or in a look only
        mode its `.svg`, nothing changing (`T.ge~4` #q53)."""
        look_only: bool = self.mode() in self.look_only_modes
        if look_only:
            self.show_svg()
            self.stack.setCurrentWidget(self.picture)
        else:
            self.stack.setCurrentWidget(self.view)
        read_only: bool = self.held_read_only or look_only
        self.lock_changes(read_only)
        self.text.setEnabled(not read_only)
        self.show_message()

    # Method `GeometryEditor.eventFilter()`:
    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """A press on the picture says, in red, that it only shows
        (Qt's override); every event goes on.

        Arguments:
        * `watched` (`QObject`): The widget.
        * `event` (`QEvent`): Its event.

        Returns:
        * (`bool`): False: never taken.
        """
        if (
            watched is self.picture
            and event.type() == QEvent.Type.MouseButtonPress
        ):
            self.say_problem(LOOK_ONLY_MESSAGE.format(mode=self.mode()))
        return False

    # Method `GeometryEditor.show_svg()`:
    def show_svg(self) -> None:
        """Draw the picture afresh: the drawing's `.svg`, as it is
        written, kept to its shape; in [Dark Preview] its dark one
        (`T.ge~4` #s34)."""
        dark: bool = self.mode() == DARK_MODE
        self.picture.load(self.drawing_svg(dark=dark).encode("utf-8"))
        # Kept to its shape: each load resets this.
        self.picture.renderer().setAspectRatioMode(
            Qt.AspectRatioMode.KeepAspectRatio
        )

    # Method `GeometryEditor.drawing_text()`:
    def drawing_text(self) -> str:
        """Return the drawing's file text (a diagram's here).

        Returns:
        * (`str`): The text.
        """
        return diagram_text(self.drawing)

    # Method `GeometryEditor.file_text()`:
    def file_text(self) -> str:
        """Return the drawing's file's text now.

        Returns:
        * (`str`): The text; "" with no file.
        """
        if self.path is None or not self.path.is_file():
            return ""
        return self.path.read_text(encoding="utf-8")

    # Method `GeometryEditor.drawing_svg()`:
    def drawing_svg(self, *, dark: bool = False) -> str:
        """Return the drawing's `.svg` (a diagram's here).

        Arguments:
        * `dark` (`bool`): True for its dark one (`T.ge~4` #s35).

        Returns:
        * (`str`): The SVG text.
        """
        return diagram_svg(self.drawing, dark=dark)

    # Method `GeometryEditor.show_buttons()`:
    def show_buttons(self) -> None:
        """Grey [Show in Page] for a drawing in no file, saying why."""
        action: QAction | None = self.button_actions.get(SHOW_WORD)
        if action is not None:
            action.setEnabled(self.path is not None)
            action.setToolTip("" if self.path is not None else NO_FILE)

    # Method `GeometryEditor.press_show_in_page()`:
    def press_show_in_page(self) -> None:
        """[Show in Page] (`T.ge~4` #u16): the window shows the
        diagram's page (`show_in_page`, set by its panel)."""
        if self.path is None:
            self.say_problem(NO_FILE)
            return
        self.show_in_page(self.path)

    # Method `GeometryEditor.save()`:
    def save(self) -> None:
        """Write the drawing and its `.svg`s (when it has a file and
        may be written), then show the status."""
        if self.path is not None and not self.held_read_only:
            # Only a real change: not the same drawing in a newer
            # format (`T.ge~4` #u51).
            text: str = self.drawing_text()
            old: str = self.file_text()
            as_opened: bool = bool(old) and (text, old) == self.as_loaded
            if text != old and not as_opened:
                self.path.write_text(text, encoding="utf-8", newline="\n")
                drawing_path(self.path).write_text(
                    self.drawing_svg(), encoding="utf-8", newline="\n"
                )

                # A diagram's dark drawing beside it, always (`T.ge~4`
                # #u35).
                if isinstance(self.drawing, Diagram):
                    dark_drawing_path(self.path).write_text(
                        self.drawing_svg(dark=True),
                        encoding="utf-8",
                        newline="\n",
                    )
        self.show_message()
