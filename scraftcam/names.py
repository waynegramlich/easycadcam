"""The names a user gives to directories: shops, items, templates
(`T.d~8` #D16, #d69-#d71).

A name is letters, digits and `_`, neither starting nor ending with
`_`.  Its case is kept as typed, but two names that differ only in
case are the same name, as on Windows, so that a shop made on Linux
copies cleanly to Windows.

No Qt here.
"""

import re
from collections.abc import Iterable
from pathlib import Path

# A good name: letters, digits and `_`, no `_` at either end.
GOOD: re.Pattern[str] = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9_]*[A-Za-z0-9])?")


def problem(name: str, taken: Iterable[str] = ()) -> str:
    """Return why a name may not be used ("" when it may).

    Arguments:
    * `name` (`str`):
      The name, as typed.
    * `taken` (`Iterable[str]`):
      The names already used where it goes.

    Returns:
    * (`str`): why not, for a tooltip; "" when it is good and free.
    """
    # Its letters first, then a clash, case ignored.
    if not name:
        return "A name is needed"
    if name.startswith("_") or name.endswith("_"):
        return "A name may not start or end with `_`"
    if not GOOD.fullmatch(name):
        return "A name is letters, digits and `_` only"
    if name.casefold() in {other.casefold() for other in taken}:
        return f"The name {name} is taken here (case is ignored)"
    return ""


def free(name: str, taken: Iterable[str]) -> str:
    """Return a name, or the next free one: `vise`, `vise_2`, ...

    Arguments:
    * `name` (`str`):
      The name wanted.
    * `taken` (`Iterable[str]`):
      The names already used, case ignored.

    Returns:
    * (`str`): `name` when free, else `name_N` with the least `N`
      from 2 that is free.
    """
    used: set[str] = {other.casefold() for other in taken}
    found: str = name
    count: int = 2
    while found.casefold() in used:
        found = f"{name}_{count}"
        count += 1
    return found


def taken_in(directory: Path) -> list[str]:
    """Return the names used in a directory.

    Arguments:
    * `directory` (`Path`):
      The directory (missing: none used).

    Returns:
    * (`list[str]`): its entries' names, each up to its first dot.
    """
    if not directory.is_dir():
        return []
    return sorted(
        {entry.name.partition(".")[0] for entry in directory.iterdir()}
    )
