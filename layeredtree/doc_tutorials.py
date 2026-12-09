"""Tutorials made known to readers (`T.d~8` #c52, #c75, #c76).

A tutorial is a recording read as a page (`NAME.steps.md`).  Its
closing `<!-- recording ... -->` comment (TOML) may name the kinds
it teaches, `kinds = ["drill"]` (#c88a).  From that:

* Each tutorial page gets a box at its top, between `START` and
  `END`, saying that the GUI plays it step by step (every reader
  sees it: GitHub, a browser, PyPI).
* Each kind's page lists the tutorials that teach it (`doc_pages`),
  and tables of contents mark tutorials (`doc_contents`).

[▶ Play] in the GUI plays one in a new tab beside its page
(`gui/doc_viewer.PlayButton`, #D12).  No Qt here.
"""

import re
import tomllib
from pathlib import Path

from . import identity
from .dir_order import pages
from .doc_contents import after_title, replaced

# The application's name, in what this module writes or shows.
APP: str = identity.current().name

# A tutorial's name ends so.
SUFFIX: str = ".steps.md"

# The box's comments and its words.
START: str = "<!-- Tutorial box starts here. -->"
END: str = "<!-- Tutorial box ends here. -->"
BOX: str = (
    f"> **A tutorial.**  The *{APP}* GUI plays it step by step: "
    "open this page there and press [▶ Play]."
)

# The closing comment of a recording.
RECORDING: re.Pattern[str] = re.compile(r"<!-- recording\n(.*?)-->", re.DOTALL)


def is_tutorial(path: Path) -> bool:
    """Tell whether a page is a tutorial.

    Arguments:
    * `path` (`Path`):
      The page.

    Returns:
    * (`bool`): True for `NAME.steps.md`.
    """
    return path.name.endswith(SUFFIX)


def declared_kinds(text: str) -> list[str]:
    """Return the kinds a tutorial says it teaches (#c88a).

    Arguments:
    * `text` (`str`):
      The tutorial's text.

    Returns:
    * (`list[str]`): its last recording comment's `kinds`; none when
      it has none or it does not read.
    """
    found: list[str] = RECORDING.findall(text)
    if not found:
        return []
    try:
        table: dict[str, object] = tomllib.loads(found[-1])
    except tomllib.TOMLDecodeError:
        return []
    kinds: object = table.get("kinds", [])
    if not isinstance(kinds, list):
        return []
    return [kind for kind in kinds if isinstance(kind, str)]


def by_kind(top: Path) -> dict[str, list[Path]]:
    """Return the tutorials under a directory, by the kinds they teach.

    Arguments:
    * `top` (`Path`):
      The directory (the package, `T.d~8` #L4).

    Returns:
    * (`dict[str, list[Path]]`): each kind's tutorials, sorted.
    """
    found: dict[str, list[Path]] = {}
    page: Path
    for page in pages(top, f"*{SUFFIX}"):
        kind: str
        for kind in declared_kinds(page.read_text(encoding="utf-8")):
            found.setdefault(kind, []).append(page)
    return found


def with_box(text: str) -> str:
    """Return a tutorial's text with its box, after its title.

    Arguments:
    * `text` (`str`):
      The tutorial.

    Returns:
    * (`str`): the box made again where its comments are, else put
      just after the title (or at the top).
    """
    # In place, or after the title.
    block: list[str] = [START, BOX, END]
    made: str | None = replaced(text, block)
    return after_title(text, block) if made is None else made
