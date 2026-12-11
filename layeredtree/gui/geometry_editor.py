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

import math
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import ClassVar, Generic, TypeVar

from layeredtree.drawing.diagram import Stroke
from layeredtree.drawing.dimensions import Edge
from layeredtree.drawing.geometry import ArcSegment, XYSegment
from layeredtree.drawing.geometry_file import Geometry, Polygon
from layeredtree.overrides import override
from layeredtree.packages import require

# pylint: disable=wrong-import-position,wrong-import-order
require("PySide6")
from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QAction,
    QColor,
    QPainter,
    QPainterPath,
    QPen,
    QTransform,
    QWheelEvent,
)
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsScene,
    QGraphicsSceneHoverEvent,
    QGraphicsSceneMouseEvent,
    QGraphicsView,
    QLabel,
    QSizePolicy,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import theme  # noqa: E402
from .flow_layout import FlowLayout, ShownPageTabs  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# Screen sizes, in pixels: a corner's circle, the thin lines' width,
# and the least gap between minor grid lines.
SQUARE_PIXELS: float = 9.0
THIN_PIXELS: float = 1.0
GRID_PIXELS: float = 12.0

# Every `MAJOR_EVERY`th grid line is drawn darker.
MAJOR_EVERY: int = 5

# How far one wheel notch (120 eighths of a degree) zooms, and the
# zoom's limits (pixels per drawing step).
ZOOM_PER_NOTCH: float = 1.25
ZOOM_LIMITS: tuple[float, float] = (1e-3, 1e5)


# What a history keeps: a subclass's snapshot of its drawing.
T = TypeVar("T")


# An edge handle's size, smaller than a corner's circle (#235), and
# the least length on screen of an edge that shows one (pixels).
HANDLE_PIXELS: float = 7.0
HANDLE_EDGE_PIXELS: float = 3.0 * SQUARE_PIXELS

# A polygon has at least this many corners.
LEAST_CORNERS: int = 3

