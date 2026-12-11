"""The units a drawing's letters are written in (`T.ge~4` #m65,
#m70): no Qt here.

The base knows only plain numbers, in grid steps (`3`, `1.5`,
`3/4`), and angles in degrees (`59 deg`).  An application may add
length units (`easycadcam`'s `6 in`, `20 mm`) with `use_lengths()`;
a value naming one is then worked out in millimeters, and its
application enforces that its own drawings name one.
"""

import math
from collections.abc import Callable
from fractions import Fraction

# The angle units, for telling an angle from a length (`rad` is read
# by the application's own units only).
ANGLE_UNITS: tuple[str, ...] = ("deg", "rad")

# The length units added by the application: each unit's millimeters,
# and how a value in one is read and written.
_PER_MM: dict[str, Fraction] = {}


# Function `_no_length()`:
def _no_length(text: str) -> float:
    """Refuse a length with a unit (none added yet).

    Arguments:
    * `text` (`str`): The value.

    Raises:
    * `ValueError`: always.
    """
    raise ValueError(f"no length units: {text!r}")


# Function `_plain_text()`:
def _plain_text(value: float, _unit: str) -> str:
    """Write a value as a plain number.

    Arguments:
    * `value` (`float`): The value.
    * `_unit` (`str`): Unused.

    Returns:
    * (`str`): It.
    """
    return f"{value:.6g}"


# The application's reader (to millimeters) and writer (from
# millimeters, in a unit) of lengths with units.
_READ: list[Callable[[str], float]] = [_no_length]
_WRITE: list[Callable[[float, str], str]] = [_plain_text]


# Function `use_lengths()`:
def use_lengths(
    lengths: dict[str, Fraction],
    read: Callable[[str], float],
    write: Callable[[float, str], str],
) -> None:
    """Add an application's length units.

    Arguments:
    * `lengths` (`dict[str, Fraction]`): Each unit's millimeters.
    * `read` (`Callable[[str], float]`): Reads a length with its unit
      (`3-7/8 in`) as millimeters, raising `ValueError` when it can
      not.
    * `write` (`Callable[[float, str], str]`): Writes millimeters in
      a unit, with the unit.
    """
    _PER_MM.clear()
    _PER_MM.update(lengths)
    _READ[0] = read
    _WRITE[0] = write


# Function `length_units()`:
def length_units() -> tuple[str, ...]:
    """Return the length units added (none in the base).

    Returns:
    * (`tuple[str, ...]`): Their names.
    """
    return tuple(_PER_MM)


# Function `unit_of()`:
def unit_of(text: str) -> str:
    """Return the unit a value names: its last word, when that is not
    a number; "" for a plain number.

    Arguments:
    * `text` (`str`): The value.

    Returns:
    * (`str`): The unit, or "".
    """
    words: list[str] = text.split()
    if len(words) < 2:
        return ""
    return words[-1]


# Function `is_angle()`:
def is_angle(text: str) -> bool:
    """Tell whether a value is an angle.

    Arguments:
    * `text` (`str`): The value.

    Returns:
    * (`bool`): True when its unit is an angle's.
    """
    return unit_of(text) in ANGLE_UNITS


# Function `plain()`:
def plain(text: str) -> float:
    """Read a plain number: `3`, `-1.5`, `3/4`, `3-7/8`.

    Arguments:
    * `text` (`str`): The number.

    Returns:
    * (`float`): Its value.

    Raises:
    * `ValueError`: when it is not one.
    """
    stripped: str = text.strip()
    whole: str
    rest: str
    whole, _, rest = stripped.rpartition("-")
    if whole and rest and "/" in rest and whole[-1].isdigit():
        sign: int = -1 if whole.startswith("-") else 1
        return float(Fraction(whole) + sign * Fraction(rest))
    try:
        return float(Fraction(stripped))
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"not a number: {text!r}") from error


# Function `degrees()`:
def degrees(text: str) -> float:
    """Read an angle, in degrees.

    Arguments:
    * `text` (`str`): The angle (`59 deg`, `1 rad`).

    Returns:
    * (`float`): Its degrees.

    Raises:
    * `ValueError`: when it is not an angle.
    """
    unit: str = unit_of(text)
    number: float = plain(text.rsplit(None, 1)[0])
    if unit == "deg":
        return number
    if unit == "rad":
        return math.degrees(number)
    raise ValueError(f"not an angle: {text!r}")


# Function `length()`:
def length(text: str) -> float:
    """Read a length: grid steps for a plain number, millimeters for
    one with an application's unit.

    Arguments:
    * `text` (`str`): The length.

    Returns:
    * (`float`): It.

    Raises:
    * `ValueError`: when it is not a length.
    """
    unit: str = unit_of(text)
    if not unit:
        return plain(text)
    if unit not in _PER_MM:
        raise ValueError(f"not a length: {text!r}")
    return _READ[0](text)


# Function `per_mm()`:
def per_mm(unit: str) -> float:
    """Return a length unit's millimeters (1 for a plain number).

    Arguments:
    * `unit` (`str`): The unit, or "".

    Returns:
    * (`float`): Its millimeters.
    """
    return float(_PER_MM[unit]) if unit else 1.0


# Function `length_text()`:
def length_text(value: float, unit: str) -> str:
    """Write a length in a unit, with it; plain for "".

    Arguments:
    * `value` (`float`): The length, as `length()` gives it.
    * `unit` (`str`): The unit, or "".

    Returns:
    * (`str`): The text.
    """
    if not unit:
        return _plain_text(value, unit)
    return _WRITE[0](value, unit)


# Function `problem()`:
def problem(text: str) -> str:
    """Return what is wrong with a value ("" if nothing).

    Arguments:
    * `text` (`str`): A length or an angle.

    Returns:
    * (`str`): The problem, as the user should read it.
    """
    try:
        if is_angle(text):
            degrees(text)
        else:
            length(text)
    except ValueError:
        units: list[str] = [*length_units(), "deg"]
        return (
            f"{text!r} is not a number or a value with a unit "
            f"(e.g. 6, 3/4, 59 deg; units: {', '.join(units)})."
        )
    return ""
