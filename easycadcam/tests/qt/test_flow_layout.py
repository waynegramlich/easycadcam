"""Tests of `layeredtree.gui.flow_layout` (offscreen, `T.g~6` #b62)."""

import unittest

from PySide6.QtCore import QRect
from PySide6.QtWidgets import QWidget

from easycadcam.program.gui.outline_editor import DimensionedEditor
from easycadcam.tests import qt_app
from layeredtree.gui.flow_layout import FlowLayout, ShownPageTabs
from layeredtree.overrides import override

# The size of each test widget, and the room between them.
WIDE: int = 100
TALL: int = 20
GAP: int = 4


# Function `block()`:
def block() -> QWidget:
    """Return a widget of a fixed size.

    Returns:
    * (`QWidget`): A `WIDE` by `TALL` widget.
    """
    made: QWidget = QWidget()
    made.setFixedSize(WIDE, TALL)
    return made


# Function `flow_of()`:
def flow_of(count: int) -> tuple[QWidget, FlowLayout]:
    """Return a widget laying out `count` blocks in a flow, no margins.

    Arguments:
    * `count` (`int`): How many blocks.

    Returns:
    * (`tuple[QWidget, FlowLayout]`): The widget and its layout.
    """
    holder: QWidget = QWidget()
    flow: FlowLayout = FlowLayout(holder)
    flow.setContentsMargins(0, 0, 0, 0)
    flow.setSpacing(GAP)
    _index: int
    for _index in range(count):
        flow.addWidget(block())
    return holder, flow


class FlowLayoutTest(unittest.TestCase):
    """The flow layout wraps its widgets onto more lines."""

    @override
    def setUp(self) -> None:
        """Make sure there is an application."""
        qt_app.process_events()

    def test_one_line_when_wide(self) -> None:
        """With room, every widget is on one line."""
        _holder, flow = flow_of(5)
        self.assertEqual(flow.heightForWidth(1000), TALL)

    def test_wraps_when_narrow(self) -> None:
        """Two fit across 210 pixels, so five take three lines, placed
        left to right then down."""
        _holder, flow = flow_of(5)
        self.assertEqual(flow.heightForWidth(210), 3 * TALL + 2 * GAP)
        flow.setGeometry(QRect(0, 0, 210, 100))
        places: list[tuple[int, int]] = []
        index: int
        for index in range(flow.count()):
            item = flow.itemAt(index)
            assert item is not None
            places.append((item.geometry().x(), item.geometry().y()))
        down: int = TALL + GAP
        across: int = WIDE + GAP
        self.assertEqual(
            places,
            [
                (0, 0),
                (across, 0),
                (0, down),
                (across, down),
                (0, 2 * down),
            ],
        )

    def test_least_width_is_the_widest(self) -> None:
        """Its least width is its widest widget's, not the line's."""
        _holder, flow = flow_of(9)
        self.assertEqual(flow.minimumSize().width(), WIDE)

    def test_take_out(self) -> None:
        """An item taken out leaves the others; past the end, none."""
        _holder, flow = flow_of(2)
        self.assertIsNotNone(flow.takeAt(0))
        self.assertEqual(flow.count(), 1)
        self.assertIsNone(flow.takeAt(5))
        self.assertIsNone(flow.itemAt(5))


class ShownPageTabsTest(unittest.TestCase):
    """Tabs as tall as their shown page."""

    def test_height_follows_the_page(self) -> None:
        """A short page shown: short tabs, though another is tall."""
        tabs: ShownPageTabs = ShownPageTabs()
        short, _flow = flow_of(1)
        tall, _other = flow_of(9)
        tabs.addTab(short, "Short")
        tabs.addTab(tall, "Tall")
        tabs.resize(250, 300)
        low: int = tabs.heightForWidth(250)
        tabs.setCurrentIndex(1)
        high: int = tabs.heightForWidth(250)
        self.assertGreater(high - low, 3 * TALL)
        self.assertEqual(tabs.sizeHint().height(), high)


class EditorWidthTest(unittest.TestCase):
    """The outline editor's least width (#b62)."""

    def test_editor_shares_a_narrow_panel(self) -> None:
        """Its rows of buttons wrap, so it fits a narrow panel."""
        editor: DimensionedEditor = DimensionedEditor()
        self.addCleanup(editor.deleteLater)
        self.assertLess(editor.minimumSizeHint().width(), 300)


if __name__ == "__main__":
    unittest.main()
