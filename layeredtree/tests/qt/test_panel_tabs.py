"""Tests of `layeredtree/gui/panel_tabs.py`: a panel's inner tabs as
one-open tabs, with `QTabWidget`'s calls (`T.ge~4` #q76)."""

import unittest

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel, QWidget

from layeredtree.gui.mode_tabs import ModeTab, ModeTabs
from layeredtree.gui.panel_tabs import PanelTabs
from layeredtree.overrides import override
from layeredtree.tab_policy import ALWAYS_ONE, TabPolicyError
from layeredtree.tests import qt_app


class PanelTabsTest(unittest.TestCase):
    """Pages under one-open tabs."""

    @override
    def setUp(self) -> None:
        """Tabs with [Fields] and [Page], noting each change."""
        self.tabs: PanelTabs = PanelTabs()
        self.addCleanup(self.tabs.deleteLater)
        self.changes: list[int] = []
        self.tabs.currentChanged.connect(self.changes.append)
        self.fields: QWidget = QLabel("fields")
        self.page: QWidget = QLabel("page")
        self.tabs.addTab(self.fields, "Fields")
        self.tabs.addTab(self.page, "Page")
        self.tabs.resize(400, 300)
        self.tabs.show()
        qt_app.process_events()

    def row(self) -> ModeTabs:
        """Return the row of tabs, as drawn now."""
        row: ModeTabs | None = self.tabs.row
        assert row is not None
        return row

    def press(self, label: str) -> None:
        """Click a tab's name with the mouse."""
        row: ModeTabs = self.row()
        tab: ModeTab = row.tabs[row.strip.place(label)]
        QTest.mouseClick(
            tab, Qt.MouseButton.LeftButton, pos=tab.name.geometry().center()
        )
        qt_app.process_events()

    def test_first_current(self) -> None:
        """The first page added is current, its tab open; one change."""
        self.assertIs(self.tabs.currentWidget(), self.fields)
        self.assertEqual(self.tabs.currentIndex(), 0)
        self.assertEqual(self.row().focused(), "Fields")
        self.assertEqual(self.changes, [0])
        self.assertEqual(self.tabs.count(), 2)
        self.assertEqual(self.tabs.tabText(1), "Page")
        self.assertEqual(self.tabs.tabText(5), "")
        self.assertIs(self.tabs.widget(1), self.page)
        self.assertIsNone(self.tabs.widget(-1))

    def test_click(self) -> None:
        """A click on a tab shows its page; on the open one, nothing."""
        self.press("Page")
        self.assertIs(self.tabs.currentWidget(), self.page)
        self.assertEqual(self.changes, [0, 1])
        self.assertEqual(self.tabs.click_label("Page"), ALWAYS_ONE)
        self.assertEqual(self.changes, [0, 1])

    def test_set_current(self) -> None:
        """The program's own choice opens the page's tab."""
        self.tabs.setCurrentWidget(self.page)
        self.assertEqual(self.row().focused(), "Page")
        self.assertEqual(self.changes, [0, 1])
        self.tabs.setCurrentIndex(1)
        self.assertEqual(self.changes, [0, 1])

    def test_insert_and_remove(self) -> None:
        """An own page inserted first; the current one removed hands
        over to its neighbour."""
        own: QWidget = QLabel("own")
        self.assertEqual(self.tabs.insertTab(0, own, "Diagram"), 0)
        self.assertEqual(self.row().strip.names, ["Diagram", "Fields", "Page"])
        self.assertIs(self.tabs.currentWidget(), self.fields)
        self.tabs.setCurrentWidget(own)
        self.tabs.removeTab(self.tabs.indexOf(own))
        self.assertEqual(self.tabs.indexOf(own), -1)
        self.assertIs(self.tabs.currentWidget(), self.fields)
        self.assertEqual(self.row().focused(), "Fields")
        self.tabs.removeTab(9)
        self.assertEqual(self.tabs.count(), 2)

    def test_hidden(self) -> None:
        """A page without a tab is left out of the row; the current
        one hidden or removed hands over to a visible page."""
        self.tabs.setTabVisible(0, False)
        self.assertFalse(self.tabs.isTabVisible(0))
        self.assertEqual(self.row().strip.names, ["Page"])
        self.assertIs(self.tabs.currentWidget(), self.page)
        self.assertEqual(self.row().focused(), "Page")
        third: QWidget = QLabel("third")
        self.tabs.addTab(third, "Third")
        self.tabs.removeTab(1)
        self.assertIs(self.tabs.currentWidget(), third)
        self.tabs.setTabVisible(1, False)
        self.assertIsNone(self.tabs.row)
        with self.assertRaises(TabPolicyError):
            self.tabs.click_label("Third")

    def test_drag_reorders_pages(self) -> None:
        """Tabs dragged reorder the pages, so a redraw keeps it."""
        third: QWidget = QLabel("third")
        self.tabs.addTab(third, "Third")
        self.row().drop(2, 0)
        self.assertEqual(self.tabs.indexOf(third), 0)
        self.assertEqual(self.tabs.tabText(0), "Third")
        self.tabs.setTabVisible(1, True)
        self.assertEqual(self.row().strip.names, ["Third", "Fields", "Page"])

    def test_drag_keeps_hidden_places(self) -> None:
        """A hidden page keeps its place when the visible ones move."""
        third: QWidget = QLabel("third")
        self.tabs.addTab(third, "Third")
        self.tabs.setTabVisible(1, False)
        self.row().drop(1, 0)
        self.assertEqual(
            [self.tabs.tabText(at) for at in range(3)],
            ["Third", "Page", "Fields"],
        )
        self.assertFalse(self.tabs.isTabVisible(1))


if __name__ == "__main__":
    unittest.main()
