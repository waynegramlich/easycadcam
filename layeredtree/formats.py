"""Every TOML file says its format (`T.d~8` #f73, #f73a, #f77).

A file's `format = "N.M"` is a string (TOML reads `1.10` as `1.1`).
N changes when an older program can not read the file; M when
something is only added.  A program reads a file of its own N and a
higher M, ignoring what it does not know, but never writes it, and
reads nothing of another N; either way it says why.
"""

import re
from dataclasses import dataclass, field
from enum import StrEnum
from typing import assert_never

from . import identity
from .overrides import override

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# The key, and the format this program writes.
KEY: str = "format"

# `N.M`: two numbers, no leading zeros but a lone `0`.
SHAPE: re.Pattern[str] = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")


# Class `Format`:
@dataclass(frozen=True, slots=True, order=True)
class Format:
    """A file format's number, `N.M`.

    Constructor:
    * `Format(major, minor)`

    Attributes:
    * `major` (`int`): N: changed when older programs can not read it.
    * `minor` (`int`): M: changed when something is only added.
    """

    # Constructor arguments:
    major: int = field(init=True)
    minor: int = field(init=True)

    def __post_init__(self) -> None:
        """Refuse negative numbers.

        Raises:
        * `ValueError`: When either number is negative.
        """
        if self.major < 0 or self.minor < 0:
            raise ValueError(f"format {self.major}.{self.minor}: negative")

    @override
    def __str__(self) -> str:
        """Return it as it is written, `N.M`.

        Returns:
        * (`str`): The text.
        """
        return f"{self.major}.{self.minor}"


# The format every file written today has (#h56); 1.1 added an
# item's own `attributes` (`T.g~6` #k64), 1.2 a source's `url` and
# `[neighbors]` (`T.d~3` #S1).
CURRENT: Format = Format(1, 2)


# Function `parse()`:
def parse(text: object) -> Format:
    """Return the format a file's `format` value names.

    Arguments:
    * `text` (`object`): The value read (a string, if it is right).

    Returns:
    * (`Format`): Its number.

    Raises:
    * `ValueError`: When it is not a string `"N.M"`.
    """
    # A bad file, whatever is wrong in it, is one `ValueError` for the
    # callers to report.
    if not isinstance(text, str):
        raise ValueError(  # noqa: TRY004
            f'`{KEY}` must be a string, "N.M" (TOML reads 1.10 as 1.1); '
            f"got {text!r}"
        )
    shape: re.Match[str] | None = SHAPE.fullmatch(text)
    if shape is None:
        raise ValueError(f'`{KEY}` must be "N.M", got {text!r}')
    return Format(int(shape.group(1)), int(shape.group(2)))


# Class `Access`:
class Access(StrEnum):
    """What this program may do with a file of some format.

    Attributes:
    * `WRITE`: Read and written: its N is ours, its M no higher.
    * `READ_ONLY`: Read, never written: a newer M of our N.
    * `REFUSED`: Not read: another N.
    """

    WRITE = "write"
    READ_ONLY = "read only"
    REFUSED = "refused"


# Function `access()`:
def access(found: Format, ours: Format = CURRENT) -> Access:
    """Return what this program may do with a file of a format.

    Arguments:
    * `found` (`Format`): The file's format.
    * `ours` (`Format`): The format this program writes.

    Returns:
    * (`Access`): Write, read only, or refused.
    """
    if found.major != ours.major:
        return Access.REFUSED
    if found.minor > ours.minor:
        return Access.READ_ONLY
    return Access.WRITE


# Function `of()`:
def of(data: dict[str, object]) -> Format:
    """Return the format of a file's data (`"1.0"` when it names none,
    as every file did before formats, #h56).

    Arguments:
    * `data` (`dict[str, object]`): The file as read.

    Returns:
    * (`Format`): Its format.

    Raises:
    * `ValueError`: When its `format` is not `"N.M"`.
    """
    return parse(data[KEY]) if KEY in data else Format(1, 0)


# Function `problem()`:
def problem(data: dict[str, object], ours: Format = CURRENT) -> str:
    """Return why a file can not be read, or `""` when it can.

    Arguments:
    * `data` (`dict[str, object]`): The file as read.
    * `ours` (`Format`): The format this program writes.

    Returns:
    * (`str`): Why not (`""`: it can be read).
    """
    try:
        found: Format = of(data)
    except ValueError as error:
        return str(error)
    allowed: Access = access(found, ours)
    match allowed:
        case Access.WRITE | Access.READ_ONLY:
            return ""
        case Access.REFUSED:
            newer: bool = found.major > ours.major
            return (
                f"format {found} is from a "
                f"{'newer' if newer else 'much older'} {APP}: this "
                f"one reads {ours.major}.x"
            )
        case _:
            assert_never(allowed)


# Function `may_write()`:
def may_write(data: dict[str, object], ours: Format = CURRENT) -> bool:
    """Return whether a file read may be written back.

    Arguments:
    * `data` (`dict[str, object]`): The file as read.
    * `ours` (`Format`): The format this program writes.

    Returns:
    * (`bool`): True when its format is ours or older within our N.
    """
    try:
        return access(of(data), ours) == Access.WRITE
    except ValueError:
        return False
