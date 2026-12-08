"""Copying an item from one shop into another (`T.g~6` #G3).

An item is one file and its companions: the files beside it whose
names start the same up to the first dot (a tool's `.svg`; a kind's
outline, declaration and drawing).  It is copied with what it needs
(its kind's template, an assembly's parts, its material: `needs()`),
each file only when the shop it goes to lacks it: nothing is ever
written over.  A drop onto an item the shop already has is refused,
saying whether it is the same or was edited (#a11); [Update] in the
item's panel (#G5) is the way to take a newer one.

Each file copied has its origin recorded in the To shop's
`_copies.toml` (#977; private to scraftcam, #a10): the From shop's
name and place, the file's path there, its SHA-256 as copied, and
the date.  The hash is the truth; the date is only shown.
"""

import dataclasses
import datetime
import difflib
import hashlib
import json
import shutil
import tomllib
from dataclasses import dataclass, field, fields
from enum import StrEnum
from pathlib import Path
from typing import cast

from overlay_tree_gui import formats

from .item_dirs import INSTANCES, item_home, template_of
from .shops import (
    ASSEMBLY_SUFFIX,
    KIND_SUFFIX,
    OUTLINE_SUFFIX,
    SHOP_FILE,
    is_read_only,
)
from .template_id import DEFINING, template_hash, with_kind

# The record of copies, at the top of the shop they went to.
COPIES: str = "_copies.toml"


# The directories whose items may be copied into another shop
# (`T.d~8` #966, `T.g~6` #G3).
COPYABLE: tuple[str, ...] = ("tools", "tooling")

# Where materials are, in a shop.
MATERIALS: Path = Path("tools") / "materials"


# Function `base()`:
def base(path: Path) -> str:
    """Return a file's name up to its first dot.

    Arguments:
    * `path` (`Path`):
      The file.

    Returns:
    * (`str`): `drill` for `drill.outline.toml`.
    """
    return path.name.partition(".")[0]


# Function `is_template()`:
def is_template(path: Path) -> bool:
    """Tell whether a file is a kind's template (outline or
    declaration).

    Arguments:
    * `path` (`Path`):
      The file.

    Returns:
    * (`bool`): True for `*.outline.toml` and `*.kind.toml`.
    """
    return path.name.endswith((OUTLINE_SUFFIX, KIND_SUFFIX))


# Function `companions()`:
def companions(item: Path) -> list[Path]:
    """Return an item's files: all of its directory, or else it and
    those beside it named alike.

    Arguments:
    * `item` (`Path`):
      The item's file.

    Returns:
    * (`list[Path]`): sorted, the item included.
    """
    # An item that is a directory brings all of it (`T.d~8` #L1).
    if not item.parent.is_dir():
        return [item]
    if item_home(item) != item:
        return sorted(
            path for path in item.parent.rglob("*") if path.is_file()
        )

    # Else every file in its directory with the same name up to the
    # dot.
    return sorted(
        path
        for path in item.parent.iterdir()
        if path.is_file() and base(path) == base(item)
    )


# Function `needs()`:
def needs(item: Path, library: Path) -> list[Path]:
    """Return the other items an item needs, from the library: an
    assembly's parts and its material, never a tool's template.

    Arguments:
    * `item` (`Path`):
      The item, relative to the shop.
    * `library` (`Path`):
      The library's directory.

    Returns:
    * (`list[Path]`): relative to the shop, sorted; those the library
      lacks are left out.
    """
    # Its kind's template, an assembly's parts, its material.
    path: Path = library / item
    wanted: set[Path] = set()
    try:
        data: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        data = {}
    # A tool's template is never brought: it must be there already,
    # matched by `template_hash()` (`T.d~8` #D18).
    if path.name.endswith(ASSEMBLY_SUFFIX):
        wanted |= {
            part.relative_to(library)
            for part in path.parent.glob(f"*{OUTLINE_SUFFIX}")
        }
    material: object = data.get("material")
    if isinstance(material, str) and material:
        name: str = material.lower()
        wanted.add(MATERIALS / name / f"{name}.toml")
    wanted.discard(item)
    return sorted(need for need in wanted if (library / need).is_file())


# Function `templates()`:
def templates(shop: Path) -> dict[str, Path]:
    """Return a shop's templates by their identity (`template_hash()`).

    Arguments:
    * `shop` (`Path`): The shop's directory.

    Returns:
    * (`dict[str, Path]`): Each template's directory, relative to the
      shop, by its hash; those with no defining file left out.
    """
    found: dict[str, Path] = {}
    top: str
    for top in COPYABLE:
        directory: Path
        for directory in sorted((shop / top).rglob("*"), key=Path.as_posix):
            if not directory.is_dir() or INSTANCES in directory.parts:
                continue
            identity: str = template_hash(directory)
            if identity:
                found.setdefault(identity, directory.relative_to(shop))
    return found


