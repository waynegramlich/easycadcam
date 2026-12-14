"""Where a drawing's circles go so that none lies on another (`T.ge~4`
#q89): no Qt.  Some circles stand exactly where their point is (a
corner, an arrow's end) and never move; the others (an edge's middle,
an arrow's middle, a label's, a shape's ⊕) each have a preferred spot
and other spots they may take instead, in order, and take the first
that is clear of every circle placed before them.  Everything is in
screen pixels, as the circles are the same size at any zoom.
"""

import math
from dataclasses import dataclass, field

# A point on the screen, in pixels.
Spot = tuple[float, float]


# Class `Placed`:
@dataclass(frozen=True, slots=True)
class Placed:
    """A circle where it is.

    Attributes:
    * `at` (`Spot`): Its middle.
    * `radius` (`float`): Its radius.

    Constructor:
    * `Placed(at, radius)`
    """

    # Constructor arguments:
    at: Spot = field(init=True)
    radius: float = field(init=True)


# Class `Wanted`:
@dataclass(frozen=True, slots=True)
class Wanted:
    """A circle that may be nudged.

    Attributes:
    * `choices` (`tuple[Spot, ...]`): The spots it may take, the
      preferred first; never empty.
    * `radius` (`float`): Its radius.

    Constructor:
    * `Wanted(choices, radius)`
    """

    # Constructor arguments:
    choices: tuple[Spot, ...] = field(init=True)
    radius: float = field(init=True)

    # Method `Wanted.__post_init__()`:
    def __post_init__(self) -> None:
        """Check that there is a spot.

        Raises:
        * `ValueError`: When there is none.
        """
        if not self.choices:
            raise ValueError("a circle needs a spot")


# Function `clear()`:
def clear(at: Spot, radius: float, placed: list[Placed], gap: float) -> bool:
    """Tell whether a circle at a spot keeps `gap` from every other.

    Arguments:
    * `at` (`Spot`): Its middle.
    * `radius` (`float`): Its radius.
    * `placed` (`list[Placed]`): The circles already placed.
    * `gap` (`float`): The least room between two circles.

    Returns:
    * (`bool`): Whether it does.
    """
    return all(
        math.dist(at, other.at) >= radius + other.radius + gap
        for other in placed
    )


# Function `spread()`:
def spread(
    fixed: list[Placed], wanted: list[Wanted], gap: float
) -> list[Spot]:
    """Place the circles that may be nudged, in order, each on its first
    spot clear of the fixed ones and those placed before it; one with
    no clear spot takes its preferred one.

    Arguments:
    * `fixed` (`list[Placed]`): The circles that never move.
    * `wanted` (`list[Wanted]`): The others, the most important first.
    * `gap` (`float`): The least room between two circles.

    Returns:
    * (`list[Spot]`): Where each of `wanted` goes, in its order.
    """
    placed: list[Placed] = list(fixed)
    found: list[Spot] = []
    want: Wanted
    for want in wanted:
        spot: Spot = next(
            (
                choice
                for choice in want.choices
                if clear(choice, want.radius, placed, gap)
            ),
            want.choices[0],
        )
        placed.append(Placed(spot, want.radius))
        found.append(spot)
    return found


# Function `along()`:
def along(
    start: Spot, toward: Spot, step: float, reach: float
) -> tuple[Spot, ...]:
    """Return spots on a line through a spot, nearest first, either way
    in turn, no farther than `reach` from it (an edge's middle stays on
    its edge).

    Arguments:
    * `start` (`Spot`): The preferred spot.
    * `toward` (`Spot`): Another point of the line.
    * `step` (`float`): How far apart the spots are.
    * `reach` (`float`): How far from `start` they may be.

    Returns:
    * (`tuple[Spot, ...]`): `start`, then the others.
    """
    dx: float = toward[0] - start[0]
    dy: float = toward[1] - start[1]
    length: float = math.hypot(dx, dy)
    if length == 0.0 or step <= 0.0:
        return (start,)
    ux: float = dx / length
    uy: float = dy / length
    spots: list[Spot] = [start]
    count: int = int(reach // step)
    times: int
    for times in range(1, count + 1):
        way: int
        for way in (1, -1):
            spots.append(
                (
                    start[0] + way * times * step * ux,
                    start[1] + way * times * step * uy,
                )
            )
    return tuple(spots)


# Function `around()`:
def around(start: Spot, step: float, rings: int) -> tuple[Spot, ...]:
    """Return spots in rings around a spot, nearest first: eight a ring,
    beginning to the left (a label's circle sits left of its text,
    `T.ge~4` #q90).

    Arguments:
    * `start` (`Spot`): The preferred spot.
    * `step` (`float`): How far apart the rings are.
    * `rings` (`int`): How many.

    Returns:
    * (`tuple[Spot, ...]`): `start`, then the rings'.
    """
    spots: list[Spot] = [start]
    ring: int
    for ring in range(1, rings + 1):
        turn: int
        for turn in range(8):
            angle: float = math.pi + turn * math.pi / 4.0
            spots.append(
                (
                    start[0] + ring * step * math.cos(angle),
                    start[1] + ring * step * math.sin(angle),
                )
            )
    return tuple(spots)
