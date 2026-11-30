"""Ghosts: the library's items a shop does not have (`T.d~8` #S11b).

A new shop starts empty.  The library's tools, tooling and materials
it lacks are shown in its tree as ghosts; the user checks the ones
they really have, and each is copied in, with what it needs, never
over anything already there.  Unchecking an item copied in, still as
the library has it, removes it again; one changed since is kept
(#967).

An item is one file and its companions: the files beside it whose
names start the same up to the first dot (a tool's `.svg`; a kind's
outline, declaration and drawing).  What an item needs:

* its kind's template, `KIND.*` beside it (a tool names its `kind`);
* an assembly's part outlines, the `*.outline.toml` beside it;
* its material, `tools/materials/MATERIAL.toml` (from `material`,
  in lower case).
"""

import filecmp
import shutil
import tomllib
from pathlib import Path

from .shops import ASSEMBLY_SUFFIX, KIND_SUFFIX, OUTLINE_SUFFIX

# The library's directories whose items are ghosts (#966).
GHOSTED: tuple[str, ...] = ("tools", "tooling")

# Where materials are, in a shop.
MATERIALS: Path = Path("tools") / "materials"


def base(path: Path) -> str:
    """Return a file's name up to its first dot.

    Arguments:
    * `path` (`Path`):
      The file.

    Returns:
    * (`str`): `drill` for `drill.outline.toml`.
    """
    return path.name.partition(".")[0]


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


def companions(item: Path) -> list[Path]:
    """Return an item's files: it and those beside it named alike.

    Arguments:
    * `item` (`Path`):
      The item's file.

    Returns:
    * (`list[Path]`): sorted, the item included.
    """
    # Every file in its directory with the same name up to the dot.
    if not item.parent.is_dir():
        return [item]
    return sorted(
        path
        for path in item.parent.iterdir()
        if path.is_file() and base(path) == base(item)
    )


def items(shop: Path) -> list[Path]:
    """Return a shop's items in the ghosted directories.

    Arguments:
    * `shop` (`Path`):
      The shop's directory.

    Returns:
    * (`list[Path]`): each item's `.toml`, relative to the shop,
      sorted.
    """
    # Every `.toml` file under the ghosted directories.
    found: list[Path] = []
    name: str
    for name in GHOSTED:
        if (shop / name).is_dir():
            found.extend(
                path.relative_to(shop)
                for path in (shop / name).rglob("*.toml")
            )
    return sorted(found)


def missing(home: Path, library: Path) -> list[Path]:
    """Return the library's items a shop does not have: its ghosts.

    Arguments:
    * `home` (`Path`):
      The shop's directory.
    * `library` (`Path`):
      The library's directory.

    Returns:
    * (`list[Path]`): relative to each shop, sorted.
    """
    return [item for item in items(library) if not (home / item).exists()]


def needs(item: Path, library: Path) -> list[Path]:
    """Return the other items an item needs, from the library.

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
    kind: object = data.get("kind")
    if isinstance(kind, str) and not is_template(path):
        wanted |= {
            item.parent / f"{kind}{suffix}"
            for suffix in (OUTLINE_SUFFIX, KIND_SUFFIX)
        }
    if path.name.endswith(ASSEMBLY_SUFFIX):
        wanted |= {
            part.relative_to(library)
            for part in path.parent.glob(f"*{OUTLINE_SUFFIX}")
        }
    material: object = data.get("material")
    if isinstance(material, str) and material:
        wanted.add(MATERIALS / f"{material.lower()}.toml")
    wanted.discard(item)
    return sorted(need for need in wanted if (library / need).is_file())


def adopt(item: Path, home: Path, library: Path) -> list[Path]:
    """Copy a ghost into the shop, with what it needs.

    Arguments:
    * `item` (`Path`):
      The item, relative to the shop.
    * `home` (`Path`):
      The shop's directory.
    * `library` (`Path`):
      The library's directory.

    Returns:
    * (`list[Path]`): the files copied, relative to the shop; a file
      already in the shop is never written over.
    """
    # The item and each need, with their companions.
    copied: list[Path] = []
    wanted: Path
    for wanted in [item, *needs(item, library)]:
        source: Path
        for source in companions(library / wanted):
            relative: Path = source.relative_to(library)
            target: Path = home / relative
            if target.exists():
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            copied.append(relative)
    return copied


def users(item: Path, home: Path) -> list[Path]:
    """Return the shop's items that need an item.

    Arguments:
    * `item` (`Path`):
      The item, relative to the shop.
    * `home` (`Path`):
      The shop's directory.

    Returns:
    * (`list[Path]`): relative to the shop, sorted.
    """
    # Each other item whose needs, read from the shop, name it.
    return [
        other
        for other in items(home)
        if base(other) != base(item) or other.parent != item.parent
        if item in needs(other, home)
    ]


def drop_problem(item: Path, home: Path, library: Path) -> str:
    """Tell why an item may not be turned back into a ghost.

    Arguments:
    * `item` (`Path`):
      The item, relative to the shop.
    * `home` (`Path`):
      The shop's directory.
    * `library` (`Path`):
      The library's directory.

    Returns:
    * (`str`): the reason, or `""` when it may (#967).
    """
    # Only a copy of the library's, unchanged, and needed by nothing.
    if not (library / item).is_file():
        return f"{item.name} is not one of the library's items"
    path: Path
    for path in companions(home / item):
        twin: Path = library / path.relative_to(home)
        if not twin.is_file() or not filecmp.cmp(path, twin, shallow=False):
            return (
                f"{path.name} has changed since it was copied in; "
                "delete it to remove it"
            )
    needed_by: list[Path] = users(item, home)
    if needed_by:
        names: str = ", ".join(other.name for other in needed_by[:3])
        more: str = "" if len(needed_by) <= 3 else ", ..."
        return f"{item.name} is needed by {names}{more}"
    return ""


def drop(item: Path, home: Path, library: Path) -> str:
    """Turn an item back into a ghost: remove it and its companions.

    Arguments:
    * `item` (`Path`):
      The item, relative to the shop.
    * `home` (`Path`):
      The shop's directory.
    * `library` (`Path`):
      The library's directory.

    Returns:
    * (`str`): why it was kept (`drop_problem()`), or `""` when it
      was removed.
    """
    problem: str = drop_problem(item, home, library)
    if problem:
        return problem
    path: Path
    for path in companions(home / item):
        path.unlink()
    return ""
