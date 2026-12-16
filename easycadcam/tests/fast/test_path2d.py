"""Tests of `easycadcam.program.path2d`: lines and arcs through points."""

import math
import unittest

from layeredtree.drawing.geometry import ArcSegment, Corner, XYSegment

from easycadcam.program.path2d import Arc, Line, Path2D
from easycadcam.program.solid import RoundedPolygon


# Class `ArcTest`:
class ArcTest(unittest.TestCase):
    """Arcs by bulge."""

    def test_sweep(self) -> None:
        """A bulge of 1 is a half turn; `of()` undoes `sweep()`."""
        self.assertAlmostEqual(Arc(1.0).sweep(), math.pi)
        self.assertAlmostEqual(Arc(-1.0).sweep(), -math.pi)
        self.assertAlmostEqual(Arc.of(math.pi / 2).sweep(), math.pi / 2)

    def test_refused(self) -> None:
        """A bulge of 0 is a line; a bulge must be finite."""
        bulge: float
        for bulge in (0.0, math.inf, math.nan):
            with self.subTest(bulge=bulge), self.assertRaises(ValueError):
                Arc(bulge)

    def test_half_circle(self) -> None:
        """A counter-clockwise half circle has its center mid chord."""
        path: Path2D = Path2D([(0, 0), (2, 0)], [Arc(1.0)])
        arc: XYSegment = path.segments()[0]
        assert isinstance(arc, ArcSegment)
        self.assertAlmostEqual(arc.center[0], 1.0)
        self.assertAlmostEqual(arc.center[1], 0.0)
        self.assertAlmostEqual(arc.radius, 1.0)
        self.assertAlmostEqual(path.length(), math.pi)

    def test_quarter_circles(self) -> None:
        """Quarter arcs either way have their centers either side."""
        sweep: float
        center: tuple[float, float]
        for sweep, center in ((math.pi / 2, (1, 0)), (-math.pi / 2, (0, 1))):
            path: Path2D = Path2D([(1, 1), (0, 0)], [Arc.of(sweep)])
            arc: XYSegment = path.segments()[0]
            assert isinstance(arc, ArcSegment)
            with self.subTest(sweep=sweep):
                self.assertAlmostEqual(arc.center[0], center[0])
                self.assertAlmostEqual(arc.center[1], center[1])
                self.assertAlmostEqual(arc.radius, 1.0)


# Class `Path2DTest`:
class Path2DTest(unittest.TestCase):
    """Open and closed paths."""

    def test_counts(self) -> None:
        """Closed: a segment per point; open: one fewer."""
        square: list[tuple[float, float]] = [(0, 0), (1, 0), (1, 1), (0, 1)]
        closed: Path2D = Path2D(square, [Line()] * 4, closed=True)
        self.assertAlmostEqual(closed.length(), 4.0)
        self.assertEqual(closed.ends(3), ((0.0, 1.0), (0.0, 0.0)))
        opened: Path2D = Path2D(square, [Line()] * 3)
        self.assertAlmostEqual(opened.length(), 3.0)
        with self.assertRaises(ValueError):
            Path2D(square, [Line()] * 3, closed=True)
        with self.assertRaises(ValueError):
            Path2D([(0, 0)], [])

    def test_shared_ends(self) -> None:
        """Each segment ends exactly where the next starts."""
        path: Path2D = Path2D(
            [(0, 0), (3, 0), (3, 2)], [Line(), Arc(0.4), Line()], closed=True
        )
        segments: tuple[XYSegment, ...] = path.segments()
        index: int
        for index, segment in enumerate(segments):
            self.assertEqual(
                segment.end, segments[(index + 1) % len(segments)].start
            )

    def test_repeated_point(self) -> None:
        """A segment may not start where it ends."""
        with self.assertRaises(ValueError):
            Path2D([(0, 0), (0, 0)], [Line()])

    def test_rounded_polygon(self) -> None:
        """A rounded polygon's path is its outline: 4 lines, 4 arcs."""
        polygon: RoundedPolygon = RoundedPolygon(
            (
                Corner(0.0, 0.0, 1.0),
                Corner(10.0, 0.0, 1.0),
                Corner(10.0, 5.0, 1.0),
                Corner(0.0, 5.0, 1.0),
            )
        )
        path: Path2D = polygon.path()
        self.assertTrue(path.closed)
        self.assertEqual(len(path.steps), 8)
        self.assertEqual(sum(isinstance(step, Arc) for step in path.steps), 4)
        self.assertAlmostEqual(path.length(), 2 * (8 + 3) + 2 * math.pi)
        again: Path2D = Path2D.of(path.segments(), closed=True)
        self.assertEqual(again.points, path.points)


if __name__ == "__main__":
    unittest.main()
