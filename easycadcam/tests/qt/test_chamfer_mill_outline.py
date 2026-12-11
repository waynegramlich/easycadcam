"""The outline chamfer mill against the old model's (`T.tfo~6.5` #463).

Each chamfer mill of the example shop is made twice: from the kind's
outline drawing, `chamfer_mill.mechdraw.toml`, given the mill's letters,
and from `cutter_models.profile()`, the old hand-written model.  Both
half profiles are turned about the axis (no SolidCraft), and their
volumes and boxes must agree.
"""

import unittest
from pathlib import Path

from easycadcam.program.shops import EXAMPLE_SHOP, EXAMPLE_SHOP_FILE, read
from easycadcam.program.solid import SolidRevolved
from easycadcam.program.tooling.cutter_models import (
    profile,
    shop_tools,
)
from easycadcam.tests.qt.test_drill_outline import (
    MM,
    assert_same,
    revolved_tool,
    turned,
)

# The kind's outline drawing.
CHAMFER_MILL: Path = Path(__file__).resolve().parents[3] / (
    EXAMPLE_SHOP / "tools/chamfer_mill/chamfer_mill.mechdraw.toml"
)

# A chamfer mill's shop keys and the outline's letters (the shop
# files are not keyed by the letters yet).
LETTERS: dict[str, str] = {
    "angle": "A",
    "diameter": "D",
    "overall_length": "OAL",
    "shank": "SD",
    "tip_diameter": "TD",
}


# Function `outline_chamfer_mill()`:
def outline_chamfer_mill(tool: dict[str, object]) -> SolidRevolved:
    """Return the outline chamfer mill given a shop one's sizes.

    Arguments:
    * `tool` (`dict[str, object]`): The mill, from `shops.read()`.

    Returns:
    * (`SolidRevolved`): The mill, in millimeters.
    """
    return revolved_tool(
        CHAMFER_MILL, tool, LETTERS, {"SD": "D", "TD": "0 in"}
    )


# Class `TestChamferMillOutline`:
class TestChamferMillOutline(unittest.TestCase):
    """The outline chamfer mill matches the old model, mill by mill."""

    def test_example_chamfer_mills(self) -> None:
        """Volume, radius and length agree for each chamfer mill."""
        mills: list[dict[str, object]] = [
            tool
            for key, tool in shop_tools(read(EXAMPLE_SHOP_FILE))
            if key == "chamfer_mills"
        ]
        self.assertGreaterEqual(len(mills), 1)
        tool: dict[str, object]
        for tool in mills:
            with self.subTest(chamfer_mill=tool["name"]):
                new: tuple[float, float, float] = turned(
                    [
                        (corner.x, corner.y)
                        for corner in outline_chamfer_mill(
                            tool
                        ).profile.corners
                    ]
                )
                old: tuple[float, float, float] = turned(
                    [
                        (r * MM, z * MM)
                        for r, z in profile("chamfer_mills", tool)
                    ]
                )
                assert_same(self, new, old)


if __name__ == "__main__":
    unittest.main()
