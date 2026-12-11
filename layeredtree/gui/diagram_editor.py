"""The diagram editor (`T.ge~4` #S4): overview diagrams for the
documents, in colour, with text and arrows.

A `GeometryEditor` whose view draws a `Diagram`'s marks
(`diagram_svg.marks()`, the same ones its `.svg` is made of) and lets
them be changed with no modes: a press chooses a box, circle, label
or arrow, a drag moves it (snapped to the grid unless Shift is held),
and a drag of a circle on a corner, a label's middle or an arrow's
end moves just that.  The buttons add shapes, colour what is chosen
(ink and fill), and change its line, heads, width, text size and
slant.  Every change is saved at once, with its `.svg` beside it; one
[Undo] steps back through them.
"""

import math
import sys
import typing
import weakref
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path
from typing import ClassVar

from layeredtree.drawing.diagram_file import (
    Arrow,
    Diagram,
    Label,
    Style,
    diagram_from_text,
    diagram_text,
    drawing_path,
    is_diagram,
    next_heads,
    next_line,
    writable,
)
from layeredtree.drawing.diagram_svg import (
    DASHES,
    MARGIN,
    Mark,
    bounds,
    diagram_svg,
    label_box,
    marks,
)
from layeredtree.drawing.geometry import Point
from layeredtree.drawing.geometry_file import (
    Circle,
    Geometry,
    GeometryError,
    Polygon,
)
from layeredtree.overrides import override
from layeredtree.packages import require

# pylint: disable=wrong-import-position,wrong-import-order
require("PySide6")
from PySide6.QtCore import QPoint, QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QBrush,
    QColor,
    QMouseEvent,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsSceneMouseEvent,
    QLineEdit,
    QStyleOptionGraphicsItem,
    QWidget,
)

