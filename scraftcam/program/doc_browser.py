"""A page's HTML copy, opened in the user's own browser (`T.d~8`
#D13, #c78).

Every page has its `.html` beside it (`docs_html`).  A browser that
can not open hidden directories (snap Firefox, #c78) can not open one
under `~/.scraftcam/` or an installed package in `~/.local/`, so a
page whose path is hidden is opened from a copy: every `.html` and
`.svg` of its tree (`docs/`, or its shop) copied, at the same
relative places, into `VISIBLE`, so that its links and drawings
still work there.  A page whose path is not hidden is opened where
it is.

No Qt here.
"""

import shutil
from pathlib import Path

from overlay_tree_gui import identity

from .shops import SHOP_FILE

# Where pages from hidden directories are copied, for the browser:
# under `~/NAME/`, one of the two directories the application may use
# (with `~/.NAME/`, #c95).
VISIBLE: Path = identity.current().user_directory() / "pages"

# The files a page needs in a browser.
SUFFIXES: tuple[str, ...] = (".html", ".svg")


def html_of(page: Path) -> Path:
    """Return a page's HTML copy (which may not exist).

    Arguments:
    * `page` (`Path`):
      The `.md` page.

    Returns:
    * (`Path`): the `.html` beside it.
    """
    return page.with_suffix(".html")


def is_hidden(path: Path) -> bool:
    """Return whether a path goes through a hidden directory.

    Arguments:
    * `path` (`Path`):
      A file.

    Returns:
    * (`bool`): True when any part of it starts with `.`.
    """
    return any(
        part.startswith(".") and part not in (".", "..")
        for part in path.resolve().parts
    )


def tree_of(page: Path, docs: Path) -> Path:
    """Return the tree a page's links stay inside: `docs/`, its shop,
    or its own directory.

    Arguments:
    * `page` (`Path`):
      The page.
    * `docs` (`Path`):
      The package's `docs/`.

    Returns:
    * (`Path`): the tree's top directory.
    """
    where: Path = page.resolve()
    if where.is_relative_to(docs.resolve()):
        return docs.resolve()
    parent: Path
    for parent in where.parents:
        if (parent / SHOP_FILE).is_file():
            return parent
    return where.parent


def browser_problem(page: Path) -> str:
    """Return why a page can not be opened in a browser.

    Arguments:
    * `page` (`Path`):
      The `.md` page.

    Returns:
    * (`str`): why not, or "" when it can be.
    """
    if not html_of(page).is_file():
        return "Its HTML copy is not made yet"
    return ""


def browser_file(
    page: Path, docs: Path, *, visible: Path | None = None
) -> Path:
    """Return the `.html` a browser opens for a page, copying its tree
    into `visible` first when its path is hidden.

    Arguments:
    * `page` (`Path`):
      The `.md` page.
    * `docs` (`Path`):
      The package's `docs/`.
    * `visible` (`Path | None`):
      Where hidden trees are copied; `None` for `VISIBLE`.

    Returns:
    * (`Path`): the `.html` to open.

    Raises:
    * `OSError`: If the copy can not be made.
    """
    html: Path = html_of(page).resolve()
    if not is_hidden(html):
        return html

    # Every page and drawing of its tree, at the same places.
    top: Path = tree_of(page, docs)
    place: Path = (VISIBLE if visible is None else visible) / top.name
    found: Path
    for found in top.rglob("*"):
        relative: Path = found.relative_to(top)
        if found.suffix in SUFFIXES and found.is_file():
            if any(part.startswith(".") for part in relative.parts):
                continue
            copy: Path = place / relative
            copy.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(found, copy)
    return place / html.relative_to(top)
