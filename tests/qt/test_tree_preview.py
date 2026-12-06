"""Tests for `scraftcam.program.gui.tree_preview`: the [Preview] beside the
tree (`T.g~6` #g88)."""

import unittest
from unittest import mock

from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QTreeWidgetItem

from scraftcam.program.exposed import exposed
from scraftcam.program.gui import window, window_exposed
from scraftcam.program.gui.app import App
from scraftcam.program.gui.tree import ROOT_PATH
from scraftcam.program.gui.tree_preview import (
    FIRST_MS,
    NEXT_MS,
    NO_PAGE,
    PreviewPage,
)
from tests import qt_app

# The MCP calls are registered when their module is imported.
EXPOSED: object = window_exposed


class PreviewTest(unittest.TestCase):
    """A window with two open tabs right of its tree."""

    def setUp(self) -> None:
        """One window, 1000 wide: the tree, the root's tab, `a`."""
        qt_app.shop_alone(self)
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.top: window.Window = window.Window(App(None, None))
        self.top.show()
        self.addCleanup(qt_app.close_every_window)
        self.top.click_node("a")
        self.top.resize(1000, 600)
        qt_app.process_events()

    def show(self, node: str) -> None:
        """Rest the pointer on a node until the [Preview] shows it.

        Arguments:
        * `node` (`str`): The node's path.
        """
        self.top.preview.hovered(node)
        self.top.preview.settled()
        qt_app.process_events()

    def test_shows_the_page(self) -> None:
        """A node's page is shown; a node with none says so (#g88r)."""
        root: str = str(ROOT_PATH)
        self.assertIsNotNone(self.top.preview_page(root))
        self.assertTrue(self.top.preview.isHidden())
        self.show(root)
        self.assertFalse(self.top.preview.isHidden())
        self.assertIs(self.top.preview.currentWidget(), self.top.preview.page)
        self.show("a")
        self.assertIs(self.top.preview.currentWidget(), self.top.preview.empty)
        self.assertEqual(self.top.preview.empty.text(), NO_PAGE)

    def test_delays(self) -> None:
        """The pointer rests longer before the first [Preview] than
        before the next (#g88m); nothing while a button is held."""
        root: str = str(ROOT_PATH)
        self.top.preview.hovered(root)
        self.assertEqual(self.top.preview.settle.interval(), FIRST_MS)
        self.top.preview.settled()
        self.top.preview.hovered("a")
        self.assertEqual(self.top.preview.settle.interval(), NEXT_MS)
        self.top.preview.settle.stop()
        with mock.patch(
            "scraftcam.program.gui.tree_preview.QApplication.mouseButtons",
            return_value=Qt.MouseButton.LeftButton,
        ):
            self.top.preview.hovered(root)
        self.assertFalse(self.top.preview.settle.isActive())

    def test_widths_given_back(self) -> None:
        """The open views right of the tree give the [Preview] its
        width, in proportion, and get exactly their widths back; the
        window never widens; its width is remembered (#g88o, #g88p)."""
        before: list[int] = self.top.splitter.sizes()
        width: int = self.top.width()
        column: int = self.top.preview.column.width()
        self.show(str(ROOT_PATH))
        during: list[int] = self.top.splitter.sizes()
        self.assertEqual(self.top.width(), width)
        self.assertGreater(during[0], before[0])
        self.assertLess(during[1], before[1])
        self.assertLess(during[2], before[2])
        self.assertEqual(self.top.preview.column.width(), column)
        self.top.preview.stop()
        qt_app.process_events()
        self.assertTrue(self.top.preview.isHidden())
        self.assertEqual(self.top.splitter.sizes(), before)
        self.assertGreater(self.top.preview.width_left, 0)

    def test_leaving(self) -> None:
        """Leaving the tree's pane hides the [Preview] a moment later,
        unless the pointer is back (#g88k)."""
        self.show(str(ROOT_PATH))
        self.top.preview.went_out()
        self.assertTrue(self.top.preview.leave.isActive())
        with mock.patch.object(self.top.preview, "inside", return_value=True):
            self.top.preview.left()
        self.assertFalse(self.top.preview.isHidden())
        with mock.patch.object(self.top.preview, "inside", return_value=False):
            self.top.preview.left()
        self.assertTrue(self.top.preview.isHidden())

    def test_click_opens_a_tab(self) -> None:
        """A click in the tree hides the [Preview] and opens the node's
        tab right of the tree tab (#g88q)."""
        root: str = str(ROOT_PATH)
        self.top.tab_close(2)
        self.assertEqual(
            [tab.node for tab in self.top.tab_holder.tabs], ["(tree)", "a"]
        )
        self.show(root)
        item: QTreeWidgetItem | None = self.top.tree.nodes_item(root)
        assert item is not None
        self.top.tree_clicked(item)
        qt_app.process_events()
        self.assertTrue(self.top.preview.isHidden())
        self.assertEqual(
            [tab.node for tab in self.top.tab_holder.tabs],
            ["(tree)", root, "a"],
        )

        # Not again on the node clicked, until the pointer is on
        # another (#h23).
        self.top.preview.hovered(root)
        self.assertFalse(self.top.preview.settle.isActive())
        self.top.preview.hovered("a")
        self.top.preview.hovered(root)
        self.assertTrue(self.top.preview.settle.isActive())

    def test_drag_hides(self) -> None:
        """A drag from the tree hides the [Preview] first, so nothing
        moves under it."""
        self.show(str(ROOT_PATH))
        with mock.patch("scraftcam.program.gui.tab_bar.run_drag"):
            self.top.drag_nodes(QMimeData())
        self.assertTrue(self.top.preview.isHidden())

    def test_read_only(self) -> None:
        """Nothing works in the [Preview] but the wheel: no selection,
        no links, no Ctrl+wheel zoom (#g88s, #g88w)."""
        page: PreviewPage = self.top.preview.page
        self.assertEqual(
            page.textInteractionFlags(),
            Qt.TextInteractionFlag.NoTextInteraction,
        )
        self.assertFalse(page.openLinks())
        zoomed: QWheelEvent = QWheelEvent(
            QPointF(5.0, 5.0),
            QPointF(5.0, 5.0),
            QPoint(0, 0),
            QPoint(0, 120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.ControlModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        with mock.patch.object(page, "zoom_drawings") as zoom:
            page.wheelEvent(zoomed)
        zoom.assert_not_called()

    def test_over_mcp(self) -> None:
        """`tree_hover` shows a node in the [Preview] at once, and ""
        takes the pointer out (#g88i)."""
        page: object = self.top.preview_page(str(ROOT_PATH))
        told: object = exposed.call("tree_hover", {"path": str(ROOT_PATH)})
        assert isinstance(told, dict)
        self.assertTrue(told["shown"])
        self.assertEqual(told["page"], str(page))
        told = exposed.call("tree_hover", {"path": ""})
        assert isinstance(told, dict)
        self.assertFalse(told["shown"])


if __name__ == "__main__":
    unittest.main()
