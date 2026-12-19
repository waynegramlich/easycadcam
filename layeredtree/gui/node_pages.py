"""A tree node's page: what its document icon shows, and the page
its [Page] tab shows (`T.d~8` #c61, #L3, #L6).  No Qt here.
"""

from pathlib import Path

from .. import application, identity
from ..page_states import PageState, plain_page_state
from ..schema import Section, front_page, package_top, section_page
from .tree import (
    BOOK,
    DESIGNS_PATH,
    DIRECTORY,
    DOCUMENT,
    LAYERS_PATH,
    TREE_PATH,
    VIEWS_PATH,
    Node,
)

# The top sections, by their nodes' paths (`T.ge~4` #s22).
SECTIONS: dict[Path, Section] = {
    VIEWS_PATH: Section.VIEWS,
    LAYERS_PATH: Section.LAYERS,
    TREE_PATH: Section.TREE,
    DESIGNS_PATH: Section.DESIGNS,
}


# Function `guides()`:
def guides() -> list[Path]:
    """Return the shipped pages layers, which may name the top
    sections' pages, the one that wins first (`T.ge~4` #s24).

    Returns:
    * (`list[Path]`): Their directories, in the identity's order (the
      application's before the base's).
    """
    return [
        shipped.path
        for shipped in identity.current().shipped
        if not application.shipped_notes_source(shipped)
    ]


# Function `section_about()`:
def section_about(path: Path, *, given: bool = False) -> str:
    """Return what a top section's tooltip adds: whose page it shows
    (`T.ge~4` #s22, "No surprises").

    Arguments:
    * `path` (`Path`): The node's path.
    * `given` (`bool`): True when the node has a page given (Views'),
      which wins.

    Returns:
    * (`str`): "Its page: LAYER's PAGE."; "" when it is no section,
      its page is given, or it has no page.
    """
    section: Section | None = SECTIONS.get(path)
    if section is None or given:
        return ""
    page: Path | None = section_page(section, guides())
    if page is None:
        return ""
    shipped: identity.Shipped
    for shipped in identity.current().shipped:
        if page.is_relative_to(shipped.path):
            relative: str = page.relative_to(shipped.path).as_posix()
            return f"Its page: {shipped.name}'s {relative}."

    # A package's front page, above its guide (#u76).
    guide: Path
    for guide in guides():
        top: Path = package_top(guide)
        if page.resolve().is_relative_to(top):
            relative = page.resolve().relative_to(top).as_posix()
            return f"Its page: {top.name}'s {relative}."
    return ""


# Function `node_state()`:
def node_state(node: Node) -> PageState | None:
    """Return what a node's document icon shows (`T.d~8` #c61, #L6):
    the application's state for its node (a shop node's page); else
    the page it is given (the root, Shops, Views); for a top section,
    else the page a guide names (`T.ge~4` #s22), or none; the page a
    directory's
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

    # A top section with no page given: the page a guide names, else
    # none (#q47).
    section: Section | None = SECTIONS.get(node.path)
    if section is not None and node.page is None:
        named: Path | None = section_page(section, guides())
        return None if named is None else plain_page_state(named)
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
