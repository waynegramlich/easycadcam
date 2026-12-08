"""Catalogs' pages in `catxtract` windows (`T.c~6.3` #68, #600):
[Open Pages] in a catalog's panel, `--pages CATALOG` at the start,
and every one closed, its page saved, when the program ends.  The
application's (`ScraftcamApplication.panel_made()`, `closing()`).
"""

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from overlay_tree_gui.gui.views import Panel
from overlay_tree_gui.gui.window import Window
from overlay_tree_gui.packages import require

from ..shops import CATALOG_PAGES

# Only for its type: imported when a catalog is opened (#68), since it
# fetches the PDF packages.
if TYPE_CHECKING:
    from ..catalog.catxtract import App as Pages

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtWidgets import QTreeWidgetItem  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order


# The `catxtract` windows open, by their `catalog.toml`: one each, in
# a window of its own, as a page needs all the screen it can get
# (`T.c~6.3` #68).
CATALOG_WINDOWS: dict[str, "Pages"] = {}


# Class `CatalogPanel`:
class CatalogPanel:
    """`--pages CATALOG`: the first panel opens a catalog's pages (#600).

    Attributes:
    * `catalog` (`Path`): The catalog's `catalog.toml`.
    """

    def __init__(self, catalog: Path) -> None:
        """Remember the catalog.

        Arguments:
        * `catalog` (`Path`): Its `catalog.toml`.
        """
        self.catalog: Path = catalog

    def open(self, top: Window) -> int | None:
        """Select the catalog in the tree, and press [Open Pages].

        Arguments:
        * `top` (`Window`): The window.

        Returns:
        * (`int | None`): 1 when the shop has no such catalog, else
          `None`.
        """
        item: QTreeWidgetItem | None = top.tree.item_at_path(
            self.catalog.resolve()
        )
        if item is None:
            print(f"No catalog {self.catalog} in the shop", file=sys.stderr)
            return 1
        top.select_item(item)
        open_pages(top, top.panels[top.current])
        return None

    def finish(self) -> None:
        """Nothing to finish: the pages are saved as they close."""


# Function `index_start()`:
def index_start(item: dict[str, object]) -> int:
    """Return the PDF page a catalog's index starts on (#63, #66).

    Arguments:
    * `item` (`dict[str, object]`): The catalog, as read.

    Returns:
    * (`int`): Its first index page plus `page_offset`, counting
      from 1; 0 when it has no index pages.
    """
    ranges: object = item.get("index_pages")
    if not isinstance(ranges, list) or not ranges:
        return 0
    first: object = ranges[0]
    page: object = first[0] if isinstance(first, list) else first
    offset: object = item.get("page_offset", 0)
    if not isinstance(page, int) or not isinstance(offset, int):
        return 0
    return page + offset


# Function `close_catalogs()`:
def close_catalogs() -> None:
    """Close every `catxtract` window, each saving its page (#68)."""
    pages: Pages
    for pages in list(CATALOG_WINDOWS.values()):
        pages.close()
    CATALOG_WINDOWS.clear()


# Function `open_pages()`:
def open_pages(top: Window, panel: Panel) -> None:
    """Open a panel's catalog in `catxtract` ([Open Pages], #68).

    In the panel's [Pages] tab (#600), at its first index page
    (else where `catxtract` starts); one already open is shown.

    Arguments:
    * `top` (`Window`): The window.
    * `panel` (`Panel`): The panel whose button was pressed.
    """
    # The catalog, and its PDF in `pages/`.
    if panel.node is None or panel.item.get("kind") != "catalog":
        return
    path: Path = panel.node.path
    found: Pages | None = CATALOG_WINDOWS.get(str(path))
    if found is not None and not found.closed:
        panel.show_pages(found)
        return
    item: dict[str, object] = panel.item
    pages: Path = path.parent / CATALOG_PAGES
    pdf: Path = pages / str(item.get("pdf", ""))
    if not pdf.is_file():
        top.model.say(
            f"{pdf} is missing: put the PDF, or a link to it, there",
            problem=True,
        )
        return

    # Imported here: it fetches the PDF packages on first use.
    # pylint: disable-next=import-outside-toplevel
    from ..catalog.catxtract import App as Opened

    opened: Pages = Opened(pdf, pages)
    opened.setWindowTitle(f"catxtract: {item.get('name', path.parent)}")
    start: int = index_start(item)
    if 1 <= start <= len(opened.doc):
        opened.page_no = start - 1
        opened.show_page()
    CATALOG_WINDOWS[str(path)] = opened
    panel.show_pages(opened)