# Function `place_in()`:
def place_in(
    relative: Path,
    source: Path,
    target: Path,
    carried: frozenset[Path] = frozenset(),
) -> Path | None:
    """Return where a file of the From shop goes in the To shop: a
    tool's into the template matching its own (#D18).

    Arguments:
    * `relative` (`Path`): The file, relative to the From shop.
    * `source` (`Path`): The From shop's directory.
    * `target` (`Path`): The To shop's directory.
    * `carried` (`frozenset[Path]`): The templates the same drop
      brings (`carried_templates()`), where their tools go.

    Returns:
    * (`Path | None`): Its place, relative to the To shop; `None` for
      a tool whose template the To shop does not have.
    """
    parts: tuple[str, ...] = relative.parts
    if INSTANCES not in parts:
        return relative
    index: int = parts.index(INSTANCES)
    holder: Path = Path(*parts[:index])
    identity: str = template_hash(source / holder)
    if not identity:
        # A template of no defining file: matched by its place.
        return relative if (target / holder).is_dir() else None
    found: Path | None = templates(target).get(identity)
    if found is None and holder in carried:
        found = holder  # Brought by the same drop.
    return None if found is None else found / Path(*parts[index:])


# Function `carried_templates()`:
def carried_templates(items: list[Path]) -> frozenset[Path]:
    """Return the templates a drop's items bring, by their directories.

    Arguments:
    * `items` (`list[Path]`): The items (`items_of()`), relative.

    Returns:
    * (`frozenset[Path]`): Each directory holding a defining file
      carried, outside `instances/`.
    """
    return frozenset(
        each.parent
        for each in items
        if each.name.endswith(DEFINING) and INSTANCES not in each.parts
    )


# Function `held_elsewhere()`:
def held_elsewhere(relative: Path, source: Path, target: Path) -> bool:
    """Return whether a template's defining file need not be copied:
    the To shop has the same template under another name (#D18).

    Arguments:
    * `relative` (`Path`): The file, relative to the From shop.
    * `source` (`Path`): The From shop's directory.
    * `target` (`Path`): The To shop's directory.

    Returns:
    * (`bool`): True to leave it out.
    """
    if not relative.name.endswith(DEFINING) or INSTANCES in relative.parts:
        return False
    found: Path | None = templates(target).get(
        template_hash(source / relative.parent)
    )
    return found is not None and found != relative.parent


# Function `renamed_kind()`:
def renamed_kind(place: Path, target: Path) -> None:
    """Make a tool just copied name the template it landed in (#D18,
    #d88): its `kind =` is its template's directory's name.

    Arguments:
    * `place` (`Path`): The file, relative to the To shop.
    * `target` (`Path`): The To shop's directory.

    Raises:
    * `OSError`: If it can not be read or written.
    """
    parts: tuple[str, ...] = place.parts
    if INSTANCES not in parts or place.suffix != ".toml":
        return
    template: str = parts[parts.index(INSTANCES) - 1]
    path: Path = target / place
    text: str = path.read_text(encoding="utf-8")
    changed: str = with_kind(text, template)
    if changed != text:
        path.write_text(changed, encoding="utf-8", newline="\n")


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
    """Return a file's SHA-256, in hex; a tool's `kind =` line left
    out, since a copy names its own template there (#D18).

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`str`): Its contents' hash.
    """
    data: bytes = path.read_bytes()
    if path.suffix == ".toml" and INSTANCES in path.parts:
        try:
            data = with_kind(data.decode("utf-8"), "").encode("utf-8")
        except UnicodeDecodeError:
            pass
    return hashlib.sha256(data).hexdigest()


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


# Function `items_of()`:
def items_of(item: Path, source: Path) -> list[Path]:
    """Return the items a drop carries: an item itself; every item under
    a directory; for a whole shop (`.`), every item of its tools and
    tooling (#a65).

    Arguments:
    * `item` (`Path`): An item's `.toml`, a directory, or `.`,
      relative to its shop.
    * `source` (`Path`): The From shop's directory.

    Returns:
    * (`list[Path]`): The items' `.toml` files, relative, sorted.
    """
    where: Path = source / item
    if not where.is_dir():
        return [item]
    found: list[Path] = []
    for path in sorted(where.rglob("*.toml"), key=Path.as_posix):
        relative: Path = path.relative_to(source)
        if relative.parts[0] in COPYABLE and not path.name.startswith("_"):
            found.append(relative)
    return found


