"""Our simulator's times against LinuxCNC's, by kind of move (#g82).

Run about once a week, with LinuxCNC installed (its `lcnc` box
running; `podman start lcnc` if it is stopped):

```
EASYCADCAM_LINUXCNC=1 python3 -m unittest tests.lcnc.test_time_compare
```

It takes about 90 seconds.  Measured 2026-12-05 (the test square,
`time_compare.square_program()`), with acceleration in our simulator
(`T.cps~3.5` #g83): at 1x, feeds, arcs and short feeds within 5% and
the total within 1%; at 10x feeds within 1%, arcs 6%, short feeds
12%, the total 3%.  (Without acceleration, the total at 10x was 20%
apart.)  The bounds below leave room for timing noise; a change in
either controller that moves a kind past them shows here.
"""

import os
import tempfile
import unittest
from pathlib import Path
from typing import ClassVar

from layeredtree.overrides import override

from easycadcam.program.lcnc import time_compare
from easycadcam.program.lcnc.time_compare import Comparison

# How far LinuxCNC may be from ours, as a fraction of ours, by kind:
# at 1x, and at 10x (where acceleration shows).
AT_1X: dict[str, float] = {
    "feed": 0.05,
    "arc": 0.05,
    "short feed": 0.10,
    "total": 0.10,
}
AT_10X: dict[str, float] = {
    "feed": 0.05,
    "arc": 0.10,
    "short feed": 0.25,
    "total": 0.10,
}


@unittest.skipUnless(
    os.environ.get("EASYCADCAM_LINUXCNC"), "EASYCADCAM_LINUXCNC is not set"
)
class TestTimeCompare(unittest.TestCase):
    """The test square at 1x and 10x on both controllers."""

    rows: ClassVar[dict[float, dict[str, Comparison]]]

    @classmethod
    @override
    def setUpClass(cls) -> None:
        """Run the square at both speeds on both, once for all tests."""
        text: str = time_compare.square_program()
        kinds: dict[int, time_compare.LineKind] = time_compare.line_kinds(text)
        cls.rows = {}
        with (
            time_compare.linuxcnc_server(),
            tempfile.TemporaryDirectory() as directory,
        ):
            program: Path = Path(directory) / "square.ngc"
            program.write_text(text, encoding="utf-8", newline="\n")
            speed: float
            for speed in (1.0, 10.0):
                rows: list[Comparison] = time_compare.compare(
                    kinds,
                    time_compare.simulated_times(program, speed),
                    time_compare.linuxcnc_times(program, speed),
                )
                print(time_compare.table(speed, rows))
                cls.rows[speed] = {row.kind: row for row in rows}

    def check(self, speed: float, bounds: dict[str, float]) -> None:
        """Each kind within its bound, at a speed."""
        kind: str
        bound: float
        for kind, bound in bounds.items():
            row: Comparison = self.rows[speed][kind]
            with self.subTest(speed=speed, kind=kind):
                self.assertGreater(row.ours, 0.0)
                self.assertLessEqual(
                    abs(row.linuxcnc - row.ours) / row.ours, bound, row
                )

    def test_at_1x(self) -> None:
        """At the programmed feeds, the times agree closely."""
        self.check(1.0, AT_1X)

    def test_at_10x(self) -> None:
        """At 10x, within what acceleration explains."""
        self.check(10.0, AT_10X)


if __name__ == "__main__":
    unittest.main()
