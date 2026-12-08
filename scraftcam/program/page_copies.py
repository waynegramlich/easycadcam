"""Where the pages shown are read from (`T.d~8` #h51).

The pages are always the package's own: the Guide's front page is the
root's page, and the example shop's pages are the library's.  The
user's copies of them (`~/scraftcam/README.md`, `docs/`, `library/`)
are gone with the layers; `~/scraftcam/` keeps the user's shops and
notes (`copies_home()`).
"""

from dataclasses import dataclass, field
from pathlib import Path

from overlay_tree_gui import books, identity

from .doc_pages import SHIPPED_SHOP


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
    return PageRoots(books.ROOT_PAGE, books.DOCS, SHIPPED_SHOP)


# Function `copies_home()`:
def copies_home(settings: Path) -> Path:
    """Return the user's `~/scraftcam/`, where their shops and notes
    are.

    Arguments:
    * `settings` (`Path`): The settings file, `HOME/.scraftcam/
      settings.toml` (a test's home is a scratch directory).

    Returns:
    * (`Path`): `HOME/scraftcam`.
    """
    return settings.parent.parent / identity.current().name