# Function `with_templates()`:
def with_templates(
    items: list[Path], source: Path, target: Path
) -> list[Path]:
    """Return a drop's items with the templates its tools need that the
    To shop lacks: a tool dropped brings its template (`T.d~8` #h40,
    #h76).

    Arguments:
    * `items` (`list[Path]`): The items (`items_of()`), relative.
    * `source` (`Path`): The From shop's directory.
    * `target` (`Path`): The To shop's directory.

    Returns:
    * (`list[Path]`): The items, then each missing template's defining
      files, relative, sorted.
    """
    brought: frozenset[Path] = carried_templates(items)
    added: set[Path] = set()
    each: Path
    for each in items:
        if INSTANCES not in each.parts:
            continue
        if place_in(each, source, target, brought) is not None:
            continue
        holder: Path = template_of(each)
        added |= {
            file.relative_to(source)
            for file in (source / holder).glob("*.toml")
            if file.name.endswith(DEFINING)
        }
    return sorted(set(items) | added, key=Path.as_posix)


# Function `copy_targets()`:
def copy_targets(item: Path, source: Path, target: Path) -> list[Path]:
    """Return every file a drop may write in the To shop, a tool's in
    the template matching its own (for [Undo], #D18).

    Arguments:
    * `item` (`Path`): An item's `.toml`, a directory, or `.`.
    * `source` (`Path`): The From shop's directory.
    * `target` (`Path`): The To shop's directory.

    Returns:
    * (`list[Path]`): The files, in the To shop.
    """
    found: list[Path] = []
    items: list[Path] = with_templates(items_of(item, source), source, target)
    carried: frozenset[Path] = carried_templates(items)
    each: Path
    for each in items:
        file: Path
        for file in item_files(each, source):
            place: Path | None = place_in(file, source, target, carried)
            if place is not None:
                found.append(target / place)
    return found


# Function `same_here()`:
def same_here(item: Path, source: Path, target: Path) -> bool:
    """Return whether a shop has an item already, the same as there.

    Arguments:
    * `item` (`Path`): The item's `.toml`, relative to its shop.
    * `source` (`Path`): The From shop's directory.
    * `target` (`Path`): The To shop's directory.

    Returns:
    * (`bool`): True when every file of it is here, unchanged.
    """
    path: Path
    for path in companions(source / item):
        place: Path | None = place_in(path.relative_to(source), source, target)
        if place is None or not (target / place).is_file():
            return False
        if (target / place).read_bytes() != path.read_bytes():
            return False
    return True


# Function `drop_problem()`:
def drop_problem(item: Path, source: Path, target: Path) -> str:
    """Return why an item, a directory or a whole shop may not be
    dropped into a shop ("" if it may): all or nothing (#a66).

    Arguments:
    * `item` (`Path`): An item's `.toml`, a directory, or `.`,
      relative to its shop.
    * `source` (`Path`): The From shop's directory.
    * `target` (`Path`): The To shop's directory.

    Returns:
    * (`str`): The reason, for the drop's tooltip, or "".
    """
    return place_problem(item, source, target) or items_problem(
        item, source, target
    )


# Function `place_problem()`:
def place_problem(item: Path, source: Path, target: Path) -> str:
    """Return why a shop may not take a drop at all ("" if it may).

    Arguments:
    * `item` (`Path`): An item's `.toml`, a directory, or `.`.
    * `source` (`Path`): The From shop's directory.
    * `target` (`Path`): The To shop's directory.

    Returns:
    * (`str`): The reason, or "".
    """
    if source.resolve() == target.resolve():
        return "It is already in this shop."
    if is_read_only(target / SHOP_FILE):
        return f"{shop_title(target)} is read only."
    if not (source / item).exists():
        return f"{item} is not in {shop_title(source)}."
    return ""


