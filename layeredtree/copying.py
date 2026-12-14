"""Copying a file or directory from one tree into another (`T.t~5`
#S12, #q08), the generic part of what `easycadcam`'s shops do.

What is copied goes to its own relative path in the To tree, with
what the application says it brings (`Application.copy_brings()`).
Nothing is ever written over: a file already there, the same, is
left; a different one refuses the whole drop, before anything is
written (all or nothing, #a66).  Each file copied has its origin
recorded in the To tree's `_copies.toml` (`layeredtree.copies`).
An application with more to it (templates, kinds) overrides
`App.drop_files()`, `App.files_problem()` and `App.copy_files()`.
"""

import datetime
import hashlib
import shutil
import tomllib
from pathlib import Path

from . import application
from .copies import COPIES, Origin, copies_text, origins


# Function `tree_title()`:
def tree_title(tree: Path) -> str:
    """Return a tree's name, from its root file.

    Arguments:
    * `tree` (`Path`): The tree's directory.

    Returns:
    * (`str`): Its `name`, else its directory's name.
    """
    try:
        data: dict[str, object] = tomllib.loads(
            (tree / application.current().root_file()).read_text(
                encoding="utf-8"
            )
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        data = {}
    name: object = data.get("name")
    return name if isinstance(name, str) and name else tree.name


# Function `is_carried()`:
def is_carried(relative: Path) -> bool:
    """Return whether a file found under a dropped directory is copied:
    not bookkeeping (`_` first) nor hidden (`.` first).

    Arguments:
    * `relative` (`Path`): Its path relative to its tree.

    Returns:
    * (`bool`): True when it is copied.
    """
    return not any(part.startswith(("_", ".")) for part in relative.parts)


# Function `drop_files()`:
def drop_files(item: Path, source: Path) -> list[Path]:
    """Return every file a drop of `item` copies: it, or every file
    under it, and what the application says each brings.

    Arguments:
    * `item` (`Path`): The file or directory, relative to its tree
      (`.` for the whole tree).
    * `source` (`Path`): Its tree's directory.

    Returns:
    * (`list[Path]`): The files, relative to the tree, in order.
    """
    where: Path = source / item
    found: list[Path] = (
        [
            path.relative_to(source)
            for path in sorted(where.rglob("*"), key=Path.as_posix)
            if path.is_file() and is_carried(path.relative_to(source))
        ]
        if where.is_dir()
        else [item]
    )
    brought: Path
    for brought in application.current().copy_brings(where):
        relative: Path = (
            brought.relative_to(source) if brought.is_absolute() else brought
        )
        if relative not in found:
            found.append(relative)
    return found


# Function `files_problem()`:
def files_problem(item: Path, source: Path, target: Path) -> str:
    """Return why `item` may not be dropped into a tree ("" if it may):
    the same tree, a read only one, a file already there and
    different, or the application's own reason.

    Arguments:
    * `item` (`Path`): The file or directory, relative to its tree.
    * `source` (`Path`): Its tree's directory.
    * `target` (`Path`): The To tree's directory.

    Returns:
    * (`str`): The reason, for the drop's tooltip.
    """
    return place_problem(item, source, target) or contents_problem(
        item, source, target
    )


# Function `place_problem()`:
def place_problem(item: Path, source: Path, target: Path) -> str:
    """Return why a tree may not take a drop at all ("" if it may):
    the same tree, a read only one, the item gone, or the
    application's own reason.

    Arguments:
    * `item` (`Path`): The file or directory, relative to its tree.
    * `source` (`Path`): Its tree's directory.
    * `target` (`Path`): The To tree's directory.

    Returns:
    * (`str`): The reason.
    """
    if source.resolve() == target.resolve():
        return "It is already in this tree."
    locked: str = application.current().read_only(
        target / application.current().root_file()
    )
    if locked:
        return f"{tree_title(target)} is read only: {locked}"
    if not (source / item).exists():
        return f"{item.as_posix()} is not in {tree_title(source)}."
    told: str = application.current().copy_problem(
        source / item, target / item
    )
    return told


# Function `contents_problem()`:
def contents_problem(item: Path, source: Path, target: Path) -> str:
    """Return why the files a drop carries may not all be copied (""
    if they may): one there and different refuses them all.

    Arguments:
    * `item` (`Path`): The file or directory, relative to its tree.
    * `source` (`Path`): Its tree's directory.
    * `target` (`Path`): The To tree's directory.

    Returns:
    * (`str`): The reason.
    """
    files: list[Path] = drop_files(item, source)
    if not files:
        return "There is nothing in it to copy."
    there: list[Path] = [each for each in files if (target / each).exists()]
    edited: list[Path] = [
        each
        for each in there
        if not (target / each).is_file()
        or (target / each).read_bytes() != (source / each).read_bytes()
    ]
    if edited:
        more: str = ", ..." if len(edited) > 1 else ""
        return (
            f"{edited[0].as_posix()}{more} is already here and different; "
            "nothing copied."
        )
    if len(there) == len(files):
        return "Already here, the same."
    return ""


# Function `written()`:
def written(item: Path, source: Path, target: Path) -> list[Path]:
    """Return every file a drop may write in the To tree (for [Undo]).

    Arguments:
    * `item` (`Path`): The file or directory, relative to its tree.
    * `source` (`Path`): Its tree's directory.
    * `target` (`Path`): The To tree's directory.

    Returns:
    * (`list[Path]`): The files, in the To tree.
    """
    return [target / each for each in drop_files(item, source)]


# Function `digest()`:
def digest(path: Path) -> str:
    """Return a file's SHA-256, as hex.

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`str`): Its hash.
    """
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Function `copy_files()`:
def copy_files(
    item: Path,
    source: Path,
    target: Path,
    *,
    today: datetime.date | None = None,
) -> list[Path]:
    """Copy a file or directory, with what it brings, into a tree,
    recording where each file came from; files already there, the
    same, are left.

    Arguments:
    * `item` (`Path`): The file or directory, relative to its tree.
    * `source` (`Path`): Its tree's directory.
    * `target` (`Path`): The To tree's directory.
    * `today` (`datetime.date | None`): The date recorded; `None` for
      today.

    Returns:
    * (`list[Path]`): The files written, relative to the To tree.

    Raises:
    * `ValueError`: When the drop is refused (`files_problem()`).
    * `OSError`: When a file can not be copied.
    """
    problem: str = files_problem(item, source, target)
    if problem:
        raise ValueError(problem)
    day: str = (today or datetime.date.today()).isoformat()
    found: dict[str, Origin] = origins(target)
    copied: list[Path] = []
    relative: Path
    for relative in drop_files(item, source):
        destination: Path = target / relative
        if destination.exists():
            continue  # The same: `files_problem()` said so.
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / relative, destination)
        copied.append(relative)
        found[relative.as_posix()] = Origin(
            relative.as_posix(),
            tree_title(source),
            str(source.resolve()),
            relative.as_posix(),
            digest(destination),
            day,
        )
    # Allowed, at least one file was missing, so copied.
    (target / COPIES).write_text(
        copies_text(found), encoding="utf-8", newline="\n"
    )
    return copied
