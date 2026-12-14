"""Dragging a dimension's circles and letter in a diagram's view
(`layeredtree.gui.dimension_items`, `T.t~5` #q18): before, only
`easycadcam`'s outline editor dragged them in a test."""

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtWidgets import QGraphicsSceneMouseEvent

from layeredtree.drawing.dimensions import (
    ANGLE,
    HORIZONTAL,
    LENGTH,
    VERTICAL,
    Dimension,
    is_mark,
)
from layeredtree.gui.dimension_items import (
    LINE_END,
    LINE_MIDDLE,
    DimensionHandle,
    DimensionItem,
)
from layeredtree.tests import qt_app
from layeredtree.tests.qt.test_dimension_items import HouseViewCase


# Function `mouse()`:
def mouse(
    kind: QEvent.Type, where: QPointF, *, shift: bool = False
) -> QGraphicsSceneMouseEvent:
    """Return a scene mouse event.

    Arguments:
    * `kind` (`QEvent.Type`): Press, move or release.
    * `where` (`QPointF`): The pointer, in the scene.
    * `shift` (`bool`): True with Shift held (no snapping).

    Returns:
    * (`QGraphicsSceneMouseEvent`): The event.
    """
    event: QGraphicsSceneMouseEvent = QGraphicsSceneMouseEvent(kind)
    event.setScenePos(where)
    event.setButton(Qt.MouseButton.LeftButton)
    event.setModifiers(
        Qt.KeyboardModifier.ShiftModifier
        if shift
        else Qt.KeyboardModifier.NoModifier
    )
    return event


# The events of a drag.
PRESS: QEvent.Type = QEvent.Type.GraphicsSceneMousePress
MOVE: QEvent.Type = QEvent.Type.GraphicsSceneMouseMove
RELEASE: QEvent.Type = QEvent.Type.GraphicsSceneMouseRelease