# Function `items_problem()`:
def items_problem(item: Path, source: Path, target: Path) -> str:
    """Return why the items a drop carries may not all be copied ("" if
    they may): one already here and edited refuses them all (#a66).

    Arguments:
    * `item` (`Path`): An item's `.toml`, a directory, or `.`.
    * `source` (`Path`): The From shop's directory.
    * `target` (`Path`): The To shop's directory.

    Returns:
    * (`str`): The reason, or "".
    """
    carried: list[Path] = with_templates(
        items_of(item, source), source, target
    )
    if not carried:
        return "There are no tools or tooling in it to copy."
    brought: frozenset[Path] = carried_templates(carried)
    homeless: list[Path] = [
        each
        for each in carried
        if place_in(each, source, target, brought) is None
    ]
    if homeless:
        holder: Path = template_of(homeless[0])
        return (
            f"Copy the {holder.name} template into {shop_title(target)} "
            "first: tools go only into the same template (#D18)."
        )
    there: list[Path] = [
        each
        for each in carried
        if held_elsewhere(each, source, target)
        or (
            target / cast(Path, place_in(each, source, target, brought))
        ).exists()
    ]
    edited: list[Path] = [
        each
        for each in there
        if not held_elsewhere(each, source, target)
        and not same_here(each, source, target)
    ]
    if edited and carried == [item]:
        return (
            "Already here, edited: [Update] in its panel takes the newer one."
        )
    if edited:
        more: str = ", ..." if len(edited) > 1 else ""
        return (
            f"{len(edited)} already here and edited: "
            f"{edited[0].as_posix()}{more}; nothing copied."
        )
    if len(there) == len(carried):
        return "Already here, the same."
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
        "# scraftcam; the hash is what was copied).",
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


