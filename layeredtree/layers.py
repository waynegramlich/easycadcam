"""Layers: the sources a workspace shows (`T.was~7`).

The user calls a layer a *source*: one independent directory tree,
shown as its own top node, never mixed with another (`T.d~8` #j45).
Python keeps the word "layer" until the package is renamed (#w64b).
A source's top may hold `SOURCE.toml`, saying what it is (its
flavor) and the most it allows (its mode), read here.  Fetching the
sources one follows, from URLs, is in `sources.py`.
"""

import re
import tomllib
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import assert_never

from . import formats, identity, neighbor_links
from .neighbor_links import (
    NEIGHBORS,
    URL,
    Published,
    published_in,
)

# A source's own file, at its top (#w42); `_layer.toml` is its old
# name, still read (`T.d~8` #h61, #h79; #w65).
SOURCE_FILE: str = neighbor_links.SOURCE_FILE
OLD_SOURCE_FILE: str = "_layer.toml"


# Class `Flavor`:
class Flavor(StrEnum):
    """The flavors `layeredtree` itself knows (#w44); an application
    adds its own, as plain strings (`Application.flavors()`).

    Attributes:
    * `GUIDE`: Pages only.
    * `NOTES`: Notes mirroring another source's paths (#h29).
    """

    GUIDE = "guide"
    NOTES = "notes"


# Class `Mode`:
class Mode(StrEnum):
    """What may be done with a source (#w30, #w36).

    Attributes:
    * `READ_ONLY`: Shown, never written.
    * `READ_WRITE`: Shown and written.
    """

    READ_ONLY = "read-only"
    READ_WRITE = "read/write"


# Function `stricter()`:
def stricter(first: Mode, second: Mode) -> Mode:
    """Return the stricter of two modes: a workspace may ask for less
    than its source allows, never more (#w30).

    Arguments:
    * `first` (`Mode`): One mode (the source's).
    * `second` (`Mode`): The other (the workspace's).

    Returns:
    * (`Mode`): Read-only when either is.
    """
    match first:
        case Mode.READ_ONLY:
            return Mode.READ_ONLY
        case Mode.READ_WRITE:
            return second
        case _:
            assert_never(first)


# Class `Layer`:
@dataclass(frozen=True, slots=True)
class Layer:
    """One source in the workspace.

    Constructor:
    * `Layer(name, root, flavor, mode)`

    Attributes:
    * `name` (`str`): Its name, given by the workspace, as shown.
    * `root` (`Path`): Its directory.
    * `flavor` (`str`): A `Flavor`, or an application's own.
    * `mode` (`Mode`): Read-only or read/write.
    """

    # Constructor arguments:
    name: str = field(init=True)
    root: Path = field(init=True)
    flavor: str = field(init=True)
    mode: Mode = field(init=True)

    @property
    def notes(self) -> bool:
        """Whether it is a notes source."""
        return self.flavor == Flavor.NOTES

    @property
    def writable(self) -> bool:
        """Whether it is written (read/write)."""
        return self.mode == Mode.READ_WRITE


# Class `SourceFileError`:
class SourceFileError(ValueError):
    """A `SOURCE.toml` can not be read, or says something wrong: the
    message says which and why."""


# Class `SourceFile`:
@dataclass(frozen=True, slots=True)
class SourceFile:
    """What a source's `SOURCE.toml` says (#w43).

    Constructor:
    * `SourceFile(flavor, flavor_format, mode, name, published)`

    Attributes:
    * `flavor` (`str`): What it is: a `Flavor`, or an application's.
    * `flavor_format` (`formats.Format`): That flavor's layout version.
    * `mode` (`Mode`): The most it allows.
    * `name` (`str`): The name suggested when it is followed, "" for
      none; the workspace's own name wins (#w65).
    * `published` (`Published`): Where it is published, and the
      neighbors its pages link to (`T.d~3` #S1).
    """

    # Constructor arguments:
    flavor: str = field(init=True)
    flavor_format: formats.Format = field(
        init=True, default=formats.Format(1, 0)
    )
    mode: Mode = field(init=True, default=Mode.READ_WRITE)
    name: str = field(init=True, default="")
    published: Published = field(init=True, default_factory=Published)


# Function `read_source_file()`:
def read_source_file(root: Path) -> SourceFile | None:
    """Return what a source's top says of it: its `SOURCE.toml`, else
    its old `_layer.toml` (whose `kind` is the flavor, #w65).

    Arguments:
    * `root` (`Path`): The source's top.

    Returns:
    * (`SourceFile | None`): What it says; `None` with neither file.

    Raises:
    * `SourceFileError`: When the file can not be read or is wrong.
    """
    path: Path = root / SOURCE_FILE
    old: bool = False
    if not path.is_file():
        path, old = root / OLD_SOURCE_FILE, True
        if not path.is_file():
            return None
    try:
        data: dict[str, object] = tomllib.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as error:
        raise SourceFileError(f"{path}: {error}") from error
    unreadable: str = formats.problem(data)
    if unreadable:
        raise SourceFileError(f"{path}: {unreadable}")
    flavor: object = data.get("kind" if old else "flavor")
    if not isinstance(flavor, str) or not flavor:
        raise SourceFileError(
            f"{path}: `{'kind' if old else 'flavor'}` must name a flavor"
        )
    name: object = data.get("name", "")
    if not isinstance(name, str):
        raise SourceFileError(f"{path}: `name` must be a string")
    mode_text: object = data.get("mode", Mode.READ_WRITE.value)
    if mode_text not in tuple(Mode):
        raise SourceFileError(
            f"{path}: `mode` must be "
            + " or ".join(f'"{mode.value}"' for mode in Mode)
        )
    try:
        flavor_format: formats.Format = formats.parse(
            data.get("flavor_format", "1.0")
        )
    except ValueError as error:
        raise SourceFileError(f"{path}: flavor_{error}") from error
    try:
        links: Published = published_in(data)
    except ValueError as error:
        raise SourceFileError(f"{path}: {error}") from error
    return SourceFile(flavor, flavor_format, Mode(str(mode_text)), name, links)