from .flow_layout import FlowLayout  # noqa: E402
from .geometry_editor import (  # noqa: E402
    SQUARE_PIXELS,
    CornerCircle,
    EdgeHandle,
    GeometryEditor,
    GeometryView,
    History,
    snap,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The circles' and handles' colours.
HANDLE_FILL: str = "#ffd54f"
HANDLE_LINE: str = "#5d4037"

# What a refused change says, read only.
READ_ONLY_MESSAGE: str = "This diagram is read only."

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

# The handles' kinds: a label's middle, an arrow's ends (corners and
# edges have the base's circles, `T.ge~4` #m48a).
MIDDLE: str = "middle"
START: str = "start"
END: str = "end"


# What a button changes: a shape's look, a label or an arrow.
Thing = Style | Label | Arrow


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


# Class `DiagramItem`:
class DiagramItem(QGraphicsItem):
    """Everything a diagram shows, painted from its marks, with what
    is chosen outlined in the highlight colour.

    Attributes:
    * `view` (`DiagramView`): Its view, whose diagram it paints.
    """

    # Method `DiagramItem.__init__()`:
    def __init__(self, view: "DiagramView") -> None:
        """Make the item.

        Arguments:
        * `view` (`DiagramView`): Its view.
        """
        super().__init__()
        self.view: DiagramView = view

    # Method `DiagramItem.boundingRect()`:
    @override
    def boundingRect(self) -> QRectF:
        """Return the marks' box with a margin."""
        low: Point
        high: Point
        low, high = bounds(marks(self.view.diagram))
        return QRectF(
            low[0] - MARGIN,
            low[1] - MARGIN,
            high[0] - low[0] + 2.0 * MARGIN,
            high[1] - low[1] + 2.0 * MARGIN,
        )

    # Method `DiagramItem.paint()`:
    @override
    def paint(
        self,
        painter: QPainter,
        _option: QStyleOptionGraphicsItem,
        _widget: QWidget | None = None,
    ) -> None:
        """Paint the marks, then outline what is chosen."""
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        mark: Mark
        for mark in marks(self.view.diagram):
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

        # What is chosen, outlined thick, the same width at any zoom.
        chosen: QPainterPath | None = self.view.chosen_path()
        if chosen is not None:
            lit: QPen = QPen(self.view.palette().highlight().color(), 2.0)
            lit.setCosmetic(True)
            lit.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(lit)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(chosen)

    # Method `DiagramItem.refresh()`:
    def refresh(self) -> None:
        """Follow a change to the diagram."""
        self.prepareGeometryChange()
        self.update()


# Class `Handle`:
class Handle(QGraphicsEllipseItem):
    """A circle on a point that can be dragged: a corner, a label's
    middle, an arrow's end.  The same size on screen at any zoom.

    Attributes:
    * `view` (`DiagramView`): Its view.
    * `kind` (`str`): `MIDDLE`, `START` or `END`.
    * `index` (`int`): Its corner's, label's or arrow's index.
    """

    # Method `Handle.__init__()`:
    def __init__(self, view: "DiagramView", kind: str, index: int) -> None:
        """Make a handle.

        Arguments:
        * `view` (`DiagramView`): Its view.
        * `kind` (`str`): What it moves.
        * `index` (`int`): Which one.
        """
        half: float = SQUARE_PIXELS / 2.0
        super().__init__(-half, -half, SQUARE_PIXELS, SQUARE_PIXELS)
        self.view: DiagramView = view
        self.kind: str = kind
        self.index: int = index
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations)
        self.setZValue(2.0)
        self.setBrush(QBrush(QColor(HANDLE_FILL)))
        self.setPen(QPen(QColor(HANDLE_LINE), 1.0))
        self.setCursor(Qt.CursorShape.SizeAllCursor)

    # Method `Handle.mousePressEvent()`:
    @override
    def mousePressEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Take the press: the drag that follows moves this point."""
        self.view.grab_handle(self)
        event.accept()

    # Method `Handle.mouseMoveEvent()`:
    @override
    def mouseMoveEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """Move the point with the pointer."""
        free: bool = bool(
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        )
        self.view.drag_handle(self, event.scenePos(), free=free)

    # Method `Handle.mouseReleaseEvent()`:
    @override
    def mouseReleaseEvent(self, event: QGraphicsSceneMouseEvent) -> None:
        """End the drag."""
        self.view.drop()
        event.accept()


# Class `DiagramView`:
# A view keeps the diagram, its items and what is chosen and dragged.
# pylint: disable-next=too-many-instance-attributes,too-many-public-methods
class DiagramView(GeometryView):
    """The drawing area: a `GeometryView` showing a diagram.

    Attributes:
    * `diagram` (`Diagram`): The diagram drawn.
    * `history` (`History[Diagram]`): Copies for undo and redo.
    * `item` (`DiagramItem`): What paints it.
    * `handles` (`list[Handle]`): The labels' and arrows' points.
    * `corners` (`list[CornerCircle]`): The corners' circles.
    * `edges` (`list[EdgeHandle]`): The edges' handles.
    * `chosen` (`tuple[str, int] | None`): What is chosen: its kind
      (`POLYGON`, `CIRCLE`, `LABEL`, `ARROW`) and index.
    * `drag_from` (`QPointF | None`): Where a drag of what is chosen
      began, while dragging.
    * `drag_moved` (`Point`): How far that drag has moved it so far.
    * `dragging` (`bool`): Whether a drag has changed anything yet
      (remembered for undo once).
    * `changed` (`Callable[[], None]`): Called after every change (the
      editor saves).
    """

    # Method `DiagramView.__init__()`:
    def __init__(self, diagram: Diagram) -> None:
        """Make the view of a diagram, fitted to it.

        Arguments:
        * `diagram` (`Diagram`): The diagram.
        """
        self.diagram: Diagram = diagram
        super().__init__(READ_ONLY_MESSAGE)
        self.history: History[Diagram] = History()
        self.item: DiagramItem = DiagramItem(self)
        self.scene().addItem(self.item)
        self.handles: list[Handle] = []
        self.corners: list[CornerCircle] = []
        self.edges: list[EdgeHandle] = []
        self.chosen: tuple[str, int] | None = None
        self.drag_from: QPointF | None = None
        self.drag_moved: Point = (0.0, 0.0)
        self.dragging: bool = False
        self.changed: Callable[[], None] = self.update
        self.make_handles()
        self.resize(800, 600)
        self.fit()

    # Method `DiagramView.content_box()`:
    @override
    def content_box(self) -> QRectF:
        """Return the diagram's box, with the origin.

        Returns:
        * (`QRectF`): The box, in grid steps.
        """
        return self.item.boundingRect().united(QRectF(-1.0, -1.0, 2.0, 2.0))

    # Method `DiagramView.make_handles()`:
    def make_handles(self) -> None:
        """Put a circle on every corner, a handle on every edge, label
        and arrow end, in place of any there were."""
        item: QGraphicsItem
        for item in [*self.handles, *self.corners, *self.edges]:
            self.scene().removeItem(item)
        self.corners = [
            CornerCircle(self, index)
            for index in range(len(self.diagram.points))
        ]
        self.edges = [EdgeHandle(self, edge) for edge in self.diagram.edges()]
        self.handles = [
            *(
                Handle(self, MIDDLE, index)
                for index in range(len(self.diagram.labels))
            ),
            *(
                Handle(self, kind, index)
                for index in range(len(self.diagram.arrows))
                for kind in (START, END)
            ),
        ]
        circle: CornerCircle
        for circle in self.corners:
            circle.setBrush(QBrush(QColor(HANDLE_FILL)))
            circle.setPen(QPen(QColor(HANDLE_LINE), 1.0))
        edge: EdgeHandle
        for edge in self.edges:
            edge.setPen(QPen(QColor(HANDLE_LINE), 1.0))
        for item in [*self.edges, *self.corners, *self.handles]:
            self.scene().addItem(item)
        self.place_handles()

    # Method `DiagramView.shown_drawing()`:
    @override
    def shown_drawing(self) -> Geometry:
        """Return the diagram drawn.

        Returns:
        * (`Geometry`): It.
        """
        return self.diagram

    # Method `DiagramView.remember_before()`:
    @override
    def remember_before(self, before: Geometry) -> None:
        """Keep the diagram as it was before a change, for undo.

        Arguments:
        * `before` (`Geometry`): Its snapshot.
        """
        assert isinstance(before, Diagram)
        self.history.remember(before)
        self.message = ""

    # Method `DiagramView.corner_moved()`:
    @override
    def corner_moved(self, corner: int, moved: QPointF) -> None:
        """Move a dragged corner, and show it.

        Arguments:
        * `corner` (`int`): The corner.
        * `moved` (`QPointF`): Where it goes.
        """
        GeometryView.corner_moved(self, corner, moved)
        self.place_handles()
        self.item.refresh()

    # Method `DiagramView.corner_dropped()`:
    @override
    def corner_dropped(self, circle: CornerCircle) -> None:
        """A corner's drag ended: saved.

        Arguments:
        * `circle` (`CornerCircle`): Its circle.
        """
        self.refresh()

    # Method `DiagramView.corner_added()`:
    @override
    def corner_added(self, corner: int) -> None:
        """A corner was pulled out of an edge: saved, with circles for
        the new edges.

        Arguments:
        * `corner` (`int`): The new corner.
        """
        self.refresh(handles=True)

    # Method `DiagramView.handle_point()`:
    def handle_point(self, handle: Handle) -> Point:
        """Return where a handle's point is.

        Arguments:
        * `handle` (`Handle`): The handle.

        Returns:
        * (`Point`): Its point, in grid steps.
        """
        match handle.kind:
            case "middle":
                return self.diagram.labels[handle.index].at
            case "start":
                return self.diagram.arrows[handle.index].start
            case _:
                return self.diagram.arrows[handle.index].end

    # Method `DiagramView.place_handles()`:
    @override
    def place_handles(self) -> None:
        """Put each circle and handle on its point."""
        circle: CornerCircle
        for circle in self.corners:
            circle.place()
        edge: EdgeHandle
        for edge in self.edges:
            edge.place()
        handle: Handle
        for handle in self.handles:
            x: float
            y: float
            x, y = self.handle_point(handle)
            handle.setPos(QPointF(x, y))

    # Method `DiagramView.refused()`:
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

    # Method `DiagramView.remember()`:
    def remember(self) -> None:
        """Keep the diagram as it is now, before a change."""
        self.history.remember(self.diagram.snapshot())
        self.message = ""

    # Method `DiagramView.refresh()`:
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

    # Method `DiagramView.undo()`:
    def undo(self) -> None:
        """[Undo]: the diagram before the last change."""
        before: Diagram | None = self.history.undo(self.diagram.snapshot())
        if before is not None:
            self.diagram.restore(before)
            self.chosen = None
            self.refresh(handles=True)

    # Method `DiagramView.redo()`:
    def redo(self) -> None:
        """[Redo]: the diagram after the last undone change."""
        after: Diagram | None = self.history.redo(self.diagram.snapshot())
        if after is not None:
            self.diagram.restore(after)
            self.chosen = None
            self.refresh(handles=True)

    # Method `DiagramView.middle()`:
    def middle(self) -> Point:
        """Return the middle of what is shown, on the grid.

        Returns:
        * (`Point`): The point, in grid steps.
        """
        center: QPointF = self.mapToScene(self.viewport().rect().center())
        snapped: QPointF = snap(center, 1.0)
        return snapped.x(), snapped.y()

    # Method `DiagramView.new_box()`:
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
            self.diagram.points.append((x + corner[0], y + corner[1]))
            self.diagram.names.append(self.diagram.new_name())
            names.append(self.diagram.names[-1])
        self.diagram.polygons.append(
            Polygon(self.diagram.new_polygon_name(), names)
        )
        self.chosen = (POLYGON, len(self.diagram.polygons) - 1)
        self.refresh(handles=True)

    # Method `DiagramView.new_circle()`:
    def new_circle(self) -> None:
        """[New Circle]: a circle 2 across in the middle, chosen."""
        if self.refused():
            return
        self.remember()
        self.diagram.points.append(self.middle())
        self.diagram.names.append(self.diagram.new_name())
        self.diagram.circles.append(
            Circle(self.diagram.new_circle_name(), self.diagram.names[-1], "2")
        )
        self.chosen = (CIRCLE, len(self.diagram.circles) - 1)
        self.refresh(handles=True)

    # Method `DiagramView.new_label()`:
    def new_label(self, text: str) -> None:
        """[New Label]: a label in the middle, chosen.

        Arguments:
        * `text` (`str`): What it says ("Label" when blank).
        """
        if self.refused():
            return
        self.remember()
        self.diagram.labels.append(
            Label(text.strip() or "Label", self.middle())
        )
        self.chosen = (LABEL, len(self.diagram.labels) - 1)
        self.refresh(handles=True)

    # Method `DiagramView.new_arrow()`:
    def new_arrow(self) -> None:
        """[New Arrow]: an arrow 4 long, pointing right, chosen."""
        if self.refused():
            return
        self.remember()
        x: float
        y: float
        x, y = self.middle()
        self.diagram.arrows.append(Arrow((x - 2.0, y), (x + 2.0, y)))
        self.chosen = (ARROW, len(self.diagram.arrows) - 1)
        self.refresh(handles=True)

    # Method `DiagramView.delete()`:
    def delete(self) -> None:
        """[Delete]: take away what is chosen, and any corners left
        used by nothing."""
        if self.chosen is None:
            self.message = "Choose something to delete."
            self.changed()
            return
        if self.refused():
            return
        self.remember()
        kind: str
        index: int
        kind, index = self.chosen
        match kind:
            case "polygon":
                gone: str = self.diagram.polygons.pop(index).name
                self.diagram.drop_shape(gone)
            case "circle":
                gone = self.diagram.circles.pop(index).name
                self.diagram.drop_shape(gone)
            case "label":
                self.diagram.labels.pop(index)
            case _:
                self.diagram.arrows.pop(index)
        self.prune_corners()
        self.chosen = None
        self.refresh(handles=True)

    # Method `DiagramView.prune_corners()`:
    def prune_corners(self) -> None:
        """Take away the corners no polygon or circle uses."""
        used: set[str] = {
            name
            for polygon in self.diagram.polygons
            for name in polygon.vertices
        } | {circle.center for circle in self.diagram.circles}
        kept: list[tuple[str, Point]] = [
            (name, point)
            for name, point in zip(
                self.diagram.names, self.diagram.points, strict=True
            )
            if name in used
        ]
        self.diagram.names[:] = [name for name, _ in kept]
        self.diagram.points[:] = [point for _, point in kept]

    # Method `DiagramView.chosen_path()`:
    def chosen_path(self) -> QPainterPath | None:
        """Return the outline of what is chosen, for its highlight.

        Returns:
        * (`QPainterPath | None`): It; `None` when nothing is.
        """
        if self.chosen is None:
            return None
        kind: str
        index: int
        kind, index = self.chosen
        path: QPainterPath = QPainterPath()
        match kind:
            case "polygon":
                loop: list[int] = self.diagram.loops()[index]
                path.addPolygon(
                    QPolygonF(
                        [QPointF(*self.diagram.points[at]) for at in loop]
                    )
                )
                path.closeSubpath()
            case "circle":
                circle: Circle = self.diagram.circles[index]
                center: Point = self.diagram.points[
                    self.diagram.names.index(circle.center)
                ]
                radius: float = float(circle.diameter) / 2.0
                path.addEllipse(QPointF(*center), radius, radius)
            case "label":
                low: Point
                high: Point
                low, high = label_box(self.diagram.labels[index])
                path.addRect(
                    QRectF(QPointF(*low), QPointF(*high)).normalized()
                )
            case _:
                arrow: Arrow = self.diagram.arrows[index]
                path.moveTo(QPointF(*arrow.start))
                path.lineTo(QPointF(*arrow.end))
        return path

    # Method `DiagramView.thing_at()`:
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
        for index, arrow in enumerate(self.diagram.arrows):
            if distance_to(point, arrow.start, arrow.end) <= near:
                return ARROW, index
        for index, label in enumerate(self.diagram.labels):
            low: Point
            high: Point
            low, high = label_box(label)
            if low[0] <= point[0] <= high[0] and low[1] <= point[1] <= high[1]:
                return LABEL, index
        for index in reversed(range(len(self.diagram.circles))):
            circle: Circle = self.diagram.circles[index]
            center: Point = self.diagram.points[
                self.diagram.names.index(circle.center)
            ]
            if math.dist(center, point) <= float(circle.diameter) / 2.0:
                return CIRCLE, index
        loops: list[list[int]] = self.diagram.loops()
        for index in reversed(range(len(loops))):
            shape: QPolygonF = QPolygonF(
                [QPointF(*self.diagram.points[at]) for at in loops[index]]
            )
            if shape.containsPoint(QPointF(*point), Qt.FillRule.OddEvenFill):
                return POLYGON, index
        return None

    # Method `DiagramView.choose()`:
    def choose(self, thing: tuple[str, int] | None) -> None:
        """Choose something (`None`: nothing).

        Arguments:
        * `thing` (`tuple[str, int] | None`): Its kind and index.
        """
        self.chosen = thing
        self.item.update()
        self.changed()

    # Method `DiagramView.press_empty()`:
    @override
    def press_empty(self, where: QPoint) -> None:
        """A press no circle or handle took: choose what is there and
        start dragging it, or pan from empty space.

        Arguments:
        * `where` (`QPoint`): The press, in the view.
        """
        at: QPointF = self.mapToScene(where)
        thing: tuple[str, int] | None = self.thing_at((at.x(), at.y()))
        self.choose(thing)
        if thing is None:
            GeometryView.press_empty(self, where)
            return
        self.drag_from = at
        self.drag_moved = (0.0, 0.0)
        self.dragging = False

    # Method `DiagramView.mouseMoveEvent()`:
    @override
    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Move what is chosen with the pointer; else as every view
        does (pan, or a circle's drag)."""
        if self.drag_from is None or self.chosen is None:
            GeometryView.mouseMoveEvent(self, event)
            return
        at: QPointF = self.mapToScene(event.position().toPoint())
        free: bool = bool(
            event.modifiers() & Qt.KeyboardModifier.ShiftModifier
        )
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

    # Method `DiagramView.after_release()`:
    @override
    def after_release(self) -> None:
        """End a drag of what is chosen (saved as one change)."""
        if self.drag_from is not None:
            self.drop()

    # Method `DiagramView.refuse()`:
    @override
    def refuse(self) -> None:
        """Say that a change is refused, read only."""
        self.refused()

    # Method `DiagramView.drawing_changed()`:
    @override
    def drawing_changed(self) -> None:
        """Show a change made by the base (a rename), and save it."""
        self.refresh(handles=True)

    # Method `DiagramView.selection_changed()`:
    @override
    def selection_changed(self) -> None:
        """Show the chosen corner's name."""
        self.changed()

    # Method `DiagramView.move_chosen()`:
    def move_chosen(self, by: Point) -> None:
        """Move what is chosen, all of it.

        Arguments:
        * `by` (`Point`): How far.
        """
        if self.chosen is None:
            return
        kind: str
        index: int
        kind, index = self.chosen
        corners: set[str]
        match kind:
            case "polygon":
                corners = set(self.diagram.polygons[index].vertices)
            case "circle":
                corners = {self.diagram.circles[index].center}
            case "label":
                label: Label = self.diagram.labels[index]
                label.at = shifted(label.at, by)
                return
            case _:
                arrow: Arrow = self.diagram.arrows[index]
                arrow.start = shifted(arrow.start, by)
                arrow.end = shifted(arrow.end, by)
                return
        self.diagram.points[:] = [
            shifted(point, by) if name in corners else point
            for name, point in zip(
                self.diagram.names, self.diagram.points, strict=True
            )
        ]

    # Method `DiagramView.grab_handle()`:
    def grab_handle(self, _handle: Handle) -> None:
        """A handle is pressed: its drag is remembered once it moves.

        Arguments:
        * `_handle` (`Handle`): The handle.
        """
        self.dragging = False

    # Method `DiagramView.drag_handle()`:
    def drag_handle(
        self, handle: Handle, at: QPointF, *, free: bool = False
    ) -> None:
        """Move a handle's point to where the pointer is.

        Arguments:
        * `handle` (`Handle`): The handle.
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
                self.diagram.labels[handle.index].at = point
            case "start":
                self.diagram.arrows[handle.index].start = point
            case _:
                self.diagram.arrows[handle.index].end = point
        self.place_handles()
        self.item.refresh()

    # Method `DiagramView.drop()`:
    def drop(self) -> None:
        """End a drag: if it changed anything, it is saved."""
        self.drag_from = None
        if self.dragging:
            self.dragging = False
            self.refresh()

    # Method `DiagramView.restyle()`:
    def restyle(self, change: Callable[[Thing], None]) -> None:
        """Change what is chosen as one change: its look for a shape,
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
        kind, index = self.chosen
        match kind:
            case "polygon":
                change(
                    self.diagram.style_of(self.diagram.polygons[index].name)
                )
            case "circle":
                change(self.diagram.style_of(self.diagram.circles[index].name))
            case "label":
                change(self.diagram.labels[index])
            case _:
                change(self.diagram.arrows[index])
        self.refresh()

    # Method `DiagramView.set_ink()`:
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

        self.restyle(ink)

    # Method `DiagramView.set_fill()`:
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

        self.restyle(fill)

    # Method `DiagramView.cycle_line()`:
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

        self.restyle(cycle)

    # Method `DiagramView.cycle_heads()`:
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

        self.restyle(cycle)

    # Method `DiagramView.grow_width()`:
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

        self.restyle(grow)

    # Method `DiagramView.grow_text()`:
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

        self.restyle(grow)

    # Method `DiagramView.toggle_italic()`:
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

        self.restyle(lean)

    # Method `DiagramView.set_text()`:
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

        self.restyle(say)


