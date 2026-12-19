"""Tests for `layeredtree.gui.tree_preview`: the preview tab
beside the tree tab (`T.g~6` #g88, `T.d~8` #i39-#i70)."""

import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QDrag, QImage, QTextDocument, QWheelEvent
from PySide6.QtWidgets import QToolButton, QTreeWidgetItem

from layeredtree import GUIDE
from layeredtree.exposed import exposed
from layeredtree.filters import Kind, places, shipped_page
from layeredtree.gui import measure, window, window_exposed
from layeredtree.gui.app import App
from layeredtree.gui.doc_viewer import DocBrowser
from layeredtree.gui.drags import NODE_MIME
from layeredtree.gui.tree import LAYERS_PATH, ROOT_PATH, VIEWS_PATH
from layeredtree.gui.tree_preview import NO_PAGE, PreviewPage
from layeredtree.overrides import override
from tests import qt_app

# The MCP calls are registered when their module is imported.
EXPOSED: object = window_exposed


class PreviewTest(unittest.TestCase):
    """A window with two open tabs right of its tree."""

    @override
    def setUp(self) -> None:
        """One window, 1000 wide: the tree, the root's tab, `a`."""
        window.WINDOWS.clear()
        self.addCleanup(window.WINDOWS.clear)
        self.top: window.Window = window.Window(App(None))
        self.top.show()
        self.addCleanup(qt_app.close_every_window)
        window.SELECTION.clear()
        self.addCleanup(window.SELECTION.clear)
        self.top.click_node("a")
        self.top.resize(1000, 600)
        qt_app.process_events()

        # Another tree node: a page of the example guide.
        self.bare: str = next(
            path
            for path in self.top.tree.nodes
            if path.endswith("using_the_tree.md")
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
        self.assertTrue(self.top.preview_pane.isHidden())
        self.top.preview_box.click()
        qt_app.process_events()
        self.assertEqual(self.nodes()[:2], ["(workspace)", "(preview)"])
        self.assertFalse(self.top.preview_pane.isHidden())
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

    def test_filters_and_files(self) -> None:
        """Views shows its `README.md`; a filter with no page of its
        own, and any node with none, its own file's text; a node with
        no file, the words (`T.d~8` #j58-#j60)."""
        self.top.preview_box.click()
        qt_app.process_events()
        self.show(str(VIEWS_PATH))
        self.assertEqual(
            self.top.preview_page(str(VIEWS_PATH)),
            shipped_page(Kind.VIEWS),
        )
        self.assertIs(self.top.preview.currentWidget(), self.top.preview.page)

        # Tidy's Hide Pages: its own directory's page; its `.toml` the
        # file shown were there none (`test_issue_marks` shows that).
        pages: Path = (
            places(Kind.FILTERS)[0] / "hide_pages" / "hide_pages.filter.toml"
        )
        self.assertEqual(
            self.top.preview_page(str(pages)), pages.parent / "README.md"
        )
        self.assertEqual(self.top.preview_file(str(pages)), pages)
        self.show(str(pages))
        self.assertIs(self.top.preview.currentWidget(), self.top.preview.page)

        # Layers: the page the guide names (`T.ge~4` #s22); a layer's
        # row under it, no file: the words.
        self.top.preview_click(str(LAYERS_PATH))
        self.assertIs(self.top.preview.currentWidget(), self.top.preview.page)
        self.assertEqual(
            self.top.preview_page(str(LAYERS_PATH)),
            GUIDE / "using" / "trees.md",
        )
        # Its drawings found beside it, not beside the guide's top
        # (`T.ge~4` #s32).
        browser: DocBrowser = self.top.preview.page
        self.assertEqual(
            browser.source().toLocalFile(),
            str((GUIDE / "using" / "trees.md").resolve()),
        )
        drawing: object = browser.document().resource(
            QTextDocument.ResourceType.ImageResource.value,
            browser.source().resolved(QUrl("layers.svg")),
        )
        self.assertIsInstance(drawing, QImage)
        assert isinstance(drawing, QImage)
        self.assertFalse(drawing.isNull())
        row: str = next(
            path
            for path in self.top.tree.nodes
            if Path(path).parent == LAYERS_PATH
        )
        self.top.preview_click(row)
        self.assertIs(self.top.preview.currentWidget(), self.top.preview.empty)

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
        self.assertEqual(self.nodes()[:3], ["(workspace)", "(preview)", root])

    def test_circle_selects(self) -> None:
        """A click on a row's circle selects its node, sticky, opening
        no tab and previewing nothing; tabs' circles join the same
        selection, in the order chosen; ✕ clears it (`T.d~8` #i87,
        #i91, #i93)."""
        root: str = str(ROOT_PATH)
        self.top.tab_close(self.nodes().index(root))
        self.top.preview_toggle(True)
        before: list[str] = self.nodes()
        told: object = exposed.call(
            "node_select", {"path": self.bare, "on": True}
        )
        self.assertEqual(told, [self.bare])
        self.assertEqual(self.nodes(), before)
        self.assertEqual(self.top.preview.node, "")
        self.assertEqual(self.top.selection_label.text(), "1 selected")
        self.assertFalse(self.top.buttons[window.CLEAR_SELECTION].isHidden())
        self.top.circle_clicked(self.nodes().index("a"))
        self.assertEqual(exposed.call("selection", {}), [self.bare, "a"])
        exposed.call("node_select", {"path": self.bare, "on": False})
        self.assertEqual(window.SELECTION, ["a"])
        exposed.call("selection_clear", {})
        self.assertEqual(window.SELECTION, [])
        self.assertTrue(self.top.selection_label.isHidden())

    def test_selection_dragged(self) -> None:
        """A selected tab's drag carries the whole selection, in order,
        as the tree's does; taken, the selection clears (`T.d~8`
        #i88, #i93)."""
        self.top.node_circle(self.bare)
        self.top.circle_clicked(self.nodes().index("a"))
        carried: list[str] = []

        def dropped(
            drag: QDrag, _actions: object, _default: object
        ) -> Qt.DropAction:
            """Note what the drag carries; the drop is taken."""
            data: QMimeData = drag.mimeData()
            carried.extend(
                bytes(data.data(NODE_MIME).data()).decode().splitlines()
            )
            return Qt.DropAction.CopyAction

        with mock.patch(
            "layeredtree.gui.tab_bar.run_drag", side_effect=dropped
        ):
            self.top.tab_bar.drag_tab(self.nodes().index("a"))
        self.assertEqual(carried, [self.bare, "a"])
        self.assertEqual(window.SELECTION, [])

    def test_tree_drag_to_bar(self) -> None:
        """A drag from a selected row carries the selection, in order;
        dropped on a tab bar, each gets its tab there, in that order
        (`T.d~8` #i88, #i89)."""
        root: str = str(ROOT_PATH)
        self.top.tab_close(self.nodes().index(root))
        self.top.node_circle(self.bare)
        self.top.node_circle(root)
        item: QTreeWidgetItem | None = self.top.tree.nodes_item(root)
        assert item is not None
        self.top.tree.setCurrentItem(item)
        sent: list[QMimeData] = []
        self.top.tree.drag_out = sent.append
        self.top.tree.startDrag(Qt.DropAction.CopyAction)
        self.assertEqual(len(sent), 1)
        self.assertEqual(
            bytes(sent[0].data(NODE_MIME).data()).decode().splitlines(),
            [self.bare, root],
        )
        self.top.tab_bar.take_drop(sent[0], 10**6)
        self.assertEqual(self.nodes()[-2:], [self.bare, root])

    def test_close_unticks(self) -> None:
        """The preview tab's X unticks Preview (`T.d~8` #i60)."""
        self.top.preview_toggle(True)
        self.assertTrue(self.top.preview_box.isChecked())
        closer: object = self.top.tab_bar.closers[1]
        assert isinstance(closer, QToolButton)
        closer.click()
        self.assertNotIn("(preview)", self.nodes())
        self.assertFalse(self.top.preview_box.isChecked())
        self.assertTrue(self.top.preview_pane.isHidden())

    def test_leaving_keeps(self) -> None:
        """Dragging from the tree keeps the node shown (`T.d~8`
        #i40a)."""
        self.top.preview_toggle(True)
        self.show(str(ROOT_PATH))
        with mock.patch("layeredtree.gui.tab_bar.run_drag"):
            self.top.drag_nodes(QMimeData())
        self.assertEqual(self.top.preview.node, str(ROOT_PATH))
        self.assertFalse(self.top.preview_pane.isHidden())

    def test_read_only(self) -> None:
        """Nothing works in the [Preview] but the wheel and links (the
        preview follows them, not Qt, `T.ge~4` #o28): no selection, no
        Ctrl+wheel zoom (#g88s, #g88w)."""
        page: PreviewPage = self.top.preview.page
        self.assertEqual(
            page.textInteractionFlags(),
            Qt.TextInteractionFlag.LinksAccessibleByMouse,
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
        in it (`T.d~8` #i70, #i78)."""
        root: str = str(ROOT_PATH)
        self.top.tab_close(self.nodes().index(root))
        exposed.call("preview_toggle", {"on": True})
        exposed.call("select", {"path": root})
        self.assertEqual(self.top.preview.node, root)
        self.assertNotIn(root, self.nodes())
        exposed.call("preview_toggle", {"on": False})
        self.assertNotIn("(preview)", self.nodes())


if __name__ == "__main__":
    unittest.main()
