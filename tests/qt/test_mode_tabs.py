"""Tests of `layeredtree/gui/mode_tabs.py`: the editors' mode tabs,
clicked and dragged with the mouse (`T.ge~4` #q57-#q62)."""

import unittest

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest

from layeredtree.gui.mode_tabs import OPEN_TAB, ModeTab, ModeTabs
from layeredtree.gui.theme import colors
from layeredtree.overrides import override
from layeredtree.tab_policy import ALWAYS_ONE, TabPolicy
from tests import qt_app

# The tabs of the cases.
NAMES: list[str] = ["Choose", "Draw", "Arrows", "Text"]


# One test per thing a row does (R0904).
# pylint: disable-next=too-many-public-methods
class ModeTabsTest(unittest.TestCase):
    """A row of mode tabs on the screen (offscreen)."""

    @override
    def setUp(self) -> None:
        """Show a row, recording what it says."""
        self.row: ModeTabs = ModeTabs(list(NAMES))
        self.row.resize(500, 30)
        self.row.show()
        self.changes: list[str] = []
        self.refusals: list[str] = []
        self.moves: list[list[str]] = []
        self.row.on_change = self.changes.append
        self.row.on_refused = self.refusals.append
        self.row.on_move = self.moved
        qt_app.process_events()

    @override
    def tearDown(self) -> None:
        """Close the row."""
        self.row.close()
        self.row.deleteLater()
        qt_app.process_events()

    def moved(self) -> None:
        """Note the order after a move."""
        self.moves.append(list(self.row.strip.names))

    def tab(self, name: str) -> ModeTab:
        """Return a tab by its name, as drawn now."""
        return self.row.tabs[self.row.strip.place(name)]

    def press_name(self, name: str) -> None:
        """Click a tab's name with the mouse."""
        tab: ModeTab = self.tab(name)
        QTest.mouseClick(
            tab,
            Qt.MouseButton.LeftButton,
            pos=tab.name.geometry().center(),
        )
        qt_app.process_events()

    def press_circle(self, name: str) -> None:
        """Click a tab's circle with the mouse."""
        tab: ModeTab = self.tab(name)
        QTest.mouseClick(
            tab,
            Qt.MouseButton.LeftButton,
            pos=tab.circle.geometry().center(),
        )
        qt_app.process_events()

    def drag(self, name: str, x: int) -> None:
        """Drag a tab by its circle to an x in the row."""
        tab: ModeTab = self.tab(name)
        start: QPoint = tab.circle.geometry().center()
        QTest.mousePress(tab, Qt.MouseButton.LeftButton, pos=start)
        end: QPoint = tab.mapFrom(self.row, QPoint(x, start.y()))
        QTest.mouseMove(tab, (start + end) / 2)
        QTest.mouseMove(tab, end)
        self.assertTrue(self.row.mark.isVisible())
        QTest.mouseRelease(tab, Qt.MouseButton.LeftButton, pos=end)
        qt_app.process_events()

    def test_first(self) -> None:
        """The first tab is open and green; the rest closed, red."""
        self.assertEqual(self.row.focused(), "Choose")
        fills: list[object] = [tab.property("fill") for tab in self.row.tabs]
        self.assertEqual(
            fills, [colors().focus_tab] + [colors().closed_tab] * 3
        )
        self.assertEqual(self.tab("Choose").name.toolTip(), ALWAYS_ONE)
        self.assertEqual(self.tab("Draw").name.toolTip(), OPEN_TAB)

    def test_click_changes_mode(self) -> None:
        """A click on a closed tab's name opens it alone."""
        self.press_name("Arrows")
        self.assertEqual(self.row.focused(), "Arrows")
        self.assertEqual(self.changes, ["Arrows"])
        self.assertEqual(self.row.strip.opened, [False, False, True, False])
        self.assertEqual(
            self.tab("Arrows").property("fill"), colors().focus_tab
        )
        self.assertEqual(
            self.tab("Choose").property("fill"), colors().closed_tab
        )

    def test_open_one_quiet(self) -> None:
        """A click on the open tab does nothing, quietly; its tooltip
        says why (`T.ge~4` #u33)."""
        self.press_name("Choose")
        self.assertEqual(self.row.focused(), "Choose")
        self.assertEqual(self.changes, [])
        self.assertEqual(self.refusals, [])
        self.assertEqual(self.tab("Choose").name.toolTip(), ALWAYS_ONE)

    def test_circle_chooses(self) -> None:
        """A click on a circle chooses (filled), again lets go; the
        mode stays."""
        self.press_circle("Text")
        self.assertTrue(self.tab("Text").circle.chosen)
        self.assertEqual(self.row.focused(), "Choose")
        self.press_circle("Text")
        self.assertFalse(self.tab("Text").circle.chosen)
        self.assertEqual(self.changes, [])

    def test_drag_one(self) -> None:
        """A tab dragged past the last lands at the end."""
        self.press_name("Draw")
        self.drag("Choose", self.row.tabs[-1].geometry().right() + 5)
        self.assertEqual(
            self.row.strip.names, ["Draw", "Arrows", "Text", "Choose"]
        )
        self.assertEqual(self.moves, [self.row.strip.names])
        self.assertEqual(self.row.focused(), "Draw")
        self.assertFalse(self.row.mark.isVisible())

    def test_drag_chosen(self) -> None:
        """Dragging a chosen tab takes every chosen one, in order."""
        self.press_circle("Choose")
        self.press_circle("Arrows")
        self.drag("Arrows", self.row.tabs[-1].geometry().right() + 5)
        self.assertEqual(
            self.row.strip.names, ["Draw", "Text", "Choose", "Arrows"]
        )

        # They stay chosen (`T.was~7` #w95).
        self.assertEqual(self.row.strip.chosen, [False, False, True, True])

    def test_empty_space(self) -> None:
        """A left click beside the tabs lets every chosen one go, the
        open one staying open (`T.was~7` #w95)."""
        self.press_circle("Draw")
        self.press_circle("Text")
        spot: QPoint = QPoint(self.row.width() - 3, 10)
        self.assertIsNone(self.row.childAt(spot))
        QTest.mouseClick(self.row, Qt.MouseButton.RightButton, pos=spot)
        self.assertEqual(sum(self.row.strip.chosen), 2)
        QTest.mouseClick(self.row, Qt.MouseButton.LeftButton, pos=spot)
        self.assertEqual(sum(self.row.strip.chosen), 0)
        self.assertFalse(self.tab("Draw").circle.chosen)
        self.assertEqual(self.row.focused(), "Choose")

    def test_halo(self) -> None:
        """A chosen tab has a band in the circles' yellow along its
        edge; its size stays (`T.was~7` #w95)."""

        def yellow() -> int:
            """Count the circles' yellow along the tab's lower edge."""
            image: QImage = self.tab("Draw").grab().toImage()
            return sum(
                image.pixelColor(x, image.height() - 1).name()
                == colors().handle
                for x in range(image.width())
            )

        size: QSize = self.tab("Draw").size()
        self.assertEqual(yellow(), 0)
        self.press_circle("Draw")
        self.assertGreater(yellow(), size.width() // 2)
        self.assertEqual(self.tab("Draw").size(), size)

    def test_drop_by_middles(self) -> None:
        """A drop just left of a tab's middle lands before it."""
        draw: int = self.tab("Draw").geometry().center().x()
        self.drag("Text", draw - 2)
        self.assertEqual(
            self.row.strip.names, ["Choose", "Text", "Draw", "Arrows"]
        )

    def test_open_not_focused(self) -> None:
        """Under a policy letting several open, only the focused one
        is green; another open one is yellow."""
        row: ModeTabs = ModeTabs(list(NAMES), TabPolicy())
        row.click(2)
        fills: list[object] = [tab.property("fill") for tab in row.tabs]
        self.assertEqual(
            fills,
            [
                colors().open_tab,
                colors().closed_tab,
                colors().focus_tab,
                colors().closed_tab,
            ],
        )
        row.deleteLater()

    def test_barred(self) -> None:
        """A barred tab is greyed, says why, and refuses a click; the
        open one barred hands over, said as a change."""
        self.row.set_barred("Arrows", "Locked.")
        self.assertEqual(self.tab("Arrows").name.toolTip(), "Locked.")
        self.assertIn(colors().quiet, self.tab("Arrows").name.styleSheet())
        self.assertEqual(self.tab("Draw").name.styleSheet(), "")
        self.press_name("Arrows")
        self.assertEqual(self.refusals, ["Locked."])
        self.assertEqual(self.row.focused(), "Choose")
        self.row.set_barred("Choose", "Read only.")
        self.assertEqual(self.row.focused(), "Draw")
        self.assertEqual(self.changes, ["Draw"])
        self.row.set_barred("Arrows", "")
        self.press_name("Arrows")
        self.assertEqual(self.row.focused(), "Arrows")

    def test_tab_corners(self) -> None:
        """A tab's top corners are round, its bottom ones square."""
        sheet: str = self.tab("Draw").styleSheet()
        self.assertIn("border-top-left-radius: 5px", sheet)
        self.assertIn("border-bottom-left-radius: 0px", sheet)
        self.assertIn("border-bottom-right-radius: 0px", sheet)
        self.assertNotIn(" border-radius:", sheet)

    def test_restore(self) -> None:
        """A kept order and focus come back."""
        self.row.restore(["Text", "Draw"], "Text")
        self.assertEqual(
            [tab.name.text() for tab in self.row.tabs],
            ["Text", "Draw", "Choose", "Arrows"],
        )
        self.assertEqual(self.row.focused(), "Text")

    def test_click_name(self) -> None:
        """A tab is clicked by its name (MCP)."""
        self.assertEqual(self.row.click_name("Text"), "")
        self.assertEqual(self.row.click_name("Text"), "")
        self.assertEqual(self.row.focused(), "Text")


if __name__ == "__main__":
    unittest.main()
