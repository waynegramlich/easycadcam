"""A layout that lines its widgets up left to right, wrapping onto
more lines when they do not fit (`T.g~6` #b62), as Qt's own "Flow
Layout" example does.

Used for the outline editor's rows of buttons, so that a narrow
panel shows them on two or three lines instead of insisting on the
width of one.
"""

from ..overrides import override
from ..packages import require

# `PySide6` is put on `sys.path` before it is imported.
require("PySide6")
# pylint: disable=wrong-import-position,wrong-import-order
from PySide6.QtCore import QMargins, QPoint, QRect, QSize, Qt  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QLayout,
    QLayoutItem,
    QStackedWidget,
    QTabWidget,
    QWidget,
)

# pylint: enable=wrong-import-position,wrong-import-order

# The room between widgets, across and down, in pixels.
FLOW_SPACING: int = 4


# Class `FlowLayout`:
class FlowLayout(QLayout):
    """Widgets left to right, wrapping onto the next line (#b62).

    Attributes:
    * `items` (`list[QLayoutItem]`): The widgets' items, in order.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """Make the layout, on `parent` if given.

        Arguments:
        * `parent` (`QWidget | None`): The widget it lays out.
        """
        super().__init__(parent)
        self.items: list[QLayoutItem] = []
        self.setSpacing(FLOW_SPACING)

    @override
    def addItem(self, item: QLayoutItem) -> None:
        """Add an item at the end (Qt's override).

        Arguments:
        * `item` (`QLayoutItem`): The item.
        """
        self.items.append(item)

    @override
    def count(self) -> int:
        """Return the number of items (Qt's override).

        Returns:
        * (`int`): How many.
        """
        return len(self.items)

    @override
    def itemAt(self, index: int) -> QLayoutItem | None:
        """Return an item, or `None` past the end (Qt's override).

        Arguments:
        * `index` (`int`): Its place.

        Returns:
        * (`QLayoutItem | None`): The item, if any.
        """
        return self.items[index] if 0 <= index < len(self.items) else None

    @override
    def takeAt(self, index: int) -> QLayoutItem | None:
        """Take an item out, or `None` past the end (Qt's override).

        Arguments:
        * `index` (`int`): Its place.

        Returns:
        * (`QLayoutItem | None`): The item, if any.
        """
        if 0 <= index < len(self.items):
            return self.items.pop(index)
        return None

    @override
    def expandingDirections(self) -> Qt.Orientation:
        """Grow in no direction (Qt's override).

        Returns:
        * (`Qt.Orientation`): None.
        """
        return Qt.Orientation(0)

    @override
    def hasHeightForWidth(self) -> bool:
        """Its height depends on its width (Qt's override).

        Returns:
        * (`bool`): True.
        """
        return True

    @override
    def heightForWidth(self, width: int) -> int:
        """Return the height the items need at a width (Qt's override).

        Arguments:
        * `width` (`int`): The width.

        Returns:
        * (`int`): The height.
        """
        return self.place_items(QRect(0, 0, width, 0), move=False)

    @override
    def setGeometry(self, rect: QRect) -> None:
        """Place the items within a rectangle (Qt's override).

        Arguments:
        * `rect` (`QRect`): Where.
        """
        super().setGeometry(rect)
        self.place_items(rect, move=True)

    @override
    def sizeHint(self) -> QSize:
        """Return the size it likes: its least (Qt's override).

        Returns:
        * (`QSize`): The size.
        """
        return self.minimumSize()

    @override
    def minimumSize(self) -> QSize:
        """Return its least size: the widest item's (Qt's override).

        Returns:
        * (`QSize`): The size.
        """
        size: QSize = QSize()
        item: QLayoutItem
        for item in self.items:
            size = size.expandedTo(item.minimumSize())
        margins: QMargins = self.contentsMargins()
        return size + QSize(
            margins.left() + margins.right(), margins.top() + margins.bottom()
        )

    def place_items(self, rect: QRect, *, move: bool) -> int:
        """Lay the items out in lines within a rectangle.

        Arguments:
        * `rect` (`QRect`): Where; only its width matters for the
          lines.
        * `move` (`bool`): True to move the items there, False only
          to measure.

        Returns:
        * (`int`): The height the lines take, margins included.
        """
        margins: QMargins = self.contentsMargins()
        inner: QRect = rect.adjusted(
            margins.left(), margins.top(), -margins.right(), -margins.bottom()
        )
        x: int = inner.x()
        y: int = inner.y()
        line: int = 0
        spacing: int = self.spacing()
        item: QLayoutItem
        for item in self.items:
            # The next line when this one is full.
            hint: QSize = item.sizeHint()
            if x > inner.x() and x + hint.width() > inner.right() + 1:
                x = inner.x()
                y += line + spacing
                line = 0
            if move:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x += hint.width() + spacing
            line = max(line, hint.height())
        return y + line - rect.y() + margins.bottom()


# Class `ShownPageTabs`:
class ShownPageTabs(QTabWidget):
    """Tabs as tall as the page shown needs at their width, not the
    tallest page: a page of wrapped buttons may be far taller than
    another (#b62)."""

    def __init__(self) -> None:
        """Make the tabs; a change of page asks for a new height."""
        super().__init__()
        self.currentChanged.connect(self.page_changed)

    def page_changed(self, _index: int) -> None:
        """Ask the layout for a new height.

        Arguments:
        * `_index` (`int`): The page now shown (unused).
        """
        self.updateGeometry()

    @override
    def hasHeightForWidth(self) -> bool:
        """Its height depends on its width (Qt's override).

        Returns:
        * (`bool`): True.
        """
        return True

    @override
    def heightForWidth(self, width: int) -> int:
        """Return the tab bar's height plus the shown page's at a
        width (Qt's override).

        Arguments:
        * `width` (`int`): The width.

        Returns:
        * (`int`): The height.
        """
        page: QWidget | None = self.currentWidget()
        frame: int = 2 * self.style().pixelMetric(
            self.style().PixelMetric.PM_DefaultFrameWidth
        )
        tall: int = 0
        if page is not None:
            tall = (
                page.heightForWidth(width - frame)
                if page.hasHeightForWidth()
                else page.sizeHint().height()
            )
        return self.tabBar().sizeHint().height() + tall + frame

    @override
    def sizeHint(self) -> QSize:
        """Return its size at its width now (Qt's override).

        Returns:
        * (`QSize`): The size.
        """
        wide: QSize = super().sizeHint()
        return QSize(wide.width(), self.heightForWidth(self.width()))

    @override
    def minimumSizeHint(self) -> QSize:
        """Return its least size: as tall as `sizeHint()` (Qt's
        override).

        Returns:
        * (`QSize`): The size.
        """
        least: QSize = super().minimumSizeHint()
        return QSize(least.width(), self.sizeHint().height())


# Class `ShownStack`:
class ShownStack(QStackedWidget):
    """Pages, one shown, as tall as the shown one needs at their
    width, not the tallest: the drawing editors' modes' controls under
    their tabs (`T.ge~4` #S3, as `ShownPageTabs`, #b62)."""

    def __init__(self) -> None:
        """Make the pages; a change of page asks for a new height."""
        super().__init__()
        self.currentChanged.connect(self.page_changed)

    def page_changed(self, _index: int) -> None:
        """Ask the layout for a new height.

        Arguments:
        * `_index` (`int`): The page now shown (unused).
        """
        self.updateGeometry()

    @override
    def hasHeightForWidth(self) -> bool:
        """Its height depends on its width (Qt's override).

        Returns:
        * (`bool`): True.
        """
        return True

    @override
    def heightForWidth(self, width: int) -> int:
        """Return the shown page's height at a width (Qt's override).

        Arguments:
        * `width` (`int`): The width.

        Returns:
        * (`int`): The height; 0 with no page.
        """
        page: QWidget | None = self.currentWidget()
        if page is None:
            return 0
        return (
            page.heightForWidth(width)
            if page.hasHeightForWidth()
            else page.sizeHint().height()
        )

    @override
    def sizeHint(self) -> QSize:
        """Return its size at its width now (Qt's override).

        Returns:
        * (`QSize`): The size.
        """
        wide: QSize = super().sizeHint()
        return QSize(wide.width(), self.heightForWidth(self.width()))

    @override
    def minimumSizeHint(self) -> QSize:
        """Return its least size: as tall as `sizeHint()` (Qt's
        override).

        Returns:
        * (`QSize`): The size.
        """
        return QSize(0, self.heightForWidth(self.width()))
