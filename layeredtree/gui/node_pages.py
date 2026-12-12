"""A tree node's page: what its document icon shows, and the page
its [Page] tab shows (`T.d~8` #c61, #L3, #L6).  No Qt here.
"""

from pathlib import Path

from .. import application
from ..page_states import PageState, plain_page_state
from ..schema import front_page
from .tree import BOOK, DIRECTORY, DOCUMENT, Node


# Function `node_state()`:
def node_state(node: Node) -> PageState | None:
    """Return what a node's document icon shows (`T.d~8` #c61, #L6):
    the application's state for its node (a shop node's page); else
    the page it is given (the root, Shops), the page a directory's
    schema names (`front_page()`), its `README.md`, or a document
    itself.

    Arguments:
    * `node` (`Node`): The item.

    Returns:
    * (`PageState | None`): its state; `None` when it has no page
      (a design, a book).
    """
    state: PageState | None = application.current().page_state(node.path)
    if state is not None:
        return state
    page: Path | None = node.page
    if page is None and node.kind == DIRECTORY:
        page = front_page(node.path) or node.path / "README.md"
    if page is None and node.kind == DOCUMENT:
        page = node.path
    return None if page is None else plain_page_state(page)


# Function `own_page()`:
def own_page(node: Node) -> Path | None:
    """Return a node's page for its [Page] tab, when it is written
    (`T.d~8` #L3, #L6): what `node_state()` names.

    Arguments:
    * `node` (`Node`): The item.

    Returns:
    * (`Path | None`): The page; `None` for a document (it shows
      itself), or when the page is not there.
    """
    if node.kind in (DOCUMENT, BOOK):
        return None
    state: PageState | None = node_state(node)
    if state is None or not state.page.is_file():
        return None
    return state.page
