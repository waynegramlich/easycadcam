"""Shop names the notes' keys keep (`T.d~8` #j52): `guide` and
`shop`, refused for a new or copied shop.

Run alone with `python3 -m unittest tests.fast.test_reserved_names`.
"""

import tempfile
import unittest

from overlay_tree_gui.notes import reserved_shop_name
from scraftcam.program.gui.app import copy_problem


class ReservedNamesTest(unittest.TestCase):
    """`guide` and `shop` in any case; others fine."""

    def test_reserved(self) -> None:
        """The two names, any case, say why; others are fine."""
        for name in ("guide", "Guide", "SHOP", " shop "):
            self.assertIn("kept for the notes", reserved_shop_name(name))
        for name in ("garage", "guides", "my shop"):
            self.assertEqual(reserved_shop_name(name), "")

    def test_copy_refused(self) -> None:
        """[Copy Shop] and [New Shop] refuse them, saying why."""
        with tempfile.TemporaryDirectory() as temporary:
            self.assertIn(
                "kept for the notes", copy_problem(temporary, "Guide")
            )
            self.assertEqual(copy_problem(temporary, "garage"), "")


if __name__ == "__main__":
    unittest.main()
