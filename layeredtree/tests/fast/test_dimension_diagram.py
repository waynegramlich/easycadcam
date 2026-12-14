"""Tests of `layeredtree.drawing.dimension_diagram`, a drawing's
dimensions and fillets as strokes, in the base's grid steps (`T.t~5`
#S7: before, only `easycadcam`'s outline tests reached it)."""

import unittest

from layeredtree.drawing.diagram import Stroke, Weight
from layeredtree.drawing.dimension_diagram import (
    dimension_strokes,
    drawing_scale,
    fillet_arcs,
    letter_title,
    rounded,
    turned_strokes,
)
from layeredtree.drawing.dimensions import (
    ANGLE,
    HORIZONTAL,
    LENGTH,
    ORIGIN,
    RADIUS,
    VERTICAL,
    Dimension,
    drawn_marks,
)
from layeredtree.drawing.geometry import ArcSegment, LineSegment
from layeredtree.drawing.geometry_file import Geometry
from layeredtree.drawing.letters import Letter

# A house drawn from the origin: a 4 x 2 box and a roof's apex.
HOUSE: list[tuple[float, float]] = [
    (0.0, 0.0),
    (4.0, 0.0),
    (4.0, 2.0),
    (2.0, 3.0),
    (0.0, 2.0),
]


# Function `house()`:
def house() -> Geometry:
    """Return the house, dimensioned: its width, wall, a roof slope's
    length and angle, and a fillet at the bottom right corner.

    Returns:
    * (`Geometry`): The drawing.
    """
    return Geometry(
        points=list(HOUSE),
        letters=[
            Letter("W", name="Width", default="4", help="Across."),
            Letter("H", default="2"),
            Letter("S", formula="sqrt(5)"),
            Letter("A", default="26.565 deg"),
            Letter("R", default="0.5", fillet=True),
        ],
        dimensions=[
            *drawn_marks(HOUSE),
            Dimension("W", HORIZONTAL, ORIGIN, 1, offset=-1.0),
            Dimension("H", VERTICAL, 1, 2, offset=1.0),
            Dimension("S", LENGTH, 2, 3),
            Dimension("A", ANGLE, 2, 3, offset=1.0),
            Dimension("R", RADIUS, 1, 1),
        ],
    )


class StrokesTest(unittest.TestCase):
    """Every kind of dimension drawn."""

    def test_scale(self) -> None:
        """Drawn as big as its letters say: one step a unit."""
        self.assertAlmostEqual(drawing_scale(house()), 1.0)

    def test_each_kind(self) -> None:
        """Each dimension and mark has strokes; a measure has its
        letter's text among them."""
        outline: Geometry = house()
        fillets = fillet_arcs(outline)
        dimension: Dimension
        for dimension in outline.dimensions:
            strokes: list[Stroke] = dimension_strokes(
                outline, dimension, fillets, 0.3
            )
            self.assertTrue(strokes, dimension)
        width: list[Stroke] = dimension_strokes(
            outline, outline.dimensions[-5], fillets, 0.3
        )
        self.assertGreater(len(width), 1)

    def test_fillets(self) -> None:
        """The rounded corner's arc, and the polygon with it: four edges
        and the arc, the arc between the edges it rounds."""
        outline: Geometry = house()
        fillets = fillet_arcs(outline)
        self.assertEqual(list(fillets), [1])
        self.assertAlmostEqual(fillets[1].arc.radius, 0.5)
        segments = rounded(outline.points, [0, 1, 2, 3, 4], fillets)
        self.assertEqual(len(segments), 6)
        self.assertIsInstance(segments[1], ArcSegment)
        self.assertIsInstance(segments[0], LineSegment)

    def test_turned(self) -> None:
        """A quarter turn clockwise about the origin."""
        stroke: Stroke = Stroke(
            (LineSegment((1.0, 0.0), (2.0, 0.0)),), Weight.THIN
        )
        turned: list[Stroke] = turned_strokes([stroke])
        segment = turned[0].segments[0]
        assert isinstance(segment, LineSegment)
        self.assertAlmostEqual(segment.start[0], 0.0)
        self.assertAlmostEqual(segment.start[1], -1.0)

    def test_letter_title(self) -> None:
        """The letter, its name, its value or formula, its help."""
        self.assertEqual(
            letter_title(Letter("W", name="Width", default="4", help="X.")),
            "W: Width = 4.  X.",
        )
        self.assertEqual(
            letter_title(Letter("S", formula="W / 2")), "S = W / 2"
        )


if __name__ == "__main__":
    unittest.main()
