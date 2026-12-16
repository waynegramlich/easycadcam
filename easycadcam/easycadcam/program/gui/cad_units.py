"""`easycadcam`'s units for drawings' letters (`T.ge~4` #m65): no Qt
here.

The base reads plain numbers (grid steps) and degrees
(`layeredtree.drawing.units`); importing this adds the lengths of
`model.MM_PER` (`6 in`, `3-7/8 in`, `20 mm`), read and written by
`model.Length`.  An outline's letters must name a unit:
`value_problem()` here says so, where the base's would not.
"""

from layeredtree.drawing import units

from ..model import MM_PER, Length

# What a new outline's first length letter is written in.
FIRST_UNIT: str = "in"


# Function `read_length()`:
def read_length(text: str) -> float:
    """Read a length with its unit as millimeters.

    Arguments:
    * `text` (`str`): The length (`3-7/8 in`).

    Returns:
    * (`float`): Its millimeters.

    Raises:
    * `ValueError`: when it is not a length.
    """
    return Length.parse(text).mm()


# Function `write_length()`:
def write_length(mm: float, unit: str) -> str:
    """Write millimeters in a unit, with the unit.

    Arguments:
    * `mm` (`float`): The length.
    * `unit` (`str`): The unit.

    Returns:
    * (`str`): The text (`3/8 in`).
    """
    return str(Length.from_mm(mm, unit))


# Function `value_problem()`:
def value_problem(text: str) -> str:
    """Return what is wrong with an outline letter's value ("" if
    nothing): it must name a unit.

    Arguments:
    * `text` (`str`): A length (`3-7/8 in`) or an angle (`59 deg`).

    Returns:
    * (`str`): The problem, as the user should read it.
    """
    if units.unit_of(text) and not units.problem(text):
        return ""
    return (
        f"{text!r} is not a value with a unit "
        f"(e.g. 6 in, 3-7/8 in, 20 mm, 59 deg; units: "
        f"{', '.join([*MM_PER, *units.ANGLE_UNITS])})."
    )


units.use_lengths(dict(MM_PER), read_length, write_length)
