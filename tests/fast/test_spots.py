"""Tests of `layeredtree.drawing.spots`: circles kept off one another
(`T.ge~4` #q89)."""

import math
import unittest

from layeredtree.drawing.spots import (
    Placed,
    Spot,
    Wanted,
    along,
    around,
    clear,
    spread,
)


class SpotsTest(unittest.TestCase):
    """Choosing each circle's spot."""

    def test_clear(self) -> None:
        """Two circles are clear when their rims are `gap` apart."""
        placed: list[Placed] = [Placed((0.0, 0.0), 5.0)]
        self.assertTrue(clear((12.0, 0.0), 5.0, placed, 2.0))
        self.assertFalse(clear((11.9, 0.0), 5.0, placed, 2.0))
        self.assertTrue(clear((0.0, 0.0), 5.0, [], 2.0))

    def test_spread(self) -> None:
        """A circle on a fixed one takes its next clear spot; a later
        one keeps clear of it too; one with no clear spot keeps its
        preferred; fixed ones never move."""
        fixed: list[Placed] = [Placed((0.0, 0.0), 5.0)]
        first: Wanted = Wanted(((0.0, 0.0), (5.0, 0.0), (20.0, 0.0)), 5.0)
        second: Wanted = Wanted(((20.0, 0.0), (40.0, 0.0)), 5.0)
        stuck: Wanted = Wanted(((1.0, 1.0),), 5.0)
        self.assertEqual(
            spread(fixed, [first, second, stuck], 2.0),
            [(20.0, 0.0), (40.0, 0.0), (1.0, 1.0)],
        )
        self.assertEqual(spread(fixed, [], 2.0), [])
        with self.assertRaises(ValueError):
            Wanted((), 1.0)

    def test_along(self) -> None:
        """Spots along a line, nearest first, both ways in turn, within
        reach."""
        spots: tuple[Spot, ...] = along((0.0, 0.0), (10.0, 0.0), 3.0, 7.0)
        self.assertEqual(
            spots,
            ((0.0, 0.0), (3.0, 0.0), (-3.0, 0.0), (6.0, 0.0), (-6.0, 0.0)),
        )
        self.assertEqual(
            along((1.0, 1.0), (1.0, 1.0), 3.0, 7.0), ((1.0, 1.0),)
        )
        self.assertEqual(
            along((1.0, 1.0), (2.0, 1.0), 0.0, 7.0), ((1.0, 1.0),)
        )
        diagonal: tuple[Spot, ...] = along((0.0, 0.0), (1.0, 1.0), 2.0, 2.0)
        self.assertAlmostEqual(diagonal[1][0], math.sqrt(2.0))
        self.assertAlmostEqual(diagonal[1][1], math.sqrt(2.0))

    def test_around(self) -> None:
        """Rings of eight, the first spot of each to the left."""
        spots: tuple[Spot, ...] = around((10.0, 10.0), 4.0, 2)
        self.assertEqual(len(spots), 17)
        self.assertEqual(spots[0], (10.0, 10.0))
        self.assertAlmostEqual(spots[1][0], 6.0)
        self.assertAlmostEqual(spots[1][1], 10.0)
        self.assertAlmostEqual(spots[9][0], 2.0)
        self.assertAlmostEqual(math.dist(spots[5], (10.0, 10.0)), 4.0)
        self.assertAlmostEqual(spots[5][0], 14.0)


if __name__ == "__main__":
    unittest.main()
