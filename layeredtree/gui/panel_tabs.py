"""A panel's inner tabs ([Fields], [Diagram], [Page], ...) as one-open
mode tabs (`T.ge~4` #q76, `R.ldr` Tabs): the same look and clicks as
a drawing editor's tabs, over a stack of pages.

`PanelTabs` keeps the calls of Qt's `QTabWidget` that the panels use
(`addTab()`, `insertTab()`, `removeTab()`, `indexOf()`, `widget()`,
`count()`, `tabText()`, `setTabVisible()`, `isTabVisible()`,
`currentIndex()`, `currentWidget()`, `setCurrentIndex()`,
`setCurrentWidget()`, `currentChanged`), so that the panels and their
tests stay as they were; its row of tabs is `row`.
"""

from ..packages import require
from ..tab_policy import TabPolicyError

require("PySide6")

# PySide6 only after `require()` puts it on the path.
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import Signal  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .mode_tabs import ModeTabs  # noqa: E402

# pylint: enable=wrong-import-position,wrong-import-order


# Class `PanelTabs`:
# Qt's own method names (`addTab()`, ...), kept so that the panels'
# calls stay as they were.
# pylint: disable=invalid-name,too-many-public-methods
class PanelTabs(QWidget):
    """Pages under a row of one-open tabs, the visible pages' labels.

    Attributes:
    * `pages` (`list[QWidget]`): The pages, in order.
    * `labels` (`list[str]`): Their tabs' labels.
    * `visible` (`list[bool]`): Whether each has a tab.
    * `stack` (`QStackedWidget`): The pages, the current one shown.
    * `row` (`ModeTabs | None`): The tabs of the visible pages; `None`
      while none is visible.
    * `column` (`QVBoxLayout`): The row over the stack.
    """

    # Qt's signal, as `QTabWidget`'s: the current page's index.
    currentChanged: Signal = Signal(int)

    def __init__(self) -> None:
        """Make the tabs, empty."""
        super().__init__()
        self.pages: list[QWidget] = []
        self.labels: list[str] = []
        self.visible: list[bool] = []
        self.stack: QStackedWidget = QStackedWidget()
        self.row: ModeTabs | None = None
        self.column: QVBoxLayout = QVBoxLayout(self)
        self.column.setContentsMargins(0, 0, 0, 0)
        self.column.setSpacing(0)
        self.column.addWidget(self.stack, 1)

    # Method `PanelTabs.addTab()`:
    def addTab(self, page: QWidget, label: str) -> int:
        """Add a page at the end, with its tab.

        Arguments:
        * `page` (`QWidget`): The page.
        * `label` (`str`): Its tab's label.

        Returns:
        * (`int`): Its index.
        """
        return self.insertTab(len(self.pages), page, label)

    # Method `PanelTabs.insertTab()`:
    def insertTab(self, index: int, page: QWidget, label: str) -> int:
        """Insert a page, with its tab; the first page becomes current.

        Arguments:
        * `index` (`int`): Where.
        * `page` (`QWidget`): The page.
        * `label` (`str`): Its tab's label.

        Returns:
        * (`int`): Its index.
        """
        index = min(max(index, 0), len(self.pages))
        current: QWidget | None = self.currentWidget()
        self.pages.insert(index, page)
        self.labels.insert(index, label)
        self.visible.insert(index, True)
        # The first page added is shown: `QStackedWidget` does so.
        self.stack.addWidget(page)
        self.redraw()
        if current is None:
            self.currentChanged.emit(index)
        return index

    # Method `PanelTabs.removeTab()`:
    def removeTab(self, index: int) -> None:
        """Remove a page's tab and take the page out (not deleted); the
        current one removed, a neighbour becomes current.

        Arguments:
        * `index` (`int`): The page's index; out of range does
          nothing.
        """
        if not 0 <= index < len(self.pages):
            return
        was: QWidget | None = self.currentWidget()
        page: QWidget = self.pages.pop(index)
        self.labels.pop(index)
        self.visible.pop(index)
        self.stack.removeWidget(page)
        if page is was and self.pages:
            self.show_page(self.next_visible(min(index, len(self.pages) - 1)))
        self.redraw()

    # Method `PanelTabs.next_visible()`:
    def next_visible(self, index: int) -> int:
        """Return a visible page's index near one, else the index.

        Arguments:
        * `index` (`int`): The index.

        Returns:
        * (`int`): The first visible from it on, else before it.
        """
        order: list[int] = list(range(index, len(self.pages))) + list(
            range(index - 1, -1, -1)
        )
        return next((at for at in order if self.visible[at]), index)

    # Method `PanelTabs.indexOf()`:
    def indexOf(self, page: QWidget | None) -> int:
        """Return a page's index, -1 for none.

        Arguments:
        * `page` (`QWidget | None`): The page.

        Returns:
        * (`int`): Its index.
        """
        for index, held in enumerate(self.pages):
            if held is page:
                return index
        return -1

    # Method `PanelTabs.widget()`:
    def widget(self, index: int) -> QWidget | None:
        """Return the page at an index, `None` out of range.

        Arguments:
        * `index` (`int`): The index.

        Returns:
        * (`QWidget | None`): The page.
        """
        return self.pages[index] if 0 <= index < len(self.pages) else None

    # Method `PanelTabs.count()`:
    def count(self) -> int:
        """Return how many pages there are.

        Returns:
        * (`int`): The count.
        """
        return len(self.pages)

    # Method `PanelTabs.tabText()`:
    def tabText(self, index: int) -> str:
        """Return a page's tab's label, "" out of range.

        Arguments:
        * `index` (`int`): The index.

        Returns:
        * (`str`): The label.
        """
        return self.labels[index] if 0 <= index < len(self.pages) else ""

    # Method `PanelTabs.setTabVisible()`:
    def setTabVisible(self, index: int, shown: bool) -> None:
        """Give a page a tab, or take it away; the current one's taken
        away, a visible page becomes current (as `QTabWidget`).

        Arguments:
        * `index` (`int`): The index.
        * `shown` (`bool`): Whether it has a tab.
        """
        if 0 <= index < len(self.pages) and self.visible[index] != shown:
            self.visible[index] = shown
            if not shown and index == self.currentIndex():
                handed: int = self.next_visible(index)
                if handed != index:
                    self.show_page(handed)
            self.redraw()

    # Method `PanelTabs.isTabVisible()`:
    def isTabVisible(self, index: int) -> bool:
        """Return whether a page has a tab.

        Arguments:
        * `index` (`int`): The index.

        Returns:
        * (`bool`): Whether it has.
        """
        return 0 <= index < len(self.pages) and self.visible[index]

    # Method `PanelTabs.currentIndex()`:
    def currentIndex(self) -> int:
        """Return the current page's index, -1 for none.

        Returns:
        * (`int`): The index.
        """
        return self.indexOf(self.currentWidget())

    # Method `PanelTabs.currentWidget()`:
    def currentWidget(self) -> QWidget | None:
        """Return the current page, `None` for none.

        Returns:
        * (`QWidget | None`): The page.
        """
        return self.stack.currentWidget() if self.pages else None

    # Method `PanelTabs.setCurrentIndex()`:
    def setCurrentIndex(self, index: int) -> None:
        """Make a page current, its tab open.

        Arguments:
        * `index` (`int`): The index; out of range does nothing.
        """
        if 0 <= index < len(self.pages) and index != self.currentIndex():
            self.show_page(index)
            self.redraw()

    # Method `PanelTabs.setCurrentWidget()`:
    def setCurrentWidget(self, page: QWidget) -> None:
        """Make a page current, its tab open.

        Arguments:
        * `page` (`QWidget`): The page.
        """
        self.setCurrentIndex(self.indexOf(page))

    # Method `PanelTabs.show_page()`:
    def show_page(self, index: int) -> None:
        """Show a page and say so (`currentChanged`).

        Arguments:
        * `index` (`int`): The index.
        """
        self.stack.setCurrentWidget(self.pages[index])
        self.currentChanged.emit(index)

    # Method `PanelTabs.redraw()`:
    def redraw(self) -> None:
        """Draw the row afresh: a tab per visible page, the current
        one's open."""
        old: ModeTabs | None = self.row
        if old is not None:
            self.column.removeWidget(old)
            old.hide()
            old.deleteLater()
        self.row = None
        names: list[str] = [
            label
            for label, shown in zip(self.labels, self.visible, strict=True)
            if shown
        ]
        if not names:
            return
        self.row = ModeTabs(list(dict.fromkeys(names)))
        self.row.on_change = self.tab_clicked
        self.row.on_move = self.tabs_moved
        current: int = self.currentIndex()
        if current >= 0 and self.visible[current]:
            self.row.policy.click_quietly(
                self.row.strip, self.row.strip.place(self.labels[current])
            )
            self.row.redraw()
        self.column.insertWidget(0, self.row)

    # Method `PanelTabs.tab_clicked()`:
    def tab_clicked(self, label: str) -> None:
        """A tab is clicked: its page becomes current.

        Arguments:
        * `label` (`str`): Its label.
        """
        index: int = next(
            at
            for at, (held, shown) in enumerate(
                zip(self.labels, self.visible, strict=True)
            )
            if held == label and shown
        )
        # Never the current one: the open tab's click is refused.
        self.show_page(index)

    # Method `PanelTabs.tabs_moved()`:
    def tabs_moved(self) -> None:
        """Tabs were dragged: the visible pages take the row's order,
        in the places the visible pages held."""
        if self.row is None:
            return
        order: list[str] = self.row.strip.names
        places: list[int] = [
            at for at, shown in enumerate(self.visible) if shown
        ]

        # Function `rank()`:
        def rank(at: int) -> int:
            """Return a visible page's place in the row."""
            return order.index(self.labels[at])

        moved: list[int] = sorted(places, key=rank)
        pages: list[QWidget] = list(self.pages)
        labels: list[str] = list(self.labels)
        place: int
        source: int
        for place, source in zip(places, moved, strict=True):
            self.pages[place] = pages[source]
            self.labels[place] = labels[source]

    # Method `PanelTabs.click_label()`:
    def click_label(self, label: str) -> str:
        """Click a visible tab by its label, as a user does.

        Arguments:
        * `label` (`str`): The label.

        Returns:
        * (`str`): Why it is refused, "" when it is not.

        Raises:
        * `TabPolicyError`: when no visible tab has that label.
        """
        if self.row is None:
            raise TabPolicyError(f"No tab named {label!r}.")
        return self.row.click_name(label)
