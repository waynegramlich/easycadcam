"""A drawing's dimensions and marks in the editor (`T.ge~4` #S6).

`DimensionItem` draws one dimension or mark from the strokes the
diagram draws (`dimension_diagram.dimension_strokes()`), its text
kept `TEXT_PIXELS` high at any zoom; a press on its letter moves the
letter along its line.  `DimensionHandle`s are its small circles: the
middle one moves the line across, an end one dropped on a corner moves
that end there.  `make_dimensions()` puts them in a `GeometryView`.
Moved from `easycadcam`'s outline editor; a mirrored drawing
(`Geometry.mirrored()`) has dimensions across its axis too.
"""

# `require()` must run between `layeredtree.packages` and its
# Qt modules, which splits the package's imports (C0412).
# pylint: disable=ungrouped-imports
import math

from layeredtree.overrides import override
from layeredtree.packages import require

require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QColor,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
)
from PySide6.QtWidgets import (  # noqa: E402
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsSceneMouseEvent,
    QStyleOptionGraphicsItem,
    QWidget,
)

from ..drawing.diagram import FONT_STEP, TEXT, Stroke  # noqa: E402
from ..drawing.dimension_diagram import (  # noqa: E402
    dimension_arc,
    dimension_strokes,
    fillet_arcs,
    upright_text,
)
from ..drawing.dimension_diagram import (  # noqa: E402
    edge_arc as shared_arc,
)
from ..drawing.dimensions import (  # noqa: E402
    ANGLE,
    AXES,
    DIAMETER,
    HORIZONTAL,
    LENGTH,
    ORIGIN,
    RADIUS,
    VERTICAL,
    X_AXIS,
    Y_AXIS,
    Dimension,
    is_across,
    is_mark,
    mark_broken,
)
from ..drawing.geometry_file import Geometry  # noqa: E402
from . import theme  # noqa: E402
from .geometry_editor import (  # noqa: E402
    ARC_STEPS,
    CHOSEN_PIXELS,
    HANDLE_PIXELS,
    MIRRORED,
    SQUARE_PIXELS,
    THIN_PIXELS,
    GeometryView,
    real_point,
    snap,
    stroke_box,
    stroke_path,
)

# pylint: enable=wrong-import-position,wrong-import-order

# Letters' lines are this wide (pixels), a little bolder than the thin
# lines (#316; to be tuned by eye).
TEXT_PEN_PIXELS: float = 1.5


# The parts of a dimension's line its circles sit on (#469, #470).
# Closed set: a `StrEnum` with `match`/`assert_never()` would let
# mypy catch a missed value (#762).
LINE_MIDDLE: str = "middle"
LINE_START: str = "start"
LINE_END: str = "end"


# The text height of dimensions and marks drawn through `diagram.py`
# (#S4): their letters, arrowheads that long and marks' boxes, at any
# zoom (#311).
TEXT_PIXELS: float = 14.0


# Function `has_end_circles()`:
def has_end_circles(dimension: Dimension) -> bool:
    """Return whether a dimension has circles at its line's ends
    (#470): a length of any kind, not a mark.

    Arguments:
    * `dimension` (`Dimension`): The dimension.

    Returns:
    * (`bool`): `True` when it has end circles.
    """
    return not is_mark(dimension) and dimension.kind in (
        HORIZONTAL,
        VERTICAL,
        LENGTH,
        DIAMETER,
    )


# Function `crossing()`:
def crossing(
    points: list[tuple[float, float]],
    first: int,
    second: int,
    reach: tuple[int, int] = (-1, -1),
) -> QPointF | None:
    """Return where two edges' lines cross.

    Arguments:
    * `points` (`list[tuple[float, float]]`): The corners.
    * `first` (`int`): The corner the first edge leaves.
    * `second` (`int`): The corner the second edge leaves.
    * `reach` (`tuple[int, int]`): The corner each edge reaches
      (`T.sa~6.11` #797); -1 for the corner after the one it leaves.

    Returns:
    * (`QPointF | None`): The crossing; `None` for parallel edges.
    """
    arc: tuple[tuple[float, float], float, float] | None = shared_arc(
        points, first, second, (1, 1), reach
    )
    return None if arc is None else QPointF(*arc[0])