# Function `source_file_text()`:
def source_file_text(about: SourceFile, comment: str = "") -> str:
    """Return a `SOURCE.toml` saying what a source is.

    Arguments:
    * `about` (`SourceFile`): What it says.
    * `comment` (`str`): A first comment line ("" for none).

    Returns:
    * (`str`): Its TOML.
    """
    lines: list[str] = [f"# {comment}"] if comment else []
    lines += [
        f'{formats.KEY} = "{formats.CURRENT}"',
        f'flavor = "{about.flavor}"',
        f'flavor_format = "{about.flavor_format}"',
        f'mode = "{about.mode.value}"',
    ]
    if about.name:
        lines.append(f'name = "{about.name}"')
    if about.published.url:
        lines.append(f'{URL} = "{about.published.url}"')
    if about.published.neighbors:
        lines += ["", f"[{NEIGHBORS}]"]
        lines += [
            f'{name} = "{url}"'
            for name, url in about.published.neighbors.items()
        ]
    return "\n".join(lines) + "\n"


# Function `incompatible()`:
def incompatible(about: SourceFile, known: tuple[str, ...]) -> str:
    """Return why a source is not compatible: its flavor unknown, or
    a `flavor_format` of another N (#w27, #w44).

    Arguments:
    * `about` (`SourceFile`): What its `SOURCE.toml` says.
    * `known` (`tuple[str, ...]`): The application's own flavors.

    Returns:
    * (`str`): Why not, or "" when it is compatible.
    """
    if about.flavor not in (*Flavor, *known):
        return (
            f'its flavor "{about.flavor}" is not one this program '
            "reads (" + ", ".join((*Flavor, *known)) + ")"
        )
    if about.flavor_format.major != 1:
        return (
            f'its flavor_format "{about.flavor_format}" needs another '
            "release (this one reads 1.x)"
        )
    return ""


# Function `flavor_of()`:
def flavor_of(root: Path) -> str:
    """Return a shipped source's flavor, from its `SOURCE.toml`
    (#w54).

    Arguments:
    * `root` (`Path`): The source's top.

    Returns:
    * (`str`): Its flavor; `guide` without a readable file.
    """
    try:
        about: SourceFile | None = read_source_file(root)
    except SourceFileError:
        return Flavor.GUIDE.value
    return Flavor.GUIDE.value if about is None else about.flavor


# Function `package_layers()`:
def package_layers() -> list[Layer]:
    """Return the sources the package ships, read-only (#g05, #w54).

    Returns:
    * (`list[Layer]`): The guides, the example tree, the example
      notes, each of its own flavor.
    """
    return [
        Layer(
            shipped.name, shipped.path, flavor_of(shipped.path), Mode.READ_ONLY
        )
        for shipped in identity.current().shipped
    ]


# Windows' rules for a name (#h41): no `< > : " / \ | ? *` or control
# characters, no reserved name (with or without an extension), no
# trailing space or dot.
BAD_CHARACTERS: re.Pattern[str] = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
RESERVED: frozenset[str] = frozenset(
    ["con", "prn", "aux", "nul"]
    + [f"com{n}" for n in range(1, 10)]
    + [f"lpt{n}" for n in range(1, 10)]
)

# Paths are kept well under Windows' 260 characters (#f64).
PATH_LIMIT: int = 200


# Function `name_problem()`:
def name_problem(name: str) -> str:
    """Return why a file or directory name breaks Windows' rules.

    Arguments:
    * `name` (`str`): One name (no `/`).

    Returns:
    * (`str`): Why not, or `""` when it is a good name.
    """
    if not name or name in (".", ".."):
        return "a name is needed"
    bad: re.Match[str] | None = BAD_CHARACTERS.search(name)
    if bad is not None:
        shown: str = bad.group(0) if bad.group(0).isprintable() else "control"
        return f"`{shown}` is not allowed in a name"
    if name[-1] in " .":
        return "a name may not end in a space or a dot"
    if name.split(".")[0].lower() in RESERVED:
        return f"`{name.split('.')[0]}` is reserved on Windows"
    return ""


# Function `path_problem()`:
def path_problem(relative: PurePosixPath) -> str:
    """Return why a relative path breaks Windows' rules.

    Arguments:
    * `relative` (`PurePosixPath`): A path inside a layer.

    Returns:
    * (`str`): Why not, or `""` when it is a good path.
    """
    if len(relative.as_posix()) > PATH_LIMIT:
        return f"the path is longer than {PATH_LIMIT} characters"
    for part in relative.parts:
        problem: str = name_problem(part)
        if problem:
            return f"{part}: {problem}"
    return ""
