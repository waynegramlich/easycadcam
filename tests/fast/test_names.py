"""Tests of the names users give directories (`T.d~8` #D16)."""

import tempfile
import unittest
from pathlib import Path

from scraftcam.program import names


class NamesTest(unittest.TestCase):
    """Good names, taken names and the next free one."""

    def test_good_and_bad(self) -> None:
        """Letters, digits and `_`, no `_` at either end."""
        self.assertEqual(names.problem("My_Vise2"), "")
        self.assertEqual(names.problem("v"), "")
        self.assertIn("needed", names.problem(""))
        self.assertIn("start or end", names.problem("_vise"))
        self.assertIn("start or end", names.problem("vise_"))
        self.assertIn("letters, digits", names.problem("my vise"))
        self.assertIn("letters, digits", names.problem("vise-2"))

    def test_taken_ignores_case(self) -> None:
        """`Vise` is taken where `vise` is, as on Windows."""
        self.assertIn("taken", names.problem("Vise", ["vise"]))
        self.assertEqual(names.problem("Vise", ["vise_2"]), "")

    def test_free(self) -> None:
        """The name itself, else the least `_N` from 2 that is free."""
        self.assertEqual(names.free("vise", []), "vise")
        self.assertEqual(names.free("vise", ["Vise"]), "vise_2")
        self.assertEqual(names.free("vise", ["vise", "VISE_2"]), "vise_3")

    def test_taken_in(self) -> None:
        """A directory's names, each up to its first dot."""
        with tempfile.TemporaryDirectory() as scratch:
            place: Path = Path(scratch)
            (place / "vise").mkdir()
            (place / "README.md").write_text("")
            self.assertEqual(names.taken_in(place), ["README", "vise"])
            self.assertEqual(names.taken_in(place / "none"), [])


if __name__ == "__main__":
    unittest.main()