class DimensionDragTest(HouseViewCase):
    """The house's dimensions, dragged."""

    def index_of(self, kind: str) -> int:
        """Return the index of the house's dimension of a kind (not a
        mark).

        Arguments:
        * `kind` (`str`): E.g. `HORIZONTAL`.

        Returns:
        * (`int`): Its index.
        """
        dimension: Dimension
        for index, dimension in enumerate(self.view.drawing.dimensions):
            if dimension.kind == kind and not is_mark(dimension):
                return index
        raise AssertionError(kind)

    def handle(self, index: int, part: str) -> DimensionHandle:
        """Return one of a dimension's circles.

        Arguments:
        * `index` (`int`): The dimension.
        * `part` (`str`): `LINE_MIDDLE`, `LINE_START` or `LINE_END`.

        Returns:
        * (`DimensionHandle`): The circle.
        """
        found: DimensionHandle
        for found in [*self.view.circles, *self.view.tips]:
            if found.index == index and found.part == part:
                return found
        raise AssertionError((index, part))

    def drag(
        self,
        item: DimensionHandle | DimensionItem,
        start: QPointF,
        end: QPointF,
        *,
        shift: bool = False,
    ) -> None:
        """Drag an item from `start` to `end`, in the scene.

        Arguments:
        * `item` (`DimensionHandle | DimensionItem`): What is dragged.
        * `start` (`QPointF`): Where the press is.
        * `end` (`QPointF`): Where the release is.
        * `shift` (`bool`): True with Shift held.
        """
        item.mousePressEvent(mouse(PRESS, start))
        middle: QPointF = (start + end) / 2.0
        item.mouseMoveEvent(mouse(MOVE, middle, shift=shift))
        item.mouseMoveEvent(mouse(MOVE, end, shift=shift))
        item.mouseReleaseEvent(mouse(RELEASE, end))
        qt_app.process_events()

    def test_middle_moves_the_line(self) -> None:
        """Each kind's middle circle moves its line across (an angle's
        arc in and out), one change undone at once."""
        kind: str
        for kind, shift in (
            (HORIZONTAL, True),
            (VERTICAL, True),
            (LENGTH, False),
            (ANGLE, False),
        ):
            with self.subTest(kind=kind):
                index: int = self.index_of(kind)
                before: float = self.view.drawing.dimensions[index].offset
                circle: DimensionHandle = self.handle(index, LINE_MIDDLE)
                start: QPointF = circle.pos()
                self.drag(
                    circle, start, start + QPointF(37.0, -41.0), shift=shift
                )
                offset: float = self.view.drawing.dimensions[index].offset
                self.assertNotAlmostEqual(offset, before)
                # Unsnapped, a horizontal's offset is the pointer's y, a
                # vertical's its x.
                end: QPointF = start + QPointF(37.0, -41.0)
                if kind == VERTICAL:
                    self.assertAlmostEqual(offset, end.x())
                if kind == HORIZONTAL:
                    self.assertAlmostEqual(offset, end.y())
                self.view.undo()
                self.assertAlmostEqual(
                    self.view.shown_drawing().dimensions[index].offset,
                    before,
                )

    def test_unmoved_not_remembered(self) -> None:
        """A press and release in place is no change to undo."""
        index: int = self.index_of(HORIZONTAL)
        circle: DimensionHandle = self.handle(index, LINE_MIDDLE)
        circle.mousePressEvent(mouse(PRESS, circle.pos()))
        circle.mouseReleaseEvent(mouse(RELEASE, circle.pos()))
        self.assertEqual(self.view.geometry_history.done, [])

    def test_end_dropped_on_a_corner(self) -> None:
        """An end dropped on another corner moves there, one change;
        dropped on nothing it goes back."""
        index: int = self.index_of(VERTICAL)
        tip: DimensionHandle = self.handle(index, LINE_END)
        self.drag(tip, tip.pos(), tip.pos() + QPointF(5000.0, 5000.0))
        self.assertEqual(self.view.drawing.dimensions[index].end, 2)
        self.assertEqual(self.view.geometry_history.done, [])
        tip = self.handle(index, LINE_END)
        middle: QPointF = self.handle(index, LINE_MIDDLE).pos()
        self.drag(tip, tip.pos(), self.view.point(3))
        # Drawn again: the line's middle circle follows the new end.
        self.assertGreater(
            (self.handle(index, LINE_MIDDLE).pos() - middle).manhattanLength(),
            0.1,
        )
        self.assertEqual(self.view.shown_drawing().dimensions[index].end, 3)
        self.assertEqual(self.view.chosen_dimensions, [index])
        moved: DimensionHandle = self.handle(index, LINE_END)
        # On the line, level with its new corner (a vertical's).
        self.assertAlmostEqual(moved.pos().y(), self.view.point(3).y())
        self.view.undo()
        self.assertEqual(self.view.shown_drawing().dimensions[index].end, 2)

    def test_mark_moves_its_box(self) -> None:
        """Under [Show Marks], a mark's circle moves its box."""
        self.view.toggle_marks()
        index: int = next(
            at
            for at, each in enumerate(self.view.drawing.dimensions)
            if is_mark(each) and self.handle(at, LINE_MIDDLE).isVisible()
        )
        before: tuple[float, float] = self.view.drawing.dimensions[index].moved
        circle: DimensionHandle = self.handle(index, LINE_MIDDLE)
        self.drag(circle, circle.pos(), circle.pos() + QPointF(30.0, 30.0))
        after: tuple[float, float] = self.view.drawing.dimensions[index].moved
        self.assertNotAlmostEqual(after[0], before[0])
        self.assertNotAlmostEqual(after[1], before[1])

    def test_letter_moves_along(self) -> None:
        """A letter dragged moves along its line (an angle's arc); a
        press off the letter moves nothing."""
        kind: str
        for kind in (HORIZONTAL, ANGLE):
            with self.subTest(kind=kind):
                index: int = self.index_of(kind)
                measure: DimensionItem = self.view.measures[index]
                before: float = self.view.drawing.dimensions[index].along
                box: QRectF | None = measure.letter_box()
                assert box is not None
                start: QPointF = box.center()
                self.drag(measure, start, start + QPointF(25.0, 10.0))
                self.assertNotAlmostEqual(
                    self.view.drawing.dimensions[index].along, before
                )
        index = self.index_of(LENGTH)
        measure = self.view.measures[index]
        along: float = self.view.drawing.dimensions[index].along
        self.drag(measure, QPointF(-9000.0, -9000.0), QPointF(0.0, 0.0))
        self.assertEqual(self.view.drawing.dimensions[index].along, along)
