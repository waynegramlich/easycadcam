"""Tests for `scraftcam.program.gui.tree_preview`: the preview tab
beside the tree tab (`T.g~6` #g88, `T.d~8` #i39-#i70)."""

import unittest
from unittest import mock

from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QCheckBox, QToolButton, QTreeWidgetItem

from scraftcam.program.exposed import exposed
from scraftcam.program.gui import measure, window, window_exposed
from scraftcam.program.gui.app import App
from scraftcam.program.gui.tree import ROOT_PATH
from scraftcam.program.gui.tree_preview import NO_PAGE, PreviewPage
from scraftcam.program.tabs import ALREADY_OPEN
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

        # Another tree node: a page of the example notes.
        self.bare: str = next(
            path for path in self.top.tree.nodes if path.endswith("basics.md")
        )

    def show(self, node: str) -> None:
        """Click a node in the tree, Preview ticked (`T.d~8` #i78).

        Arguments:
        * `node` (`str`): The node's path.
        """
        item: QTreeWidgetItem | None = self.top.tree.nodes_item(node)
        assert item is not None
        self.top.tree_clicked(item)
        qt_app.process_events()

    def nodes(self) -> list[str]:
        """Return the window's tabs' nodes, left to right.

        Returns:
        * (`list[str]`): The nodes.
        """
        return [tab.node for tab in self.top.tab_holder.tabs]

    def test_shows_the_page(self) -> None:
        """Ticking Preview opens the preview tab right of the tree tab;
        a node's page is shown, a node with none says so (#g88r,
        `T.d~8` #i42)."""
        root: str = str(ROOT_PATH)
        self.assertIsNotNone(self.top.preview_page(root))
        self.assertTrue(self.top.preview.isHidden())
        self.top.preview_box.click()
        qt_app.process_events()
        self.assertEqual(self.nodes()[:2], ["(tree)", "(preview)"])
        self.assertFalse(self.top.preview.isHidden())
        self.assertEqual(measure.problems(self.top), [])
        self.assertEqual(self.top.tab_bar.names[1].text(), "Preview")
        self.show(root)
        self.assertIs(self.top.preview.currentWidget(), self.top.preview.page)
        self.assertTrue(
            self.top.tab_bar.names[1].text().startswith("Preview: ")
        )
        self.top.preview_click("/(nowhere)")
        self.assertIs(self.top.preview.currentWidget(), self.top.preview.empty)
        self.assertEqual(self.top.preview.empty.text(), NO_PAGE)

    def test_click_previews(self) -> None:
        """With Preview ticked, a click shows the node in the preview
        tab and opens no tab of its own; unticked, a click opens its
        tab; resting the pointer does nothing (`T.d~8` #i78)."""
        root: str = str(ROOT_PATH)
        self.top.tab_close(self.nodes().index(root))
        self.top.preview_toggle(True)
        before: list[str] = self.nodes()
        self.show(root)
        self.assertEqual(self.nodes(), before)
        self.assertEqual(self.top.preview.node, root)
        item: QTreeWidgetItem | None = self.top.tree.nodes_item(self.bare)
        assert item is not None
        self.top.tree.itemEntered.emit(item, 0)
        qt_app.process_events()
        self.assertEqual(self.top.preview.node, root)
        self.top.preview_toggle(False)
        self.show(root)
        self.assertIn(root, self.nodes())

    def test_glued(self) -> None:
        """The preview tab stays beside the tree tab: not moved, and a
        node's new tab opens right of it (#g88q, `T.d~8` #i42)."""
        root: str = str(ROOT_PATH)
        self.top.preview_toggle(True)
        before: list[str] = self.nodes()
        self.top.move_tab(1, self.top, len(before))
        self.assertEqual(self.nodes(), before)
        self.top.tab_close(self.nodes().index(root))
        self.top.click_node(root)
        self.assertEqual(self.nodes()[:3], ["(tree)", "(preview)", root])

    def test_keep(self) -> None:
        """Keep makes the node's own tab beside the preview, which
        starts afresh; greyed when the node has a tab (`T.d~8` #i61,
        #i62)."""
        root: str = str(ROOT_PATH)
        self.top.preview_toggle(True)
        self.show(root)
        box: object = self.top.tab_bar.keep_box
        assert isinstance(box, QCheckBox)
        self.assertFalse(box.isEnabled())
        self.assertEqual(box.toolTip(), ALREADY_OPEN)
        self.top.tab_close(self.nodes().index(root))
        self.show(root)
        box = self.top.tab_bar.keep_box
        assert isinstance(box, QCheckBox)
        self.assertTrue(box.isEnabled())
        box.click()
        self.assertEqual(self.nodes()[:3], ["(tree)", "(preview)", root])
        self.assertEqual(self.top.preview.node, "")
        self.assertTrue(self.top.preview_box.isChecked())

    def test_close_unticks(self) -> None:
        """The preview tab's X unticks Preview (`T.d~8` #i60)."""
        self.top.preview_toggle(True)
        self.assertTrue(self.top.preview_box.isChecked())
        closer: object = self.top.tab_bar.closers[1]
        assert isinstance(closer, QToolButton)
        closer.click()
        self.assertNotIn("(preview)", self.nodes())
        self.assertFalse(self.top.preview_box.isChecked())
        self.assertTrue(self.top.preview.isHidden())

    def test_leaving_keeps(self) -> None:
        """Dragging from the tree keeps the node shown (`T.d~8`
        #i40a)."""
        self.top.preview_toggle(True)
        self.show(str(ROOT_PATH))
        with mock.patch("scraftcam.program.gui.tab_bar.run_drag"):
            self.top.drag_nodes(QMimeData())
        self.assertEqual(self.top.preview.node, str(ROOT_PATH))
        self.assertFalse(self.top.preview.isHidden())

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
        """`preview_toggle` opens the preview tab, `select` shows a node
        in it, `tab_keep` keeps it (`T.d~8` #i70, #i78)."""
        root: str = str(ROOT_PATH)
        self.top.tab_close(self.nodes().index(root))
        exposed.call("preview_toggle", {"on": True})
        exposed.call("select", {"path": root})
        self.assertEqual(self.top.preview.node, root)
        self.assertNotIn(root, self.nodes())
        exposed.call("tab_keep", {})
        self.assertEqual(self.nodes()[:3], ["(tree)", "(preview)", root])
        exposed.call("preview_toggle", {"on": False})
        self.assertNotIn("(preview)", self.nodes())


if __name__ == "__main__":
    unittest.main()
