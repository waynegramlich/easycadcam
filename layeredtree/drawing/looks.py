"""The looks of a drawing's shapes, its labels and its arrows
(`T.ge~4` #S7): colour, line style, width, text and arrowheads.

Moved from `diagram_file.py` when the diagram editor folded into the
base editor: every `Geometry` may have them.  No Qt here.
"""

import re
from dataclasses import dataclass, field
from enum import StrEnum
from typing import assert_never

# A colour as written: `#` and six hexadecimal digits.
COLOR: re.Pattern[str] = re.compile(r"#[0-9a-fA-F]{6}")

# Ink unless a diagram says otherwise.
BLACK: str = "#000000"

# How far a label may lean, either way (a slant of 1 is 45 degrees).
MOST_SLANT: float = 0.5


# Class `LineStyle`:
class LineStyle(StrEnum):
    """How a shape's line is drawn.

    Attributes:
    * `SOLID`: Unbroken.
    * `DASHED`: Dashes a grid step long.
    * `DOTTED`: Dots.
    """

    SOLID = "solid"
    DASHED = "dashed"
    DOTTED = "dotted"


# Class `Heads`:
class Heads(StrEnum):
    """Which ends of an arrow have heads.

    Attributes:
    * `NONE`: Neither: a plain line.
    * `END`: Its end.
    * `BOTH`: Both ends.
    """

    NONE = "none"
    END = "end"
    BOTH = "both"


# Function `next_line()`:
def next_line(line: LineStyle) -> LineStyle:
    """Return the line style after one, in a cycle ([Line]).

    Arguments:
    * `line` (`LineStyle`): The style now.

    Returns:
    * (`LineStyle`): The next.
    """
    match line:
        case LineStyle.SOLID:
            return LineStyle.DASHED
        case LineStyle.DASHED:
            return LineStyle.DOTTED
        case LineStyle.DOTTED:
            return LineStyle.SOLID
        case _:
            assert_never(line)


# Function `next_heads()`:
def next_heads(heads: Heads) -> Heads:
    """Return the heads after one, in a cycle ([Heads]).

    Arguments:
    * `heads` (`Heads`): The heads now.

    Returns:
    * (`Heads`): The next.
    """
    match heads:
        case Heads.END:
            return Heads.BOTH
        case Heads.BOTH:
            return Heads.NONE
        case Heads.NONE:
            return Heads.END
        case _:
            assert_never(heads)


# Class `Style`:
@dataclass(slots=True)
class Style:
    """A shape's look.

    Attributes:
    * `shape` (`str`): The polygon's or circle's name.
    * `stroke` (`str`): Its line's colour (`#rrggbb`).
    * `fill` (`str`): Its inside's colour; "" for none.
    * `line` (`LineStyle`): How its line is drawn.
    * `width` (`float`): Its line's width, times the thin line.
    * `rounding` (`float`): A polygon's corners rounded this far
      along its edges (grid steps; 0 sharp; `T.ge~4` #m55).

    Constructor:
    * `Style(shape, stroke, fill, line, width, rounding)`
    """

    # Constructor arguments:
    shape: str = field(init=True)
    stroke: str = field(init=True, default=BLACK)
    fill: str = field(init=True, default="")
    line: LineStyle = field(init=True, default=LineStyle.SOLID)
    width: float = field(init=True, default=1.0)
    rounding: float = field(init=True, default=0.0)


# Class `Label`:
# A file's table, each key a field (R0902).
@dataclass(slots=True)
class Label:  # pylint: disable=too-many-instance-attributes
    """A line of text.

    Attributes:
    * `text` (`str`): What it says.
    * `at` (`tuple[float, float]`): Its middle, in grid steps.
    * `height` (`float`): A capital letter's height, in grid steps.
    * `color` (`str`): Its colour (`#rrggbb`).
    * `width` (`float`): Its pen's width, times the thin line.
    * `slant` (`float`): How far it leans right, per its height
      (`-MOST_SLANT` to `MOST_SLANT`; 0 upright).
    * `inside` (`str`): The shape it is written in, which takes it
      along when moved (`T.ge~4` #m51); "" for none.
    * `name` (`str`): Its name, `L1`, `L2`, ..., never given again
      (`T.ge~4` #u43a); "" until its drawing names it.

    Constructor:
    * `Label(text, at, height, color, width, slant, inside, name)`
    """

    # Constructor arguments:
    text: str = field(init=True)
    at: tuple[float, float] = field(init=True)
    height: float = field(init=True, default=1.0)
    color: str = field(init=True, default=BLACK)
    width: float = field(init=True, default=1.0)
    slant: float = field(init=True, default=0.0)
    inside: str = field(init=True, default="")
    name: str = field(init=True, default="")


# Class `Arrow`:
# A file's table, each key a field (R0902).
@dataclass(slots=True)
class Arrow:  # pylint: disable=too-many-instance-attributes
    """A straight arrow (or line).

    Attributes:
    * `start` (`tuple[float, float]`): Where it starts, in grid steps.
    * `end` (`tuple[float, float]`): Where it ends.
    * `color` (`str`): Its colour (`#rrggbb`).
    * `width` (`float`): Its line's width, times the thin line.
    * `heads` (`Heads`): Which ends have heads.
    * `start_on` (`str`): The shape its start is on, which takes it
      along when moved (`T.ge~4` #m50); "" for none.
    * `end_on` (`str`): The shape its end is on; "" for none.
    * `name` (`str`): Its name, `A1`, `A2`, ..., never given again
      (`T.ge~4` #u43a); "" until its drawing names it.

    Constructor:
    * `Arrow(start, end, color, width, heads, start_on, end_on, name)`
    """

    # Constructor arguments:
    start: tuple[float, float] = field(init=True)
    end: tuple[float, float] = field(init=True)
    color: str = field(init=True, default=BLACK)
    width: float = field(init=True, default=1.0)
    heads: Heads = field(init=True, default=Heads.END)
    start_on: str = field(init=True, default="")
    end_on: str = field(init=True, default="")
    name: str = field(init=True, default="")
