"""The outline round tools against the old model's (`T.tfo~6.5`,
`T.d~8` #d90-#d93).

Each example tool of the double angle cutter, single and double
countersink and corner rounding mill kinds is made twice: from its
kind's outline drawing, given the tool's letters, and from
`cutter_models.profile()`, the old hand-written model.  Both half
profiles are turned about the axis (no SolidCraft), and their volumes
and boxes must agree.
"""

import math
import unittest
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from easycadcam.program.shops import EXAMPLE_SHOP, EXAMPLE_SHOP_FILE, read
from easycadcam.program.tooling.cutter_models import (
    ARC_STEPS,
    profile,
    shop_tools,
)
from easycadcam.tests.qt.test_drill_outline import (
    MM,
    assert_same,
    revolved_tool,
    turned,
)
from layeredtree.drawing.geometry import Corner

# The example shop, where the kinds' outlines are.
TOOLS: Path = Path(__file__).resolve().parents[3] / EXAMPLE_SHOP / "tools"

# A countersink's shop keys and its outline's letters.
COUNTERSINK: dict[str, str] = {
    "angle": "A",
    "diameter": "D",
    "drill_diameter": "DD",
    "drill_length": "DL",
    "overall_length": "OAL",
    "point_angle": "PA",
}


@dataclass(frozen=True, slots=True)
class Kind:
    """A round kind drawn as an outline, and how to compare it.

    Attributes:
    * `kind` (`str`): The kind (`double_angle_cutter`).
    * `letters` (`dict[str, str]`): Its shop keys' letters.
    * `defaults` (`dict[str, str]`): A letter's value, by letter, when
      a tool does not give it (another letter, or a measure).

    Constructor:
    * `Kind(kind, letters, defaults)`
    """

    # Constructor arguments:
    kind: str = field(init=True)
    letters: dict[str, str] = field(init=True)
    defaults: dict[str, str] = field(init=True)


# The kinds, each with the old model's defaults.
KINDS: tuple[Kind, ...] = (
    Kind(
        "double_angle_cutter",
        {
            "angle": "A",
            "diameter": "D",
            "neck_diameter": "ND",
            "neck_length": "NL",
            "overall_length": "OAL",
            "shank": "SD",
            "width": "W",
        },
        {"SD": "D"},
    ),
    Kind(
        "single_countersink",
        {**COUNTERSINK, "shank": "SD"},
        {"SD": "D", "DL": "DD", "PA": "90 deg"},
    ),
    Kind("double_countersink", COUNTERSINK, {"DL": "DD", "PA": "90 deg"}),
    Kind(
        "corner_rounding_mill",
        {
            "overall_length": "OAL",
            "radius": "R",
            "shank": "SD",
            "tip_diameter": "TD",
        },
        {"SD": "TD"},
    ),
)


# Function `arc()`:
def arc(corners: Sequence[Corner], index: int) -> list[tuple[float, float]]:
    """Return a rounded corner as the old model draws it: its first
    tangent point, then `ARC_STEPS` points along the arc.

    Arguments:
    * `corners` (`Sequence[Corner]`): The profile's corners.
    * `index` (`int`): The rounded one; its edges meet square.

    Returns:
    * (`list[tuple[float, float]]`): The points.
    """
    # The ways to its neighbours, its tangent points and center.
    corner: Corner = corners[index]
    ways: list[tuple[float, float]] = []
    other: Corner
    for other in (corners[index - 1], corners[(index + 1) % len(corners)]):
        length: float = math.dist((corner.x, corner.y), (other.x, other.y))
        ways.append(
            ((other.x - corner.x) / length, (other.y - corner.y) / length)
        )
    radius: float = corner.radius
    ends: list[tuple[float, float]] = [
        (corner.x + way[0] * radius, corner.y + way[1] * radius)
        for way in ways
    ]
    center: tuple[float, float] = (
        ends[0][0] + ways[1][0] * radius,
        ends[0][1] + ways[1][1] * radius,
    )

    # The short way round, from the first end to the second.
    start, end = (
        math.atan2(point[1] - center[1], point[0] - center[0])
        for point in ends
    )
    end += 2 * math.pi * round((start - end) / (2 * math.pi))
    return [ends[0]] + [
        (
            center[0]
            + radius * math.cos(start + (end - start) * step / ARC_STEPS),
            center[1]
            + radius * math.sin(start + (end - start) * step / ARC_STEPS),
        )
        for step in range(1, ARC_STEPS + 1)
    ]


# Function `points()`:
def points(corners: Sequence[Corner]) -> list[tuple[float, float]]:
    """Return a profile's points, its rounded corners drawn as arcs.

    Arguments:
    * `corners` (`Sequence[Corner]`): The profile's corners.

    Returns:
    * (`list[tuple[float, float]]`): The points.
    """
    found: list[tuple[float, float]] = []
    index: int
    corner: Corner
    for index, corner in enumerate(corners):
        found.extend(
            arc(corners, index)
            if corner.radius > 0.0
            else [(corner.x, corner.y)]
        )
    return found


class TestRoundToolOutlines(unittest.TestCase):
    """Each outline round tool matches the old model, tool by tool."""

    def test_example_tools(self) -> None:
        """Volume, radius and length agree for each example tool."""
        tools: list[tuple[str, dict[str, object]]] = shop_tools(
            read(EXAMPLE_SHOP_FILE)
        )
        kind: Kind
        for kind in KINDS:
            mine: list[dict[str, object]] = [
                tool for key, tool in tools if key == f"{kind.kind}s"
            ]
            self.assertGreaterEqual(len(mine), 1, kind.kind)
            tool: dict[str, object]
            for tool in mine:
                with self.subTest(tool=tool["name"]):
                    path: Path = (
                        TOOLS / kind.kind / f"{kind.kind}.mechdraw.toml"
                    )
                    new: tuple[float, float, float] = turned(
                        points(
                            revolved_tool(
                                path, tool, kind.letters, kind.defaults
                            ).profile.corners
                        )
                    )
                    old: tuple[float, float, float] = turned(
                        [
                            (r * MM, z * MM)
                            for r, z in profile(f"{kind.kind}s", tool)
                        ]
                    )
                    assert_same(self, new, old)


if __name__ == "__main__":
    unittest.main()
