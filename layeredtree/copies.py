"""The record of copies between layers (`T.g~6` #G3, #977): where
each copied file came from, kept in `_copies.toml` at the top of the
tree it went to, and how a copy stands against its origin.

The hash is the truth; the date is only shown.  What is copied, and
when a copy is refused, is the application's (#j79h).
"""

import difflib
import json
import tomllib
from dataclasses import dataclass, field, fields
from enum import StrEnum
from pathlib import Path

from . import formats, identity

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# The record of copies, at the top of the shop they went to.
COPIES: str = "_copies.toml"


# Class `Origin`:
@dataclass(frozen=True, slots=True)
class Origin:
    """Where one copied file came from.

    Attributes:
    * `path` (`str`): The file, relative to the shop it is in now.
    * `from_shop` (`str`): The From shop's name.
    * `from_place` (`str`): The From shop's directory.
    * `from_path` (`str`): The file, relative to the From shop.
    * `sha256` (`str`): Its contents' SHA-256, as copied.
    * `date` (`str`): The day it was copied (ISO), only to show.

    Constructor:
    * `Origin(path, from_shop, from_place, from_path, sha256, date)`
    """

    # Constructor arguments:
    path: str = field(init=True)
    from_shop: str = field(init=True)
    from_place: str = field(init=True)
    from_path: str = field(init=True)
    sha256: str = field(init=True)
    date: str = field(init=True)


# An origin's fields, in order: its keys in `_copies.toml`.
ORIGIN_FIELDS: tuple[str, ...] = tuple(item.name for item in fields(Origin))


# Function `origins()`:
def origins(target: Path) -> dict[str, Origin]:
    """Return the origins recorded in a shop, by path.

    Arguments:
    * `target` (`Path`): The shop's directory.

    Returns:
    * (`dict[str, Origin]`): Each copied file's origin; empty when
      there is no record or it can not be read.
    """
    try:
        data: dict[str, object] = tomllib.loads(
            (target / COPIES).read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return {}
    if formats.problem(data):
        return {}  # Another N: not ours to read (`T.d~8` #f77).
    copies: object = data.get("copies", [])
    found: dict[str, Origin] = {}
    if isinstance(copies, list):
        for entry in copies:
            if isinstance(entry, dict):
                values: list[str] = [
                    str(entry.get(name, "")) for name in ORIGIN_FIELDS
                ]
                origin: Origin = Origin(*values)
                found[origin.path] = origin
    return found


# Function `copies_text()`:
def copies_text(found: dict[str, Origin]) -> str:
    """Return `_copies.toml`'s text.

    Arguments:
    * `found` (`dict[str, Origin]`): The origins, by path.

    Returns:
    * (`str`): The TOML, sorted by path.
    """
    lines: list[str] = [
        "# Where each file copied into this shop came from (written by",
        f"# {APP}; the hash is what was copied).",
        f'{formats.KEY} = "{formats.CURRENT}"',
    ]
    for path in sorted(found):
        origin: Origin = found[path]
        lines.append("")
        lines.append("[[copies]]")
        lines.extend(
            f"{name} = {json.dumps(getattr(origin, name))}"
            for name in ORIGIN_FIELDS
        )
    return "\n".join(lines) + "\n"


# Class `CopyState`:
class CopyState(StrEnum):
    """How a copied item stands against the shop it came from (#983),
    by each file's hash as copied: here and there, changed or not.

    Attributes:
    * `NOT_COPIED`: No origin is recorded: the shop's own.
    * `SAME`: Unchanged here and there.
    * `UPDATE`: Changed there only: [Update] takes it, safely.
    * `EDITED`: Changed here only: kept.
    * `BOTH`: Changed here and there: never written over.
    * `LOST`: The file it came from is not there any more.
    """

    NOT_COPIED = "not copied"
    SAME = "same"
    UPDATE = "update available"
    EDITED = "edited here"
    BOTH = "both changed"
    LOST = "origin not found"


# Which state wins when an item's files differ: the most to act on.
STATE_ORDER: tuple[CopyState, ...] = (
    CopyState.NOT_COPIED,
    CopyState.SAME,
    CopyState.EDITED,
    CopyState.UPDATE,
    CopyState.LOST,
    CopyState.BOTH,
)


# Function `side_by_side()`:
def side_by_side(mine: str, theirs: str) -> list[tuple[str, str, bool]]:
    """Line up two versions of a file, line against line (#a33).

    Arguments:
    * `mine` (`str`): The text here.
    * `theirs` (`str`): The text where it was copied from.

    Returns:
    * (`list[tuple[str, str, bool]]`): Each row's line here and line
      there ("" where one side has none), and True where they differ.
    """
    left: list[str] = mine.splitlines()
    right: list[str] = theirs.splitlines()
    rows: list[tuple[str, str, bool]] = []
    matcher: difflib.SequenceMatcher[str] = difflib.SequenceMatcher(
        None, left, right, autojunk=False
    )
    for tag, low, high, start, end in matcher.get_opcodes():
        if tag == "equal":
            rows.extend((line, line, False) for line in left[low:high])
            continue
        mine_part: list[str] = left[low:high]
        theirs_part: list[str] = right[start:end]
        for index in range(max(len(mine_part), len(theirs_part))):
            rows.append(
                (
                    mine_part[index] if index < len(mine_part) else "",
                    theirs_part[index] if index < len(theirs_part) else "",
                    True,
                )
            )
    return rows
