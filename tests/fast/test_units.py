"""Tests of `layeredtree.drawing.units` and the base's letters: plain
numbers of grid steps and degrees, no lengths with units
(`T.ge~4` #m65, #m70)."""

import unittest

from layeredtree.drawing import units
from layeredtree.drawing.letters import Letter, next_letter, value_problem
from layeredtree.drawing.values import letter_values, refresh_formulas


class UnitsTest(unittest.TestCase):
    """The base's own units."""

    def test_plain(self) -> None:
        """Plain numbers, fractions and mixed numbers are grid steps."""
        self.assertEqual(units.length("3"), 3.0)
        self.assertEqual(units.length("3/4"), 0.75)
        self.assertEqual(units.length("3-7/8"), 3.875)
        self.assertEqual(units.length("-1.5"), -1.5)
        self.assertEqual(units.unit_of("3"), "")
        with self.assertRaises(ValueError):
            units.length("six")

    def test_angles(self) -> None:
        """Angles are degrees (or radians), told by their unit."""
        self.assertTrue(units.is_angle("59 deg"))
        self.assertFalse(units.is_angle("59"))
        self.assertEqual(units.degrees("59 deg"), 59.0)
        self.assertAlmostEqual(units.degrees("1 rad"), 57.29577951)
        with self.assertRaises(ValueError):
            units.degrees("59")

    def test_no_lengths(self) -> None:
        """With no application's units, a length naming one is
        refused, and the problem lists only `deg`."""
        self.assertEqual(units.length_units(), ())
        self.assertEqual(value_problem("6"), "")
        self.assertEqual(value_problem("59 deg"), "")
        problem: str = value_problem("6 in")
        self.assertIn("is not a number or a value with a unit", problem)
        self.assertIn("units: deg)", problem)
        self.assertEqual(units.length_text(2.5, ""), "2.5")

    def test_letters(self) -> None:
        """Letters work out in grid steps; a formula's value is plain
        when its lengths are; a new letter is a plain 1."""
        letters: list[Letter] = [
            Letter("W", default="4"),
            Letter("H", formula="W / 2"),
            Letter("A", default="30 deg"),
        ]
        refresh_formulas(letters)
        self.assertEqual(letters[1].default, "2")
        values: dict[str, float] = letter_values(letters)
        self.assertEqual(values["W"], 4.0)
        self.assertAlmostEqual(values["A"], 0.5235987756)
        self.assertEqual(next_letter(letters), Letter("B", default="1"))


if __name__ == "__main__":
    unittest.main()
