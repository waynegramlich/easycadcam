"""Tests of `scraftcam.program.formats`: `format = "N.M"` (`T.d~8`)."""

import unittest

from scraftcam.program.formats import (
    CURRENT,
    Access,
    Format,
    access,
    may_write,
    of,
    parse,
    problem,
)


class FormatTest(unittest.TestCase):
    """Reading `"N.M"`, and what a program may do with each."""

    def test_parse(self) -> None:
        """Only a string of two numbers is a format."""
        self.assertEqual(parse("1.0"), Format(1, 0))
        self.assertEqual(parse("1.10"), Format(1, 10))
        self.assertEqual(str(Format(2, 3)), "2.3")
        for bad in (1.1, 1, "1", "1.", "01.0", "1.0.0", " 1.0", "a.b"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse(bad)
        with self.assertRaises(ValueError):
            Format(-1, 0)

    def test_access(self) -> None:
        """Our N: written up to our M, read only above; another N:
        refused."""
        ours: Format = Format(2, 3)
        self.assertEqual(access(Format(2, 0), ours), Access.WRITE)
        self.assertEqual(access(Format(2, 3), ours), Access.WRITE)
        self.assertEqual(access(Format(2, 4), ours), Access.READ_ONLY)
        self.assertEqual(access(Format(3, 0), ours), Access.REFUSED)
        self.assertEqual(access(Format(1, 9), ours), Access.REFUSED)

    def test_files(self) -> None:
        """A file with no `format` is 1.0; problems say why."""
        self.assertEqual(of({}), Format(1, 0))
        self.assertEqual(of({"format": "1.2"}), Format(1, 2))
        self.assertEqual(problem({"format": str(CURRENT)}), "")
        self.assertEqual(problem({"format": "1.9"}, Format(1, 0)), "")
        self.assertIn("newer", problem({"format": "2.0"}, Format(1, 0)))
        self.assertIn("older", problem({"format": "1.0"}, Format(2, 0)))
        self.assertIn("string", problem({"format": 1.0}))
        self.assertTrue(may_write({"format": "1.0"}, Format(1, 0)))
        self.assertFalse(may_write({"format": "1.1"}, Format(1, 0)))
        self.assertFalse(may_write({"format": "x"}, Format(1, 0)))


if __name__ == "__main__":
    unittest.main()