# How many straight pieces draw an angle's arc.
ARC_STEPS: int = 48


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
class History(Generic[T]):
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
    * `chosen_points` (`list[int]`): The selected corners, latest
      last (`T.ge~4` #m48f).
    * `chosen_edges` (`list[Edge]`): The selected edges, latest last.
    * `dragged` (`int`): The corner being dragged, or -1.
    * `lit` (`int`): The corner under the pointer, or -1.
    * `moving` (`QGraphicsItem | None`): The circle whose own move is
      moving its corner, which placing leaves be.
    * `placing` (`bool`): True while circles are put on their corners
      (their moves then move no corner).
    * `pan_from` (`QPoint | None`):
      Where the pointer was, while empty space is dragged.
    """

    # Method `GeometryView.__init__()`:
    def __init__(self, read_only_message: str = "") -> None:
        """Make an empty view, Y up.

        Arguments:
        * `read_only_message` (`str`): What a refused change says.
        """
        super().__init__()
        self.grid_shown: bool = True
        self.message: str = ""
        self.pixel_scale: float = 1.0
        self.glide_ms: int = 0
        self.read_only: bool = False
        self.read_only_message: str = read_only_message
        self.snap_on: bool = True
        self.chosen_points: list[int] = []
        self.chosen_edges: list[Edge] = []
        self.dragged: int = -1
        self.lit: int = -1
        self.moving: QGraphicsItem | None = None
        self.placing: bool = False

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
        """Return the grid step at the current zoom."""
        return grid_step(self.zoom())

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
        """Put the handles drawn at a fixed size on screen back in
        place after a zoom (none here)."""

    # Method `GeometryView.shown_drawing()`:
    def shown_drawing(self) -> Geometry:
        """Return the drawing shown (each view's own).

        Returns:
        * (`Geometry`): It.

        Raises:
        * `NotImplementedError`: when a view does not say.
        """
        raise NotImplementedError

    # Method `GeometryView.remember_before()`:
    def remember_before(self, before: Geometry) -> None:
        """Keep a drawing as it was before a change, for undo (each
        view keeps its own history).

        Arguments:
        * `before` (`Geometry`): The drawing before.

        Raises:
        * `NotImplementedError`: when a view does not say.
        """
        raise NotImplementedError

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
    def clear_selection(self) -> None:
        """Select nothing."""
        self.chosen_points = []
        self.chosen_edges = []
        self.selection_changed()

    # Method `GeometryView.selection_changed()`:
    def selection_changed(self) -> None:
        """Show the selection anew (nothing here)."""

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
        hold it back or snap it, changing `moved`).

        Arguments:
        * `corner` (`int`): The corner.
        * `moved` (`QPointF`): Where the drag puts it.
        """
        self.shown_drawing().points[corner] = (moved.x(), moved.y())

    # Method `GeometryView.corner_dropped()`:
    def corner_dropped(self, circle: "CornerCircle") -> None:
        """A drag of a corner's circle moved it (it is remembered for
        undo already; nothing more here).

        Arguments:
        * `circle` (`CornerCircle`): The circle.
        """

    # Method `GeometryView.corner_clicked()`:
    def corner_clicked(self, circle: "CornerCircle") -> None:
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
    def corner_added(self, corner: int) -> None:
        """A pull out of an edge ended, its new corner remembered for
        undo (nothing more here).

        Arguments:
        * `corner` (`int`): The new corner.
        """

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
        """Select its corner, then start a drag."""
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
        """End the pull: remember it; or, if it never moved, select
        the edge."""
        before: Geometry | None = self.before
        self.before = None
        if before is not None and self.added >= 0:
            self.view.remember_before(before)
            self.view.corner_added(self.added)
        elif before is not None:
            self.view.select_edge((self.index, self.end))


# Class `GeometryEditor`:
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
    * `button_tabs` (`QTabWidget`): The buttons in tabs.
    * `status` (`QLabel`): The last refusal, under the button tabs.
    * `layout_box` (`QVBoxLayout`): The window's column, a subclass
      adding its parts under the status line.
    """

    button_words: ClassVar[tuple[str, ...]] = ()
    button_tabs_words: ClassVar[tuple[tuple[str, tuple[str, ...]], ...]] = ()
    checkable_words: ClassVar[tuple[str, ...]] = ()
    checked_words: ClassVar[tuple[str, ...]] = ()
    change_words: ClassVar[tuple[str, ...]] = ()

    # Method `GeometryEditor.__init__()`:
    def __init__(self) -> None:
        """Make the window's column: the button tabs (filled by
        `make_buttons()`) over the status line."""
        super().__init__()
        self.layout_box: QVBoxLayout = QVBoxLayout(self)
        self.layout_box.setContentsMargins(0, 0, 0, 0)
        self.button_tabs: QTabWidget = ShownPageTabs()
        self.button_tabs.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum
        )
        self.layout_box.addWidget(self.button_tabs)
        self.status: QLabel = QLabel("")
        self.status.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        self.layout_box.addWidget(self.status)
        self.button_actions: dict[str, QAction] = {}
        self.buttons: dict[str, QToolButton] = {}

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
        """Return what each button does, by its word (nothing here).

        Returns:
        * (`dict[str, Callable[[], None]]`): The actions.
        """
        return {}

    # Method `GeometryEditor.fill_tab()`:
    def fill_tab(self, title: str, row: FlowLayout) -> None:
        """Add what else a tab's row holds after its buttons (nothing
        here).

        Arguments:
        * `title` (`str`): The tab's title.
        * `row` (`FlowLayout`): Its row.
        """

    # Method `GeometryEditor.make_buttons()`:
    def make_buttons(self) -> None:
        """Make the buttons: each word one `QAction`, shown as a button
        on every tab listing it, so that its checked and enabled state
        is the same on all of them."""
        word: str
        for word in self.button_words:
            self.button_actions[word] = QAction(self.button_label(word), self)
        for word in self.checkable_words:
            self.button_actions[word].setCheckable(True)
        for word in self.checked_words:
            self.button_actions[word].setChecked(True)

        # Each tab a row of buttons, wrapping onto more lines when
        # narrow; `buttons` keeps a word's first.
        title: str
        words: tuple[str, ...]
        for title, words in self.button_tabs_words:
            page: QWidget = QWidget()
            row: FlowLayout = FlowLayout(page)
            row.setContentsMargins(2, 2, 2, 2)
            for word in words:
                button: QToolButton = QToolButton()
                button.setDefaultAction(self.button_actions[word])
                button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                row.addWidget(button)
                self.buttons.setdefault(word, button)
            self.fill_tab(title, row)
            self.button_tabs.addTab(page, title)

        # What each button does.
        does_it: Callable[[], None]
        for word, does_it in self.button_does().items():
            self.button_actions[word].triggered.connect(does_it)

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
