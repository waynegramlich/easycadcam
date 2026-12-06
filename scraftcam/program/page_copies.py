"""The user's copies of the pages we ship (`T.d~8` #S1).

At the first shown start everything shown is copied, so that every
page can be edited and noted (#e15.2, #e19.1):

* the root page to `~/scraftcam/README.md` and the Guide
  (`scraftcam/layers/guide/`) to `~/scraftcam/docs/`, as the package holds
  them, so that the root page's links still work;
* the Home shop's (the library's) pages, alone, to a page-only
  `~/scraftcam/library/`; the root page's links into
  `example_shop/` are pointed there.

The root, Documents and the library's nodes then show the copies
(#e04.1).  Running from a source checkout, the user is asked once
whether to show the package's own pages instead (to edit them for
the package, #e17); the answer is kept in the settings
(`settings.ShownPages`).  A copy already there is never written over.

Copied pages update as copies of items do (#S2, #e20.1): each one's
origin is in `~/scraftcam/_copies.toml` (`copying.Origin`), and its
state (`copying.CopyState`) gives [Update], or the copy beside ours
with [Take Theirs] and [Keep Mine].  Pages are compared without
their generated parts (#e21.1), so a regenerated table of contents
is no change.
"""

import dataclasses
import datetime
import hashlib
from dataclasses import dataclass, field
from pathlib import Path

from . import books, copying, places
from .copying import COPIES, CopyState, Origin, copies_text, origins
from .doc_pages import SHIPPED, SHIPPED_SHOP, without_generated
from .settings import ShownPages

# The files a page needs: pages, their drawings, and the order of a
# directory's pages (`dir_order`).
PAGE_SUFFIXES: tuple[str, ...] = (".md", ".svg")
ORDER_FILE: str = "_order.toml"

# The root page's links into the example shop, and where they point
# in the copy.
SHOP_LINK: str = "](example_shop/"
LIBRARY_LINK: str = "](library/"


# Class `PageRoots`:
@dataclass(frozen=True, slots=True)
class PageRoots:
    """Where the root page, the Guide and the library's pages are
    read from: the user's copies, or the package's own.

    Attributes:
    * `root_page` (`Path`):
      The root node's page.
    * `documents` (`Path`):
      The Guide's directory, the Documents node.
    * `library` (`Path`):
      The directory holding the library's pages, laid out as the
      example shop is.

    Constructor:
    * `PageRoots(root_page, documents, library)`
    """

    # Constructor arguments:
    root_page: Path = field(init=True)
    documents: Path = field(init=True)
    library: Path = field(init=True)


# Function `package_roots()`:
def package_roots() -> PageRoots:
    """Return where the package's own pages are, read when asked
    (tests move `books.DOCS`).

    Returns:
    * (`PageRoots`): The root page, `docs/`, and the example shop.
    """
    return PageRoots(books.ROOT_PAGE, books.DOCS / "guide", SHIPPED_SHOP)


# Function `copies_home()`:
def copies_home(settings: Path) -> Path:
    """Return the directory that holds the user's copies.

    Arguments:
    * `settings` (`Path`): The settings file, `HOME/.scraftcam/
      settings.toml` (a test's home is a scratch directory).

    Returns:
    * (`Path`): `HOME/scraftcam`.
    """
    return settings.parent.parent / "scraftcam"


# Function `copy_roots()`:
def copy_roots(settings: Path) -> PageRoots:
    """Return where the user's copies are.

    Arguments:
    * `settings` (`Path`): The settings file.

    Returns:
    * (`PageRoots`): `HOME/scraftcam/README.md`, `.../docs`,
      `.../library`.
    """
    home: Path = copies_home(settings)
    return PageRoots(home / "README.md", home / "docs", home / "library")


# Function `is_source_checkout()`:
def is_source_checkout(package: Path = places.PACKAGE) -> bool:
    """Return whether scraftcam runs from a source checkout (#e17).

    Arguments:
    * `package` (`Path`): The package's directory.

    Returns:
    * (`bool`): Whether its parent is under `git` or `hg`.
    """
    top: Path = package.parent
    return (top / ".git").exists() or (top / ".hg").exists()


# Function `page_roots()`:
def page_roots(settings: Path | None, pages: ShownPages) -> PageRoots:
    """Return where the pages shown are read from (#e04.1).

    Arguments:
    * `settings` (`Path | None`): The settings file, or `None` (no
      home: the package's pages).
    * `pages` (`ShownPages`): The user's answer, from the settings.

    Returns:
    * (`PageRoots`): The package's when so chosen, or when there is
      no home or no copies yet; else the copies.
    """
    if settings is None or pages == ShownPages.PACKAGE:
        return package_roots()
    copies: PageRoots = copy_roots(settings)
    if not copies.root_page.is_file():
        return package_roots()
    return copies


