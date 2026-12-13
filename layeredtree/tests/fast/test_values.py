"""Tests of `layeredtree.drawing.values` in the base's own units, grid
steps and degrees (`T.t~5` #S7: before, only `easycadcam`'s outline
tests reached it, in inches)."""

import unittest

from layeredtree.drawing.dimensions import (
    HORIZONTAL,
    ORIGIN,
    RADIUS,
    VERTICAL,
    Dimension,
    drawn_marks,
)
from layeredtree.drawing.letters import Letter
from layeredtree.drawing.values import (
    crossings,
    evaluate,
    fillet_problems,
    formula_names,
    formula_problem,
    letter_values,
    letters_bad,
    placed_corners,
    real_corners,
    refresh_formulas,
    set_letters,
)

# A box drawn 2 x 1 from the origin, counter-clockwise; its letters
# make it W x H.
BOX: list[tuple[float, float]] = [
    (0.0, 0.0),
    (2.0, 0.0),
    (2.0, 1.0),
    (0.0, 1.0),
]

# The marks the drawing shows (level and upright edges, corners on an
# axis), then its width and height.
BOX_DIMENSIONS: list[Dimension] = [
    *drawn_marks(BOX),
    Dimension("W", HORIZONTAL, ORIGIN, 1),
    Dimension("H", VERTICAL, 1, 2),
]


# Function `box_letters()`:
def box_letters(width: str = "4", height: str = "2") -> list[Letter]:
    """Return the box's letters.

    Arguments:
    * `width` (`str`): W's value.
    * `height` (`str`): H's value.

    Returns:
    * (`list[Letter]`): W, H, and R = H / 4, a fillet.
    """
    return [
        Letter("W", default=width),
        Letter("H", default=height),
        Letter("R", formula="H / 4", fillet=True),
    ]


class FormulasTest(unittest.TestCase):
    """Formulas: the letters they name, their problems, their values."""

    def test_names(self) -> None:
        """Each letter once, in order; functions are not letters."""
        self.assertEqual(formula_names("W - T + W"), ["W", "T"])
        self.assertEqual(formula_names("sqrt(A) * 2"), ["A"])
        self.assertEqual(formula_names("3"), [])

    def test_evaluate(self) -> None:
        """Arithmetic, functions and letters; an unknown letter or bad
        text is refused."""
        self.assertEqual(evaluate("W / 2 + 1", {"W": 4.0}), 3.0)
        self.assertAlmostEqual(evaluate("sqrt(W)", {"W": 9.0}), 3.0)
        with self.assertRaises(ValueError):
            evaluate("Q + 1", {})
        with self.assertRaises(ValueError):
            evaluate("W +", {"W": 1.0})

    def test_problems(self) -> None:
        """A good formula has none; one naming no such letter, or bad,
        says so; a letter given a value has none."""
        letters: list[Letter] = [
            *box_letters(),
            Letter("Q", formula="Z * 2"),
            Letter("S", formula="W *"),
        ]
        self.assertEqual(formula_problem(letters, 0), "")
        self.assertEqual(formula_problem(letters, 2), "")
        self.assertIn("Z", formula_problem(letters, 3))
        self.assertNotEqual(formula_problem(letters, 4), "")

    def test_refresh_and_set(self) -> None:
        """A formula letter's value follows its letters, when they are
        set too."""
        letters: list[Letter] = box_letters()
        refresh_formulas(letters)
        self.assertEqual(letters[2].default, "0.5")
        set_letters(letters, {"H": "8"})
        self.assertEqual(letters[1].default, "8")
        self.assertEqual(letters[2].default, "2")
        self.assertEqual(
            letter_values(letters), {"W": 4.0, "H": 8.0, "R": 2.0}
        )

    def test_bad_letter(self) -> None:
        """A letter a dimension uses with a bad value is bad; one no
        dimension uses is not counted."""
        self.assertFalse(letters_bad(box_letters(), BOX_DIMENSIONS))
        self.assertTrue(letters_bad(box_letters(width="wide"), BOX_DIMENSIONS))
        self.assertFalse(letters_bad(box_letters(width="wide"), []))


class CornersTest(unittest.TestCase):
    """Corners placed where the letters put them."""

    def test_real_corners(self) -> None:
        """The box at its letters' size; with a bad value, none."""
        self.assertEqual(
            real_corners(BOX, box_letters(), BOX_DIMENSIONS),
            [(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (0.0, 2.0)],
        )
        self.assertIsNone(
            real_corners(BOX, box_letters(width="wide"), BOX_DIMENSIONS)
        )
        # Its height not given: the top corners are not placed.
        self.assertIsNone(
            real_corners(BOX, box_letters(), BOX_DIMENSIONS[:-1])
        )

    def test_placed_to_scale(self) -> None:
        """Placed to the drawing's scale, picked once; a bad value
        leaves the corners as drawn."""
        placed, scale = placed_corners(BOX, box_letters(), BOX_DIMENSIONS)
        self.assertGreater(scale, 0.0)
        self.assertAlmostEqual(placed[2][0] / placed[2][1], 2.0)
        same, _ = placed_corners(
            BOX, box_letters(width="wide"), BOX_DIMENSIONS
        )
        self.assertEqual(same, BOX)

    def test_fillets(self) -> None:
        """A fillet that fits says nothing; one too big for its edges
        says so at its corner."""
        rounded: list[Dimension] = [
            *BOX_DIMENSIONS,
            Dimension("R", RADIUS, 2, 2),
        ]
        self.assertEqual(fillet_problems(BOX, box_letters(), rounded), {})
        too_big: list[Letter] = [
            Letter("W", default="4"),
            Letter("H", default="2"),
            Letter("R", default="3", fillet=True),
        ]
        problems: dict[int, str] = fillet_problems(BOX, too_big, rounded)
        self.assertEqual(list(problems), [2])
        self.assertIn("R", problems[2])

    def test_crossings(self) -> None:
        """A box crosses nothing; a bow tie's edges cross."""
        self.assertEqual(crossings(BOX), [])
        bow: list[tuple[float, float]] = [
            (0.0, 0.0),
            (2.0, 1.0),
            (2.0, 0.0),
            (0.0, 1.0),
        ]
        self.assertNotEqual(crossings(bow), [])


if __name__ == "__main__":
    unittest.main()