# The buttons, each by its word, then in their tabs.
BUTTON_WORDS: tuple[str, ...] = (
    "Undo",
    "Redo",
    "Delete",
    "Fit",
    "Grid",
    "Snap",
    "Names",
    "New Box",
    "New Circle",
    "New Label",
    "New Arrow",
    "Line",
    "Heads",
    "Width +",
    "Width -",
    "Font +",
    "Font -",
    "Italic",
    *(f"Ink {name}" for name in INKS),
    *(f"Fill {name}" for name in FILLS),
)
BUTTON_TABS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "Most Common",
        ("Undo", "Redo", "Delete", "New Box", "New Label", "New Arrow", "Fit"),
    ),
    (
        "Draw",
        (
            "New Box",
            "New Circle",
            "New Label",
            "New Arrow",
            "Delete",
            "Line",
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
    ("View", ("Grid", "Snap", "Names", "Fit")),
)

# The buttons that change the diagram, greyed while it is read only.
CHANGE_WORDS: tuple[str, ...] = tuple(
    word
    for word in BUTTON_WORDS
    if word not in ("Fit", "Grid", "Snap", "Names")
)


# The open editors, for their MCP calls (`diagram_exposed.py`).
OPEN: "weakref.WeakSet[DiagramEditor]" = weakref.WeakSet()


# Class `DiagramEditor`:
# An editor holds its view, file and text field together.
# pylint: disable-next=too-many-instance-attributes
class DiagramEditor(GeometryEditor):
    """The diagram editor's window: a `GeometryEditor` (its buttons
    in tabs, `button_actions`, `buttons`, `button_tabs`, `status`)
    with the drawing.

    Attributes:
    * `diagram` (`Diagram`): The diagram drawn.
    * `path` (`Path | None`): Its file, rewritten (with its `.svg`)
      after every change; `None` keeps nothing.
    * `read_only` (`bool`): True while it may not be changed (a
      shipped diagram, or one a newer program wrote).
    * `text` (`QLineEdit`): A new label's text, or a chosen label's,
      on [Draw]; Enter gives it to the chosen label.
    * `view` (`DiagramView`): The drawing area.
    """

    button_words: ClassVar[tuple[str, ...]] = BUTTON_WORDS
    button_tabs_words: ClassVar[tuple[tuple[str, tuple[str, ...]], ...]] = (
        BUTTON_TABS
    )
    checkable_words: ClassVar[tuple[str, ...]] = ("Grid", "Snap", "Names")
    checked_words: ClassVar[tuple[str, ...]] = ("Grid", "Snap")
    change_words: ClassVar[tuple[str, ...]] = CHANGE_WORDS

    # Method `DiagramEditor.__init__()`:
    def __init__(
        self,
        diagram: Diagram | None = None,
        *,
        path: Path | None = None,
        read_only: bool = False,
    ) -> None:
        """Make the window.

        Arguments:
        * `diagram` (`Diagram | None`): The diagram (an empty one when
          `None`).
        * `path` (`Path | None`): Its file, rewritten after every
          change.
        * `read_only` (`bool`): Whether it may not be changed.
        """
        super().__init__()
        self.diagram: Diagram = Diagram() if diagram is None else diagram
        self.path: Path | None = path
        self.setWindowTitle(
            "Diagram Editor" if path is None else f"Diagram Editor: {path}"
        )
        self.view: DiagramView = DiagramView(self.diagram)
        self.view.changed = self.save
        self.text: QLineEdit = QLineEdit()
        self.text.setPlaceholderText("Label text")
        self.text.returnPressed.connect(self.give_text)
        self.make_buttons()
        self.layout_box.addWidget(self.view)
        self.set_read_only(read_only)
        self.resize(800, 600)
        OPEN.add(self)

    # Method `DiagramEditor.view_shown()`:
    @override
    def view_shown(self) -> GeometryView:
        """Return the diagram's view.

        Returns:
        * (`GeometryView`): It.
        """
        return self.view

    # Method `DiagramEditor.button_does()`:
    @override
    def button_does(self) -> dict[str, Callable[[], None]]:
        """Return what each button does, by its word.

        Returns:
        * (`dict[str, Callable[[], None]]`): The actions.
        """
        does: dict[str, Callable[[], None]] = {
            "Undo": self.view.undo,
            "Redo": self.view.redo,
            "Delete": self.view.delete,
            "Fit": self.view.fit,
            "Grid": self.view.toggle_grid,
            "Names": self.view.toggle_names,
            "Snap": self.toggle_snap,
            "New Box": self.view.new_box,
            "New Circle": self.view.new_circle,
            "New Label": self.new_label,
            "New Arrow": self.view.new_arrow,
            "Line": self.view.cycle_line,
            "Heads": self.view.cycle_heads,
            "Width +": partial(self.view.grow_width, 1),
            "Width -": partial(self.view.grow_width, -1),
            "Font +": partial(self.view.grow_text, 1),
            "Font -": partial(self.view.grow_text, -1),
            "Italic": self.view.toggle_italic,
        }
        name: str
        color: str
        for name, color in INKS.items():
            does[f"Ink {name}"] = partial(self.view.set_ink, color)
        for name, color in FILLS.items():
            does[f"Fill {name}"] = partial(self.view.set_fill, color)
        return does

    # Method `DiagramEditor.fill_tab()`:
    @override
    def fill_tab(self, title: str, row: FlowLayout) -> None:
        """Add the label text field to [Draw]'s row.

        Arguments:
        * `title` (`str`): The tab's title.
        * `row` (`FlowLayout`): Its row.
        """
        if title == "Draw":
            row.addWidget(self.text)
            self.add_vertex_name(row)

    # Method `DiagramEditor.toggle_snap()`:
    def toggle_snap(self) -> None:
        """[Snap]: drags snap to the grid, or move freely."""
        self.view.snap_on = self.button_actions["Snap"].isChecked()

    # Method `DiagramEditor.new_label()`:
    def new_label(self) -> None:
        """[New Label]: a label saying what the text field holds."""
        self.view.new_label(self.text.text())

    # Method `DiagramEditor.give_text()`:
    def give_text(self) -> None:
        """Enter in the text field: the chosen label says it."""
        self.view.set_text(self.text.text())

    # Method `DiagramEditor.set_read_only()`:
    def set_read_only(self, read_only: bool) -> None:
        """Refuse every change, or allow them.

        Arguments:
        * `read_only` (`bool`): Whether it is read only.
        """
        if self.path is not None and self.path.is_file():
            read_only = read_only or not writable(
                self.path.read_text(encoding="utf-8")
            )
        self.lock_changes(read_only)
        self.text.setEnabled(not read_only)
        self.show_message()

    # Method `DiagramEditor.show_message()`:
    @override
    def show_message(self) -> None:
        """Show the view's last refusal (or what is chosen) on the
        status line; [Undo] and [Redo] only when there is something to
        undo or redo."""
        history: History[Diagram] = self.view.history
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
                self.text.setText(self.diagram.labels[chosen[1]].text)
        self.status.setText(said)
        self.show_vertex_name()

    # Method `DiagramEditor.save()`:
    def save(self) -> None:
        """Write the diagram and its `.svg` (when it has a file and
        may be written), then show the status."""
        if self.path is not None and not self.read_only:
            text: str = diagram_text(self.diagram)
            old: str = (
                self.path.read_text(encoding="utf-8")
                if self.path.is_file()
                else ""
            )
            if text != old:
                self.path.write_text(text, encoding="utf-8", newline="\n")
                drawing_path(self.path).write_text(
                    diagram_svg(self.diagram), encoding="utf-8", newline="\n"
                )
        self.show_message()


# Function `open_diagram()`:
def open_diagram(path: Path, *, read_only: bool = False) -> DiagramEditor:
    """Return an editor on a diagram's file (an empty diagram when the
    file is not there yet).

    Arguments:
    * `path` (`Path`): The `.diagram.toml`.
    * `read_only` (`bool`): Whether it may not be changed.

    Returns:
    * (`DiagramEditor`): The editor.

    Raises:
    * `GeometryError`: When the file can not be read.
    """
    diagram: Diagram = (
        diagram_from_text(path.read_text(encoding="utf-8"), str(path))
        if path.is_file()
        else Diagram()
    )
    return DiagramEditor(diagram, path=path, read_only=read_only)


# Function `main()`:
def main(arguments: Sequence[str]) -> int:
    """Edit a diagram in a window of its own: `python3 -m APPLICATION
    diagram NAME.diagram.toml` (made when it is not there yet).

    Arguments:
    * `arguments` (`Sequence[str]`): The command line's words after
      the command: the diagram's file.

    Returns:
    * (`int`): 0 when the window was closed; 2 for a bad command line
      or a file that can not be read.
    """
    # One file, named as a diagram's.
    if len(arguments) != 1 or not is_diagram(Path(arguments[0])):
        print(
            "usage: python3 -m APPLICATION diagram NAME.diagram.toml",
            file=sys.stderr,
        )
        return 2
    application: QApplication = typing.cast(
        "QApplication", QApplication.instance() or QApplication(sys.argv)
    )
    try:
        editor: DiagramEditor = open_diagram(Path(arguments[0]))
    except GeometryError as error:
        print(error, file=sys.stderr)
        return 2
    editor.save()
    editor.show()
    application.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
