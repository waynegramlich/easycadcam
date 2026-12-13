"""Plates the G-code and plot tests cut (`T.t~5` #S7: they came from
`test_geometry`, whose tests moved to `layeredtree`'s; the two sides'
tests can not import each other)."""

# The dumbbell's corners are also in `layeredtree`'s `test_geometry`,
# which these tests can not import (R0801).
# pylint: disable=duplicate-code

from layeredtree.drawing.geometry import Corner, RoundedPolygon

# The dumbbell's corners: two 0.9 x 1.5 lobes joined by a 0.4 wide
# neck, counter-clockwise.
DUMBBELL: tuple[tuple[float, float], ...] = (
    (0.4, 0.4),
    (1.3, 0.4),
    (1.3, 0.95),
    (1.7, 0.95),
    (1.7, 0.4),
    (2.6, 0.4),
    (2.6, 1.9),
    (1.7, 1.9),
    (1.7, 1.35),
    (1.3, 1.35),
    (1.3, 1.9),
    (0.4, 1.9),
)


# Function `square()`:
def square(side: float, radius: float, ccw: bool = True) -> RoundedPolygon:
    """Return a square with one corner at the origin.

    Arguments:
    * `side` (`float`): The length of each side.
    * `radius` (`float`): The radius of every corner.
    * `ccw` (`bool`): True to go counter-clockwise.

    Returns:
    * (`RoundedPolygon`): The square.
    """
    # Counter-clockwise from the origin, else the other way.
    order: list[int] = [0, 1, 2, 3] if ccw else [3, 2, 1, 0]
    places: tuple[tuple[float, float], ...] = (
        (0.0, 0.0),
        (side, 0.0),
        (side, side),
        (0.0, side),
    )
    return RoundedPolygon(
        "Square",
        [Corner(*places[at], radius) for at in order],
        0.0,
        1.0,
    )


# Function `dumbbell()`:
def dumbbell() -> RoundedPolygon:
    """Return the dumbbell, its corners sharp.

    Returns:
    * (`RoundedPolygon`): The shape.
    """
    return RoundedPolygon(
        "Polygon", [Corner(x, y) for x, y in DUMBBELL], 0.0, 1.0
    )
