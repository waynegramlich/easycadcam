"""The order of a directory's entries (`T.d~8` #c69, #c72).

The documents and the GUI's tree (#c70) show a directory's entries
in one order: the names its `_order.toml` lists first, in its order;
then the other directories; then the other files; each alphabetical.
`_order.toml` is one list:

```toml
first = ["introduction.md", "guide"]
```

A name listed that is not there is stale, and reported (by
`doc_check`); it is otherwise ignored.  Editors' own files (locks
and backups) and hidden files are never entries.  No Qt here.
"""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from . import formats
from .layers import SOURCE_FILE
from .schema import SCHEMA_FILE, Schema, schema_of

# A directory's own order.
ORDER_FILE: str = "_order.toml"


@dataclass(frozen=True, slots=True)
class Order:
    """A directory's entries in order, and what is wrong with its
    `_order.toml`.

    Attributes:
    * `entries` (`tuple[Path, ...]`):
      The entries, in order (`_order.toml` itself left out).
    * `problems` (`tuple[str, ...]`):
      Its `_order.toml`'s problems: unreadable, not a list of
      names, names listed twice, names not there (stale).

    Constructor:
    * `Order(entries, problems)`
    """

    # Constructor arguments:
    entries: tuple[Path, ...] = field(init=True)
    problems: tuple[str, ...] = field(init=True)


def editors_own(path: Path) -> bool:
    """Tell whether a file is an editor's own, not a page: hidden
    (Emacs's `.#NAME` lock), or a backup (`NAME~`, `#NAME#`) (#a70).

    Arguments:
    * `path` (`Path`):
      The file.

    Returns:
    * (`bool`): True to leave it out.
    """
    name: str = path.name
    own: bool = (
        name.startswith(".")
        or name.endswith("~")
        or (name.startswith("#") and name.endswith("#"))
    )
    return own


def first_names(directory: Path) -> tuple[list[str], list[str]]:
    """Return the names a directory's `SCHEMA.toml` (its `order`) or,
    without one, its `_order.toml` puts first (`T.g~6` #S3).

    Arguments:
    * `directory` (`Path`):
      The directory.

    Returns:
    * (`tuple[list[str], list[str]]`): the names (none when there is
      no `_order.toml`, or it is bad), and its problems.
    """
    # The schema's order, when it has a schema.
    found: Schema | None = schema_of(directory)
    if found is not None:
        return list(found.order), list(found.problems)

    # No file: no names and no problems.
    path: Path = directory / ORDER_FILE
    if not path.is_file():
        return [], []
    try:
        table: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        return [], [f"unreadable: {error}"]

    # Its format, then one key, `first`, a list of names.
    unreadable: str = formats.problem(table)
    if unreadable:
        return [], [unreadable]
    first: object = table.get("first", [])
    others: list[str] = sorted(
        key for key in table if key not in ("first", formats.KEY)
    )
    problems: list[str] = [f"unknown key `{key}`" for key in others]
    if not isinstance(first, list) or not all(
        isinstance(name, str) for name in first
    ):
        return [], [*problems, "`first` is not a list of names"]
    names: list[str] = []
    name: str
    for name in first:
        if name in names:
            problems.append(f"`{name}` listed twice")
        else:
            names.append(name)
    return names, problems


def ordered(directory: Path) -> Order:
    """Return a directory's entries in order (see the module).

    Arguments:
    * `directory` (`Path`):
      The directory.

    Returns:
    * (`Order`): the entries, and `_order.toml`'s problems.
    """
    # The entries, without editors' files and the order itself.
    entries: dict[str, Path] = {
        entry.name: entry
        for entry in directory.iterdir()
        if not editors_own(entry)
        and entry.name not in (ORDER_FILE, SCHEMA_FILE, SOURCE_FILE)
    }
    names: list[str]
    problems: list[str]
    names, problems = first_names(directory)

    # The named ones first; stale names reported.
    first: list[Path] = []
    name: str
    for name in names:
        entry: Path | None = entries.pop(name, None)
        if entry is None:
            problems.append(f"`{name}` is not there (stale)")
        else:
            first.append(entry)

    # Then directories, then files, each alphabetical.
    rest: list[Path] = sorted(entries.values(), key=sort_key)
    return Order(tuple(first + rest), tuple(problems))


def sort_key(entry: Path) -> tuple[bool, str, str]:
    """Return an entry's place after the named ones.

    Arguments:
    * `entry` (`Path`):
      The entry.

    Returns:
    * (`tuple[bool, str, str]`): files after directories, then the
      name ignoring case, then the name.
    """
    return not entry.is_dir(), entry.name.lower(), entry.name


def is_code(directory: Path) -> bool:
    """Tell whether a directory is code, not pages: a Python package
    (`__init__.py`) or its cache (`T.d~8` #L4: the package is the
    documents' root, its code directories are not pages).

    Arguments:
    * `directory` (`Path`):
      The directory.

    Returns:
    * (`bool`): True to leave it out of the documents.
    """
    return (
        directory.name == "__pycache__"
        or (directory / "__init__.py").is_file()
    )


def pages(top: Path, pattern: str = "*.md") -> list[Path]:
    """Return the pages in a tree of documents, sorted: those not an
    editor's own, nor in a hidden or code directory below the top.

    Arguments:
    * `top` (`Path`):
      The tree's top (itself may be code: the package).
    * `pattern` (`str`):
      The pages' names (`*.steps.md` for tutorials).

    Returns:
    * (`list[Path]`): The pages.
    """
    found: list[Path] = []
    path: Path
    for path in top.rglob(pattern):
        between: list[Path] = [
            parent
            for parent in path.parents
            if parent != top and top in parent.parents
        ]
        if not editors_own(path) and not any(
            is_code(parent) or parent.name.startswith(".")
            for parent in between
        ):
            found.append(path)
    return sorted(found)