# Function `page_files()`:
def page_files(directory: Path) -> list[Path]:
    """Return the files under a directory that pages need, relative
    to it, editor files and code directories left out.

    Arguments:
    * `directory` (`Path`): The directory.

    Returns:
    * (`list[Path]`): The pages, drawings and `_order.toml`s, sorted.
    """
    found: list[Path] = []
    path: Path
    for path in sorted(directory.rglob("*"), key=Path.as_posix):
        name: str = path.name
        if (
            not path.is_file()
            or name.endswith("~")
            or name.startswith("#")
            or (path.suffix not in PAGE_SUFFIXES and name != ORDER_FILE)
        ):
            continue
        found.append(path.relative_to(directory))
    return found


# Function `root_page_text()`:
def root_page_text(text: str) -> str:
    """Return the root page's text as copied: its links into the
    example shop pointed at the library's copy.

    Arguments:
    * `text` (`str`): The package's root page.

    Returns:
    * (`str`): The copy's text.
    """
    return text.replace(SHOP_LINK, LIBRARY_LINK)


# Function `page_hash()`:
def page_hash(text: str) -> str:
    """Return a page's hash, its generated parts left out (#e21.1).

    Arguments:
    * `text` (`str`): The page (or a drawing, or `_order.toml`).

    Returns:
    * (`str`): The SHA-256, in hex, of the rest, blank lines at its
      ends left out (those around a generated part).
    """
    return hashlib.sha256(
        without_generated(text).strip().encode("utf-8")
    ).hexdigest()


# Function `theirs_text()`:
def theirs_text(origin: Origin) -> str | None:
    """Return the text a copy is compared against: ours, as it would
    be copied now (the root page's links pointed at the library).

    Arguments:
    * `origin` (`Origin`): Where the copy came from.

    Returns:
    * (`str | None`): The text; `None` when ours is gone.
    """
    try:
        text: str = (Path(origin.from_place) / origin.from_path).read_text(
            encoding="utf-8"
        )
    except (OSError, UnicodeDecodeError):
        return None
    return root_page_text(text) if origin.path == ROOT_NAME else text


