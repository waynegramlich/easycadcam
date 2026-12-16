"""Tests of `layeredtree.drawing.geometry.polygon_middle()`: the point
a polygon's middle circle sits on (`T.ge~4` #m64, #m68)."""

import unittest

from layeredtree.drawing.geometry import Point, polygon_middle

# A box, an L and a U, counterclockwise; their averages of corners
# lie outside the L's and U's insides.
BOX: list[Point] = [(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0)]
ELL: list[Point] = [
    (0.0, 0.0),
    (6.0, 0.0),
    (6.0, 1.0),
    (1.0, 1.0),
    (1.0, 6.0),
    (0.0, 6.0),
]
YOU: list[Point] = [
    (0.0, 0.0),
    (6.0, 0.0),
    (6.0, 6.0),
    (5.0, 6.0),
    (5.0, 1.0),
    (1.0, 1.0),
    (1.0, 6.0),
    (0.0, 6.0),
]


def inside(point: Point, corners: list[Point]) -> bool:
    """Return whether a point is inside a polygon (even-odd rule).

    Arguments:
    * `point` (`Point`): The point.
    * `corners` (`list[Point]`): The polygon.

    Returns:
    * (`bool`): Whether it is inside.
    """
    x: float
    y: float
    x, y = point
    count: int = len(corners)
    found: bool = False
    at: int
    for at in range(count):
        (x1, y1), (x2, y2) = corners[at], corners[(at + 1) % count]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            found = not found
    return found


class PolygonMiddleTest(unittest.TestCase):
    """The middle point."""

    def test_box(self) -> None:
        """A box's is its center, either way around."""
        self.assertEqual(polygon_middle(BOX), (2.0, 1.0))
        middle: Point = polygon_middle(BOX[::-1])
        self.assertAlmostEqual(middle[0], 2.0)
        self.assertAlmostEqual(middle[1], 1.0)

    def test_inside(self) -> None:
        """An L's and a U's are inside them, clear of their edges,
        though their corners' averages are not."""
        shape: list[Point]
        for shape in (ELL, YOU, ELL[::-1]):
            with self.subTest(corners=len(shape)):
                count: int = len(shape)
                average: Point = (
                    sum(x for x, _ in shape) / count,
                    sum(y for _, y in shape) / count,
                )
                self.assertFalse(inside(average, shape))
                middle: Point = polygon_middle(shape)
                self.assertTrue(inside(middle, shape))
                self.assertTrue(0.3 < middle[0] < 0.7 or middle[0] > 5.3)

    def test_repeated_corner(self) -> None:
        """A corner given twice, an edge of no length (an outline's,
        `T.tfo~6.5` #450), is no trouble (`T.ge~4` #S15: it divided
        by zero)."""
        shape: list[Point] = [BOX[0], BOX[1], BOX[1], BOX[2], BOX[3]]
        middle: Point = polygon_middle(shape)
        self.assertAlmostEqual(middle[0], 2.0)
        self.assertAlmostEqual(middle[1], 1.0)

    def test_no_inside(self) -> None:
        """Two corners, or corners on a line: their average."""
        self.assertEqual(polygon_middle([(0.0, 0.0), (2.0, 2.0)]), (1.0, 1.0))
        self.assertEqual(
            polygon_middle([(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]), (1.0, 0.0)
        )
        self.assertEqual(polygon_middle([]), (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
