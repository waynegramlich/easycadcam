"""Tests for `polygon_model.py`: a rounded polygon sketched and
modeled through SolidCraft (`layeredtree.drawing.geometry`'s own tests
moved to `layeredtree`'s `tests/fast/test_geometry.py`, `T.t~5` #S7)."""

import types
import unittest
from collections.abc import Sequence
from typing import cast

from layeredtree.drawing.geometry import Corner, Hole, RoundedPolygon

from easycadcam.program import polygon_model
from easycadcam.program.pybind.scraftpybind import PyBind


# Function `box()`:
# The arguments read like the constructor's, in the same order.
# pylint: disable-next=too-many-arguments,too-many-positional-arguments
def box(
    name: str,
    low: float,
    high: float,
    z_start: float,
    z_end: float,
    children: Sequence[RoundedPolygon] = (),
) -> RoundedPolygon:
    """Return a square with sharp corners.

    Arguments:
    * `name` (`str`): Its name.
    * `low` (`float`): Its lowest X and Y.
    * `high` (`float`): Its highest X and Y.
    * `z_start` (`float`): The height it starts at.
    * `z_end` (`float`): The height it ends at.
    * `children` (`tuple[RoundedPolygon, ...]`): Its children.

    Returns:
    * (`RoundedPolygon`): The square.
    """
    # Counter-clockwise from the low corner.
    places: tuple[tuple[float, float], ...] = (
        (low, low),
        (high, low),
        (high, high),
        (low, high),
    )
    return RoundedPolygon(
        name,
        tuple(Corner(*place) for place in places),
        z_start,
        z_end,
        children,
    )


class _Sketch:
    """Stands in for SolidCraft's `sketch` commands, counting curves."""

    def __init__(self) -> None:
        self.circles: list[dict[str, object]] = []
        self.count: int = 0

    def _curve(self) -> dict[str, list[str]]:
        self.count += 1
        return {"curves": [f"c{self.count}"]}

    def line(self, **_arguments: object) -> dict[str, list[str]]:
        """Draw a line."""
        return self._curve()

    def arc_center_point(self, **_arguments: object) -> dict[str, list[str]]:
        """Draw an arc."""
        return self._curve()

    def circle_center(self, **arguments: object) -> dict[str, list[str]]:
        """Draw a circle."""
        self.circles.append(arguments)
        return self._curve()


class PolygonModelTest(unittest.TestCase):
    """A rounded polygon in SolidCraft."""

    def test_sketch(self) -> None:
        """The sketch has the outline, and what runs the whole height."""
        through = Hole(5.0, 5.0, 1.0, 1.0, 0.0)
        blind = Hole(2.0, 2.0, 0.5, 1.0, 0.5)
        counterbore = box(
            "Cut", 6.0, 9.0, 1.0, 0.0, [box("In", 7.0, 8.0, 0.0, 1.0)]
        )
        plate = box("P", 0.0, 10.0, 0.0, 1.0, [through, blind, counterbore])
        sketch = _Sketch()
        # A stand-in with only the `sketch` commands that are used.
        solidcraft = cast(PyBind, types.SimpleNamespace(sketch=sketch))
        curves = polygon_model.sketch(plate, solidcraft, 25.4)
        self.assertEqual(len(curves), 4 + 1 + 4)
        self.assertEqual(len(sketch.circles), 1)
        self.assertEqual(sketch.circles[0]["diameter"], 25.4)
        self.assertEqual(sketch.circles[0]["center"], (127.0, 127.0))

    def test_root_must_go_up(self) -> None:
        """A root going down is refused before SolidCraft is used."""
        hole = Hole(5.0, 5.0, 1.0, 1.0, 0.0)
        with self.assertRaisesRegex(ValueError, "must go up"):
            # Refused before SolidCraft is used, so none is given.
            polygon_model.model(hole, None)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
