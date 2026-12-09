"""Books: documents of chapters, in order (`T.d~8` #S9, #954).

A book is a directory holding `SUMMARY.md`: its first heading is
the book's title, and its nested list of links gives the chapters,
their order and their nesting.  The chapters are the other `.md`
files in the directory (`doc_check` checks each is listed once); a
chapter may be a book of its own, listed by its `SUMMARY.md`.

From that list each page gets its neighbours: [Prev] and [Next] in
reading order (the contents page first), and [Up] (the chapter it is
nested under, or the contents page).
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import identity
from .doc_check import CONTENTS, SCHEME, heading_text, prose_lines

# easycadcam's own documents, its root page and its Guide (#946):
# the package itself is the root (`T.d~8` #L4, #d23a): its
# `README.md`, the Guide's pages in `docs/`, the example shop's
# beside its objects (#L3).  Code directories hold no pages.
DOCS: Path = identity.current().guide
ROOT_PAGE: Path = DOCS / "README.md"
GUIDE: Path = DOCS / CONTENTS

# A list item that is a link: its indent, title and target.
ITEM: re.Pattern[str] = re.compile(
    r"^(\s*)[*+-]\s+\[([^\]]*)\]\(\s*<?([^)\s>]*)>?\s*\)"
)

# mdBook's prefix or suffix chapter: a link alone on its line, not in
# the list (`T.d~8` #S7); its indent group is always empty.
AFFIX: re.Pattern[str] = re.compile(
    r"^()\[([^\]]*)\]\(\s*<?([^)\s>]*)>?\s*\)\s*$"
)

# An ATX heading's text.
HEADING: re.Pattern[str] = re.compile(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$")

# How many directories up a page's book is looked for.
BOOK_DEPTH: int = 4


@dataclass(slots=True)
class Chapter:
    """One chapter of a book, and the chapters nested under it.

    Attributes:
    * `title` (`str`):
      What the contents list calls it.
    * `path` (`Path`):
      Its file, resolved.
    * `children` (`list[Chapter]`):
      The chapters nested under it, in order.

    Constructor:
    * `Chapter(title, path)`
    """

    # Constructor arguments:
    title: str = field(init=True)
    path: Path = field(init=True)

    # Remaining attributes (alphabetized):
    children: list["Chapter"] = field(init=False, default_factory=list)


@dataclass(frozen=True, slots=True)
class Place:
    """Where a page is in its book.

    Attributes:
    * `contents` (`Path`):
      The book's `SUMMARY.md`.
    * `previous` (`Path | None`):
      The page before, in reading order, or `None`.
    * `following` (`Path | None`):
      The page after, or `None`.
    * `up` (`Path | None`):
      The chapter it is nested under, the contents page for a top
      chapter, or `None` for the contents page itself.

    Constructor:
    * `Place(contents, previous, following, up)`
    """

    # Constructor arguments:
    contents: Path = field(init=True)
    previous: Path | None = field(init=True)
    following: Path | None = field(init=True)
    up: Path | None = field(init=True)


def title(contents: Path) -> str:
    """Return a book's title: its contents' first heading.

    Arguments:
    * `contents` (`Path`):
      The book's `SUMMARY.md`.

    Returns:
    * (`str`): the heading as shown, or the directory's name.
    """
    # The first heading outside code.
    try:
        text: str = contents.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return contents.parent.name
    line: str
    language: str
    for _, line, language in prose_lines(text):
        match: re.Match[str] | None = HEADING.match(line)
        if match and not language:
            return heading_text(match[1]).strip()
    return contents.parent.name


def chapters(contents: Path) -> list[Chapter]:
    """Read a book's chapters from its `SUMMARY.md`.

    Arguments:
    * `contents` (`Path`):
      The book's `SUMMARY.md`.

    Returns:
    * (`list[Chapter]`): the top chapters, each with the ones nested
      under it, mdBook's prefix and suffix chapters (links alone on
      their lines) at the top too; links to the web, to anchors
      alone, and to files that do not exist are left out.
    """
    # Each item goes under the nearest item before it that is less
    # indented.
    try:
        text: str = contents.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    top: list[Chapter] = []
    open_items: list[tuple[int, Chapter]] = []
    line: str
    language: str
    for _, line, language in prose_lines(text):
        match: re.Match[str] | None = ITEM.match(line) or AFFIX.match(line)
        if language or not match:
            continue
        name: str = match[3].partition("#")[0]
        if not name or SCHEME.match(name):
            continue
        path: Path = (contents.parent / name).resolve()
        if not path.is_file():
            continue
        indent: int = len(match[1].expandtabs(4))
        chapter: Chapter = Chapter(heading_text(match[2]).strip(), path)
        while open_items and open_items[-1][0] >= indent:
            open_items.pop()
        (open_items[-1][1].children if open_items else top).append(chapter)
        open_items.append((indent, chapter))
    return top


def reading_order(contents: Path) -> list[tuple[Path, Path | None]]:
    """Return a book's pages in reading order, each with its [Up].

    Arguments:
    * `contents` (`Path`):
      The book's `SUMMARY.md`.

    Returns:
    * (`list[tuple[Path, Path | None]]`): the contents page (up
      `None`), then each chapter, depth first, with the page it is
      nested under.
    """
    # Depth first, each chapter before the ones nested under it.
    home: Path = contents.resolve()
    order: list[tuple[Path, Path | None]] = [(home, None)]
    pending: list[tuple[Chapter, Path]] = [
        (chapter, home) for chapter in reversed(chapters(contents))
    ]
    while pending:
        chapter: Chapter
        up: Path
        chapter, up = pending.pop()
        order.append((chapter.path, up))
        pending.extend(
            (child, chapter.path) for child in reversed(chapter.children)
        )
    return order


def book_of(page: Path) -> Path | None:
    """Return the `SUMMARY.md` of the book a page is in.

    Arguments:
    * `page` (`Path`):
      The page.

    Returns:
    * (`Path | None`): the nearest `SUMMARY.md` at or above the
      page's directory (up to `BOOK_DEPTH` levels) that is the page
      or lists it, or `None`.
    """
    # A page in an inner book belongs to that book.
    resolved: Path = page.resolve()
    directory: Path = resolved.parent
    _level: int
    for _level in range(BOOK_DEPTH):
        contents: Path = directory / CONTENTS
        if contents.is_file() and (
            resolved == contents
            or any(path == resolved for path, _ in reading_order(contents))
        ):
            return contents
        if directory.parent == directory:
            break
        directory = directory.parent
    return None


def place(page: Path) -> Place | None:
    """Return where a page is in its book.

    Arguments:
    * `page` (`Path`):
      The page.

    Returns:
    * (`Place | None`): its neighbours, or `None` when it is in no
      book.
    """
    # Its neighbours in reading order.
    contents: Path | None = book_of(page)
    if contents is None:
        return None
    order: list[tuple[Path, Path | None]] = reading_order(contents)
    paths: list[Path] = [path for path, _ in order]
    index: int = paths.index(page.resolve())
    return Place(
        contents.resolve(),
        paths[index - 1] if index > 0 else None,
        paths[index + 1] if index + 1 < len(paths) else None,
        order[index][1],
    )


# Class `PageRoots`:
@dataclass(frozen=True, slots=True)
class PageRoots:
    """Where the root page, the Guide and the library's pages are.

    Constructor:
    * `PageRoots(root_page, documents, library)`

    Attributes:
    * `root_page` (`Path`): The root node's page.
    * `documents` (`Path`): The Guide's directory.
    * `library` (`Path`): The directory holding the library's pages,
      the example shop.
    """

    # Constructor arguments:
    root_page: Path = field(init=True)
    documents: Path = field(init=True)
    library: Path = field(init=True)


# Function `package_roots()`:
def package_roots() -> PageRoots:
    """Return where the package's pages are, read when asked (tests
    move `books.DOCS`).

    Returns:
    * (`PageRoots`): The Guide's front page, the Guide, and the
      example shop.
    """
    return PageRoots(ROOT_PAGE, DOCS, identity.current().library.parent)
