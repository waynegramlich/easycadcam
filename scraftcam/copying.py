"""Copying an item from one shop into another (`T.g~6` #G3).

An item is copied with what it needs (its kind's template, an
assembly's parts, its material: `ghosts.needs()`), each file only
when the shop it goes to lacks it: nothing is ever written over.  A
drop onto an item the shop already has is refused, saying whether it
is the same or was edited (#a11); [Update] in the item's panel
(#G5) is the way to take a newer one.

Each file copied has its origin recorded in the To shop's
`_copies.toml` (#977; private to scraftcam, #a10): the From shop's
name and place, the file's path there, its SHA-256 as copied, and
the date.  The hash is the truth; the date is only shown.
"""

import datetime
import hashlib
import json
import shutil
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path

from .ghosts import companions, needs
from .shops import SHOP_FILE, is_read_only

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


# Function `digest()`:
def digest(path: Path) -> str:
    """Return a file's SHA-256, in hex.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`str`): Its contents' hash.
    """
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Function `shop_title()`:
def shop_title(shop: Path) -> str:
    """Return a shop's name, from its `shop.toml`.

    Arguments:
    * `shop` (`Path`): The shop's directory.

    Returns:
    * (`str`): Its `name`, else its directory's name.
    """
    try:
        data: dict[str, object] = tomllib.loads(
            (shop / SHOP_FILE).read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        data = {}
    name: object = data.get("name")
    return name if isinstance(name, str) and name else shop.name


# Function `item_files()`:
def item_files(item: Path, source: Path) -> list[Path]:
    """Return every file copying an item brings: it, its companions,
    and what it needs with theirs.

    Arguments:
    * `item` (`Path`): The item's `.toml`, relative to its shop.
    * `source` (`Path`): The From shop's directory.

    Returns:
    * (`list[Path]`): Relative to the shop, the item's first.
    """
    found: list[Path] = []
    wanted: Path
    for wanted in [item, *needs(item, source)]:
        for path in companions(source / wanted):
            relative: Path = path.relative_to(source)
            if relative not in found:
                found.append(relative)
    return found


# Function `drop_problem()`:
def drop_problem(item: Path, source: Path, target: Path) -> str:
    """Return why an item may not be dropped into a shop ("" if it may).

    Arguments:
    * `item` (`Path`): The item's `.toml`, relative to its shop.
    * `source` (`Path`): The From shop's directory.
    * `target` (`Path`): The To shop's directory.

    Returns:
    * (`str`): The reason, for the drop's tooltip, or "".
    """
    if source.resolve() == target.resolve():
        return "It is already in this shop."
    if is_read_only(target / SHOP_FILE):
        return f"{shop_title(target)} is read only."
    if not (source / item).is_file():
        return f"{item} is not a file in {shop_title(source)}."
    if (target / item).exists():
        same: bool = all(
            (target / path.relative_to(source)).is_file()
            and (target / path.relative_to(source)).read_bytes()
            == path.read_bytes()
            for path in companions(source / item)
        )
        return (
            "Already here, the same."
            if same
            else "Already here, edited: [Update] in its panel takes "
            "the newer one."
        )
    return ""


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
        "# scraftcam; the hash is what was copied).",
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


# Function `copy_item()`:
def copy_item(
    item: Path,
    source: Path,
    target: Path,
    *,
    today: datetime.date | None = None,
) -> list[Path]:
    """Copy an item, with what it needs, into a shop, recording where
    each file came from.

    Arguments:
    * `item` (`Path`): The item's `.toml`, relative to its shop.
    * `source` (`Path`): The From shop's directory.
    * `target` (`Path`): The To shop's directory.
    * `today` (`datetime.date | None`): The date to record, `None`
      for today.

    Returns:
    * (`list[Path]`): The files copied, relative to the shop; a file
      the shop has is never written over.

    Raises:
    * `ValueError`: When the drop is refused (`drop_problem()`).
    * `OSError`: When a file can not be copied.
    """
    problem: str = drop_problem(item, source, target)
    if problem:
        raise ValueError(problem)
    day: str = (today or datetime.date.today()).isoformat()
    found: dict[str, Origin] = origins(target)
    copied: list[Path] = []
    relative: Path
    for relative in item_files(item, source):
        destination: Path = target / relative
        if destination.exists():
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / relative, destination)
        copied.append(relative)
        found[relative.as_posix()] = Origin(
            relative.as_posix(),
            shop_title(source),
            str(source.resolve()),
            relative.as_posix(),
            digest(destination),
            day,
        )
    if copied:
        (target / COPIES).write_text(copies_text(found), encoding="utf-8")
    return copied
