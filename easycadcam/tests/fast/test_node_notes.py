"""Tests of notes on whole nodes and the "Internal" layer (`T.d~8`
#S2, #i18, #i19, #i22)."""


# Its set-up is also in `layeredtree`'s `test_node_notes`, which these tests
# can not import (R0801, `T.t~5` #S7).
# pylint: disable=duplicate-code

import shutil
import tempfile
import unittest
from pathlib import Path

from layeredtree import notes
from layeredtree.layers import Flavor, Layer, Mode, package_layers
from layeredtree.notes import Note
from layeredtree.overlay.checks import check_layers
from layeredtree.overrides import override

from easycadcam.program.shop_checks import CHECKS

# A page key, and a node note on it.
PAGE: str = "guide/basics.md"


def node_note(text: str) -> Note:
    """Return a node note on `PAGE`."""
    return Note(PAGE, "", "", "", "", text, node=True)


class InternalLayerTest(unittest.TestCase):
    """The "Internal" layer's notes are shown with the followed."""

    @override
    def setUp(self) -> None:
        """Make a scratch home."""
        self.home: Path = Path(tempfile.mkdtemp())

    @override
    def tearDown(self) -> None:
        """Remove the scratch home."""
        shutil.rmtree(self.home)

    def test_checker_never_detaches(self) -> None:
        """The checker takes a node note as attached."""
        layer: Layer = Layer(
            "internal", self.home, Flavor.NOTES, Mode.READ_WRITE
        )
        (self.home / "guide").mkdir()
        (self.home / PAGE).write_text(
            notes.notes_text([node_note("Found.")]), encoding="utf-8"
        )
        issues: list[str] = [
            str(issue)
            for issue in check_layers([package_layers()[0], layer], CHECKS)
            if issue.layer == "internal"
        ]
        self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main()