# Function `mine_text()`:
def mine_text(home: Path, origin: Origin) -> str | None:
    """Return a copy's text.

    Arguments:
    * `home` (`Path`): The copies' home, `HOME/scraftcam`.
    * `origin` (`Origin`): The copy's origin.

    Returns:
    * (`str | None`): The text; `None` when it is gone.
    """
    try:
        return (home / origin.path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


# Function `copy_one()`:
def copy_one(home: Path, found: dict[str, Origin], origin: Origin) -> bool:
    """Copy one file of ours, unless the copy is there; a copy there
    with no origin yet, the same as ours, gets one (copied by #S1).

    Arguments:
    * `home` (`Path`): The copies' home.
    * `found` (`dict[str, Origin]`): The origins, added to.
    * `origin` (`Origin`): Its origin, its hash not yet filled in.

    Returns:
    * (`bool`): Whether the file was copied.

    Raises:
    * `OSError`: If it can not be.
    """
    theirs: str | None = theirs_text(origin)
    if theirs is None:
        return False
    hashed: Origin = dataclasses.replace(origin, sha256=page_hash(theirs))
    target: Path = home / origin.path
    if target.exists():
        if origin.path not in found and mine_text(home, origin) == theirs:
            found[origin.path] = hashed
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(theirs, encoding="utf-8", newline="\n")
    found[origin.path] = hashed
    return True


# The root page's copy, relative to the copies' home.
ROOT_NAME: str = "README.md"


# Function `copy_pages()`:
def copy_pages(settings: Path, *, today: datetime.date | None = None) -> int:
    """Copy the root page, the Guide and the library's pages to the
    user's home, leaving every copy already there, and record where
    each came from (#S1, #S2).

    Arguments:
    * `settings` (`Path`): The settings file.
    * `today` (`datetime.date | None`): The date to record, `None`
      for today.

    Returns:
    * (`int`): How many files were copied (0 when all were there).

    Raises:
    * `OSError`: If one can not be.
    """
    home: Path = copies_home(settings)
    day: str = (today or datetime.date.today()).isoformat()
    package: Path = books.DOCS
    found: dict[str, Origin] = origins(home)
    before: dict[str, Origin] = dict(found)
    copied: int = 0

    # The Guide and the library, then the root page last: it marks
    # the copies made (`page_roots()`).
    source: Path
    place: str
    for source, place in (
        (package_roots().documents, "docs"),
        (package_roots().library, "library"),
    ):
        relative: Path
        for relative in page_files(source):
            copied += copy_one(
                home,
                found,
                Origin(
                    (Path(place) / relative).as_posix(),
                    SHIPPED,
                    str(package),
                    (source / relative).relative_to(package).as_posix(),
                    "",
                    day,
                ),
            )
    copied += copy_one(
        home,
        found,
        Origin(ROOT_NAME, SHIPPED, str(package), ROOT_NAME, "", day),
    )
    if found != before:
        (home / COPIES).write_text(
            copies_text(found), encoding="utf-8", newline="\n"
        )
    return copied


# Function `page_origin()`:
def page_origin(page: Path, settings: Path) -> Origin | None:
    """Return where a copied page came from.

    Arguments:
    * `page` (`Path`): A page.
    * `settings` (`Path`): The settings file.

    Returns:
    * (`Origin | None`): Its origin; `None` when it is no copy of
      ours.
    """
    home: Path = copies_home(settings).resolve()
    resolved: Path = page.resolve()
    if not resolved.is_relative_to(home):
        return None
    return origins(home).get(resolved.relative_to(home).as_posix())


# Function `page_state()`:
def page_state(page: Path, settings: Path) -> CopyState:
    """Return how a copied page stands against ours (#S2), its
    generated parts left out (#e21.1).

    Arguments:
    * `page` (`Path`): A page.
    * `settings` (`Path`): The settings file.

    Returns:
    * (`CopyState`): Its state; `NOT_COPIED` for no copy of ours.
    """
    origin: Origin | None = page_origin(page, settings)
    if origin is None:
        return CopyState.NOT_COPIED
    theirs: str | None = theirs_text(origin)
    if theirs is None:
        return CopyState.LOST
    mine: str | None = mine_text(copies_home(settings), origin)
    changed_here: bool = mine is None or page_hash(mine) != origin.sha256
    changed_there: bool = page_hash(theirs) != origin.sha256
    if changed_here and changed_there:
        return CopyState.BOTH
    if changed_here:
        return CopyState.EDITED
    if changed_there:
        return CopyState.UPDATE
    return CopyState.SAME


# Function `page_comparison()`:
def page_comparison(page: Path, settings: Path) -> list[tuple[str, str, bool]]:
    """Return a copied page beside ours, when ours changed (#e20.1).

    Arguments:
    * `page` (`Path`): A page.
    * `settings` (`Path`): The settings file.

    Returns:
    * (`list[tuple[str, str, bool]]`): The rows
      (`copying.side_by_side()`); none when ours did not change.
    """
    origin: Origin | None = page_origin(page, settings)
    if origin is None or page_state(page, settings) not in (
        CopyState.UPDATE,
        CopyState.BOTH,
    ):
        return []
    return copying.side_by_side(
        mine_text(copies_home(settings), origin) or "",
        theirs_text(origin) or "",
    )


# Function `settle_page()`:
def settle_page(
    page: Path,
    settings: Path,
    *,
    theirs: bool,
    today: datetime.date | None = None,
) -> bool:
    """Take ours into a copied page ([Update], [Take Theirs]) or keep
    the copy, ours counted as seen ([Keep Mine]).

    Arguments:
    * `page` (`Path`): A copied page.
    * `settings` (`Path`): The settings file.
    * `theirs` (`bool`): True to take ours, False to keep the copy.
    * `today` (`datetime.date | None`): The date to record.

    Returns:
    * (`bool`): Whether anything changed.

    Raises:
    * `OSError`: If the page can not be written.
    """
    origin: Origin | None = page_origin(page, settings)
    if origin is None:
        return False
    text: str | None = theirs_text(origin)
    if text is None:
        return False
    home: Path = copies_home(settings)
    if theirs:
        (home / origin.path).write_text(text, encoding="utf-8", newline="\n")
    found: dict[str, Origin] = origins(home)
    found[origin.path] = dataclasses.replace(
        origin,
        sha256=page_hash(text),
        date=(today or datetime.date.today()).isoformat()
        if theirs
        else origin.date,
    )
    (home / COPIES).write_text(
        copies_text(found), encoding="utf-8", newline="\n"
    )
    return True
