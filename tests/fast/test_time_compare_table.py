"""Tests of `easycadcam.program.lcnc.time_compare` that need no LinuxCNC."""

import tempfile
import unittest
from pathlib import Path

from easycadcam.program.lcnc import time_compare


class TestOurSide(unittest.TestCase):
    """The test square, timed on our simulator, and the table."""

    def test_square_on_the_simulator(self) -> None:
        """Every kind of move is in it; the simulator's total is about
        the G-code writer's own estimate (`CNC.minutes`)."""
        text: str = time_compare.square_program()
        kinds: dict[int, time_compare.LineKind] = time_compare.line_kinds(text)
        with tempfile.TemporaryDirectory() as directory:
            program: Path = Path(directory) / "square.ngc"
            program.write_text(text, encoding="utf-8", newline="\n")
            ours: dict[int, float] = time_compare.simulated_times(program, 1.0)
        rows: dict[str, time_compare.Comparison] = {
            row.kind: row for row in time_compare.compare(kinds, ours, ours)
        }
        for kind in ("rapid", "feed", "short feed", "arc"):
            with self.subTest(kind=kind):
                self.assertGreater(rows[kind].lines, 0)
                self.assertGreater(rows[kind].ours, 0.0)
        self.assertAlmostEqual(rows["total"].ours, 61.0, delta=3.0)
        table: str = time_compare.table(1.0, list(rows.values()))
        self.assertIn("| total | 58 |", table)
        self.assertIn("| 1.00 |", table)


if __name__ == "__main__":
    unittest.main()
