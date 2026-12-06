"""Tests for `scraftcam.program.lock_step`: the [Edit] tab's one scroll bar
(`T.d~8` #e64)."""

import unittest

from scraftcam.program import lock_step

# A page: a heading, a paragraph of two lines, a list, a link.
PAGE: str = (
    "# The Title\n\nFirst line,\nsecond line.\n\n\n"
    "* one\n* two\n\nSee [the guide](docs/guide.md).\n"
)


class LockStepTest(unittest.TestCase):
    """Chunks found in the page as shown, and the knots between."""

    def test_chunk_starts(self) -> None:
        """The first line, and each after blank lines."""
        self.assertEqual(
            lock_step.chunk_starts(PAGE),
            [
                (0, "thetitle"),
                (2, "firstline"),
                (6, "one"),
                (9, "seetheguide"),
            ],
        )

    def test_find_keys(self) -> None:
        """Found in order, marks and link targets ignored."""
        shown: str = "The Title\nFirst line, second line.\none\ntwo\n"
        shown += "See the guide."
        found: list[int] = lock_step.find_keys(
            shown, ["thetitle", "firstline", "one", "missing", "seetheguide"]
        )
        self.assertEqual(found[0], 0)
        self.assertTrue(shown[found[1] :].startswith("First line,"))
        self.assertEqual(shown[found[2] :][:3], "one")
        self.assertEqual(found[3], -1)
        self.assertEqual(shown[found[4] :], "See the guide.")

    def test_knots_line_up(self) -> None:
        """At each knot both sides line up; between, in proportion;
        and each side maps back to the same place."""
        made: list[lock_step.Knot] = lock_step.knots(
            [(0, 0), (100, 300), (50, 400), (200, 500)], 400, 600
        )
        self.assertEqual(
            [(knot.left, knot.right) for knot in made],
            [(0, 0), (100, 300), (200, 500), (400, 600)],
        )
        knot: lock_step.Knot
        for knot in made:
            self.assertEqual(
                lock_step.to_sides(made, knot.u), (knot.left, knot.right)
            )
            self.assertAlmostEqual(
                lock_step.from_left(made, knot.left), knot.u
            )
            self.assertAlmostEqual(
                lock_step.from_right(made, knot.right), knot.u
            )
        middle: tuple[float, float] = lock_step.to_sides(
            made, (made[1].u + made[2].u) / 2
        )
        self.assertEqual(middle, (150, 400))

    def test_one_side_short(self) -> None:
        """A side that can not scroll stays at its top."""
        made: list[lock_step.Knot] = lock_step.knots([(0, 0)], 0, 300)
        self.assertEqual(lock_step.to_sides(made, made[-1].u), (0, 300))
        self.assertEqual(lock_step.from_left(made, 0), 0)


if __name__ == "__main__":
    unittest.main()