# Function `edge_start()`:
def edge_start(points: list[tuple[float, float]], edge: int) -> QPointF:
    """Return the corner an edge leaves (the origin, for an axis).

    Arguments:
    * `points` (`list[tuple[float, float]]`): The corners.
    * `edge` (`int`): The corner the edge leaves, or an axis.

    Returns:
    * (`QPointF`): The point.
    """
    if edge in AXES:
        return QPointF(0.0, 0.0)
    return QPointF(*points[edge])


# Function `edge_way()`:
def edge_way(
    points: list[tuple[float, float]], edge: int, to: int = -1
) -> QPointF:
    """Return an edge's direction, from the corner it leaves (+X or
    +Y, for an axis).

    Arguments:
    * `points` (`list[tuple[float, float]]`): The corners.
    * `edge` (`int`): The corner the edge leaves, or an axis.
    * `to` (`int`): The corner it reaches (#797); -1 for the next.

    Returns:
    * (`QPointF`): The corner it reaches less this one.
    """
    if edge == X_AXIS:
        return QPointF(1.0, 0.0)
    if edge == Y_AXIS:
        return QPointF(0.0, 1.0)
    there: int = to if to >= 0 else (edge + 1) % len(points)
    return QPointF(*points[there]) - QPointF(*points[edge])


# Function `middle_rays()`:
def middle_rays(
    points: list[tuple[float, float]],
    first: int,
    second: int,
    reach: tuple[int, int] = (-1, -1),
) -> tuple[int, int] | None:
    """Return the rays from two edges' crossing toward their middles,
    each `1` along its edge's direction or `-1` against it (#53).

    Arguments:
    * `points` (`list[tuple[float, float]]`): The corners.
    * `first` (`int`): The corner the first edge leaves.
    * `second` (`int`): The corner the second edge leaves.
    * `reach` (`tuple[int, int]`): The corner each edge reaches
      (`T.sa~6.11` #797); -1 for the corner after the one it leaves.

    Returns:
    * (`tuple[int, int] | None`): The two rays; `None` for parallel
      edges.
    """
    center: QPointF | None = crossing(points, first, second, reach)
    if center is None:
        return None
    signs: list[int] = []
    edge: int
    other: int
    to: int
    other_to: int
    for edge, other, to, other_to in (
        (first, second, reach[0], reach[1]),
        (second, first, reach[1], reach[0]),
    ):
        # An axis's ray points toward the other edge's side (#65).
        middle: QPointF = (
            edge_start(points, other) + edge_way(points, other, other_to) / 2
            if edge in AXES
            else edge_start(points, edge) + edge_way(points, edge, to) / 2
        )
        toward: float = QPointF.dotProduct(
            middle - center, edge_way(points, edge, to)
        )
        signs.append(1 if toward >= 0.0 else -1)
    return signs[0], signs[1]


# Function `edge_arc()`:
def edge_arc(
    points: list[tuple[float, float]],
    first: int,
    second: int,
    rays: tuple[int, int],
    reach: tuple[int, int] = (-1, -1),
) -> tuple[QPointF, float, float] | None:
    """Return an angle's arc: where two edges' lines cross, and the
    turn counterclockwise from the first ray to the second
    (`outline_diagram.edge_arc()`, as the SVG draws it, #295).

    Arguments:
    * `points` (`list[tuple[float, float]]`): The corners.
    * `first` (`int`): The corner the first edge leaves.
    * `second` (`int`): The corner the second edge leaves.
    * `rays` (`tuple[int, int]`): Each ray along (`1`) or against
      (`-1`) its edge's direction.
    * `reach` (`tuple[int, int]`): The corner each edge reaches
      (`T.sa~6.11` #797); -1 for the corner after the one it leaves.

    Returns:
    * (`tuple[QPointF, float, float] | None`): The crossing, the first
      ray's direction and the turn to the second ray (degrees, 0 to
      360, counterclockwise); `None` for parallel edges.
    """
    arc: tuple[tuple[float, float], float, float] | None = shared_arc(
        points, first, second, rays, reach
    )
    return None if arc is None else (QPointF(*arc[0]), arc[1], arc[2])


# Function `angle_arc()`:
def angle_arc(
    points: list[tuple[float, float]], dimension: Dimension
) -> tuple[QPointF, float, float] | None:
    """Return an angle dimension's arc (see `edge_arc()`).

    Arguments:
    * `points` (`list[tuple[float, float]]`): The corners.
    * `dimension` (`Dimension`): The angle.

    Returns:
    * (`tuple[QPointF, float, float] | None`): As `edge_arc()`.
    """
    arc: tuple[tuple[float, float], float, float] | None = dimension_arc(
        points, dimension
    )
    return None if arc is None else (QPointF(*arc[0]), arc[1], arc[2])