# Function `copy_item()`:
def copy_item(
    item: Path,
    source: Path,
    target: Path,
    *,
    today: datetime.date | None = None,
) -> list[Path]:
    """Copy an item, a directory's items or a whole shop's, with what
    they need, into a shop, recording where each file came from;
    items already there, the same, are left as they are (#a65).

    Arguments:
    * `item` (`Path`): An item's `.toml`, a directory, or `.`,
      relative to its shop.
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
    files: list[Path] = []
    items: list[Path] = with_templates(items_of(item, source), source, target)
    carried: frozenset[Path] = carried_templates(items)
    for each in items:
        files.extend(
            path for path in item_files(each, source) if path not in files
        )
    relative: Path
    for relative in files:
        place: Path | None = place_in(relative, source, target, carried)
        if place is None or held_elsewhere(relative, source, target):
            continue  # Refused already, or the same template is there.
        destination: Path = target / place
        if destination.exists():
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / relative, destination)
        renamed_kind(place, target)
        copied.append(place)
        found[place.as_posix()] = Origin(
            place.as_posix(),
            shop_title(source),
            str(source.resolve()),
            relative.as_posix(),
            digest(destination),
            day,
        )
    if copied:
        (target / COPIES).write_text(
            copies_text(found), encoding="utf-8", newline="\n"
        )
    return copied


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


# Function `file_state()`:
def file_state(target: Path, origin: Origin) -> CopyState:
    """Return how one copied file stands.

    Arguments:
    * `target` (`Path`): The shop's directory it is in.
    * `origin` (`Origin`): Where it came from.

    Returns:
    * (`CopyState`): Its state.
    """
    here: Path = target / origin.path
    there: Path = Path(origin.from_place) / origin.from_path
    if not there.is_file():
        return CopyState.LOST
    changed_here: bool = not here.is_file() or digest(here) != origin.sha256
    changed_there: bool = digest(there) != origin.sha256
    if changed_here and changed_there:
        return CopyState.BOTH
    if changed_here:
        return CopyState.EDITED
    if changed_there:
        return CopyState.UPDATE
    return CopyState.SAME


# Function `item_state()`:
def item_state(path: Path, target: Path) -> tuple[CopyState, Origin | None]:
    """Return how a copied item stands, from its files' states.

    Arguments:
    * `path` (`Path`): The item's `.toml`, in the shop.
    * `target` (`Path`): The shop's directory.

    Returns:
    * (`tuple[CopyState, Origin | None]`): The state that matters most
      among its files, and the item's own file's origin (`None`
      when it was not copied).
    """
    found: dict[str, Origin] = origins(target)
    states: list[CopyState] = [CopyState.NOT_COPIED]
    for file in companions(path):
        origin: Origin | None = found.get(
            file.resolve().relative_to(target.resolve()).as_posix()
        )
        if origin is not None:
            states.append(file_state(target, origin))
    mine: Origin | None = found.get(
        path.resolve().relative_to(target.resolve()).as_posix()
    )
    return max(states, key=STATE_ORDER.index), mine


# Function `update_files()`:
def update_files(path: Path, target: Path) -> list[Path]:
    """Return the item's files [Update] would write: those changed
    there only.

    Arguments:
    * `path` (`Path`): The item's `.toml`, in the shop.
    * `target` (`Path`): The shop's directory.

    Returns:
    * (`list[Path]`): The files, in the shop.
    """
    found: dict[str, Origin] = origins(target)
    files: list[Path] = []
    for file in companions(path):
        origin: Origin | None = found.get(
            file.resolve().relative_to(target.resolve()).as_posix()
        )
        if origin is not None and file_state(target, origin) == (
            CopyState.UPDATE
        ):
            files.append(file)
    return files


# Function `update_item()`:
def update_item(
    path: Path, target: Path, *, today: datetime.date | None = None
) -> list[Path]:
    """Take the newer files of a copied item ([Update], #983): only
    those changed there and not here, so nothing edited is lost.

    Arguments:
    * `path` (`Path`): The item's `.toml`, in the shop.
    * `target` (`Path`): The shop's directory.
    * `today` (`datetime.date | None`): The date to record, `None`
      for today.

    Returns:
    * (`list[Path]`): The files written.
    """
    day: str = (today or datetime.date.today()).isoformat()
    found: dict[str, Origin] = origins(target)
    written: list[Path] = update_files(path, target)
    for file in written:
        key: str = file.resolve().relative_to(target.resolve()).as_posix()
        origin: Origin = found[key]
        there: Path = Path(origin.from_place) / origin.from_path
        shutil.copy2(there, file)
        renamed_kind(Path(origin.path), target)
        found[key] = Origin(
            origin.path,
            origin.from_shop,
            origin.from_place,
            origin.from_path,
            digest(file),
            day,
        )
    if written:
        (target / COPIES).write_text(
            copies_text(found), encoding="utf-8", newline="\n"
        )
    return written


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


# Function `differing()`:
def differing(path: Path, target: Path) -> list[tuple[Path, Origin]]:
    """Return an item's copied files that differ from their originals,
    with their origins.

    Arguments:
    * `path` (`Path`): The item's `.toml`, in the shop.
    * `target` (`Path`): The shop's directory.

    Returns:
    * (`list[tuple[Path, Origin]]`): The files and where each came
      from, the item's own file first.
    """
    found: dict[str, Origin] = origins(target)
    files: list[Path] = []
    for file in [path, *companions(path)]:
        if file not in files:
            files.append(file)
    pairs: list[tuple[Path, Origin]] = []
    for file in files:
        origin: Origin | None = found.get(
            file.resolve().relative_to(target.resolve()).as_posix()
        )
        if origin is None:
            continue
        there: Path = Path(origin.from_place) / origin.from_path
        if there.is_file() and (
            not file.is_file() or digest(file) != digest(there)
        ):
            pairs.append((file, origin))
    return pairs


# Function `take_theirs()`:
def take_theirs(
    path: Path, target: Path, *, today: datetime.date | None = None
) -> list[Path]:
    """Replace an item's files with their originals ([Take Theirs],
    #a33): every file that differs, the origin's hash and date
    renewed, so the item is then the same as there.

    Arguments:
    * `path` (`Path`): The item's `.toml`, in the shop.
    * `target` (`Path`): The shop's directory.
    * `today` (`datetime.date | None`): The date to record.

    Returns:
    * (`list[Path]`): The files written.
    """
    day: str = (today or datetime.date.today()).isoformat()
    found: dict[str, Origin] = origins(target)
    written: list[Path] = []
    for file, origin in differing(path, target):
        shutil.copy2(Path(origin.from_place) / origin.from_path, file)
        renamed_kind(Path(origin.path), target)
        found[origin.path] = dataclasses.replace(
            origin, sha256=digest(file), date=day
        )
        written.append(file)
    if written:
        (target / COPIES).write_text(
            copies_text(found), encoding="utf-8", newline="\n"
        )
    return written


# Function `keep_mine()`:
def keep_mine(path: Path, target: Path) -> list[Path]:
    """Keep an item's own files, theirs recorded as seen ([Keep Mine],
    #a33): the item then stands "edited here" until theirs changes
    again.

    Arguments:
    * `path` (`Path`): The item's `.toml`, in the shop.
    * `target` (`Path`): The shop's directory.

    Returns:
    * (`list[Path]`): The files whose origin was renewed.
    """
    found: dict[str, Origin] = origins(target)
    kept: list[Path] = []
    for file, origin in differing(path, target):
        found[origin.path] = dataclasses.replace(
            origin,
            sha256=digest(Path(origin.from_place) / origin.from_path),
        )
        kept.append(file)
    if kept:
        (target / COPIES).write_text(
            copies_text(found), encoding="utf-8", newline="\n"
        )
    return kept
