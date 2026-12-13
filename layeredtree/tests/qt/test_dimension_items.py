"""Tests of `layeredtree.gui.dimension_items`, a drawing's dimensions
in a `GeometryView` (`T.t~5` #S7: before, only `easycadcam`'s outline
editor showed them)."""

import unittest

from PySide6.QtGui import QImage

from layeredtree.drawing.dimensions import ANGLE, RADIUS
from layeredtree.gui.dimension_items import (
    DimensionHandle,
    DimensionItem,
    has_end_circles,
    make_dimensions,
)
from layeredtree.gui.geometry_editor import GeometryView
from layeredtree.overrides import override
from layeredtree.tests import qt_app
from layeredtree.tests.fast.test_dimension_diagram import house


class DimensionItemsTest(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