# Function `left_of()`:
def left_of(way: QPointF) -> QPointF:
    """Return the unit vector a quarter turn counterclockwise from a
    direction (`(0, 0)` for none).

    Arguments:
    * `way` (`QPointF`): The direction.

    Returns:
    * (`QPointF`): One unit long, to its left (Y up).
    """
    length: float = (way.x() ** 2 + way.y() ** 2) ** 0.5
    if length == 0.0:
        return QPointF(0.0, 0.0)
    return QPointF(-way.y() / length, way.x() / length)


# dimension it moves, so it has more attributes than most.
class DimensionHandle(  # pylint: disable=too-many-instance-attributes
    QGraphicsEllipseItem
):
    """One of a dimension's small hollow circles, which sit on its
    line as corners' and edges' circles sit on the outline (#63,
    #469, #470): one in the middle (clear of its letter), and one on
    each end.

    Dragged, the middle one moves the line across (an angle's arc in
    and out); an end dropped on a corner, or the origin, moves that
    end of the dimension there; a `—` or `|` mark's one circle moves
    its box anywhere (#317).  Snapped as corners are, the whole drag
    one change.  The letter moves by dragging the letter itself
    (`DimensionItem`, #471).

    Attributes:
    * `editor` (`GeometryView`): The view it is drawn in.
    * `index` (`int`): Its dimension's index in the drawing.
    * `part` (`str`): Where on the line it sits: `LINE_MIDDLE`,
      `LINE_START` or `LINE_END`.
    * `before` (`Geometry | None`): The drawing when a drag began.
    * `grab` (`QPointF`): Where the pointer was from the circle's
      middle when a drag began, so the circle does not jump.
    * `pressed` (`QPointF`): Where a mark's drag began (scene).
    * `was` (`tuple[float, float]`): The mark's `moved` then.
    * `target` (`int`): The corner (or `ORIGIN`) an end was dropped
      on, until the drop is applied.
    """

    # Method `DimensionHandle.__init__()`:
    def __init__(
        self, editor: GeometryView, index: int, part: str = LINE_MIDDLE
    ) -> None:
        """Make one circle of one dimension.

        Arguments:
        * `editor` (`GeometryView`): The view it is drawn in.
        * `index` (`int`): Its dimension's index in the drawing.
        * `part` (`str`): Where on the line it sits (`LINE_MIDDLE`,
          `LINE_START` or `LINE_END`).
        """
        half: float = HANDLE_PIXELS / 2.0
        super().__init__(-half, -half, HANDLE_PIXELS, HANDLE_PIXELS)
        self.editor: GeometryView = editor
        self.index: int = index
        self.part: str = part
        self.before: Geometry | None = None
        self.grab: QPointF = QPointF()
        self.pressed: QPointF = QPointF()
        self.was: tuple[float, float] = (0.0, 0.0)
        self.target: int = ORIGIN
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)

        # An end circle sits just under its dimension, so the
        # arrowhead's tip is drawn over it (#483); the dimension's
        # band leaves a hole there, so a press still reaches it.
        self.setZValue(1.5 if part == LINE_MIDDLE else 0.4)

    # Method `DimensionHandle.drawing()`:
    def drawing(self) -> Geometry:
        """Return the drawing its view shows."""
        return self.editor.shown_drawing()

    # Method `DimensionHandle.dimension()`:
    def dimension(self) -> Dimension:
        """Return its dimension."""
        return self.drawing().dimensions[self.index]

    # Method `DimensionHandle.place()`:
    def place(self) -> None:
        """Sit on its part of the line (the middle one clear of the
        letter, a `—` or `|` mark's off its box, #315, #317); hidden
        for a fillet and a right angle, for now.  An angle has no end
        circles (#470)."""
        dimension: Dimension = self.drawing().dimensions[self.index]
        lined: bool = (
            dimension.kind != ANGLE
            if is_mark(dimension)
            else dimension.kind != RADIUS
        )
        # Marks show only under [Show Marks] (#451).
        lined = lined and (not is_mark(dimension) or self.editor.marks_shown)
        if self.part != LINE_MIDDLE:
            lined = lined and has_end_circles(dimension)
        self.setVisible(lined)
        if not lined:
            return
        measure: DimensionItem = self.editor.measures[self.index]
        if self.part == LINE_MIDDLE:
            self.setPos(measure.handle_spot())
            return
        ends: tuple[QPointF, QPointF, QPointF, QPointF] = measure.ends()
        self.setPos(ends[2] if self.part == LINE_START else ends[3])

    # Method `DimensionHandle.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Select the dimension; get ready to move it."""
        self.editor.select_dimension(self.index)
        self.before = self.drawing().snapshot()
        self.grab = event.scenePos() - self.pos()
        self.pressed = event.scenePos()
        self.was = self.dimension().moved
        event.accept()

    # Method `DimensionHandle.mouseMoveEvent()`:
    @override
    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Move the line across (an angle's arc in and out), or an end
        circle with the pointer."""
        dimension: Dimension = self.drawing().dimensions[self.index]
        where: QPointF = event.scenePos() - self.grab
        free: bool = not self.editor.snap_on or bool(
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        )
        if not free:
            where = snap(where, self.editor.step())

        # An end goes where it is dragged, until it is dropped.
        if self.part != LINE_MIDDLE:
            self.setPos(where)
            return

        # A mark's box goes where it is dragged (#317).
        measure: DimensionItem = self.editor.measures[self.index]
        measure.prepareGeometryChange()
        if is_mark(dimension):
            shift: QPointF = event.scenePos() - self.pressed
            if not free:
                shift = snap(shift, self.editor.step())
            dimension.moved = (
                self.was[0] + shift.x(),
                self.was[1] + shift.y(),
            )
            measure.update()
            self.place()
            return

        # Otherwise only the line moves, across; its letter keeps its
        # share of the line (#471).  A diameter runs across, as a
        # horizontal one (`T.tfo~6.5` #456).
        if dimension.kind == ANGLE:
            placed: tuple[float, float] | None = angle_place(
                self.drawing().points, dimension, where
            )
            if placed is not None:
                dimension.offset = placed[0]
        elif dimension.kind in (HORIZONTAL, DIAMETER):
            dimension.offset = where.y()
        elif dimension.kind == LENGTH:
            first: QPointF = self.editor.point(dimension.start)
            way: QPointF = self.editor.point(dimension.end) - first
            dimension.offset = QPointF.dotProduct(where - first, left_of(way))
        else:
            dimension.offset = where.x()
        measure.update()
        self.place()

    # Method `DimensionHandle.drag_angle()`:
    def drag_angle(self, dimension: Dimension, where: QPointF) -> None:
        """Move an angle's letter around its arc, and the arc in and
        out (its radius).

        Arguments:
        * `dimension` (`Dimension`): The angle.
        * `where` (`QPointF`): The pointer, in the scene.
        """
        placed: tuple[float, float] | None = angle_place(
            self.drawing().points, dimension, where
        )
        if placed is not None:
            dimension.offset, dimension.along = placed

    # Method `DimensionHandle.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, _event: QGraphicsSceneMouseEvent) -> None:
        """End a drag: remember it, if it moved the dimension.  An end
        dropped on another corner moves there (#470), after this event,
        as that remakes the circles; dropped elsewhere it goes back.  A
        mirrored corner (#479) takes a diameter (either end moves it to
        that corner), a vertical dimension, or one from the origin:
        those measure the same from its own corner."""
        if self.part != LINE_MIDDLE:
            dimension: Dimension = self.drawing().dimensions[self.index]
            code: int | None = self.editor.corner_near(self.pos())
            target: int = ORIGIN if code is None else real_point(code)
            fixed: tuple[int, int] = (dimension.start, dimension.end)
            if is_across(dimension):
                # Across the axis (#479): the start on a mirror image,
                # the end on a corner.
                mirror: bool = code is not None and code <= MIRRORED
                if (
                    code is not None
                    and target not in fixed
                    and (mirror == (self.part == LINE_START))
                ):
                    self.target = target
                    QTimer.singleShot(0, self.reattach)
                    return
                self.before = None
                self.place()
                return
            same: bool = (
                (code is not None and code > MIRRORED)
                or dimension.kind in (DIAMETER, VERTICAL)
                or ORIGIN in fixed
            )
            if (
                code is None
                or not same
                or target in fixed
                or (dimension.kind == DIAMETER and target == ORIGIN)
            ):
                self.before = None
                self.place()
                return
            self.target = target
            QTimer.singleShot(0, self.reattach)
            return
        if self.before is not None and self.before.dimensions != (
            self.drawing().dimensions
        ):
            self.editor.remember_before(self.before)
        self.before = None

    # Method `DimensionHandle.reattach()`:
    def reattach(self) -> None:
        """Move the dropped end of the dimension to `target` (#470),
        as one change, and draw everything again."""
        editor: GeometryView = self.editor
        if self.before is None or self.index >= len(
            editor.shown_drawing().dimensions
        ):
            return
        editor.remember_before(self.before)
        self.before = None
        dimension: Dimension = self.dimension()
        if self.part == LINE_START and (
            dimension.kind != DIAMETER or is_across(dimension)
        ):
            dimension.start = self.target
        else:
            dimension.end = self.target
        editor.dimension_reattached(self.index)


# Function `angle_place()`:
def angle_place(
    points: list[tuple[float, float]], dimension: Dimension, where: QPointF
) -> tuple[float, float] | None:
    """Return an angle's arc radius and its letter's share of the arc
    for the pointer at `where`.

    Arguments:
    * `points` (`list[tuple[float, float]]`): The corners as drawn.
    * `dimension` (`Dimension`): The angle.
    * `where` (`QPointF`): The pointer, in the scene.

    Returns:
    * (`tuple[float, float] | None`): The radius and the share, or
      `None` when no arc can be drawn there.
    """
    arc: tuple[QPointF, float, float] | None = angle_arc(points, dimension)
    if arc is None:
        return None
    center: QPointF
    start: float
    turn: float
    center, start, turn = arc
    out: QPointF = where - center
    radius: float = math.hypot(out.x(), out.y())
    if radius == 0.0 or turn == 0.0:
        return None
    past: float = math.degrees(math.atan2(out.y(), out.x())) - start
    past = (past - turn / 2.0 + 180.0) % 360.0 - 180.0 + turn / 2.0
    # The letter may go past either ray (#321; it was held between
    # the arrowheads, #76); `past` already keeps it off the far side
    # of the circle.
    return radius, past / turn


# Class `DimensionItem`:
class DimensionItem(QGraphicsItem):
    """A dimension: thin extension lines, a line with an arrowhead at
    each end, and its letter (#26).

    Attributes:
    * `editor` (`GeometryView`): The view it is drawn in.
    * `index` (`int`): Its dimension's index in the drawing.
    * `before` (`Geometry | None`): The drawing when a drag of its
      letter began (`None` when its letter is not being dragged).
    * `grab` (`QPointF`): Where the pointer was from the letter's
      point (`at()`) when that drag began.

    A click on it selects it; dragging its letter moves the letter
    along its line (#471); its `DimensionHandle`s move the rest.
    """

    # Method `DimensionItem.__init__()`:
    def __init__(self, editor: GeometryView, index: int) -> None:
        """Make the item of one dimension.

        Arguments:
        * `editor` (`GeometryView`): The view it is drawn in.
        * `index` (`int`): Its dimension's index in the drawing.
        """
        super().__init__()
        self.editor: GeometryView = editor
        self.index: int = index
        self.before: Geometry | None = None
        self.grab: QPointF = QPointF()
        self.setZValue(0.5)

    # Method `DimensionItem.drawing()`:
    def drawing(self) -> Geometry:
        """Return the drawing its view shows."""
        return self.editor.shown_drawing()

    # Method `DimensionItem.dimension()`:
    def dimension(self) -> Dimension:
        """Return its dimension."""
        return self.drawing().dimensions[self.index]

    # Method `DimensionItem.ends()`:
    def ends(self) -> tuple[QPointF, QPointF, QPointF, QPointF]:
        """Return its two points, then its line's two ends."""
        dimension: Dimension = self.drawing().dimensions[self.index]
        first: QPointF = self.editor.point(dimension.start)
        second: QPointF = self.editor.point(dimension.end)
        if dimension.kind == LENGTH:
            # Parallel to the line between the points, `offset` aside.
            aside: QPointF = left_of(second - first) * dimension.offset
            return first, second, first + aside, second + aside
        if dimension.kind == DIAMETER:
            # From the corner's mirror image across the axis (#437),
            # across at `offset`, as `outline_diagram` draws it (#456);
            # or from `start`'s mirror image, across to `end` (#479).
            first = (
                QPointF(-second.x(), second.y())
                if dimension.start == ORIGIN
                else QPointF(-first.x(), first.y())
            )
        if dimension.kind in (HORIZONTAL, DIAMETER):
            return (
                first,
                second,
                QPointF(first.x(), dimension.offset),
                QPointF(second.x(), dimension.offset),
            )
        if self.drawing().mirrored() and dimension.offset < 0.0:
            # On the mirrored side, from the points' mirror images, as
            # `outline_diagram` draws it (#481).
            first = QPointF(-first.x(), first.y())
            second = QPointF(-second.x(), second.y())
        return (
            first,
            second,
            QPointF(dimension.offset, first.y()),
            QPointF(dimension.offset, second.y()),
        )

    # Method `DimensionItem.shape()`:
    @override
    def shape(self) -> QPainterPath:
        """Return a band along its line, `SQUARE_PIXELS` wide, so only
        a click near the line grabs it."""
        path: QPainterPath = QPainterPath()
        if self.index >= len(self.drawing().dimensions):
            return path
        if self.dimension().kind == RADIUS:
            return path  # Drawn as its outline's arc (#116).
        if is_mark(self.dimension()):
            path.addRect(stroke_box(self.strokes(), 0.0))  # (#233)
            return path
        # A band along each line drawn, and its letter's box (#305).
        strokes: list[Stroke] = self.strokes()
        stroke: Stroke
        for stroke in strokes:
            if not stroke.filled and stroke.role != TEXT:
                path.addPath(stroke_path(stroke))
        stroker: QPainterPathStroker = QPainterPathStroker()
        stroker.setWidth(SQUARE_PIXELS / max(self.editor.zoom(), 1e-12))
        band: QPainterPath = stroker.createStroke(path)
        letter: QRectF = stroke_box(
            [stroke for stroke in strokes if stroke.role == TEXT], 0.0
        )
        if not letter.isNull():
            band.addRect(letter)

        # Holes where the end circles sit, under the arrowheads, so a
        # press there reaches them (#483).
        if has_end_circles(self.dimension()):
            ends: tuple[QPointF, QPointF, QPointF, QPointF] = self.ends()
            half: float = HANDLE_PIXELS / 2.0 / max(self.editor.zoom(), 1e-12)
            holes: QPainterPath = QPainterPath()
            end: QPointF
            for end in ends[2:]:
                holes.addEllipse(end, half, half)
            band = band.subtracted(holes)
        return band

    # Method `DimensionItem.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Select the dimension; a press on its letter starts moving
        the letter (#471; its circles move the rest, #64)."""
        self.editor.select_dimension(self.index)
        self.before = None
        box: QRectF | None = self.letter_box()
        dimension: Dimension = self.drawing().dimensions[self.index]
        if (
            box is not None
            and not is_mark(dimension)
            and box.contains(event.scenePos())
        ):
            self.before = self.drawing().snapshot()
            self.grab = event.scenePos() - self.at()
        event.accept()

    # Method `DimensionItem.mouseMoveEvent()`:
    @override
    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Move a grabbed letter along its line (an angle's arc)."""
        if self.before is None:
            return
        dimension: Dimension = self.drawing().dimensions[self.index]
        where: QPointF = event.scenePos() - self.grab
        self.prepareGeometryChange()
        if dimension.kind == ANGLE:
            placed: tuple[float, float] | None = angle_place(
                self.drawing().points, dimension, where
            )
            if placed is not None:
                dimension.along = placed[1]
        else:
            start: QPointF
            end: QPointF
            _, _, start, end = self.ends()
            way: QPointF = end - start
            square: float = QPointF.dotProduct(way, way)
            if square != 0.0:
                dimension.along = (
                    QPointF.dotProduct(where - start, way) / square
                )
        self.update()
        if self.index < len(self.editor.circles):
            self.editor.circles[self.index].place()

    # Method `DimensionItem.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, _event: QGraphicsSceneMouseEvent) -> None:
        """End a letter's drag: remember it, if it moved the letter."""
        if self.before is not None and self.before.dimensions != (
            self.drawing().dimensions
        ):
            self.editor.remember_before(self.before)
        self.before = None

    # Method `DimensionItem.line_point()`:
    def line_point(self, share: float) -> QPointF:
        """Return a point of its line (an angle's arc).

        Arguments:
        * `share` (`float`): How far along, 0 at its start, 1 at its
          end.

        Returns:
        * (`QPointF`): The point.
        """
        dimension: Dimension = self.drawing().dimensions[self.index]
        if dimension.kind == ANGLE:
            return self.arc_point(share)
        start: QPointF
        end: QPointF
        _, _, start, end = self.ends()
        return start + (end - start) * share

    # Method `DimensionItem.at()`:
    def at(self) -> QPointF:
        """Return the point of its line where the letter sits."""
        dimension: Dimension = self.drawing().dimensions[self.index]
        if dimension.kind == ANGLE:
            return self.arc_point(dimension.along)
        start: QPointF
        end: QPointF
        _, _, start, end = self.ends()
        return start + (end - start) * dimension.along

    # Method `DimensionItem.boundingRect()`:
    @override
    def boundingRect(self) -> QRectF:
        """Return a box around its lines, with room for the letter."""
        # Qt may ask while the item is being removed, its dimension
        # already gone (an undo).
        if self.index >= len(self.drawing().dimensions):
            return QRectF()
        margin: float = 40.0 / max(self.editor.zoom(), 1e-12)
        return stroke_box(self.strokes(), margin)

    # Method `DimensionItem.pen()`:
    def pen(self) -> QPen:
        """Return the pen it is drawn with: thin, red when one too
        many or a fillet too big for its edges; selected, colored and
        thicker, not told by color alone (#131).

        Returns:
        * (`QPen`): A cosmetic pen.
        """
        # One too many, or a mark the drawing breaks (#241).
        dimension: Dimension = self.drawing().dimensions[self.index]
        extra: bool = (
            self.index in self.editor.solution.extra
            or mark_broken(self.drawing().points, dimension)
            or (
                dimension.kind == RADIUS
                and dimension.start in self.editor.trouble
            )
        )
        ink: QColor = QColor(
            theme.colors().problem if extra else theme.colors().ink
        )
        # Selected, or its letter's row pointed at (#224).
        lit: str = self.editor.lit_letter
        chosen: bool = self.index in self.editor.chosen_dimensions or bool(
            lit and self.dimension().letter == lit
        )
        if chosen:
            ink = self.editor.palette().highlight().color()
        pen: QPen = QPen(ink, CHOSEN_PIXELS if chosen else THIN_PIXELS)
        pen.setCosmetic(True)
        return pen

    # Method `DimensionItem.paint()`:
    @override
    def paint(
        self,
        painter: QPainter,
        _option: QStyleOptionGraphicsItem,
        _widget: QWidget | None = None,
    ) -> None:
        """Draw its shared strokes (#S4): dimensions, marks and
        fillets alike."""
        pen: QPen = self.pen()
        painter.setPen(pen)
        painter.setBrush(pen.color())
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.paint_strokes(painter)

    # Method `DimensionItem.handle_spot()`:
    def handle_spot(self) -> QPointF:
        """Return where its middle circle sits (#469): on its line (an
        angle's arc), in the middle unless its letter is there, else
        the first of a few spots along it clear of the letter.  A `—`
        or `|` mark's sits just off its box's upper right corner (Y is
        up, #315).

        Returns:
        * (`QPointF`): The circle's middle, in drawing steps.
        """
        found: QRectF | None = self.letter_box()
        letter: QRectF = QRectF() if found is None else found
        off: float = HANDLE_PIXELS / max(self.editor.zoom(), 1e-12)
        if not is_mark(self.dimension()):
            clear: QRectF = letter.adjusted(-off, -off, off, off)
            share: float
            for share in (0.5, 0.25, 0.75, 0.125, 0.875):
                spot: QPointF = self.line_point(share)
                if letter.isNull() or not clear.contains(spot):
                    return spot
            return self.line_point(0.5)
        if letter.isNull():
            return self.at()

        # The screen's upper right, in drawing steps: (1, 1) turned a
        # quarter turn counterclockwise per turn of the view (#300).
        way: tuple[float, float] = (1.0, 1.0)
        _turn: int
        for _turn in range(self.drawing().turns % 4):
            way = (-way[1], way[0])
        middle: QPointF = letter.center()
        return QPointF(
            middle.x() + way[0] * (letter.width() / 2.0 + off),
            middle.y() + way[1] * (letter.height() / 2.0 + off),
        )

    # Method `DimensionItem.strokes()`:
    def strokes(self) -> list[Stroke]:
        """Return its strokes (`dimension_strokes()`), its text and
        arrowheads `TEXT_PIXELS` high at the view's zoom (#311).

        Returns:
        * (`list[Stroke]`): In drawing steps.
        """
        dimension: Dimension = self.drawing().dimensions[self.index]
        return upright_text(
            dimension_strokes(
                self.drawing(),
                dimension,
                (
                    fillet_arcs(self.drawing(), self.editor.fillet_scale())
                    if dimension.kind == RADIUS
                    else {}
                ),
                TEXT_PIXELS
                * FONT_STEP**dimension.font_step
                / max(self.editor.zoom(), 1e-12),
            ),
            self.drawing().turns,
        )

    # Method `DimensionItem.paint_strokes()`:
    def paint_strokes(self, painter: QPainter) -> None:
        """Draw its strokes: lines with the pen, arrowheads filled.

        Arguments:
        * `painter` (`QPainter`): What draws, pen and brush set.
        """
        pen: QPen = painter.pen()
        letter: QPen = QPen(pen)
        letter.setWidthF(max(pen.widthF(), TEXT_PEN_PIXELS))
        stroke: Stroke
        for stroke in self.strokes():
            path: QPainterPath = stroke_path(stroke)
            if stroke.filled:
                path.closeSubpath()
                painter.drawPath(path)
            else:
                painter.strokePath(
                    path, letter if stroke.role == TEXT else pen
                )

    # Method `DimensionItem.arc_point()`:
    def arc_point(self, share: float) -> QPointF:
        """Return a point of an angle's arc (the crossing, for
        parallel edges).

        Arguments:
        * `share` (`float`): How far along the arc, 0 at the first
          edge, 1 at the second.

        Returns:
        * (`QPointF`): The point.
        """
        dimension: Dimension = self.drawing().dimensions[self.index]
        arc: tuple[QPointF, float, float] | None = angle_arc(
            self.drawing().points, dimension
        )
        if arc is None:
            return edge_start(self.drawing().points, dimension.start)
        center: QPointF
        start: float
        turn: float
        center, start, turn = arc
        angle: float = math.radians(start + turn * share)
        return center + QPointF(math.cos(angle), math.sin(angle)) * (
            dimension.offset
        )

    # Method `DimensionItem.arc_path()`:
    def arc_path(self) -> QPainterPath:
        """Return an angle's arc as a path (empty for parallel edges)."""
        dimension: Dimension = self.drawing().dimensions[self.index]
        path: QPainterPath = QPainterPath()
        if angle_arc(self.drawing().points, dimension) is None:
            return path
        path.moveTo(self.arc_point(0.0))
        step: int
        for step in range(1, ARC_STEPS + 1):
            path.lineTo(self.arc_point(step / ARC_STEPS))
        return path

    # Method `DimensionItem.letter_box()`:
    def letter_box(self) -> QRectF | None:
        """Return the box its letter (or a mark's glyph) is drawn in,
        for the hide strips' check (#182, the whole box, #322); `None`
        for a fillet's (on its arc, at a corner no strip covers).

        Returns:
        * (`QRectF | None`): The box, in drawing steps.
        """
        dimension: Dimension = self.drawing().dimensions[self.index]
        if is_mark(dimension):
            return stroke_box(self.strokes(), 0.0)
        if dimension.kind == RADIUS:
            return None
        # Its letter as drawn (#305), else its point.
        letter: QRectF = stroke_box(
            [stroke for stroke in self.strokes() if stroke.role == TEXT], 0.0
        )
        if letter.isNull():
            return QRectF(self.at(), self.at())
        return letter


# Function `make_dimensions()`:
def make_dimensions(view: GeometryView) -> None:
    """Give each of the drawing's dimensions its item and its circles,
    in place of any there were; marks show only under [Show Marks].

    Arguments:
    * `view` (`GeometryView`): The view they are drawn in.
    """
    drawing: Geometry = view.shown_drawing()
    item: QGraphicsItem
    for item in [*view.measures, *view.circles, *view.tips]:
        view.scene().removeItem(item)
    count: range = range(len(drawing.dimensions))
    view.measures = [DimensionItem(view, index) for index in count]
    view.circles = [DimensionHandle(view, index) for index in count]
    view.tips = [
        DimensionHandle(view, index, part)
        for index in count
        for part in (LINE_START, LINE_END)
    ]
    measure: DimensionItem
    for measure in view.measures:
        view.scene().addItem(measure)
        measure.setVisible(
            view.marks_shown or not is_mark(drawing.dimensions[measure.index])
        )
    circle: DimensionHandle
    for circle in view.circles + view.tips:
        view.scene().addItem(circle)
