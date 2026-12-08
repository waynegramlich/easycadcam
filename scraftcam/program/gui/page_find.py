"""Searching the pages from the GUI (`T.d~8` #S4, #e01).

One field above the tree takes a glob (`page_search.Glob`).  Each
node with hits shows how many after its label; a closed node also
shows those of the nodes under it (`+N`).  A page shared by several
nodes (a template's, shown for each of its tools) is counted at the
first of them only.  The page shown is searched as shown, its hits
marked; [Next Hit] steps through them, then on to the next node with
hits in tree order, wrapping at the end.  Notes are searched too:
a note's hits count for its page's node (#S5, #e14.1).
"""

from dataclasses import dataclass, field
from pathlib import Path

from overlay_tree_gui.packages import require
from overlay_tree_gui.page_search import Glob, page_hits

from .tree import DOCUMENT, Node
from .views import own_page

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QObject, Qt, QTimer  # noqa: E402
from PySide6.QtWidgets import QLabel, QLineEdit  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order

# The colour of a hit's mark.
HIT_COLOR: str = "#ffe066"


# Function `search_page()`:
def search_page(node: Node) -> Path | None:
    """Return the page a node shows, to be searched.

    Arguments:
    * `node` (`Node`): The node.

    Returns:
    * (`Path | None`): A page (`.md`) node itself, else its page;
      `None` when it has none.
    """
    if node.kind == DOCUMENT:
        return node.path if node.path.suffix == ".md" else None
    return own_page(node)


# Function `descendants()`:
def descendants(node: Node) -> list[Node]:
    """Return the nodes under a node, all the way down.

    Arguments:
    * `node` (`Node`): The node.

    Returns:
    * (`list[Node]`): Its children, theirs, and so on.
    """
    found: list[Node] = []
    child: Node
    for child in node.children:
        found.append(child)
        found.extend(descendants(child))
    return found


# Class `Found`:
@dataclass(slots=True)
class Found:
    """What a search found, node by node, in tree order.

    Attributes:
    * `glob` (`Glob`):
      The search.
    * `counts` (`dict[str, int]`):
      Each node's hits, by its path (only nodes with hits).
    * `order` (`list[str]`):
      The paths of the nodes with hits, in tree order.

    Constructor:
    * `Found(glob)`
    """

    # Constructor arguments:
    glob: Glob = field(init=True)

    # Remaining attributes (alphabetized):
    counts: dict[str, int] = field(init=False, default_factory=dict)
    order: list[str] = field(init=False, default_factory=list)

    def scan(
        self, nodes: list[Node], noted: dict[Path, int] | None = None
    ) -> None:
        """Count the hits of each node's page, each page once, with
        those in the notes on it (#S5, #e14.1).

        Arguments:
        * `nodes` (`list[Node]`): The nodes, in tree order.
        * `noted` (`dict[Path, int] | None`): The hits in the notes,
          by their pages, resolved (`None` for none).
        """
        self.counts = {}
        self.order = []
        seen: set[Path] = set()
        node: Node
        for node in nodes:
            page: Path | None = search_page(node)
            if page is None or page.resolve() in seen:
                continue
            seen.add(page.resolve())
            hits: int = len(page_hits(self.glob, page)) + (
                {} if noted is None else noted
            ).get(page.resolve(), 0)
            if hits:
                key: str = str(node.path)
                self.counts[key] = hits
                self.order.append(key)

    def after(self, path: str) -> str:
        """Return the next node with hits after one, wrapping.

        Arguments:
        * `path` (`str`): A node's path ("" for before the first).

        Returns:
        * (`str`): The next one's path; "" when none has hits.
        """
        if not self.order:
            return ""
        if path in self.order:
            index: int = self.order.index(path)
            return self.order[(index + 1) % len(self.order)]
        return self.order[0]

    def step(self, path: str, step: int) -> str:
        """Return the node with hits after (or before) one, wrapping.

        Arguments:
        * `path` (`str`): A node's path ("" for outside the order).
        * `step` (`int`): 1 for after, -1 for before.

        Returns:
        * (`str`): Its path; "" when none has hits.
        """
        if step > 0:
            return self.after(path)
        if not self.order:
            return ""
        if path in self.order:
            index: int = self.order.index(path)
            return self.order[(index - 1) % len(self.order)]
        return self.order[-1]

    def total(self) -> int:
        """Return how many hits there are in all.

        Returns:
        * (`int`): The sum of the counts.
        """
        return sum(self.counts.values())


# Function `count_text()`:
def count_text(own: int, below: int) -> str:
    """Return what follows a node's label: its hits, and those under it
    when it is closed.

    Arguments:
    * `own` (`int`): Its own page's hits.
    * `below` (`int`): The hits under it, when closed (else 0).

    Returns:
    * (`str`): `"  (3)"`, `"  (3 +5)"`, `"  (+5)"`, or "".
    """
    if not own and not below:
        return ""
    parts: list[str] = []
    if own:
        parts.append(str(own))
    if below:
        parts.append(f"+{below}")
    return f"  ({' '.join(parts)})"


# Function `next_span()`:
def next_span(
    spans: list[tuple[int, int]], position: int
) -> tuple[int, int] | None:
    """Return the first hit that starts after a position.

    Arguments:
    * `spans` (`list[tuple[int, int]]`): The hits, in order.
    * `position` (`int`): Where the last one shown starts (-1 for
      none yet).

    Returns:
    * (`tuple[int, int] | None`): The hit; `None` past the last.
    """
    return next((span for span in spans if span[0] > position), None)


# Class `SearchRow`:
class SearchRow:  # pylint: disable=too-few-public-methods
    """The search's widgets and what it found, above a window's tree.

    Attributes:
    * `field` (`QLineEdit`):
      Where the glob is typed.
    * `count` (`QLabel`):
      How many hits, in how many pages.
    * `timer` (`QTimer`):
      The pause after typing, before the pages are searched.
    * `found` (`Found | None`):
      What the last search found; `None` with no search.
    * `hidden` (`QLabel`):
      The hits in nodes a filter hides, each filter a link that
      unticks it (`T.d~8` #j13); empty without any.
    """

    def __init__(self, parent: QObject) -> None:
        """Make the widgets.

        Arguments:
        * `parent` (`QObject`): The window, the timer's parent.
        """
        self.field: QLineEdit = QLineEdit()
        self.field.setObjectName("pageSearch")  # In recordings (#e82).
        self.count: QLabel = QLabel()
        self.timer: QTimer = QTimer(parent)
        self.found: Found | None = None
        self.hidden: QLabel = QLabel()
        self.hidden.setTextFormat(Qt.TextFormat.RichText)
        self.hidden.setWordWrap(True)
        self.hidden.hide()


# Function `prev_span()`:
def prev_span(
    spans: list[tuple[int, int]], position: int
) -> tuple[int, int] | None:
    """Return the last hit that starts before a position.

    Arguments:
    * `spans` (`list[tuple[int, int]]`): The hits, in order.
    * `position` (`int`): Where the hit shown starts (the text's
      length for none yet).

    Returns:
    * (`tuple[int, int] | None`): The hit; `None` before the first.
    """
    return next((span for span in reversed(spans) if span[0] < position), None)
