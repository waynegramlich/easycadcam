"""Tests of `layeredtree.gui.dimension_items`, a drawing's dimensions
in a `GeometryView` (`T.t~5` #S7: before, only `easycadcam`'s outline
editor showed them)."""

import contextlib
import io
import socket
import unittest

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QImage, QWheelEvent

from layeredtree.drawing.dimensions import ANGLE, RADIUS, Dimension
from layeredtree.gui import window
from layeredtree.gui.dimension_items import (
    DimensionHandle,
    DimensionItem,
    angle_place,
    has_end_circles,
    make_dimensions,
    middle_rays,
)
from layeredtree.gui.geometry_editor import GeometryView
from layeredtree.overrides import override
from layeredtree.tests import qt_app
from layeredtree.tests.fast.test_dimension_diagram import HOUSE, house


class HouseViewCase(unittest.TestCase):
    """The dimensioned house in a view."""

    @override
    def setUp(self) -> None:
        """A view of the house, its dimensions given their items."""
        self.addCleanup(qt_app.close_every_window)
        self.view: GeometryView = GeometryView(house())
        self.view.resize(600, 500)
        self.view.show()
        make_dimensions(self.view)
        self.view.fit()
        qt_app.process_events()


class DimensionItemsTest(HouseViewCase):
    """The house's dimensions as items."""

    def test_items(self) -> None:
        """An item and a middle circle per dimension, two end circles
        each; marks hidden until [Show Marks]."""
        count: int = len(self.view.drawing.dimensions)
        self.assertEqual(len(self.view.measures), count)
        self.assertEqual(len(self.view.circles), count)
        self.assertEqual(len(self.view.tips), 2 * count)
        shown: list[bool] = [
            measure.isVisible() for measure in self.view.measures
        ]
        self.assertEqual(shown[-5:], [True] * 5)
        self.assertFalse(all(shown))

    def test_drawn(self) -> None:
        """Every dimension draws something where it is; each but the
        radius (a fillet's, which the outline editor places) can be
        clicked."""
        picture: QImage = self.view.viewport().grab().toImage()
        self.assertFalse(picture.isNull())
        measure: DimensionItem
        for measure in self.view.measures[-5:]:
            self.assertFalse(measure.boundingRect().isEmpty())
        clickable: list[bool] = [
            not measure.shape().isEmpty()
            for measure in self.view.measures[-5:]
        ]
        self.assertEqual(clickable, [True, True, True, True, False])

    def test_end_circles(self) -> None:
        """A radius or an angle has no end circles to move; a length
        has."""
        kinds: dict[str, bool] = {
            dimension.kind: has_end_circles(dimension)
            for dimension in self.view.drawing.dimensions[-5:]
        }
        self.assertFalse(kinds[RADIUS])
        self.assertFalse(kinds[ANGLE])
        self.assertTrue(any(kinds.values()))

    def test_choose(self) -> None:
        """A dimension chosen is drawn chosen, and its circle filled."""
        index: int = len(self.view.drawing.dimensions) - 5
        self.view.select_dimension(index)
        qt_app.process_events()
        self.assertEqual(self.view.chosen_dimensions, [index])
        circle: DimensionHandle = self.view.circles[index]
        self.assertTrue(circle.isVisible())
        self.view.viewport().grab()


class ViewActionsTest(HouseViewCase):
    """What a drawing view does to a dimensioned drawing."""

    def test_rotate(self) -> None:
        """A quarter turn each press, four back to the start, each one
        change to the drawing's `turns`."""
        start: int = self.view.drawing.turns
        self.view.rotate_diagram()
        self.assertEqual(self.view.drawing.turns, (start + 1) % 4)
        for _ in range(3):
            self.view.rotate_diagram()
        self.assertEqual(self.view.drawing.turns, start)

    def test_font(self) -> None:
        """The letters a step bigger (from the height drawn when none
        is set), then a step smaller."""
        self.view.step_font(1)
        bigger: float = self.view.drawing.text_height
        self.assertGreater(bigger, 0.0)
        self.view.step_font(-1)
        self.assertLess(self.view.drawing.text_height, bigger)

    def test_marks_and_dimensions(self) -> None:
        """[Show Marks] shows the marks' items; [Show Dimensions] says
        whether the drawing writes them, both back on a second press."""
        self.view.toggle_marks()
        self.assertTrue(all(m.isVisible() for m in self.view.measures))
        self.view.toggle_marks()
        shown: bool = self.view.drawing.show_dimensions
        self.view.toggle_dimensions()
        self.assertEqual(self.view.drawing.show_dimensions, not shown)
        self.view.toggle_dimensions()
        self.assertEqual(self.view.drawing.show_dimensions, shown)

    def test_corner_near(self) -> None:
        """A drop on a corner finds it (the first corner, on the
        origin, before the origin); far away, nothing."""
        corner: QPointF = QPointF(*self.view.drawing.points[2])
        self.assertEqual(self.view.corner_near(corner), 2)
        self.assertEqual(self.view.corner_near(QPointF(0.0, 0.0)), 0)
        self.assertIsNone(self.view.corner_near(QPointF(500.0, 500.0)))

    def test_wheel(self) -> None:
        """The wheel zooms in and out about the pointer."""
        before: float = self.view.zoom()
        middle: QPointF = QPointF(self.view.viewport().rect().center())
        event: QWheelEvent = QWheelEvent(
            middle,
            self.view.mapToGlobal(middle.toPoint()).toPointF(),
            QPoint(0, 0),
            QPoint(0, 120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        self.view.wheelEvent(event)
        self.assertGreater(self.view.zoom(), before)


class GeometryOfDimensionsTest(unittest.TestCase):
    """The rays and places a view works out for its dimensions."""

    def test_middle_rays(self) -> None:
        """Two edges meeting at a corner: a ray along or against each;
        the two walls, parallel, never meet: none."""
        rays: tuple[int, int] | None = middle_rays(HOUSE, 1, 2)
        assert rays is not None
        self.assertTrue(all(ray in (1, -1) for ray in rays))
        self.assertIsNone(middle_rays(HOUSE, 1, 4))

    def test_angle_place(self) -> None:
        """The pointer away from an angle's corner gives its arc's
        radius and the letter's share of the arc."""
        angle: Dimension = Dimension("A", ANGLE, 2, 3, offset=1.0)
        placed: tuple[float, float] | None = angle_place(
            HOUSE, angle, QPointF(3.0, 3.0)
        )
        assert placed is not None
        self.assertGreater(placed[0], 0.0)


class OpenMcpTest(unittest.TestCase):
    """`window.open_mcp()`: the port served, or said to be taken."""

    def test_port(self) -> None:
        """A free port is served; one in use is refused, saying so."""
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port: int = probe.getsockname()[1]
        with contextlib.redirect_stdout(io.StringIO()) as printed:
            self.assertTrue(window.open_mcp(port))
        self.assertIn(f"127.0.0.1:{port}", printed.getvalue())
        with socket.socket() as taken:
            taken.bind(("127.0.0.1", 0))
            taken.listen()
            used: int = taken.getsockname()[1]
            with contextlib.redirect_stderr(io.StringIO()) as said:
                self.assertFalse(window.open_mcp(used))
        self.assertIn("Can not open port", said.getvalue())


if __name__ == "__main__":
    unittest.main()
