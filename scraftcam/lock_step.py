"""Where a page's Markdown and the page as shown line up, for the
built-in [Edit] tab's one scroll bar (`T.d~8` #e64).

The first line after one or more blank lines (and the first line) is
lined up with its text in the page as shown, found by its letters and
digits alone; between those places both sides move in proportion.

No Qt here.
"""

import re
from dataclasses import dataclass, field

# How many letters and digits of a line are looked for.
KEY_LENGTH: int = 24

# A link's target, which the page does not show.
LINK_TARGET: re.Pattern[str] = re.compile(r"\]\([^)]*\)")


@dataclass(frozen=True, slots=True)
class Knot:
    """A place where both sides line up.

    Attributes:
    * `u` (`float`): Where the one scroll bar is there.
    * `left` (`float`): The Markdown's scroll there, in pixels.
    * `right` (`float`): The page's scroll there, in pixels.

    Constructor:
    * `Knot(u, left, right)`
    """

    # Constructor arguments:
    u: float = field(init=True)
    left: float = field(init=True)
    right: float = field(init=True)


def key_of(line: str) -> str:
    """Return the letters and digits a line shows, lower case.

    Arguments:
    * `line` (`str`): A line of Markdown.

    Returns:
    * (`str`): Its first `KEY_LENGTH` letters and digits, a link's
      target left out.
    """
    shown: str = LINK_TARGET.sub("]", line)
    return "".join(char for char in shown.lower() if char.isalnum())[
        :KEY_LENGTH
    ]


def chunk_starts(markdown: str) -> list[tuple[int, str]]:
    """Return the first line of each chunk: the first line, and each
    line after one or more blank lines.

    Arguments:
    * `markdown` (`str`): The page's Markdown.

    Returns:
    * (`list[tuple[int, str]]`): Each line's number (from 0) and its
      key (`key_of()`), those with no letters left out.
    """
    starts: list[tuple[int, str]] = []
    blank: bool = True
    number: int
    line: str
    for number, line in enumerate(markdown.split("\n")):
        if not line.strip():
            blank = True
            continue
        if blank:
            key: str = key_of(line)
            if key:
                starts.append((number, key))
        blank = False
    return starts


def find_keys(shown: str, keys: list[str]) -> list[int]:
    """Find each key in the page as shown, in order.

    Arguments:
    * `shown` (`str`): The page's text as shown.
    * `keys` (`list[str]`): The keys (`key_of()`), in order.

    Returns:
    * (`list[int]`): Each key's place in `shown`; -1 for a key not
      found after the one before.
    """
    # The letters and digits alone, each with its place in `shown`.
    letters: list[str] = []
    places: list[int] = []
    place: int
    char: str
    for place, char in enumerate(shown.lower()):
        if char.isalnum():
            letters.append(char)
            places.append(place)
    text: str = "".join(letters)

    # Each found after the last one found.
    found: list[int] = []
    start: int = 0
    key: str
    for key in keys:
        at: int = text.find(key, start)
        if at < 0:
            found.append(-1)
            continue
        found.append(places[at])
        start = at + len(key)
    return found


def knots(
    pairs: list[tuple[float, float]], left_end: float, right_end: float
) -> list[Knot]:
    """Return the knots of the one scroll bar.

    Arguments:
    * `pairs` (`list[tuple[float, float]]`): The places that line up,
      each the Markdown's and the page's scroll, in pixels.
    * `left_end` (`float`): The Markdown's furthest scroll.
    * `right_end` (`float`): The page's furthest scroll.

    Returns:
    * (`list[Knot]`): From both tops to both ends, each knot further
      on both sides than the one before; between knots the scroll bar
      moves as far as the side that moves furthest.
    """
    made: list[Knot] = [Knot(0.0, 0.0, 0.0)]
    left: float
    right: float
    for left, right in [*pairs, (left_end, right_end)]:
        left = min(left, left_end)
        right = min(right, right_end)
        last: Knot = made[-1]
        if left <= last.left or right <= last.right:
            continue
        made.append(
            Knot(
                last.u + max(left - last.left, right - last.right), left, right
            )
        )
    if made[-1].left < left_end or made[-1].right < right_end:
        last = made[-1]
        made.append(
            Knot(
                last.u + max(left_end - last.left, right_end - last.right),
                left_end,
                right_end,
            )
        )
    return made


def to_sides(made: list[Knot], u: float) -> tuple[float, float]:
    """Return both sides' scroll for the one scroll bar's place.

    Arguments:
    * `made` (`list[Knot]`): The knots (`knots()`).
    * `u` (`float`): The scroll bar's place.

    Returns:
    * (`tuple[float, float]`): The Markdown's and the page's scroll.
    """
    index: int
    for index in range(1, len(made)):
        low: Knot = made[index - 1]
        high: Knot = made[index]
        if u <= high.u:
            part: float = (u - low.u) / (high.u - low.u)
            return (
                low.left + part * (high.left - low.left),
                low.right + part * (high.right - low.right),
            )
    return (made[-1].left, made[-1].right)


def from_left(made: list[Knot], left: float) -> float:
    """Return the one scroll bar's place for the Markdown's scroll.

    Arguments:
    * `made` (`list[Knot]`): The knots (`knots()`).
    * `left` (`float`): The Markdown's scroll, in pixels.

    Returns:
    * (`float`): The scroll bar's place.
    """
    return from_side(made, left, right=False)


def from_right(made: list[Knot], right: float) -> float:
    """Return the one scroll bar's place for the page's scroll.

    Arguments:
    * `made` (`list[Knot]`): The knots (`knots()`).
    * `right` (`float`): The page's scroll, in pixels.

    Returns:
    * (`float`): The scroll bar's place.
    """
    return from_side(made, right, right=True)


def from_side(made: list[Knot], value: float, *, right: bool) -> float:
    """Return the one scroll bar's place for one side's scroll.

    Arguments:
    * `made` (`list[Knot]`): The knots (`knots()`).
    * `value` (`float`): That side's scroll, in pixels.
    * `right` (`bool`): True for the page, False for the Markdown.

    Returns:
    * (`float`): The scroll bar's place.
    """
    index: int
    for index in range(1, len(made)):
        low: Knot = made[index - 1]
        high: Knot = made[index]
        start: float = low.right if right else low.left
        end: float = high.right if right else high.left
        if value <= end:
            # A side that does not move here (only at the end).
            part: float = (
                0.0 if end <= start else (value - start) / (end - start)
            )
            return low.u + part * (high.u - low.u)
    return made[-1].u
