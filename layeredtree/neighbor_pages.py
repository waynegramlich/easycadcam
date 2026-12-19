"""Where a link to another source leads on this machine (`T.d~3` #S1).

A link between sources (`neighbor_links`, short or long) is followed to
the file on disk when its source is here: one the package ships, or
one the workspace shows (`show_sources()`, told by the GUI).  A source
is known by the address its `SOURCE.toml` says it is published at.  No
Qt here.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

from . import identity
from .doc_links import SCHEME
from .neighbor_links import (
    SHORT,
    below,
    long_target,
    neighbors_of,
    published,
)

# The sources the workspace shows, besides the package's.
SHOWN: list[Path] = []


# Class `Place`:
@dataclass(frozen=True, slots=True)
class Place:
    """Where a link to another source leads.

    Attributes:
    * `url` (`str`): Its long form ("" when its name is unknown).
    * `file` (`Path | None`): The file on this machine (which may be
      missing); `None` when the source is not here.
    * `top` (`Path | None`): That source's top.
    * `anchor` (`str`): The heading, "" for none.
    * `problem` (`str`): Why it leads nowhere, "" when it may.

    Constructor:
    * `Place(url="", file=None, top=None, anchor="", problem="")`
    """

    # Constructor arguments:
    url: str = field(init=True, default="")
    file: Path | None = field(init=True, default=None)
    top: Path | None = field(init=True, default=None)
    anchor: str = field(init=True, default="")
    problem: str = field(init=True, default="")


# Function `show_sources()`:
def show_sources(tops: Iterable[Path]) -> None:
    """Say which sources the workspace shows, the package's aside.

    Arguments:
    * `tops` (`Iterable[Path]`): Their tops.
    """
    SHOWN[:] = list(tops)


# Function `sources_here()`:
def sources_here() -> dict[str, Path]:
    """Return the sources on this machine that are published.

    Returns:
    * (`dict[str, Path]`): Each one's top, by its address; the
      package's first, when two say the same one.
    """
    found: dict[str, Path] = {}
    top: Path
    for top in (
        *(shipped.path for shipped in identity.current().shipped),
        *SHOWN,
    ):
        url: str = published(top).url
        if url:
            found.setdefault(url, top.resolve())
    return found


# Function `find()`:
def find(target: str, page: Path) -> Place | None:
    """Return where a page's link leads, when it is one between
    sources.

    Arguments:
    * `target` (`str`): The link's target, as written.
    * `page` (`Path`): The page it is on.

    Returns:
    * (`Place | None`): The place; `None` for any other link (one
      inside the page's source, another web address).
    """
    # A short link's name must be one of the page's neighbors.
    short: bool = SHORT.match(target) is not None
    if not short and not SCHEME.match(target):
        return None
    url: str = long_target(target, neighbors_of(page)) if short else target
    if short and url == target:
        name: str = target.split("/")[1].partition("#")[0]
        return Place(problem=f"no neighbor `{name}` in its `SOURCE.toml`")

    # The source here published there, the nearest one above it.
    here: dict[str, Path] = sources_here()
    address: str
    for address in sorted(here, key=len, reverse=True):
        rest: str | None = below(url, address)
        if rest is None:
            continue
        path: str
        anchor: str
        path, _hash, anchor = rest.partition("#")
        top: Path = here[address]
        file: Path = (top / unquote(path).lstrip("/")).resolve()
        if not file.is_relative_to(top):
            return Place(url, problem="above its source's top")
        return Place(url, file, top, anchor)
    return Place(url) if short else None
