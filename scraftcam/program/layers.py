"""Layers and their union (`T.d~8` Layers, #S4).

Every tree is a layer with the same layout: the package's layers
(the Guide, the example shop, the example notes), the user's shop
and notes.  Nothing is merged on disk: the union is made here, by
relative path, names matched ignoring case (#h47).  Only the user's
shop and notes are ever written.  Where layers hold different files
at one path, the first layer's is `NAME` and the others `NAME.N`
(#h27, #h63).
"""

import hashlib
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path, PurePosixPath

from . import places


# Class `LayerKind`:
class LayerKind(StrEnum):
    """What a layer holds.

    Attributes:
    * `SHOP`: Things: tools, templates, machines, pages.
    * `NOTES`: Notes about things, at the same paths (#h29).
    """

    SHOP = "shop"
    NOTES = "notes"


# Class `Layer`:
@dataclass(frozen=True, slots=True)
class Layer:
    """One tree taking part in the union.

    Constructor:
    * `Layer(name, root, kind, writable)`

    Attributes:
    * `name` (`str`): Its name, as shown (e.g. `example_shop`).
    * `root` (`Path`): Its directory.
    * `kind` (`LayerKind`): A shop or notes.
    * `writable` (`bool`): Whether it is the user's (written).
    """

    # Constructor arguments:
    name: str = field(init=True)
    root: Path = field(init=True)
    kind: LayerKind = field(init=True)
    writable: bool = field(init=True)


# Function `package_layers()`:
def package_layers() -> list[Layer]:
    """Return the layers the package ships, read only (#g05).

    Returns:
    * (`list[Layer]`): The Guide, the example shop, the example notes.
    """
    return [
        Layer("guide", places.GUIDE, LayerKind.SHOP, writable=False),
        Layer(
            "example_shop", places.EXAMPLE_SHOP, LayerKind.SHOP, writable=False
        ),
        Layer(
            "example_notes",
            places.EXAMPLE_NOTES,
            LayerKind.NOTES,
            writable=False,
        ),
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


# Function `key()`:
def key(relative: PurePosixPath) -> str:
    """Return a path's key in the union: names differing only in case
    are the same name (#h47).

    Arguments:
    * `relative` (`PurePosixPath`): A path inside a layer.

    Returns:
    * (`str`): The key.
    """
    return relative.as_posix().casefold()


# Function `files()`:
def files(layer: Layer) -> Iterator[PurePosixPath]:
    """Yield a layer's files, relative to its root, in a stable order,
    leaving out hidden ones and `__pycache__`.

    Arguments:
    * `layer` (`Layer`): The layer.

    Yields:
    * (`PurePosixPath`): Each file's path inside it.
    """
    if not layer.root.is_dir():
        return
    path: Path
    for path in sorted(layer.root.rglob("*")):
        relative: PurePosixPath = PurePosixPath(
            path.relative_to(layer.root).as_posix()
        )
        if path.is_file() and not any(
            part.startswith(".") or part == "__pycache__"
            for part in relative.parts
        ):
            yield relative


# Function `digest()`:
def digest(path: Path) -> str:
    """Return a file's SHA-256, as hex (#g03).

    Arguments:
    * `path` (`Path`): The file.

    Returns:
    * (`str`): Its hash.
    """
    return hashlib.sha256(path.read_bytes()).hexdigest()


# Class `Entry`:
@dataclass(frozen=True, slots=True)
class Entry:
    """One file in the union, from one layer.

    Constructor:
    * `Entry(shown, layer, relative)`

    Attributes:
    * `shown` (`PurePosixPath`): Its path as shown: the first layer's
      spelling, `.N` added to the name when it differs from the
      first layer's file (#h27).
    * `layer` (`Layer`): Where it is.
    * `relative` (`PurePosixPath`): Its own path in that layer.
    """

    # Constructor arguments:
    shown: PurePosixPath = field(init=True)
    layer: Layer = field(init=True)
    relative: PurePosixPath = field(init=True)

    @property
    def path(self) -> Path:
        """The file on disk."""
        return self.layer.root / self.relative


# Function `union()`:
def union(layers: list[Layer]) -> list[Entry]:
    """Return the union of some layers, first layer first (#h63): one
    entry for files identical to the first one's at a path, and
    `NAME.N` for each that differs (N counting up from 1).

    Arguments:
    * `layers` (`list[Layer]`): The layers, highest first.

    Returns:
    * (`list[Entry]`): The entries, sorted by shown path.
    """
    # Every file, by its key, in layer order.
    found: dict[str, list[tuple[Layer, PurePosixPath]]] = {}
    layer: Layer
    for layer in layers:
        relative: PurePosixPath
        for relative in files(layer):
            found.setdefault(key(relative), []).append((layer, relative))

    # The first at each key is `NAME`; one differing is `NAME.N`.
    entries: list[Entry] = []
    holders: list[tuple[Layer, PurePosixPath]]
    for holders in found.values():
        first_layer: Layer
        first: PurePosixPath
        first_layer, first = holders[0]
        entries.append(Entry(first, first_layer, first))
        hashes: list[str] = [digest(first_layer.root / first)]
        for layer, relative in holders[1:]:
            hashed: str = digest(layer.root / relative)
            if hashed in hashes:
                continue  # Identical to one shown: one entry (#h27).
            hashes.append(hashed)
            shown: PurePosixPath = first.with_name(
                f"{first.name}.{len(hashes) - 1}"
            )
            entries.append(Entry(shown, layer, relative))

    # Sorted as the tree shows them, case ignored.
    def shown_key(entry: Entry) -> str:
        """Return an entry's sorting key: its shown path's key."""
        return key(entry.shown)

    return sorted(entries, key=shown_key)
